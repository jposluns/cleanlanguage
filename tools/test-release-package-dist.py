#!/usr/bin/env python3
"""Check what tools/release-package.sh leaves in dist/ after each build.

The packager is meant to work as follows, and the cases below check it at
the builds and on the planted paths that they name. A build that passes
every check writes dist/cleanlanguage.zip, dist/cleanlanguage-<version>.zip,
dist/cleanlanguage-plugin-<version>.zip, a .sha256 beside each, and
dist/SHA256SUMS, the 7 outputs; when flat_due of the packager reads the
version as due against its first_flat_version, it also writes
dist/cleanlanguage-flat-<version>.zip and its .sha256, the 2 flat names,
which makes 9 outputs. Cases 47 to 53, 55 and 56 each plant a
first_flat_version in the packager of a clone of their own; every other
case builds with the value that the checkout's packager carries. The test
reads that value from the text of the packager and decides by flat_due of
this file, not by the packager's, whether the version at HEAD is due. When
it is, such a case expects the 9 outputs where its text below names the 7,
the flat zip among the zips of cases 4 and 5, 9 moves in case 5 and 9
staged files in case 21, a 3rd zip call in case 22, which writes the flat
zip and runs in src/cleanlanguage/ of the work folder, and a 5th
comparison in case 31, of each flat zip entry with its skill zip entry. A
build that is refused at a check, or ended at
any point from its first removal on by a signal of TRAPPED_SIGNALS, each
signal whose default action ends a process and that bash can trap, must
leave none of the outputs in dist/ (no zip, no .sha256 and no
SHA256SUMS), neither a new one nor one that an
earlier build wrote, so that a reader cannot take a stale or unverified zip
for the refused build; a removal that fails is the exception, and then the
build fails and the output it could not remove stays. Apart from its own
work folder, the packager removes an entry of dist/ only when it is a
regular file with an output name. Its only recursive removal is that of its
work folder, which it makes in dist/ with mktemp, by the path that mktemp
gave; a folder with a work-folder name that an earlier build left stays. A
build refuses with exit 1 a dist that is a symbolic link or that exists and
is not a folder at the start, a dist that is a symbolic link after it makes
dist/, and a symbolic link, folder, FIFO or other object that is not a
regular file at 1 of the 7 names it writes or of the 2 flat names of the
version, since its rename into dist/
would replace that object. It moves each output from its work folder to the
folder that holds it, so a work folder moved away before the moves makes
the build fail, and a folder put at an output name after the refusal makes
the move fail. The name test takes only ASCII digits, whatever the locale.
The packager makes no claim for another process of the same user that
renames or replaces dist/ or the work folder while a build runs; cases 19
to 21 make such a change only to pin the refusal or failure that the
packager states for it.

Every build here runs in a clone that the test makes in a temporary folder
with `git clone --no-local`, never in the checkout it runs from, so a dist/
folder in the checkout is never touched. The clone carries the checkout's
HEAD; the checkout's tools/release-package.sh, tools/skill-release-date.py
and tools/skill-release-date-client.py are copied into it, so the code under
test is the checkout's, uncommitted changes included. The test runs
read-only git commands and git clone only, but for cases 32, 33, 34, 41,
43, 44 and 45, each of which runs git commit in a 2nd clone of its own and
never in the first, after git add in cases 32 to 34 and with git commit -a
in cases 41 and 43 to 45 (cases 33 and 34 also rewrite the packager copied
into that 2nd clone), and cases 35 to 40, case 46, the 4 cases of the
plugin entry-list, top-level folder and required-entry refusals and of the
SHA256SUMS grammar refusal, and cases 47 to 53, 55 and 56, each of which
rewrites the packager copied into a 2nd clone of its own and commits nothing;
it sets core.attributesFile for 1 build of case 30 and core.autocrlf for 3
builds, 1 in each of cases 3, 16 and 18, through the GIT_CONFIG_COUNT,
GIT_CONFIG_KEY_0 and GIT_CONFIG_VALUE_0 variables of each such build's
environment, never by a git config command. Each build runs with TMPDIR set
to a folder of the temporary folder, and without the BASHOPTS, SHELLOPTS,
GLOBIGNORE, BASH_ENV and CDPATH of the test's own environment; the cases of
inherited shell options set 1 of the first 4, case 25 sets BASHOPTS, and
case 23 sets CDPATH. Each stand-in command but kill, shopt and trap is a
short sh script that the test writes into its temporary folder and puts
first on the PATH of 1 build. The script gives each path that it uses as 1
shell word, quoted by shlex.quote, and the test writes it in the encoding
of the file system, so that a path with an apostrophe, white space or a
character outside ASCII reaches it unchanged. The stand-ins kill, shopt and
trap of cases 24 and 25 are bash functions that the environment of 1 build
exports as BASH_FUNC_<name>%%, since each is a builtin of bash, which no
entry of PATH replaces; each gives the path of its log as 1 shell word,
quoted by shlex.quote. Some stand-ins record their calls in a log. The
others write no log; some of them write a file that the test or the
stand-in itself reads, such as the running count of calls of the stand-in
cmp of cases 20 and 21, a file that tells the test that a stand-in holds a
call, or the file that the stand-in mkdir of case 19 writes when it links
dist. A stand-in that records its calls writes to its log, for each call,
the number of its fields and then each field, each ended by a NUL byte, so
that a field may hold a tab or a newline. The name of the temporary folder
starts with TEMP_PREFIX, which holds a space, an apostrophe and a letter
outside ASCII, so that every case runs with such a path; a temporary folder
whose path holds a colon, which no entry of PATH can hold, ends the set-up
with an error. A build that the test starts and then signals writes its
error output to a file of the temporary folder, not to a pipe, and its
standard output is discarded, so it cannot block on a full pipe while the
test waits for its stand-in. Every build runs in a session and a process
group of its own. Once the bash of a build that the test signals has ended,
the test ends with SIGKILL any process of that process group that still
runs, so that none changes dist/ while the test reads it; and when any build
outlasts its time limit, BUILD_TIMEOUT unless case 26 gives a shorter one,
the test ends every process of that group with SIGKILL, waits at most
REAP_TIMEOUT seconds for its bash to end and at most REAP_TIMEOUT more for
its output to close, and then reports the timeout, so that none of them
changes dist/ during a later case and no wait of the case is unbounded. A
process that has left the build's process group, such as 1 that the build
starts under job control (set -m) or with setsid, is not ended; the
packager does neither. The signal of the exit trap cases of case 14 goes
to every process of the build's process group; the other signal cases
send theirs to its bash only. In such a build each signal of
TRAPPED_SIGNALS has its default action and is not blocked, since bash
cannot trap a signal that was ignored when it started, and the limit on
the size of a core file is 1 byte, so that a build that a signal ends,
when the packager does not trap it, dumps no core.

The dist cases stand in 2 classes, so that a run can name either:
DistSignalTests holds the 12 whose names start with test_sighup_,
test_sigint_, test_sigterm_ or test_other_signals_, and DistTests the
other 82. Each of the 2 classes makes, once, a temporary folder, a clone
and a reference build of its own, so the clone and the set-up of a case
are those of its class, and case 1, which stands in DistTests, reads the
reference build of DistTests. What both classes use stands in DistBuilds,
which is no unittest.TestCase and holds no case.

The near-miss plants are generated, not picked by hand (near_misses): from
each of the 7 output names and the 2 flat names of the version at HEAD and
from the 6 versioned names among them of SAMPLE_VERSION (1.0.0), whose
version parts have 1 digit
each, every name made by deleting 1 character, inserting 1 character of
ALPHABET (a letter, a digit, a dot, a hyphen, an underscore) at any
position, replacing 1 character by 1 of ALPHABET, or changing the letter
case of 1 letter, and the name in capital letters; the 6 names that repeat
an optional group of an output name (a second version part, a second
.sha256); and the unversioned cleanlanguage-plugin.zip and
cleanlanguage-flat.zip and the .sha256 of each,
which no build writes. A name that is itself an output name is left out. Each is planted
as a regular file. So a loosening of the name test of the removal that
admits a name of this set removes a plant, and a case fails; a loosening
that admits only names outside the set, such as a name 2 edits away, is not
caught by it. Besides these, the test plants a plain file, a folder of
scripts, a folder at the output name of another version, a regular file
with a work-folder name (OTHER_PLANTS), a symbolic link with a work-folder
name to a folder outside dist/ (WORK_LINK), and 2 leftover work folders
(LEFTOVER_WORK), each holding a file at an output name. After each build
that follows a planting, each planted path must be there with its bytes
unchanged, the link must still point at the same unchanged folder, and each
leftover work folder must still hold its file. Before the refused build of
case 2 and of case 3, before the build of case 4 and of case 10 that
follows a good build, before the build of case 9 that follows a good build,
and before each build of case 11 that receives a signal during its first
removal, the test also plants a stale SHA256SUMS and the 4 versioned
outputs of an earlier build (skill and plugin zips and their .sha256
files) for each version of STALE_VERSIONS: 10.20.30, a version each of whose parts holds
the 10 digits in turn, and a version each of whose parts has 20 digits, so
that a narrowing of the output test that drops a digit at any part, or
takes fewer than 20 digits in a part, keeps a stale output, and a case
fails.

In its set-up, before any case, the test builds the clone with the packager
of REFERENCE_COMMIT, adapted by REFERENCE_EDITS to the licence copies
cleanlanguage/LICENSE and cleanlanguage/NOTICE.md, to the wrapped layout
of the skill zip and to the short skill, which the skill zip leaves out,
which gives the reference digest. The cases, all in that clone but for
the builds that a case runs in a 2nd clone of its own:

1. A good build with the checkout's packager exits 0, writes the 7 outputs,
   and gives the reference digest for both skill zips with matching .sha256
   files; it keeps the planted paths. A good build with no dist/ exits 0 and
   writes the 7 outputs.
2. After a good build, a build refused before the archive is made
   (--tag v0.0.0, --release-date 2020-01-01, and the unknown argument
   --bogus) leaves no zip and no .sha256 in dist/.
3. After a good build, a build with core.autocrlf=true, refused by the check
   that compares each archived file with its git blob, leaves no zip and no
   .sha256 in dist/.
4. After a good build, a build whose move of the .sha256 files into dist/
   fails, through a stand-in mv that refuses each move of a .sha256 file,
   leaves no zip and no .sha256 in dist/, including the 3 zips it had
   already moved.
5. In a good build, a stand-in mv records each of the 7 moves into dist/:
   each is `mv -fT -- <work>/<name> <work>/../<name>`, where <work> is a
   folder of dist/ with a work-folder name, the 3 zips are in dist/ before
   any .sha256 is moved there, and SHA256SUMS is moved last.
6. In a good build, a stand-in unzip records that no output name is present
   in dist/ at any of its calls, so no output reaches dist/ before the checks
   that read the staged zip.
7. A dist that is a symbolic link to a folder, a dangling symbolic link, a
   plain file or a FIFO is refused with exit 1 and the packager's message,
   and the folder it points at, the missing target, the file or the FIFO
   is unchanged.
8. A folder named dist/cleanlanguage.zip/ is refused with exit 1 and the
   packager's message, is kept with its contents, and dist/ holds no zip
   and no .sha256; a stand-in mktemp that records its calls was never
   called.
9. A symbolic link to a file outside dist/ at dist/cleanlanguage.zip and at
   dist/cleanlanguage.zip.sha256, a dangling symbolic link at the
   version-named .sha256, and a FIFO at the version-named zip are each
   refused with exit 1 and the packager's message in a build with no
   arguments. The link at dist/cleanlanguage.zip, the dangling link and
   the FIFO are also each refused after a good build, in a build whose
   stand-in mv runs each move and then fails for a .sha256 file. The
   refusal comes before any move, so these builds never call that mv; a
   build without the refusal would reach the moves, replace the object,
   and fail at the first move of a .sha256 file, so the exit trap would
   remove what replaced the object and the case would fail. In each build
   the object, and the file or missing path that a link points at, is
   unchanged, dist/ holds no zip and no .sha256, and a stand-in mktemp that
   records its calls was never called.
10. After a good build, a build whose stand-in rm fails at the
    version-named zip exits 1 with the packager's message for a failed
    removal; that zip is still there, and each other earlier output is
    gone. The removal runs in dist/ and gives rm each name as ./<name>,
    which is the argument at which the stand-in fails.
11. A build that receives SIGTERM, SIGHUP or SIGINT while a stand-in mv
    holds the move of the .sha256 files exits 143, 129 or 130, and leaves
    no zip and no .sha256 in dist/; a build that receives there any other
    signal of TRAPPED_SIGNALS exits with 128 plus the signal's number and
    leaves none either. After a good build, a build refused by --bogus
    that receives 1 of these signals while a stand-in rm holds the first
    removal in dist/ exits with 128 plus the signal's number before the
    argument check, and leaves no zip and no .sha256 in dist/, neither the
    good build's nor a stale one. That stand-in, once the test has sent
    the signal, ends the removal half done: it kills, with SIGKILL, the
    subshell in which the removal runs, and removes nothing, so only the
    exit trap, set before the first removal, can remove the rest.
12. With BASHOPTS=dotglob, BASHOPTS=nocasematch, SHELLOPTS=noglob,
    GLOBIGNORE=dist/*:*, or BASH_ENV naming a file that assigns
    GLOBIGNORE=dist/*:*, in its environment, a good build keeps the planted
    paths, and a build refused by --bogus after it, with nothing planted
    again, leaves no zip and no .sha256 in dist/. With BASHOPTS=failglob, a
    good build that starts with an empty dist/, where nothing is planted,
    writes the 7 outputs, and a build refused by --bogus after it leaves no
    zip and no .sha256 in dist/.
13. Under the first locale of WIDE_LOCALES in which a bash [0-9] takes an
    Arabic-Indic digit, a good build keeps the planted paths and 2 files
    whose names are an output name with digits outside ASCII. The case is
    skipped, with that reason, when no such locale is installed.
14. A stand-in mktemp records the work folder of a build. After a good
    build, and after a build whose stand-in mv refuses each move of a
    .sha256 file with exit 7, it is gone; the failed build exits 7 and
    leaves no zip and no .sha256 in dist/. In a build with that mv, a
    stand-in rm that fails at ./cleanlanguage.zip, in dist/, leaves that
    zip in place, and the build still exits 7 and removes its work folder;
    a stand-in rm that fails at the work folder leaves it in place, and the
    build still exits 7 with no output in dist/. In a good build, a
    stand-in rm that fails at the work folder leaves it in place, and the
    build still exits 0 with its 7 outputs. A build with that mv whose
    process group receives any signal of TRAPPED_SIGNALS while a stand-in
    rm holds the first removal of its exit trap still exits 7, leaves no
    zip and no .sha256 in dist/, and leaves no work folder. The signal
    reaches the subshell of that removal and the stand-in rm as well, so
    an exit trap that caught the signal with a handler, which those
    processes do not inherit, instead of ignoring it would let the signal
    end that removal, and the case would fail.
15. After a good build, a build refused by --bogus keeps the planted
    paths, among them the near miss Cleanlanguage.zip, and removes the
    outputs of version 11111111111.0.0.
16. A good build, a build refused by the blob check under
    core.autocrlf=true, a build whose stand-in mv refuses each move of a
    .sha256 file, and a build refused by --bogus each run under strace
    -f, which records the unlink, unlinkat, rmdir, rename, renameat and
    renameat2 calls of every process of the build, whatever program makes
    them and however it names the path, and the chdir, fchdir, clone,
    clone3, fork and vfork calls by which the test follows the current
    folder of each process; -xx gives each string in hex escapes and -y
    the path of each descriptor, so the test reads no shell text. Each
    path that a call removes or replaces, the path of an unlink, unlinkat
    or rmdir and both paths of a rename, is made absolute against the
    folder of its descriptor or the current folder of its process; a call
    that failed removes nothing, and 1 that strace shows with no result or
    with the result ?, since strace detached from its process or that
    process ended during it, counts as a removal; a chdir or fchdir of that
    kind leaves the current folder not known, so a later relative path in
    it ends the case, and a process that a clone, clone3, fork or vfork of
    that kind made starts in a folder not known; a call that strace could
    not read at the entry where its process ended removes nothing (case
    27). Just before each build
    the test records every path under the temporary folder with lstat,
    which follows no link. Each such path must lie in the temporary
    folder, below no symbolic link that was there before the build, and
    either not have existed before the build or be a regular file
    directly in dist/ with an output name; the case names any other path
    with its call and process id, and strace leads the session and
    process group of each build. A stand-in mktemp records the work
    folder: the trace of each build but the last shows the removal of the
    folder at the path that mktemp gave, and the last makes none. The case
    fails, and is never skipped, when strace is not on the PATH, writes to
    the build's error output, or records no chdir of the build into the
    clone. The test makes a path absolute by its text, so a removal
    through a symbolic link that the build itself made is read at the
    link's path. A removal on a code path that none of these 4 builds
    runs, such as 1 behind a condition that they never meet, is not
    observed, and wider build coverage, not parsing, is the remedy for it.
17. The trace of case 16 is checked against itself. A good build of a copy
    of the packager runs under that trace and must give no path that case
    16 refuses; then, for each form of ORACLE_FORMS, a good build of a copy
    with that form added at its end, unguarded, must give as refused
    exactly the paths that the form removes or replaces and no other: a
    folder planted outside the clone before the build and the file in it,
    or the planted dist/keep.txt. So the case fails when strace cannot
    trace, when the test decodes a path wrongly (each planted path holds
    the space, apostrophe and letter outside ASCII of TEMP_PREFIX), when
    it makes a relative path absolute against the wrong folder (the forms
    on dist/keep.txt, 1 of which removes it in a child that a subshell in
    dist/ forks), when the rule of case 16 lets a form pass, and when
    it refuses a path of the unchanged packager.
18. A folder with a work-folder name that holds a file, as a SIGKILL could
    leave, is kept unchanged by a good build, by a build refused by
    --bogus, by a build refused by the blob check, and by a build whose
    move of the .sha256 files fails.
19. A stand-in mkdir that, at the build's `mkdir -p dist`, first puts at
    dist a symbolic link to a folder outside the clone that holds a file
    named cleanlanguage.zip makes the build exit 1 with the message for a
    linked dist; the outside folder is unchanged, and the stand-in mktemp
    was never called.
20. A stand-in cmp that, after its last call, makes a folder holding a
    file at dist/cleanlanguage.zip makes the build fail rather than move
    the zip into that folder; the folder is unchanged, and dist/ holds no
    zip and no .sha256.
21. A stand-in cmp that, after its last call, moves the work folder out of
    dist/ makes the build fail; the moved folder still holds src/, plugin/
    and the 7 staged files, so no move took place, and dist/ holds no
    output and no work folder.
22. In a good build with nothing planted, a stand-in zip records 2 calls:
    the first writes cleanlanguage.zip in a folder of dist/ with a
    work-folder name and runs in src/ of that folder, and the
    second writes the plugin zip in the same folder and runs in plugin/ of
    it.
23. A good build started as `bash tools/release-package.sh` in the root of
    the clone, with CDPATH naming a folder outside the clone that holds
    tools/ and dist/cleanlanguage.zip, exits 0 and writes the 7 outputs in
    the dist/ of the clone; the outside folder is unchanged.
24. With a stand-in trap that records each call and passes it to the
    builtin, a good build traps each signal of TRAPPED_SIGNALS once, with
    the action exit 128 plus its number, and no other, and its exit trap
    ignores the same signals. With a stand-in kill as well that records
    each call and, at `kill -l NAME`, fails as bash does for a name that it
    does not know, for 1 of the 24 names of SIGNAL_NAMES, which the
    packager asks its shell for, at a time, and then for STKFLT, PWR, RTMIN
    and RTMAX together, a good build exits 0, writes the 7 outputs and
    keeps the planted paths; each call of the stand-in kill was
    `kill -l NAME` for a NAME of SIGNAL_NAMES, and 1 or more of them for a
    name that it does not know; and the build traps, and its exit trap
    ignores, each signal of TRAPPED_SIGNALS but that of a name that the
    stand-in does not know and, when RTMIN or RTMAX is among those names,
    the real-time range, so an unknown name makes the build drop no signal
    whose name it knows. With the 4 together and the stand-in trap, a
    build that receives SIGSYS while a stand-in mv holds the move of the
    .sha256 files exits 159 and leaves no zip and no .sha256 in dist/; each
    call of the stand-in kill was `kill -l NAME` for a NAME of
    SIGNAL_NAMES, the build asked it for SYS after 1 or more of the 4, and
    the build trapped, and its exit trap ignored, each signal of
    TRAPPED_SIGNALS but SIGSTKFLT, SIGPWR and the real-time range, SIGSYS
    among them.
25. For each glob or match option of SHELL_OPTIONS_OFF, which the packager
    turns off, with a stand-in shopt that records each call and fails as
    bash does for an option that it does not know at each call that names
    that option, with the other 4 turned on through BASHOPTS, and with the
    stand-in trap of case 24, which also records the shell options that
    BASHOPTS lists at each call, a good build exits 0, writes the 7 outputs
    and keeps the planted paths; the build asked the stand-in shopt about
    that option; and at each trap that it set, its shell options held
    dotglob and none of the 5, so an option that the shell does not know
    neither ends the build nor leaves another option turned on.
26. A build by a stand-in script, with a time limit of 1 second, that
    starts in its own process group a child that writes a file after 3
    seconds, starts under job control a process that leaves that group and
    keeps the build's output open, and then sleeps, makes the test raise
    the timeout within the limit plus twice REAP_TIMEOUT and 5 seconds,
    long before that process ends; the child never writes its file.
27. The reader of the trace of cases 16 and 17 is checked on traces that
    the test writes in the form of strace -f -qq -xx -y, with no build and
    no strace. strace writes TRACE_UNREAD, ???( with no name and no
    argument, or the name of a call and ( with no argument, whatever the
    name, for a call whose number or arguments it could not read at the
    entry where its process ended, and cuts such a call, or any other,
    short in each form of CUT_SHORT: closed by <detached ...>, or by
    <unfinished ...> with or without a later resumption with the result ?,
    or ended with the result ?, before or after the end of its process
    (+++). In each form such an unread call removes nothing, fork and vfork
    with no argument are read as the call, a removal before it or next to
    it is still reported, and a removal cut short counts, as does 1 that
    ends with the result ? and the note <unavailable>, in its line or in
    its resumption, a form that strace is not shown here to write for a
    call whose arguments it read; and renameat2 removes or replaces both
    of its paths. A relative path is read against the folder of its
    process, which a child made without CLONE_FS takes from its maker
    when it is made and 1 made with CLONE_FS shares, or against the
    folder that its descriptor names, but against the folder of its
    process for AT_FDCWD. The reader is written to end the case rather
    than guess. Its refusals are the raise statements of
    trace_string, trace_folder, trace_call, trace_records, traced_path
    and traced_removals; that code, not this docstring, is the full
    list, and a trace that fits none of the forms these functions take
    can also end the case with another error, such as an IndexError.
    For example, it ends the case when the trace holds no call, when a
    process shows a call after the call at which strace detached from
    it, when a process resumes a call that it did not start, when a
    process that the trace shows with no maker, other than its first
    process, gives a relative path, with no descriptor or with
    AT_FDCWD, in a removal whose result is 0 or ? or not given, or in a
    chdir whose result is 0, before a chdir or fchdir whose result is 0
    gives it a folder, and when any process gives a relative path, in
    such a removal, against a descriptor whose path strace -y does not
    give, gives as relative or gives as that of a removed folder. Each
    call of clone, clone3, fork or vfork whose result is ? or not given
    lets 1 later process that no call made start, in a folder that is
    not known, and a further such process ends the case; the docstring
    of test_trace_admits_1_process_with_no_maker_for_each_call_cut_short
    states which traces check this. Some refusals share the text of
    their error, so that the error alone does not show which of them
    ended the case: a resumption with no call open and 1 under another
    name; a call cut short and 1 that strace detached from while
    another call of its process is open; 3 refusals in trace_call of a
    call that the test cannot read; a line of a process after a call
    that strace detached from, 1 after an unread call left unfinished
    and 1 after an unread call that ended with the result ?; a
    relative path in a process with no maker, 1 in a folder that a
    chdir or fchdir that strace cut short left not known, 1 in a
    child that a process whose folder was not known made without
    CLONE_FS and 1 in a thread that such a process made with
    CLONE_FS, which shares that folder; and a process that no traced
    call made when no call cut short came before it and 1 when each
    such call has let 1 start.
    The subtests of test_trace_refuses_what_it_cannot_read name
    further examples in their labels. The case feeds the reader of this
    file, as it runs, a call of each name of LINUX_CALLS, a list in the
    test of the names of the system calls of Linux on x86_64, that is
    not a name of TRACED_CALLS, the calls that the test asks strace for,
    which it takes from the module and not from a copy; each such call
    must end the case with the error that names it, fed alone and after
    each of a list of histories of 1 or 2 lines, each a record
    or a state that the reader tracks, each time both last and
    before 1 record of each kind of those histories, which the
    docstring of test_trace_refuses_each_call_not_asked_for names,
    but for a call of process 100 left unfinished after a history
    that leaves a call of process 100 open, which trace_records
    refuses first. A reader that skips a call only in a context that
    the fed traces do not hold, before or after it, passes this.
    LINUX_CALLS gives the names of the lines #define __NR_ of the header
    /usr/include/x86_64-linux-gnu/asm/unistd_64.h of linux-libc-dev
    7.0.0-44.44, in its order, and a test compares it with that header
    when the header is there and is skipped, with its path, when it is
    not; a reader that skips only a call whose name is not in it, such
    as 1 that a later kernel or another architecture has, passes this.
    Each pattern, text, set and table at module level that decides
    what the reader reads, the constant that the code of a reader
    function loads, in the order of the places that load 1, and the
    defaults of each reader function, are compared whole with their
    values at this head, each table member in order where it has an
    order and each value with its type, so that any edit to 1 of them
    fails the case, not only 1 that a trace of the case shows; the
    docstring of test_trace_reader_values_are_pinned names them. Each
    name that the code of a reader function loads from its globals must
    be 1 of those values, a reader function or os, or, where the module
    does not bind it, 1 of the names of READER_BUILTINS, which must be
    the builtin of that name by its type, its module and its name, so
    that a name planted in builtins fails the case; a builtin replaced
    by another of the same type, module and name is not found this way.
    The case reads the bytes of the module and accepts them only as
    plain UTF-8: they decode as strict UTF-8 with no byte order mark,
    neither line 1 nor line 2 holds a coding declaration other than 1
    that names utf-8, and no CR stands outside CRLF, or the case fails
    with the line and the reason. Its checks parse that UTF-8 text, and
    for each module of its reading rows that the rule accepts, the case
    compares that parse with CPython's own parse of the bytes. It checks
    each statement at module level by the syntax tree
    of that text: each must have 1 of a short, closed list of shapes,
    and any other fails the case, with its line and why. The
    shapes are the docstring, as the first statement; import NAME and
    from NAME import NAME, with no alias and no star, each as
    MODULE_IMPORTS spells it; an assignment of a value to exactly 1
    name, which must be in READER_VALUES, with its value, or in
    NON_READER_VALUES, the values that decide nothing, each with a
    reason; a def with no decorator, whose name MODULE_DEFS lists, whose
    defaults are constants or names and whose annotations and type
    parameters hold no call, lambda, comprehension or :=; the class
    DistBuilds with no base, DistTests and DistSignalTests each as
    NAME(DistBuilds, unittest.TestCase) and a class of another name as
    NAME(unittest.TestCase), each with no decorator, keyword
    or type parameter, whose name CLASS_MEMBERS lists and whose body
    holds only
    its docstring, such defs, which staticmethod or classmethod may
    decorate, and such assignments to 1 name, each under a name that
    CLASS_MEMBERS lists for that class; and if __name__ == "__main__":
    unittest.main(). Each value of an assignment, at module level or in
    a class body, holds no := and no lambda, calls only the functions of
    ALLOWED_CALLS, which must be exactly those that such values call at
    this head, and neither calls nor subscripts a class of the module.
    So an assignment to an attribute or a subscript, such as
    globals()["X"] = [], an annotated, augmented or chained assignment,
    a := statement, a for, while, with, try or match statement, an
    import alias, a statement that calls exec, a def, class, import or
    class member whose name those lists do not hold, and a subscript of
    a class, which can run its __class_getitem__ at import, each fail
    the case, and no reader function loads a name of NON_READER_VALUES.
    The names in the globals of the module, less those that start and
    end with 2 underscores, which Python sets, must also be those that
    its statements bind, so that a name that a statement makes there as
    a side effect at import fails the case; a name made elsewhere, such
    as in builtins, which the check of READER_BUILTINS holds only for
    the names that a reader function loads, is not found this way. The
    names at module level that start with TRACE_ must be those of
    READER_VALUES. The bodies of the functions are not checked by these
    shapes, nor is what a call of ALLOWED_CALLS or an imported module
    does when it runs, so what they do to the reader is held only as far
    as the calls that the case feeds it and its traces hold it. The pin
    of the order of those constants rests on CPython 3.14.4, the version
    that .python-version names and the only version that was run: on which
    values its compiler makes constants, and on the place, the line and
    column where it starts and ends, that it gives each instruction that
    loads 1, which the pin uses only to order the constants, so that an
    edit that moves a constant to another place and keeps that order is
    held only as far as the traces of the case hold it, not by the pin;
    under -X no_debug_ranges, which drops the columns, the pin fails, and
    on another version READER_CONSTANTS may need to change. The code of
    the reader functions is not pinned beyond those constants, those
    defaults and the names that it loads from its globals, so an edit to
    that code, such as 1 that applies a pattern with match in place of
    fullmatch, is held only as far as the traces of the case and the
    calls that it feeds the reader hold it.
28. A good build writes the plugin zip with exactly the git tree under
    cleanlanguage/ as its file entries, both manifests, the nested
    SKILL.md and the short skill among them, each holding the bytes of its
    git blob; its
    .sha256 in sha256sum form; SHA256SUMS equal to the .sha256 files of the
    version-named skill zip and of the plugin zip
    joined in LC_ALL=C name order; and each skill zip entry equal to
    its plugin zip entry.
29. 2 good builds of 1 commit give the same plugin zip digest.
30. After a good build, a build whose git attributes file (through
    core.attributesFile) gives cleanlanguage/.claude-plugin/plugin.json
    the attributes text eol=crlf is refused by the plugin zip's byte check
    and leaves no output in dist/; the skill zip carries no manifest, so
    only that check can refuse it.
31. In a good build, a stand-in cmp that records its calls, with the
    sha256 of each operand it reads, is called for each comparison of
    cmp_comparisons, in its order and with its operands: once per skill zip
    entry against its git blob, once for SHA256SUMS less its NUL bytes
    against SHA256SUMS, once per plugin zip entry against its git blob, and
    once more per skill zip entry, against its plugin zip entry, for the
    comparison of the 2 archives. A stand-in unzip tags each operand that
    it extracts with the name of its archive, and each call is matched to
    its comparison by the shape of its arguments and the archive and bytes
    of each operand, in the order of the packager's loops, so a missing,
    extra or misplaced call fails the case with each comparison named
    beside the number of calls it was given and the number it needs. A
    cross-archive comparison whose plugin operand is read from the skill
    zip fails it, and so does a swap of the skill zip's blob comparison and
    the cross-archive comparison.
32. In a 2nd clone, a commit that brings the skill zip to SKILL_FILE_LIMIT
    (200) files builds the 7 outputs, and a commit that adds 1 more
    reference is refused with the skill-only limit's message and leaves no
    output in dist/.
33. In a 2nd clone whose packager has the allowlist refusal and the skill
    zip's entry-list refusal neutralized (REVERTED_CHECKS), the coordinated
    revert that the skill-only limits defend against, a commit that adds
    cleanlanguage/agents/SKILL.md is refused with the 1-SKILL.md limit's
    message and leaves no output in dist/.
34. In a 2nd clone with the same 2 refusals neutralized, a commit that adds
    cleanlanguage/agents/.claude-plugin/plugin.json is refused with the
    no-.claude-plugin/ limit's message and leaves no output in dist/.
35. to 38. In a 2nd clone each, the packager's lines that shadow 1 older
    refusal of the skill zip are reverted (assert_refusal_after_revert), and
    the build is refused with that refusal's own message and leaves no
    output in dist/: 35, the zip recipe run from src/cleanlanguage/ and the
    expected list's prefix strip put back, refused by the wrapped-layout
    check; 36, the move of references/ dropped and the expected list moving
    SKILL.md alone, refused by the skills/ check; 37, the removal of
    .claude-plugin/ and its expected-list filter dropped, refused by the
    .claude-plugin/ check; 38, the removal of the root plugin.json and its
    expected-list filter dropped, refused by the Agent Plugins manifest
    check.
39. In a 2nd clone, with a byte appended to cleanlanguage/LICENSE in the
    plugin layout folder and the plugin zip's blob comparison, the lines
    that shadow it, made to compare each entry with itself, the build is
    refused by the cross-archive check with its own message and leaves no
    output in dist/.
40. In a 2nd clone, a SHA256SUMS of 2 otherwise canonical lines whose 1st
    digest starts with a character that is not lower-case hexadecimal (G,
    or an upper-case A) is refused by the digest grammar of the SHA256SUMS
    check and leaves no output in dist/.
41. In a 2nd clone each, a commit that leaves the Claude Code manifest or
    the Agent Plugins manifest at a version other than the SKILL.md version
    is refused with a message that names that manifest and leaves no output
    in dist/.
42. After a good build, cleanlanguage.zip and cleanlanguage-<version>.zip
    each hold every entry under 1 top-level cleanlanguage/ folder: no name
    has an empty, . or .. part or a backslash, the only SKILL.md entry is
    cleanlanguage/SKILL.md, and the file entries are the git tree under
    cleanlanguage/ less both manifests and the short skill, with
    skills/cleanlanguage/ flattened.
43. In a 2nd clone, a commit that removes the short skill,
    cleanlanguage/skills/cleanlanguage-8k/SKILL.md, and leaves the
    Claude Code manifest declaring it is refused with a message that names
    the file and leaves no output in dist/.
44. In a 2nd clone each, a commit that leaves the short skill at a version
    other than the SKILL.md version, at a Released date other than the
    SKILL.md date, or without its Released line is refused with a message
    that names the short skill and both values, and leaves no output in
    dist/.
45. In a 2nd clone each, a commit that takes the short skill out of the
    skills list of the Claude Code manifest builds the 7 outputs, both
    when it also removes the short skill and when it leaves it at another
    version; the file entries of the plugin zip are the git tree under
    cleanlanguage/ at that commit.
46. In a 2nd clone, with the short skill removed from the plugin layout
    folder and filtered from the plugin zip's expected list, the lines
    that shadow it, the build is refused by the required-entry check with
    a message that names the short skill and leaves no output in dist/.
47. In a 2nd clone whose packager has an empty first_flat_version, a good
    build writes the 7 outputs and neither flat name.
48. In a 2nd clone, after a good build with an empty first_flat_version,
    a good build whose first_flat_version is the version at HEAD writes 9
    outputs: the 7, each with the bytes of the first build, SHA256SUMS
    with its 2 lines among them, and the 2 flat names. The flat zip holds
    no folder record and no entry under cleanlanguage/; its entries are
    those of the skill zip with cleanlanguage/ taken off each name, each
    with the bytes of its skill zip entry, read with zipfile; and its
    .sha256 is in sha256sum form. A stand-in mv records 9 moves into
    dist/, each `mv -fT -- <work>/<name> <work>/../<name>`: the 3 zips,
    then the flat zip, then the 4 .sha256 files, then SHA256SUMS.
49. In a 2nd clone whose first_flat_version is the next patch version
    after the version at HEAD, a good build writes the 7 outputs and
    neither flat name.
50. In a 2nd clone with an empty first_flat_version, the 2 flat names of
    the version at HEAD and of each version of STALE_VERSIONS, planted as
    regular files, are gone after a good build, which writes the 7
    outputs, and after a build refused by --bogus, which leaves no output.
51. In a 2nd clone whose first_flat_version is the version at HEAD, after
    a good build, a build whose stand-in unzip adds 1 byte to the stream
    of SKILL.md of the flat zip is refused by the comparison of each flat
    zip entry with its skill zip entry and leaves none of the 9 outputs.
52. In a 2nd clone each, with that first_flat_version: a flat zip recipe
    run in src/, which keeps the cleanlanguage/ folder, is refused by the
    flat zip's entry-list check; with the expected list keeping the
    folder as well, the coordinated revert, it is refused by the check
    that no flat zip entry sits under cleanlanguage/. Each leaves no
    output in dist/.
53. In a 2nd clone with that first_flat_version, a good build and a good
    build under umask 077 with ZIPOPT=-0 and ZIP=-1 in its environment
    give the same flat zip digest.
54. A symbolic link to a file outside dist/ at the flat zip name of the
    version at HEAD, and a FIFO at its .sha256 name, are each refused as
    the objects of case 9 are, in a build with no arguments and with the
    value of first_flat_version that the checkout's packager carries.
55. In a 2nd clone whose first_flat_version is the version at HEAD, a good
    build with TZ=ZZZ-9 in its environment, 9 hours ahead of UTC, writes a
    flat zip that zipfile reads so: its entries stand in LC_ALL=C name
    order, none is a folder, and each carries the time of the commit at
    HEAD in UTC, at the even second at or after it, the mode of a regular
    file with the rights 0644, and no extra field.
56. In a 2nd clone whose first_flat_version is below the version at HEAD,
    the patch version before it or, when its patch part is 0, 0.0.0, a
    good build writes the 9 outputs.
57. After a good build, each .sha256 file in dist/, read as bytes, is in
    the form of checksum_form for its zip: 64 lower-case hex digits, 2
    blanks, the bare name of the zip and 1 LF, and nothing else. The
    digits are the SHA-256 of that zip. The install page's command for
    Windows is written for this form of the file of
    cleanlanguage-<version>.zip: it looks for a line that ends with a
    blank and the name, and takes the text before the first blank of
    that line as the hash. The case reads bytes, since a read as text
    takes CR LF for LF.
58. No build runs: checksum_form, which case 57 applies, takes the form
    of case 57 and refuses 8 faulty texts for the same zip, each as
    bytes: a star before the name, 1 blank, ./ before the name, CR LF at
    the end, no final LF, 2 lines, 63 digits, and digits in upper case.

Each case starts with no dist/ in the clone.

REFERENCE_COMMIT names the commit of the last packager that wrote dist/
before its checks, a commit on main, and the reference comparison in case
1 holds only while the packager gives the same bytes as that commit's
packager with the edits of REFERENCE_EDITS made. An intended change to
the packager's output therefore makes case 1 fail by design. This
repository merges pull requests by squash only, so no commit of a branch
reaches main, and a REFERENCE_COMMIT that named one would be missing from
the history of main once the pull request merged. The pull request that
makes the change therefore keeps REFERENCE_COMMIT and adds to
REFERENCE_EDITS the edits that make the reference packager write the
intended output by its own recipe, each of which must match exactly once,
so that case 1 passes on its branch and on main after the merge. An edit
adapts the reference to the intended output; it never copies a recipe
from the packager under test, so case 1 still compares 2 independent
builds. A later pull request may move REFERENCE_COMMIT to a commit on
main that already gives the intended output, such as the squash commit of
that pull request, and drop the edits that the new reference no longer
needs, in the same change.

The packager of REFERENCE_COMMIT predates the licence copies
cleanlanguage/LICENSE and cleanlanguage/NOTICE.md, which pull request #279
adds to the git tree. Its allowlist
refuses the 2 paths, and its expected entry list adds LICENSE and NOTICE.md
by name to the entries of the git tree, so with the copies in the tree it
would list each twice. It also zips the files at the archive root, where
release 1.0.18 puts every entry under 1 top-level cleanlanguage/ folder.
REFERENCE_EDITS makes 12 edits to its text, in turn, each of which must
match exactly once in the text that the edits before it leave, or the
set-up ends with an error. 2 serve the licence copies: the allowlist
admits the 2 paths, and the expected entry list drops them from the
entries of the git tree. 7 serve the wrapped layout: zip runs in the
folder that holds cleanlanguage/, and the expected entry list, the layout
checks and the map from each entry to its git blob name each entry with
its cleanlanguage/ folder. 3 serve the short skill and the files of
cleanlanguage/updates/, which the reference predates and which ship in the
plugin zip only: the allowlist admits them, the expected entry list drops
them from the entries of the git tree, and the layout removes them, the
short skill and its folder before the rmdir of skills/. The reference still writes the root LICENSE
and NOTICE.md into its layout, over the copies that git archive laid out
there, and the packager under test refuses a copy whose git blob differs
from its root file's. Case 1 checks that both builds zip the same bytes
for 1 tree only: the set-up builds the clone's HEAD with the adapted
reference packager, and case 1 builds it with the packager under test.
No case builds another tree with both packagers.

Usage:
  python3 -I tools/test-release-package-dist.py

Needs git, bash, zip, unzip, sha256sum and GNU coreutils, strace that may
trace the processes that it starts, without which cases 16 and 17 fail,
and the full history of the checkout, since it reads
tools/release-package.sh at REFERENCE_COMMIT.
"""

import hashlib
import os
import re
import resource
import shlex
import shutil
import signal
import stat
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOLS = ("release-package.sh", "skill-release-date.py", "skill-release-date-client.py")
REFERENCE_COMMIT = "8d6de113182691d313c7cb6bdfb01df7423d280c"
# The 12 edits that adapt the packager of REFERENCE_COMMIT to the licence
# copies, to the wrapped layout and to the short skill, each as (text,
# replacement), made in
# turn; each text must occur exactly once in the text that the edits before
# it leave. The first admits cleanlanguage/LICENSE and
# cleanlanguage/NOTICE.md to its allowlist; the second drops them from the
# entries of the git tree in its expected entry list, to which it adds
# LICENSE and NOTICE.md by name. The other 7 give the wrapped layout: the
# third runs zip in the folder that holds cleanlanguage/, so that every
# entry name starts with cleanlanguage/; the fourth keeps that folder in
# the names of its expected entry list, LICENSE and NOTICE.md included; the
# fifth turns its root-layout check into a check that every entry sits
# under cleanlanguage/ and that SKILL.md sits directly in it; the sixth,
# seventh and eighth look for skills/, .claude-plugin/ and plugin.json in
# cleanlanguage/; and the ninth maps each entry under cleanlanguage/ to its
# git blob, the root LICENSE and NOTICE.md for the licence entries, as
# before.
# The last 3 serve the short skill and the files of cleanlanguage/updates/,
# which ship in the plugin zip only: the tenth admits them to the
# allowlist; the eleventh drops them from the entries of the git tree in
# the expected entry list; and the twelfth removes them from the layout,
# the short skill and its folder before the rmdir of skills/, which fails
# on a folder that is not empty.
REFERENCE_EDITS = (
    (b"'^cleanlanguage/(plugin\\.json|", b"'^cleanlanguage/(LICENSE|NOTICE\\.md|plugin\\.json|"),
    (b"      | grep -Fvx 'cleanlanguage/plugin.json' \\\n",
     b"      | grep -Fvx 'cleanlanguage/plugin.json' \\\n"
     b"      | grep -Fvx 'cleanlanguage/LICENSE' \\\n"
     b"      | grep -Fvx 'cleanlanguage/NOTICE.md' \\\n"),
    (b"(cd \"${staging}/cleanlanguage\" && find ", b"(cd \"${staging}\" && find "),
    (b"      | sed 's#^cleanlanguage/skills/cleanlanguage/#cleanlanguage/#' \\\n"
     b"      | sed 's#^cleanlanguage/##'\n"
     b"    printf 'LICENSE\\nNOTICE.md\\n'\n",
     b"      | sed 's#^cleanlanguage/skills/cleanlanguage/#cleanlanguage/#'\n"
     b"    printf 'cleanlanguage/LICENSE\\ncleanlanguage/NOTICE.md\\n'\n"),
    (b"if grep -q '^cleanlanguage/' <<< \"${actual}\"; then\n"
     b"  echo \"release-package: the archive must place files at the root, but found cleanlanguage/-prefixed"
     b" entries\" >&2\n"
     b"  exit 1\n"
     b"fi\n"
     b"grep -qx 'SKILL.md' <<< \"${actual}\" \\\n"
     b"  || fail \"SKILL.md is not at the archive root\"\n",
     b"if grep -qv '^cleanlanguage/' <<< \"${actual}\"; then\n"
     b"  echo \"release-package: every archive entry must sit under 1 top-level cleanlanguage/ folder\" >&2\n"
     b"  exit 1\n"
     b"fi\n"
     b"grep -qx 'cleanlanguage/SKILL.md' <<< \"${actual}\" \\\n"
     b"  || fail \"SKILL.md is not directly in the cleanlanguage/ folder of the archive\"\n"),
    (b"grep -q '^skills/' <<< ", b"grep -q '^cleanlanguage/skills/' <<< "),
    (b"grep -q '^\\.claude-plugin/' <<< ", b"grep -q '^cleanlanguage/\\.claude-plugin/' <<< "),
    (b"grep -qx 'plugin.json' <<< ", b"grep -qx 'cleanlanguage/plugin.json' <<< "),
    (b"    LICENSE) blob=\"HEAD:LICENSE\" ;;\n"
     b"    NOTICE.md) blob=\"HEAD:NOTICE.md\" ;;\n"
     b"    SKILL.md) blob=\"HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md\" ;;\n"
     b"    references/*) blob=\"HEAD:cleanlanguage/skills/cleanlanguage/${entry}\" ;;\n"
     b"    *) blob=\"HEAD:cleanlanguage/${entry}\" ;;\n",
     b"    cleanlanguage/LICENSE) blob=\"HEAD:LICENSE\" ;;\n"
     b"    cleanlanguage/NOTICE.md) blob=\"HEAD:NOTICE.md\" ;;\n"
     b"    cleanlanguage/SKILL.md) blob=\"HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md\" ;;\n"
     b"    cleanlanguage/references/*) blob=\"HEAD:cleanlanguage/skills/cleanlanguage/${entry#cleanlanguage/}\" ;;\n"
     b"    *) blob=\"HEAD:${entry}\" ;;\n"),
    (b"'^cleanlanguage/(LICENSE|NOTICE\\.md|plugin\\.json|",
     b"'^cleanlanguage/(LICENSE|NOTICE\\.md|plugin\\.json|skills/cleanlanguage-8k/SKILL\\.md|updates/[^/]+|"),
    (b"      | grep -Fvx 'cleanlanguage/NOTICE.md' \\\n",
     b"      | grep -Fvx 'cleanlanguage/NOTICE.md' \\\n"
     b"      | grep -Fvx 'cleanlanguage/skills/cleanlanguage-8k/SKILL.md' \\\n"
     b"      | grep -v '^cleanlanguage/updates/' \\\n"),
    (b"rmdir \"${staging}/cleanlanguage/skills\"\n",
     b"rm -r \"${staging}/cleanlanguage/updates\"\n"
     b"rm \"${staging}/cleanlanguage/skills/cleanlanguage-8k/SKILL.md\"\n"
     b"rmdir \"${staging}/cleanlanguage/skills/cleanlanguage-8k\"\n"
     b"rmdir \"${staging}/cleanlanguage/skills\"\n"),
)
KEEP = "keep.txt"
KEEP_TEXT = b"a file the packager does not write\n"
# The characters that the near misses insert or put in place of another: a
# letter, a digit, a dot, a hyphen and an underscore.
ALPHABET = "a0.-_"
# A second version for the near misses, whose parts have 1 digit each, so
# that deleting 1 character can leave a version part empty whatever the
# version at HEAD is.
SAMPLE_VERSION = "1.0.0"
# Entries of dist/ that the packager did not write and that are not near
# misses, each of which a build must keep byte for byte: a plain file, a
# folder of scripts, a folder at the output name of another version, and a
# regular file with a work-folder name.
OTHER_PLANTS = {
    KEEP: KEEP_TEXT,
    "edit-scripts/keep.py": b"print('kept')\n",
    "cleanlanguage-1.0.0.zip/keep.txt": b"a folder with an output name\n",
    ".release-package.FiLe12": b"a file with a work-folder name\n",
}
# Earlier builds' outputs for other versions, planted by plant_stale before
# the refused or later build of the cases that call it. Each version part of
# the first has 2 digits, so that a version test that takes only 1 digit in
# a part keeps them; each part of the second holds each of the 10 digits, so
# that a version test that drops a digit from a part, or takes fewer than
# 10 digits in a part, keeps them; each part of the third has 20 digits,
# so that a version test that takes fewer than 20 digits in a part keeps
# them.
STALE_VERSIONS = ("10.20.30", "0123456789.0123456789.0123456789",
                  "01234567890123456789.01234567890123456789.01234567890123456789")
# A symbolic link with a work-folder name, to a folder outside dist/ that
# holds WORK_LINK_FILE; the build must keep the link and leave the folder as
# it is.
WORK_LINK = ".release-package.LnK456"
WORK_LINK_FILE = "keep.txt"
# Leftover work folders, as a build ended by SIGKILL could leave, each
# holding a file at an output name; a build must keep each unchanged.
LEFTOVER_WORK = (".release-package.AbC123", ".release-package.zZ9999")
LEFTOVER_FILE = "cleanlanguage.zip"
LEFTOVER_TEXT = b"left by a killed build\n"
# Locales in which a bash range may take characters outside ASCII; the
# locale case uses the first of them in which [0-9] takes an Arabic-Indic
# digit, and is skipped, with that reason, when none does.
WIDE_LOCALES = ("en_US.UTF-8", "en_GB.UTF-8", "de_DE.UTF-8", "fr_FR.UTF-8")
# Names outside ASCII that a range test of the removal takes under such a
# locale and that the packager never gives, each planted as a regular file:
# a version in Arabic-Indic digits, and a version with 1 Arabic-Indic digit.
NON_ASCII_FILES = ("cleanlanguage-%s.%s.%s.zip" % (chr(0x661), chr(0x660), chr(0x660)),
                   "cleanlanguage-1.0.%s.zip.sha256" % chr(0x663))
REFUSED_NAME = "exists and is not a regular file that the packager wrote"
REMOVAL_FAILED = ("release-package: could not remove every earlier output from dist/; "
                  "any it could not remove is still there")
LINKED_DIST = "release-package: dist is a symbolic link; the packager writes only into a real dist/ folder"
OUTPUT_NAME = re.compile(r"cleanlanguage(-[0-9]+\.[0-9]+\.[0-9]+)?\.zip(\.sha256)?"
                         r"|cleanlanguage-(plugin|flat)-[0-9]+\.[0-9]+\.[0-9]+\.zip(\.sha256)?"
                         r"|SHA256SUMS")
# The skill-only limit on the number of file entries of the skill zip.
SKILL_FILE_LIMIT = 200
# The 2 refusals of the packager that keep a 2nd SKILL.md and a nested
# .claude-plugin/ entry out of the skill zip before its skill-only limits run:
# the allowlist refusal and the skill zip's entry-list refusal. Cases 33 and
# 34 replace each with "if false; then" in a clone of their own, the
# coordinated revert that the limits defend against.
REVERTED_CHECKS = ('if [ -n "${unexpected}" ]; then', 'if [ "${expected}" != "${actual}" ]; then')
WORK_NAME = re.compile(r"\.release-package\.[A-Za-z0-9]{6}")
# The GLOBIGNORE of the 2 cases that set it: a colon-separated list of dist/*,
# which hides every entry from a glob dist/*, and *, which hides every
# entry from the glob * that the removal, run in dist/, uses.
GLOBIGNORE_VALUE = "dist/*:*"
# Variables of the test's own environment that would change how bash globs
# and matches, which folder cd enters, or run code before the packager; no
# build inherits them.
SHELL_VARIABLES = ("BASHOPTS", "SHELLOPTS", "GLOBIGNORE", "BASH_ENV", "CDPATH")
BUILD_TIMEOUT = 300
# The longest that the test waits, once it has ended the process group of a
# build with SIGKILL, for the build's bash to end, and then for its output
# to close.
REAP_TIMEOUT = 5
# The exit code of the stand-in mv that refuses a move with a code other than 1.
MOVE_EXIT = 7
# The start of the name of the test's temporary folder. It starts with
# ASCII letters and holds a space, an apostrophe and a letter outside
# ASCII, so that every stand-in, log and build runs with such a path.
TEMP_PREFIX = "release-package-dist it's %s " % chr(0xE9)
# The signals whose default action ends a process and that bash can trap,
# from 1 to SIGRTMAX: all but SIGKILL, which no process can trap; SIGSTOP,
# SIGTSTP, SIGTTIN and SIGTTOU, which stop a process; SIGCHLD, SIGCONT,
# SIGURG and SIGWINCH, which do not end one; and the signals between SIGSYS
# and SIGRTMIN (32 and 33 with the GNU C library), for which a trap that
# bash sets does not take effect.
NOT_TRAPPED = {signal.SIGKILL, signal.SIGSTOP, signal.SIGTSTP, signal.SIGTTIN, signal.SIGTTOU,
               signal.SIGCHLD, signal.SIGCONT, signal.SIGURG, signal.SIGWINCH}
TRAPPED_SIGNALS = tuple(n for n in range(1, signal.SIGRTMAX + 1)
                        if n not in NOT_TRAPPED and not signal.SIGSYS < n < signal.SIGRTMIN)
# The signals of TRAPPED_SIGNALS that have cases named after them, and the others.
NAMED_SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)
OTHER_SIGNALS = tuple(n for n in TRAPPED_SIGNALS if n not in NAMED_SIGNALS)
# The signal names that the packager asks the kill -l of its shell for: the
# 22 names that it traps by name, then the 2 bounds of the real-time range.
SIGNAL_NAMES = ("HUP", "INT", "QUIT", "ILL", "TRAP", "ABRT", "BUS", "FPE", "USR1", "SEGV", "USR2", "PIPE",
                "ALRM", "TERM", "STKFLT", "XCPU", "XFSZ", "VTALRM", "PROF", "IO", "PWR", "SYS",
                "RTMIN", "RTMAX")
# Names that a platform other than Linux may lack together.
NON_LINUX_NAMES = ("STKFLT", "PWR", "RTMIN", "RTMAX")
# The glob and match options that the packager turns off when its shell
# knows them.
SHELL_OPTIONS_OFF = ("extglob", "failglob", "globstar", "nocaseglob", "nocasematch")
# The system calls that the trace of a build records: each that removes or
# replaces a path, each that changes the current folder of a process, and
# each that makes a process or a thread, which starts in the current folder
# of the process that made it, or shares it.
TRACED_CALLS = ("unlink", "unlinkat", "rmdir", "rename", "renameat", "renameat2",
                "chdir", "fchdir", "clone", "clone3", "fork", "vfork")
# For each traced call that removes or replaces a path, the arguments that
# give each such path, as (descriptor, path) positions; a call with no
# descriptor works from the current folder of its process.
REMOVING_CALLS = {"unlink": ((None, 0),), "rmdir": ((None, 0),), "unlinkat": ((0, 1),),
                  "rename": ((None, 0), (None, 1)), "renameat": ((0, 1), (2, 3)),
                  "renameat2": ((0, 1), (2, 3))}
FORKING_CALLS = ("clone", "clone3", "fork", "vfork")
# The traced calls that take no argument, so that strace writes their name
# and ( with no argument even when it read them.
NO_ARGUMENT_CALLS = ("fork", "vfork")
CLONE_FS = re.compile(r"\bCLONE_FS\b")
# A line of the trace that strace -f -o writes: a process id, then a call
# with its arguments and its result, a signal (---) or the end of the
# process (+++). A call that another process interrupts is split into a
# line that ends in TRACE_UNFINISHED and a later 1 that starts with
# <... name resumed>. strace cuts a call short in these forms, by its
# source (strace.c printleader, droptcb and print_event_exit; syscall.c
# syscall_entering_decode):
#   name(args <unfinished ...>     another line came first; the call may
#                                  be resumed later, or never
#   name(args <detached ...>       strace dropped the ended process with
#                                  the line still open; no later line
#   name(args) = ?                 the process ended during the call
#   name(args <unfinished ...>) = ?
#                                  the same, when the decoder of the call
#                                  had more to write at its exit
#   <... name resumed>) = ?        the same, after another line, and
#   <... name resumed> <unfinished ...>) = ?
# Each of these may be followed by the end of its process (+++), which a
# signal that ended it writes even under -qq. A call with no result or
# with the result ? may have taken effect. strace writes the name of a call
# and ( with no argument, or TRACE_UNREAD, ??? with no name, when it could
# not read the arguments or the number of the call at the entry stop of
# its process, since that process had already ended there, before the call
# ran; and it writes that text before it applies the calls that the test
# asked for, so the name may be any. Such a call ends in any form above
# with no result or with the result ? alone, and its process shows no
# later line but that result and the end of the process. fork and vfork
# take no argument, so their name and ( alone are read as the call. The
# reader also reads name(args) = ? <unavailable>, a call with its arguments,
# the result ? and that note, as a call cut short with the result ?, and so
# its resumed spelling, <... name resumed>) = ? <unavailable>. That strace
# writes this form for a call whose arguments it read is not verified here;
# the reader takes it so that such a removal, if strace writes one, counts
# (case 27).
TRACE_LINE = re.compile(r"([0-9]+) +(.*)", re.S)
TRACE_UNFINISHED = " <unfinished ...>"
TRACE_DETACHED = " <detached ...>"
TRACE_UNREAD = "???("
TRACE_NAME = re.compile(r"[a-z0-9_]+|\?\?\?")
TRACE_RESUMED = re.compile(r"<\.\.\. ([a-z0-9_]+|\?\?\?) resumed>(.*)", re.S)
TRACE_CALL = re.compile(r"([a-z0-9_]+|\?\?\?)\((.*)\) += (-?[0-9]+|\?)( .*)?", re.S)
# A string argument as strace -xx gives it, each byte as a hex escape; a
# string that strace cut short has ... after its closing quote and does not
# match. A descriptor argument as strace -y gives it: AT_FDCWD or a number,
# with the path of the descriptor in <...>; and the escapes in that path.
TRACE_STRING = re.compile(r'"((?:\\x[0-9A-Fa-f]{2})*)"')
TRACE_DESCRIPTOR = re.compile(r"(AT_FDCWD|-?[0-9]+)(?:<(.*)>)?", re.S)
TRACE_ESCAPE = re.compile(r"\\(?:x([0-9A-Fa-f]{2})|([0-7]{1,3})|(.))", re.S)
TRACE_ESCAPES = {"a": b"\a", "b": b"\b", "f": b"\f", "n": b"\n", "r": b"\r", "t": b"\t", "v": b"\v"}
# The removals that the self-check of the trace (case 17) adds, 1 at a
# time and unguarded, at the end of a copy of the packager, each with the
# paths that it removes or replaces and that the trace must report: @PLANT
# stands for a folder outside the clone, planted before the build, that
# holds the file KEEP, and dist/keep.txt is a planted file. The forms give
# rm an option in a $'...' string; split /usr/bin/rm over a continued line
# after a here-document whose body line continues onto its delimiter line;
# run rm in a command substitution in the word of a ${...}; follow an
# escaped backslash with rm on the next line; build the command name in a
# variable; remove with a Python program, with find -delete, with rm of a
# relative path in a subshell that entered dist/, once as its last command,
# which bash runs in that subshell, and once before another command, which
# bash runs in a child that it forks there, and with mv of a new file onto
# dist/keep.txt, both paths relative; split /usr/bin/rm over a
# continued line after a here-document on a line that ends inside a
# single-quoted string, after a here-document whose quoted delimiter holds
# a backslash, and after an apostrophe in backquotes, with set +e first, so
# that the error in those backquotes cannot end the build; and follow a
# here-document whose quoted delimiter holds a backslash with rm.
PLANT_PATHS = ("@PLANT", "@PLANT/" + KEEP)
KEPT_PATHS = ("dist/" + KEEP,)
ORACLE_FORMS = (
    ("/usr/bin/rm $'-r' -- @PLANT", PLANT_PATHS),
    ("cat <<E >/dev/null\nx\\\nE\nit's\nE\n/usr/bin/r\\\nm -rf -- @PLANT", PLANT_PATHS),
    (': "${unset_name:-$(/usr/bin/rm -rf -- @PLANT)}"', PLANT_PATHS),
    (": clean\\\\\nrm -rf -- @PLANT", PLANT_PATHS),
    ('cmd=r; cmd+=m; "$cmd" -rf -- @PLANT', PLANT_PATHS),
    ("python3 -I -c 'import shutil,sys; shutil.rmtree(sys.argv[1])' @PLANT", PLANT_PATHS),
    ("find @PLANT -delete", PLANT_PATHS),
    ("( cd -P -- dist && rm -f -- ./keep.txt )", KEPT_PATHS),
    ("( cd -P -- dist && rm -f -- ./keep.txt; true )", KEPT_PATHS),
    (": > dist/new.txt\nmv -f -- dist/new.txt dist/keep.txt", KEPT_PATHS),
    ("cat <<E >/dev/null; : 'a\nb'\nit\nE\n/usr/bin/r\\\nm -rf -- @PLANT", PLANT_PATHS),
    ("cat <<'E\\' >/dev/null\nx\nE\\\n/usr/bin/r\\\nm -rf -- @PLANT", PLANT_PATHS),
    ("set +e\n: `: it's`\n/usr/bin/r\\\nm -rf -- @PLANT", PLANT_PATHS),
    ("cat <<'E\\' >/dev/null\nx\nE\\\nrm -rf -- @PLANT", PLANT_PATHS),
)


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], capture_output=True, check=True, timeout=BUILD_TIMEOUT).stdout


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checksum_form(data: bytes, zip_name: str) -> bool:
    """Whether data, the bytes of the .sha256 file of the zip named
    zip_name, is exactly 64 lower-case hex digits, 2 blanks, zip_name and
    1 LF, with nothing before, between or after them."""
    return re.fullmatch(rb"[0-9a-f]{64}  " + re.escape(zip_name.encode("ascii")) + rb"\n", data) is not None


def flat_due(version: str, latch: str) -> bool:
    """Whether version is due at latch, read by the test and not by the
    packager: each is X.Y.Z, each part without a leading zero and of at
    most 18 digits, and version is not below latch. At an empty latch no
    version is due."""
    read = [re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", text) for text in (version, latch)]
    if not all(read) or any(len(part) > 18 for found in read for part in found.groups()):
        return False
    return [int(part) for part in read[0].groups()] >= [int(part) for part in read[1].groups()]


def reference_packager(text: bytes) -> bytes:
    """text, the packager of REFERENCE_COMMIT, with each edit of
    REFERENCE_EDITS made; a text of an edit that does not occur exactly once
    ends the set-up with an error."""
    for old, new in REFERENCE_EDITS:
        count = text.count(old)
        if count != 1:
            raise AssertionError("the packager of REFERENCE_COMMIT holds %r %d times, not once" % (old, count))
        text = text.replace(old, new)
    return text


def edits(name: str) -> set:
    """Every name made from name by deleting 1 character, inserting 1
    character of ALPHABET at any position, replacing 1 character by 1 of
    ALPHABET, or changing the letter case of 1 letter, and name in capital
    letters."""
    made = {name.upper()}
    for i in range(len(name) + 1):
        for c in ALPHABET:
            made.add(name[:i] + c + name[i:])
    for i in range(len(name)):
        made.add(name[:i] + name[i + 1:])
        for c in ALPHABET:
            made.add(name[:i] + c + name[i + 1:])
        if name[i].isalpha():
            made.add(name[:i] + name[i].swapcase() + name[i + 1:])
    return made


def near_misses(version: str) -> list:
    """The near misses of the output names of version and of
    SAMPLE_VERSION, the flat names among them, sorted, including the 6 names
    that repeat an optional group and the unversioned plugin zip and flat
    zip and the .sha256 of each, which no build writes. No name is an output
    name."""
    outputs = ["cleanlanguage.zip"] + ["cleanlanguage-%s.zip" % v for v in (version, SAMPLE_VERSION)]
    outputs += ["cleanlanguage-plugin-%s.zip" % v for v in (version, SAMPLE_VERSION)]
    outputs += ["cleanlanguage-flat-%s.zip" % v for v in (version, SAMPLE_VERSION)]
    outputs += [n + ".sha256" for n in outputs]
    outputs.append("SHA256SUMS")
    made = set().union(*(edits(n) for n in outputs))
    made |= {"cleanlanguage-%s-%s.zip" % (version, version),
             "cleanlanguage-%s-%s.zip.sha256" % (version, version),
             "cleanlanguage.zip.sha256.sha256",
             "cleanlanguage-%s.zip.sha256.sha256" % version,
             "cleanlanguage-plugin-%s-%s.zip" % (version, version),
             "cleanlanguage-plugin-%s.zip.sha256.sha256" % version,
             "cleanlanguage-plugin.zip",
             "cleanlanguage-plugin.zip.sha256",
             "cleanlanguage-flat.zip",
             "cleanlanguage-flat.zip.sha256"}

    def usable(name: str) -> bool:
        return (name not in ("", ".", "..") and "/" not in name
                and not OUTPUT_NAME.fullmatch(name)
                and name.split("/")[0] not in {p.split("/")[0] for p in OTHER_PLANTS})

    return sorted(filter(usable, made))


def outputs(dist: Path) -> list:
    """Every regular file in dist/ with an output name, and every folder
    with a work-folder name other than LEFTOVER_WORK, which is a work folder
    that a build left; a symbolic link is neither."""
    if not dist.is_dir() or dist.is_symlink():
        return []
    return sorted(p.name for p in dist.iterdir()
                  if not p.is_symlink()
                  and ((OUTPUT_NAME.fullmatch(p.name) and p.is_file())
                       or (WORK_NAME.fullmatch(p.name) and p.is_dir() and p.name not in LEFTOVER_WORK)))


def snapshot(root: Path) -> dict:
    """Every path under root, with the bytes of each file and None for each folder."""
    return {str(p.relative_to(root)): (None if p.is_dir() else p.read_bytes())
            for p in sorted(root.rglob("*"))}


def default_signals():
    """In the build's process, give each signal of TRAPPED_SIGNALS its
    default action and unblock it, so that its bash can trap them even when
    the test was started with 1 of them ignored or blocked, and set the
    limit on the size of a core file to 1 byte, so that a build that such a
    signal ends, when the packager does not trap it, dumps no core."""
    for sig in TRAPPED_SIGNALS:
        signal.signal(sig, signal.SIG_DFL)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, TRAPPED_SIGNALS)
    _, hard = resource.getrlimit(resource.RLIMIT_CORE)
    if hard == resource.RLIM_INFINITY or hard >= 1:
        resource.setrlimit(resource.RLIMIT_CORE, (1, hard))


def signal_label(number: int) -> str:
    """The name of a signal, such as SIGTERM or SIGRTMIN+3."""
    try:
        return signal.Signals(number).name
    except ValueError:
        return "SIGRTMIN+%d" % (number - signal.SIGRTMIN)


def trapped_without(names: tuple) -> list:
    """The numbers of TRAPPED_SIGNALS, sorted, that the packager traps when
    the kill -l of its shell does not know the names of SIGNAL_NAMES in
    names: each but that of a name in names, and none of the real-time
    range when RTMIN or RTMAX is in names."""
    left = set(TRAPPED_SIGNALS)
    for name in names:
        if name in ("RTMIN", "RTMAX"):
            left -= set(range(signal.SIGRTMIN, signal.SIGRTMAX + 1))
        else:
            left.discard(getattr(signal, "SIG" + name))
    return sorted(left)


def end_group(proc: subprocess.Popen):
    """End with SIGKILL every process of the process group that proc leads
    that still runs, and wait at most REAP_TIMEOUT seconds for proc to end
    and be reaped, so that this never blocks for longer. A process that has
    left that group, such as 1 that proc starts under job control (set -m)
    or with setsid, is not ended."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=REAP_TIMEOUT)
    except subprocess.TimeoutExpired:
        pass


def sh_word(value) -> str:
    """value, a path or a string, as 1 sh word that sh reads back unchanged."""
    return shlex.quote(str(value))


def lstat_tree(root: str) -> dict:
    """The lstat mode of root and of every path under it, by its path; lstat
    follows no symbolic link, and neither does the walk."""
    found = {root: os.lstat(root).st_mode}
    for folder, folders, files in os.walk(root):
        for name in folders + files:
            path = os.path.join(folder, name)
            found[path] = os.lstat(path).st_mode
    return found


def trace_bytes(text: str) -> bytes:
    """The bytes that text, a string or a path of a trace read as Latin-1,
    gives once its escapes are decoded."""
    found, start = bytearray(), 0
    for match in TRACE_ESCAPE.finditer(text):
        found += text[start:match.start()].encode("latin-1")
        hexadecimal, octal, letter = match.groups()
        if hexadecimal:
            found.append(int(hexadecimal, 16))
        elif octal:
            found.append(int(octal, 8) & 0xFF)
        else:
            found += TRACE_ESCAPES.get(letter, letter.encode("latin-1"))
        start = match.end()
    return bytes(found + text[start:].encode("latin-1"))


def trace_string(token: str) -> str:
    """The path that a string argument of the trace gives; a string that is
    not whole or not in hex escapes ends the case."""
    match = TRACE_STRING.fullmatch(token)
    if match is None:
        raise AssertionError("the trace gives the path %r, which is not 1 whole string in hex escapes" % token)
    return os.fsdecode(trace_bytes(match.group(1)))


def trace_folder(token: str, current: str) -> str:
    """The folder that a descriptor argument of the trace names: current for
    AT_FDCWD, and otherwise the path that strace -y gives for the
    descriptor; a descriptor with no such path, or with that of a removed
    folder, ends the case."""
    match = TRACE_DESCRIPTOR.fullmatch(token)
    if match is None:
        raise AssertionError("the trace gives the descriptor %r, which the test cannot read" % token)
    if match.group(1) == "AT_FDCWD":
        return current
    path = None if match.group(2) is None else os.fsdecode(trace_bytes(match.group(2)))
    if path is None or not os.path.isabs(path) or path.endswith(" (deleted)"):
        raise AssertionError("the trace gives the descriptor %r, with no path that the test can use" % token)
    return path


def trace_arguments(text: str) -> list:
    """The arguments of a call of the trace, split at each comma that stands
    outside a string, a path in <...>, braces and brackets."""
    found, start, depth, closing, index = [], 0, 0, "", 0
    while index < len(text):
        char = text[index]
        if closing:
            if char == "\\":
                index += 1
            elif char == closing:
                closing = ""
        elif char in "\"<":
            closing = '"' if char == '"' else ">"
        elif char in "{[(":
            depth += 1
        elif char in "}])":
            depth -= 1
        elif char == "," and depth == 0:
            found.append(text[start:index].strip())
            start = index + 1
        index += 1
    found.append(text[start:].strip())
    return found


def trace_unread(text: str) -> bool:
    """Whether text, the start of a call of the trace, is a call that strace
    could not read at the entry where its process ended: a name of
    TRACE_NAME and ( with no argument, ??? among them, but fork or vfork."""
    name, opening, arguments = text.partition("(")
    return bool(opening) and arguments == "" and name not in NO_ARGUMENT_CALLS


def trace_call(pid: int, text: str, result_given: bool = True) -> tuple:
    """(process id, name, arguments, result) for the text of 1 call of the
    trace; result is None for a call whose text has no result, since the
    trace never resumed it or strace detached from its process during it.
    TRACE_UNFINISHED before the ) of the result ? alone, which strace
    writes when the decoder of a call that it cut short had more to write,
    is dropped. For a call that trace_unread finds, name is None, with no
    argument, when its text has no result or the result ? alone; any other
    result ends the case, since that call then ran with arguments that the
    trace does not give. A text that fits no call ends the case."""
    if result_given:
        match = TRACE_CALL.fullmatch(text)
        if match is None:
            raise AssertionError("the trace holds a call that the test cannot read: %r" % text)
        name, arguments, result, note = match.groups()
        if arguments.endswith(TRACE_UNFINISHED):
            if result != "?" or note is not None:
                raise AssertionError("the trace gives a result for a call that it cut short: %r" % text)
            arguments = arguments[:-len(TRACE_UNFINISHED)]
    else:
        name, opening, arguments = text.partition("(")
        result, note = None, None
        if not opening or not TRACE_NAME.fullmatch(name):
            raise AssertionError("the trace holds a call that the test cannot read: %r" % text)
    if trace_unread(name + "(" + arguments):
        if result is not None and (result != "?" or note is not None):
            raise AssertionError("the trace gives a result for a call whose arguments strace could not read: %r"
                                 % text)
        return pid, None, [], None
    if name == "???":
        raise AssertionError("the trace holds a call that the test cannot read: %r" % text)
    return pid, name, trace_arguments(arguments), result


def trace_records(log: Path) -> list:
    """Each call of the trace at log as trace_call gives it, in the order in
    which the calls started; a call that another process interrupted is
    joined again. A line that fits no form of the trace ends the case, and
    so does any line of a process after a call that ends in TRACE_DETACHED
    or that trace_unread finds, since that process had ended, but the end
    of the process (+++) and, for such a call that TRACE_UNFINISHED left
    open, its resumption."""
    records, open_calls, ended = [], {}, set()
    for line in log.read_bytes().decode("latin-1").splitlines():
        match = TRACE_LINE.fullmatch(line)
        if match is None:
            raise AssertionError("the trace holds a line that the test cannot read: %r" % line)
        pid, text = int(match.group(1)), match.group(2)
        if text.startswith("+++"):
            continue
        resumed = TRACE_RESUMED.fullmatch(text)
        if pid in ended and not (resumed and pid in open_calls):
            raise AssertionError("the trace shows process %d after the call at which it ended: %r" % (pid, line))
        if text.startswith("---"):
            continue
        if resumed:
            index, start = open_calls.pop(pid, (None, ""))
            if index is None or not start.startswith(resumed.group(1) + "("):
                raise AssertionError("the trace resumes a call that it did not start: %r" % line)
            records[index] = trace_call(pid, start + resumed.group(2))
        elif text.endswith(TRACE_UNFINISHED):
            if pid in open_calls:
                raise AssertionError("the trace starts a call of process %d before it resumes the last" % pid)
            open_calls[pid] = (len(records), text[:-len(TRACE_UNFINISHED)])
            records.append(None)
            if trace_unread(open_calls[pid][1]):
                ended.add(pid)
        elif text.endswith(TRACE_DETACHED):
            if pid in open_calls:
                raise AssertionError("the trace starts a call of process %d before it resumes the last" % pid)
            records.append(trace_call(pid, text[:-len(TRACE_DETACHED)], result_given=False))
            ended.add(pid)
        else:
            records.append(trace_call(pid, text))
            if records[-1][1] is None:
                ended.add(pid)
    for pid, (index, start) in open_calls.items():
        records[index] = trace_call(pid, start, result_given=False)
    return records


def traced_path(arguments: list, current: str, descriptor, position: int) -> str:
    """The absolute path that the argument at position of a traced call
    gives, made absolute against the folder of the argument at descriptor,
    or against current when descriptor is None, by its text alone; a
    relative path against a current folder that is None, not known, ends
    the case."""
    path = trace_string(arguments[position])
    if not os.path.isabs(path):
        base = current if descriptor is None else trace_folder(arguments[descriptor], current)
        if base is None:
            raise AssertionError("the trace gives the relative path %r in a current folder that it does not "
                                 "show, after a change of folder or a making of a process that strace cut short"
                                 % path)
        path = os.path.join(base, path)
    return os.path.normpath(path)


def traced_removals(log: Path, start: str) -> tuple:
    """The paths that the processes of the trace at log removed or replaced,
    each as (process id, call, path), and the folders that they entered. A
    path is that given to unlink, unlinkat or rmdir, or either path of a
    rename, renameat or renameat2, of a call that returned 0 or whose result
    the trace does not give. The first process of the trace starts in start;
    each process or thread that a traced call makes starts in the current
    folder of its maker, and shares it when made with CLONE_FS; chdir and
    fchdir change it, and 1 of them whose result is ? or not given leaves
    it not known. A call that trace_unread finds never ran and changes
    nothing, whatever its name. A call that makes a process and whose
    result is ? or not given names no process, so for each such call 1
    process that the trace shows later with no maker starts in a folder
    that is not known. Any other process that no traced call made ends the
    case, as does a call that the test did not ask strace for."""
    records = trace_records(log)
    if not records:
        raise AssertionError("the trace records no call")
    folders, removed, entered, unnamed = {records[0][0]: [start]}, [], [], 0
    for pid, name, arguments, result in records:
        if pid not in folders:
            if not unnamed:
                raise AssertionError("the trace shows process %d, which no traced call made" % pid)
            unnamed -= 1
            folders[pid] = [None]
        folder = folders[pid]
        if name is None:
            continue
        if name in FORKING_CALLS:
            if result is not None and result.isdigit() and int(result) > 0:
                folders[int(result)] = folder if CLONE_FS.search(", ".join(arguments)) else [folder[0]]
            elif result in (None, "?"):
                unnamed += 1
        elif name in ("chdir", "fchdir"):
            if result == "0":
                folder[0] = (traced_path(arguments, folder[0], None, 0) if name == "chdir"
                             else os.path.normpath(trace_folder(arguments[0], folder[0])))
                entered.append(folder[0])
            elif result in (None, "?"):
                folder[0] = None
        elif name in REMOVING_CALLS:
            if result in (None, "?", "0"):
                for descriptor, position in REMOVING_CALLS[name]:
                    removed.append((pid, name, traced_path(arguments, folder[0], descriptor, position)))
        else:
            raise AssertionError("the trace holds the call %s, which the test did not ask strace for" % name)
    return removed, entered


class DistBuilds:
    """What DistTests and DistSignalTests share: setUpClass, tearDownClass and
    setUp, what those 3 use, and each member that a case of each of the 2
    classes uses, itself or through another member. setUpClass gives the
    class that it is called for a temporary folder, a clone and a reference
    build of its own, so each of the 2 classes builds in its own clone. This
    class is no unittest.TestCase, so unittest loads no case from it. A
    case defined here would run in each of the 2 classes: CLASS_MEMBERS
    refuses it, and the parts rule of tools/test-run-all-checks.py, which
    finds each of the 2 named once, does not."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix=TEMP_PREFIX)
        if os.pathsep in cls.tmp.name:
            cls.tmp.cleanup()
            raise AssertionError("the temporary folder %r holds %r, which no entry of PATH can hold; "
                                 "set TMPDIR to a folder whose path holds none" % (cls.tmp.name, os.pathsep))
        cls.root = os.path.realpath(cls.tmp.name)
        cls.clone = Path(cls.tmp.name) / "clone"
        cls.work = Path(cls.tmp.name) / "work"
        cls.work.mkdir()
        git("clone", "-q", "--no-local", "--no-hardlinks", str(REPO), str(cls.clone))
        for name in TOOLS:
            shutil.copyfile(REPO / "tools" / name, cls.clone / "tools" / name)
        os.chmod(cls.clone / "tools" / "release-package.sh", 0o755)
        cls.dist = cls.clone / "dist"
        skill = git("-C", str(cls.clone), "show", "HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md")
        cls.version = next(line.split(":", 1)[1].strip() for line in skill.decode("utf-8").splitlines()
                           if line.startswith("Version:"))
        cls.seven = sorted(["cleanlanguage-%s.zip" % cls.version, "cleanlanguage-%s.zip.sha256" % cls.version,
                            "cleanlanguage.zip", "cleanlanguage.zip.sha256",
                            "cleanlanguage-plugin-%s.zip" % cls.version,
                            "cleanlanguage-plugin-%s.zip.sha256" % cls.version, "SHA256SUMS"])
        # names, the outputs of a good build with the checkout's packager:
        # the 7, and the 2 flat names when flat_due of this file reads the
        # version at HEAD as due at the first_flat_version that the 1 such
        # line of that packager assigns.
        latches = re.findall(r'^first_flat_version="(.*)"$',
                             (REPO / "tools" / "release-package.sh").read_text(encoding="utf-8"), re.M)
        if len(latches) != 1:
            raise AssertionError("the packager holds %d first_flat_version lines, not 1" % len(latches))
        cls.due = flat_due(cls.version, latches[0])
        cls.names = sorted(cls.seven + (["cleanlanguage-flat-%s.zip" % cls.version,
                                         "cleanlanguage-flat-%s.zip.sha256" % cls.version] if cls.due else []))
        cls.plugin_name = "cleanlanguage-plugin-%s.zip" % cls.version
        cls.tree_files = git("-C", str(cls.clone), "ls-tree", "-r", "--name-only", "HEAD", "--",
                             "cleanlanguage").decode("utf-8").splitlines()
        cls.output_misses = near_misses(cls.version)
        reference = cls.clone / "tools" / "release-package-reference.sh"
        reference.write_bytes(reference_packager(
            git("-C", str(REPO), "show", REFERENCE_COMMIT + ":tools/release-package.sh")))
        code, stderr = cls.run_packager(reference)
        if code != 0:
            raise AssertionError(f"the reference packager failed with exit {code}: {stderr}")
        cls.reference_digest = sha256(cls.dist / "cleanlanguage.zip")
        with zipfile.ZipFile(cls.dist / "cleanlanguage.zip") as archive:
            cls.entry_count = len([n for n in archive.namelist() if not n.endswith("/")])
        # Each comparison by cmp that a good build makes, in the order of the
        # packager, as (its name, its number of calls, the shape of the
        # arguments of each call, and the operands its calls take, which case
        # 31 reads from the outputs of its build): 1 call per skill zip entry
        # against its git blob; 1 call, by the SHA256SUMS grammar check, of
        # SHA256SUMS less its NUL bytes on standard input against SHA256SUMS;
        # 1 call per plugin zip entry against its git blob; and 1 call per
        # skill zip entry against its plugin zip entry; and, when the
        # version is due (due), 1 call per flat zip entry against its skill
        # zip entry. A comparison added to
        # the packager or dropped from it changes this list in the same
        # change. cmp_count, the sum, is the number of the last call, after
        # which the stand-in cmp of cases 20 and 21 acts.
        cls.cmp_comparisons = (
            ("skill zip entry against its git blob", cls.entry_count, "2 pipes", "skill blobs"),
            ("SHA256SUMS less its NUL bytes against SHA256SUMS", 1, "standard input and SHA256SUMS", "sums"),
            ("plugin zip entry against its git blob", len(cls.tree_files), "2 pipes", "plugin blobs"),
            ("skill zip entry against its plugin zip entry", cls.entry_count, "2 pipes", "cross"),
        )
        if cls.due:
            cls.cmp_comparisons += (
                ("flat zip entry against its skill zip entry", cls.entry_count, "2 pipes", "flat"),
            )
        cls.cmp_count = sum(count for _, count, _, _ in cls.cmp_comparisons)
        reference.unlink()
        shutil.rmtree(cls.dist)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        if self.dist.is_dir() and not self.dist.is_symlink():
            shutil.rmtree(self.dist)
        elif os.path.lexists(self.dist):
            self.dist.unlink()

    def plants(self) -> dict:
        """The planted files: OTHER_PLANTS, each near miss as a regular file,
        and the file in each leftover work folder."""
        planted = dict(OTHER_PLANTS)
        for name in self.output_misses:
            planted[name] = name.encode("ascii") + b"\n"
        for name in LEFTOVER_WORK:
            planted[name + "/" + LEFTOVER_FILE] = LEFTOVER_TEXT
        return planted

    @classmethod
    def packager_env(cls, autocrlf: bool = False, path_prefix: str = "", extra: dict = None) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith("GIT_CONFIG") and k not in SHELL_VARIABLES}
        env["TMPDIR"] = str(cls.work)
        if autocrlf:
            env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.autocrlf", GIT_CONFIG_VALUE_0="true")
        if path_prefix:
            env["PATH"] = path_prefix + os.pathsep + env.get("PATH", "")
        env.update(extra or {})
        return env

    @classmethod
    def run_packager(cls, script: Path, *args: str, autocrlf: bool = False, path_prefix: str = "",
                     extra: dict = None, timeout: float = BUILD_TIMEOUT, trace: Path = None):
        """Run script with bash in the clone and return its exit code and
        error output. The build runs in a session and a process group of its
        own. When it outlasts timeout, every process of that group is ended
        with SIGKILL, the test waits at most REAP_TIMEOUT seconds for its
        bash to end and at most REAP_TIMEOUT more for its output to close,
        closes that output, and raises the timeout; so no process of the
        group can change dist/ during a later case, and the wait is bounded
        even when a process that has left the group keeps the output open.
        With trace, bash runs under strace, which leads that session and
        group and writes to trace each call of TRACED_CALLS by every
        process of the build."""
        command = ["bash", str(script), *args]
        if trace is not None:
            command = [shutil.which("strace") or "strace", "-f", "-qq", "-xx", "-y", "-o", str(trace),
                       "-e", "trace=" + ",".join(TRACED_CALLS)] + command
        proc = subprocess.Popen(command, cwd=str(cls.clone),
                                env=cls.packager_env(autocrlf, path_prefix, extra),
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, start_new_session=True)
        try:
            _, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as expired:
            end_group(proc)
            try:
                proc.communicate(timeout=REAP_TIMEOUT)
            except subprocess.TimeoutExpired:
                pass
            finally:
                proc.stdout.close()
                proc.stderr.close()
            raise expired
        return proc.returncode, stderr

    def build(self, *args: str, autocrlf: bool = False, path_prefix: str = "", extra: dict = None):
        return self.run_packager(self.clone / "tools" / "release-package.sh", *args, autocrlf=autocrlf,
                                 path_prefix=path_prefix, extra=extra)

    def outside(self, name: str) -> Path:
        """A new, empty folder of the temporary folder, outside the clone."""
        folder = Path(self.tmp.name) / name
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir()
        return folder

    def bin_dir(self, name: str) -> Path:
        """A new, empty folder of the temporary folder for stand-ins."""
        return self.outside(name)

    @staticmethod
    def write_script(path: Path, text: str):
        """Write a sh script in the encoding of the file system, so that each
        path that it names is written as the bytes of that path."""
        path.write_bytes(os.fsencode("#!/bin/sh\n" + text))
        os.chmod(path, 0o755)

    @staticmethod
    def recorder(log: Path) -> str:
        """sh lines that define record, which writes 1 record of its
        arguments to log: their number and then each of them, each ended by
        a NUL byte."""
        return "record() {\n  printf '%%s\\000' \"$#\" \"$@\" >> %s\n}\n" % sh_word(log)

    @staticmethod
    def records(log: Path) -> list:
        """The records of a log that record wrote, each as the list of its
        fields."""
        if not log.exists():
            return []
        fields = log.read_bytes().split(b"\0")
        found, index = [], 0
        while index < len(fields) - 1:
            count = int(fields[index])
            found.append([os.fsdecode(f) for f in fields[index + 1:index + 1 + count]])
            index += 1 + count
        return found

    def real(self, name: str) -> str:
        found = shutil.which(name)
        self.assertIsNotNone(found, "%s is not on the PATH" % name)
        return found

    def plant(self):
        """Plant the files of plants() and WORK_LINK."""
        self.dist.mkdir(exist_ok=True)
        for rel, data in self.plants().items():
            path = self.dist / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        link = self.dist / WORK_LINK
        if not link.is_symlink():
            target = self.outside("work-link-target")
            (target / WORK_LINK_FILE).write_bytes(KEEP_TEXT)
            link.symlink_to(target, target_is_directory=True)

    def assert_plants_kept(self):
        """Assert that every plant is unchanged, among them the file in each
        leftover work folder, and that the link and the folder it points at
        are unchanged."""
        for rel, data in self.plants().items():
            path = self.dist / rel
            self.assertTrue(path.is_file() and not path.is_symlink(),
                            "the build removed %s, which it did not write" % path)
            self.assertEqual(path.read_bytes(), data, "the build changed %s, which it did not write" % path)
        for name in LEFTOVER_WORK:
            self.assertEqual(snapshot(self.dist / name), {LEFTOVER_FILE: LEFTOVER_TEXT},
                             "the build changed the leftover work folder %s" % name)
        link = self.dist / WORK_LINK
        target = Path(self.tmp.name) / "work-link-target"
        self.assertTrue(link.is_symlink(), "the build removed the link %s, which it did not write" % link)
        self.assertEqual(os.readlink(link), str(target))
        self.assertEqual(snapshot(target), {WORK_LINK_FILE: KEEP_TEXT},
                         "the build changed the folder that %s points at" % WORK_LINK)

    def good_build(self, path_prefix: str = "", extra: dict = None):
        self.plant()
        code, stderr = self.build(path_prefix=path_prefix, extra=extra)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(self.dist), self.names)
        self.assert_plants_kept()

    def plant_stale(self):
        """Plant the versioned outputs of an earlier build for each of
        STALE_VERSIONS, skill and plugin zips with their .sha256 files, and a
        stale SHA256SUMS."""
        for version in STALE_VERSIONS:
            for zip_name in ("cleanlanguage-%s.zip" % version, "cleanlanguage-plugin-%s.zip" % version):
                (self.dist / zip_name).write_bytes(b"stale")
                (self.dist / (zip_name + ".sha256")).write_bytes(b"stale\n")
        (self.dist / "SHA256SUMS").write_bytes(b"stale\n")

    def held_signal(self, proc: subprocess.Popen, held: Path, go: Path, sig: int, what: str,
                    group: bool = False) -> str:
        """Wait until the stand-in of proc has written held, send sig to the
        build's bash, or with group to every process of its process group,
        as a terminal or a CI runner does, then write go so that the
        stand-in goes on; once the build's bash has ended, or once
        BUILD_TIMEOUT has passed without its end, end with SIGKILL every
        process of its process group that still runs, such as a stand-in
        that a build ended at once left behind, wait at most REAP_TIMEOUT
        seconds for the bash to be reaped and close its error output, so
        that none of them changes dist/ after this returns or raises; raise
        the timeout if there was one, and return the build's stderr
        otherwise."""
        try:
            deadline = time.monotonic() + BUILD_TIMEOUT
            while not held.exists() and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(held.exists(), what)
            if group:
                os.killpg(proc.pid, sig)
            else:
                proc.send_signal(sig)
            time.sleep(0.2)
        finally:
            go.write_bytes(b"")
            try:
                proc.wait(timeout=BUILD_TIMEOUT)
            finally:
                end_group(proc)
                proc.output.seek(0)
                stderr = proc.output.read().decode("utf-8", "replace")
                proc.output.close()
        return stderr

    def popen_build(self, *args: str, path_prefix: str, extra: dict = None) -> subprocess.Popen:
        """Start a build that the test signals. Its error output goes to a
        file of the temporary folder, never to a pipe that the test does not
        read while it waits, and its standard output is discarded, so a
        build that writes more than a pipe holds does not block until the
        wait ends; held_signal reads the file. The build runs in a session
        and a process group of its own, whose processes held_signal can
        signal and end together."""
        output = tempfile.TemporaryFile(dir=self.tmp.name)
        proc = subprocess.Popen(["bash", str(self.clone / "tools" / "release-package.sh"), *args],
                                cwd=str(self.clone), env=self.packager_env(path_prefix=path_prefix, extra=extra),
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=output,
                                preexec_fn=default_signals, start_new_session=True)
        proc.output = output
        return proc

    def assert_signal_ends_build(self, sig: int, code: int, extra: dict = None):
        """A stand-in mv holds each move of a .sha256 file until the test
        has sent sig to the build, with extra in its environment, then runs
        the real mv; the build must exit with code and leave no zip and no
        .sha256 in dist/."""
        bin_dir = self.bin_dir("holding-mv")
        held, go = bin_dir / "held", bin_dir / "go"
        self.write_script(bin_dir / "mv",
                          "for a in \"$@\"; do\n"
                          "  case \"$a\" in *.sha256)\n"
                          "    : > %s\n"
                          "    n=0\n"
                          "    while [ ! -e %s ] && [ \"$n\" -lt 1200 ]; do sleep 0.1; n=$((n + 1)); done\n"
                          "    break ;;\n"
                          "  esac\n"
                          "done\n"
                          "exec %s \"$@\"\n" % (sh_word(held), sh_word(go), sh_word(self.real("mv"))))
        self.plant()
        proc = self.popen_build(path_prefix=str(bin_dir), extra=extra)
        stderr = self.held_signal(proc, held, go, sig, "the build never moved a .sha256 file")
        self.assertEqual(proc.returncode, code, stderr)
        self.assertEqual(outputs(self.dist), [], "a build ended by a signal left output in dist/")
        self.assert_plants_kept()

    def trap_stand_ins(self, move_exit: int = 0, refused: str = "") -> tuple:
        """Write a stand-in mktemp that writes the full path of each work
        folder it makes to its log, and the first of them, as it is, to the
        file first-work-folder of its folder; with move_exit, a stand-in mv
        that refuses each move of a .sha256 file with that exit code; and
        with refused, a stand-in rm that fails, without removing anything,
        at the argument refused, where @1 names the path of the first work
        folder, the operand by which the exit trap removes it. Return the
        folder and the log."""
        bin_dir = self.bin_dir("trap-stand-ins")
        log = bin_dir / "work-folders.log"
        first = bin_dir / "first-work-folder"
        self.write_script(bin_dir / "mktemp", self.recorder(log) +
                          "p=$(%s \"$@\") || exit\n"
                          "case \"$p\" in /*) full=$p ;; *) full=\"$(pwd -P)/$p\" ;; esac\n"
                          "record \"$full\"\n"
                          "[ -e %s ] || printf '%%s' \"$full\" > %s\n"
                          "printf '%%s\\n' \"$p\"\n" % (sh_word(self.real("mktemp")), sh_word(first), sh_word(first)))
        if move_exit:
            self.write_script(bin_dir / "mv",
                              "for a in \"$@\"; do\n"
                              "  case \"$a\" in *.sha256) echo 'mv: refused by the test' >&2; exit %d ;; esac\n"
                              "done\n"
                              "exec %s \"$@\"\n" % (move_exit, sh_word(self.real("mv"))))
        if refused:
            self.write_script(bin_dir / "rm",
                              "target=%s\n"
                              "case \"$target\" in\n"
                              "  @1) target=$(cat %s) ;;\n"
                              "esac\n"
                              "for a in \"$@\"; do\n"
                              "  if [ \"$a\" = \"$target\" ]; then echo 'rm: refused by the test' >&2; exit 1; fi\n"
                              "done\n"
                              "exec %s \"$@\"\n" % (sh_word(refused), sh_word(first), sh_word(self.real("rm"))))
        return str(bin_dir), log

    def work_folder(self, log: Path) -> Path:
        folders = [fields[0] for fields in self.records(log)]
        self.assertEqual(len(folders), 1, "the build made the work folders %r" % folders)
        return Path(folders[0])


class DistTests(DistBuilds, unittest.TestCase):
    """The dist cases whose names start with none of test_sighup_,
    test_sigint_, test_sigterm_ and test_other_signals_, with each member
    that is in neither DistBuilds nor DistSignalTests."""

    def assert_refused_leaves_nothing(self, *args: str, autocrlf: bool = False, path_prefix: str = "",
                                      reason: str):
        self.good_build()
        self.plant()
        self.plant_stale()
        code, stderr = self.build(*args, autocrlf=autocrlf, path_prefix=path_prefix)
        self.assertEqual(code, 1, stderr)
        self.assertIn(reason, stderr)
        self.assertEqual(outputs(self.dist), [], "a refused build left output in dist/")
        self.assert_plants_kept()

    def stand_in(self, name: str) -> tuple:
        """Write a stand-in for name into its own folder of the temporary
        folder. At each call it writes 1 record to its log: the output names
        present in the dist/ of the clone, separated by commas, then its
        working directory and each argument. It then runs the real
        command."""
        real = self.real(name)
        bin_dir = Path(self.tmp.name) / ("record-" + name)
        bin_dir.mkdir(exist_ok=True)
        log = bin_dir / "calls.log"
        if log.exists():
            log.unlink()
        self.write_script(bin_dir / name, self.recorder(log) +
                          "line=\n"
                          "for n in %s; do\n"
                          "  if [ -e %s/\"$n\" ]; then line=\"$line$n,\"; fi\n"
                          "done\n"
                          "record \"$line\" \"$(pwd -P)\" \"$@\"\n"
                          "exec %s \"$@\"\n" % (" ".join(self.names), sh_word(self.dist), sh_word(real)))
        return str(bin_dir), log

    def calls(self, log: Path) -> list:
        """Each recorded call as (the output names present, the working
        directory, the arguments)."""
        return [([n for n in present.split(",") if n], cwd, args)
                for present, cwd, *args in self.records(log)]

    def test_good_build_keeps_other_files(self):
        self.good_build()

    def test_good_build_without_dist(self):
        code, stderr = self.build()
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(self.dist), self.names)

    def test_good_build_matches_reference(self):
        self.good_build()
        for name in ("cleanlanguage.zip", "cleanlanguage-%s.zip" % self.version):
            with self.subTest(name):
                self.assertEqual(sha256(self.dist / name), self.reference_digest)
                self.assertEqual((self.dist / (name + ".sha256")).read_text(encoding="ascii"),
                                 "%s  %s\n" % (self.reference_digest, name))

    def test_checksum_files_have_the_exact_form(self):
        """Case 57: each .sha256 file of a good build, read as bytes, is in
        the form of checksum_form for its zip and holds the SHA-256 of
        that zip."""
        self.good_build()
        sums = [name for name in self.names if name.endswith(".sha256")]
        self.assertIn("cleanlanguage-%s.zip.sha256" % self.version, sums)
        for name in sums:
            with self.subTest(name):
                zip_name = name[:-len(".sha256")]
                data = (self.dist / name).read_bytes()
                self.assertTrue(checksum_form(data, zip_name),
                                "dist/%s is not 64 lower-case hex digits, 2 blanks, %s and 1 LF: %r"
                                % (name, zip_name, data))
                self.assertEqual(data[:64].decode("ascii"), sha256(self.dist / zip_name))

    @staticmethod
    def plugin_entry(entry: str) -> str:
        """The plugin zip entry that the skill zip entry entry comes from."""
        if entry == "cleanlanguage/SKILL.md" or entry.startswith("cleanlanguage/references/"):
            return "cleanlanguage/skills/cleanlanguage/" + entry[len("cleanlanguage/"):]
        return entry

    def test_plugin_zip_and_sums(self):
        """A good build writes cleanlanguage-plugin-<version>.zip whose file
        entries are exactly the git tree under cleanlanguage/, both manifests,
        the short skill and the skills/cleanlanguage/ nesting included, each
        with the bytes of its git blob; its .sha256 in sha256sum form;
        SHA256SUMS equal to the .sha256 files of the version-named skill zip
        and of the plugin zip joined in LC_ALL=C name order; and each
        skill zip entry equal to its plugin zip entry."""
        self.good_build()
        plugin = self.dist / self.plugin_name
        with zipfile.ZipFile(plugin) as archive:
            names = [n for n in archive.namelist() if not n.endswith("/")]
            self.assertEqual(sorted(names), sorted(self.tree_files))
            for required in ("cleanlanguage/.claude-plugin/plugin.json", "cleanlanguage/plugin.json",
                             "cleanlanguage/skills/cleanlanguage/SKILL.md",
                             "cleanlanguage/skills/cleanlanguage-8k/SKILL.md"):
                self.assertIn(required, names)
            for name in names:
                self.assertEqual(archive.read(name), git("-C", str(self.clone), "cat-file", "blob", "HEAD:" + name),
                                 "the plugin zip entry %s differs from its git blob" % name)
            with zipfile.ZipFile(self.dist / "cleanlanguage.zip") as skill:
                for entry in (n for n in skill.namelist() if not n.endswith("/")):
                    self.assertEqual(skill.read(entry), archive.read(self.plugin_entry(entry)),
                                     "the skill zip entry %s differs from the plugin zip" % entry)
        self.assertEqual((self.dist / (self.plugin_name + ".sha256")).read_text(encoding="ascii"),
                         "%s  %s\n" % (sha256(plugin), self.plugin_name))
        manifests = sorted(["cleanlanguage-%s.zip.sha256" % self.version, self.plugin_name + ".sha256"],
                           key=lambda n: n.encode("ascii"))
        self.assertEqual((self.dist / "SHA256SUMS").read_bytes(),
                         b"".join((self.dist / n).read_bytes() for n in manifests))

    def test_plugin_zip_reproducible(self):
        """2 good builds of the same commit give the same plugin zip digest."""
        digests = []
        for _ in range(2):
            code, stderr = self.build()
            self.assertEqual(code, 0, stderr)
            self.assertEqual(outputs(self.dist), self.names)
            digests.append(sha256(self.dist / self.plugin_name))
        self.assertEqual(digests[0], digests[1], "2 builds of 1 commit gave different plugin zips")

    def test_plugin_byte_check_refuses_attribute(self):
        """After a good build, a build whose git attributes file gives the
        Claude manifest text eol=crlf, a file that only the plugin zip
        carries, is refused by the plugin zip's byte check and leaves no
        output in dist/."""
        attributes = self.outside("plugin-attributes") / "attributes"
        attributes.write_bytes(b"cleanlanguage/.claude-plugin/plugin.json text eol=crlf\n")
        self.good_build()
        self.plant()
        self.plant_stale()
        code, stderr = self.build(extra={"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.attributesFile",
                                         "GIT_CONFIG_VALUE_0": str(attributes)})
        self.assertEqual(code, 1, stderr)
        self.assertIn("archived cleanlanguage/.claude-plugin/plugin.json in the plugin zip differs from its git blob",
                      stderr)
        self.assertEqual(outputs(self.dist), [], "a refused build left output in dist/")
        self.assert_plants_kept()

    def test_cross_archive_comparisons(self):
        """In a good build, a stand-in cmp records the calls of each
        comparison of cmp_comparisons, in that order: each call is cmp -s
        with arguments of the shape that its comparison names, 2 pipes
        (/dev/fd/ paths) or - and a path whose last component is SHA256SUMS,
        and with the operands it names, read from the outputs of the build:
        the stand-in copies each operand and records the sha256 of each copy
        before it runs the real cmp on the copies. Call k of a comparison
        must compare the bytes of its k-th pair of operands, in the order of
        the packager's loops (the entries in LC_ALL=C name order): a skill
        zip entry and the git blob it comes from; SHA256SUMS less its NUL
        bytes and SHA256SUMS; a plugin zip entry and its git blob; a skill
        zip entry and its plugin zip entry. A stand-in unzip writes 1 tag
        line naming the archive before the bytes of each unzip -p, and the
        stand-in cmp removes it and records that archive for the operand, or
        none for a git blob or SHA256SUMS, so each operand is bound to its
        archive as well as to its bytes. The calls are given to the
        comparisons in the order of the build, each taking at most its
        number of calls, while each call's shape, archives and operands are
        those of its comparison; a comparison with a number other than its
        own, or a call left over, fails the case with each comparison named
        beside the number it was given and the number it needs. So a
        comparison that is missing, extra or moved fails the case, and so
        does a cross-archive comparison whose plugin operand is read from the
        skill zip (the same bytes, from the wrong archive), and a swap of the
        skill zip's blob comparison and the cross-archive comparison. When
        the version is due, a 5th comparison follows: a flat zip entry and
        the skill zip entry of its name under cleanlanguage/."""
        real = self.real("cmp")
        bin_dir = Path(self.tmp.name) / "record-cmp-operands"
        bin_dir.mkdir(exist_ok=True)
        log = bin_dir / "calls.log"
        if log.exists():
            log.unlink()
        first, second = bin_dir / "operand-1", bin_dir / "operand-2"
        # The stand-in unzip writes, before the bytes of each unzip -p
        # ARCHIVE ENTRY, 1 tag line that names the last component of ARCHIVE,
        # so each operand that cmp reads names the archive it comes from. The
        # stand-in cmp removes that line from its copy of each operand and
        # records the archive it names, or - for an operand with no tag line
        # (a git blob, or SHA256SUMS), before it hashes and compares the
        # copies; every unzip -p of the packager is a cmp operand.
        self.write_script(bin_dir / "unzip",
                          "if [ \"$#\" = 3 ] && [ \"$1\" = -p ]; then printf 'unzip-archive %%s\\n' \"${2##*/}\"; fi\n"
                          "exec %s \"$@\"\n" % sh_word(self.real("unzip")))
        self.write_script(bin_dir / "cmp", self.recorder(log) +
                          "source_of() {\n"
                          "  if [ \"$(head -c 14 -- \"$1\")\" = 'unzip-archive ' ]; then\n"
                          "    sed -n '1s/^unzip-archive //p' -- \"$1\"\n"
                          "    tail -n +2 -- \"$1\" > \"$1.body\" && mv -- \"$1.body\" \"$1\"\n"
                          "  else\n"
                          "    printf '%%s\\n' -\n"
                          "  fi\n"
                          "}\n"
                          "if [ \"$#\" != 3 ]; then record - - - - \"$@\"; exec %s \"$@\"; fi\n"
                          "if [ \"$2\" = - ]; then cat > %s; else cat -- \"$2\" > %s; fi\n"
                          "cat -- \"$3\" > %s\n"
                          "source_1=\"$(source_of %s)\"\n"
                          "source_2=\"$(source_of %s)\"\n"
                          "record \"$source_1\" \"$(sha256sum < %s)\" \"$source_2\" \"$(sha256sum < %s)\" \"$@\"\n"
                          "exec %s \"$1\" %s %s\n"
                          % (sh_word(real), sh_word(first), sh_word(first), sh_word(second), sh_word(first),
                             sh_word(second), sh_word(first), sh_word(second), sh_word(real), sh_word(first),
                             sh_word(second)))
        self.good_build(path_prefix=str(bin_dir))
        skill_zip, plugin_zip = "cleanlanguage.zip", self.plugin_name

        def digest(data: bytes) -> str:
            return hashlib.sha256(data).hexdigest() + "  -"

        def blob(path: str) -> bytes:
            return git("-C", str(self.clone), "cat-file", "blob", "HEAD:" + path)

        sums = (self.dist / "SHA256SUMS").read_bytes()
        with zipfile.ZipFile(self.dist / "cleanlanguage.zip") as skill, \
                zipfile.ZipFile(self.dist / self.plugin_name) as plugin:
            skill_entries = sorted((n for n in skill.namelist() if not n.endswith("/")), key=os.fsencode)
            plugin_entries = sorted((n for n in plugin.namelist() if not n.endswith("/")), key=os.fsencode)
            # Each pair of operands as (the archive of the 1st, its digest, the
            # archive of the 2nd, its digest), - standing for no archive.
            operands = {
                "skill blobs": [(skill_zip, digest(skill.read(entry)), "-", digest(blob(self.plugin_entry(entry))))
                                for entry in skill_entries],
                "sums": [("-", digest(sums.replace(b"\0", b"")), "-", digest(sums))],
                "plugin blobs": [(plugin_zip, digest(plugin.read(entry)), "-", digest(blob(entry)))
                                 for entry in plugin_entries],
                "cross": [(skill_zip, digest(skill.read(entry)), plugin_zip,
                           digest(plugin.read(self.plugin_entry(entry)))) for entry in skill_entries],
            }
            if self.due:
                flat_zip = self.flat_names()[0]
                with zipfile.ZipFile(self.dist / flat_zip) as flat:
                    flat_entries = sorted((n for n in flat.namelist() if not n.endswith("/")), key=os.fsencode)
                    operands["flat"] = [(flat_zip, digest(flat.read(entry)), skill_zip,
                                         digest(skill.read("cleanlanguage/" + entry))) for entry in flat_entries]
        calls = []
        for source_one, one, source_two, two, *args in self.records(log):
            pair = (source_one, one, source_two, two)
            if len(args) == 3 and args[0] == "-s" and all(arg.startswith("/dev/fd/") for arg in args[1:]):
                calls.append(("2 pipes",) + pair)
            elif len(args) == 3 and args[:2] == ["-s", "-"] and args[2].rsplit("/", 1)[-1] == "SHA256SUMS":
                calls.append(("standard input and SHA256SUMS",) + pair)
            else:
                calls.append(("other operands %r" % (args,),) + pair)
        index, given, needed = 0, [], []
        for name, count, shape, key in self.cmp_comparisons:
            self.assertEqual(len(operands[key]), count, "the build's outputs give %s %d pairs of operands, not %d"
                             % (name, len(operands[key]), count))
            start = index
            while (index < len(calls) and index - start < count
                   and calls[index] == (shape,) + operands[key][index - start]):
                index += 1
            given.append((name, index - start))
            needed.append((name, count))
        left = [call[0] for call in calls[index:]]
        given.append(("calls of no comparison: %r" % (left,), len(calls) - index))
        needed.append(("calls of no comparison: %r" % (left,), 0))
        self.assertEqual(given, needed,
                         "the build called cmp %d times, not %d; each comparison is listed with the number "
                         "of calls it was given, each of its shape and with its next operands, then the number "
                         "it needs" % (len(calls), self.cmp_count))

    def test_skill_file_limit(self):
        """In a 2nd clone of its own, a commit that adds references until the
        skill zip holds SKILL_FILE_LIMIT files builds; a commit that adds 1
        more is refused with the skill-only limit's message and leaves no
        output in dist/."""
        clone = Path(self.tmp.name) / "limit-clone"
        if clone.exists():
            shutil.rmtree(clone)
        git("clone", "-q", "--no-local", "--no-hardlinks", str(self.clone), str(clone))
        for name in TOOLS:
            shutil.copyfile(self.clone / "tools" / name, clone / "tools" / name)
        references = clone / "cleanlanguage" / "skills" / "cleanlanguage" / "references"
        for count, expected in ((SKILL_FILE_LIMIT, 0), (SKILL_FILE_LIMIT + 1, 1)):
            index = 0
            while self.entry_count + index < count:
                index += 1
                path = references / ("limit-%03d.md" % index)
                if not path.exists():
                    path.write_bytes(b"# A reference the limit case adds\n")
            git("-C", str(clone), "add", "--", "cleanlanguage")
            git("-C", str(clone), "-c", "user.name=Test Maintainer", "-c", "user.email=", "commit", "-q",
                "-m", "limit case: %d skill files" % count)
            with self.subTest(files=count):
                proc = subprocess.run(["bash", str(clone / "tools" / "release-package.sh")], cwd=str(clone),
                                      env=self.packager_env(), stdin=subprocess.DEVNULL, capture_output=True,
                                      text=True, timeout=BUILD_TIMEOUT, start_new_session=True)
                self.assertEqual(proc.returncode, expected, proc.stderr)
                if expected:
                    self.assertIn("the skill zip holds %d files; the skill-only limit is %d"
                                  % (count, SKILL_FILE_LIMIT), proc.stderr)
                    self.assertEqual(outputs(clone / "dist"), [], "a refused build left output in dist/")
                else:
                    self.assertEqual(outputs(clone / "dist"), self.names)

    def assert_limit_after_revert(self, folder: str, plant: str, reason: str):
        """In a 2nd clone of its own named folder, neutralize the allowlist
        refusal and the skill zip's entry-list refusal of the clone's
        packager (REVERTED_CHECKS), commit the file plant under the clone's
        cleanlanguage/ folder, and assert that the build is refused with
        reason and leaves no output in dist/."""
        clone = Path(self.tmp.name) / folder
        if clone.exists():
            shutil.rmtree(clone)
        git("clone", "-q", "--no-local", "--no-hardlinks", str(self.clone), str(clone))
        for name in TOOLS:
            shutil.copyfile(self.clone / "tools" / name, clone / "tools" / name)
        packager = clone / "tools" / "release-package.sh"
        text = packager.read_text(encoding="utf-8")
        for check in REVERTED_CHECKS:
            self.assertEqual(text.count(check), 1, "the packager does not hold exactly 1 %r" % check)
            text = text.replace(check, "if false; then")
        packager.write_text(text, encoding="utf-8")
        path = clone / "cleanlanguage" / plant
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"# A file the skill-only limit case plants\n")
        git("-C", str(clone), "add", "--", "cleanlanguage")
        git("-C", str(clone), "-c", "user.name=Test Maintainer", "-c", "user.email=", "commit", "-q",
            "-m", "limit case: plant %s" % plant)
        proc = subprocess.run(["bash", str(packager)], cwd=str(clone), env=self.packager_env(),
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=BUILD_TIMEOUT,
                              start_new_session=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn(reason, proc.stderr)
        self.assertEqual(outputs(clone / "dist"), [], "a refused build left output in dist/")

    def test_skill_md_limit_after_revert(self):
        """With the allowlist and entry-list refusals neutralized, a 2nd
        SKILL.md in the tree is refused by the 1-SKILL.md limit."""
        self.assert_limit_after_revert("skill-md-clone", "agents/SKILL.md",
                                       "release-package: the skill zip must hold exactly 1 SKILL.md entry, "
                                       "but holds 2")

    def test_nested_claude_plugin_after_revert(self):
        """With the allowlist and entry-list refusals neutralized, a nested
        .claude-plugin/ entry in the tree is refused by the no-.claude-plugin/
        limit."""
        self.assert_limit_after_revert("claude-plugin-clone", "agents/.claude-plugin/plugin.json",
                                       "release-package: the skill zip must hold no .claude-plugin/ entry at "
                                       "any depth")

    def assert_refusal_after_revert(self, folder: str, edits: tuple, reason: str):
        """In a 2nd clone of its own named folder, apply edits, pairs of a
        text that the clone's packager must hold exactly once and its
        replacement, which revert the lines that shadow 1 refusal, and assert
        that the build is refused with reason and leaves no output in dist/.
        Nothing is committed: the packager archives the clone's HEAD."""
        clone = Path(self.tmp.name) / folder
        if clone.exists():
            shutil.rmtree(clone)
        git("clone", "-q", "--no-local", "--no-hardlinks", str(self.clone), str(clone))
        for name in TOOLS:
            shutil.copyfile(self.clone / "tools" / name, clone / "tools" / name)
        packager = clone / "tools" / "release-package.sh"
        text = packager.read_text(encoding="utf-8")
        for old, new in edits:
            self.assertEqual(text.count(old), 1, "the packager does not hold exactly 1 %r" % old)
            text = text.replace(old, new)
        packager.write_text(text, encoding="utf-8")
        proc = subprocess.run(["bash", str(packager)], cwd=str(clone), env=self.packager_env(),
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=BUILD_TIMEOUT,
                              start_new_session=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn(reason, proc.stderr)
        self.assertEqual(outputs(clone / "dist"), [], "a refused build left output in dist/")

    def test_root_layout_refusal_after_revert(self):
        """With the zip recipe run from src/cleanlanguage/ and the expected
        list's prefix strip put back, the coordinated revert its comment
        names, a skill zip with its files at the archive root is refused by
        the wrapped-layout check."""
        self.assert_refusal_after_revert("root-layout-clone", (
            ('  cd -- "${work}/src"\n  find . -type f -printf',
             '  cd -- "${work}/src/cleanlanguage"\n  find . -type f -printf'),
            ("      | sed 's#^cleanlanguage/skills/cleanlanguage/#cleanlanguage/#'\n",
             "      | sed 's#^cleanlanguage/skills/cleanlanguage/#cleanlanguage/#' \\\n"
             "      | sed 's#^cleanlanguage/##'\n"),
        ), "release-package: every skill zip entry must sit under 1 top-level cleanlanguage/ folder")

    def test_skill_zip_has_one_root_folder(self):
        """After a good build, both skill zips hold every entry under 1
        top-level cleanlanguage/ folder, as Claude support article 12512198
        describes: the only first path part is cleanlanguage, no name has an
        empty, . or .. part or a backslash, the only SKILL.md entry is
        cleanlanguage/SKILL.md, and the file entries are the git tree under
        cleanlanguage/ less both manifests, the short skill and the files of
        updates/, with skills/cleanlanguage/ flattened."""
        self.good_build()
        expected = sorted(
            "cleanlanguage/" + name[len("cleanlanguage/skills/cleanlanguage/"):]
            if name.startswith("cleanlanguage/skills/cleanlanguage/") else name
            for name in self.tree_files
            if name not in ("cleanlanguage/.claude-plugin/plugin.json", "cleanlanguage/plugin.json",
                            "cleanlanguage/skills/cleanlanguage-8k/SKILL.md")
            and not name.startswith("cleanlanguage/updates/"))
        for zip_name in ("cleanlanguage.zip", "cleanlanguage-%s.zip" % self.version):
            with self.subTest(zip_name), zipfile.ZipFile(self.dist / zip_name) as archive:
                names = archive.namelist()
                self.assertEqual({name.split("/", 1)[0] for name in names}, {"cleanlanguage"}, names)
                for name in names:
                    self.assertTrue(name.startswith("cleanlanguage/"), name)
                    self.assertNotIn("\\", name)
                    parts = name.rstrip("/").split("/")
                    self.assertFalse(any(part in ("", ".", "..") for part in parts), name)
                self.assertEqual([n for n in names if n.rsplit("/", 1)[-1] == "SKILL.md"],
                                 ["cleanlanguage/SKILL.md"])
                self.assertEqual(sorted(n for n in names if not n.endswith("/")), expected)

    def test_skills_subtree_refusal_after_revert(self):
        """With the move of references/ up from skills/cleanlanguage/ dropped
        and the expected list moving only SKILL.md up to the cleanlanguage/
        folder, a skill zip that keeps a cleanlanguage/skills/ subtree beside
        cleanlanguage/SKILL.md is refused by the skills/ subtree check."""
        self.assert_refusal_after_revert("skills-subtree-clone", (
            ('mv "${work}/src/cleanlanguage/skills/cleanlanguage/references" "${work}/src/cleanlanguage/references"\n'
             'rmdir "${work}/src/cleanlanguage/skills/cleanlanguage"\n'
             'rmdir "${work}/src/cleanlanguage/skills"\n', ""),
            ("sed 's#^cleanlanguage/skills/cleanlanguage/#cleanlanguage/#'",
             "sed 's#^cleanlanguage/skills/cleanlanguage/SKILL\\.md$#cleanlanguage/SKILL.md#'"),
        ), "release-package: the archive must not carry a skills/ subtree")

    def test_claude_plugin_refusal_after_revert(self):
        """With the removal of .claude-plugin/ and the expected list's filter
        of its manifest dropped, the skill zip is refused by the
        cleanlanguage/.claude-plugin/ check, before the skill-only limits check
        that also refuses it."""
        self.assert_refusal_after_revert("claude-plugin-revert-clone", (
            ('rm "${work}/src/cleanlanguage/.claude-plugin/plugin.json"\n'
             'rmdir "${work}/src/cleanlanguage/.claude-plugin"\n', ""),
            ("      | grep -Fvx 'cleanlanguage/.claude-plugin/plugin.json' \\\n", ""),
        ), "release-package: the plugin manifest must not ship in the skill zip")

    def test_agent_plugins_manifest_refusal_after_revert(self):
        """With the removal of the root plugin.json and the expected list's
        filter of it dropped, the skill zip is refused by the Agent Plugins
        manifest check."""
        self.assert_refusal_after_revert("plugin-json-clone", (
            ('rm "${work}/src/cleanlanguage/plugin.json"\n', ""),
            ("      | grep -Fvx 'cleanlanguage/plugin.json' \\\n", ""),
        ), "release-package: the Agent Plugins manifest (plugin.json) must not ship in the skill zip")

    # The plugin layout refusals. Every committed tree reaches them only
    # through the skill zip steps, which need the same files, so each case
    # edits the clone's packager instead of its tree.
    PLUGIN_EXTRACT = 'git archive --format=tar HEAD cleanlanguage | tar -xf - -C "${work}/plugin"\n'

    PLUGIN_EXPECTED = "plugin_expected=\"$(printf '%s\\n' \"${files}\" | LC_ALL=C sort)\""

    def test_plugin_entry_list_refusal(self):
        """With the root plugin.json removed from the plugin layout folder,
        the plugin zip lacks a tree entry and is refused by the entry-list
        check, which no earlier check shadows."""
        self.assert_refusal_after_revert("plugin-entry-list-clone", (
            (self.PLUGIN_EXTRACT, self.PLUGIN_EXTRACT + 'rm "${work}/plugin/cleanlanguage/plugin.json"\n'),
        ), "release-package: the plugin archive entry list does not match the git tree:")

    def test_plugin_top_level_refusal_after_revert(self):
        """With the plugin zip recipe run from plugin/cleanlanguage/ and the
        expected list's cleanlanguage/ prefix stripped, the coordinated revert
        its comment names, the entry-list check passes and the plugin zip is
        refused by the top-level folder check."""
        self.assert_refusal_after_revert("plugin-top-level-clone", (
            ('  cd -- "${work}/plugin"\n  find . -type f -printf',
             '  cd -- "${work}/plugin/cleanlanguage"\n  find . -type f -printf'),
            (self.PLUGIN_EXPECTED, self.PLUGIN_EXPECTED.replace(
                "| LC_ALL=C sort", "| sed 's#^cleanlanguage/##' | LC_ALL=C sort")),
        ), "release-package: every plugin archive entry must sit under 1 top-level cleanlanguage/ folder")

    def test_plugin_required_entry_refusal_after_revert(self):
        """With the root plugin.json removed from the plugin layout folder and
        filtered from the expected list, the entry-list check passes and the
        plugin zip is refused by the required-entry check."""
        self.assert_refusal_after_revert("plugin-required-clone", (
            (self.PLUGIN_EXTRACT, self.PLUGIN_EXTRACT + 'rm "${work}/plugin/cleanlanguage/plugin.json"\n'),
            (self.PLUGIN_EXPECTED, self.PLUGIN_EXPECTED.replace(
                "| LC_ALL=C sort", "| grep -Fvx 'cleanlanguage/plugin.json' | LC_ALL=C sort")),
        ), "release-package: the plugin archive is missing cleanlanguage/plugin.json")

    def test_sums_grammar_refusal(self):
        """A SHA256SUMS whose last line has no LF, whose lines end with CR LF,
        that holds a 3rd line, that ends with a NUL byte in place of its final
        LF, or that holds a NUL byte after a name (a command substitution
        drops NUL bytes) is refused by the SHA256SUMS grammar check and leaves
        no output in dist/."""
        joined = '  done <<< "${sums_order}" > SHA256SUMS\n'
        for label, change in (("no final LF", "  truncate -s -1 SHA256SUMS\n"),
                              ("CR LF", "  sed -i 's/$/\\r/' SHA256SUMS\n"),
                              ("a 3rd line", "  printf '%s\\n' extra >> SHA256SUMS\n"),
                              ("a NUL byte for the final LF",
                               "  truncate -s -1 SHA256SUMS\n  printf '\\000' >> SHA256SUMS\n"),
                              ("a NUL byte after a name", "  sed -i '1s/$/\\x00/' SHA256SUMS\n")):
            with self.subTest(label):
                self.assert_refusal_after_revert("sums-grammar-clone", ((joined, joined + change),),
                                                 "release-package: SHA256SUMS must be exactly 2 LF-ended lines in "
                                                 "sha256sum form naming the version-named skill zip and the "
                                                 "plugin zip")

    def test_sums_malformed_digest_refusal(self):
        """A SHA256SUMS of 2 otherwise canonical LF-ended lines naming the
        version-named skill zip and the plugin zip, whose 1st digest has a
        character that is not
        lower-case hexadecimal in its 1st place, is refused by the digest
        grammar of the SHA256SUMS check and leaves no output in dist/."""
        joined = '  done <<< "${sums_order}" > SHA256SUMS\n'
        for label, change in (("an upper-case G", "  sed -i '1s/^./G/' SHA256SUMS\n"),
                              ("an upper-case hexadecimal A", "  sed -i '1s/^./A/' SHA256SUMS\n")):
            with self.subTest(label):
                self.assert_refusal_after_revert("sums-digest-clone", ((joined, joined + change),),
                                                 "release-package: SHA256SUMS must be exactly 2 LF-ended lines in "
                                                 "sha256sum form naming the version-named skill zip and the "
                                                 "plugin zip")

    PLUGIN_BLOB_CMP = 'cmp -s <(unzip -p "${plugin_zip}" "${entry}") <(git cat-file blob "HEAD:${entry}")'

    def test_cross_archive_refusal_after_revert(self):
        """With a byte appended to cleanlanguage/LICENSE in the plugin layout
        folder and the plugin zip's blob comparison made to compare each
        entry with itself, the lines that shadow it, the skill zip and the
        plugin zip differ in a shared file and the build is refused by the cross-archive check."""
        self.assert_refusal_after_revert("cross-archive-clone", (
            (self.PLUGIN_EXTRACT, self.PLUGIN_EXTRACT + "printf x >> \"${work}/plugin/cleanlanguage/LICENSE\"\n"),
            (self.PLUGIN_BLOB_CMP, 'cmp -s <(unzip -p "${plugin_zip}" "${entry}") <(unzip -p "${plugin_zip}" '
                                   '"${entry}")'),
        ), "release-package: cleanlanguage/LICENSE in the skill zip differs from cleanlanguage/LICENSE in the "
           "plugin zip")

    def test_stale_manifest_version_refusal(self):
        """In a 2nd clone of its own, a commit that leaves 1 plugin manifest,
        the Claude Code manifest or the Agent Plugins manifest, at a version
        other than the SKILL.md version is refused with a message that names
        that manifest, and leaves no output in dist/."""
        for manifest in ("cleanlanguage/.claude-plugin/plugin.json", "cleanlanguage/plugin.json"):
            with self.subTest(manifest):
                clone = Path(self.tmp.name) / "stale-manifest-clone"
                if clone.exists():
                    shutil.rmtree(clone)
                git("clone", "-q", "--no-local", "--no-hardlinks", str(self.clone), str(clone))
                for name in TOOLS:
                    shutil.copyfile(self.clone / "tools" / name, clone / "tools" / name)
                path = clone / manifest
                path.write_text(path.read_text(encoding="utf-8").replace(
                    '"version": "%s"' % self.version, '"version": "0.0.1"', 1), encoding="utf-8")
                git("-C", str(clone), "-c", "user.name=Test Maintainer", "-c", "user.email=", "commit", "-q",
                    "-am", "stale manifest case: %s" % manifest)
                proc = subprocess.run(["bash", str(clone / "tools" / "release-package.sh")], cwd=str(clone),
                                      env=self.packager_env(), stdin=subprocess.DEVNULL, capture_output=True,
                                      text=True, timeout=BUILD_TIMEOUT, start_new_session=True)
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertIn("release-package: %s version (0.0.1) does not match SKILL.md (%s)"
                              % (manifest, self.version), proc.stderr)
                self.assertEqual(outputs(clone / "dist"), [], "a refused build left output in dist/")

    SKILL_8K = "cleanlanguage/skills/cleanlanguage-8k/SKILL.md"

    def build_after_commit(self, folder: str, change, message: str) -> tuple:
        """In a 2nd clone of its own named folder, call change with the
        clone's path, commit with git commit -a what it did to the tracked
        files, a removal included, build with the clone's packager, and
        return the clone's path and the finished build."""
        clone = Path(self.tmp.name) / folder
        if clone.exists():
            shutil.rmtree(clone)
        git("clone", "-q", "--no-local", "--no-hardlinks", str(self.clone), str(clone))
        for name in TOOLS:
            shutil.copyfile(self.clone / "tools" / name, clone / "tools" / name)
        change(clone)
        git("-C", str(clone), "-c", "user.name=Test Maintainer", "-c", "user.email=", "commit", "-q",
            "-am", message)
        proc = subprocess.run(["bash", str(clone / "tools" / "release-package.sh")], cwd=str(clone),
                              env=self.packager_env(), stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=BUILD_TIMEOUT, start_new_session=True)
        return clone, proc

    def test_missing_short_skill_refusal(self):
        """In a 2nd clone of its own, a commit that removes the short skill
        and leaves the Claude Code manifest declaring it is refused with a
        message that names the file, and leaves no output in dist/."""
        clone, proc = self.build_after_commit("missing-short-clone",
                                              lambda clone: (clone / self.SKILL_8K).unlink(),
                                              "short skill case: file removed")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("release-package: %s is missing at HEAD, but cleanlanguage/.claude-plugin/plugin.json "
                      "declares ./skills/cleanlanguage-8k" % self.SKILL_8K, proc.stderr)
        self.assertEqual(outputs(clone / "dist"), [], "a refused build left output in dist/")

    def test_stale_short_skill_stamp_refusal(self):
        """In a 2nd clone of its own each, a commit that leaves the short
        skill at a version other than the SKILL.md version, at a Released
        date other than the SKILL.md date, or without its Released line is
        refused with a message that names the short skill and both values,
        and leaves no output in dist/."""
        skill = git("-C", str(self.clone), "show", "HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md").decode("utf-8")
        dates = [line.split(":", 1)[1].strip() for line in skill.splitlines() if line.startswith("Released:")]
        self.assertEqual(len(dates), 1, "SKILL.md at HEAD does not hold exactly 1 Released: line")
        for label, key, lines, reason in (
                ("another version", "Version:", ["Version: 0.0.1"],
                 "version (0.0.1) does not match SKILL.md (%s)" % self.version),
                ("another date", "Released:", ["Released: 2001-02-03"],
                 "Released date (2001-02-03) at HEAD does not match SKILL.md (%s)" % dates[0]),
                ("no Released line", "Released:", [],
                 "Released date (none) at HEAD does not match SKILL.md (%s)" % dates[0])):
            with self.subTest(label):
                def change(clone: Path):
                    path = clone / self.SKILL_8K
                    text = path.read_text(encoding="utf-8").split("\n")
                    found = [index for index, line in enumerate(text) if line.startswith(key)]
                    self.assertEqual(len(found), 1, "the short skill does not hold exactly 1 %s line" % key)
                    text[found[0]:found[0] + 1] = lines
                    path.write_text("\n".join(text), encoding="utf-8")
                clone, proc = self.build_after_commit("stale-short-clone", change, "short skill case: %s" % label)
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertIn("release-package: %s %s" % (self.SKILL_8K, reason), proc.stderr)
                self.assertEqual(outputs(clone / "dist"), [], "a refused build left output in dist/")

    def test_undeclared_short_skill_builds(self):
        """In a 2nd clone of its own each, a commit that takes the short
        skill out of the skills list of the Claude Code manifest builds the
        7 outputs, both when it also removes the short skill and when it
        leaves it at another version; the file entries of the plugin zip
        are the git tree under cleanlanguage/ at that commit."""
        for label, removed in (("the short skill removed", True), ("the short skill at another version", False)):
            with self.subTest(label):
                def change(clone: Path):
                    manifest = clone / "cleanlanguage" / ".claude-plugin" / "plugin.json"
                    text = manifest.read_text(encoding="utf-8")
                    declared = ', "./skills/cleanlanguage-8k"'
                    self.assertEqual(text.count(declared), 1, "the manifest does not declare the short skill once")
                    manifest.write_text(text.replace(declared, ""), encoding="utf-8")
                    path = clone / self.SKILL_8K
                    if removed:
                        path.unlink()
                    else:
                        text = path.read_text(encoding="utf-8")
                        stamp = "\nVersion: %s\n" % self.version
                        self.assertEqual(text.count(stamp), 1, "the short skill does not hold %r once" % stamp)
                        path.write_text(text.replace(stamp, "\nVersion: 0.0.1\n"), encoding="utf-8")
                clone, proc = self.build_after_commit("undeclared-short-clone", change,
                                                      "short skill case: %s" % label)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(outputs(clone / "dist"), self.names)
                tree = git("-C", str(clone), "ls-tree", "-r", "--name-only", "HEAD", "--",
                           "cleanlanguage").decode("utf-8").splitlines()
                self.assertEqual(self.SKILL_8K in tree, not removed)
                with zipfile.ZipFile(clone / "dist" / self.plugin_name) as archive:
                    self.assertEqual(sorted(n for n in archive.namelist() if not n.endswith("/")), sorted(tree))

    def test_plugin_required_short_skill_refusal_after_revert(self):
        """With the short skill removed from the plugin layout folder and
        filtered from the expected list, the entry-list check passes and the
        plugin zip is refused by the required-entry check, which requires
        the short skill since the Claude Code manifest declares it."""
        self.assert_refusal_after_revert("plugin-required-short-clone", (
            (self.PLUGIN_EXTRACT, self.PLUGIN_EXTRACT + 'rm "${work}/plugin/%s"\n' % self.SKILL_8K),
            (self.PLUGIN_EXPECTED, self.PLUGIN_EXPECTED.replace(
                "| LC_ALL=C sort", "| grep -Fvx '%s' | LC_ALL=C sort" % self.SKILL_8K)),
        ), "release-package: the plugin archive is missing %s" % self.SKILL_8K)

    def flat_names(self) -> list:
        """The 2 flat names of the version at HEAD: the flat zip and its
        .sha256."""
        return ["cleanlanguage-flat-%s.zip" % self.version, "cleanlanguage-flat-%s.zip.sha256" % self.version]

    def plant_latch(self, clone: Path, latch: str, edits: tuple = None):
        """Replace the 1 first_flat_version line of the packager of clone
        by 1 that assigns latch, then apply edits, when given, pairs of a
        text that the packager must hold exactly once and its replacement."""
        packager = clone / "tools" / "release-package.sh"
        text, count = re.subn(r"^first_flat_version=.*\n", 'first_flat_version="%s"\n' % latch,
                              packager.read_text(encoding="utf-8"), flags=re.M)
        self.assertEqual(count, 1, "the packager holds %d first_flat_version lines, not 1" % count)
        for old, new in edits or ():
            self.assertEqual(text.count(old), 1, "the packager does not hold exactly 1 %r" % old)
            text = text.replace(old, new)
        packager.write_text(text, encoding="utf-8")

    def flat_clone(self, folder: str, latch: str, edits: tuple = None) -> Path:
        """Make a 2nd clone of its own named folder, with the tools of the
        first, plant latch and edits in its packager (plant_latch), and
        return it. Nothing is committed: the packager archives the clone's
        HEAD."""
        clone = Path(self.tmp.name) / folder
        if clone.exists():
            shutil.rmtree(clone)
        git("clone", "-q", "--no-local", "--no-hardlinks", str(self.clone), str(clone))
        for name in TOOLS:
            shutil.copyfile(self.clone / "tools" / name, clone / "tools" / name)
        self.plant_latch(clone, latch, edits)
        return clone

    def flat_build(self, clone: Path, *args: str, path_prefix: str = "", extra: dict = None,
                   umask: str = "") -> tuple:
        """Run the packager of clone, under umask when it is given, and
        return its exit code and error output."""
        command = ["bash", str(clone / "tools" / "release-package.sh"), *args]
        if umask:
            command = ["bash", "-c", 'umask "$1" && shift && exec bash "$0" "$@"', command[1], umask, *args]
        proc = subprocess.run(command, cwd=str(clone), env=self.packager_env(path_prefix=path_prefix, extra=extra),
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=BUILD_TIMEOUT,
                              start_new_session=True)
        return proc.returncode, proc.stderr

    def test_an_unarmed_build_writes_the_7_outputs_only(self):
        """In a 2nd clone whose packager has an empty first_flat_version, a
        good build writes the 7 outputs and neither flat name."""
        clone = self.flat_clone("flat-unarmed-clone", "")
        code, stderr = self.flat_build(clone)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(clone / "dist"), self.seven)
        for name in self.flat_names():
            self.assertFalse(os.path.lexists(clone / "dist" / name), "an unarmed build wrote %s" % name)

    def test_an_armed_build_writes_9_outputs(self):
        """In a 2nd clone, a good build whose first_flat_version is the
        version at HEAD writes 9 outputs: the 7, each with the bytes that a
        build with an empty first_flat_version gave, SHA256SUMS with its 2
        lines among them, and the 2 flat names. The flat zip holds no folder
        record and no entry under cleanlanguage/, its entries are those of
        the skill zip with cleanlanguage/ taken off each name, each with the
        bytes of its skill zip entry, and its .sha256 is in sha256sum form.
        A stand-in mv records the 9 moves into dist/, each
        `mv -fT -- <work>/<name> <work>/../<name>`: the 3 zips, then the
        flat zip, then the 4 .sha256 files, then SHA256SUMS."""
        clone = self.flat_clone("flat-armed-clone", "")
        dist = clone / "dist"
        code, stderr = self.flat_build(clone)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(dist), self.seven)
        unarmed = {name: (dist / name).read_bytes() for name in self.seven}
        self.plant_latch(clone, self.version)
        bin_dir = self.bin_dir("flat-record-mv")
        log = bin_dir / "calls.log"
        self.write_script(bin_dir / "mv", self.recorder(log) + "record \"$@\"\nexec %s \"$@\"\n"
                          % sh_word(self.real("mv")))
        code, stderr = self.flat_build(clone, path_prefix=str(bin_dir))
        self.assertEqual(code, 0, stderr)
        flat, flat_sum = self.flat_names()
        self.assertEqual(outputs(dist), sorted(self.seven + [flat, flat_sum]))
        for name in self.seven:
            self.assertEqual((dist / name).read_bytes(), unarmed[name],
                             "the armed build changed %s" % name)
        self.assertEqual((dist / "SHA256SUMS").read_bytes().count(b"\n"), 2)
        self.assertEqual((dist / flat_sum).read_text(encoding="ascii"), "%s  %s\n" % (sha256(dist / flat), flat))
        with zipfile.ZipFile(dist / flat) as archive, zipfile.ZipFile(dist / "cleanlanguage.zip") as skill:
            names = archive.namelist()
            skill_names = [n for n in skill.namelist() if not n.endswith("/")]
            self.assertTrue(all(n.startswith("cleanlanguage/") for n in skill_names), skill_names)
            self.assertEqual(sorted(names), sorted(n[len("cleanlanguage/"):] for n in skill_names))
            self.assertIn("SKILL.md", names)
            for name in names:
                self.assertFalse(name.endswith("/") or name.startswith("cleanlanguage/"), name)
                self.assertEqual(archive.read(name), skill.read("cleanlanguage/" + name),
                                 "the flat zip entry %s differs from the skill zip" % name)
        moves = [args for args in self.records(log) if args[:1] == ["-fT"]]
        for args in moves:
            self.assertEqual(len(args), 4, "a move into dist/ was %r" % args)
            folder, name = os.path.split(args[2])
            self.assertTrue(WORK_NAME.fullmatch(os.path.basename(folder)),
                            "a move into dist/ took a source outside a work folder: %r" % args)
            self.assertEqual(os.path.realpath(os.path.dirname(folder)), os.path.realpath(dist),
                             "the work folder of a move is not in dist/: %r" % args)
            self.assertEqual(args[:2] + args[3:], ["-fT", "--", folder + "/../" + name],
                             "a move into dist/ was %r" % args)
        moved = [os.path.basename(args[2]) for args in moves]
        zips = sorted(n for n in self.seven if n.endswith(".zip"))
        self.assertEqual(len(zips), 3)
        self.assertEqual((sorted(moved[:3]), moved[3:4], sorted(moved[4:8]), moved[8:]),
                         (zips, [flat], sorted(n + ".sha256" for n in zips + [flat]), ["SHA256SUMS"]),
                         "the moves were %r" % moved)

    def test_a_version_below_the_latch_builds_no_flat_zip(self):
        """In a 2nd clone whose first_flat_version is the next patch version
        after the version at HEAD, a good build writes the 7 outputs and
        neither flat name."""
        major, minor, patch = self.version.split(".")
        clone = self.flat_clone("flat-below-clone", "%s.%s.%d" % (major, minor, int(patch) + 1))
        code, stderr = self.flat_build(clone)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(clone / "dist"), self.seven)
        for name in self.flat_names():
            self.assertFalse(os.path.lexists(clone / "dist" / name), "a build below the latch wrote %s" % name)

    def test_a_stale_flat_output_is_removed(self):
        """In a 2nd clone with an empty first_flat_version, the 2 flat names
        of the version at HEAD and of each version of STALE_VERSIONS,
        planted as regular files, are gone after a good build, which writes
        the 7 outputs, and after a build refused by --bogus, which leaves no
        output."""
        clone = self.flat_clone("flat-stale-clone", "")
        dist = clone / "dist"
        stale = self.flat_names()
        for version in STALE_VERSIONS:
            stale += ["cleanlanguage-flat-%s.zip" % version, "cleanlanguage-flat-%s.zip.sha256" % version]
        for args, expected, left in (((), 0, self.seven), (("--bogus",), 1, [])):
            with self.subTest(args=args):
                dist.mkdir(exist_ok=True)
                for name in stale:
                    (dist / name).write_bytes(b"stale\n")
                code, stderr = self.flat_build(clone, *args)
                self.assertEqual(code, expected, stderr)
                self.assertEqual(outputs(dist), left)
                for name in stale:
                    self.assertFalse(os.path.lexists(dist / name), "the build kept the stale %s" % name)

    def test_a_flat_entry_that_differs_is_refused(self):
        """In a 2nd clone whose first_flat_version is the version at HEAD,
        after a good build, which writes the 9 outputs, a build whose
        stand-in unzip adds 1 byte to the stream of SKILL.md of the flat zip
        is refused by the comparison of each flat zip entry with its skill
        zip entry, and leaves none of the 9 outputs."""
        clone = self.flat_clone("flat-differs-clone", self.version)
        dist = clone / "dist"
        flat = self.flat_names()[0]
        code, stderr = self.flat_build(clone)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(dist), sorted(self.seven + self.flat_names()))
        bin_dir = self.bin_dir("flat-unzip")
        real = sh_word(self.real("unzip"))
        self.write_script(bin_dir / "unzip",
                          "if [ \"$#\" = 3 ] && [ \"$1\" = -p ] && [ \"${2##*/}\" = %s ] && [ \"$3\" = SKILL.md ]; then\n"
                          "  %s \"$@\" || exit\n"
                          "  printf x\n"
                          "  exit 0\n"
                          "fi\n"
                          "exec %s \"$@\"\n" % (sh_word(flat), real, real))
        code, stderr = self.flat_build(clone, path_prefix=str(bin_dir))
        self.assertEqual(code, 1, stderr)
        self.assertIn("release-package: SKILL.md in the flat zip differs from cleanlanguage/SKILL.md in the skill "
                      "zip", stderr)
        self.assertEqual(outputs(dist), [], "a refused build left output in dist/")

    FLAT_RECIPE = '    cd -- "${work}/src/cleanlanguage"\n    find . -type f -printf'

    FLAT_EXPECTED = "flat_expected=\"$(sed 's#^cleanlanguage/##' <<< \"${actual}\" | LC_ALL=C sort)\""

    def test_a_flat_zip_that_keeps_the_folder_is_refused(self):
        """In a 2nd clone each, whose first_flat_version is the version at
        HEAD: with the flat zip recipe run in src/, so that every entry
        keeps the cleanlanguage/ folder, the build is refused by the flat
        zip's entry-list check; with the expected list keeping the folder
        as well, the coordinated revert, it is refused by the check that no
        flat zip entry sits under cleanlanguage/. Each leaves no output in
        dist/."""
        recipe = (self.FLAT_RECIPE, self.FLAT_RECIPE.replace("/src/cleanlanguage", "/src"))
        for label, edits, reason in (
                ("the recipe", (recipe,),
                 "release-package: the flat archive entry list does not match the skill zip:"),
                ("the recipe and the expected list", (recipe, (self.FLAT_EXPECTED, 'flat_expected="${actual}"')),
                 "release-package: no flat zip entry may sit under a cleanlanguage/ folder")):
            with self.subTest(label):
                clone = self.flat_clone("flat-folder-clone", self.version, edits)
                code, stderr = self.flat_build(clone)
                self.assertEqual(code, 1, stderr)
                self.assertIn(reason, stderr)
                self.assertEqual(outputs(clone / "dist"), [], "a refused build left output in dist/")

    def test_the_flat_zip_is_reproducible(self):
        """In a 2nd clone whose first_flat_version is the version at HEAD, a
        good build and a good build under umask 077 with ZIPOPT=-0 and
        ZIP=-1 in its environment give the same flat zip digest."""
        clone = self.flat_clone("flat-reproducible-clone", self.version)
        digests = []
        for umask, extra in (("", None), ("077", {"ZIPOPT": "-0", "ZIP": "-1"})):
            code, stderr = self.flat_build(clone, umask=umask, extra=extra)
            self.assertEqual(code, 0, stderr)
            self.assertEqual(outputs(clone / "dist"), sorted(self.seven + self.flat_names()))
            digests.append(sha256(clone / "dist" / self.flat_names()[0]))
        self.assertEqual(digests[0], digests[1], "2 builds of 1 commit gave different flat zips")

    def test_the_flat_zip_keeps_its_recipe(self):
        """In a 2nd clone whose first_flat_version is the version at HEAD, a
        good build with TZ=ZZZ-9 in its environment, a zone 9 hours ahead
        of UTC, writes a flat zip that zipfile reads so: its entries stand
        in LC_ALL=C name order and none is a folder, and each carries the
        time of the commit at HEAD in UTC, at the even second at or after
        it, the mode of a regular file with the rights 0644, and no extra
        field."""
        clone = self.flat_clone("flat-recipe-clone", self.version)
        code, stderr = self.flat_build(clone, extra={"TZ": "ZZZ-9"})
        self.assertEqual(code, 0, stderr)
        epoch = int(git("-C", str(clone), "show", "-s", "--format=%ct", "HEAD"))
        stamp = time.gmtime(epoch + epoch % 2)[:6]
        with zipfile.ZipFile(clone / "dist" / self.flat_names()[0]) as archive:
            entries = archive.infolist()
        names = [entry.filename for entry in entries]
        self.assertIn("SKILL.md", names)
        self.assertEqual(names, sorted(names, key=os.fsencode), "the flat zip entries are not in LC_ALL=C name order")
        for entry in entries:
            with self.subTest(entry.filename):
                self.assertFalse(entry.is_dir(), "the flat zip holds the folder entry %s" % entry.filename)
                self.assertEqual(entry.date_time, stamp)
                self.assertEqual(entry.external_attr >> 16, stat.S_IFREG | 0o644)
                self.assertEqual(entry.extra, b"")

    def test_a_version_above_the_latch_builds_9_outputs(self):
        """In a 2nd clone whose first_flat_version is below the version at
        HEAD, the patch version before it or, when its patch part is 0,
        0.0.0, a good build writes the 9 outputs."""
        major, minor, patch = self.version.split(".")
        latch = "%s.%s.%d" % (major, minor, int(patch) - 1) if int(patch) else "0.0.0"
        self.assertNotEqual(latch, self.version, "no version is below %s" % self.version)
        clone = self.flat_clone("flat-above-clone", latch)
        code, stderr = self.flat_build(clone)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(clone / "dist"), sorted(self.seven + self.flat_names()))

    def test_refused_tag_leaves_nothing(self):
        self.assert_refused_leaves_nothing("--tag", "v0.0.0", reason="does not match the tag (v0.0.0)")

    def test_refused_release_date_leaves_nothing(self):
        self.assert_refused_leaves_nothing("--release-date", "2020-01-01",
                                           reason="does not match the release date (2020-01-01)")

    def test_refused_unknown_argument_leaves_nothing(self):
        self.assert_refused_leaves_nothing("--bogus", reason="unknown argument --bogus")

    def test_autocrlf_build_leaves_nothing(self):
        self.assert_refused_leaves_nothing(autocrlf=True, reason="differs from its git blob")

    def refusing_mv(self, folder: str, code: int) -> str:
        """Write a stand-in mv that refuses any move of a .sha256 file with
        exit code, and runs the real mv for every other, so the build fails
        after it has moved its zips into dist/. Return its folder."""
        bin_dir = self.bin_dir(folder)
        self.write_script(bin_dir / "mv",
                          "for a in \"$@\"; do\n"
                          "  case \"$a\" in *.sha256) echo 'mv: refused by the test' >&2; exit %d ;; esac\n"
                          "done\n"
                          "exec %s \"$@\"\n" % (code, sh_word(self.real("mv"))))
        return str(bin_dir)

    def test_failed_move_leaves_nothing(self):
        self.assert_refused_leaves_nothing(path_prefix=self.refusing_mv("bin", 1),
                                           reason="mv: refused by the test")

    def refusing_rm(self, refused: str) -> str:
        """Write a stand-in rm, first on the PATH, that fails, without removing
        anything, at any call with the argument ./<refused>, the name by which
        the removal, run in dist/, removes it, and runs the real rm for every
        other call. It records nothing. Return its folder."""
        bin_dir = self.bin_dir("refusing-rm")
        self.write_script(bin_dir / "rm",
                          "for a in \"$@\"; do\n"
                          "  case \"$a\" in %s) echo 'rm: refused by the test' >&2; exit 1 ;; esac\n"
                          "done\n"
                          "exec %s \"$@\"\n" % (sh_word("./" + refused), sh_word(self.real("rm"))))
        return str(bin_dir)

    def test_failed_removal_of_output_refused(self):
        """After a good build, a build whose removal of the version-named zip
        fails exits 1 with the packager's removal message; that zip is still
        there, and every other earlier output is gone."""
        refused = "cleanlanguage-%s.zip" % self.version
        self.good_build()
        self.plant()
        self.plant_stale()
        code, stderr = self.build(path_prefix=self.refusing_rm(refused))
        self.assertEqual(code, 1, stderr)
        self.assertIn("rm: refused by the test", stderr)
        self.assertIn(REMOVAL_FAILED, stderr)
        self.assertEqual(outputs(self.dist), [refused], "the build removed the wrong set of earlier outputs")
        self.assert_plants_kept()

    def test_moves_staged_zips_before_checksums(self):
        """A stand-in mv records each move into dist/, 1 for each name of
        names, 7 or 9: each is
        `mv -fT -- <work>/<name> <work>/../<name>`, where <work> is a folder
        of dist/ with a work-folder name, the zips of names are in dist/
        before any .sha256 is moved there, and SHA256SUMS is moved last,
        when the other outputs are in dist/."""
        bin_dir, log = self.stand_in("mv")
        self.good_build(path_prefix=bin_dir)
        dist = os.path.realpath(self.dist)
        moves = [(present, args) for present, _, args in self.calls(log)
                 if args and OUTPUT_NAME.fullmatch(os.path.basename(args[-1]))]
        self.assertEqual(len(moves), len(self.names), "the moves into dist/ were %r" % moves)
        self.assertEqual(os.path.basename(moves[-1][1][-1]), "SHA256SUMS",
                         "SHA256SUMS was not the last move into dist/: %r" % moves)
        self.assertEqual(sorted(moves[-1][0]), sorted(n for n in self.names if n != "SHA256SUMS"),
                         "SHA256SUMS was moved into dist/ before the other outputs were there: %r" % moves)
        for present, args in moves:
            self.assertEqual(len(args), 4, "a move into dist/ was %r" % args)
            options, end, source, target = args
            self.assertEqual((options, end), ("-fT", "--"), "a move into dist/ was %r" % args)
            folder, name = os.path.split(source)
            self.assertTrue(WORK_NAME.fullmatch(os.path.basename(folder)),
                            "a move into dist/ took a source outside a work folder: %r" % args)
            self.assertEqual(os.path.realpath(os.path.dirname(folder)), dist,
                             "the work folder of a move is not in dist/: %r" % args)
            self.assertEqual(target, folder + "/../" + name, "a move into dist/ was %r" % args)
            if name.endswith(".sha256"):
                self.assertTrue(all(z in present for z in self.names if z.endswith(".zip")),
                                "a .sha256 was moved into dist/ before the zips were there: %r" % moves)
        self.assertEqual(sorted(os.path.basename(args[-1]) for _, args in moves), self.names)

    def test_no_output_in_dist_during_checks(self):
        bin_dir, log = self.stand_in("unzip")
        self.good_build(path_prefix=bin_dir)
        calls = self.calls(log)
        self.assertTrue(calls, "the build never called unzip")
        for present, _, args in calls:
            self.assertEqual(present, [], "unzip %r ran with %r already in dist/" % (args, present))

    def test_zip_runs_in_layout_folder(self):
        """In a good build with nothing planted, a stand-in zip records 2
        calls: the first writes cleanlanguage.zip in a folder of dist/ with a
        work-folder name and runs in src/ of that folder, so every entry
        carries the 1 top-level cleanlanguage/ folder; the second writes cleanlanguage-plugin-<version>.zip in the same folder
        and runs in plugin/ of it, the 2nd git archive extraction. When the
        version is due, it records a 3rd call, which writes the flat zip in
        the same folder and runs in src/cleanlanguage/ of it. A build
        that runs zip in another folder fails this case after 1 build."""
        bin_dir, log = self.stand_in("zip")
        code, stderr = self.build(path_prefix=bin_dir)
        calls = self.calls(log)
        expected = [("cleanlanguage.zip", ("src",)), (self.plugin_name, ("plugin",))]
        if self.due:
            expected.append((self.flat_names()[0], ("src", "cleanlanguage")))
        self.assertEqual(len(calls), len(expected), "the build called zip %d times: %r" % (len(calls), calls))
        folders = []
        for (_, cwd, args), (expected_name, layout) in zip(calls, expected):
            folder, name = os.path.split(args[-1])
            folders.append(folder)
            self.assertEqual(name, expected_name, "zip wrote %r" % args[-1])
            self.assertTrue(WORK_NAME.fullmatch(os.path.basename(folder)),
                            "zip wrote %r outside a work folder" % args[-1])
            self.assertEqual(os.path.realpath(os.path.dirname(folder)), os.path.realpath(self.dist),
                             "the work folder of zip is not in dist/: %r" % args[-1])
            self.assertEqual(cwd, os.path.realpath(os.path.join(folder, *layout)),
                             "zip ran in %s, not in %s/ of its work folder" % (cwd, "/".join(layout)))
        self.assertEqual(len(set(folders)), 1, "the zip calls wrote into different work folders")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(self.dist), self.names)

    def test_symlinked_dist_refused(self):
        target = self.outside("linked-dist")
        for name in ("cleanlanguage.zip", "cleanlanguage-other.zip", "unrelated.txt"):
            (target / name).write_bytes(b"planted in the link target\n")
        before = snapshot(target)
        self.dist.symlink_to(target, target_is_directory=True)
        code, stderr = self.build()
        self.assertEqual(code, 1, stderr)
        self.assertIn(LINKED_DIST, stderr)
        self.assertTrue(self.dist.is_symlink())
        self.assertEqual(snapshot(target), before, "the build changed the folder that dist points at")

    def test_dangling_symlinked_dist_refused(self):
        target = Path(self.tmp.name) / "absent-dist"
        if target.exists():
            shutil.rmtree(target)
        self.dist.symlink_to(target, target_is_directory=True)
        code, stderr = self.build()
        self.assertEqual(code, 1, stderr)
        self.assertIn(LINKED_DIST, stderr)
        self.assertTrue(self.dist.is_symlink())
        self.assertEqual(os.readlink(self.dist), str(target))
        self.assertFalse(os.path.lexists(target), "the build created the missing folder that dist points at")

    def test_file_dist_refused(self):
        self.dist.write_bytes(KEEP_TEXT)
        code, stderr = self.build()
        self.assertEqual(code, 1, stderr)
        self.assertIn("release-package: dist exists and is not a folder", stderr)
        self.assertTrue(self.dist.is_file() and not self.dist.is_symlink())
        self.assertEqual(self.dist.read_bytes(), KEEP_TEXT)

    def test_fifo_dist_refused(self):
        os.mkfifo(self.dist)
        code, stderr = self.build()
        self.assertEqual(code, 1, stderr)
        self.assertIn("release-package: dist exists and is not a folder", stderr)
        self.assertTrue(stat.S_ISFIFO(self.dist.lstat().st_mode), "the build replaced the FIFO dist")

    def assert_no_work_folder(self, log: Path):
        """Assert that the stand-in mktemp whose log is given was never called,
        so the build was refused before it made its work folder, which it
        makes before it writes to dist/."""
        self.assertEqual(self.calls(log), [], "the build made a work folder before it was refused")

    def test_output_name_folder_kept(self):
        self.plant()
        folder = self.dist / "cleanlanguage.zip"
        folder.mkdir()
        (folder / KEEP).write_bytes(KEEP_TEXT)
        bin_dir, log = self.stand_in("mktemp")
        code, stderr = self.build(path_prefix=bin_dir)
        self.assertEqual(snapshot(folder), {KEEP: KEEP_TEXT}, "the build changed the folder %s" % folder)
        self.assertEqual(code, 1, stderr)
        self.assertIn("release-package: dist/cleanlanguage.zip " + REFUSED_NAME, stderr)
        self.assertEqual(outputs(self.dist), [], "a refused build left output in dist/")
        self.assert_plants_kept()
        self.assert_no_work_folder(log)

    def plant_object(self, kind: str, name: str) -> tuple:
        """Plant at dist/<name> an object of the given kind that the packager
        did not write: "link" (to a file outside dist/), "dangling link" or
        "fifo". Return the object's path and, for a link, its target."""
        path = self.dist / name
        target = None
        if kind == "link":
            target = self.outside("object-target") / "target.txt"
            target.write_bytes(KEEP_TEXT)
            path.symlink_to(target)
        elif kind == "dangling link":
            target = self.outside("object-target") / "absent"
            path.symlink_to(target)
        else:
            os.mkfifo(path)
        return path, target

    def assert_object_unchanged(self, kind: str, path: Path, target):
        self.assertTrue(os.path.lexists(path), "the build removed %s, which it did not write" % path)
        if kind == "fifo":
            self.assertTrue(stat.S_ISFIFO(path.lstat().st_mode), "the build replaced the FIFO %s" % path)
            return
        self.assertTrue(path.is_symlink(), "the build replaced the link %s" % path)
        self.assertEqual(os.readlink(path), str(target))
        if kind == "link":
            self.assertEqual(snapshot(target.parent), {target.name: KEEP_TEXT},
                             "the build changed the file that %s points at" % path)
        else:
            self.assertEqual(snapshot(target.parent), {}, "the build created what %s points at" % path)

    def move_then_fail(self) -> str:
        """Write a stand-in mv, first on the PATH, that runs the real mv and,
        for a move of a .sha256 file, then fails. It records nothing. Return
        its folder. The packager refuses an object at an output name before
        any move, so a build that passes the object cases never calls it; a
        build that reached the moves would fail at the first move of a .sha256
        file, after the rename had replaced the object and before the exit
        trap removed what replaced it, so the case fails without the refusal."""
        bin_dir = self.bin_dir("move-then-fail")
        self.write_script(bin_dir / "mv",
                          "%s \"$@\" || exit\n"
                          "for a in \"$@\"; do\n"
                          "  case \"$a\" in *.sha256) echo 'mv: failed after the move, by the test' >&2; exit 1 ;; esac\n"
                          "done\n" % sh_word(self.real("mv")))
        return str(bin_dir)

    def assert_object_refused(self, kind: str, name: str, failed_move: bool):
        path_prefix = ""
        if failed_move:
            path_prefix = self.move_then_fail()
            self.good_build()
        self.plant()
        if failed_move:
            self.plant_stale()
            # The object takes the place of the good build's output of that name.
            (self.dist / name).unlink()
        path, target = self.plant_object(kind, name)
        bin_dir, log = self.stand_in("mktemp")
        code, stderr = self.build(path_prefix=os.pathsep.join(p for p in (path_prefix, bin_dir) if p))
        self.assert_object_unchanged(kind, path, target)
        self.assertEqual(code, 1, stderr)
        self.assertIn("release-package: dist/%s %s" % (name, REFUSED_NAME), stderr)
        self.assertEqual(outputs(self.dist), [], "a refused build left output in dist/")
        self.assert_plants_kept()
        self.assert_no_work_folder(log)

    def test_link_at_zip_name_refused(self):
        self.assert_object_refused("link", "cleanlanguage.zip", failed_move=False)

    def test_link_at_zip_name_refused_with_failed_move(self):
        self.assert_object_refused("link", "cleanlanguage.zip", failed_move=True)

    def test_link_at_zip_checksum_name_refused(self):
        self.assert_object_refused("link", "cleanlanguage.zip.sha256", failed_move=False)

    def test_link_at_checksum_name_refused(self):
        self.assert_object_refused("dangling link", "cleanlanguage-%s.zip.sha256" % self.version,
                                   failed_move=False)

    def test_link_at_checksum_name_refused_with_failed_move(self):
        self.assert_object_refused("dangling link", "cleanlanguage-%s.zip.sha256" % self.version,
                                   failed_move=True)

    def test_fifo_at_output_name_refused(self):
        self.assert_object_refused("fifo", "cleanlanguage-%s.zip" % self.version, failed_move=False)

    def test_fifo_at_output_name_refused_with_failed_move(self):
        self.assert_object_refused("fifo", "cleanlanguage-%s.zip" % self.version, failed_move=True)

    def test_link_at_flat_zip_name_refused(self):
        self.assert_object_refused("link", self.flat_names()[0], failed_move=False)

    def test_fifo_at_flat_checksum_name_refused(self):
        self.assert_object_refused("fifo", self.flat_names()[1], failed_move=False)

    def wide_locale(self) -> str:
        """The first of WIDE_LOCALES in which a bash [0-9] takes an
        Arabic-Indic digit, or an empty string."""
        for locale in WIDE_LOCALES:
            proc = subprocess.run(["bash", "-c", "[[ $1 =~ ^[0-9]$ ]]", "probe", chr(0x663)],
                                  env=self.packager_env(extra={"LC_ALL": locale}),
                                  stdin=subprocess.DEVNULL, capture_output=True, timeout=BUILD_TIMEOUT)
            if proc.returncode == 0:
                return locale
        return ""

    def test_name_tests_ignore_locale(self):
        """Under a locale in which a bash range takes a digit outside ASCII,
        a good build, with the plants and NON_ASCII_FILES planted, keeps each
        of the latter unchanged and keeps the planted paths."""
        locale = self.wide_locale()
        if not locale:
            self.skipTest("no locale of %s in which a bash range takes a digit outside ASCII is installed"
                          % ", ".join(WIDE_LOCALES))
        self.plant()
        for name in NON_ASCII_FILES:
            with open(os.path.join(os.fsencode(self.dist), name.encode("utf-8")), "wb") as handle:
                handle.write(KEEP_TEXT)
        code, stderr = self.build(extra={"LC_ALL": locale})
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(self.dist), self.names)
        self.assert_plants_kept()
        for name in NON_ASCII_FILES:
            path = os.path.join(os.fsencode(self.dist), name.encode("utf-8"))
            self.assertTrue(os.path.isfile(path), "the build under %s removed %r" % (locale, name))
            with open(path, "rb") as handle:
                self.assertEqual(handle.read(), KEEP_TEXT)

    def assert_inherited_option(self, plant: bool = True, **extra: str):
        """A good build and then a build refused by --bogus, with nothing
        planted again, each with extra in its environment. Without plant,
        the good build starts with an empty dist/, so that no glob of the
        removal matches an entry there."""
        if plant:
            self.good_build(extra=extra)
        else:
            self.dist.mkdir()
            code, stderr = self.build(extra=extra)
            self.assertEqual(code, 0, stderr)
            self.assertEqual(outputs(self.dist), self.names)
        code, stderr = self.build("--bogus", extra=extra)
        self.assertEqual(code, 1, stderr)
        self.assertIn("unknown argument --bogus", stderr)
        self.assertEqual(outputs(self.dist), [], "a refused build left output in dist/")
        if plant:
            self.assert_plants_kept()

    def test_inherited_failglob(self):
        # Nothing is planted: any planted name would give the glob * of the
        # removal a match.
        self.assert_inherited_option(plant=False, BASHOPTS="failglob")

    def test_inherited_dotglob(self):
        self.assert_inherited_option(BASHOPTS="dotglob")

    def test_inherited_nocasematch(self):
        self.assert_inherited_option(BASHOPTS="nocasematch")

    def test_inherited_noglob(self):
        self.assert_inherited_option(SHELLOPTS="noglob")

    def test_inherited_globignore(self):
        self.assert_inherited_option(GLOBIGNORE=GLOBIGNORE_VALUE)

    def test_globignore_from_bash_env(self):
        # Bash 5.3.9 applies a GLOBIGNORE that a BASH_ENV file assigns, but
        # not one that it takes from its environment.
        # Bash expands the value of BASH_ENV before it reads that file, so
        # the case gives its path relative to the root of the clone, where
        # each build starts, which holds no character of the temporary path.
        bash_env = self.outside("bash-env") / "globignore.sh"
        bash_env.write_text("GLOBIGNORE='%s'\n" % GLOBIGNORE_VALUE, encoding="ascii")
        self.assert_inherited_option(BASH_ENV=os.path.relpath(bash_env, self.clone))

    def test_good_build_removes_work_folder(self):
        bin_dir, log = self.trap_stand_ins()
        self.good_build(path_prefix=bin_dir)
        folder = self.work_folder(log)
        self.assertFalse(os.path.lexists(folder), "the build left its work folder %s" % folder)

    def assert_trap(self, move_exit: int, refused: str):
        """A build whose stand-in mv, with move_exit, refuses each move of a
        .sha256 file with that exit code, and whose stand-in rm fails at
        refused, exits with move_exit, or 0 without it; the path that
        refused names is still there, the work folder is gone unless rm
        failed at it, and so is every other output of a failed build."""
        bin_dir, log = self.trap_stand_ins(move_exit, refused)
        self.plant()
        code, stderr = self.build(path_prefix=bin_dir)
        self.assertEqual(code, move_exit, stderr)
        if move_exit:
            self.assertIn("mv: refused by the test", stderr)
        folder = self.work_folder(log)
        if refused == "@1":
            self.assertTrue(folder.is_dir(), "the stand-in rm did not keep %s" % folder)
        else:
            self.assertFalse(os.path.lexists(folder), "the build left its work folder %s" % folder)
        expected = [] if move_exit else list(self.names)
        if refused.startswith("./"):
            expected.append(refused[len("./"):])
        if refused == "@1":
            expected.append(folder.name)
        self.assertEqual(outputs(self.dist), sorted(expected), "the exit trap removed the wrong set of outputs")
        self.assert_plants_kept()
        if refused == "@1":
            shutil.rmtree(folder)

    def test_failed_build_keeps_exit_code_and_removes_work_folder(self):
        self.assert_trap(MOVE_EXIT, "")

    def test_trap_continues_after_failed_output_removal(self):
        self.assert_trap(MOVE_EXIT, "./cleanlanguage.zip")

    def test_failed_build_keeps_exit_code_after_failed_work_folder_removal(self):
        self.assert_trap(MOVE_EXIT, "@1")

    def test_good_build_exits_0_after_failed_work_folder_removal(self):
        self.assert_trap(0, "@1")

    def test_name_test_edges(self):
        """After a good build, a build refused by --bogus keeps the planted
        paths, among them the regular file Cleanlanguage.zip (an output name
        with a capital initial, which the near misses hold), and removes the
        2 outputs of version 11111111111.0.0, whose first part has 11
        digits."""
        self.assertIn("Cleanlanguage.zip", self.output_misses)
        self.good_build()
        kept_file = self.dist / "Cleanlanguage.zip"
        for name in ("cleanlanguage-11111111111.0.0.zip", "cleanlanguage-11111111111.0.0.zip.sha256"):
            (self.dist / name).write_bytes(b"stale\n")
        code, stderr = self.build("--bogus")
        self.assertEqual(code, 1, stderr)
        self.assertIn("unknown argument --bogus", stderr)
        self.assertTrue(kept_file.is_file(), "the build removed %s" % kept_file)
        self.assertEqual(outputs(self.dist), [], "a refused build left output in dist/")
        self.assert_plants_kept()

    @classmethod
    def real_path(cls, path: str) -> str:
        """path with the path of the temporary folder, as the test gave it,
        replaced by the real path of that folder, root."""
        given = os.path.abspath(cls.tmp.name)
        if path == given or path.startswith(given + os.sep):
            return cls.root + path[len(given):]
        return path

    def stated_removal(self, path: str, before: dict) -> bool:
        """Whether the packager states that a build may remove or replace
        path, a real path: a path of the temporary folder below no symbolic
        link of before that did not exist before the build, or a regular
        file directly in dist/ with an output name. before is lstat_tree of
        the temporary folder just before the build."""
        if not path.startswith(self.root + os.sep):
            return False
        folder = os.path.dirname(path)
        while folder != self.root:
            if stat.S_ISLNK(before.get(folder, 0)):
                return False
            folder = os.path.dirname(folder)
        if path not in before:
            return True
        return (os.path.dirname(path) == self.real_path(str(self.dist))
                and OUTPUT_NAME.fullmatch(os.path.basename(path)) is not None and stat.S_ISREG(before[path]))

    def traced_build(self, script: Path, *args: str, autocrlf: bool = False, path_prefix: str = "") -> tuple:
        """Run script as run_packager does, under strace, and return its exit
        code, its error output, each path that the build removed or
        replaced, as (process id, call, real path), and those of them that
        stated_removal refuses. The case fails, rather than passing without
        a trace, when strace is not on the PATH, writes to the build's error
        output, or records no chdir of the build into the clone."""
        self.assertIsNotNone(shutil.which("strace"),
                             "strace is not on the PATH; this case needs it to see what a build removes")
        trace = self.outside("trace") / "calls.trace"
        before = lstat_tree(self.root)
        code, stderr = self.run_packager(script, *args, autocrlf=autocrlf, path_prefix=path_prefix, trace=trace)
        self.assertNotIn("strace: ", stderr, "strace could not trace the build")
        self.assertTrue(trace.is_file(), "strace wrote no trace of the build: %s" % stderr)
        removed, entered = traced_removals(trace, str(self.clone))
        self.assertIn(self.real_path(str(self.clone)), [self.real_path(p) for p in entered],
                      "the trace records no chdir of the build into the clone, so strace did not trace it")
        removed = [(pid, call, self.real_path(path)) for pid, call, path in removed]
        return code, stderr, removed, [r for r in removed if not self.stated_removal(r[2], before)]

    def test_removals_only_as_stated(self):
        """Under strace, a good build, a build refused by the blob check, a
        build whose move of the .sha256 files fails, and a build refused by
        --bogus each remove or replace only what stated_removal allows; each
        but the last removes the work folder at the path that the stand-in
        mktemp recorded, and the last makes none."""
        for label, args, autocrlf, move_exit in (("good", (), False, 0), ("blob", (), True, 0),
                                                  ("move", (), False, MOVE_EXIT), ("bogus", ("--bogus",), False, 0)):
            with self.subTest(label):
                self.setUp()
                bin_dir, work_log = self.trap_stand_ins(move_exit)
                self.plant()
                code, stderr, removed, refused = self.traced_build(
                    self.clone / "tools" / "release-package.sh", *args, autocrlf=autocrlf, path_prefix=bin_dir)
                self.assertEqual(code, {"good": 0, "blob": 1, "move": MOVE_EXIT, "bogus": 1}[label], stderr)
                self.assertEqual(refused, [], "the build removed or replaced paths that it does not state")
                if label == "bogus":
                    self.assertFalse(work_log.exists(), "the build refused by --bogus made a work folder")
                else:
                    folder = self.real_path(str(self.work_folder(work_log)))
                    self.assertIn(folder, [path for _, _, path in removed],
                                  "the trace shows no removal of the work folder %s" % folder)
                self.assert_plants_kept()

    def test_trace_reports_each_form(self):
        """A good build with no added form, and with each form of
        ORACLE_FORMS added at the end of a copy of the packager, runs under
        the trace of traced_build: the control gives no refused path, and
        each form gives exactly the paths that it names, real, and no other."""
        packager = (self.clone / "tools" / "release-package.sh").read_text(encoding="utf-8")
        script = self.clone / "tools" / "release-package-oracle.sh"
        clone = self.real_path(str(self.clone))
        try:
            for form, paths in (("", ()),) + ORACLE_FORMS:
                with self.subTest(form or "control"):
                    self.setUp()
                    self.plant()
                    plant = self.outside("oracle-plant")
                    (plant / KEEP).write_bytes(KEEP_TEXT)
                    added = form.replace("@PLANT", sh_word(plant))
                    script.write_bytes(os.fsencode(packager.rstrip("\n") + "\n" + added + "\n"))
                    _, stderr, _, refused = self.traced_build(script)
                    expected = sorted(p.replace("@PLANT", self.real_path(str(plant))) if p.startswith("@PLANT")
                                      else os.path.join(clone, p) for p in paths)
                    self.assertEqual(sorted({path for _, _, path in refused}), expected,
                                     "the trace refused %r: %s" % (refused, stderr))
        finally:
            if script.exists():
                script.unlink()

    def test_leftover_work_folders_kept(self):
        """A folder with a work-folder name that holds a file, as a SIGKILL
        could leave, is kept unchanged by a good build, by a build refused
        by --bogus, by a build refused by the blob check, and by a build
        whose move of the .sha256 files fails."""
        self.good_build()
        for label, args, autocrlf, prefix in (("bogus", ("--bogus",), False, ""), ("blob", (), True, ""),
                                              ("move", (), False, self.refusing_mv("leftover-mv", 1))):
            with self.subTest(label):
                code, stderr = self.build(*args, autocrlf=autocrlf, path_prefix=prefix)
                self.assertEqual(code, 1, stderr)
                self.assertEqual(outputs(self.dist), [], "a refused build left output in dist/")
                self.assert_plants_kept()

    def test_dist_link_after_mkdir_refused(self):
        """A stand-in mkdir, at the build's `mkdir -p dist`, first puts at
        dist a symbolic link to a folder outside the clone that holds a file
        named cleanlanguage.zip, then runs the real mkdir. The build exits 1
        with the message for a linked dist before it makes its work folder;
        the outside folder is unchanged."""
        target = self.outside("late-linked-dist")
        (target / "cleanlanguage.zip").write_bytes(b"a reader's file\n")
        before = snapshot(target)
        bin_dir, log = self.stand_in("mktemp")
        mkdir_dir = self.bin_dir("linking-mkdir")
        made = mkdir_dir / "linked"
        self.write_script(mkdir_dir / "mkdir",
                          "if [ \"$1\" = -p ] && [ \"$2\" = dist ] && [ ! -e %s ]; then\n"
                          "  : > %s\n"
                          "  %s -s %s dist || exit 1\n"
                          "fi\n"
                          "exec %s \"$@\"\n" % (sh_word(made), sh_word(made), sh_word(self.real("ln")),
                                                sh_word(target), sh_word(self.real("mkdir"))))
        code, stderr = self.build(path_prefix=os.pathsep.join((str(mkdir_dir), bin_dir)))
        self.assertTrue(made.exists(), "the stand-in mkdir never linked dist")
        self.assertEqual(code, 1, stderr)
        self.assertIn(LINKED_DIST, stderr)
        self.assertTrue(self.dist.is_symlink())
        self.assertEqual(snapshot(target), before, "the build changed the folder that dist points at")
        self.assert_no_work_folder(log)

    def last_cmp(self, bin_dir: Path, action: str):
        """Write into bin_dir a stand-in cmp that runs the real cmp and, after
        its call number cmp_count, the last check before the moves, runs
        the sh lines of action."""
        count = bin_dir / "cmp-count"
        self.write_script(bin_dir / "cmp",
                          "%s \"$@\"\n"
                          "rc=$?\n"
                          "n=$(($(cat %s 2>/dev/null || echo 0) + 1))\n"
                          "echo \"$n\" > %s\n"
                          "if [ \"$n\" -eq %d ]; then\n"
                          "%s"
                          "fi\n"
                          "exit \"$rc\"\n" % (sh_word(self.real("cmp")), sh_word(count), sh_word(count),
                                              self.cmp_count, action))

    def test_folder_at_output_name_after_refusal_fails_move(self):
        """A stand-in cmp, after its last call, makes a folder holding KEEP
        at dist/cleanlanguage.zip. The first move, `mv -fT`, fails rather
        than move the zip into that folder; the folder is unchanged, and
        dist/ holds no zip and no .sha256."""
        bin_dir = self.bin_dir("folder-cmp")
        folder = self.dist / "cleanlanguage.zip"
        self.last_cmp(bin_dir, "%s %s || exit 1\n"
                               "printf 'a file the packager does not write\\n' > %s || exit 1\n"
                      % (sh_word(self.real("mkdir")), sh_word(folder), sh_word(folder / KEEP)))
        code, stderr = self.build(path_prefix=str(bin_dir))
        self.assertTrue(folder.is_dir(), "the stand-in cmp never made the folder")
        self.assertNotEqual(code, 0, stderr)
        self.assertEqual(snapshot(folder), {KEEP: KEEP_TEXT}, "the build moved into, or changed, %s" % folder)
        self.assertEqual(outputs(self.dist), [], "dist/ holds %r" % outputs(self.dist))

    def test_work_folder_moved_before_moves_fails(self):
        """A stand-in cmp, after its last call, moves the work folder into a
        folder outside the clone. The first move fails, since its source is
        no longer at the path that mktemp gave; the moved folder holds src/,
        plugin/ and the staged files of names, 7 or 9, and dist/ holds no
        output and no work folder."""
        bin_dir, log = self.trap_stand_ins()
        outside = self.outside("moved-work-parent")
        self.last_cmp(Path(bin_dir), "%s \"$(cat %s)\" %s || exit 1\n"
                      % (sh_word(self.real("mv")), sh_word(Path(bin_dir) / "first-work-folder"),
                         sh_word(str(outside) + "/")))
        code, stderr = self.build(path_prefix=bin_dir)
        self.assertNotEqual(code, 0, stderr)
        entries = sorted(outside.iterdir())
        self.assertEqual(len(entries), 1, "the outside folder holds %r" % entries)
        self.assertEqual(entries[0].name, self.work_folder(log).name)
        self.assertEqual(sorted(p.name for p in entries[0].iterdir()), sorted(self.names + ["src", "plugin"]))
        self.assertEqual(outputs(self.dist), [], "dist/ holds %r" % outputs(self.dist))

    def test_relative_invocation_ignores_cdpath(self):
        """A good build started as `bash tools/release-package.sh` in the
        root of the clone, with CDPATH naming a folder outside the clone
        that holds tools/ and dist/cleanlanguage.zip, exits 0 and writes the
        7 outputs in the dist/ of the clone; the outside folder is
        unchanged. A cd to tools/.. that followed CDPATH would enter the
        outside folder, and the first removal would remove its zip."""
        decoy = self.outside("cdpath-decoy")
        (decoy / "tools").mkdir()
        (decoy / "dist").mkdir()
        (decoy / "dist" / "cleanlanguage.zip").write_bytes(b"a reader's file\n")
        before = snapshot(decoy)
        code, stderr = self.run_packager(Path("tools") / "release-package.sh", extra={"CDPATH": str(decoy)})
        self.assertEqual(snapshot(decoy), before, "the build changed the folder that CDPATH names")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(outputs(self.dist), self.names)

    def builtin_stand_in(self, name: str, body: str) -> tuple:
        """A stand-in for the bash builtin name, as an environment entry that
        exports to the build's bash a function of that name, which bash runs
        in place of its builtin; body is the text of the function, in which
        %(log)s gives the path of its log as 1 shell word. Return the entry
        and the log, which does not exist yet."""
        log = Path(self.tmp.name) / ("%s-calls.log" % name)
        if log.exists():
            log.unlink()
        return {"BASH_FUNC_%s%%%%" % name: body % {"log": sh_word(log)}}, log

    def kill_not_knowing(self, names: tuple) -> tuple:
        """A stand-in kill that writes 1 record of the arguments of each call
        to its log; at `kill -l NAME` for a NAME of names it then fails with
        a message, as bash does for a name that it does not know, and it
        passes every other call to the builtin. Return the entry and the
        log."""
        return self.builtin_stand_in("kill", (
            "() { printf '%%s\\000' \"$#\" \"$@\" >> %(log)s; "
            "if [ \"$1\" = -l ]; then case \"$2\" in " + "|".join(names) + ") "
            "printf 'kill: %%s: invalid signal specification\\n' \"$2\" >&2; return 1 ;; esac; fi; "
            "builtin kill \"$@\"; }"))

    def recording_trap(self) -> tuple:
        """A stand-in trap that writes 1 record of each call to its log, the
        shell options that BASHOPTS lists at that call and then each
        argument, and passes the call to the builtin. Return the entry and
        the log."""
        return self.builtin_stand_in("trap", (
            "() { printf '%%s\\000' \"$(($# + 1))\" \"$BASHOPTS\" \"$@\" >> %(log)s; "
            "builtin trap \"$@\"; }"))

    def shopt_not_knowing(self, name: str) -> tuple:
        """A stand-in shopt that writes 1 record of the arguments of each call
        to its log; at a call that names the option name it then fails with
        a message, as bash does for an option that it does not know, once it
        has passed the call without that name to the builtin when the call
        names another option, and it passes every other call to the builtin.
        Return the entry and the log."""
        return self.builtin_stand_in("shopt", (
            "() { printf '%%s\\000' \"$#\" \"$@\" >> %(log)s; "
            "local a named= rest=(); "
            "for a in \"$@\"; do case \"$a\" in " + name + ") ;; -*) rest+=(\"$a\") ;; "
            "*) rest+=(\"$a\"); named=1 ;; esac; done; "
            "if [ \"${#rest[@]}\" -lt \"$#\" ]; then "
            "printf 'shopt: %%s: invalid shell option name\\n' " + name + " >&2; "
            "if [ -n \"$named\" ]; then builtin shopt \"${rest[@]}\"; fi; return 1; fi; "
            "builtin shopt \"$@\"; }"))

    def assert_traps(self, log: Path, expected: list):
        """Assert that the build, through the stand-in trap whose log is
        given, trapped each signal number of expected, and no other, once
        with the action exit 128 plus that number, and that its exit trap
        then ignored exactly those numbers."""
        calls = [fields[1:] for fields in self.records(log)]
        exits = [args for args in calls if args and args[0].startswith("exit ")]
        for args in exits:
            self.assertEqual(len(args), 2, "the build set the trap %r" % args)
            self.assertEqual(args[0], "exit %d" % (128 + int(args[1])), "the build set the trap %r" % args)
        self.assertEqual(sorted(int(args[1]) for args in exits), expected,
                         "the build trapped %r" % [args[1] for args in exits])
        ignored = [sorted(int(n) for n in args[1:]) for args in calls if args and args[0] == ""]
        self.assertEqual(ignored, [expected], "the exit trap ignored %r" % ignored)

    def test_unknown_signal_names_skipped(self):
        """With a stand-in trap that records each call, a good build traps
        each signal of TRAPPED_SIGNALS with exit 128 plus its number, and its
        exit trap ignores the same signals. With a stand-in kill as well that
        records each call and does not know 1 name of SIGNAL_NAMES at a time,
        and then the names of NON_LINUX_NAMES together, a good build exits 0,
        writes the 7 outputs and keeps the plants; each call of the stand-in
        kill was `kill -l NAME` for a NAME of SIGNAL_NAMES, and 1 or more of
        them for a name that it does not know; and the build traps, and its
        exit trap ignores, each signal of TRAPPED_SIGNALS but that of a name
        that it does not know and, when RTMIN or RTMAX is among those names,
        the real-time range, so an unknown name makes the build drop no other
        signal. With NON_LINUX_NAMES unknown and the stand-in trap, SIGSYS,
        which comes after STKFLT and PWR in the packager's list, still ends
        a build with 159 while a stand-in mv holds the move of the .sha256
        files, and the build leaves no output; each call of the stand-in
        kill was `kill -l NAME` for a NAME of SIGNAL_NAMES, the build asked
        it for SYS after 1 or more names that it does not know, and the
        build trapped, and its exit trap ignored, each signal of
        TRAPPED_SIGNALS but SIGSTKFLT, SIGPWR and the real-time range, so a
        packager that drops SIGSYS, or asks for no unknown name before SYS,
        fails this subtest."""
        with self.subTest(unknown="none"):
            self.setUp()
            extra, trap_log = self.recording_trap()
            self.good_build(extra=extra)
            self.assert_traps(trap_log, sorted(TRAPPED_SIGNALS))
        for names in [(name,) for name in SIGNAL_NAMES] + [NON_LINUX_NAMES]:
            with self.subTest(unknown=" ".join(names)):
                self.setUp()
                extra, log = self.kill_not_knowing(names)
                trap_entry, trap_log = self.recording_trap()
                extra.update(trap_entry)
                self.good_build(extra=extra)
                asked = self.records(log)
                self.assertTrue(all(len(a) == 2 and a[0] == "-l" and a[1] in SIGNAL_NAMES for a in asked),
                                "the stand-in kill recorded %r" % asked)
                self.assertTrue(any(a[1] in names for a in asked),
                                "the build never asked the stand-in kill for %s: %r" % (", ".join(names), asked))
                self.assert_traps(trap_log, trapped_without(names))
        with self.subTest(unknown=" ".join(NON_LINUX_NAMES), signal="SIGSYS"):
            self.setUp()
            extra, log = self.kill_not_knowing(NON_LINUX_NAMES)
            trap_entry, trap_log = self.recording_trap()
            extra.update(trap_entry)
            self.assert_signal_ends_build(signal.SIGSYS, 128 + signal.SIGSYS, extra=extra)
            asked = self.records(log)
            self.assertTrue(all(len(a) == 2 and a[0] == "-l" and a[1] in SIGNAL_NAMES for a in asked),
                            "the stand-in kill recorded %r" % asked)
            names = [a[1] for a in asked]
            self.assertIn("SYS", names, "the build never asked the stand-in kill for SYS: %r" % names)
            self.assertTrue(set(names[:names.index("SYS")]) & set(NON_LINUX_NAMES),
                            "the build asked the stand-in kill for no unknown name before SYS: %r" % names)
            self.assert_traps(trap_log, trapped_without(NON_LINUX_NAMES))

    def test_unknown_shell_options_skipped(self):
        """For each option of SHELL_OPTIONS_OFF, with a stand-in shopt that
        records each call and does not know that option, with the other 4
        turned on through BASHOPTS, and with a stand-in trap that records the
        shell options at each call, a good build exits 0, writes the 7
        outputs and keeps the plants; the build asked the stand-in shopt
        about that option; and at each trap that it set, its shell options
        held dotglob and none of SHELL_OPTIONS_OFF, so an option that the
        shell does not know leaves no other turned on."""
        for name in SHELL_OPTIONS_OFF:
            with self.subTest(unknown=name):
                self.setUp()
                extra, log = self.shopt_not_knowing(name)
                trap_entry, trap_log = self.recording_trap()
                extra.update(trap_entry)
                extra["BASHOPTS"] = ":".join(o for o in SHELL_OPTIONS_OFF if o != name)
                self.good_build(extra=extra)
                asked = self.records(log)
                self.assertTrue(any(name in args for args in asked),
                                "the build never asked the stand-in shopt about %s: %r" % (name, asked))
                options = [fields[0] for fields in self.records(trap_log)]
                self.assertTrue(options, "the build set no trap")
                for held in options:
                    self.assertIn("dotglob", held.split(":"), "a trap was set with the options %s" % held)
                    self.assertEqual(set(held.split(":")) & set(SHELL_OPTIONS_OFF), set(),
                                     "a trap was set with the options %s" % held)

    @staticmethod
    def end_left_group(pid_file: Path):
        """End with SIGKILL the process group whose number pid_file holds,
        that of a process that left the process group of a build, if it
        still runs."""
        try:
            os.killpg(int(pid_file.read_text().strip()), signal.SIGKILL)
        except (OSError, ValueError):
            pass

    def test_build_past_its_limit_ends_within_bound(self):
        """A build by a stand-in script, with a time limit of 1 second, that
        starts in its own process group a child that writes a file after 3
        seconds, starts under job control (set -m) a process that leaves
        that group and keeps the build's output open, and then sleeps,
        makes run_packager raise the timeout within the limit plus twice
        REAP_TIMEOUT and 5 seconds, long before that process ends; the
        child never writes its file, since the test ended the build's
        process group with SIGKILL. A wait for the output with no bound
        would last until that process ends, and this case would fail."""
        folder = self.outside("timeout-build")
        late, pid_file, script = folder / "late", folder / "left-group", folder / "build.sh"
        limit = 1
        bound = limit + 2 * REAP_TIMEOUT + 5
        script.write_bytes(os.fsencode("(sleep 3; : > %s) &\n"
                                       "set -m\n"
                                       "sleep %d &\n"
                                       "printf '%%s\\n' \"$!\" > %s\n"
                                       "set +m\n"
                                       "sleep %d\n" % (sh_word(late), bound + 30, sh_word(pid_file), bound + 30)))
        self.addCleanup(self.end_left_group, pid_file)
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            self.run_packager(script, timeout=limit)
        elapsed = time.monotonic() - start
        self.assertTrue(pid_file.exists(), "the build never started the process that leaves its group")
        self.assertLess(elapsed, bound, "the timeout was raised after %.1f seconds" % elapsed)
        time.sleep(max(0.0, 4 - elapsed))
        self.assertFalse(late.exists(), "a child in the build's process group outlived the timeout")


class DistSignalTests(DistBuilds, unittest.TestCase):
    """The 12 dist cases whose names start with test_sighup_, test_sigint_,
    test_sigterm_ or test_other_signals_, with each member that only those
    cases use, themselves or through another member."""

    def holding_rm(self, bin_dir: Path, end_removal: bool = False):
        """Write into bin_dir a stand-in rm that, at its first call with an
        argument that starts with ./ (a removal in dist/), writes held and
        waits for go, then runs the real rm. With end_removal, it instead
        kills, with SIGKILL, the subshell that called it, in which that
        removal runs, and exits 1 without removing anything, so that the
        removal ends half done. Return held and go."""
        held, go = bin_dir / "held", bin_dir / "go"
        self.write_script(bin_dir / "rm",
                          "for a in \"$@\"; do\n"
                          "  case \"$a\" in ./*)\n"
                          "    if [ ! -e %s ]; then\n"
                          "      : > %s\n"
                          "      n=0\n"
                          "      while [ ! -e %s ] && [ \"$n\" -lt 1200 ]; do sleep 0.1; n=$((n + 1)); done\n"
                          "%s"
                          "    fi\n"
                          "    break ;;\n"
                          "  esac\n"
                          "done\n"
                          "exec %s \"$@\"\n"
                          % (sh_word(held), sh_word(held), sh_word(go),
                             "      kill -9 \"$PPID\"\n      exit 1\n" if end_removal else "",
                             sh_word(self.real("rm"))))
        return held, go

    def test_other_signals_during_move_leave_nothing(self):
        """Each signal of OTHER_SIGNALS, sent while a stand-in mv holds the
        move of the .sha256 files, ends the build with 128 plus its number,
        and the build leaves no zip and no .sha256 in dist/."""
        for sig in OTHER_SIGNALS:
            with self.subTest(signal=signal_label(sig)):
                self.setUp()
                self.assert_signal_ends_build(sig, 128 + sig)

    def test_sigterm_during_move_leaves_nothing(self):
        self.assert_signal_ends_build(signal.SIGTERM, 143)

    def test_sighup_during_move_leaves_nothing(self):
        self.assert_signal_ends_build(signal.SIGHUP, 129)

    def test_sigint_during_move_leaves_nothing(self):
        self.assert_signal_ends_build(signal.SIGINT, 130)

    def assert_signal_during_first_removal(self, sig: int, code: int):
        """After a good build, with the plants and the stale outputs planted
        again, a build refused by --bogus whose stand-in rm holds the first
        removal in dist/ until the test has sent sig to the build, and then
        ends that removal half done by killing the subshell in which it
        runs, must exit with code and leave no zip and no .sha256 in dist/,
        neither the good build's nor a stale one: only its exit trap can
        remove the rest of them."""
        self.good_build()
        self.plant()
        self.plant_stale()
        bin_dir = self.bin_dir("holding-rm")
        held, go = self.holding_rm(bin_dir, end_removal=True)
        proc = self.popen_build("--bogus", path_prefix=str(bin_dir))
        stderr = self.held_signal(proc, held, go, sig, "the first removal never removed an entry of dist/")
        self.assertEqual(proc.returncode, code, stderr)
        self.assertNotIn("unknown argument --bogus", stderr)
        self.assertEqual(outputs(self.dist), [], "a build ended during its first removal left output in dist/")
        self.assert_plants_kept()

    def test_sigterm_during_first_removal_leaves_nothing(self):
        self.assert_signal_during_first_removal(signal.SIGTERM, 143)

    def test_sighup_during_first_removal_leaves_nothing(self):
        self.assert_signal_during_first_removal(signal.SIGHUP, 129)

    def test_sigint_during_first_removal_leaves_nothing(self):
        self.assert_signal_during_first_removal(signal.SIGINT, 130)

    def test_other_signals_during_first_removal_leave_nothing(self):
        """As the 3 cases above, for each signal of OTHER_SIGNALS, with 128
        plus its number as the exit code."""
        for sig in OTHER_SIGNALS:
            with self.subTest(signal=signal_label(sig)):
                self.setUp()
                self.assert_signal_during_first_removal(sig, 128 + sig)

    def assert_signal_during_trap(self, sig: int):
        """A build whose stand-in mv refuses each move of a .sha256 file with
        MOVE_EXIT, and whose stand-in rm holds the first removal of the exit
        trap until the test has sent sig to every process of the build's
        process group, must still complete the removals of the trap and exit
        with MOVE_EXIT. Nothing is planted, so the trap makes the first
        removal in dist/ of the build. The subshell of that removal and the
        stand-in rm receive sig too: they keep a signal that the trap
        ignores ignored, but take the default action for 1 that it catches
        with a handler, so such a trap lets sig end the removal."""
        bin_dir, log = self.trap_stand_ins(MOVE_EXIT)
        held, go = self.holding_rm(Path(bin_dir))
        proc = self.popen_build(path_prefix=bin_dir)
        stderr = self.held_signal(proc, held, go, sig, "the exit trap never removed an output from dist/",
                                  group=True)
        self.assertEqual(proc.returncode, MOVE_EXIT, stderr)
        self.assertIn("mv: refused by the test", stderr)
        self.assertEqual(outputs(self.dist), [], "a signal cut the removals of the exit trap short")
        folder = self.work_folder(log)
        self.assertFalse(os.path.lexists(folder), "the build left its work folder %s" % folder)

    def test_sigterm_during_exit_trap_ignored(self):
        self.assert_signal_during_trap(signal.SIGTERM)

    def test_sighup_during_exit_trap_ignored(self):
        self.assert_signal_during_trap(signal.SIGHUP)

    def test_sigint_during_exit_trap_ignored(self):
        self.assert_signal_during_trap(signal.SIGINT)

    def test_other_signals_during_exit_trap_ignored(self):
        """As the 3 cases above, for each signal of OTHER_SIGNALS."""
        for sig in OTHER_SIGNALS:
            with self.subTest(signal=signal_label(sig)):
                self.setUp()
                self.assert_signal_during_trap(sig)


class ChecksumFormTests(unittest.TestCase):
    """Case 58: checksum_form, the reader of case 57, on texts that the
    test writes; no build runs."""

    ZIP = "cleanlanguage-1.0.0.zip"
    DIGEST = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

    def test_the_form_of_a_good_build_is_taken(self):
        self.assertTrue(checksum_form(("%s  %s\n" % (self.DIGEST, self.ZIP)).encode("ascii"), self.ZIP))

    def test_each_faulty_text_is_refused(self):
        digest, name = self.DIGEST, self.ZIP
        self.assertNotEqual(digest.upper(), digest, "the digest of the case holds no letter")
        for fault, text in (
                ("a star before the name", "%s *%s\n" % (digest, name)),
                ("1 blank", "%s %s\n" % (digest, name)),
                ("./ before the name", "%s  ./%s\n" % (digest, name)),
                ("CR LF at the end", "%s  %s\r\n" % (digest, name)),
                ("no final LF", "%s  %s" % (digest, name)),
                ("2 lines", "%s  %s\n%s  %s\n" % (digest, name, digest, name)),
                ("63 digits", "%s  %s\n" % (digest[:63], name)),
                ("digits in upper case", "%s  %s\n" % (digest.upper(), name))):
            with self.subTest(fault):
                self.assertFalse(checksum_form(text.encode("ascii"), name), "%s was taken: %r" % (fault, text))


class TraceReaderTests(unittest.TestCase):
    """Case 27: the reader of the trace of cases 16 and 17, on traces that
    the test writes in the form of strace -f -qq -xx -y; no build runs, and
    strace is not needed."""

    CLONE = "100   clone(child_stack=NULL, flags=CLONE_CHILD_CLEARTID|CLONE_CHILD_SETTID|SIGCHLD"
    FORK = CLONE + ", child_tidptr=0x7f0a) = 101"
    SHARED = ("100   clone(child_stack=0x7f0b, flags=CLONE_VM|CLONE_FS|CLONE_FILES|CLONE_SIGHAND|CLONE_THREAD"
              "|CLONE_SYSVSEM, parent_tid=[101], tls=0x7f0c, child_tidptr=0x7f0d) = 101")
    # The start of a call by process 100 of each name of FORKING_CALLS, to
    # which a trace adds the end of the call.
    MAKERS = {"clone": CLONE,
              "clone3": "100   clone3({flags=CLONE_VM|CLONE_VFORK, exit_signal=SIGCHLD, stack=0x7f0e,"
                        " stack_size=0x9000}, 88",
              "fork": "100   fork(", "vfork": "100   vfork("}

    def made(self, form: str, name: str, *children: str, pid: int = 100) -> list:
        """The lines of the call of MAKERS with the name name, made by
        process pid, in the form form of MADE: the lines of that form of
        CUT_SHORT, or for "ended as unavailable" the call with
        ) = ? <unavailable>, with children, the lines of other processes,
        in place of OTHER, or last where the form does not place it."""
        return self.written(form, name, self.MAKERS[name][len("100   "):], *children, pid=pid)

    def written(self, form: str, name: str, call: str, *children: str, pid: int) -> list:
        """The lines of call, the start of a call with the name name, made
        by process pid, in the form form of MADE, as made writes them."""
        lines = (["{call}) = ? <unavailable>"] if form == "ended as unavailable"
                 else list(self.CUT_SHORT[form]))
        if self.OTHER not in lines:
            lines.append(self.OTHER)
        found = []
        for line in lines:
            found += children if line is self.OTHER else ["%d   %s" % (pid, line.format(call=call, name=name))]
        return found

    def chained(self, form: str, name: str, count: int, *children: str) -> list:
        """The lines of count calls of MAKERS with the name name, in the
        form form of MADE, by processes 100 to 99 plus count, after lines
        in which process 100 makes each of the others by clone; each call
        is written as made writes it, with the lines of the call of the
        next process in place of children, and the last with children."""
        lines = list(children)
        for pid in range(99 + count, 99, -1):
            lines = self.made(form, name, *lines, pid=pid)
        return ["%s, child_tidptr=0x7f0a) = %d" % (self.CLONE, pid) for pid in range(101, 100 + count)] + lines

    # The start of a call that makes a process, by any process, for each
    # name of MAKERS, and for clone and clone3 also with CLONE_FS.
    CUTTERS = {**{name: start[len("100   "):] for name, start in MAKERS.items()},
               "clone with CLONE_FS": ("clone(child_stack=0x7f0b, flags=CLONE_VM|CLONE_FS|CLONE_FILES|CLONE_SIGHAND"
                                       "|CLONE_THREAD|CLONE_SYSVSEM, parent_tid=[0], tls=0x7f0c, child_tidptr=0x7f0d"),
               "clone3 with CLONE_FS": ("clone3({flags=CLONE_VM|CLONE_FS|CLONE_FILES|CLONE_SIGHAND|CLONE_THREAD"
                                        "|CLONE_SYSVSEM, exit_signal=0, stack=0x7f0e, stack_size=0x9000}, 88")}
    # The processes that make a call of CUTTERS that strace cut short in a
    # trace of allowance_trace.
    OWNERS = ("a process whose folder is known", "a process whose folder is not known", "a process with no maker")
    # The kinds of the first call of a process with no maker in a trace of
    # allowance_trace: an unread call, and each name of TRACED_CALLS, with
    # clone and clone3 also with CLONE_FS.
    FIRST_KINDS = ("an unread call", *(name for name in TRACED_CALLS if name not in FORKING_CALLS), *CUTTERS)

    @staticmethod
    def orders(calls: int, processes: int) -> list:
        """Every order, as a string of C for a call that strace cut short
        and N for a process with no maker, with at most calls C, at most
        processes N and at least 1 N, in which each N but the last finds a
        C before it that no earlier N used."""
        found = []
        for length in range(1, calls + processes + 1):
            for bits in range(2 ** length):
                order = "".join("CN"[bits >> index & 1] for index in range(length))
                if order.count("C") > calls or not 0 < order.count("N") <= processes:
                    continue
                left = 0
                for index, step in enumerate(order):
                    left += 1 if step == "C" else -1
                    if left < 0 and index < length - 1:
                        break
                else:
                    found.append(order)
        return found

    def first_call(self, kind: str, pid: int) -> tuple:
        """(start, name, paths) for the first call of the kind kind of
        FIRST_KINDS by process pid: the start of the call, to which a trace
        adds its end, its name, and the absolute paths that it removes or
        replaces when it is not refused."""
        path, other = "/clone/%d" % pid, "/clone/%d.new" % pid
        if kind in self.CUTTERS:
            return self.CUTTERS[kind], kind.split()[0], []
        starts = {"an unread call": (TRACE_UNREAD, []),
                  "unlink": ("unlink(%s" % self.hexed(path), [path]),
                  "unlinkat": ("unlinkat(AT_FDCWD</clone>, %s, 0" % self.hexed(path), [path]),
                  "rmdir": ("rmdir(%s" % self.hexed(path), [path]),
                  "rename": ("rename(%s, %s" % (self.hexed(other), self.hexed(path)), [other, path]),
                  "renameat": ("renameat(AT_FDCWD</clone>, %s, AT_FDCWD</clone>, %s"
                               % (self.hexed(other), self.hexed(path)), [other, path]),
                  "renameat2": ("renameat2(AT_FDCWD</clone>, %s, AT_FDCWD</clone>, %s, RENAME_NOREPLACE"
                                % (self.hexed(other), self.hexed(path)), [other, path]),
                  "chdir": ("chdir(%s" % self.hexed("/clone/sub"), []),
                  "fchdir": ("fchdir(3</clone/sub>", [])}
        start, paths = starts[kind]
        return start, "???" if kind == "an unread call" else kind, paths

    def allowance_trace(self, order: str, cut: tuple, first: tuple) -> tuple:
        """(lines, error, paths) for order, a string of orders: the lines
        of a trace, and what the rule of 1 process with no maker for each
        call of a maker that strace cut short gives for it: the error that
        names the first process that the rule refuses, or None and the
        absolute paths that the trace removes or replaces, in order.
        Process 100 enters /clone by chdir and then makes by clone each
        process that makes a C or the clone before it, and the thread
        below. Each C is a call of the name of CUTTERS that cut, (name,
        form, owner), gives, in the form form of MADE, by a process of the
        kind owner of OWNERS: 1 that process 100 made; 1 that process 100
        made with CLONE_FS, after which a thread that it made with
        CLONE_FS starts a chdir that strace detached from, so that their
        shared folder is not known; or 1 with no maker, after a clone by a
        process that process 100 made that strace detached from, whose
        first call removes an absolute path.
        Each N is a process with no maker whose first call is of the kind
        of FIRST_KINDS that first, (kind, result), gives, with the result
        result: done, failed, or a form of MADE. Each call is written with
        the lines that follow it in place of OTHER."""
        name, form, owner = cut
        kind, result = first
        lines, steps, pid = ["100   chdir(%s) = 0" % self.hexed("/clone")], [], 101
        for step in order:
            if step == "N":
                steps.append((step, pid, None))
                pid += 1
            elif owner == self.OWNERS[2]:
                lines.append("100   %s) = %d" % (self.CUTTERS["clone"], pid))
                steps.append((step, pid + 1, pid))
                pid += 2
            else:
                lines.append("100   %s) = %d" % (self.CUTTERS["clone" if owner == self.OWNERS[0]
                                                                else "clone with CLONE_FS"], pid))
                steps.append((step, pid, None))
                pid += 1
        if owner == self.OWNERS[1] and "C" in order:
            lines += ["100   %s) = %d" % (self.CUTTERS["clone with CLONE_FS"], pid),
                      "%d   chdir(%s <detached ...>" % (pid, self.hexed("sub"))]
        left, error, paths = 0, None, []
        for step, pid, before in steps:
            left += before is not None
            if (step == "N" or before is not None) and not left:
                error = "the trace shows process %d, which no traced call made" % pid
                break
            left -= step == "N" or before is not None
            if step == "C":
                left += 1
                paths += [] if before is None else ["/clone/%d" % pid]
            else:
                paths += [] if result == "failed" else self.first_call(kind, pid)[2]
                left += kind in self.CUTTERS and result in self.MADE
        ends = {"done": ") = 0", "failed": ") = -1 ENOENT (No such file or directory)"}
        if kind in self.CUTTERS:
            ends = {"done": ") = %d", "failed": ") = -1 EAGAIN (Resource temporarily unavailable)"}
        elif kind == "fchdir":
            ends["failed"] = ") = -1 EBADF (Bad file descriptor)"
        rest = []
        for step, pid, before in reversed(steps):
            if step == "C":
                rest = self.written(form, name.split()[0], self.CUTTERS[name], *rest, pid=pid)
                if before is not None:
                    rest = self.written("detached", "clone", self.CUTTERS["clone"],
                                        "%d   unlink(%s) = 0" % (pid, self.hexed("/clone/%d" % pid)), *rest, pid=before)
            else:
                start, call, _ = self.first_call(kind, pid)
                if result in ends:
                    rest = ["%d   %s%s" % (pid, start, ends[result].replace("%d", str(900 + pid)))] + rest
                else:
                    rest = self.written(result, call, start, *rest, pid=pid)
        return lines + rest, error, paths

    @staticmethod
    def hexed(path: str) -> str:
        """path as strace -xx gives a string: each byte as a hex escape."""
        return '"%s"' % "".join("\\x%02x" % b for b in os.fsencode(path))

    # The arguments of a call of each name of REMOVING_CALLS, by their names
    # in the manual pages of the calls, and the value that the test gives
    # each argument that is neither a path nor a descriptor. The test
    # derives from these, and not from REMOVING_CALLS, which a mutant of the
    # reader may change, each path of each call and the descriptor that it
    # is read against, by the descriptor rule: a path is an argument whose
    # name holds "path", and it is read against the argument just before
    # it when that argument's name ends in "dirfd", and otherwise against
    # the folder of its process.
    SIGNATURES = {"unlink": ("pathname",), "rmdir": ("pathname",), "unlinkat": ("dirfd", "pathname", "flags"),
                  "rename": ("oldpath", "newpath"), "renameat": ("olddirfd", "oldpath", "newdirfd", "newpath"),
                  "renameat2": ("olddirfd", "oldpath", "newdirfd", "newpath", "flags")}
    FLAGS = {"unlinkat": "0", "renameat2": "RENAME_NOREPLACE"}
    # The ordinal of each path of a call, by its place among the paths.
    PATH_ORDINALS = ("first", "second")
    # The kinds of process, and the descriptors with no path that the test
    # can use, at which the coverage subtests of the folder test and the
    # refusal test want a trace for each path of each name of
    # REMOVING_CALLS. They are given here, apart from the tables that write
    # the traces, so that a kind or a descriptor dropped from such a table
    # is still wanted.
    PROCESS_KINDS = ("the first process", "a process that a call made", "a process with no maker")
    UNUSABLE_DESCRIPTORS = ("no path", "a relative path", "the path of a removed folder")
    # The results at which the coverage subtest of the refusal test wants
    # a pin for each path of each name of REMOVING_CALLS: the result 0,
    # each form of CUT_SHORT and the form "ended as unavailable", by name.
    # They are given here, and not from CUT_SHORT or MADE, which write the
    # pins, so that a form dropped from those is still wanted.
    PIN_RESULTS = ("the result 0", "detached", "unfinished, never resumed", "unfinished, then killed",
                   "unfinished, killed after another line", "unfinished, exited after another line",
                   "resumed with ?", "resumed with ? after <unfinished ...>", "ended with ?",
                   "ended unfinished with ?", "ended as unavailable")

    @classmethod
    def removing_paths(cls, name: str) -> list:
        """(descriptor, position) for each path of a call of name, in
        order, as SIGNATURES and the descriptor rule give them; descriptor
        is None for a path that is read against the folder of its
        process."""
        arguments = cls.SIGNATURES[name]
        return [(index - 1 if index and arguments[index - 1].endswith("dirfd") else None, index)
                for index, argument in enumerate(arguments) if "path" in argument]

    def removing_call(self, name: str, given: list) -> str:
        """The start of a call of name, to which a trace adds its end, in
        which the paths of removing_paths take, in order, the (token, path)
        pairs of given: token is the text of the descriptor argument, or
        None for a path with no descriptor, and path is the path, which the
        call gives in hex escapes. Each other argument takes its value in
        FLAGS."""
        arguments = {}
        for (descriptor, position), (token, path) in zip(self.removing_paths(name), given, strict=True):
            arguments[position] = self.hexed(path)
            if descriptor is not None:
                arguments[descriptor] = token
        return "%s(%s" % (name, ", ".join(arguments.get(index, self.FLAGS.get(name))
                                           for index in range(len(self.SIGNATURES[name]))))

    @staticmethod
    def removal_coordinates(forms) -> set:
        """Each (name, index, descriptor, position, key) for the path at
        index of each name of REMOVING_CALLS, which REMOVING_CALLS reads
        from the argument at position against the argument at descriptor,
        or with no descriptor where descriptor is None, and each key that
        forms, given whether REMOVING_CALLS reads that path against a
        descriptor, gives for it. The coverage subtests compare these with
        the coordinates of the traces that they hold, which take the
        descriptor and the position from removing_paths, so that a name, a
        path, an argument position or a descriptor form of REMOVING_CALLS
        with no trace fails them."""
        return {(name, index, descriptor, position, key) for name, paths in REMOVING_CALLS.items()
                for index, (descriptor, position) in enumerate(paths) for key in forms(descriptor is not None)}

    def removals(self, *lines: str) -> tuple:
        """traced_removals of a trace that holds lines, whose first process
        starts in /clone."""
        folder = tempfile.TemporaryDirectory(prefix=TEMP_PREFIX)
        self.addCleanup(folder.cleanup)
        log = Path(folder.name) / "calls.trace"
        log.write_bytes("".join(line + "\n" for line in lines).encode("latin-1"))
        return traced_removals(log, "/clone")

    # The forms in which strace cuts a call short, as the lines of the
    # process of the call after the start of the call, given as {call},
    # which the test puts in place of the call's name and arguments;
    # cut_short writes them as lines of process 101, and made as lines of
    # process pid. OTHER stands for a line of another process, which comes
    # last where a form does not place it.
    OTHER = None
    CUT_SHORT = {
        "detached": ("{call} <detached ...>",),
        "unfinished, never resumed": ("{call} <unfinished ...>", OTHER),
        "unfinished, then killed": ("{call} <unfinished ...>", "+++ killed by SIGKILL +++", OTHER),
        "unfinished, killed after another line": ("{call} <unfinished ...>", OTHER, "+++ killed by SIGKILL +++"),
        "unfinished, exited after another line": ("{call} <unfinished ...>", OTHER, "+++ exited with 0 +++"),
        "resumed with ?": ("{call} <unfinished ...>", OTHER, "<... {name} resumed>) = ?",
                           "+++ killed by SIGKILL +++"),
        "resumed with ? after <unfinished ...>": ("{call} <unfinished ...>", OTHER,
                                                  "<... {name} resumed> <unfinished ...>) = ?"),
        "ended with ?": ("{call}) = ?", "+++ killed by SIGKILL +++"),
        "ended unfinished with ?": ("{call} <unfinished ...>) = ?",),
    }
    # The forms in which made writes a call of MAKERS: each form of
    # CUT_SHORT, and "ended as unavailable", the form ") = ? <unavailable>",
    # which the reader reads as a call cut short with the result ?.
    MADE = (*CUT_SHORT, "ended as unavailable")

    def cut_short(self, form: str, name: str, call: str) -> list:
        """The lines of process 101 for the form of CUT_SHORT, with OTHER as
        a removal by process 100 of /clone/dist/old.zip."""
        other = "100   unlinkat(AT_FDCWD</clone>, %s, 0) = 0" % self.hexed("dist/old.zip")
        lines = list(self.CUT_SHORT[form])
        if self.OTHER not in lines:
            lines.append(self.OTHER)
        return [other if line is self.OTHER else "101   " + line.format(call=call, name=name) for line in lines]

    def test_trace_reads_calls_cut_short_by_an_ended_process(self):
        """In each form of CUT_SHORT, a call that strace could not read at
        the entry where its process ended, TRACE_UNREAD or a name with (
        and no argument, whatever the name, removes nothing, and the
        removals before it in its process and next to it in another are
        still reported; fork and vfork with no argument are read as the
        call; and a removal that strace cut short counts, as does 1 read
        with its arguments that ends with the result ? and the note
        <unavailable>, in its line or in its resumption."""
        before = (101, "rmdir", "/clone/work")
        other = (100, "unlinkat", "/clone/dist/old.zip")
        calls = [(call[:-1], call, [before, other])
                 for call in (TRACE_UNREAD, "unlinkat(", "chdir(", "getpid(", "fork(", "vfork(")]
        calls.append(("unlink", "unlink(" + self.hexed("y"), [before, (101, "unlink", "/clone/y"), other]))
        for name, call, expected in calls:
            for form in self.CUT_SHORT:
                with self.subTest(call=call, form=form):
                    removed, _ = self.removals(self.FORK, "101   rmdir(%s) = 0" % self.hexed("work"),
                                               *self.cut_short(form, name, call))
                    self.assertEqual(removed, expected)
        with self.subTest("cut short"):
            removed, _ = self.removals(
                self.FORK,
                "101   unlinkat(AT_FDCWD</clone>, %s, AT_REMOVEDIR%s" % (self.hexed("a"), TRACE_DETACHED),
                "100   rename(%s, %s) = ?" % (self.hexed("b"), self.hexed("/c")))
            self.assertEqual(removed, [(101, "unlinkat", "/clone/a"), (100, "rename", "/clone/b"),
                                       (100, "rename", "/c")])
        with self.subTest("ended with ? and <unavailable>"):
            removed, _ = self.removals(self.FORK, "101   unlink(%s) = ? <unavailable>" % self.hexed("y"))
            self.assertEqual(removed, [(101, "unlink", "/clone/y")])
        with self.subTest("resumed with ? and <unavailable>"):
            removed, _ = self.removals(self.FORK, "101   unlink(%s <unfinished ...>" % self.hexed("y"),
                                       "100   rmdir(%s) = 0" % self.hexed("z"),
                                       "101   <... unlink resumed>) = ? <unavailable>")
            self.assertEqual(removed, [(101, "unlink", "/clone/y"), (100, "rmdir", "/clone/z")])

    def test_trace_reads_both_paths_of_renameat2(self):
        """renameat2 removes or replaces both of its paths, each read
        against the folder that its own descriptor names."""
        removed, _ = self.removals("100   renameat2(4</clone/source>, %s, 3</clone/dist>, %s, RENAME_NOREPLACE) = 0"
                                   % (self.hexed("a"), self.hexed("b")))
        self.assertEqual(removed, [(100, "renameat2", "/clone/source/a"), (100, "renameat2", "/clone/dist/b")])

    def test_trace_follows_the_folder_of_each_process(self):
        """A relative path is read against the folder of its process: a
        child that clone, fork or vfork makes without CLONE_FS starts in
        the current folder of its maker and does not follow a later change
        of it, and a thread made with CLONE_FS shares it; a descriptor
        other than AT_FDCWD gives the folder that strace -y names for it,
        and fchdir enters that folder; a chdir that strace could not read
        at entry changes no folder; an absolute path after a chdir that
        ends with the result ? and the note <unavailable> in a shared
        folder is read; a process that a clone, clone3, fork or vfork made
        is read by its absolute paths when strace cut that call short in
        any form of CUT_SHORT, or ended it with the result ? and the note
        <unavailable>, so that the call does not name the process; and so
        is 1 such process for each of 2, 3 or 4 such calls of the same
        name in the same form, and for each of a fork and a vfork that
        ended with the result ?. A fork or vfork that a line of its child
        interrupted and that is resumed with the id of that child is read
        as the call, so its maker goes on, and the child reads a relative
        path, before the resumption and after a chdir of its maker,
        against the folder that its maker had at the call. A process with
        no maker reads a relative path after it enters a folder by a chdir
        or fchdir whose result is 0, and against a descriptor, other than
        AT_FDCWD, whose path strace -y gives as absolute and not as that
        of a removed folder. At each path of a call of each name of
        REMOVING_CALLS, a relative path is read against the folder that
        its own descriptor names, against the folder of its process for
        AT_FDCWD, and against that folder where the path takes no
        descriptor, while each other path of the call is read by the same
        rule, in the first process after a chdir and in a process that it
        then made, and, against its own descriptor, in a process with no
        maker. The test derives each path, and the descriptor that it is
        read against, from SIGNATURES by the descriptor rule, not from
        REMOVING_CALLS, and a subtest fails if a name, a path, the
        positions of the arguments that give that path and its descriptor,
        or a descriptor form that REMOVING_CALLS gives has no such trace,
        in a kind of process above; it takes the descriptor forms and the
        kinds of process that it wants from a list of its own, not from the
        tables that write the traces. A fork or vfork that strace left
        unfinished and resumed with the id of its child at the next line
        is read as the call, so that the child does not follow a later
        chdir of its maker."""
        unlink = "%d   unlink(" + self.hexed("x") + ") = 0"
        chdir = "100   chdir(%s) = 0" % self.hexed("sub")
        traces = {
            "a child made after a chdir of its maker": ((chdir, self.FORK, unlink % 101), "/clone/sub/x"),
            "a child made before a chdir of its maker": ((self.FORK, chdir, unlink % 101), "/clone/x"),
            "a thread that shares the folder of its maker": ((self.SHARED, chdir, unlink % 101), "/clone/sub/x"),
            "a child of vfork, shown before vfork returns":
                ((chdir, "100   vfork( <unfinished ...>", unlink % 101, "100   <... vfork resumed>) = 101"),
                 "/clone/sub/x"),
            "a descriptor": (("100   unlinkat(3</clone/sub>, %s, 0) = 0" % self.hexed("x"),), "/clone/sub/x"),
            "an fchdir": (("100   fchdir(3</clone/sub>) = 0", unlink % 100), "/clone/sub/x"),
            "a chdir that strace could not read, in a shared folder":
                ((self.SHARED, "101   chdir( <detached ...>", unlink % 100), "/clone/x"),
            "an absolute path in a child of a clone resumed with ? after its last argument":
                ((self.CLONE + " <unfinished ...>", "101   unlink(%s) = 0" % self.hexed("/clone/y"),
                  "100   <... clone resumed>, child_tidptr=0x7f0a) = ?"), "/clone/y"),
            "a child of fork, which takes no argument": ((chdir, "100   fork() = 101", unlink % 101), "/clone/sub/x"),
            "a child of fork made before a chdir of its maker": (("100   fork() = 101", chdir, unlink % 101), "/clone/x"),
            "a child of vfork made before a chdir of its maker":
                (("100   vfork() = 101", chdir, unlink % 101), "/clone/x"),
            "an absolute path after a chdir ended as unavailable in a shared folder":
                ((self.SHARED, "101   chdir(%s) = ? <unavailable>" % self.hexed("sub"),
                  "100   unlink(%s) = 0" % self.hexed("/clone/y")), "/clone/y"),
            "a relative path in a process with no maker after it enters a folder by chdir":
                (("100   fork() = ?", "101   chdir(%s) = 0" % self.hexed("/clone/sub"), unlink % 101), "/clone/sub/x"),
            "a relative path in a process with no maker after it enters a folder by fchdir":
                (("100   fork() = ?", "101   fchdir(3</clone/sub>) = 0", unlink % 101), "/clone/sub/x"),
            "a relative path against a descriptor in a process with no maker":
                (("100   fork() = ?", "101   unlinkat(3</clone/sub>, %s, 0) = 0" % self.hexed("x")), "/clone/sub/x"),
        }
        # A fork and a vfork that strace writes as unfinished and then, with
        # no line between, resumes with the id of the child.
        for name in ("fork", "vfork"):
            traces["a child of %s resumed with 101, made before a chdir of its maker" % name] = (
                ("100   %s( <unfinished ...>" % name, "100   <... %s resumed>) = 101" % name, chdir, unlink % 101),
                "/clone/x")
        for name in self.MAKERS:
            for form in self.MADE:
                traces["an absolute path in a child of a %s in the form %s" % (name, form)] = (
                    self.made(form, name, "101   unlink(%s) = 0" % self.hexed("/clone/y")), "/clone/y")
        for label, (lines, path) in traces.items():
            with self.subTest(label):
                removed, _ = self.removals(*lines)
                self.assertEqual([removal[2] for removal in removed], [path])
        # A fork and a vfork that a line of their child interrupts, so that
        # the trace records that line between the start of the call and its
        # resumption with the id of the child; the child's relative paths,
        # before the resumption and after a chdir of its maker, are both
        # read against the folder that its maker had at the call.
        for name in ("fork", "vfork"):
            with self.subTest("a child of %s that a line of the child interrupted, resumed with 101, made before a "
                              "chdir of its maker" % name):
                removed, _ = self.removals("100   %s( <unfinished ...>" % name,
                                           "101   unlink(%s) = 0" % self.hexed("before"),
                                           "100   <... %s resumed>) = 101" % name, chdir, unlink % 101)
                self.assertEqual(removed, [(101, "unlink", "/clone/before"), (101, "unlink", "/clone/x")])
        for name in self.MAKERS:
            for form in self.MADE:
                with self.subTest("an absolute path in each child of 2 calls of %s in the form %s" % (name, form)):
                    removed, _ = self.removals(self.FORK, *self.made(form, name, *self.made(
                        form, name, "102   unlink(%s) = 0" % self.hexed("/clone/y"),
                        "103   unlink(%s) = 0" % self.hexed("/clone/z"), pid=101)))
                    self.assertEqual([removal[2] for removal in removed], ["/clone/y", "/clone/z"])
                for count in (3, 4):
                    paths = ["/clone/%d" % number for number in range(count)]
                    with self.subTest("an absolute path in each child of %d calls of %s in the form %s"
                                      % (count, name, form)):
                        removed, _ = self.removals(*self.chained(form, name, count, *(
                            "%d   unlink(%s) = 0" % (100 + count + number, self.hexed(path))
                            for number, path in enumerate(paths))))
                        self.assertEqual([removal[2] for removal in removed], paths)
        with self.subTest("an absolute path in each child of a fork and a vfork that ended with ?"):
            removed, _ = self.removals(self.FORK, "100   fork() = ?", "101   vfork() = ?",
                                       "102   unlink(%s) = 0" % self.hexed("/clone/y"),
                                       "103   unlink(%s) = 0" % self.hexed("/clone/z"))
            self.assertEqual([removal[2] for removal in removed], ["/clone/y", "/clone/z"])
        # At each path of a call of each name of REMOVING_CALLS, as
        # removing_paths gives it, a relative path against its own
        # descriptor, against AT_FDCWD or, where the path takes no
        # descriptor, with none, while each other path of the call is a
        # relative path against its own descriptor, or with none where it
        # takes none; in process 100 after it enters /clone/sub by chdir and
        # in a child that it then makes, and, against its own descriptor, in
        # a process with no maker, where no other path of the call needs the
        # folder of its process. Each descriptor names a folder of its own,
        # and AT_FDCWD is given as AT_FDCWD</clone>, not the folder of its
        # process, so that a path read against any folder but the one that
        # the rule gives gives another result.
        processes = {"the first process": ([chdir], 100), "a process that a call made": ([chdir, self.FORK], 101),
                     "a process with no maker": (["100   fork() = ?"], 101)}
        held = set()
        for name in self.SIGNATURES:
            paths = self.removing_paths(name)
            for index, (descriptor, own_position) in enumerate(paths):
                for form in (("against its own descriptor", "against AT_FDCWD") if descriptor is not None
                             else ("with no descriptor",)):
                    for process, (before, pid) in processes.items():
                        given, expected = [], []
                        for other, (other_descriptor, position) in enumerate(paths):
                            path = "p%d" % position
                            if other_descriptor is not None and (other != index
                                                                 or form == "against its own descriptor"):
                                folder = "/clone/fd%d" % (3 + other_descriptor)
                                given.append(("%d<%s>" % (3 + other_descriptor, folder), path))
                            else:
                                folder = None if process == "a process with no maker" else "/clone/sub"
                                given.append((None if other_descriptor is None else "AT_FDCWD</clone>", path))
                            expected.append(None if folder is None else (pid, name, folder + "/" + path))
                        if None in expected:
                            continue
                        held.add((name, index, descriptor, own_position, (form, process)))
                        with self.subTest("a relative path %s as the %s path of %s, in %s"
                                          % (form, self.PATH_ORDINALS[index], name, process)):
                            removed, _ = self.removals(*before, "%d   %s) = 0" % (pid, self.removing_call(name, given)))
                            self.assertEqual(removed, expected)
        # wanted takes its forms and kinds of process from lists of its own,
        # not from processes or the forms of the loop above, so that a form
        # or a kind dropped from those is still wanted.
        wanted = self.removal_coordinates(lambda has_descriptor: [
            (form, process)
            for form in (("against its own descriptor", "against AT_FDCWD") if has_descriptor
                         else ("with no descriptor",))
            for process in self.PROCESS_KINDS
            if process != "a process with no maker" or form == "against its own descriptor"])
        # wanted - held is empty when held has a trace for each coordinate
        # of REMOVING_CALLS; held may hold more.
        with self.subTest("a trace for each name of REMOVING_CALLS, each of its paths and each form of its descriptor"):
            self.assertEqual(sorted(wanted - held), [])

    def test_trace_refuses_what_it_cannot_read(self):
        """Each trace below ends the case. The labels name the condition of
        each; the reader functions are the full list of refusals. Each
        trace of pinned ends it with the error, whole, that pinned gives
        for it, and each check below that names an error checks it whole,
        so that no error with another text passes it; pinned holds the
        error of each raise statement of the reader functions. Where
        refusals share the text of their error, as the module docstring
        names, such a check does not show which of them ended the case. A
        call by process 100 after a call that strace detached from ends
        the case, for an unread call, a removal, a chdir, an fchdir and
        each name of MAKERS, and so does a resumption of a call of each of
        these under another name, a shorter 1 among them. A line of
        process 101 after a call that strace detached from, read or
        unread, after an unread call left unfinished, resumed with ? among
        them, and after an unread call that ended with the result ?, a
        signal and a second resumption among them, ends the case with the
        error that names that line, so that each way in which the reader
        finds that a process ended is checked with its error whole. After
        a chdir that ends with the result ? and the note <unavailable> in
        a shared folder, after a chdir or an fchdir there that strace
        detached from or that ended with the result ?, and after an
        fchdir there that ended with the result ? and the note
        <unavailable>, the case ends at the relative path that follows
        it, with the error that names that path; and so it does at a
        relative path of a child that a call of each name of MAKERS made
        without CLONE_FS in a process with no maker, or after such a
        chdir or fchdir that ended with the result ?, since the child
        takes the folder of its maker, which is not known; and at a
        relative path of a thread that a clone or clone3 with CLONE_FS
        made in such a process, since the thread shares that folder,
        which is not known. Each of these ends the case with the error
        that names it: a line with no space or with a tab after the
        process id, with a space or a tab before it, or whose process
        id has a sign; a call with no space before or after its = or
        with 2 spaces after it; a result in hexadecimal or with a plus
        sign, and a result of ? with text right after it, with no space
        between them; a path in a string that strace cut short, with ...
        after its closing quote, or in a string with an octal escape, a
        letter escape or a hex escape of 1 digit; a descriptor whose
        path strace cut short the same way, or 1 in hexadecimal, with a
        plus sign or written as at_fdcwd in small letters; a resumption
        with 2 spaces or with no space after <... or before resumed; and
        a call, a call that strace detached from or a resumption whose
        name holds a capital letter.
        For a call of each name of MAKERS in each form of MADE, the case
        ends at a relative path of the process that the call made; at a
        second process after 1 such call whose process first enters a
        folder by chdir or fchdir, makes an unread call, makes a process
        by clone, clone3, fork or vfork, or makes an unlink, a chdir or a
        fork that fails; and at a third, fourth or fifth process after 2,
        3 or 4 such calls; each with the error that names that path or
        process. The docstring of
        test_trace_admits_1_process_with_no_maker_for_each_call_cut_short
        states the further traces that check that rule. A relative path
        against AT_FDCWD in a process with no maker ends the case, with
        the error that names that path, and 1 against a descriptor with
        no path, with a relative path or with that of a removed folder
        ends it, with the error that names that descriptor. So does such
        a path at each path of a call of each name of REMOVING_CALLS, with
        the result 0 or in each form of MADE, each other path of the call
        absolute: with no descriptor or against AT_FDCWD in a process with
        no maker, and, where the path takes a descriptor, against each
        such descriptor in the first process, in a process that a call
        made and in a process with no maker. The test derives each path,
        and the descriptor that it is read against, from SIGNATURES by the
        descriptor rule, not from REMOVING_CALLS, and a subtest fails if a
        name, a path, the positions of the arguments that give that path
        and its descriptor, or a descriptor form that REMOVING_CALLS gives
        has no such pin, in a kind of process and with a result above; it
        takes the descriptors, the kinds of process and the results that it
        wants from lists of its own, not from the tables that write the
        pins, and the results from PIN_RESULTS, which names each form,
        not from CUT_SHORT or MADE. A relative chdir whose result is 0 in a
        process with no maker ends the case with the error that names
        that path. A process with no maker ends the case, with the error
        that names it, after a call of each name of CUTTERS whose result
        is 0, and after an unread call of each name of TRACED_CALLS but
        fork and vfork, and of ???, in each form of CUT_SHORT. A rename
        with 1 argument, which fits no form that the reader takes, ends
        the case with an IndexError."""
        unlink = "100   unlink(%s) = 0" % self.hexed("x")
        later = "101   rmdir(%s) = 0" % self.hexed("z")
        cut = "101   unlink(%s <unfinished ...>) = " % self.hexed("y")
        opened = "101   unlink(%s <unfinished ...>" % self.hexed("y")
        traces = {
            "an unread call resumed":
                (self.FORK, "101   ???( <unfinished ...>", "101   <... ??? resumed>) = 0"),
            "an unread call with 2 spaces": (self.FORK, "101   ???(  <detached ...>"),
            "an unread call with 4 question marks": (self.FORK, "101   ????( <detached ...>"),
            "an unread call resumed with ? and <unavailable>":
                (self.FORK, "101   ???( <unfinished ...>", unlink, "101   <... ??? resumed>) = ? <unavailable>"),
            "a named unread call resumed":
                (self.FORK, "101   unlinkat( <unfinished ...>", unlink, "101   <... unlinkat resumed>) = 0"),
            "a named unread call ended as unavailable": (self.FORK, "101   unlinkat() = ? <unavailable>"),
            "a call cut short with a note": (self.FORK, cut + "? <unavailable>"),
            "a call resumed after <unfinished ...> with a result":
                (self.FORK, opened, unlink, "101   <... unlink resumed> <unfinished ...>) = 0"),
            "a call resumed with ? and a note after <unfinished ...>":
                (self.FORK, opened, unlink, "101   <... unlink resumed> <unfinished ...>) = ? <unavailable>"),
            "an unread call with an argument and a result": (self.FORK, "101   ???(0) = ?"),
            "a descriptor of a removed folder":
                ("100   unlinkat(3</clone/gone (deleted)>, %s, 0) = 0" % self.hexed("x"),),
            "an fchdir into a removed folder": ("100   fchdir(3</clone/gone (deleted)>) = 0",),
            "a descriptor with no path": ("100   unlinkat(3, %s, 0) = 0" % self.hexed("x"),),
            "a descriptor with a relative path": ("100   unlinkat(3<gone>, %s, 0) = 0" % self.hexed("x"),),
            "a process that no call made": (unlink, "101   unlink(%s) = 0" % self.hexed("/clone/y")),
            "a relative path in a child of a clone resumed with ? after its last argument":
                (self.CLONE + " <unfinished ...>", "101   unlink(%s) = 0" % self.hexed("x"),
                 "100   <... clone resumed>, child_tidptr=0x7f0a) = ?"),
            "2 processes after 1 clone that strace cut short":
                (self.CLONE + ", child_tidptr=0x7f0a) = ?", "101   unlink(%s) = 0" % self.hexed("/clone/y"),
                 "102   unlink(%s) = 0" % self.hexed("/clone/z")),
            "3 processes after a fork and a vfork that ended with ?":
                (self.FORK, "100   fork() = ?", "101   vfork() = ?", "102   unlink(%s) = 0" % self.hexed("/clone/y"),
                 "103   unlink(%s) = 0" % self.hexed("/clone/z"), "104   unlink(%s) = 0" % self.hexed("/clone/w")),
        }
        for name in self.MAKERS:
            for form in self.MADE:
                traces["2 processes after 1 %s in the form %s" % (name, form)] = self.made(
                    form, name, "101   unlink(%s) = 0" % self.hexed("/clone/y"),
                    "102   unlink(%s) = 0" % self.hexed("/clone/z"))
        for label, lines in traces.items():
            with self.subTest(label):
                with self.assertRaises(AssertionError):
                    self.removals(*lines)
        resumed = "101   <... unlink resumed>, 0) = 0"
        pinned = {
            "a path not in hex escapes":
                (('100   unlink("x") = 0',),
                 "the trace gives the path '\"x\"', which is not 1 whole string in hex escapes"),
            "a path in a string that strace cut short":
                (("100   unlink(%s...) = 0" % self.hexed("abc"),),
                 "the trace gives the path %r, which is not 1 whole string in hex escapes"
                 % (self.hexed("abc") + "...")),
            "a path in octal escapes":
                (('100   unlink("\\170") = 0',),
                 "the trace gives the path %r, which is not 1 whole string in hex escapes" % '"\\170"'),
            "a path with a letter escape":
                (('100   unlink("\\n") = 0',),
                 "the trace gives the path %r, which is not 1 whole string in hex escapes" % '"\\n"'),
            "a path with a hex escape of 1 digit":
                (('100   unlink("\\x7") = 0',),
                 "the trace gives the path %r, which is not 1 whole string in hex escapes" % '"\\x7"'),
            "a descriptor that the test cannot read":
                (("100   unlinkat(foo, %s, 0) = 0" % self.hexed("x"),),
                 "the trace gives the descriptor 'foo', which the test cannot read"),
            "a descriptor whose path strace cut short":
                (("100   unlinkat(3</clone/su>..., %s, 0) = 0" % self.hexed("x"),),
                 "the trace gives the descriptor %r, which the test cannot read" % "3</clone/su>..."),
            "a descriptor in hexadecimal":
                (("100   unlinkat(0x3</clone/sub>, %s, 0) = 0" % self.hexed("x"),),
                 "the trace gives the descriptor '0x3</clone/sub>', which the test cannot read"),
            "a descriptor with a plus sign":
                (("100   unlinkat(+3</clone/sub>, %s, 0) = 0" % self.hexed("x"),),
                 "the trace gives the descriptor '+3</clone/sub>', which the test cannot read"),
            "a descriptor at_fdcwd in small letters":
                (("100   unlinkat(at_fdcwd</clone>, %s, 0) = 0" % self.hexed("x"),),
                 "the trace gives the descriptor 'at_fdcwd</clone>', which the test cannot read"),
            "a line with no process id":
                ((unlink, "unlink(%s) = 0" % self.hexed("y")),
                 "the trace holds a line that the test cannot read: %r" % ("unlink(%s) = 0" % self.hexed("y"))),
            "a line with no space after the process id":
                (("100unlink(%s) = 0" % self.hexed("x"),),
                 "the trace holds a line that the test cannot read: %r" % ("100unlink(%s) = 0" % self.hexed("x"))),
            "a line with a tab after the process id":
                (("100\tunlink(%s) = 0" % self.hexed("x"),),
                 "the trace holds a line that the test cannot read: %r" % ("100\tunlink(%s) = 0" % self.hexed("x"))),
            "a line with a space before the process id":
                ((" 100   unlink(%s) = 0" % self.hexed("x"),),
                 "the trace holds a line that the test cannot read: %r" % (" 100   unlink(%s) = 0" % self.hexed("x"))),
            "a line with a tab before the process id":
                (("\t100   unlink(%s) = 0" % self.hexed("x"),),
                 "the trace holds a line that the test cannot read: %r" % ("\t100   unlink(%s) = 0" % self.hexed("x"))),
            "a line whose process id has a sign":
                (("-100   unlink(%s) = 0" % self.hexed("x"),),
                 "the trace holds a line that the test cannot read: %r" % ("-100   unlink(%s) = 0" % self.hexed("x"))),
            "a call resumed under a shorter name":
                ((self.FORK, "101   unlinkat(AT_FDCWD</clone>, %s <unfinished ...>" % self.hexed("y"), unlink, resumed),
                 "the trace resumes a call that it did not start: %r" % resumed),
            "a call resumed under another name":
                ((self.FORK, opened, unlink, "101   <... rmdir resumed>) = 0"),
                 "the trace resumes a call that it did not start: %r" % "101   <... rmdir resumed>) = 0"),
            "an unread call resumed with ? under a name":
                ((self.FORK, "101   ???( <unfinished ...>", unlink, "101   <... unlink resumed>) = ?"),
                 "the trace resumes a call that it did not start: %r" % "101   <... unlink resumed>) = ?"),
            "a resumption with no call open":
                ((self.FORK, resumed), "the trace resumes a call that it did not start: %r" % resumed),
            "an unread call cut short while a call is open":
                ((self.FORK, opened, "101   ???( <unfinished ...>"),
                 "the trace starts a call of process 101 before it resumes the last"),
            "a call cut short while a call is open":
                ((self.FORK, opened, "101   rmdir(%s <unfinished ...>" % self.hexed("z")),
                 "the trace starts a call of process 101 before it resumes the last"),
            "an unread call while a call is open":
                ((self.FORK, opened, "101   ???( <detached ...>"),
                 "the trace starts a call of process 101 before it resumes the last"),
            "a call detached while a call is open":
                ((self.FORK, opened, "101   rmdir(%s <detached ...>" % self.hexed("z")),
                 "the trace starts a call of process 101 before it resumes the last"),
            "a trace with no call": (("100   +++ exited with 0 +++",), "the trace records no call"),
            "a call that the test did not ask strace for":
                (("100   openat(AT_FDCWD</clone>, %s, O_RDONLY) = 3" % self.hexed("x"),),
                 "the trace holds the call openat, which the test did not ask strace for"),
            "an unread call with a space after it":
                ((self.FORK, "101   ???( <detached ...> "),
                 "the trace holds a call that the test cannot read: %r" % "???( <detached ...> "),
            "an unread call with no parenthesis":
                ((self.FORK, "101   ??? <detached ...>"), "the trace holds a call that the test cannot read: '???'"),
            "an unread call with an argument":
                ((self.FORK, "101   ???(0 <detached ...>"), "the trace holds a call that the test cannot read: '???(0'"),
            "a call cut short with a result":
                ((self.FORK, cut + "0"),
                 "the trace gives a result for a call that it cut short: %r" % (cut[len("101   "):] + "0")),
            "a named unread call with a result":
                ((self.FORK, "101   unlinkat() = 0"),
                 "the trace gives a result for a call whose arguments strace could not read: 'unlinkat() = 0'"),
            "a result in hexadecimal":
                (("100   unlink(%s) = 0x3" % self.hexed("x"),),
                 "the trace holds a call that the test cannot read: %r" % ("unlink(%s) = 0x3" % self.hexed("x"))),
            "a result of ? with text right after it, with no space between them":
                (("100   unlink(%s) = ?x" % self.hexed("x"),),
                 "the trace holds a call that the test cannot read: %r" % ("unlink(%s) = ?x" % self.hexed("x"))),
            "a result with a plus sign":
                (("100   unlink(%s) = +0" % self.hexed("x"),),
                 "the trace holds a call that the test cannot read: %r" % ("unlink(%s) = +0" % self.hexed("x"))),
            "a call with no space before its =":
                (("100   unlink(%s)= 0" % self.hexed("x"),),
                 "the trace holds a call that the test cannot read: %r" % ("unlink(%s)= 0" % self.hexed("x"))),
            "a call with no space after its =":
                (("100   unlink(%s) =0" % self.hexed("x"),),
                 "the trace holds a call that the test cannot read: %r" % ("unlink(%s) =0" % self.hexed("x"))),
            "a call with 2 spaces after its =":
                (("100   unlink(%s) =  0" % self.hexed("x"),),
                 "the trace holds a call that the test cannot read: %r" % ("unlink(%s) =  0" % self.hexed("x"))),
            "a resumption with 2 spaces after <...":
                (("100   unlink(%s <unfinished ...>" % self.hexed("x"), "100   <...  unlink resumed>) = 0"),
                 "the trace holds a call that the test cannot read: '<...  unlink resumed>) = 0'"),
            "a resumption with no space after <...":
                (("100   unlink(%s <unfinished ...>" % self.hexed("x"), "100   <...unlink resumed>) = 0"),
                 "the trace holds a call that the test cannot read: '<...unlink resumed>) = 0'"),
            "a resumption with 2 spaces before resumed":
                (("100   unlink(%s <unfinished ...>" % self.hexed("x"), "100   <... unlink  resumed>) = 0"),
                 "the trace holds a call that the test cannot read: '<... unlink  resumed>) = 0'"),
            "a resumption with no space before resumed":
                (("100   unlink(%s <unfinished ...>" % self.hexed("x"), "100   <... unlinkresumed>) = 0"),
                 "the trace holds a call that the test cannot read: '<... unlinkresumed>) = 0'"),
            "a resumption whose name holds a capital letter":
                (("100   unlink(%s <unfinished ...>" % self.hexed("x"), "100   <... Unlink resumed>) = 0"),
                 "the trace holds a call that the test cannot read: '<... Unlink resumed>) = 0'"),
            "a call whose name holds a capital letter":
                (("100   Unlink(%s) = 0" % self.hexed("x"),),
                 "the trace holds a call that the test cannot read: %r" % ("Unlink(%s) = 0" % self.hexed("x"))),
            "a call that strace detached from whose name holds a capital letter":
                ((self.FORK, "101   Unlink( <detached ...>"),
                 "the trace holds a call that the test cannot read: 'Unlink('"),
            "an fchdir into a descriptor with no path":
                (("100   fchdir(3) = 0",), "the trace gives the descriptor '3', with no path that the test can use"),
            "an fchdir into a descriptor with a relative path":
                (("100   fchdir(3<gone>) = 0",),
                 "the trace gives the descriptor '3<gone>', with no path that the test can use"),
        }
        # The lines of process 101, after the fork that makes it, that end
        # with a line after the call at which it ended: a call that strace
        # detached from, read or unread, an unread call left unfinished,
        # resumed with ? among them, and an unread call that ended with the
        # result ?. Each ends the case with the error that names its last
        # line.
        signal_line = "101   --- SIGCHLD {si_signo=SIGCHLD} ---"
        ended = {
            "a call after a detached unread call":
                ("101   ???( <detached ...>", "101   unlink(%s) = 0" % self.hexed("x")),
            "a call after an unfinished unread call":
                ("101   ???( <unfinished ...>", "101   unlink(%s) = 0" % self.hexed("x")),
            "a signal after a detached unread call": ("101   ???( <detached ...>", signal_line),
            "a call after a detached call": ("101   unlink(%s <detached ...>" % self.hexed("y"), later),
            "an unread call resumed with ? 2 times":
                ("101   ???( <unfinished ...>", unlink, "101   <... ??? resumed>) = ?", "101   <... ??? resumed>) = ?"),
            "a call after an unread call resumed with ?":
                ("101   ???( <unfinished ...>", unlink, "101   <... ??? resumed>) = ?", later),
            "a call after an unread call that ended": ("101   ???() = ?", later),
            "a signal after an unfinished unread call": ("101   ???( <unfinished ...>", signal_line),
            "a call after a named unread call": ("101   unlinkat( <unfinished ...>", later),
            "a call after a named unread call that ended": ("101   getpid() = ?", later),
        }
        for label, lines in ended.items():
            pinned[label] = ((self.FORK, *lines),
                             "the trace shows process 101 after the call at which it ended: %r" % lines[-1])
        # The start of a call by process 100 of an unread call, a removal, a
        # chdir, an fchdir and each name of MAKERS, each with another name
        # under which a resumption of it ends the case.
        calls = {"an unread call": ("???(", "unlink"), "a named unread call": ("unlinkat(", "unlink"),
                 "a renameat2": ("renameat2(4</clone/source>, %s, 3</clone/dist>, %s, RENAME_NOREPLACE"
                                 % (self.hexed("a"), self.hexed("b")), "renameat"),
                 "a chdir": ("chdir(%s" % self.hexed("sub"), "fchdir"), "an fchdir": ("fchdir(3</clone/sub>", "chdir")}
        others = {"clone": "clone3", "clone3": "clone", "fork": "vfork", "vfork": "fork"}
        for name, start in self.MAKERS.items():
            calls["a " + name] = (start[len("100   "):], others[name])
        after = "100   rmdir(%s) = 0" % self.hexed("z")
        for label, (start, other) in calls.items():
            pinned["a call after %s that strace detached from" % label] = (
                ("100   %s <detached ...>" % start, after),
                "the trace shows process 100 after the call at which it ended: %r" % after)
            pinned["%s resumed under the name %s" % (label, other)] = (
                ("100   %s <unfinished ...>" % start, "100   <... %s resumed>) = 0" % other),
                "the trace resumes a call that it did not start: %r" % ("100   <... %s resumed>) = 0" % other))
        relative = ("the trace gives the relative path 'x' in a current folder that it does not show, after a change "
                    "of folder or a making of a process that strace cut short")
        pinned["a chdir ended as unavailable in a shared folder"] = (
            (self.SHARED, "101   chdir(%s) = ? <unavailable>" % self.hexed("sub"), unlink), relative)
        # A chdir and an fchdir that strace cut short in a shared folder,
        # each detached and ended with ?, and the fchdir also ended as
        # unavailable: the relative path of the other process that shares
        # the folder ends the case with the error that names that path.
        changes = {"a chdir": "chdir(%s" % self.hexed("sub"), "an fchdir": "fchdir(3</clone/sub>"}
        for label, start in changes.items():
            for form, end in (("detached", " <detached ...>"), ("ended", ") = ?")):
                pinned["%s %s in a shared folder" % (label, form)] = ((self.SHARED, "101   " + start + end, unlink),
                                                                      relative)
        pinned["an fchdir ended as unavailable in a shared folder"] = (
            (self.SHARED, "101   fchdir(3</clone/sub>) = ? <unavailable>", unlink), relative)
        # A child that a call of each name of MAKERS, without CLONE_FS, made
        # while the folder of its maker was not known: a process with no
        # maker, or 1 whose shared folder a chdir or an fchdir that strace
        # cut short left not known. The child takes that folder, not known,
        # so its relative path ends the case with the error that names it.
        # A thread that a clone or clone3 with CLONE_FS made in such a
        # process shares that folder, so its relative path ends the case
        # the same way; the loop below the next adds those pins.
        owners = {"a process with no maker": ("100   fork() = ?",),
                  "a process after a chdir that strace cut short in its shared folder":
                      (self.SHARED, "101   chdir(%s) = ?" % self.hexed("sub")),
                  "a process after an fchdir that strace cut short in its shared folder":
                      (self.SHARED, "101   fchdir(3</clone/sub>) = ?")}
        for owner, before in owners.items():
            for name, start in self.MAKERS.items():
                pinned["a relative path in a child of a %s by %s" % (name, owner)] = (
                    (*before, "101   %s%s = 102" % (start[len("100   "):], ", child_tidptr=0x7f0a)" if name == "clone"
                                                   else ")"),
                     "102   unlink(%s) = 0" % self.hexed("x")), relative)
        for owner, before in owners.items():
            for name in ("clone with CLONE_FS", "clone3 with CLONE_FS"):
                pinned["a relative path in a thread of a %s by %s" % (name, owner)] = (
                    (*before, "101   %s) = 102" % self.CUTTERS[name],
                     "102   unlink(%s) = 0" % self.hexed("x")), relative)
        pinned["a relative path against AT_FDCWD in a process with no maker"] = (
            ("100   fork() = ?", "101   unlinkat(AT_FDCWD</clone/sub>, %s, 0) = 0" % self.hexed("x")), relative)
        for label, token in (("no path", "3"), ("a relative path", "3<gone>"),
                             ("the path of a removed folder", "3</clone/gone (deleted)>")):
            pinned["a relative path against a descriptor with %s in a process with no maker" % label] = (
                ("100   fork() = ?", "101   unlinkat(%s, %s, 0) = 0" % (token, self.hexed("x"))),
                "the trace gives the descriptor %r, with no path that the test can use" % token)
        # For each path of a call of each name of REMOVING_CALLS, as
        # removing_paths gives it, the relative path x at that path, with no
        # descriptor or against AT_FDCWD in a process with no maker, and,
        # where the path takes a descriptor, against each descriptor whose
        # path strace -y does not give, gives as relative or gives as that
        # of a removed folder, in each kind of process; each other path of
        # the call is the absolute path /clone/y, against AT_FDCWD</clone>
        # where it takes a descriptor. The label of a pin at the first path
        # names no path. held records the coordinates of the pins, which a
        # subtest below compares with those of REMOVING_CALLS.
        y = self.hexed("/clone/y")
        processes = {"the first process": ([], 100), "a process that a call made": ([self.FORK], 101),
                     "a process with no maker": (["100   fork() = ?"], 101)}
        descriptors = {"no path": "3", "a relative path": "3<gone>",
                       "the path of a removed folder": "3</clone/gone (deleted)>"}
        results = ("the result 0", *self.MADE)
        held = set()
        for name in self.SIGNATURES:
            paths = self.removing_paths(name)
            for index, (descriptor, own_position) in enumerate(paths):
                cases = [("with no descriptor" if descriptor is None else "against AT_FDCWD", "AT_FDCWD</clone/sub>",
                          "a process with no maker", relative)]
                if descriptor is not None:
                    cases += [("against a descriptor with %s" % label, token, process,
                               "the trace gives the descriptor %r, with no path that the test can use" % token)
                              for label, token in descriptors.items() for process in processes]
                for where, token, process, error in cases:
                    before, pid = processes[process]
                    call = self.removing_call(name, [
                        (token if descriptor is not None else None, "x") if other == index
                        else (None if other_descriptor is None else "AT_FDCWD</clone>", "/clone/y")
                        for other, (other_descriptor, _) in enumerate(paths)])
                    place = "in %s" % name if index == 0 else "as the %s path of %s" % (self.PATH_ORDINALS[index], name)
                    for result in results:
                        lines = (["%d   %s) = 0" % (pid, call)] if result == "the result 0"
                                 else self.written(result, name, call, pid=pid))
                        pinned["a relative path %s %s %s, in %s" % (
                            where, place, "with the result 0" if result == "the result 0" else "in the form " + result,
                            process)] = ([*before, *lines], error)
                        held.add((name, index, descriptor, own_position, (where, process, result)))
        # wanted takes its descriptors, kinds of process and results from
        # lists of its own, not from descriptors, processes, results,
        # CUT_SHORT or MADE, so that an entry dropped from those is still
        # wanted.
        wanted = self.removal_coordinates(lambda has_descriptor: [
            (where, process, result)
            for where, process in [("against AT_FDCWD" if has_descriptor else "with no descriptor",
                                    "a process with no maker"),
                                   *(("against a descriptor with %s" % label, process)
                                     for label in (self.UNUSABLE_DESCRIPTORS if has_descriptor else ())
                                     for process in self.PROCESS_KINDS)]
            for result in self.PIN_RESULTS])
        pinned["a relative chdir with the result 0 in a process with no maker"] = (
            ("100   fork() = ?", "101   chdir(%s) = 0" % self.hexed("sub")), relative.replace("'x'", "'sub'"))
        for name, start in self.CUTTERS.items():
            pinned["a process with no maker after a %s whose result is 0" % name] = (
                ("100   %s) = 0" % start, "101   unlink(%s) = 0" % y),
                "the trace shows process 101, which no traced call made")
        for name in ("???", *(name for name in TRACED_CALLS if name not in ("fork", "vfork"))):
            for form in self.CUT_SHORT:
                pinned["a process with no maker after an unread call %s( in the form %s" % (name, form)] = (
                    self.written(form, name, name + "(", "101   unlink(%s) = 0" % y, pid=100),
                    "the trace shows process 101, which no traced call made")
        # The first call of the process that a call of MAKERS cut short
        # leaves with no maker, each with the label that names it.
        firsts = [("a chdir", "chdir(%s) = 0" % self.hexed("/clone/a")), ("an fchdir", "fchdir(3</clone/sub>) = 0"),
                  ("an unread call", "???() = ?")]
        for name, start in self.MAKERS.items():
            firsts.append(("a %s that made a process" % name, start[len("100   "):] + (
                ", child_tidptr=0x7f0a) = 103" if name == "clone" else ") = 103")))
        failed = " = -1 ENOENT (No such file or directory)"
        firsts += [("an unlink that failed", "unlink(%s)%s" % (self.hexed("/clone/a"), failed)),
                   ("a chdir that failed", "chdir(%s)%s" % (self.hexed("/clone/a"), failed)),
                   ("a fork that failed", "fork() = -1 EAGAIN (Resource temporarily unavailable)")]
        for name in self.MAKERS:
            for form in self.MADE:
                pinned["a relative path in a child of a %s in the form %s" % (name, form)] = (
                    self.made(form, name, "101   unlink(%s) = 0" % self.hexed("x")), relative)
                pinned["3 processes after 2 calls of %s in the form %s" % (name, form)] = (
                    [self.FORK, *self.made(form, name, *self.made(
                        form, name, "102   unlink(%s) = 0" % self.hexed("/clone/y"),
                        "103   unlink(%s) = 0" % self.hexed("/clone/z"),
                        "104   unlink(%s) = 0" % self.hexed("/clone/w"), pid=101))],
                    "the trace shows process 104, which no traced call made")
                for count in (3, 4):
                    pinned["%d processes after %d calls of %s in the form %s" % (count + 1, count, name, form)] = (
                        self.chained(form, name, count, *("%d   unlink(%s) = 0" % (pid, self.hexed("/clone/%d" % pid))
                                                          for pid in range(100 + count, 101 + 2 * count))),
                        "the trace shows process %d, which no traced call made" % (100 + 2 * count))
                for first, call in firsts:
                    pinned["2 processes after 1 %s in the form %s, the first with %s" % (name, form, first)] = (
                        self.made(form, name, "101   " + call, "102   unlink(%s) = 0" % self.hexed("/clone/z")),
                        "the trace shows process 102, which no traced call made")
        for label, (lines, error) in pinned.items():
            with self.subTest(label):
                with self.assertRaisesRegex(AssertionError, r"\A%s\Z" % re.escape(error)):
                    self.removals(*lines)
        with self.subTest("a rename with 1 argument, which fits no form that the reader takes"):
            with self.assertRaises(IndexError):
                self.removals("100   rename(%s) = 0" % self.hexed("x"))
        with self.subTest("a pin for each name of REMOVING_CALLS, each of its paths and each form of its descriptor"):
            self.assertEqual(sorted(wanted - held), [])

    def test_trace_admits_1_process_with_no_maker_for_each_call_cut_short(self):
        """Each call of clone, clone3, fork or vfork whose result is ? or
        not given lets 1 later process that no call made start, and a
        further such process ends the case with the error that names it;
        this is checked on the traces of allowance_trace. orders(4, 5)
        gives the 82 orders of at most 4 such calls, C, and 1 to 5 such
        processes, N, in which only the last N may find no C before it
        that an earlier N did not use. A call attribute is a name of
        CUTTERS, a form of MADE and an owner of OWNERS, 180 in all; a first
        call is a kind of FIRST_KINDS with the result done, failed or a
        form of MADE, or for an unread call a form of CUT_SHORT, 177 in
        all. All the C of a trace take 1 call attribute, and all its N
        take 1 first call. The traces are every order with each call
        attribute and the first call unlink done; every order with each
        first call and the call attribute clone detached by a process
        whose folder is known; and the order CNN with each call attribute
        and each first call. Each trace is checked for its error, whole,
        or, where the rule admits each process, for the absolute paths
        that it removes or replaces, in order. An order holds at most 4 C
        and 5 N, but a trace also holds such calls and processes that are
        not C or N: before each C by a process with no maker, a process
        that process 100 made makes a clone that strace detached from,
        and the process with no maker that this clone lets start removes
        an absolute path by unlink and then makes the C; and each N whose
        first call is a call of CUTTERS in a form of MADE is itself such a
        call. So a trace holds up to 9 such calls and up to 9 such
        processes, but on none of these traces does the rule leave more
        than 4 such calls untaken at the same time, and in none does a
        process make a call after its own call cut short. A reader that
        breaks the rule only in a trace that none of these products gives
        passes this test, such as 1 that breaks it only while more than 4
        such calls are untaken, or only for a call after a call cut short
        of the same process. That such a process starts in a folder that
        is not known is checked not here but, for the calls of MAKERS by
        process 100, by the relative paths of
        test_trace_refuses_what_it_cannot_read."""
        cuts = [(name, form, owner) for name in self.CUTTERS for form in self.MADE for owner in self.OWNERS]
        firsts = [(kind, result) for kind in self.FIRST_KINDS
                  for result in (self.CUT_SHORT if kind == "an unread call" else ("done", "failed", *self.MADE))]
        orders = self.orders(4, 5)
        self.assertEqual((len(orders), len(cuts), len(firsts)), (82, 180, 177))
        groups = {}
        for cut in cuts:
            groups["each order, each call %s in the form %s by %s, each first call unlink done" % cut] = [
                (order, cut, ("unlink", "done")) for order in orders]
        for first in firsts:
            groups["each order, each call clone detached by %s, each first call %s %s" % (self.OWNERS[0], *first)] = [
                (order, ("clone", "detached", self.OWNERS[0]), first) for order in orders]
        for cut in cuts:
            groups["the order CNN, the call %s in the form %s by %s, each first call, those resumed with ? among them"
                   % cut] = [
                ("CNN", cut, first) for first in firsts]
        folder = tempfile.TemporaryDirectory(prefix=TEMP_PREFIX)
        self.addCleanup(folder.cleanup)
        log = Path(folder.name) / "calls.trace"
        for label, traces in groups.items():
            with self.subTest(label):
                wrong = []
                for order, cut, first in traces:
                    lines, error, paths = self.allowance_trace(order, cut, first)
                    log.write_bytes("".join(line + "\n" for line in lines).encode("latin-1"))
                    try:
                        found = [removal[2] for removal in traced_removals(log, "/clone")[0]]
                    except Exception as caught:
                        found = "%s: %s" % (type(caught).__name__, caught)
                    expected = paths if error is None else "AssertionError: " + error
                    if found != expected:
                        wrong.append((order, first, expected, found))
                if wrong:
                    self.fail("%d of %d traces give another result, first %r" % (len(wrong), len(traces), wrong[0]))

    # The names of the system calls of Linux on x86_64, 385 names up to
    # rseq_slice_yield, in the order of the lines #define __NR_ of the
    # header /usr/include/x86_64-linux-gnu/asm/unistd_64.h of the package
    # linux-libc-dev 7.0.0-44.44, which is their source;
    # test_linux_calls_match_the_header compares them with that header
    # when it is there. Each name of TRACED_CALLS is a name of this list,
    # and the test feeds the reader a call of each other name of it.
    LINUX_CALLS = (
        "read", "write", "open", "close", "stat", "fstat", "lstat", "poll", "lseek", "mmap", "mprotect", "munmap",
        "brk", "rt_sigaction", "rt_sigprocmask", "rt_sigreturn", "ioctl", "pread64", "pwrite64", "readv", "writev",
        "access", "pipe", "select", "sched_yield", "mremap", "msync", "mincore", "madvise", "shmget", "shmat",
        "shmctl", "dup", "dup2", "pause", "nanosleep", "getitimer", "alarm", "setitimer", "getpid", "sendfile",
        "socket", "connect", "accept", "sendto", "recvfrom", "sendmsg", "recvmsg", "shutdown", "bind", "listen",
        "getsockname", "getpeername", "socketpair", "setsockopt", "getsockopt", "clone", "fork", "vfork", "execve",
        "exit", "wait4", "kill", "uname", "semget", "semop", "semctl", "shmdt", "msgget", "msgsnd", "msgrcv",
        "msgctl", "fcntl", "flock", "fsync", "fdatasync", "truncate", "ftruncate", "getdents", "getcwd", "chdir",
        "fchdir", "rename", "mkdir", "rmdir", "creat", "link", "unlink", "symlink", "readlink", "chmod", "fchmod",
        "chown", "fchown", "lchown", "umask", "gettimeofday", "getrlimit", "getrusage", "sysinfo", "times",
        "ptrace", "getuid", "syslog", "getgid", "setuid", "setgid", "geteuid", "getegid", "setpgid", "getppid",
        "getpgrp", "setsid", "setreuid", "setregid", "getgroups", "setgroups", "setresuid", "getresuid",
        "setresgid", "getresgid", "getpgid", "setfsuid", "setfsgid", "getsid", "capget", "capset",
        "rt_sigpending", "rt_sigtimedwait", "rt_sigqueueinfo", "rt_sigsuspend", "sigaltstack", "utime", "mknod",
        "uselib", "personality", "ustat", "statfs", "fstatfs", "sysfs", "getpriority", "setpriority",
        "sched_setparam", "sched_getparam", "sched_setscheduler", "sched_getscheduler", "sched_get_priority_max",
        "sched_get_priority_min", "sched_rr_get_interval", "mlock", "munlock", "mlockall", "munlockall",
        "vhangup", "modify_ldt", "pivot_root", "_sysctl", "prctl", "arch_prctl", "adjtimex", "setrlimit",
        "chroot", "sync", "acct", "settimeofday", "mount", "umount2", "swapon", "swapoff", "reboot",
        "sethostname", "setdomainname", "iopl", "ioperm", "create_module", "init_module", "delete_module",
        "get_kernel_syms", "query_module", "quotactl", "nfsservctl", "getpmsg", "putpmsg", "afs_syscall",
        "tuxcall", "security", "gettid", "readahead", "setxattr", "lsetxattr", "fsetxattr", "getxattr",
        "lgetxattr", "fgetxattr", "listxattr", "llistxattr", "flistxattr", "removexattr", "lremovexattr",
        "fremovexattr", "tkill", "time", "futex", "sched_setaffinity", "sched_getaffinity", "set_thread_area",
        "io_setup", "io_destroy", "io_getevents", "io_submit", "io_cancel", "get_thread_area", "lookup_dcookie",
        "epoll_create", "epoll_ctl_old", "epoll_wait_old", "remap_file_pages", "getdents64", "set_tid_address",
        "restart_syscall", "semtimedop", "fadvise64", "timer_create", "timer_settime", "timer_gettime",
        "timer_getoverrun", "timer_delete", "clock_settime", "clock_gettime", "clock_getres", "clock_nanosleep",
        "exit_group", "epoll_wait", "epoll_ctl", "tgkill", "utimes", "vserver", "mbind", "set_mempolicy",
        "get_mempolicy", "mq_open", "mq_unlink", "mq_timedsend", "mq_timedreceive", "mq_notify", "mq_getsetattr",
        "kexec_load", "waitid", "add_key", "request_key", "keyctl", "ioprio_set", "ioprio_get", "inotify_init",
        "inotify_add_watch", "inotify_rm_watch", "migrate_pages", "openat", "mkdirat", "mknodat", "fchownat",
        "futimesat", "newfstatat", "unlinkat", "renameat", "linkat", "symlinkat", "readlinkat", "fchmodat",
        "faccessat", "pselect6", "ppoll", "unshare", "set_robust_list", "get_robust_list", "splice", "tee",
        "sync_file_range", "vmsplice", "move_pages", "utimensat", "epoll_pwait", "signalfd", "timerfd_create",
        "eventfd", "fallocate", "timerfd_settime", "timerfd_gettime", "accept4", "signalfd4", "eventfd2",
        "epoll_create1", "dup3", "pipe2", "inotify_init1", "preadv", "pwritev", "rt_tgsigqueueinfo",
        "perf_event_open", "recvmmsg", "fanotify_init", "fanotify_mark", "prlimit64", "name_to_handle_at",
        "open_by_handle_at", "clock_adjtime", "syncfs", "sendmmsg", "setns", "getcpu", "process_vm_readv",
        "process_vm_writev", "kcmp", "finit_module", "sched_setattr", "sched_getattr", "renameat2", "seccomp",
        "getrandom", "memfd_create", "kexec_file_load", "bpf", "execveat", "userfaultfd", "membarrier", "mlock2",
        "copy_file_range", "preadv2", "pwritev2", "pkey_mprotect", "pkey_alloc", "pkey_free", "statx",
        "io_pgetevents", "rseq", "uretprobe", "uprobe", "pidfd_send_signal", "io_uring_setup", "io_uring_enter",
        "io_uring_register", "open_tree", "move_mount", "fsopen", "fsconfig", "fsmount", "fspick", "pidfd_open",
        "clone3", "close_range", "openat2", "pidfd_getfd", "faccessat2", "process_madvise", "epoll_pwait2",
        "mount_setattr", "quotactl_fd", "landlock_create_ruleset", "landlock_add_rule", "landlock_restrict_self",
        "memfd_secret", "process_mrelease", "futex_waitv", "set_mempolicy_home_node", "cachestat", "fchmodat2",
        "map_shadow_stack", "futex_wake", "futex_wait", "futex_requeue", "statmount", "listmount",
        "lsm_get_self_attr", "lsm_set_self_attr", "lsm_list_modules", "mseal", "setxattrat", "getxattrat",
        "listxattrat", "removexattrat", "open_tree_attr", "file_getattr", "file_setattr", "listns",
        "rseq_slice_yield",
    )

    def test_trace_refuses_each_call_not_asked_for(self):
        """The reader of this file, as it runs, refuses a call of each name
        of LINUX_CALLS that is not a name of TRACED_CALLS, the calls that
        the test asks strace for, with the error that names that call. The
        test takes the calls that it asks for from TRACED_CALLS of the
        module itself, not from a copy, and the other names from
        LINUX_CALLS, a list of its own. The call not asked for is in each
        trace the line that the subtest of the refusal test for openat
        writes, a call with a descriptor, a path and a flag and the result
        3, under the name of the call. It is fed alone, as the 1 line
        of the trace, and after each history below, each a record
        or a state that traced_removals or trace_records tracks,
        read from their code: an unread call of another process, which
        trace_records gives with no name; a call of another process left
        unfinished and never resumed, which trace_records holds open; a
        call of each name of FORKING_CALLS with the process id 101 as
        result, for clone and clone3 each with and without CLONE_FS, the
        call not asked for then made by the maker and by the child; a call
        of each such name whose result is ? or that is left unfinished and
        so has no result, which leaves 1 process with no maker, the call
        then made by the maker and by process 101, which has no maker; a
        call of each such name with the result -1, which names no process;
        a chdir and an fchdir with the result 0, which fill the folders
        that the reader gives as entered, with the result ?, unfinished
        with no result and with the result -1; and a call of each name of
        SIGNATURES, the names of REMOVING_CALLS as the test gives them,
        with the result 0, ?, unfinished with no result and -1. A subtest
        checks that each history alone is read with no error. Alone and
        after each history, the call not asked for is fed both last and
        before 1 record of each kind of these histories, each written as
        in its history: the unread call and the unfinished call of process
        102, which no history shows, and each call of process 100 above.
        After a history that leaves a call of process 100 open, no call of
        process 100 left unfinished follows it, since trace_records refuses
        a call of a process started before it resumes the last, before the
        reader reads any record. Each such trace must end the case with
        the error of the call not asked for, and that error alone. So a
        reader that skips or reads a call of a name of LINUX_CALLS but
        those of TRACED_CALLS, alone or after any 1 of these histories,
        last or before any 1 of these records, fails this test. A reader
        that skips a call only in a context that the fed traces do not
        hold, before or after it, passes this test. This test holds only
        the names of LINUX_CALLS, which the header test of this case
        compares with the header of the host when it is there, so a reader
        that skips a call of another name, such as 1 that a later kernel
        adds, 1 of another architecture or a name syscall_ that strace
        writes for a number that it does not know, passes it."""
        asked = globals()["TRACED_CALLS"]
        with self.subTest("each name of TRACED_CALLS is a name of LINUX_CALLS"):
            self.assertEqual([name for name in asked if name not in self.LINUX_CALLS], [])
        others = [name for name in self.LINUX_CALLS if name not in asked]
        sub = self.hexed("/clone/sub")
        # Each history: its label, its lines and the processes by which the
        # call not asked for is fed after it.
        histories = [("no earlier record", (), (100,)),
                     ("an unread call of another process", (self.FORK, "101   ???() = ?"), (100,)),
                     ("a call of another process left unfinished",
                      (self.FORK, "101   unlink(%s <unfinished ...>" % self.hexed("/clone/y")), (100,))]
        # Each record that is fed after the call not asked for: its label and
        # its line, 1 of each kind of record of the histories. The calls of
        # another process are those of process 102, which no history shows.
        followers = [("an unread call of another process", "102   ???() = ?"),
                     ("a call of another process left unfinished",
                      "102   unlink(%s <unfinished ...>" % self.hexed("/clone/y"))]
        # fork and vfork take no flags, so only clone and clone3 are fed
        # with and without CLONE_FS.
        shared = {"clone": self.SHARED[:-len(") = 101")],
                  "clone3": self.MAKERS["clone3"].replace("{flags=", "{flags=CLONE_FS|")}
        for maker, start in self.MAKERS.items():
            kinds = [("%s with the result 101" % maker, start + ") = 101", (100, 101))]
            if maker in shared:
                kinds.append(("%s with CLONE_FS and the result 101" % maker, shared[maker] + ") = 101", (100, 101)))
            kinds.append(("%s with the result ?" % maker, start + ") = ?", (100, 101)))
            kinds.append(("%s unfinished with no result" % maker, start + " <unfinished ...>", (100, 101)))
            kinds.append(("%s with the result -1" % maker, start + ") = -1 EAGAIN (Resource temporarily unavailable)",
                          (100,)))
            histories.extend((label, (line,), pids) for label, line, pids in kinds)
            followers.extend((label, line) for label, line, _ in kinds)
        for name, argument in (("chdir", sub), ("fchdir", "3</clone/sub>")):
            call = "100   %s(%s" % (name, argument)
            for label, end in (("0", ") = 0"), ("?", ") = ?"), ("no result", " <unfinished ...>"),
                               ("-1", ") = -1 ENOENT (No such file or directory)")):
                histories.append(("%s with %s" % (name, label), (call + end,), (100,)))
                followers.append(("%s with %s" % (name, label), call + end))
        for name in self.SIGNATURES:
            given = [("AT_FDCWD</clone>", "/clone/x%d" % index) for index in range(len(self.removing_paths(name)))]
            call = "100   " + self.removing_call(name, given)
            for label, end in (("0", ") = 0"), ("?", ") = ?"), ("no result", " <unfinished ...>"),
                               ("-1", ") = -1 ENOENT (No such file or directory)")):
                histories.append(("%s with %s" % (name, label), (call + end,), (100,)))
                followers.append(("%s with %s" % (name, label), call + end))
        with self.subTest("each history is read as it stands"):
            unread = []
            for label, lines, _ in histories:
                if lines:
                    try:
                        self.removals(*lines)
                    except Exception as caught:
                        unread.append((label, "%s: %s" % (type(caught).__name__, caught)))
            self.assertEqual(unread, [])
        folder = tempfile.TemporaryDirectory(prefix=TEMP_PREFIX)
        self.addCleanup(folder.cleanup)
        log = Path(folder.name) / "calls.trace"
        wrong, count = [], 0
        for label, lines, pids in histories:
            # trace_records refuses a call of process 100 left unfinished
            # while an earlier call of that process is left open, before the
            # reader reads any record, so after a history that leaves a call
            # of process 100 open no such call follows the call not asked for.
            open_call = any(each.startswith("100   ") and each.endswith(" <unfinished ...>") for each in lines)
            after = [("nothing", ())] + [
                (follower, (line,)) for follower, line in followers
                if not (open_call and line.startswith("100   ") and line.endswith(" <unfinished ...>"))]
            for pid in pids:
                for name in others:
                    line = "%d   %s(AT_FDCWD</clone>, %s, O_RDONLY) = 3" % (pid, name, self.hexed("x"))
                    expected = ("AssertionError: the trace holds the call %s, which the test did not ask strace for"
                                % name)
                    for follower, rest in after:
                        log.write_bytes("".join(each + "\n" for each in lines + (line,) + rest).encode("latin-1"))
                        count += 1
                        try:
                            found = traced_removals(log, "/clone")
                        except Exception as caught:
                            found = "%s: %s" % (type(caught).__name__, caught)
                        if found != expected:
                            wrong.append((label, pid, name, follower, found))
        self.assertEqual(wrong[:3], [], "%d of %d traces give another result" % (len(wrong), count))

    # The header of the host that LINUX_CALLS was checked against, from the
    # package linux-libc-dev 7.0.0-44.44, and the form of each of its lines
    # that gives a system call.
    LINUX_HEADER = Path("/usr/include/x86_64-linux-gnu/asm/unistd_64.h")
    LINUX_DEFINE = re.compile(r"#define __NR_([a-z0-9_]+) [0-9]+")

    def test_linux_calls_match_the_header(self):
        """LINUX_CALLS gives the names of each line #define __NR_ of
        LINUX_HEADER, the header of the host, in the order of the header,
        and no other name. The test is skipped, with the path of the
        header, when that header is not there, as on a host without
        linux-libc-dev for x86_64."""
        if not self.LINUX_HEADER.is_file():
            self.skipTest("the header %s is not there" % self.LINUX_HEADER)
        names = []
        for line in self.LINUX_HEADER.read_text(encoding="latin-1").splitlines():
            if line.startswith("#define __NR_"):
                match = self.LINUX_DEFINE.fullmatch(line)
                self.assertIsNotNone(match, "a line of %s that the test cannot read: %r" % (self.LINUX_HEADER, line))
                names.append(match.group(1))
        self.assertEqual(list(self.LINUX_CALLS), names)

    # The value at this head of each name at module level that decides what
    # the reader reads: each pattern with its flags, each text that ends a
    # call cut short, and each table of calls and of escapes; and of 2 names
    # that no reader function loads: TRACED_CALLS, the calls that the test
    # asks strace for, and TRACE_UNREAD, the text of an unread call that
    # some tests write. A trace shows only the forms that it holds, so these
    # are compared whole, not by traces.
    READER_VALUES = {
        "TRACED_CALLS": ("unlink", "unlinkat", "rmdir", "rename", "renameat", "renameat2",
                         "chdir", "fchdir", "clone", "clone3", "fork", "vfork"),
        "REMOVING_CALLS": {"unlink": ((None, 0),), "rmdir": ((None, 0),), "unlinkat": ((0, 1),),
                           "rename": ((None, 0), (None, 1)), "renameat": ((0, 1), (2, 3)),
                           "renameat2": ((0, 1), (2, 3))},
        "FORKING_CALLS": ("clone", "clone3", "fork", "vfork"),
        "NO_ARGUMENT_CALLS": ("fork", "vfork"),
        "CLONE_FS": re.compile(r"\bCLONE_FS\b"),
        "TRACE_LINE": re.compile(r"([0-9]+) +(.*)", re.S),
        "TRACE_UNFINISHED": " <unfinished ...>",
        "TRACE_DETACHED": " <detached ...>",
        "TRACE_UNREAD": "???(",
        "TRACE_NAME": re.compile(r"[a-z0-9_]+|\?\?\?"),
        "TRACE_RESUMED": re.compile(r"<\.\.\. ([a-z0-9_]+|\?\?\?) resumed>(.*)", re.S),
        "TRACE_CALL": re.compile(r"([a-z0-9_]+|\?\?\?)\((.*)\) += (-?[0-9]+|\?)( .*)?", re.S),
        "TRACE_STRING": re.compile(r'"((?:\\x[0-9A-Fa-f]{2})*)"'),
        "TRACE_DESCRIPTOR": re.compile(r"(AT_FDCWD|-?[0-9]+)(?:<(.*)>)?", re.S),
        "TRACE_ESCAPE": re.compile(r"\\(?:x([0-9A-Fa-f]{2})|([0-7]{1,3})|(.))", re.S),
        "TRACE_ESCAPES": {"a": b"\a", "b": b"\b", "f": b"\f", "n": b"\n", "r": b"\r", "t": b"\t", "v": b"\v"},
    }
    # Each other name that an assignment at module level binds, a value
    # that decides nothing that the reader reads, with the reason; no
    # reader function loads any of them.
    NON_READER_VALUES = {
        "REPO": "the root of the checkout, which the set-up clones",
        "TOOLS": "the tools that the set-up copies into the clone",
        "REFERENCE_COMMIT": "the commit whose packager the set-up reads for the reference build",
        "REFERENCE_EDITS": "the edits that adapt the reference packager to the licence copies, the wrapped layout "
                           "and the short skill",
        "KEEP": "the name of a planted file that a build must keep",
        "KEEP_TEXT": "the text of that planted file",
        "ALPHABET": "the characters that the near misses insert or put in place of another",
        "SAMPLE_VERSION": "a second version for the near misses",
        "OTHER_PLANTS": "the entries of dist/ that a build must keep",
        "STALE_VERSIONS": "the versions of the earlier outputs that plant_stale writes",
        "WORK_LINK": "the symbolic link with a work-folder name that a build must keep",
        "WORK_LINK_FILE": "the file in the folder outside dist/ that that link points to",
        "LEFTOVER_WORK": "the leftover work folders that a build must keep",
        "LEFTOVER_FILE": "the file at an output name in each leftover work folder",
        "LEFTOVER_TEXT": "the text of that file",
        "WIDE_LOCALES": "the locales that the locale case tries",
        "NON_ASCII_FILES": "the names outside ASCII that the locale case plants",
        "REFUSED_NAME": "the end of the error of the packager for an entry at an output name that it refuses",
        "REMOVAL_FAILED": "the error of the packager when it could not remove an earlier output",
        "LINKED_DIST": "the error of the packager when dist is a symbolic link",
        "OUTPUT_NAME": "the output names of the packager, which the dist cases match",
        "SKILL_FILE_LIMIT": "the skill-only limit on the number of file entries of the skill zip",
        "REVERTED_CHECKS": "the 2 refusals of the packager that cases 33 and 34 neutralize",
        "WORK_NAME": "the work-folder names of the packager, which the dist cases match",
        "GLOBIGNORE_VALUE": "the GLOBIGNORE of the 2 cases that set it",
        "SHELL_VARIABLES": "the variables of the environment that no build inherits",
        "BUILD_TIMEOUT": "the longest that the test waits for a build or a git command",
        "REAP_TIMEOUT": "the longest that the test waits for an ended build's bash to end, and then for its output",
        "MOVE_EXIT": "the exit code of the stand-in mv that refuses a move",
        "TEMP_PREFIX": "the start of the name of the test's temporary folder",
        "NOT_TRAPPED": "the signals that TRAPPED_SIGNALS leaves out",
        "TRAPPED_SIGNALS": "the signals that the signal cases send to a build",
        "NAMED_SIGNALS": "the signals of TRAPPED_SIGNALS that have cases named after them",
        "OTHER_SIGNALS": "the signals of TRAPPED_SIGNALS that no case names",
        "SIGNAL_NAMES": "the signal names that the packager asks kill -l for",
        "NON_LINUX_NAMES": "the signal names that a platform other than Linux may lack",
        "SHELL_OPTIONS_OFF": "the shell options that the packager turns off",
        "PLANT_PATHS": "the paths that the self-check of the trace expects removed outside the clone",
        "KEPT_PATHS": "the paths that the self-check of the trace expects removed in dist/",
        "ORACLE_FORMS": "the removals that the self-check of the trace adds to the packager",
    }
    # The only functions that a value of an assignment at module level, or
    # in a class body there, may call, each as its source spells it: those
    # that such values call at this head, and no other, which a subtest
    # holds, so that a name added here that no value calls fails it.
    ALLOWED_CALLS = ("MAKERS.items", "Path", "Path(__file__).resolve", "chr", "len", "range", "re.compile", "tuple")
    # Fragments of a module that each hold a statement outside the allowed
    # shapes of module_shape_problems, a near miss of an allowed shape or a
    # statement of another kind, each with the problems, 1 or more, that
    # module_shape_problems must give for it. These rows, the 1941 rows of
    # shape_grid, the rows of the tables below and the check of the module
    # itself hold each rule of module_shape_problems: dropping it or, for a
    # comparison or a set operation, inverting it fails the pin, and so
    # does putting the members of another class, or of all classes, in
    # place of those of a class. The grid puts a call, a lambda, a :=, a
    # list, set or dict comprehension and a generator expression in the
    # annotation of the first, second and last of 3 positional-only,
    # positional and keyword-only parameters and of a var and a
    # var-keyword parameter, in a return annotation, and in the bound or
    # default of the first, second and last of 3 type parameters, at
    # depths 0 to 3; a call, an attribute, a list, a lambda and a := as the
    # default of the first, second and last of 3 parameters of each of
    # those 3 kinds, at depths 0 to 3; each such def at module level and
    # in a class body; a :=, a lambda, a call that ALLOWED_CALLS does not
    # list and a call and a subscript of a class in a value at module level
    # and in a class body, alone or as the first, second or last of 3
    # elements of lists 1 to 3 deep; and a name that MODULE_IMPORTS does
    # not list and an alias as the first, second or last of 3 names of an
    # import and of a from import, and a star; as the first, second or last
    # of 3 members of a class body, a def and an assignment of a name that
    # CLASS_MEMBERS does not list, a def with a default that is not a
    # constant or a name, a value that calls a function that ALLOWED_CALLS
    # does not list or subscripts a class, a pass, an annotated, chained or
    # attribute assignment, an async def and a number, and a text as the
    # second or last; as the only member of DistBuilds, a def under the
    # name of a case of DistTests; as the first, second or last of 3
    # statements at
    # module level, a number, an import that MODULE_IMPORTS does not list,
    # an import alias, a star, a chained assignment, an assignment of a
    # name that the value lists do not hold, a value that calls a function
    # that ALLOWED_CALLS does not list, a def that MODULE_DEFS does not
    # list, a def with a default that is not a constant or a name, a class
    # that is not NAME(unittest.TestCase), a class that CLASS_MEMBERS does
    # not list, an if other than the main guard, a pass, an annotated
    # assignment, an async def and a for, and a text as the second or last;
    # and execve, staticmethod, classmethod and a call of unittest.skip as
    # the first, second or last of 3 decorators on a def at module level
    # and on a member of a class; and in each of the classes
    # DistTests and TraceReaderTests, a member def with staticmethod or
    # classmethod twice or called with an argument, and a class nested in
    # the class body as the first, second or last of 3 members. Each row
    # that puts a := in an annotation
    # or a type parameter parses with ast.parse, which the check uses, but
    # CPython 3.14.4 refuses to compile it, so it pins only that the check
    # refuses a := there. Narrowing a membership list,
    # a loop over a collection or a walk of a tree in it to its first
    # element or its top fails the pin where it changes the problems of a
    # row of these tables or of the grid, or of the module itself; no
    # broader narrowing is claimed.
    # Among the rows of this table are the forms that bind a name at module level outside
    # the allowed shapes, such as globals()["EXEC_CALLS"] = {"execve"}, a
    # def, class, import or class member whose name the lists do not hold,
    # a subscript of a class, and a def at module level with staticmethod
    # or classmethod, a class with a base besides unittest.TestCase, the
    # class DistBuilds with a base, another class with no base, with
    # DistBuilds as its only, its last or a repeated base or with another
    # class before unittest.TestCase, TraceReaderTests with DistBuilds as
    # its first base, DistSignalTests without it, a setUp, which
    # CLASS_MEMBERS lists for DistBuilds, as a member of DistTests, and a
    # call of sorted, set, globals or globals().setdefault.
    SHAPE_MUTANTS = (
        ('"""A docstring."""\n"""A second docstring."""',
         ["line 2: an expression statement that is not the docstring of the module"]),
        ('b"""Bytes, not a docstring."""', ["line 1: an expression statement that is not the docstring of the module"]),
        ('(EXEC_CALLS := {"execve"})', ["line 1: an expression statement that is not the docstring of the module"]),
        ('exec("EXEC_CALLS = {\'execve\'}")',
         ["line 1: an expression statement that is not the docstring of the module"]),
        ('import re as regex', ["line 1: an import with an alias or a star"]),
        ('from re import *', ["line 1: an import with an alias or a star"]),
        ('globals()["EXEC_CALLS"] = {"execve"}', ["line 1: an assignment that does not bind exactly 1 name"]),
        ('os.SEEK_SET = 1', ["line 1: an assignment that does not bind exactly 1 name"]),
        ('EXEC_CALLS = KEEP = {"execve"}', ["line 1: an assignment that does not bind exactly 1 name"]),
        ('EXEC_CALLS, KEEP = {"execve"}, "keep.txt"', ["line 1: an assignment that does not bind exactly 1 name"]),
        ('EXEC_CALLS = {"execve"}', ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists"]),
        ('EXEC_CALLS = os.SEEK_SET', ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists"]),
        ('EXEC_CALLS = KEEP + ALPHABET',
         ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists"]),
        ('EXEC_CALLS = range(3)', ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists"]),
        ('EXEC_CALLS = "execve".split()',
         ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists",
          "line 1: a call of 'execve'.split, which ALLOWED_CALLS does not list"]),
        ('EXEC_CALLS = dict.fromkeys(TOOLS)',
         ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists",
          "line 1: a call of dict.fromkeys, which ALLOWED_CALLS does not list"]),
        ('EXEC_CALLS = str.maketrans("a", "b")',
         ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists",
          "line 1: a call of str.maketrans, which ALLOWED_CALLS does not list"]),
        ('EXEC_CALLS = builtins.frozenset(("execve",))',
         ["line 1: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists",
          "line 1: a call of builtins.frozenset, which ALLOWED_CALLS does not list"]),
        ('KEEP = frozenset(("execve",))', ["line 1: a call of frozenset, which ALLOWED_CALLS does not list"]),
        ('KEEP = exec("EXEC_CALLS = 1") or "keep.txt"', ["line 1: a call of exec, which ALLOWED_CALLS does not list"]),
        ('KEEP = (EXEC_CALLS := "keep.txt")', ["line 1: a value that holds := or lambda"]),
        ('KEEP = lambda: "keep.txt"', ["line 1: a value that holds := or lambda"]),
        ('EXEC_CALLS: tuple = ("execve",)', ["line 1: a statement of kind AnnAssign, which no allowed shape takes"]),
        ('TOOLS += ("execve",)', ["line 1: a statement of kind AugAssign, which no allowed shape takes"]),
        ('@(EXEC_CALLS := staticmethod)\ndef git():\n    pass',
         ["line 2: a def with a decorator that it may not have"]),
        ('def git(calls=(EXEC_CALLS := {"execve"})):\n    return calls',
         ["line 1: a default that is not a constant or a name"]),
        ('def git(calls=["execve"]):\n    return calls', ["line 1: a default that is not a constant or a name"]),
        ('def git(*, calls=frozenset()):\n    return calls', ["line 1: a default that is not a constant or a name"]),
        ('def git(calls: exec("EXEC_CALLS = 1")):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git() -> [EXEC_CALLS for EXEC_CALLS in "x"]:\n    pass',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git[T: exec("EXEC_CALLS = 1")]():\n    pass',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('class DistTests((EXEC_CALLS := unittest.TestCase)):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('@unittest.skip("unused")\nclass DistTests(unittest.TestCase):\n    """A docstring."""',
         ["line 2: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests(unittest.TestCase, metaclass=type):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests[T](unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    globals()["EXEC_CALLS"] = {"execve"}',
         ["line 2: a statement in a class body that is not its docstring, a def or an assignment to 1 name"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    """A docstring."""\n    """A second docstring."""',
         ["line 3: a statement in a class body that is not its docstring, a def or an assignment to 1 name"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    @property\n    def real_path(self):\n        pass',
         ["line 3: a def with a decorator that it may not have"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    def real_path(self, calls=frozenset()):\n'
         '        return calls',
         ["line 2: a default that is not a constant or a name"]),
        ('class TraceReaderTests(unittest.TestCase):\n    CLONE = frozenset(("execve",))',
         ["line 2: a call of frozenset, which ALLOWED_CALLS does not list"]),
        ('@staticmethod\ndef git():\n    pass', ["line 2: a def with a decorator that it may not have"]),
        ('@classmethod\ndef git():\n    pass', ["line 2: a def with a decorator that it may not have"]),
        ('class DistTests(unittest.TestCase, dict):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests(dict, unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('KEEP = sorted("keep.txt")', ["line 1: a call of sorted, which ALLOWED_CALLS does not list"]),
        ('KEEP = set("keep.txt")', ["line 1: a call of set, which ALLOWED_CALLS does not list"]),
        ('KEEP = globals()', ["line 1: a call of globals, which ALLOWED_CALLS does not list"]),
        ('KEEP = globals().setdefault("EXEC_CALLS", "keep.txt")',
         ["line 1: a call of globals().setdefault, which ALLOWED_CALLS does not list",
          "line 1: a call of globals, which ALLOWED_CALLS does not list"]),
        ('def execve():\n    pass', ["line 1: a def execve, which MODULE_DEFS does not list"]),
        ('def exec_calls(calls="execve"):\n    return calls',
         ["line 1: a def exec_calls, which MODULE_DEFS does not list"]),
        ('class Unused(unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class Unused, which CLASS_MEMBERS does not list"]),
        ('class TraceReaderTests(unittest.TestCase):\n    EXEC_CALLS = ("execve",)',
         ["line 2: a member EXEC_CALLS of the class TraceReaderTests, which CLASS_MEMBERS does not list"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    def __class_getitem__(cls, item):\n        pass',
         ["line 2: a member __class_getitem__ of the class DistTests, which CLASS_MEMBERS does not list"]),
        ('class TraceReaderTests(unittest.TestCase):\n    CLONE = DistTests[0]',
         ["line 2: a call or a subscript of the class DistTests"]),
        ('KEEP = TraceReaderTests.MAKERS and DistTests()',
         ["line 1: a call of DistTests, which ALLOWED_CALLS does not list",
          "line 1: a call or a subscript of the class DistTests"]),
        ('import builtins', ["line 1: import builtins, which MODULE_IMPORTS does not list"]),
        ('from os import execve', ["line 1: from os import execve, which MODULE_IMPORTS does not list"]),
        ('if True:\n    EXEC_CALLS = {"execve"}', ["line 1: an if statement other than the main guard"]),
        ('if __name__ == "__main__":\n    unittest.main()\nelse:\n    EXEC_CALLS = {"execve"}',
         ["line 1: an if statement other than the main guard"]),
        ('if __name__ == "__main__":\n    globals()["EXEC_CALLS"] = {"execve"}',
         ["line 1: an if statement other than the main guard"]),
        ('async def unused():\n    pass',
         ["line 1: a statement of kind AsyncFunctionDef, which no allowed shape takes"]),
        ('return', ["line 1: a statement of kind Return, which no allowed shape takes"]),
        ('del TOOLS', ["line 1: a statement of kind Delete, which no allowed shape takes"]),
        ('type EXEC_CALLS = {"execve"}', ["line 1: a statement of kind TypeAlias, which no allowed shape takes"]),
        ('for EXEC_CALLS in [{"execve"}]:\n    pass',
         ["line 1: a statement of kind For, which no allowed shape takes"]),
        ('async for EXEC_CALLS in TOOLS:\n    pass',
         ["line 1: a statement of kind AsyncFor, which no allowed shape takes"]),
        ('while not globals().setdefault("EXEC_CALLS", {"execve"}):\n    pass',
         ["line 1: a statement of kind While, which no allowed shape takes"]),
        ('with open(__file__) as EXEC_CALLS:\n    pass',
         ["line 1: a statement of kind With, which no allowed shape takes"]),
        ('async with open(__file__) as EXEC_CALLS:\n    pass',
         ["line 1: a statement of kind AsyncWith, which no allowed shape takes"]),
        ('match {"execve"}:\n    case EXEC_CALLS:\n        pass',
         ["line 1: a statement of kind Match, which no allowed shape takes"]),
        ('raise SystemExit', ["line 1: a statement of kind Raise, which no allowed shape takes"]),
        ('try:\n    EXEC_CALLS = {"execve"}\nexcept Exception:\n    pass',
         ["line 1: a statement of kind Try, which no allowed shape takes"]),
        ('try:\n    EXEC_CALLS = {"execve"}\nexcept* Exception:\n    pass',
         ["line 1: a statement of kind TryStar, which no allowed shape takes"]),
        ('assert globals().setdefault("EXEC_CALLS", {"execve"})',
         ["line 1: a statement of kind Assert, which no allowed shape takes"]),
        ('global EXEC_CALLS', ["line 1: a statement of kind Global, which no allowed shape takes"]),
        ('nonlocal EXEC_CALLS', ["line 1: a statement of kind Nonlocal, which no allowed shape takes"]),
        ('pass', ["line 1: a statement of kind Pass, which no allowed shape takes"]),
        ('break', ["line 1: a statement of kind Break, which no allowed shape takes"]),
        ('continue', ["line 1: a statement of kind Continue, which no allowed shape takes"]),
        ('def git(calls: lambda: 1):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(calls: (EXEC_CALLS := 1)):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(calls: {calls for calls in "x"}):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(calls: {calls: 1 for calls in "x"}):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(calls: (calls for calls in "x")):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(calls: len(), /):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(*, calls: len()):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(*calls: len()):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('def git(**calls: len()):\n    return calls',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    real_path = KEEP = None',
         ["line 2: a statement in a class body that is not its docstring, a def or an assignment to 1 name"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    os.SEEK_SET = None',
         ["line 2: a statement in a class body that is not its docstring, a def or an assignment to 1 name"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    real_path = KEEP = "A docstring."',
         ["line 2: a statement in a class body that is not its docstring, a def or an assignment to 1 name"]),
        ('from .pathlib import Path', ["line 1: from .pathlib import Path, which MODULE_IMPORTS does not list"]),
        ('import builtins as re', ["line 1: an import with an alias or a star"]),
        ('def execve(calls=TOOLS):\n    return calls', ["line 1: a def execve, which MODULE_DEFS does not list"]),
        ('class Unused(unittest.TestCase):\n    """A docstring."""\nKEEP = Unused[0]',
         ["line 1: a class Unused, which CLASS_MEMBERS does not list",
          "line 3: a call or a subscript of the class Unused"]),
        ('KEEP = TraceReaderTests[0]', ["line 1: a call or a subscript of the class TraceReaderTests"]),
        ('KEEP = None\nclass Unused(unittest.TestCase):\n    """A docstring."""\nKEEP = Unused[0]',
         ["line 2: a class Unused, which CLASS_MEMBERS does not list",
          "line 4: a call or a subscript of the class Unused"]),
        ('KEEP = (None, lambda: 1)', ["line 1: a value that holds := or lambda"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    @staticmethod\n    @property\n'
         '    def real_path():\n        pass',
         ["line 4: a def with a decorator that it may not have"]),
        ('def git(*, keep=None, calls=frozenset()):\n    return calls',
         ["line 1: a default that is not a constant or a name"]),
        ('def git(keep=None, calls=frozenset()):\n    return calls',
         ["line 1: a default that is not a constant or a name"]),
        ('def git[T, U: exec("EXEC_CALLS = 1")]():\n    pass',
         ["line 1: an annotation or type parameter that holds a call, lambda, comprehension or :="]),
        ('import os, re as regex', ["line 1: an import with an alias or a star"]),
        ('import os, execve', ["line 1: import execve, which MODULE_IMPORTS does not list"]),
        ('git = None', ["line 1: git, which neither READER_VALUES nor NON_READER_VALUES lists"]),
        ('def DistTests():\n    pass', ["line 1: a def DistTests, which MODULE_DEFS does not list"]),
        ('class git(unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class git, which CLASS_MEMBERS does not list"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    def test_trace_reader_values_are_pinned(self):\n'
         '        pass',
         ["line 2: a member test_trace_reader_values_are_pinned of the class DistTests, which CLASS_MEMBERS does not "
          "list"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    async def real_path(self):\n        pass',
         ["line 2: a statement in a class body that is not its docstring, a def or an assignment to 1 name"]),
        ('class DistBuilds(unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistBuilds(DistBuilds, unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests:\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests(DistBuilds):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests(unittest.TestCase, DistBuilds):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests(DistBuilds, DistBuilds, unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class DistTests(TraceReaderTests, unittest.TestCase):\n    """A docstring."""',
         ["line 1: a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or "
          "class DistBuilds, with no decorator, keyword or type parameter"]),
        ('class TraceReaderTests(DistBuilds, unittest.TestCase):\n    """A docstring."""',
         ["line 1: the class TraceReaderTests with the base DistBuilds, which DistTests and DistSignalTests "
          "have and no other class"]),
        ('class DistSignalTests(unittest.TestCase):\n    """A docstring."""',
         ["line 1: the class DistSignalTests without the base DistBuilds, which DistTests and DistSignalTests "
          "have and no other class"]),
        ('class DistTests(DistBuilds, unittest.TestCase):\n    def setUp(self):\n        pass',
         ["line 2: a member setUp of the class DistTests, which CLASS_MEMBERS does not list"]),
    )
    # Fragments of a module that each make a name as a side effect when
    # they run, each with the names that module_names_unbound must give for
    # it once it has run.
    SIDE_EFFECT_NAMES = (
        ('KEEP = globals().setdefault("EXEC_CALLS", {"execve"}) or "keep.txt"', ["EXEC_CALLS"]),
        ('KEEP = exec("EXEC_CALLS = {\'execve\'}") or "keep.txt"', ["EXEC_CALLS"]),
    )
    # Namespaces and fragments, each with the names that module_names_unbound
    # must give for them: a name that a namespace holds and no statement of
    # the fragment binds, a name that a statement binds and the namespace
    # lacks, and names that only start or only end with 2 underscores.
    UNBOUND_NAMES = (
        ({"__name__": "x", "TOOLS": ()}, 'TOOLS = ()', []),
        ({"__name__": "x"}, 'TOOLS = ()', ["TOOLS"]),
        ({"__name__": "x", "TOOLS": ()}, '', ["TOOLS"]),
        ({"__x": 1, "x__": 1, "__": 1}, '', ["__x", "x__"]),
    )
    # Fragments, each with the functions that module_value_calls must give
    # for it: only the values of assignments to exactly 1 name, at module
    # level or in a class body, and not in the body of a def.
    VALUE_CALLS = (
        ('KEEP = len(str(TOOLS))\nDIST = TOOLS[0]\nCLONE = len', ["len", "str"]),
        ('KEEP = re.compile(TOOLS)', ["re.compile"]),
        ('KEEP = DIST = len(TOOLS)', []),
        ('os.SEEK_SET = len(TOOLS)', []),
        ('KEEP: int = len(TOOLS)', []),
        ('class DistTests(unittest.TestCase):\n    KEEP = len(TOOLS)\n    DIST = KEEP = str(TOOLS)', ["len"]),
        ('class DistTests(unittest.TestCase):\n    os.SEEK_SET = str(TOOLS)', []),
        ('def git(calls=len):\n    KEEP = str(calls)\n    return KEEP', []),
    )
    # Fragments, each with the names that module_names must give for it.
    BOUND_NAMES = (
        ('import os.path, re\nfrom pathlib import Path', ["Path", "os", "re"]),
        ('KEEP = 1', ["KEEP"]),
        ('KEEP = DIST = 1', []),
        ('os.SEEK_SET = 1', []),
        ('TOOLS: tuple = ()', []),
        ('def git():\n    KEEP = 1\nclass DistTests(unittest.TestCase):\n    DIST = 1', ["DistTests", "git"]),
        ('async def git():\n    pass', []),
        ('for KEEP in TOOLS:\n    pass', []),
        ('del TOOLS', []),
    )
    # Whole modules as bytes, each with the problems that module_reading and
    # then module_shape_problems, on the text that module_reading gives,
    # must give. module_reading accepts a module only as plain UTF-8: it
    # decodes as strict UTF-8 with no byte order mark, neither line 1 nor
    # line 2 holds a coding declaration other than 1 that names utf-8, and
    # no CR stands outside CRLF; else it gives the empty text and, for each
    # rule broken, a problem with the line, 1 plus the LF bytes before it,
    # and the reason. The rows that it refuses hide a statement behind a
    # declaration of utf-7 or raw_unicode_escape, after LF, CRLF or CR line
    # ends, a blank or a blank-looking line 1, or a form feed, or start with
    # a byte order mark, or hold latin-1, a declaration with no name, bytes
    # that are not UTF-8 or an encoded surrogate, a CR at the end or a CR
    # alone after CRLF; the 2 rows that it accepts, each with a declaration
    # of utf-8, 1 with CRLF and 1 with LF line ends, give only the problems
    # of their statements.
    READING_MUTANTS = (
        (b'#!/usr/bin/env python3\r# coding: raw_unicode_escape\r# \\u000aprint("HIDDEN")\rprint("ok")\r',
         ["line 1: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8",
          "line 1: a CR that LF does not follow"]),
        (b'# coding: raw_unicode_escape\r# \\u000aprint("HIDDEN")\rprint("ok")\r',
         ["line 1: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8",
          "line 1: a CR that LF does not follow"]),
        (b'#!/usr/bin/env python3\r# coding: utf-7\r# +AAo-print("HIDDEN")\rprint("ok")\r',
         ["line 1: a coding declaration of 'utf-7', which codecs.lookup does not take to utf-8",
          "line 1: a CR that LF does not follow"]),
        (b'#!/usr/bin/env python3\r\n# coding: raw_unicode_escape\r\n# \\u000aprint("HIDDEN")\r\nprint("ok")\r\n',
         ["line 2: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8"]),
        (b'#!/usr/bin/env python3\n# coding: raw_unicode_escape\n# \\u000aprint("HIDDEN")\nprint("ok")\n',
         ["line 2: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8"]),
        (b'#!/usr/bin/env python3\n\x0c# coding: raw_unicode_escape\n# \\u000aprint("HIDDEN")\nprint("ok")\n',
         ["line 2: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8"]),
        (b'\r# coding: raw_unicode_escape\r# \\u000aprint("HIDDEN")\rprint("ok")\r',
         ["line 1: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8",
          "line 1: a CR that LF does not follow"]),
        (b'  \r# coding: raw_unicode_escape\r# \\u000aprint("HIDDEN")\rprint("ok")\r',
         ["line 1: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8",
          "line 1: a CR that LF does not follow"]),
        (b'# coding: raw_unicode_escape \\u000aprint("HIDDEN")\nprint("ok")\n',
         ["line 1: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8"]),
        (b'#!/usr/bin/env python3\n# coding: utf-7\n# +AAo-os.EXEC_CALLS = {"execve"}\n',
         ["line 2: a coding declaration of 'utf-7', which codecs.lookup does not take to utf-8"]),
        (b'#!/usr/bin/env python3\n# coding: raw_unicode_escape\n# \\u000aos.EXEC_CALLS = {"execve"}\n',
         ["line 2: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8"]),
        (b'# coding: raw_unicode_escape\nKEEP = "keep.txt"\n# \\u000a\\u000aos.EXEC_CALLS = {"execve"}',
         ["line 1: a coding declaration of 'raw_unicode_escape', which codecs.lookup does not take to utf-8"]),
        (b'\xef\xbb\xbfKEEP = "keep.txt"\n', ["line 1: a UTF-8 byte order mark"]),
        (b'\xef\xbb\xbf', ["line 1: a UTF-8 byte order mark"]),
        (b'# coding: latin-1\nKEEP = "\xe9"\n',
         ["line 2: a byte that is not strict UTF-8",
          "line 1: a coding declaration of 'latin-1', which codecs.lookup does not take to utf-8"]),
        (b'KEEP = 1\nKEEP = b"\xff"\n', ["line 2: a byte that is not strict UTF-8"]),
        (b'KEEP = 1\n\nKEEP = "\xed\xa0\x80"\n', ["line 3: a byte that is not strict UTF-8"]),
        (b'KEEP = "keep.txt"\nKEEP = 2\r', ["line 2: a CR that LF does not follow"]),
        (b'KEEP = 1\r\nKEEP = 2\r\nKEEP = 3\rKEEP = 4\n', ["line 3: a CR that LF does not follow"]),
        (b'# coding:\nKEEP = 1\n', ["line 1: a coding declaration of '', which codecs.lookup does not take to utf-8"]),
        (b'#!/usr/bin/env python3\r\n# -*- coding: utf-8 -*-\r\nKEEP = "keep.txt"\r\n', []),
        (b'# coding: utf-8\nEXEC_CALLS = {"execve"}\n',
         ["line 2: EXEC_CALLS, which neither READER_VALUES nor NON_READER_VALUES lists"]),
    )
    # The constant at each place where the code of each reader function
    # loads 1, in the order that code_constants gives: the texts, numbers
    # and sets of call names and of results that it reads with or tests a
    # call for, the defaults and keyword names that it passes, and the texts
    # of its errors. A constant that 2 places load is listed for each.
    READER_CONSTANTS = {
        "trace_bytes": [
            0, "latin-1", 16, 8, 255, "latin-1", None, "latin-1"
        ],
        "trace_string": [
            "the trace gives the path %r, which is not 1 whole string in hex escapes", 1
        ],
        "trace_folder": [
            "the trace gives the descriptor %r, which the test cannot read", 1, "AT_FDCWD", None, 2, 2, " (deleted)",
            "the trace gives the descriptor %r, with no path that the test can use"
        ],
        "trace_arguments": [
            0, 0, "", 0, "\\", 1, "", '"<', '"', '"', ">", "{[(", 1, "}])", 1, ",", 0, 1, 1, None
        ],
        "trace_unread": [
            "(", ""
        ],
        "trace_call": [
            "the trace holds a call that the test cannot read: %r", "?",
            "the trace gives a result for a call that it cut short: %r", None, "(", None, None,
            "the trace holds a call that the test cannot read: %r", "(", "?",
            "the trace gives a result for a call whose arguments strace could not read: %r", None, None, "???",
            "the trace holds a call that the test cannot read: %r"
        ],
        "trace_records": [
            "latin-1", "the trace holds a line that the test cannot read: %r", 1, 2, "+++",
            "the trace shows process %d after the call at which it ended: %r", "---", (None, ""), 1, "(",
            "the trace resumes a call that it did not start: %r", 2,
            "the trace starts a call of process %d before it resumes the last", None, None, 1,
            "the trace starts a call of process %d before it resumes the last", ("result_given",), None, False, -1, 1,
            ("result_given",), False
        ],
        "traced_path": [
            "the trace gives the relative path %r in a current folder that it does not show, after a change of "
            "folder or a making of a process that strace cut short"
        ],
        "traced_removals": [
            "the trace records no call", 0, 0, 0, "the trace shows process %d, which no traced call made", 1, None, 0,
            ", ", 0, (None, "?"), 1, ("chdir", "fchdir"), "0", 0, 0, None, 0, "chdir", 0, 0, 0, (None, "?"), 0, None,
            (None, "?", "0"), 0, "the trace holds the call %s, which the test did not ask strace for"
        ],
    }
    # The defaults of each reader function that has any, positional and
    # keyword-only; each other reader function has none.
    READER_DEFAULTS = {"trace_call": ((True,), None)}
    # The names that the code of the reader functions loads and that the
    # module does not bind, each of which must be the builtin of that name;
    # and the modules among the names that it loads and that the module
    # binds, the others of which must be those of READER_VALUES or of the
    # reader functions.
    READER_BUILTINS = ("AssertionError", "bool", "bytearray", "bytes", "int", "len", "set")
    READER_MODULES = ("os",)
    # The name of each def at module level, each import at module level as
    # its source spells it with 1 name, and the name of each class at
    # module level with the name of each def and each assignment to 1 name
    # in its body, in the order of the source; module_shape_problems gives a
    # problem for each other.
    MODULE_DEFS = ("git", "sha256", "checksum_form", "flat_due", "reference_packager", "edits", "near_misses",
                   "outputs", "snapshot",
                   "default_signals", "signal_label", "trapped_without", "end_group", "sh_word", "lstat_tree",
                   "trace_bytes", "trace_string", "trace_folder", "trace_arguments", "trace_unread", "trace_call",
                   "trace_records", "traced_path", "traced_removals")
    MODULE_IMPORTS = ("import hashlib", "import os", "import re", "import resource", "import shlex", "import shutil",
                      "import signal", "import stat", "import subprocess", "import tempfile", "import time",
                      "import unittest", "import zipfile", "from pathlib import Path")
    CLASS_MEMBERS = {
        "DistBuilds": ("setUpClass", "tearDownClass", "setUp", "plants", "packager_env", "run_packager", "build",
                       "outside", "bin_dir", "write_script", "recorder", "records", "real", "plant",
                       "assert_plants_kept", "good_build", "plant_stale", "held_signal", "popen_build",
                       "assert_signal_ends_build", "trap_stand_ins", "work_folder"),
        "DistTests": ("assert_refused_leaves_nothing", "stand_in", "calls", "test_good_build_keeps_other_files",
                      "test_good_build_without_dist", "test_good_build_matches_reference",
                      "test_checksum_files_have_the_exact_form", "plugin_entry",
                      "test_plugin_zip_and_sums", "test_plugin_zip_reproducible",
                      "test_plugin_byte_check_refuses_attribute", "test_cross_archive_comparisons",
                      "test_skill_file_limit", "assert_limit_after_revert", "test_skill_md_limit_after_revert",
                      "test_nested_claude_plugin_after_revert", "assert_refusal_after_revert",
                      "test_root_layout_refusal_after_revert", "test_skill_zip_has_one_root_folder",
                      "test_skills_subtree_refusal_after_revert", "test_claude_plugin_refusal_after_revert",
                      "test_agent_plugins_manifest_refusal_after_revert", "PLUGIN_EXTRACT", "PLUGIN_EXPECTED",
                      "test_plugin_entry_list_refusal", "test_plugin_top_level_refusal_after_revert",
                      "test_plugin_required_entry_refusal_after_revert", "test_sums_grammar_refusal",
                      "test_sums_malformed_digest_refusal", "PLUGIN_BLOB_CMP",
                      "test_cross_archive_refusal_after_revert", "test_stale_manifest_version_refusal", "SKILL_8K",
                      "build_after_commit", "test_missing_short_skill_refusal",
                      "test_stale_short_skill_stamp_refusal", "test_undeclared_short_skill_builds",
                      "test_plugin_required_short_skill_refusal_after_revert", "flat_names", "plant_latch",
                      "flat_clone", "flat_build", "test_an_unarmed_build_writes_the_7_outputs_only",
                      "test_an_armed_build_writes_9_outputs", "test_a_version_below_the_latch_builds_no_flat_zip",
                      "test_a_stale_flat_output_is_removed", "test_a_flat_entry_that_differs_is_refused",
                      "FLAT_RECIPE", "FLAT_EXPECTED", "test_a_flat_zip_that_keeps_the_folder_is_refused",
                      "test_the_flat_zip_is_reproducible", "test_the_flat_zip_keeps_its_recipe",
                      "test_a_version_above_the_latch_builds_9_outputs", "test_refused_tag_leaves_nothing",
                      "test_refused_release_date_leaves_nothing", "test_refused_unknown_argument_leaves_nothing",
                      "test_autocrlf_build_leaves_nothing", "refusing_mv", "test_failed_move_leaves_nothing",
                      "refusing_rm", "test_failed_removal_of_output_refused",
                      "test_moves_staged_zips_before_checksums", "test_no_output_in_dist_during_checks",
                      "test_zip_runs_in_layout_folder", "test_symlinked_dist_refused",
                      "test_dangling_symlinked_dist_refused", "test_file_dist_refused", "test_fifo_dist_refused",
                      "assert_no_work_folder", "test_output_name_folder_kept", "plant_object",
                      "assert_object_unchanged", "move_then_fail", "assert_object_refused",
                      "test_link_at_zip_name_refused", "test_link_at_zip_name_refused_with_failed_move",
                      "test_link_at_zip_checksum_name_refused", "test_link_at_checksum_name_refused",
                      "test_link_at_checksum_name_refused_with_failed_move", "test_fifo_at_output_name_refused",
                      "test_fifo_at_output_name_refused_with_failed_move", "test_link_at_flat_zip_name_refused",
                      "test_fifo_at_flat_checksum_name_refused", "wide_locale", "test_name_tests_ignore_locale",
                      "assert_inherited_option", "test_inherited_failglob", "test_inherited_dotglob",
                      "test_inherited_nocasematch", "test_inherited_noglob", "test_inherited_globignore",
                      "test_globignore_from_bash_env", "test_good_build_removes_work_folder", "assert_trap",
                      "test_failed_build_keeps_exit_code_and_removes_work_folder",
                      "test_trap_continues_after_failed_output_removal",
                      "test_failed_build_keeps_exit_code_after_failed_work_folder_removal",
                      "test_good_build_exits_0_after_failed_work_folder_removal", "test_name_test_edges", "real_path",
                      "stated_removal", "traced_build", "test_removals_only_as_stated",
                      "test_trace_reports_each_form", "test_leftover_work_folders_kept",
                      "test_dist_link_after_mkdir_refused", "last_cmp",
                      "test_folder_at_output_name_after_refusal_fails_move",
                      "test_work_folder_moved_before_moves_fails", "test_relative_invocation_ignores_cdpath",
                      "builtin_stand_in", "kill_not_knowing", "recording_trap", "shopt_not_knowing", "assert_traps",
                      "test_unknown_signal_names_skipped", "test_unknown_shell_options_skipped", "end_left_group",
                      "test_build_past_its_limit_ends_within_bound"),
        "DistSignalTests": ("holding_rm", "test_other_signals_during_move_leave_nothing",
                            "test_sigterm_during_move_leaves_nothing", "test_sighup_during_move_leaves_nothing",
                            "test_sigint_during_move_leaves_nothing", "assert_signal_during_first_removal",
                            "test_sigterm_during_first_removal_leaves_nothing",
                            "test_sighup_during_first_removal_leaves_nothing",
                            "test_sigint_during_first_removal_leaves_nothing",
                            "test_other_signals_during_first_removal_leave_nothing", "assert_signal_during_trap",
                            "test_sigterm_during_exit_trap_ignored", "test_sighup_during_exit_trap_ignored",
                            "test_sigint_during_exit_trap_ignored", "test_other_signals_during_exit_trap_ignored"),
        "ChecksumFormTests": ("ZIP", "DIGEST", "test_the_form_of_a_good_build_is_taken",
                              "test_each_faulty_text_is_refused"),
        "TraceReaderTests": ("CLONE", "FORK", "SHARED", "MAKERS", "made", "written", "chained", "CUTTERS", "OWNERS",
                             "FIRST_KINDS", "orders", "first_call", "allowance_trace", "hexed", "SIGNATURES", "FLAGS",
                             "PATH_ORDINALS", "PROCESS_KINDS", "UNUSABLE_DESCRIPTORS", "PIN_RESULTS", "removing_paths",
                             "removing_call", "removal_coordinates", "removals", "OTHER", "CUT_SHORT", "MADE",
                             "cut_short", "test_trace_reads_calls_cut_short_by_an_ended_process",
                             "test_trace_reads_both_paths_of_renameat2",
                             "test_trace_follows_the_folder_of_each_process", "test_trace_refuses_what_it_cannot_read",
                             "test_trace_admits_1_process_with_no_maker_for_each_call_cut_short", "LINUX_CALLS",
                             "test_trace_refuses_each_call_not_asked_for", "LINUX_HEADER", "LINUX_DEFINE",
                             "test_linux_calls_match_the_header", "READER_VALUES", "NON_READER_VALUES",
                             "ALLOWED_CALLS", "SHAPE_MUTANTS", "SIDE_EFFECT_NAMES", "UNBOUND_NAMES", "VALUE_CALLS",
                             "BOUND_NAMES", "READING_MUTANTS", "READER_CONSTANTS",
                             "READER_DEFAULTS", "READER_BUILTINS", "READER_MODULES", "MODULE_DEFS", "MODULE_IMPORTS",
                             "CLASS_MEMBERS", "typed", "code_constants", "module_shape_problems", "module_value_calls",
                             "module_names", "module_reading", "module_names_unbound", "shape_grid",
                             "reading_grid",
                             "test_trace_reader_values_are_pinned"),
    }

    @staticmethod
    def typed(value):
        """value with the type of each value in it, the items of a dict in
        their order, the members of a set in no order and a pattern by its
        source and its flags, so that == on 2 such values compares each of
        these, which == on the values themselves does not."""
        typed = TraceReaderTests.typed
        if isinstance(value, dict):
            return type(value), tuple((typed(key), typed(member)) for key, member in value.items())
        if isinstance(value, (tuple, list)):
            return type(value), tuple(typed(member) for member in value)
        if isinstance(value, (set, frozenset)):
            return type(value), frozenset(typed(member) for member in value)
        if isinstance(value, re.Pattern):
            return type(value), typed(value.pattern), value.flags
        return type(value), value

    @staticmethod
    def code_constants(code) -> list:
        """The constant that code, or code nested in it, loads at each place
        of the source, in the order of the source: by the line and then the
        column where the place starts, and then by the line and the column
        where it ends; constants that the same place loads stand in the
        order of their instructions. A tuple of the keyword names that a
        call passes stands at the place of that call, which starts before
        its arguments. The compiler keeps 1 constant for constants that are
        equal, so the constants of code alone do not show at how many
        places a constant stands. The list keeps only the order of the
        constants, not their places, so the pin is a pin of that order: an
        edit that moves a constant to another place and keeps that order
        passes the pin and is held only as far as the traces hold it. The
        pin of that order rests on CPython 3.14.4, the version that
        .python-version names and the only version that was run: on which
        values its compiler makes constants, and on the place, the line and
        column where it starts and ends, that it gives each instruction
        that loads 1; under -X no_debug_ranges, which drops the columns, the
        pin fails, and on another version READER_CONSTANTS may need to
        change."""
        import dis
        places, codes = [], [code]
        while codes:
            current = codes.pop()
            for instruction in dis.get_instructions(current):
                if instruction.opcode in dis.hasconst or instruction.opname == "LOAD_SMALL_INT":
                    if None in instruction.positions:
                        raise AssertionError("the compiler gives no place for the constant %r"
                                             % (instruction.argval,))
                    line, end_line, column, end_column = instruction.positions
                    places.append(((line, column, end_line, end_column), instruction.argval))
            codes.extend(constant for constant in current.co_consts if hasattr(constant, "co_consts"))
        return [constant for _, constant in sorted(places, key=lambda place: place[0])]

    @classmethod
    def module_shape_problems(cls, source: str) -> list:
        """The statements at module level of source that have none of the
        allowed shapes, or that bind a name that the lists below do not
        hold, found by the syntax tree of source, each as line N: and why,
        in the order of the source. The allowed shapes are: the docstring
        of the module, a text, as its first statement; import NAME and from
        NAME import NAME, with no alias and no star, each spelt with 1 name
        as MODULE_IMPORTS lists it; an assignment of a value to exactly 1
        name, which READER_VALUES or NON_READER_VALUES lists; a def with no
        decorator, whose name MODULE_DEFS lists; the class DistBuilds
        with no base, DistTests and DistSignalTests each as
        NAME(DistBuilds, unittest.TestCase) and a class of another name
        as NAME(unittest.TestCase), each with no decorator,
        keyword or type parameter, whose name CLASS_MEMBERS lists, and
        whose body holds
        only its docstring, as its first statement, defs that staticmethod
        or classmethod may decorate, and assignments of a value to exactly
        1 name, each def and assignment under a name that CLASS_MEMBERS
        lists for that class; and if __name__ == "__main__":
        unittest.main(), with no else. Each default of a def is a constant
        or a name, and its annotations and type parameters hold no call,
        lambda, comprehension or :=, though CPython refuses to compile a :=
        there, which ast.parse takes; each value of an
        assignment holds no := and no lambda, calls only the functions of
        ALLOWED_CALLS, and neither calls nor subscripts a name of a class
        of the module or of CLASS_MEMBERS, so that no value runs a def of a
        class, such as __class_getitem__, through the name of the class at
        import. Any other
        statement at module level, or in such a class body, is a problem.
        The bodies of the defs are not checked, and neither is what a call
        of ALLOWED_CALLS, an imported module or a value that holds neither
        a call nor a subscript of a class does when it runs."""
        import ast
        problems = []
        guard = ast.dump(ast.parse('if __name__ == "__main__":\n    unittest.main()').body[0])
        hidden = (ast.Call, ast.Lambda, ast.NamedExpr, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
        tree = ast.parse(source)
        classes = set(cls.CLASS_MEMBERS) | {node.name for node in tree.body if isinstance(node, ast.ClassDef)}

        def problem(node, why):
            problems.append("line %d: %s" % (node.lineno, why))

        def docstring(place, node) -> bool:
            return (place == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str))

        def check_value(node):
            if any(isinstance(part, (ast.NamedExpr, ast.Lambda)) for part in ast.walk(node.value)):
                problem(node, "a value that holds := or lambda")
            for part in ast.walk(node.value):
                if isinstance(part, ast.Call) and ast.unparse(part.func) not in cls.ALLOWED_CALLS:
                    problem(node, "a call of %s, which ALLOWED_CALLS does not list" % ast.unparse(part.func))
                target = (part.func if isinstance(part, ast.Call)
                          else part.value if isinstance(part, ast.Subscript) else None)
                if isinstance(target, ast.Name) and target.id in classes:
                    problem(node, "a call or a subscript of the class %s" % target.id)

        def check_def(node, decorators):
            if [ast.unparse(decorator) for decorator in node.decorator_list] not in decorators:
                problem(node, "a def with a decorator that it may not have")
            arguments = node.args
            defaults = arguments.defaults + [default for default in arguments.kw_defaults if default is not None]
            if not all(isinstance(default, (ast.Constant, ast.Name)) for default in defaults):
                problem(node, "a default that is not a constant or a name")
            named = arguments.posonlyargs + arguments.args + arguments.kwonlyargs + [arguments.vararg, arguments.kwarg]
            header = [argument.annotation for argument in named if argument is not None]
            header += [node.returns, *node.type_params]
            if any(isinstance(part, hidden) for top in header if top is not None for part in ast.walk(top)):
                problem(node, "an annotation or type parameter that holds a call, lambda, comprehension or :=")

        for place, node in enumerate(tree.body):
            if isinstance(node, ast.Expr):
                if not docstring(place, node):
                    problem(node, "an expression statement that is not the docstring of the module")
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                if any(alias.asname is not None or alias.name == "*" for alias in node.names):
                    problem(node, "an import with an alias or a star")
                for alias in node.names:
                    spelt = ("import %s" % alias.name if isinstance(node, ast.Import)
                             else "from %s%s import %s" % ("." * node.level, node.module or "", alias.name))
                    if alias.asname is None and alias.name != "*" and spelt not in cls.MODULE_IMPORTS:
                        problem(node, "%s, which MODULE_IMPORTS does not list" % spelt)
            elif isinstance(node, ast.Assign):
                if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
                    problem(node, "an assignment that does not bind exactly 1 name")
                elif node.targets[0].id not in cls.READER_VALUES and node.targets[0].id not in cls.NON_READER_VALUES:
                    problem(node, "%s, which neither READER_VALUES nor NON_READER_VALUES lists" % node.targets[0].id)
                check_value(node)
            elif isinstance(node, ast.FunctionDef):
                check_def(node, [[]])
                if node.name not in cls.MODULE_DEFS:
                    problem(node, "a def %s, which MODULE_DEFS does not list" % node.name)
            elif isinstance(node, ast.ClassDef):
                bases = [ast.unparse(base) for base in node.bases]
                shapes = ([[]] if node.name == "DistBuilds"
                          else [["unittest.TestCase"], ["DistBuilds", "unittest.TestCase"]])
                if node.decorator_list or node.keywords or node.type_params or bases not in shapes:
                    problem(node, "a class that is not class NAME(unittest.TestCase), class NAME(DistBuilds, "
                                  "unittest.TestCase) or class DistBuilds, with no decorator, keyword or type "
                                  "parameter")
                elif ("DistBuilds" in bases) != (node.name in ("DistTests", "DistSignalTests")):
                    problem(node, "the class %s %s the base DistBuilds, which DistTests and DistSignalTests have "
                                  "and no other class" % (node.name, "with" if "DistBuilds" in bases else "without"))
                if node.name not in cls.CLASS_MEMBERS:
                    problem(node, "a class %s, which CLASS_MEMBERS does not list" % node.name)
                members = cls.CLASS_MEMBERS.get(node.name, ())
                for member_place, member in enumerate(node.body):
                    if isinstance(member, ast.FunctionDef):
                        check_def(member, [[], ["staticmethod"], ["classmethod"]])
                        if member.name not in members:
                            problem(member, "a member %s of the class %s, which CLASS_MEMBERS does not list"
                                    % (member.name, node.name))
                    elif (isinstance(member, ast.Assign) and len(member.targets) == 1
                          and isinstance(member.targets[0], ast.Name)):
                        check_value(member)
                        if member.targets[0].id not in members:
                            problem(member, "a member %s of the class %s, which CLASS_MEMBERS does not list"
                                    % (member.targets[0].id, node.name))
                    elif not docstring(member_place, member):
                        problem(member, "a statement in a class body that is not its docstring, a def or an "
                                        "assignment to 1 name")
            elif isinstance(node, ast.If):
                if ast.dump(node) != guard:
                    problem(node, "an if statement other than the main guard")
            else:
                problem(node, "a statement of kind %s, which no allowed shape takes" % type(node).__name__)
        return problems

    @staticmethod
    def module_value_calls(source: str) -> list:
        """The functions, sorted and each once, that the values of the
        assignments to 1 name at module level of source, and in the bodies
        of its classes, call, each as its source spells it, as
        module_shape_problems compares them with ALLOWED_CALLS."""
        import ast
        calls = set()
        for node in ast.parse(source).body:
            for statement in [node, *(node.body if isinstance(node, ast.ClassDef) else [])]:
                if (isinstance(statement, ast.Assign) and len(statement.targets) == 1
                        and isinstance(statement.targets[0], ast.Name)):
                    calls.update(ast.unparse(part.func) for part in ast.walk(statement.value)
                                 if isinstance(part, ast.Call))
        return sorted(calls)

    @staticmethod
    def module_names(source: str) -> list:
        """The names, sorted, that the statements at module level of source
        bind in the allowed shapes of module_shape_problems: each name that
        an import binds, each name that an assignment to exactly 1 name
        binds, and the name of each def and class. The names that a class
        body binds are not names of the module, and this does not give
        them; module_shape_problems compares them with CLASS_MEMBERS."""
        import ast
        names = set()
        for node in ast.parse(source).body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                names.add(node.targets[0].id)
            elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                names.add(node.name)
        return sorted(names)

    @staticmethod
    def module_reading(data: bytes) -> tuple:
        """The text of data, the bytes of a module, that the checks parse,
        and the problems of data. data is accepted only as plain UTF-8: it
        decodes as strict UTF-8 and does not start with the UTF-8 byte
        order mark; neither line 1 nor line 2 holds a coding declaration,
        the text coding followed by : or =, whatever stands before it,
        whose name, the run of ASCII characters that are letters, digits,
        _, - or . after any spaces or tabs, codecs.lookup does not take to
        utf-8, an empty name or 1 that codecs.lookup refuses among them;
        and no CR is followed by anything but LF, a CR at the end of data
        among them. The line of a byte is 1 plus the number of LF bytes
        before it, which, with no CR outside CRLF, is the line that
        CPython's tokenizer gives. Accepted, data gives its strict UTF-8
        text and no problems; refused, the empty text and 1 problem, line
        N: and the reason, for each rule that it breaks, in this order: the
        byte order mark or else the first byte that is not strict UTF-8;
        the first declaration that does not name utf-8, line 1 before line
        2; the first CR that LF does not follow."""
        import codecs
        import re
        problems, text = [], ""
        if data.startswith(codecs.BOM_UTF8):
            problems.append("line 1: a UTF-8 byte order mark")
        else:
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError as error:
                problems.append("line %d: a byte that is not strict UTF-8" % (1 + data.count(b"\n", 0, error.start)))
        refused = []
        for number, line in enumerate(data.split(b"\n")[:2], 1):
            for match in re.finditer(rb"coding[:=][ \t]*([A-Za-z0-9_.-]*)", line):
                name = match.group(1).decode("ascii")
                try:
                    utf8 = codecs.lookup(name).name == "utf-8"
                except LookupError:
                    utf8 = False
                if not utf8:
                    refused.append("line %d: a coding declaration of %r, which codecs.lookup does not take to utf-8"
                                   % (number, name))
        problems += refused[:1]
        cr = re.search(rb"\r(?!\n)", data)
        if cr is not None:
            problems.append("line %d: a CR that LF does not follow" % (1 + data.count(b"\n", 0, cr.start())))
        return ("", problems) if problems else (text, [])

    @classmethod
    def module_names_unbound(cls, namespace: dict, source: str) -> list:
        """The names, sorted, that are in namespace, less those that start
        and end with 2 underscores, which Python sets, and not in the names
        that module_names gives for source, or that are in those names and
        not in namespace."""
        made = {name for name in namespace if not (name.startswith("__") and name.endswith("__"))}
        return sorted(made ^ set(cls.module_names(source)))

    @staticmethod
    def shape_grid() -> list:
        """Fragments of a module, each with the problems that
        module_shape_problems must give for it, made from a grid that
        crosses each form that a rule of module_shape_problems refuses at a
        place that can vary with each such place where ast.parse, which
        module_shape_problems uses, lets it stand. A def stands at module
        level, on line 1, and as a member of a class, on line 2, and has 3
        positional-only, 3 positional, 1 var, 3 keyword-only and 1
        var-keyword parameter. A call, a lambda, a :=, a list, set or dict
        comprehension and a generator expression stand in the annotation
        of the first, second and last parameter of each kind of 3 and of
        each var parameter, in the return annotation, and in the bound of a
        type parameter or the default of a type parameter, a type parameter
        tuple or a parameter specification, as the first, second and last
        of 3 type parameters, each at depths 0 to 3, the number of
        subscripts that hold it. Each such row that puts a := there parses
        with ast.parse, but CPython 3.14.4 refuses to compile it, so it
        pins only that module_shape_problems refuses a := in an annotation
        or a type parameter. A call, an attribute,
        a list, a lambda and a := stand as the default of the first, second
        and last parameter of each kind of 3, which the grammar lets have a
        default, each at depths 0 to 3, the number of tuples that hold it.
        A :=, a lambda, a call of a function that ALLOWED_CALLS does not
        list, a call of a class and a subscript of a class stand in the
        value of an assignment at module level, on line 1, and in a class
        body, on line 2, alone, at depth 0, or as the first, second and
        last of 3 elements of each of the lists, 1 to 3 deep, that hold it.
        An import of a name that MODULE_IMPORTS does not list, and an alias,
        stand as the first, second and last of 3 names of an import and of
        a from import, and a star stands alone in a from import, which is
        the only place where the grammar lets it stand. In a class body of
        3 members, the other 2 each a def that CLASS_MEMBERS lists for the
        class, 12 forms stand as the first, second and last member: a def
        and an assignment of a name that CLASS_MEMBERS does not list, a def
        with a default that is not a constant or a name, an assignment of a
        listed name whose value calls a function that ALLOWED_CALLS does
        not list or subscripts a class, a pass, an annotated assignment, an
        async def, a chained assignment, an assignment to an attribute, a
        number and a text, which stands only as the second and last, since
        as the first it is the docstring. In 1 row a def under the name of
        a case that CLASS_MEMBERS lists for DistTests stands as the only
        member of DistBuilds. At module level, of 3 statements,
        the other 2 an allowed import and an allowed def, 17 forms stand as
        the first, second and last statement: a number, an import of a name
        that MODULE_IMPORTS does not list, an import alias, a star, a
        chained assignment, an assignment of a name that neither
        READER_VALUES nor NON_READER_VALUES lists, a value that calls a
        function that ALLOWED_CALLS does not list, a def whose name
        MODULE_DEFS does not list, a def with a default that is not a
        constant or a name, a class that is not NAME(unittest.TestCase), a
        class whose name CLASS_MEMBERS does not list, an if other than the
        main guard, a pass, an annotated assignment, an async def, a for
        and a text, which stands only as the second and last. A decorator
        execve, staticmethod, classmethod or a call of unittest.skip stands
        as the first, second and last of 3 decorators, the other 2 each
        staticmethod or classmethod, on a def at module level, on line 4,
        and on a member of a class, on line 5, the line of the def. In a
        class body of DistTests and of TraceReaderTests, a def under a
        name that CLASS_MEMBERS lists for the class stands with
        staticmethod twice, with classmethod twice, and with
        staticmethod(execve) or classmethod(execve), a call of 1 of them,
        and a class nested in the class body stands as the first, second
        and last of 3 members, the other 2 each a def that CLASS_MEMBERS
        lists for the class. The
        problems of each row are written here from the rules that the
        docstring of module_shape_problems states, by the line of the row
        and the reason that the rule gives, not taken from
        module_shape_problems."""
        holds_hidden = "an annotation or type parameter that holds a call, lambda, comprehension or :="
        not_constant = "a default that is not a constant or a name"
        holds_named = "a value that holds := or lambda"
        alias_or_star = "an import with an alias or a star"
        hidden = ('len()', '(lambda: 1)', '(EXEC_CALLS := 1)', '[x for x in "x"]', '{x for x in "x"}',
                  '{x: 1 for x in "x"}', '(x for x in "x")')
        refused_defaults = ('frozenset()', 'os.sep', '[]', '(lambda: 1)', '(EXEC_CALLS := 1)')
        kinds = (("positional-only", ("p0", "p1", "p2")), ("positional", ("a0", "a1", "a2")), ("var", ("*v",)),
                 ("keyword-only", ("k0", "k1", "k2")), ("var-keyword", ("**w",)))
        type_kinds = (("T%d: %s", "T%d"), ("T%d = %s", "T%d = int"), ("*T%d = %s", "T%d = int"),
                      ("**T%d = %s", "T%d = int"))
        heads = (("def git", 1, "\n    pass"),
                 ("class DistTests(DistBuilds, unittest.TestCase):\n    def real_path", 2, "\n        pass"))
        depths = range(4)
        rows = []

        def parameters(kind, place, annotation, default):
            parts = []
            for each_kind, names in kinds:
                for number, name in enumerate(names):
                    chosen = each_kind == kind and number == place
                    part = name + (": " + annotation if chosen and annotation else "")
                    if default and not name.startswith("*"):
                        part += " = " + (default if chosen else "None")
                    parts.append(part)
                if each_kind == "positional-only":
                    parts.append("/")
            return ", ".join(parts)

        for head, line, body in heads:
            for form in hidden:
                for depth in depths:
                    held = "list[" * depth + form + "]" * depth
                    expected = ["line %d: %s" % (line, holds_hidden)]
                    for kind, names in kinds:
                        for place in range(len(names)):
                            rows.append(("%s(%s):%s" % (head, parameters(kind, place, held, ""), body), expected))
                    rows.append(("%s() -> %s:%s" % (head, held, body), expected))
                    for chosen_form, other_form in type_kinds:
                        for place in range(3):
                            listed = [chosen_form % (number, held) if number == place else other_form % number
                                      for number in range(3)]
                            rows.append(("%s[%s]():%s" % (head, ", ".join(listed), body), expected))
            for form in refused_defaults:
                for depth in depths:
                    held = "(" * depth + form + ",)" * depth
                    for kind, names in kinds:
                        for place in range(len(names) if not names[0].startswith("*") else 0):
                            rows.append(("%s(%s):%s" % (head, parameters(kind, place, "", held), body),
                                         ["line %d: %s" % (line, not_constant)]))
        values = (('(EXEC_CALLS := 1)', [holds_named]), ('(lambda: 1)', [holds_named]),
                  ('frozenset()', ["a call of frozenset, which ALLOWED_CALLS does not list"]),
                  ('DistTests()', ["a call of DistTests, which ALLOWED_CALLS does not list",
                                   "a call or a subscript of the class DistTests"]),
                  ('DistTests[0]', ["a call or a subscript of the class DistTests"]))
        for head, line in (("KEEP = ", 1), ("class TraceReaderTests(unittest.TestCase):\n    CLONE = ", 2)):
            for form, reasons in values:
                expected = ["line %d: %s" % (line, reason) for reason in reasons]
                rows.append((head + form, expected))
                for depth in depths[1:]:
                    for place in range(3):
                        held = form
                        for _ in range(depth):
                            held = "[%s]" % ", ".join(held if number == place else "None" for number in range(3))
                        rows.append((head + held, expected))
        imports = (("import %s", ("os", "re", "hashlib"), "import %s, which MODULE_IMPORTS does not list"),
                   ("from pathlib import %s", ("Path", "Path", "Path"),
                    "from pathlib import %s, which MODULE_IMPORTS does not list"))
        for statement, names, unlisted in imports:
            for place in range(3):
                for name, why in (("execve", unlisted % "execve"), (names[place] + " as alias", alias_or_star)):
                    listed = [name if number == place else names[number] for number in range(3)]
                    rows.append((statement % ", ".join(listed), ["line 1: " + why]))
        rows.append(("from pathlib import *", ["line 1: " + alias_or_star]))
        unlisted_member = "a member execve of the class DistTests, which CLASS_MEMBERS does not list"
        other_member = "a statement in a class body that is not its docstring, a def or an assignment to 1 name"
        unlisted_call = "a call of frozenset, which ALLOWED_CALLS does not list"
        members = (("def execve(self): pass", unlisted_member, 0),
                   ("def stand_in(self, calls=[]): pass", not_constant, 0), ("execve = None", unlisted_member, 0),
                   ("stand_in = frozenset()", unlisted_call, 0),
                   ("stand_in = DistTests[0]", "a call or a subscript of the class DistTests", 0),
                   ("pass", other_member, 0), ("KEEP: int = 1", other_member, 0),
                   ("async def real_path(self): pass", other_member, 0), ("real_path = KEEP = None", other_member, 0),
                   ("os.SEEK_SET = None", other_member, 0), ("0", other_member, 0),
                   ('"""A second docstring."""', other_member, 1))
        for form, why, first in members:
            for place in range(first, 3):
                listed = ["def real_path(self): pass", "def last_cmp(self): pass"]
                listed.insert(place, form)
                rows.append(("class DistTests(DistBuilds, unittest.TestCase):\n"
                             + "\n".join("    " + each for each in listed),
                             ["line %d: %s" % (2 + place, why)]))
        rows.append(("class DistBuilds:\n    def test_good_build_without_dist(self): pass",
                     ["line 2: a member test_good_build_without_dist of the class DistBuilds, which CLASS_MEMBERS "
                      "does not list"]))
        other_kind = "a statement of kind %s, which no allowed shape takes"
        not_docstring = "an expression statement that is not the docstring of the module"
        statements = (("0", not_docstring, 0), ('"""A second docstring."""', not_docstring, 1),
                      ("import execve", "import execve, which MODULE_IMPORTS does not list", 0),
                      ("import os as alias", alias_or_star, 0), ("from pathlib import *", alias_or_star, 0),
                      ("KEEP = DIST = None", "an assignment that does not bind exactly 1 name", 0),
                      ("execve = None", "execve, which neither READER_VALUES nor NON_READER_VALUES lists", 0),
                      ("KEEP = frozenset()", unlisted_call, 0),
                      ("def execve(): pass", "a def execve, which MODULE_DEFS does not list", 0),
                      ("def git(calls=[]): pass", not_constant, 0),
                      ('class DistTests(dict): """A docstring."""', "a class that is not class "
                       "NAME(unittest.TestCase), class NAME(DistBuilds, unittest.TestCase) or class DistBuilds, "
                       "with no decorator, keyword or type parameter", 0),
                      ('class Execve(unittest.TestCase): """A docstring."""',
                       "a class Execve, which CLASS_MEMBERS does not list", 0),
                      ("if KEEP: pass", "an if statement other than the main guard", 0),
                      ("pass", other_kind % "Pass", 0), ("KEEP: int = 1", other_kind % "AnnAssign", 0),
                      ("async def git(): pass", other_kind % "AsyncFunctionDef", 0),
                      ('for x in "x": pass', other_kind % "For", 0))
        for form, why, first in statements:
            for place in range(first, 3):
                listed = ["import os", "def git(): pass"]
                listed.insert(place, form)
                rows.append(("\n".join(listed), ["line %d: %s" % (1 + place, why)]))
        for head, indent, name, line in (("", "", "git", 4),
                                         ("class DistTests(DistBuilds, unittest.TestCase):\n", "    ",
                                          "real_path", 5)):
            for form, others in (("execve", ["staticmethod", "classmethod"]), ("staticmethod", ["classmethod"] * 2),
                                 ("classmethod", ["staticmethod"] * 2),
                                 ('unittest.skip("unused")', ["staticmethod", "classmethod"])):
                for place in range(3):
                    listed = list(others)
                    listed.insert(place, form)
                    rows.append((head + "".join("%s@%s\n" % (indent, each) for each in listed)
                                 + "%sdef %s(): pass" % (indent, name),
                                 ["line %d: a def with a decorator that it may not have" % line]))
        for name, listed in (("DistTests(DistBuilds, unittest.TestCase)", ["real_path", "last_cmp"]),
                             ("TraceReaderTests(unittest.TestCase)", ["module_reading", "shape_grid"])):
            head = "class %s:\n" % name
            for allowed in ("staticmethod", "classmethod"):
                for decorators in ([allowed, allowed], [allowed + "(execve)"]):
                    rows.append((head + "".join("    @%s\n" % each for each in decorators)
                                 + "    def %s(): pass" % listed[0],
                                 ["line %d: a def with a decorator that it may not have" % (2 + len(decorators))]))
            for place in range(3):
                members = ["def %s(self): pass" % each for each in listed]
                members.insert(place, "class Inner:\n        EXEC_CALLS = frozenset()")
                rows.append((head + "\n".join("    " + each for each in members),
                             ["line %d: %s" % (2 + place, other_member)]))
        return rows

    @staticmethod
    def reading_grid() -> list:
        """Modules as bytes, each with the problems that module_reading must
        give for it, made from a grid that crosses each line-end form, LF,
        CRLF, CR, LF and CRLF in turn, and LF and CR in turn, with each
        form of line 1, a comment, a blank line, a line of spaces, a line
        of 1 form feed and a shebang, and with each declaration on line 2:
        none; each spelling that codecs.lookup takes to utf-8, from the keys
        and values of encodings.aliases.aliases and utf-8, each also with -
        in place of _, in upper case, and with both changes; 1 spelling of
        each other codec, of those names and of the modules of the encodings
        package, that codecs.lookup takes and io.TextIOWrapper takes as a
        text encoding, such as raw_unicode_escape, unicode_escape, utf-7 and
        utf-8-sig; a name that codecs.lookup refuses; and a declaration
        with no name. Further rows put each such declaration on line 1, and
        each declaration of another codec after a shebang and a comment,
        with each line-end form. Lines are counted by LF bytes, so that
        declaration stands on line 3 with LF, CRLF, and LF and CRLF in
        turn, where the rule does not count it and the row has no
        problem; on line 1 with CR, since the whole module is then line
        1, and on line 2 with LF and CR in turn, where the rule counts it,
        so each such row has a coding declaration problem as well as the
        CR problem. Rows put
        a form feed, \\x1c, \\x1d, \\x1e, \\x85, U+2028 or
        U+2029 on lines 1 and 2 before a declaration on line 2, a CR on
        line 3 that LF does not follow, or a byte on line 3 that is not
        UTF-8. A further grid crosses the spelling of a declaration, with
        each line-end form: the marker coding: or coding=; a space, a tab,
        a form feed or nothing after the marker; the name utf-8,
        raw_unicode_escape, a name that codecs.lookup refuses, utf-8.x or
        no name; the declaration in a comment, # coding: NAME, # -*-
        coding: NAME -*- or # vim: set fileencoding=NAME :, or in a text
        that is not a comment, KEEP = 'coding: NAME', each with the marker
        and the separator of the row; 1 declaration on line 1, 2 or
        3, or 2 on 1 line, utf-8 first and the other name second or the
        reverse, on line 1, 2 or 3; and 1 declaration on each of lines 1
        and 2, utf-8 first or second. Each line-end form other than LF,
        CRLF, and LF and CRLF in turn moves line 3 as above. After its
        first lines, each row holds a statement, a
        triple-quoted string that spans a line end and a comment that
        would hide a statement under raw_unicode_escape. The problems of
        each row are given by oracle, written here from the rule that the
        docstring of module_reading states, by a scan of the surrogate
        escapes of the bytes, of the text coding and of each CR byte, not
        taken from module_reading."""
        import codecs
        import encodings
        import encodings.aliases
        import io
        import pkgutil
        aliases = encodings.aliases.aliases
        modules = sorted(module.name for module in pkgutil.iter_modules(encodings.__path__))
        names = modules + sorted(set(aliases) | set(aliases.values()))
        spellings = set()
        for name in names + ["utf-8"]:
            spellings.update((name, name.replace("_", "-"), name.upper(), name.replace("_", "-").upper()))

        def codec(name):
            try:
                io.TextIOWrapper(io.BytesIO(), encoding=name)
                return codecs.lookup(name).name
            except LookupError:
                return None

        utf8_names = sorted(name for name in spellings if codec(name) == "utf-8")
        others = {}
        for name in names:
            if codec(name) not in (None, "utf-8"):
                others.setdefault(codec(name), name)
        other_names = sorted(others.values())
        unknown = "no-such-codec"
        if codec(unknown) is not None:
            raise AssertionError("%s is a codec" % unknown)

        def oracle(data):
            problems = []
            escaped = data.decode("utf-8", "surrogateescape")
            if escaped[:1] == "\ufeff":
                problems.append("line 1: a UTF-8 byte order mark")
            else:
                for place, char in enumerate(escaped):
                    if 0xdc80 <= ord(char) <= 0xdcff:
                        problems.append("line %d: a byte that is not strict UTF-8"
                                        % (1 + escaped[:place].count("\n")))
                        break
            first_lines, start = [], 0
            while len(first_lines) < 2 and start <= len(escaped):
                end = escaped.find("\n", start)
                end = len(escaped) if end < 0 else end
                first_lines.append(escaped[start:end])
                start = end + 1
            declared = []
            for number, line in enumerate(first_lines, 1):
                at = line.find("coding")
                while at >= 0:
                    if line[at + 6:at + 7] in (":", "="):
                        name = ""
                        for char in line[at + 7:].lstrip(" \t"):
                            if not (char.isascii() and (char.isalnum() or char in "_-.")):
                                break
                            name += char
                        if name not in utf8_names:
                            declared.append("line %d: a coding declaration of %r, which codecs.lookup does not take "
                                            "to utf-8" % (number, name))
                    at = line.find("coding", at + 1)
            if declared:
                problems.append(declared[0])
            for place, byte in enumerate(data):
                if byte == 13 and data[place + 1:place + 2] != b"\n":
                    problems.append("line %d: a CR that LF does not follow" % (1 + sum(1 for each in data[:place]
                                                                                        if each == 10)))
                    break
            return problems

        ends = (("\n",), ("\r\n",), ("\r",), ("\n", "\r\n"), ("\n", "\r"))
        firsts = ("# a comment", "", "    ", "\x0c", "#!/usr/bin/env python3")
        body = ["KEEP = 1", 'TEXT = """a', 'b"""', '# \\u000aEXEC_CALLS = {"execve"}']
        declarations = ["# coding: " + name for name in utf8_names + other_names + [unknown, ""]]
        rows = []

        def row(lines, end):
            data = "".join(line + end[number % len(end)] for number, line in enumerate(lines)).encode("utf-8")
            rows.append((data, oracle(data)))

        for end in ends:
            for first in firsts:
                for declaration in ["# a comment"] + declarations:
                    row([first, declaration] + body, end)
            for declaration in declarations:
                row([declaration, "# a comment"] + body, end)
            for name in other_names:
                row(["#!/usr/bin/env python3", "# a comment", "# coding: " + name] + body, end)
        for separator in ("\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
            lines = ["# a%sb" % separator, "KEEP = 1  # c%sd" % separator]
            row(["# a%sb" % separator, "# c%sd coding: raw_unicode_escape" % separator] + body, ("\n",))
            row(lines + ["KEEP = 2\rKEEP = 3"] + body, ("\n",))
            data = ("\n".join(lines) + "\nKEEP = b'").encode("utf-8") + b"\xff'\n" + "\n".join(body).encode("utf-8")
            rows.append((data, oracle(data)))
        markers = ("coding:", "coding=")
        separators = (" ", "\t", "\x0c", "")
        spelt = ("utf-8", "raw_unicode_escape", unknown, "utf-8.x", "")
        holders = (("# ", "", ""), ("# -*- ", "", " -*-"), ("# vim: set ", "fileen", " :"), ("KEEP = '", "", "'"))
        places = (([], ["# a comment"]), (["# a comment"], []), (["#!/usr/bin/env python3", "# a comment"], []))

        def holding(holder, spelling, held):
            head, prefix, tail = holder
            return head + " ".join(prefix + spelling + each for each in held) + tail

        for end in ends:
            for holder in holders:
                for marker in markers:
                    for separator in separators:
                        spelling = marker + separator
                        for name in spelt:
                            counts = [[name]] + ([["utf-8", name], [name, "utf-8"]] if name != "utf-8" else [])
                            for held in counts:
                                for before, after in places:
                                    row(before + [holding(holder, spelling, held)] + after + body, end)
                            if name != "utf-8":
                                row([holding(holder, spelling, ["utf-8"]), holding(holder, spelling, [name])] + body, end)
                                row([holding(holder, spelling, [name]), holding(holder, spelling, ["utf-8"])] + body, end)
        return rows

    def test_trace_reader_values_are_pinned(self):
        """Each pattern, text, set and table at module level that decides
        what the reader reads has its value of READER_VALUES, whole: a
        pattern its source and its flags, and a set or table each member,
        in order where it has an order, and each value its type. So any
        edit to 1 of them fails this test, among them each edit that makes
        the reader read a form that it now refuses, which no list of
        traces can hold in full, since such an edit may admit only a form
        that no trace holds. READER_VALUES also holds 2 names that no
        reader function loads: TRACED_CALLS, the calls that the test asks
        strace for, and TRACE_UNREAD, the text of an unread call that some
        tests write. Each name that the code of a reader function loads
        from its globals is a name of READER_VALUES, a reader function or
        a module of READER_MODULES, or, where the module does not bind it,
        a name of READER_BUILTINS, each of which is the builtin of that
        name by its type, its module and its name, and the reader
        functions read the builtins of Python; so a name planted in
        builtins that a reader function loads fails this test, while a
        builtin replaced by another of the same type, module and name
        passes it. These checks read the bytes of the module, which
        module_reading accepts only as plain UTF-8: they decode as strict
        UTF-8 with no byte order mark, neither line 1 nor line 2 holds a
        coding declaration other than 1 that names utf-8, and no CR stands
        outside CRLF, or this test fails with the line and the reason; the
        checks parse that UTF-8 text. Each statement at module level has 1 of the allowed
        shapes of module_shape_problems, by the syntax tree of that
        text, and any other statement fails this test with its line and
        why: so each name that an assignment at module level binds is in
        READER_VALUES, with its value, or in NON_READER_VALUES, each with
        the reason that it decides nothing, and no reader function loads a
        name of NON_READER_VALUES; each def, class and import at module
        level, and each def and assignment in a class body, has a name
        that MODULE_DEFS, CLASS_MEMBERS or MODULE_IMPORTS lists; no value
        calls or subscripts a class of the module; ALLOWED_CALLS holds
        exactly the functions that the values call; and an assignment to
        an attribute or a subscript, such as globals()["X"] = [], or a
        statement of another kind, such as a for, an import alias or a
        call of exec, fails this test. The names in the globals of the
        module, less those that start and end with 2 underscores, which
        Python sets, are those that its statements bind, so that a name
        that a statement makes there as a side effect at import fails this
        test; a name made elsewhere, such as in builtins, is held only as
        the names of READER_BUILTINS are. The names at module level that
        start with TRACE_ are those of READER_VALUES. Subtests hold that
        module_shape_problems gives its problems for each fragment of
        SHAPE_MUTANTS, a near miss of each allowed shape and a statement
        of each other kind, among them globals()["EXEC_CALLS"] =
        {"execve"}, and its problems for each module of READING_MUTANTS,
        whole, as bytes, a statement hidden behind a coding declaration of
        utf-7 or raw_unicode_escape among them, given the text of
        module_reading; that module_reading gives its problems for each
        row of reading_grid; that, for each module of READING_MUTANTS and
        of reading_grid that module_reading accepts, ast.parse of its text
        gives the syntax tree that compile gives for the bytes, which
        CPython's own tokenizer reads; that module_names_unbound gives EXEC_CALLS for each
        fragment of SIDE_EFFECT_NAMES once it has run, and its names for
        each row of UNBOUND_NAMES; and that module_value_calls and
        module_names give theirs for each row of VALUE_CALLS and
        BOUND_NAMES, and that module_shape_problems gives its problems for
        each of the 1941 rows of shape_grid. These rows and the checks of
        the module itself hold each rule of module_shape_problems,
        module_reading, module_value_calls, module_names and
        module_names_unbound: dropping it or, for a comparison or a set
        operation, inverting it fails this test, and so does putting the
        members of another class, or of all classes, in place of those of a
        class. The grid of shape_grid puts a call, a lambda, a :=, a list,
        set or dict comprehension and a generator expression in the
        annotation of the first, second and last of 3 positional-only,
        positional and keyword-only parameters and of a var and a
        var-keyword parameter, in a return annotation, and in the bound or
        default of the first, second and last of 3 type parameters, at
        depths 0 to 3; a call, an attribute, a list, a lambda and a := as
        the default of the first, second and last of 3 parameters of each
        of those 3 kinds, at depths 0 to 3; each such def at module level
        and in a class body; a :=, a lambda, a call that ALLOWED_CALLS does
        not list and a call and a subscript of a class in a value at module
        level and in a class body, alone or as the first, second or last of
        3 elements of lists 1 to 3 deep; and a name that MODULE_IMPORTS does
        not list and an alias as the first, second or last of 3 names of an
        import and of a from import, and a star; as the first, second or
        last of 3 members of a class body, a def and an assignment of a
        name that CLASS_MEMBERS does not list, a def with a default that is
        not a constant or a name, a value that calls a function that
        ALLOWED_CALLS does not list or subscripts a class, a pass, an
        annotated, chained or attribute assignment, an async def and a
        number, and a text as the second or last; as the only member of
        DistBuilds, a def under the name of a case of DistTests; as the
        first, second or
        last of 3 statements at module level, a number, an import that
        MODULE_IMPORTS does not list, an import alias, a star, a chained
        assignment, an assignment of a name that the value lists do not
        hold, a value that calls a function that ALLOWED_CALLS does not
        list, a def that MODULE_DEFS does not list, a def with a default
        that is not a constant or a name, a class that is not
        NAME(unittest.TestCase), a class that CLASS_MEMBERS does not list,
        an if other than the main guard, a pass, an annotated assignment,
        an async def and a for, and a text as the second or last; and
        execve, staticmethod, classmethod and a call of unittest.skip as
        the first, second or last of 3 decorators on a def at module level
        and on a member of a class; and in each of the classes DistTests
        and TraceReaderTests, a member
        def with staticmethod or classmethod twice or called with an
        argument, and a class nested in the class body as the first, second
        or last of 3 members. Each row that puts a := in an
        annotation or a type parameter parses with ast.parse, which
        module_shape_problems uses, but CPython 3.14.4 refuses to compile
        it, so it pins only that module_shape_problems refuses a := there.
        Narrowing a membership
        list, a loop over a collection or a walk of a tree in them to its
        first element or its top fails this test where it changes what they
        give for a row of these tables or of the grid, or for the module
        itself; no broader narrowing is claimed.
        A name added to ALLOWED_CALLS fails this test unless a value of
        the module also calls it; such a name added with such a call
        passes the subtests of ALLOWED_CALLS. The bodies of the functions
        are not checked this way, nor is what a call of ALLOWED_CALLS or an
        imported module does when it runs, so what they do to the reader
        is held only by test_trace_refuses_each_call_not_asked_for and the
        traces of the other tests. The code of each reader function loads
        the constants of READER_CONSTANTS and no other, in the order of the
        places of its source that load 1, which code_constants gives, each
        with its type: a text, a number, None, True or False, or a tuple or
        frozenset, which the compiler makes of a set of call names or of
        results written in that code, each pinned as those tables are, also
        where another place of the same function loads an equal constant.
        Each reader function has the defaults of READER_DEFAULTS and no
        other. The pin of the order of those constants rests on CPython
        3.14.4, the version that .python-version names and the only version
        that was run: on which values its compiler makes constants, and on
        the place, the line and column where it starts and ends, that it
        gives each instruction that loads 1, which the pin uses only to
        order the constants, so that an edit that moves a constant to
        another place and keeps that order is held only by the traces of
        the other tests, not by the pin; under -X no_debug_ranges, which
        drops the columns, the pin fails, and on another version
        READER_CONSTANTS may need to change. An edit that is meant changes
        these tables with it. The code of the reader
        functions is not pinned beyond these constants, these defaults and
        the names that it loads from its globals, so an edit to that code,
        such as 1 that applies a pattern with match in place of fullmatch,
        is held only by the traces of the other tests and the calls of
        test_trace_refuses_each_call_not_asked_for."""
        module = globals()
        with self.subTest("the names at module level that start with TRACE_"):
            self.assertEqual(sorted(name for name in module if name.startswith("TRACE_")),
                             sorted(name for name in self.READER_VALUES if name.startswith("TRACE_")))
        source, reading = self.module_reading(Path(__file__).read_bytes())
        with self.subTest("the bytes of the module are plain UTF-8, with no other coding and no CR outside CRLF"):
            self.assertEqual(reading, [])
        with self.subTest("the shape of each statement at module level"):
            self.assertEqual(self.module_shape_problems(source), [])
        with self.subTest("the names at module level, less those that Python sets, are those that its statements bind"):
            self.assertEqual(self.module_names_unbound(module, source), [])
        with self.subTest("the names of NON_READER_VALUES that a reader function loads"):
            loaded, codes = set(), [module[name].__code__ for name in self.READER_CONSTANTS]
            while codes:
                current = codes.pop()
                loaded.update(current.co_names)
                codes.extend(constant for constant in current.co_consts if hasattr(constant, "co_consts"))
            self.assertEqual(sorted(loaded & set(self.NON_READER_VALUES)), [])
        with self.subTest("the functions that the values at module level and in the class bodies call"):
            self.assertEqual(self.module_value_calls(source), sorted(self.ALLOWED_CALLS))
        with self.subTest("the names that the code of the reader functions loads from its globals"):
            import builtins
            import dis
            import types
            globals_loaded, codes = set(), [module[name].__code__ for name in self.READER_CONSTANTS]
            while codes:
                current = codes.pop()
                globals_loaded.update(instruction.argval for instruction in dis.get_instructions(current)
                                      if instruction.opname in ("LOAD_GLOBAL", "LOAD_NAME", "STORE_GLOBAL",
                                                                "DELETE_GLOBAL", "LOAD_FROM_DICT_OR_GLOBALS"))
                codes.extend(constant for constant in current.co_consts if hasattr(constant, "co_consts"))
            bound = sorted(name for name in globals_loaded if name in module)
            self.assertEqual([name for name in bound if name not in self.READER_VALUES
                              and name not in self.READER_CONSTANTS and name not in self.READER_MODULES], [])
            self.assertEqual(sorted(globals_loaded - set(module)), sorted(self.READER_BUILTINS))
            self.assertEqual([name for name in self.READER_CONSTANTS
                              if module[name].__builtins__ is not vars(builtins)], [])
            for name in self.READER_BUILTINS:
                value = vars(builtins).get(name)
                self.assertTrue(isinstance(value, (type, types.BuiltinFunctionType))
                                and value.__module__ == "builtins" and value.__qualname__ == name,
                                "%s is not the builtin of that name: %r" % (name, value))
            self.assertEqual([name for name in self.READER_MODULES
                              if not isinstance(module[name], types.ModuleType) or module[name].__name__ != name],
                             [])
        for fragment, problems in self.SHAPE_MUTANTS:
            with self.subTest("a statement outside the allowed shapes", fragment=fragment):
                self.assertEqual(self.module_shape_problems(fragment), problems)
        for fragment, problems in self.shape_grid():
            with self.subTest("a form refused at a place of the grid of shape_grid", fragment=fragment):
                self.assertEqual(self.module_shape_problems(fragment), problems)
        import ast
        for data, problems in self.READING_MUTANTS:
            with self.subTest("a statement hidden behind a coding declaration", data=data):
                text, reading = self.module_reading(data)
                self.assertEqual(reading + self.module_shape_problems(text), problems)
                if not reading:
                    self.assertEqual(ast.dump(ast.parse(text)),
                                     ast.dump(compile(data, "<row>", "exec", ast.PyCF_ONLY_AST)))
        for data, problems in self.reading_grid():
            with self.subTest("a module of the grid of reading_grid", data=data):
                text, reading = self.module_reading(data)
                self.assertEqual(reading, problems)
                if not reading:
                    self.assertEqual(ast.dump(ast.parse(text)),
                                     ast.dump(compile(data, "<row>", "exec", ast.PyCF_ONLY_AST)))
        for fragment, names in self.SIDE_EFFECT_NAMES:
            with self.subTest("a name made at module level as a side effect", fragment=fragment):
                namespace = {}
                exec(compile(fragment, "<fragment>", "exec"), namespace)
                self.assertEqual(self.module_names_unbound(namespace, fragment), names)
        for namespace, fragment, names in self.UNBOUND_NAMES:
            with self.subTest("the names that a namespace and a fragment differ in", fragment=fragment):
                self.assertEqual(self.module_names_unbound(namespace, fragment), names)
        for fragment, calls in self.VALUE_CALLS:
            with self.subTest("the functions that the values of a fragment call", fragment=fragment):
                self.assertEqual(self.module_value_calls(fragment), calls)
        for fragment, names in self.BOUND_NAMES:
            with self.subTest("the names that the statements of a fragment bind", fragment=fragment):
                self.assertEqual(self.module_names(fragment), names)
        for name, value in self.READER_VALUES.items():
            with self.subTest(name):
                self.assertEqual(self.typed(module.get(name)), self.typed(value))
        for name, constants in self.READER_CONSTANTS.items():
            with self.subTest("the constants of the code of %s" % name):
                self.assertEqual(self.typed(self.code_constants(module[name].__code__)), self.typed(constants))
        with self.subTest("the defaults of the reader functions"):
            defaults = {name: (module[name].__defaults__, module[name].__kwdefaults__) for name in self.READER_CONSTANTS}
            self.assertEqual(self.typed({name: value for name, value in defaults.items() if value != (None, None)}),
                             self.typed(self.READER_DEFAULTS))


if __name__ == "__main__":
    unittest.main()
