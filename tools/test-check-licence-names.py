#!/usr/bin/env python3
"""Tests for tools/check-licence-names.py, the licence-name gate.

Each case outside RepeatedText, TextRules and Startup, below, builds a throwaway git repository
(git init and git add; no commit and no identity are needed, since the gate reads the index and the
work tree) in the folder that the sentence below on GIT_CEILING_DIRECTORIES states. The repository
holds the gate's 3 files: a copy of the gate and of this test from this test's own folder, and an
allowlist with 1 row, README.md, 1, keep, CC BY-SA 4.0, for README.md, whose 1 matching line holds
that marker; and a copy of tools/licence_text.py, the normalizer that the gate loads from its own
folder for layer 2. Wherever a case runs the gate, it runs as a separate process, python3 -I, directly and
with --root, but in the case of the list of controls of their own, below, that runs it without --root,
and in the launcher cases that follow the stand-in cases, below. The gate, git and the probe process of
the 10 cases below that call the gate's file reader each run in the working folder that the sentence
below on GIT_CEILING_DIRECTORIES states and get an environment built from fixed values alone, so no
variable of the caller's environment, such as XDG_CONFIG_HOME, HOME or a
variable whose name starts with GIT_, is passed on to them: PATH, as the rule of PATH below says;
HOME, an empty folder in the temporary folder; the git
configuration of the machine and of the user left out (GIT_CONFIG_NOSYSTEM=1 and
GIT_CONFIG_GLOBAL set to the null device); git's messages in the C locale (LC_ALL=C); and the
search for a repository stopped at the folder that the sentence below on GIT_CEILING_DIRECTORIES states. git init
takes no template (--template=), so no hook, exclude file or description of a template reaches
the repository. The caller's environment is read for 3 things only. The tests build settings
from 2 of them: where git is, whose folder the rule of PATH below uses, and where Python's tempfile makes
the temporary folder; the list of fixed values above gives the folder of HOME. The third
is the locale (LANG, LANGUAGE and each variable whose name starts with LC_), which python3 -I does
not ignore. The suite, run as a script, replaces it: unless it already runs so, it starts itself
again as python3 -I with an -X option for the mode and with each variable in the list of the locale above replaced,
in the locale and the mode that the third case of TextRules, below, requires of the suite once it has started
itself again. So this process writes every file name of a case in the encoding that the first case of
Startup, below, requires, whatever the caller's locale. The folder in which a
case builds a repository, the temporary
folder or, in 2 cases, a folder named case inside it, is the value of GIT_CEILING_DIRECTORIES and
the working folder of each process that the case starts with an environment built from the one
of that repository; the git that the gate starts works in the root folder that the gate opened.
43 other processes get no environment built from Repo.env. The one that the case for a git found through a
relative PATH entry starts works in a folder named relative inside the temporary folder and gets
PATH alone, set as the case below that loads the test file in a python3 -I process says. The 2 that the
case for the locale starts each run the suite to run only the first 2 cases of Startup, below,
each in a temporary folder of its own:
1, run as python3 -I -X utf8=0, gets LC_ALL=C alone, under which, on Linux, Python writes file
names in ASCII; the other gets LANG=C.UTF-8 alone, a UTF-8 locale that is not the C locale. The
case requires each to exit 0, which each does only when the suite starts itself again. The 40 that
the third case of TextRules starts each run the suite as a script, in the folder and under the locale
that the description of the third case of TextRules, below, names, and get an environment of 1
variable alone, the locale. Run as a script, the
suite exits 5 with 1 last line of its own on standard error when it runs no test, as the third case of
TextRules requires of 1 of its 40 runs, with the status and the line written out in the case. Each
stand-in git of each case below that gives the gate a stand-in git, and each probe process, records the
environment that it gets, and the case requires it to equal the values of the list of fixed values above
exactly.

The rule of PATH, for each process that the suite starts and for the process that the suite
becomes when it starts itself again: the environment that Repo builds, Repo.env, holds PATH, the
folder of the git found on the caller's PATH, made an absolute path, and each dict made from
Repo.env with no PATH key keeps it, so the git that a case runs, the probe process and the gate,
run directly or through a launcher, get it unless a case gives the gate another; the git that the
gate starts gets the gate's PATH. Each dict made from Repo.env with a PATH key puts another folder
in its place: the stand-in folder, fake-git in the temporary folder, for the gate and the stand-in git
of each stand-in case, below; and the folder no-commands in the temporary folder, an empty folder, for
the gate of the 2 cases in which git cannot run. The description of the stand-in cases, below, says
what the stand-in folder holds. The process of the case for a git found through a relative PATH
entry gets the PATH that the case below that loads the test file in a python3 -I process states.
Each run of the suite that the case for the locale or the third case of TextRules starts gets an
environment with no PATH key, and so no PATH; the 2 runs of the case for the locale, above, and the
description of the third case of TextRules, below, give its variables. The suite's own restart,
os.execve with FIXED_ENVIRONMENT, keeps the PATH of the process that starts itself again, if it
has one.

Every refusal case that runs the gate, but the case that pins the rule of the helper below, first
runs it on the unchanged repository, a control that must exit 0 and print exactly the summary
line, or for a case of --list exactly the list; the helper that checks a refusal fails the case
when no run of the gate passed earlier in that case on the repository as it was built, the same
index and the same bytes in each tracked file. It then
makes the change that it tests, to the repository, to the PATH that the gate is given or, through
a launcher, to the gate's process; a change can take more than 1 step, such as tracking a file
and then deleting it from the work tree, or tracking 2 files. It then requires exit 1; problem
lines that match, 1 for 1, the cause and any consequence the case names, each consequence with
the reason it follows, each matched as a part of its line, with no problem line left over, and
compared whole where a cause is also the start of the line of another cause or a line must show
no text of a file; and on standard output exactly 1 summary line whose problem count is the
number of problem lines, or for --list only path:count lines and then 1 total line. Each subtest
makes its change to the unchanged repository, since it undoes or overwrites the change of the
subtest before it. So each case fails when the gate does not refuse
the change, when it names another cause or an extra problem, and when it refuses the unchanged
repository. Every run of the gate must also write nothing outside printable ASCII, so a control
byte that reaches the output unescaped, in any field, fails the case. 1 case requires the gate to
escape a tracked path that holds an escape byte, a backslash, DEL and characters outside ASCII in
the problem lines for a file deleted from the work tree, a tracked symbolic link, a parent that is
a file, an unmerged entry, a line that holds the markers of 2 rows, and a stale row. 1 case pins
the rule of the helper that checks a refusal: the helper must fail when no run of the gate passed
before it, when the only run that passed was on a changed index, and when the only run that
passed was on changed bytes of a tracked file, and must check the refusal after a run that passed
on the repository as it was built.

The controls of their own: the unchanged repository reports 1 line in 1 file and 0 problems;
--list prints README.md:1 and the total, and does not parse the allowlist; with a second matching
line in README.md and a row of count 2, the gate reports 2 lines in 1 file and 0 problems, and
--list prints README.md:2 and a total of 2 lines in 1 file; with no matching line outside the
named exceptions and an allowlist with no row, the gate reports 0 lines in 0 files and 0
problems, and --list prints a total of 0 lines in 0 files; a line ends only at a
line feed, so carriage returns, other control bytes, binary and non-UTF-8 bytes stay in their
line, in files of a binary kind, which layer 2 skips; near misses of the 3 terms that neither
layer reads as a term match nothing; an untracked file is not read; an executable
tracked file is read like any other; a marker that does not both start with ^ and end with $ is
literal text, so a marker that a regular expression would read in another way claims the line
that holds it, while a marker that does is a whole-line marker (below); a row of each of the 3
owners, unit-2, unit-3 and keep, is accepted; an unknown option exits 2;
run without --root, the gate checks the repository that holds it, both with and without --list;
--list passes with an allowlist that is not UTF-8; git settings in the caller's environment that
would ignore README.md or point git at another repository change no result; GIT_DIR,
GIT_INDEX_FILE and GIT_COMMON_DIR in the gate's own environment, which would point git at another
repository or index, change no result; and git init leaves .git with no hook, exclude file or
description, which only a template gives, even when GIT_TEMPLATE_DIR names a template that a
git init without --template= copies. 1 case loads the test file in a python3 -I process whose
PATH is a relative folder that holds git, and requires the git that it finds to be an absolute
path. 3 cases, in Startup, run no gate: 1 requires this process to write file names in UTF-8; 1
requires it to run in the locale and the mode that the third case of TextRules, below, requires
of the suite once it has started itself again; and 1, the case for the locale above, runs the first
2 cases of Startup in the suite started under each of its 2 locales and requires them to pass.

13 cases, in LayerTwo, cover layer 2. 1 tracks main's licence heading with its letters written as
a decimal, a hexadecimal and a named character reference, which holds no term as layer 1 reads it,
requires the gate to refuse it as an unclaimed line, and then to pass once a whole-line row claims
its raw bytes. 1 requires each of a long s, 2 spaces, a tab, fullwidth letters, a soft hyphen, a
zero width space, 4 terms written with references, and 3 terms with the combining grapheme joiner,
a Hangul filler or a variation selector inside them to make a line a matching line, which the
gate refuses unclaimed. 1 requires a file that is not UTF-8 to be passed when it is of 1 of the 5
binary kinds and refused with exit 2 and a problem line that names its path and the reason
otherwise, with and without --list, and a file of a binary kind that is UTF-8 to be read. 1
requires each of 6 references that do not decode to be refused with exit 2, naming the path, the
line and the reason, in a file of each of the 5 markup kinds, and to be passed as text in a file
of another kind. 1 requires the gate to exit 2, naming the module, when tools/licence_text.py is
missing beside it. 1 requires the "Not covered" paragraph of the gate's docstring to name each
residual of LAYER_TWO_RESIDUALS, and 1 requires that paragraph to be GATE_NOT_COVERED word for
word. 1 requires the "Not covered" paragraph of SQUASH_TEXT, the merged record of #299, to be
SQUASH_NOT_COVERED word for word. 1 requires a decimal or hexadecimal reference of 5000 digits
to be refused with exit 2,
naming the path, the line and the reason, or passed, as LONG_REFERENCES says for a file of a
markup kind and for another kind, and an A written with 4300 digits to pass. 1 runs no gate: it
requires the check of tools/licence_text.py before the parse to raise TextError, too long to
decode, for an A written with 5002 digits, and, with that check set aside, read_page() to raise the
same for it in a text node, an attribute value and a CDATA section. 1 runs no gate: with that check
set aside, it requires read_page() to raise the same for a page that ends in that reference with
text after it and no closing tag, which the parser decodes only when it is closed. 1 runs no gate:
it requires read_page() to give a reading of its own for the value of each attribute of
READ_ATTRIBUTES. 1 requires every problem line of layer 2 to show no text of the file that it could not
decode.

4 cases cover whole-line markers. 1 control requires a marker with ^ at its start and $ at its end
to claim a line that is exactly the text between them, and a marker with only a ^ at its start or
only a $ at its end to be literal text that claims the line holding it. 1 refusal requires a
whole-line marker to claim no line that holds its text with other text before it, with other text
after it, or with a carriage return at its end; each leaves the line unclaimed and the row stale.
1 pin requires WHOLE_LINE_EXEMPT to be empty, as the allowlist's header exempts no row. 1 refusal
reads the repository's own allowlist and work tree for every row, whatever its owner, but those
that WHOLE_LINE_EXEMPT names by path and marker, the rows that the allowlist's header exempts from
the whole-line form, of which there are none: it requires the row's marker to start with ^ and end
with $, as the header states of every row, tracks the lines that the row claims at its path with
that row, requires the gate to pass, and then requires it to refuse each of those lines with text
added before it and, apart, after it, each leaving the line unclaimed and the row stale.

10 cases call the gate's file reader in a separate python3 -I process that loads the gate by file
path: 1 reads a regular file as a control; 6 replace os.lstat or os.fdopen in that process alone
to reach an open descriptor that is not a regular file, a symbolic link that appears after the
lstat check, a symbolic link to a folder outside the work tree, a file and a FIFO, each in place
of a parent after the lstat check, and a read error, once with the system's text and once with a
text of whitespace, characters outside printable ASCII, a backslash and more than 300 characters;
1 replaces os.open to move a folder at depth 1, a folder at depth 2, the folder at depth 1 that
holds it, a file, and a folder at depth 1 whose name holds an escape byte, a backslash, DEL and
characters outside ASCII out of the work tree, each just after the gate opens it, and then
replaces os.fdopen to make each of those moves while the gate reads the file; 1 makes the same
moves just after the gate opens each entry and then puts in the place of the moved entry a new
entry of the same kind, and then a symbolic link to the moved entry; and 1 removes os.O_NOFOLLOW,
once with README.md and once with a path that holds those characters. The process opens the root
with the gate's own opener; in the case that removes os.O_NOFOLLOW that opener refuses, and the
process then opens the root with os.open, so the reader's own refusal is reached too. The
replacements of os.lstat, os.fdopen and os.open reach what a race or a failing disk could cause.
The problem line of that last text is compared whole: the text must come out as 1 line, cut to 300
characters and then escaped. A parent link
sits at depth 1 and at depth 2, and each parent case runs once with os.O_DIRECTORY and once with
it removed, as on a system without it, so the gate must open each parent without following a
link, and must refuse a parent that is not a folder when it opens it and, without
os.O_DIRECTORY, when it checks the folder that it opened. A parent link must be refused with the
error that opening a link without following it gives, NotADirectoryError with os.O_DIRECTORY and
ELOOP without it, while a real folder at the same depth, read the same way, gives its file's
bytes. 9 cases give the
gate a stand-in git, a Python script alone on its PATH: 1 exits 3 with a message like that text;
1 lists the repository's 4 files and paths that are not plain relative, 1 of them leading out of
the work tree, to the gate and to --list; 1 lists the repository's 4 files and, before it exits,
replaces the root with a symbolic link to a copy whose allowlist holds a malformed row and
records its working folder, to the gate and to --list; 1 lists the repository's 4 files and
records the folder that it starts in, after a launcher has replaced the root in the same way, to
the gate and to --list; 1 lists the repository's 4 files, an entry whose mode and an entry whose
stage each hold an escape byte, a backslash and a byte outside ASCII, to the gate and to --list;
and 4 list 3 entries that cannot be read, 1 with no tab, 1 with 2 fields before its tab and 1
with 4, to the gate and to --list, 2 beside the repository's 4 files and 2 alone. The problem
line of the first, compared whole, must show the message the
same way. 1 case runs the gate through a python3 -I launcher that first removes os.O_NOFOLLOW, to
the gate and to --list. 4 cases run the gate through another python3 -I launcher that changes the gate's
process alone, each to the gate and to --list: 1 replaces the root after the gate opens it and
before git starts, in the stand-in case above; 1 moves a folder at depth 1, the folder at depth 1
above a folder at depth 2 and a file out of the work tree, each just after the gate opens it and
again while the gate reads the file; 1 removes os.O_DIRECTORY, with a file and then a FIFO as the
root; and 1 makes the change into the root folder fail before git starts, as on a root folder of
mode 0600 that the gate can open and git cannot enter.
A case for a file that the runner can still read after chmod 000, as root can, is
skipped and says so.

3 cases, in RepeatedText, build no repository and run no gate; they read texts from the work tree
and the texts for review that the caller names. Each row of BLOCKS names a block by its opening and
closing words, and each row of PARAGRAPHS names a whole paragraph by the words that start it; those
opening words must occur once in each text that states the row. 1 case requires each block and
paragraph to be word for word the same in the tracked texts that its row names: the gate's
docstring, the test docstring and .github/squash/299.txt. 1 requires the description, from its third
line, and the squash message, which state every row, to match those texts. 1 requires the squash
message to equal .github/squash/299.txt byte for byte, and its failure names the length of each and
the first byte that differs. Each run of whitespace counts as 1 space, and the backticks of the
description are dropped. The texts for review are the files that the caller names at the start of
the command line that runs the suite, both or neither: --description PATH, such as PR-BODY.md, and
--squash PATH, such as SQUASH-MSG, each also as --description=PATH or --squash=PATH. Each option is
matched whole and exactly, so a longer name, a prefix, another letter case or a single hyphen is not
it. The first argument that is neither option nor the path after one ends the options, and it and
every argument after it go to unittest unchanged and in order: an option after --, after a test name
or a unittest option, or in the place of the value of a unittest option, as after -k, is not taken,
and --, when it comes first, is passed on. A path is kept and shown as given, never normalized, and
a relative one is read from the folder in which the suite was started; the suite passes every
argument on, in order, and keeps its working folder when it starts itself again. 1 option alone, an
option with no path after it, an option given twice, in either form or in both, an empty path, and a
path that starts with a hyphen given after the option rather than as --option=PATH each exit 2
before any case runs, with 1 line that names the option and the usage. When the caller names
neither, each of the 2 cases that read a text for review skips it, saying that the caller named no
text for review and naming the option, and reads no file to decide so: nothing in the tree says
whose texts a file at the root is, since whoever writes the tree can also write any squash file,
symbolic link or index entry that a test could read. So a run in CI, which holds no text for review,
and a run in a review export of another change, whose reviewer names no text of this change, skip
them. When the caller names both, both are compared, whatever their first line says, with no skip of
any kind. A named path fails, naming the option, the path and what was found, when it is absent, as
a dangling symbolic link is, when it is not a regular file once opened, such as a folder, a FIFO,
which is opened without waiting, or a character device, and when it cannot be read, with the type of
the error; in the case that compares words, a named text also fails when it is not UTF-8. A case
that reads a tracked text that is not there ends in an error. 3 cases, in TextRules, run no gate and
no git. Each run of the first writes its texts in a temporary folder that is no repository and names
PR-BODY.md and SQUASH-MSG there as the texts for review, unless its row says otherwise. It requires
a row of PARAGRAPHS to name this paragraph, and it runs those 3 cases on texts and rows of its own,
with other line breaks in each text, backticks in PR-BODY.md and opening words in its first line.
Each must pass on those texts as written, also with 2 form feeds in the first line of PR-BODY.md,
since a line of the description ends only at a line feed, with the block's opening words in a
second line of PR-BODY.md that is not empty, since the description starts at its third line, and
with them in a third line of PR-BODY.md after a second line that is not empty, since the
description starts there whether or not an empty line comes before it. With the block as the
only row, each must also keep the rule on a grid of 103 texts of PR-BODY.md: the 64 shapes of its
first 3 lines, each line empty, a title with the block's opening words, the block on 1 line or
other words with a form feed, each followed by the block in a fourth line; texts of 0, 1, 2 and 3
line feeds in all, with the block in each line in turn and every other line empty or of other
words; and 20 texts, 2 for each of the 10 line ends that str.splitlines has besides the line feed,
found by testing it, with other words that hold that line end in the first line, followed by the
block, an empty line and the block, or in the second line, before the block's opening words and
followed by the block. The test requires those 10 to be the carriage return, the carriage return
then line feed, the vertical tab, the form feed, U+001C to U+001E, U+0085, U+2028 and U+2029. The
outcome of each is worked out from the rule alone, by counting line feeds: the
description is all after the second line feed, also when the first line is empty, and empty when
there are fewer than 2, and the case that compares a text passes exactly when the description
holds the block whole and its opening words once. No 2 texts of the grid are the same, and the case
requires it. A case
that compares a text must fail when a word of a block, a word inside a paragraph or the last word of
a paragraph differs in it, when a text for
review lacks a block, also when, with the block as the only row, PR-BODY.md has the block in its
second line and 1 line feed or in its only line and no line feed, since then the description is
empty, when opening words occur twice or do not start their paragraph, when the texts
of another change are named and, for the tracked texts, when 2 rows have the same name; and each
case must end in an error when a tracked text that it reads is not there. With no text named, each
case that reads a text for review must skip it and say why with no text at the root, with the texts
as written there, and with damaged texts there, also when the first line of SQUASH-MSG ends with
(#288) beside a .github/squash/288.txt equal to it, beside a symbolic link of that name to it or
below a symbolic link at .github/squash to a folder that holds such a file, or ends with a number of
301 digits, and also when no tracked squash message is there. With this change's texts named and the
squash message filed as .github/squash/299.txt, the byte comparison alone must fail, naming the
first byte that differs, when the first line of SQUASH-MSG ends with (#2990), with (#29), or with
(#298) beside a .github/squash/298.txt equal to it, when SQUASH-MSG ends its lines with CRLF and
when its first line is empty; both comparisons must fail when a word of a block or of a paragraph
differs in SQUASH-MSG. The byte comparison must fail, naming the first byte that differs, when
SQUASH-MSG has the length of the squash message and its first, second, a middle or its last byte
differs, when it lacks the last byte or has 1 byte more, and when the 2 differ only in bytes that
are not UTF-8. A named path must fail, with its message and shown as given, when it is absent, when
both are, when it is a folder, a symbolic link to a character device, a dangling symbolic link or
below a file, when the paths hold ./, a doubled slash and a slash after a file, and when the
description is not UTF-8, and a named symbolic link to SQUASH-MSG must be read through it. The
second calls the parser of the options directly and requires the exact texts and unittest arguments
that it returns, or its exact line: both options in each form and in the 2 forms mixed; the options
after --, after a test name, after -v and in the place of the value of -k, each left to unittest; an
unknown option close to 1 of the 2, first: a longer name, also in the --option=PATH form, a prefix,
another letter case and a single hyphen, each alone and followed by both options, and each left to
unittest with no text named; paths that start with a hyphen in the --option=PATH form; paths with
./, a doubled slash and a trailing slash, kept as given; unittest arguments with values, in order;
and each refusal above, also of an option followed by the other and of each option given twice in
each ordered pair of its 2 forms. The third runs the suite as a script, under LANG=C.UTF-8, in a
temporary folder that holds 3 copies of the tracked squash message and a FIFO. Each refusal above,
also of each option given twice in each ordered pair of its 2 forms, must exit 2 with its 1 line.
With both options and then -v, -b, -f, --locals, -k twice with a value, -- and a method of TextRules
that is no test, which a run loads only when it is named and which writes 1 line of JSON, the suite,
once it has started itself again, must give unittest exactly those arguments, in order, name the
texts as given, keep the working folder and run under LC_ALL=C alone in UTF-8 mode. The options
after -- must reach unittest with no text named; after a test name, after -v and in the place of the
value of -k, they must reach unittest, which exits 2 with its own usage, as must each of those
unknown options first, alone and followed by both options. Both options, naming those copies by
relative paths, also with a path that starts with a hyphen in the --option=PATH form, must exit 0
with OK and no skip. A slash after the named squash message and a named FIFO must each exit 1 with 2
failures that name it as given, the FIFO within 60 seconds. With 1 byte added to the copy that
--squash names, the run must exit 1 with 1 failure that names it. Each row that this change adds or
changes fails on the code of main before this change but for these controls, which pass there by
design: the texts as written, also with the block's opening words in a second line of PR-BODY.md
that is not empty or in a third line after a second line that is not empty, 78 of the 103 texts of
the grid, all but the 7 of the 83 texts of line shapes and line feeds whose outcome changes because
the form feed in their first line makes the code of main start the description at their second line
and the 18 of the 20 texts of line ends other than the 2 of the carriage return then line feed, the
test of the 10 line ends, the test that no 2 texts of the grid are the same, and as
this change's
texts with the squash message filed as
.github/squash/299.txt, a word of a block or of a paragraph changed in that SQUASH-MSG, the texts of
another change named, PR-BODY.md with the block in its second line and 1 line feed or in its only
line and no line feed, a named symbolic link to SQUASH-MSG, and each run of the script in which the
options after a test name, after -v or in the place of the value of -k, or an unknown option close
to 1 of the 2, reach unittest, which main gives every argument. The code of main has no parser of
the options and no TextRules.report_arguments, so there each row of the second case ends in a
NameError, and the run of the script with the options after -- writes no line of JSON.

Run as a script, the suite exits 0 when every case passes or skips, 1 when a case fails or ends in
an error, 5 when it runs no test, after unittest's report, with 1 last line of its own on standard
error, and 2 when it or unittest refuses an argument before any case runs.
"""

from __future__ import annotations

import ast
import errno
import importlib.util
import json
import locale
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
# Where git is, found once on the caller's PATH: with the temporary folder that tempfile picks, the
# only value from which the tests build a setting; the locale, the only other value of the caller's
# environment that is read, the suite run as a script replaces with LC_ALL=C in UTF-8 mode (see the end
# of this file). Which process gets its folder as its PATH, and which gets another PATH or none, the
# rule of PATH in the docstring above says.
FOUND_GIT = shutil.which("git")
# Made absolute, since a relative entry of the caller's PATH would be read again from the working folder
# of each process, which is the temporary folder.
FOUND_GIT = FOUND_GIT and os.path.abspath(FOUND_GIT)
GATE = HERE / "check-licence-names.py"
NORMALIZER = HERE / "licence_text.py"
SELF = HERE / "test-check-licence-names.py"
ALLOWLIST = "tools/licence-names-allowlist.tsv"
NAMED_EXCEPTIONS = ("tools/check-licence-names.py", ALLOWLIST, "tools/test-check-licence-names.py")
ROW = "README.md\t1\tkeep\tCC BY-SA 4.0"
HEADER = "# path\tcount\towner\tmarker\n"
README = b"# Example\n\nLicence: CC BY-SA 4.0\n"
PREFIX = "check-licence-names: "
SUMMARY = re.compile(r"check-licence-names: checked: \d+ lines in \d+ files; (\d+) problem\(s\)\n")
CONTROL_OUT = PREFIX + "checked: 1 lines in 1 files; 0 problem(s)\n"
BAD_COUNT = "is not canonical ASCII decimal: digits 0 to 9 only, from 1, with no sign, space or leading zero"
TERM = b"CC BY-SA 4.0"
# Each byte run here ends a line for some reader (str.splitlines, a vertical-tab split and others),
# but not for the gate, which splits at a line feed only.
SEPARATORS = (b"\x0b", b"\x0c", b"\x1c", b"\x1d", b"\x1e", b"\x85", "\u2028".encode(), "\u2029".encode())
# An error's text and git's message of whitespace (tab, carriage return, line feed, vertical tab,
# 0x1c, U+00A0, U+2028), an escape byte, non-ASCII letters, a backslash and more than 300 characters.
ODD_TAIL = "\t\x1b[31m\r\n  d\xe9j\xe0 \\ vu\x0b\x1c\xa0\N{LINE SEPARATOR}" + "\xe9" * 400
ODD_SHOWN = "\\x1b[31m d\\xe9j\\xe0 \\\\ vu "
ODD_RAW_LENGTH = 16
# What a stand-in git lists: the 4 files of the repository, as git ls-files --stage -z would, then
# an entry with no tab, an entry with 2 fields before its tab and an entry with 4.
LISTING = b"".join(b"100644 " + b"0" * 40 + b" 0\t" + path.encode("ascii") + b"\0"
                   for path in ("README.md", *NAMED_EXCEPTIONS))
BAD_ENTRIES = (b"100644 n\x1bo 0\0" + b"100644 bad\tmi\x1bss.md\0"
               + b"100644 " + b"0" * 40 + b" 0 more\tsur\x1bplus.md\0")
BAD_ENTRY_PROBLEMS = (PREFIX + "git ls-files gave an entry that cannot be read: 100644 n\\x1bo 0",
                      PREFIX + "git ls-files gave an entry that cannot be read: 100644 bad\\x09mi\\x1bss.md",
                      PREFIX + "git ls-files gave an entry that cannot be read: 100644 " + "0" * 40
                      + " 0 more\\x09sur\\x1bplus.md")
NOT_PLAIN = " the tracked path is not a regular file in the work tree, since it is not a plain relative path"
# A part of a path with an escape byte, a backslash, DEL (0x7f), a Latin-1 letter, a character of the BMP
# and 1 above it, and that part as the gate shows it.
ODD_PART = "a\x1bb\\c\x7f\xe9\N{LINE SEPARATOR}\U0001f600"
ODD_PART_SHOWN = "a\\x1bb\\\\c\\x7f\\xe9\\u2028\\U0001f600"
# The rows of the repository's own allowlist, of any owner, that its header exempts from the whole-line form,
# each by its path and marker: none, since the header states that each claimed line can be named whole.
WHOLE_LINE_EXEMPT = ()
# The text that the case for every row adds before, and apart, after a claimed line.
ADDED = b"Text added on the line."


def holds_marker(line: bytes, marker: str) -> bool:
    """Whether line holds marker as the gate's docstring states: for a marker that starts with ^ and ends
    with $, when line is exactly the text between them; for any other marker, when its text is part of line."""
    if marker.startswith("^") and marker.endswith("$"):
        return line == marker[1:-1].encode("utf-8")
    return marker.encode("utf-8") in line


def as_shown(text: str) -> str:
    """text with ODD_PART written as the gate shows it; every other part of a case's paths is printable ASCII."""
    return text.replace(ODD_PART, ODD_PART_SHOWN)


def escaped(text: str) -> str:
    """text as the gate's docstring says that a field is shown, for a path that the temporary folder
    fixes, whose characters the case cannot write out; the fixed escapes are written out in full."""
    out = []
    for char in text:
        code = ord(char)
        if char == "\\":
            out.append("\\\\")
        elif " " <= char <= "~":
            out.append(char)
        else:
            out.append(f"\\x{code:02x}" if code < 0x100 else f"\\u{code:04x}" if code < 0x10000 else f"\\U{code:08x}")
    return "".join(out)


PROBE = """
import errno, importlib.util, json, os, sys
ODD_ERROR = """ + repr(ODD_TAIL) + """
from pathlib import Path
environment = dict(os.environ)
gate_path, mode, root, name, decoy = sys.argv[1:6]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("gate", gate_path)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
real_lstat, real_fdopen = os.lstat, os.fdopen
if mode in ("descriptor", "swap"):
    os.lstat = lambda path, *args, **kwargs: real_lstat(decoy)
if mode in ("parent", "parent-bare"):
    # Each part before the last passes the lstat check as the folder decoy does.
    last = name.rsplit("/", 1)[-1]
    os.lstat = lambda path, *args, **kwargs: real_lstat(path, *args, **kwargs) if path == last else real_lstat(decoy)
if mode == "parent-bare" and hasattr(os, "O_DIRECTORY"):
    del os.O_DIRECTORY
if mode in ("read-error", "odd-error"):
    text = os.strerror(errno.EIO) if mode == "read-error" else ODD_ERROR
    class Failing:
        def __init__(self, handle):
            self.handle = handle
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            self.handle.close()
        def fileno(self):
            return self.handle.fileno()
        def read(self, *args):
            raise OSError(errno.EIO, text)
    os.fdopen = lambda *args, **kwargs: Failing(real_fdopen(*args, **kwargs))
if mode == "no-nofollow":
    del os.O_NOFOLLOW
if mode in ("move", "replace", "relink", "move-read"):
    # Just after the gate opens the entry decoy, inside a folder, or with move-read when the gate
    # starts to read the file, the entry moves to the folder away beside the root, and the file that
    # the gate reads gets bytes that name a term. Then, with replace, a new entry of the same kind
    # takes the name of decoy, and with relink, a symbolic link to the moved entry does.
    real_open, moved = os.open, []
    def move():
        moved.append(decoy)
        away = Path(root).parent / "away" / os.path.basename(decoy)
        os.rename(decoy, away)
        with open(away / os.path.relpath(os.path.join(root, name), decoy), "r+b") as moved_file:
            moved_file.write(b"OUTSIDE BYTES CC BY-SA 4.0\\n")
        if mode == "replace" and away.is_dir():
            os.mkdir(decoy)
        elif mode == "replace":
            Path(decoy).write_bytes(b"inside\\n")
        elif mode == "relink":
            os.symlink(away, decoy)
    def opening(path, *args, **kwargs):
        fd = real_open(path, *args, **kwargs)
        if (mode != "move-read" and not moved and kwargs.get("dir_fd") is not None
                and path == os.path.basename(decoy)):
            move()
        return fd
    os.open = opening
if mode == "move-read":
    # The move happens inside the read, after every open and before the bytes come back, so only a
    # check made after the read can see it.
    class Moving:
        def __init__(self, handle):
            self.handle = handle
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            self.handle.close()
        def fileno(self):
            return self.handle.fileno()
        def read(self, *args):
            if not moved:
                move()
            return self.handle.read(*args)
    os.fdopen = lambda *args, **kwargs: Moving(real_fdopen(*args, **kwargs))
problems = []
descriptor = gate.open_root(Path(root), problems)
if descriptor is None:
    # As a caller that did not use the gate's opener would, so the reader's own refusal is reached too.
    descriptor = os.open(root, os.O_RDONLY)
data = gate.read_file(descriptor, name, problems)
os.close(descriptor)
print(json.dumps({"data": None if data is None else data.decode("latin-1"), "problems": problems,
                  "environment": environment}))
"""
# Runs the gate, named by its first argument, after it removes os.O_NOFOLLOW, as on a system without it.
WITHOUT_NOFOLLOW = ("import os, runpy, sys\ndel os.O_NOFOLLOW\nsys.argv = sys.argv[1:]\n"
                    "runpy.run_path(sys.argv[0], run_name='__main__')\n")
NO_NOFOLLOW = "this system has no O_NOFOLLOW, so no path can be opened without following a symbolic link"
# Runs the gate, named by its fifth argument, after it changes the gate's process alone as its first
# argument, the mode, says; the second is the root, and the third and fourth are read by the mode.
LAUNCHER = """
import errno, os, runpy, subprocess, sys
from pathlib import Path
mode, root, name, other = sys.argv[1:5]
sys.argv = sys.argv[5:]
if mode == "swap-root":
    # Just before git starts, the root folder moves to the folder name, and a symbolic link to the
    # folder other takes its place, so a git started at the root's path would work in other.
    real_run = subprocess.run
    def run(*args, **kwargs):
        os.rename(root, name)
        os.symlink(other, root)
        return real_run(*args, **kwargs)
    subprocess.run = run
if mode in ("move", "move-read"):
    # Just after the gate opens other, a folder or file of the root, or with move-read when the gate
    # starts to read the tracked file name, other moves to the folder away beside the root, and the
    # tracked file name that it is or holds gets bytes that name a term.
    real_open, real_fdopen, moved, reading = os.open, os.fdopen, [], []
    def move():
        moved.append(other)
        away = Path(root).parent / "away" / os.path.basename(other)
        os.rename(os.path.join(root, other), away)
        with open(away / os.path.relpath(name, other), "r+b") as moved_file:
            moved_file.write(b"OUTSIDE BYTES CC BY-SA 4.0\\n")
    def opening(path, *args, **kwargs):
        fd = real_open(path, *args, **kwargs)
        if not moved and kwargs.get("dir_fd") is not None:
            if mode == "move" and path == os.path.basename(other):
                move()
            elif mode == "move-read" and path == os.path.basename(name):
                reading.append(fd)
        return fd
    os.open = opening
if mode == "move-read":
    class Moving:
        def __init__(self, handle):
            self.handle = handle
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            self.handle.close()
        def fileno(self):
            return self.handle.fileno()
        def read(self, *args):
            if not moved:
                move()
            return self.handle.read(*args)
    def fdopening(fd, *args, **kwargs):
        handle = real_fdopen(fd, *args, **kwargs)
        return Moving(handle) if fd in reading and not moved else handle
    os.fdopen = fdopening
if mode == "no-directory" and hasattr(os, "O_DIRECTORY"):
    del os.O_DIRECTORY
if mode == "no-entry":
    # As on a root folder that the gate can open and not enter, such as one of mode 0600.
    def fchdir(fd):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES))
    os.fchdir = fchdir
runpy.run_path(sys.argv[0], run_name="__main__")
"""
CANNOT_ENTER = (PREFIX + "cannot run git ls-files, since the change into the root folder that the gate opened failed "
                "before git started, so no tracked file can be listed: SubprocessError")


class Repo:
    """A throwaway git repository of 4 files: the gate's 3 files, the allowlist among them, and README.md."""

    def __init__(self, base: Path):
        self.base = base
        self.root = base / "repo"
        (self.root / "tools").mkdir(parents=True)
        shutil.copyfile(GATE, self.root / "tools" / "check-licence-names.py")
        shutil.copyfile(SELF, self.root / "tools" / "test-check-licence-names.py")
        shutil.copyfile(NORMALIZER, self.root / "tools" / "licence_text.py")
        self.write(ALLOWLIST, (HEADER + ROW + "\n").encode("utf-8"))
        self.write("README.md", README)
        if FOUND_GIT is None:
            raise AssertionError("no git is on the caller's PATH")
        home = base / "home"
        home.mkdir()
        # Built from fixed values alone, so no variable of the caller's environment, such as
        # XDG_CONFIG_HOME, whose git/ignore git would read, HOME, GIT_DIR or GIT_CONFIG_COUNT,
        # reaches git, the gate or the probe.
        self.env = {
            "PATH": str(Path(FOUND_GIT).parent),
            "HOME": str(home),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CEILING_DIRECTORIES": str(base),
            "LC_ALL": "C",
        }
        self.git("init", "-q", "--template=")
        self.git("add", "-A")

    def write(self, rel: str, data: bytes) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def git(self, *args: str, stdin: bytes = b"") -> str:
        done = subprocess.run(["git", "-C", str(self.root), *args], input=stdin, capture_output=True,
                              env=self.env, cwd=self.base, timeout=60)
        if done.returncode != 0:
            raise AssertionError(f"git {' '.join(args)} failed: {done.stderr.decode('utf-8', 'replace')}")
        return done.stdout.decode("utf-8", "replace")

    def set_rows(self, *rows: str) -> None:
        self.write(ALLOWLIST, (HEADER + "".join(row + "\n" for row in rows)).encode("utf-8"))
        self.git("add", ALLOWLIST)

    def add_row(self, row: str) -> None:
        self.set_rows(ROW, row)

    def track(self, rel: str, data: bytes) -> None:
        self.write(rel, data)
        self.git("add", "--", rel)

    def state(self) -> tuple:
        """The index as git ls-files --stage lists it and the bytes of each tracked file, or None for
        a tracked path that is not a regular file in the work tree."""
        listing = self.git("ls-files", "--stage", "-z")
        contents = []
        for entry in listing.split("\0"):
            path = self.root / entry.partition("\t")[2]
            contents.append(path.read_bytes() if entry and path.is_file() and not path.is_symlink() else None)
        return listing, tuple(contents)

    def track_executable(self, rel: str, data: bytes) -> None:
        """Track rel as an executable file, and fail unless git lists it with mode 100755."""
        self.write(rel, data)
        (self.root / rel).chmod(0o755)
        self.git("add", "--", rel)
        listed = self.git("ls-files", "--stage", "--", rel)
        if not listed.startswith("100755 "):
            raise AssertionError(f"git does not track {rel} as executable: {listed!r}")

    def gate(self, *args: str, env: dict | None = None, default_root: bool = False, without_nofollow: bool = False,
             launch: tuple = ()):
        # With default_root, the copy of the gate in the repository runs without --root.
        command = ([str(self.root / "tools" / "check-licence-names.py")] if default_root
                   else [str(GATE), "--root", str(self.root)])
        if without_nofollow:
            command = ["-c", WITHOUT_NOFOLLOW, *command]
        if launch:
            # The mode, the root and the 2 values that the mode reads, then the gate.
            command = ["-c", LAUNCHER, *launch, *command]
        done = subprocess.run([sys.executable, "-I", *command, *args], capture_output=True, env=env or self.env,
                              cwd=self.base, stdin=subprocess.DEVNULL, timeout=120)
        return (done.returncode, done.stdout.decode("utf-8", "replace"),
                done.stderr.decode("utf-8", "replace"))


class GateCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Repo(Path(self.tmp.name))
        self.stand_in = None
        # Whether a run of the gate has passed in this case on the repository as Repo built it.
        self.built, self.passed_on_built = self.repo.state(), False

    def built_environment(self, path: str) -> dict:
        """The environment that each process of the case must get, with path as its PATH. It is
        written out here apart from Repo, so a change to the environment that Repo builds fails."""
        return {"PATH": path, "HOME": str(self.repo.base / "home"), "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1", "GIT_CEILING_DIRECTORIES": str(self.repo.base), "LC_ALL": "C"}

    def run_gate(self, *args: str, env: dict | None = None, default_root: bool = False, without_nofollow: bool = False,
                 launch: tuple = ()):
        code, out, err = self.repo.gate(*args, env=env, default_root=default_root, without_nofollow=without_nofollow,
                                        launch=launch)
        shown = [char for char in out + err if char != "\n" and not " " <= char <= "~"]
        self.assertEqual(shown, [], f"the output holds characters outside printable ASCII:\n{out}{err}")
        if env is not None and env is self.stand_in:
            record = self.repo.base / "git-environment.json"
            self.assertTrue(record.exists(), "the gate did not run the stand-in git")
            given = json.loads(record.read_text(encoding="utf-8"))
            record.unlink()
            self.assertEqual(given, self.built_environment(str(self.repo.base / "fake-git")),
                             "the stand-in git got another environment")
        return code, out, err

    def passes(self, out_text: str = CONTROL_OUT, *args: str, env: dict | None = None, default_root: bool = False,
               launch: tuple = ()):
        code, out, err = self.run_gate(*args, env=env, default_root=default_root, launch=launch)
        self.assertEqual((code, err), (0, ""), f"the gate must pass:\n{out}{err}")
        self.assertEqual(out, out_text)
        if not self.passed_on_built and self.repo.root.is_dir() and self.repo.state() == self.built:
            self.passed_on_built = True

    def control(self):
        self.passes()

    def refused(self, cause: str, *args: str, env: dict | None = None, also: tuple = (), out_text: str = "",
                without_nofollow: bool = False, launch: tuple = ()):
        """Exit 1 and problem lines that are exactly cause and also, each matched as a substring once."""
        self.assertTrue(self.passed_on_built, "the case refuses a change before any run of the gate passed on "
                        "the unchanged repository")
        code, out, err = self.run_gate(*args, env=env, without_nofollow=without_nofollow, launch=launch)
        self.assertEqual(code, 1, f"the gate must refuse this change:\n{out}{err}")
        lines = err.splitlines()
        self.assertTrue(all(line.startswith(PREFIX) for line in lines), f"a line is not a problem line:\n{err}")
        wanted, left = [cause, *also], list(lines)
        for text in wanted:
            match = next((line for line in left if text in line), None)
            self.assertIsNotNone(match, f"no problem line names {text!r}:\n{err}")
            left.remove(match)
        self.assertEqual(left, [], f"problem lines that the case does not name:\n{err}")
        if "--list" in args:
            *listed, total = out.splitlines()
            self.assertRegex(total, r"^total: \d+ lines in \d+ files$")
            self.assertTrue(all(re.fullmatch(r".+:\d+", line) for line in listed), out)
        else:
            summary = SUMMARY.fullmatch(out)
            self.assertIsNotNone(summary, f"standard output is not exactly 1 summary line:\n{out}")
            self.assertEqual(int(summary.group(1)), len(lines), out)
        if out_text:
            self.assertEqual(out, out_text)
        return err

    def fake_git(self, stdout: bytes, stderr: bytes, code: int, then: str = "") -> dict:
        """The gate's environment with a stand-in git alone on PATH: a script that records the
        environment it gets, writes stdout and stderr, runs the Python lines then and exits with code,
        whatever its arguments."""
        folder = self.repo.base / "fake-git"
        folder.mkdir()
        script = folder / "git"
        record = self.repo.base / "git-environment.json"
        script.write_text(f"#!{sys.executable} -I\nimport json, os, sys\n"
                          f"with open({str(record)!r}, 'w', encoding='utf-8') as out:\n"
                          "    json.dump(dict(os.environ), out)\n"
                          f"sys.stdout.buffer.write({stdout!r})\n"
                          f"sys.stderr.buffer.write({stderr!r})\n{then}sys.exit({code})\n", encoding="utf-8")
        script.chmod(0o755)
        self.stand_in = dict(self.repo.env, PATH=str(folder))
        return self.stand_in

    def probe(self, mode: str, name: str, decoy: str):
        done = subprocess.run([sys.executable, "-I", "-c", PROBE, str(GATE), mode, str(self.repo.root), name,
                               str(self.repo.root / decoy)], capture_output=True, stdin=subprocess.DEVNULL,
                              env=self.repo.env, cwd=self.repo.base, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        result = json.loads(done.stdout)
        self.assertEqual(result.pop("environment"), self.built_environment(str(Path(FOUND_GIT).parent)),
                         "the probe process got another environment")
        return result


class Controls(GateCase):
    def test_unchanged_repository_passes(self):
        self.control()

    def test_list_prints_each_file_and_the_total(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")

    def test_list_does_not_parse_the_allowlist(self):
        self.repo.set_rows("README.md\t5\tkeep\tCC BY-SA 4.0", "README.md\t0\tkeep")
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")

    def test_list_passes_with_an_allowlist_that_is_not_utf8(self):
        self.repo.write(ALLOWLIST, (HEADER + ROW + "\n# \xff\n").encode("latin-1"))
        self.repo.git("add", ALLOWLIST)
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")

    def test_a_file_with_2_matching_lines_counts_each(self):
        # The line total and the file total differ here, so the summary, the count of the file and the
        # total line are each pinned to what they count.
        self.repo.track("README.md", README + b"Licence: CC BY-SA 4.0\n")
        self.repo.set_rows("README.md\t2\tkeep\tCC BY-SA 4.0")
        self.passes(PREFIX + "checked: 2 lines in 1 files; 0 problem(s)\n")
        self.passes("README.md:2\ntotal: 2 lines in 1 files\n", "--list")

    def test_no_matching_line_and_no_row_passes(self):
        # No tracked line outside the named exceptions names a licence term and the allowlist has no
        # row; its comment holds the matching line that a named exception must hold. Nothing is found
        # and nothing is claimed, so the gate passes.
        self.repo.track("README.md", b"# Example\n")
        self.repo.write(ALLOWLIST, (HEADER + "# a row claims lines such as CC BY-SA 4.0\n").encode("utf-8"))
        self.repo.git("add", ALLOWLIST)
        self.passes(PREFIX + "checked: 0 lines in 0 files; 0 problem(s)\n")
        self.passes("total: 0 lines in 0 files\n", "--list")

    def test_default_root_is_the_repository_that_holds_the_gate(self):
        # The copy of the gate in the repository runs with no --root, alone and with --list, so its default
        # root must be the repository of its own file.
        self.passes(default_root=True)
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list", default_root=True)

    def test_marker_is_literal_text(self):
        # As a regular expression, [CC] BY-SA would need a C before " BY-SA", which this line does not hold.
        self.repo.track("bracket.md", b"Licence: [CC] BY-SA\n")
        self.repo.add_row("bracket.md\t1\tkeep\t[CC] BY-SA")
        self.passes(PREFIX + "checked: 2 lines in 2 files; 0 problem(s)\n")

    def test_whole_line_marker_claims_a_line_that_is_exactly_its_text(self):
        # ^ and $ around a text claim the line that is exactly that text; a ^ only at the start or a $ only at
        # the end is literal text, so each of those 2 markers claims the line that holds it.
        self.repo.track("whole.md", b"CC BY-SA 4.0\n^CC BY-SA 4.0 here\nthere CC BY-SA 4.0$\n")
        self.repo.set_rows(ROW, "whole.md\t1\tkeep\t^CC BY-SA 4.0$", "whole.md\t1\tkeep\t^CC BY-SA 4.0 here",
                           "whole.md\t1\tkeep\tthere CC BY-SA 4.0$")
        self.passes(PREFIX + "checked: 4 lines in 2 files; 0 problem(s)\n")

    def test_each_owner_is_accepted(self):
        for owner in ("unit-2", "unit-3", "keep"):
            with self.subTest(owner=owner):
                self.repo.set_rows(f"README.md\t1\t{owner}\tCC BY-SA 4.0")
                self.control()

    def test_git_found_through_a_relative_path_entry(self):
        # This test, loaded in a process whose PATH is a relative folder that holds git, must make the
        # git that it finds an absolute path, which each process of a case can run from its own folder.
        place = self.repo.base / "relative"
        (place / "bin").mkdir(parents=True)
        os.symlink(FOUND_GIT, place / "bin" / "git")
        loader = ("import importlib.util, sys\nsys.dont_write_bytecode = True\n"
                  "spec = importlib.util.spec_from_file_location('suite', sys.argv[1])\n"
                  "suite = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(suite)\n"
                  "print(suite.FOUND_GIT)\n")
        done = subprocess.run([sys.executable, "-I", "-c", loader, str(SELF)], capture_output=True, cwd=place,
                              env={"PATH": "bin"}, stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        found = done.stdout.decode("utf-8", "replace").strip()
        self.assertTrue(os.path.isabs(found), found)
        self.assertEqual(os.path.realpath(found), os.path.realpath(FOUND_GIT))

    def test_git_location_settings_of_the_gate_change_no_result(self):
        # Each setting points git at an index or repository whose listing differs from the root's: a copy
        # of the index and of .git taken while extra.md, whose line no row claims, was tracked, and a
        # folder that is not a repository. If git used it, the gate would report extra.md or fail.
        self.repo.track("extra.md", b"CC BY-SA 4.0\n")
        shutil.copyfile(self.repo.root / ".git" / "index", self.repo.base / "other-index")
        shutil.copytree(self.repo.root / ".git", self.repo.base / "other-git")
        self.repo.git("rm", "-q", "-f", "--", "extra.md")
        self.control()
        settings = {"GIT_INDEX_FILE": str(self.repo.base / "other-index"), "GIT_DIR": str(self.repo.base / "other-git"),
                    "GIT_COMMON_DIR": str(self.repo.base / "home")}
        for name, value in settings.items():
            with self.subTest(setting=name):
                env = dict(self.repo.env, **{name: value})
                self.passes(env=env)
                self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list", env=env)

    def test_carriage_returns_alone_do_not_end_a_line(self):
        self.repo.track("notes.txt", b"CC BY-SA 4.0\rBY-SA again\rCC BY-SA 4.0\r")
        self.repo.add_row("notes.txt\t1\tkeep\tCC BY-SA 4.0")
        self.passes(PREFIX + "checked: 2 lines in 2 files; 0 problem(s)\n")

    def test_other_control_binary_and_non_utf8_bytes_do_not_end_a_line(self):
        # Files of a binary kind, which layer 1 reads and layer 2 skips, since they are not UTF-8.
        self.repo.track("ctl.png", b"plain\n" + b"".join(sep + TERM for sep in SEPARATORS) + b"\n")
        self.repo.track("bin.png", b"\x00\xff\xfe\n\x00" + TERM + b"\x00\xff\n\x00\n")
        self.repo.set_rows(ROW, "ctl.png\t1\tkeep\tCC BY-SA 4.0", "bin.png\t1\tkeep\tCC BY-SA 4.0")
        self.passes(PREFIX + "checked: 3 lines in 3 files; 0 problem(s)\n")

    def test_near_misses_of_the_terms_match_nothing(self):
        # A long s, 2 spaces and a tab, which layer 2 reads as a term, are in LAYER_TWO_TERMS.
        near = ("BY SA", "BY_SA", "BYSA", "BY-S A", "BY\u2010SA", "Share Alike", "Share-Alike", "CreativeCommons",
                "Creative Common", "Apache-2.0", "MIT")
        self.repo.track("near.txt", "".join(text + "\n" for text in near).encode("utf-8"))
        self.control()

    def test_untracked_file_is_not_read(self):
        self.repo.write("untracked.md", b"ShareAlike\n")
        self.control()

    def test_executable_file_is_read(self):
        self.repo.track_executable("tool.sh", b"#!/bin/sh\n# CC BY-SA 4.0\n")
        self.repo.add_row("tool.sh\t1\tkeep\tCC BY-SA 4.0")
        self.passes(PREFIX + "checked: 2 lines in 2 files; 0 problem(s)\n")
        self.passes("README.md:1\ntool.sh:1\ntotal: 2 lines in 2 files\n", "--list")

    def test_unknown_option_exits_2(self):
        code, out, err = self.run_gate("--bogus")
        self.assertEqual((code, out), (2, ""), err)
        self.assertIn("unrecognized arguments: --bogus", err)

    def test_read_file_returns_a_regular_file(self):
        self.assertEqual(self.probe("plain", "README.md", "README.md"),
                         {"data": README.decode("latin-1"), "problems": []})

    def test_root_replaced_while_git_lists(self):
        # The stand-in git runs after the gate opens the root and after git has started in it. It moves
        # the root folder aside, puts a link in its place to a copy whose README.md holds a line that no
        # row claims and whose allowlist holds a malformed row, and records its working folder. A gate
        # that opened the root, or the allowlist, again by its path would read that copy and report the
        # line or the row. Git is already in its working folder when it moves the root, so this case
        # cannot tell where git started; test_root_replaced_before_git_starts does.
        self.control()
        replacement, held = self.repo.base / "replacement", self.repo.base / "held"
        shutil.copytree(self.repo.root, replacement, ignore=shutil.ignore_patterns(".git"))
        (replacement / "README.md").write_bytes(README + b"ShareAlike\n")
        (replacement / ALLOWLIST).write_bytes((HEADER + ROW + "\nREADME.md\t1\tunit-9\tShareAlike\n").encode("utf-8"))
        record = self.repo.base / "git-folder.txt"
        swap = (f"import os\nos.rename({str(self.repo.root)!r}, {str(held)!r})\n"
                f"os.symlink({str(replacement)!r}, {str(self.repo.root)!r})\n"
                f"open({str(record)!r}, 'w', encoding='utf-8').write(os.getcwd())\n")
        env = self.fake_git(LISTING, b"", 0, then=swap)
        for args, out_text in (((), CONTROL_OUT), (("--list",), "README.md:1\ntotal: 1 lines in 1 files\n")):
            with self.subTest(args=args):
                try:
                    self.passes(out_text, *args, env=env)
                    self.assertEqual(Path(record.read_text(encoding="utf-8")).resolve(), held.resolve(),
                                     "git did not work in the root folder that the gate opened")
                finally:
                    # Undo the swap, so the next subtest meets the unchanged repository.
                    record.unlink(missing_ok=True)
                    if self.repo.root.is_symlink():
                        self.repo.root.unlink()
                        held.rename(self.repo.root)

    def test_root_replaced_before_git_starts(self):
        # After the gate opens the root and before git starts, the launcher moves the root folder aside
        # and puts a link in its place to a copy, without .git, whose README.md holds a line that no row
        # claims and whose allowlist holds a malformed row. The stand-in git records the folder that it
        # starts in, which a gate that started git at the root's path would make that copy.
        self.control()
        replacement, held = self.repo.base / "replacement", self.repo.base / "held"
        shutil.copytree(self.repo.root, replacement, ignore=shutil.ignore_patterns(".git"))
        (replacement / "README.md").write_bytes(README + b"ShareAlike\n")
        (replacement / ALLOWLIST).write_bytes((HEADER + ROW + "\nREADME.md\t1\tunit-9\tShareAlike\n").encode("utf-8"))
        record = self.repo.base / "git-folder.txt"
        env = self.fake_git(LISTING, b"", 0, then=f"open({str(record)!r}, 'w', encoding='utf-8').write(os.getcwd())\n")
        launch = ("swap-root", str(self.repo.root), str(held), str(replacement))
        for args, out_text in (((), CONTROL_OUT), (("--list",), "README.md:1\ntotal: 1 lines in 1 files\n")):
            with self.subTest(args=args):
                try:
                    self.passes(out_text, *args, env=env, launch=launch)
                    self.assertEqual(Path(record.read_text(encoding="utf-8")).resolve(), held.resolve(),
                                     "git did not start in the root folder that the gate opened")
                finally:
                    # Undo the swap, so the next subtest meets the unchanged repository.
                    record.unlink(missing_ok=True)
                    if self.repo.root.is_symlink():
                        self.repo.root.unlink()
                        held.rename(self.repo.root)

    def test_git_settings_of_the_caller_change_no_result(self):
        # If any of these reached git, git add -A would leave README.md out, through the excludes file
        # under XDG_CONFIG_HOME or HOME or the core.excludesFile of GIT_CONFIG_COUNT, or git would look
        # for the repository at GIT_DIR, so the repository built under them would not pass.
        caller = self.repo.base / "caller"
        for folder in (caller / "git", caller / ".config" / "git"):
            folder.mkdir(parents=True)
            (folder / "ignore").write_bytes(b"*.md\n")
        (caller / "exclude").write_bytes(b"*.md\n")
        settings = {"XDG_CONFIG_HOME": str(caller), "HOME": str(caller), "GIT_DIR": str(caller / "none"),
                    "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.excludesFile",
                    "GIT_CONFIG_VALUE_0": str(caller / "exclude")}
        with mock.patch.dict(os.environ, settings):
            self.repo = Repo(self.repo.base / "case")
            self.control()
            self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")

    def test_git_init_takes_no_template(self):
        # A template gives .git its hooks, its info/exclude, which git add reads, and its description.
        made = sorted(entry.name for entry in (self.repo.root / ".git").iterdir())
        self.assertEqual([name for name in made if name in ("branches", "description", "hooks", "info")], [], made)
        # A populated template that git init copies when it is not given --template=, so the result
        # does not depend on the template that the installed git has.
        template = self.repo.base / "template"
        (template / "hooks").mkdir(parents=True)
        (template / "info").mkdir()
        (template / "description").write_bytes(b"from the template\n")
        (template / "info" / "exclude").write_bytes(b"*.md\n")

        class Templated(Repo):
            def git(self, *args: str, stdin: bytes = b"") -> str:
                self.env = dict(self.env, GIT_TEMPLATE_DIR=str(template))
                return super().git(*args, stdin=stdin)

        copied = self.repo.base / "copied"
        copied.mkdir()
        done = subprocess.run(["git", "-C", str(copied), "init", "-q"], capture_output=True, cwd=self.repo.base,
                              env=dict(self.repo.env, GIT_TEMPLATE_DIR=str(template)), timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((copied / ".git" / "description").read_bytes(), b"from the template\n")
        templated = Templated(self.repo.base / "case")
        made = sorted(entry.name for entry in (templated.root / ".git").iterdir())
        self.assertEqual([name for name in made if name in ("branches", "description", "hooks", "info")], [], made)


class Refusals(GateCase):
    def test_unclaimed_line_in_another_file(self):
        self.control()
        self.repo.track("other.md", b"CC BY-SA 4.0\n")
        self.refused("other.md:1: names a licence term and no allowlist row claims it")

    def test_each_term_in_another_letter_case(self):
        self.control()
        for number, term in enumerate((b"by-sa", b"SHAREALIKE", b"creative COMMONS"), 1):
            with self.subTest(term=term):
                name = f"case{number}.md"
                self.repo.track(name, b"plain\n" + term + b"\n")
                try:
                    self.refused(f"{name}:2: names a licence term and no allowlist row claims it")
                finally:
                    self.repo.git("rm", "-q", "-f", name)
                self.control()

    def test_term_inside_other_letters_or_digits(self):
        # The search is for a substring, so a term with a letter or digit on each side still matches.
        self.control()
        for number, term in enumerate((b"xBY-SAx", b"9ShareAlike9", b"aCreative Commonsz"), 1):
            with self.subTest(term=term):
                name = f"inside{number}.md"
                self.repo.track(name, b"plain\n" + term + b"\n")
                try:
                    self.refused(f"{name}:2: names a licence term and no allowlist row claims it")
                finally:
                    self.repo.git("rm", "-q", "-f", name)
                self.control()

    def test_unclaimed_line_in_an_executable_file(self):
        self.control()
        self.repo.track_executable("tool.sh", b"#!/bin/sh\n# CC BY-SA 4.0\n")
        self.refused("tool.sh:2: names a licence term and no allowlist row claims it",
                     out_text=PREFIX + "checked: 2 lines in 2 files; 1 problem(s)\n")

    def test_line_ends_only_at_a_line_feed(self):
        self.control()
        # Files of a binary kind, which layer 1 reads and layer 2 skips, since they are not UTF-8.
        self.repo.track("ctl.png", b"plain\n" + b"".join(sep + TERM for sep in SEPARATORS) + b"\nplain\n")
        self.repo.track("bin.png", b"\x00\xff\xfe\n\x00" + TERM + b"\x00\xff\n\x00\n")
        self.refused("ctl.png:2: names a licence term and no allowlist row claims it",
                     also=("bin.png:2: names a licence term and no allowlist row claims it",),
                     out_text=PREFIX + "checked: 3 lines in 3 files; 2 problem(s)\n")

    def test_line_matching_no_marker_of_its_file(self):
        self.control()
        self.repo.track("README.md", README + b"ShareAlike\n")
        self.refused("README.md:4: names a licence term and no allowlist row claims it",
                     out_text=PREFIX + "checked: 2 lines in 1 files; 1 problem(s)\n")

    def test_marker_is_matched_with_its_letter_case(self):
        self.control()
        # A line that no row claims leaves its row, of count 1, claiming 0 lines, so the row is stale too.
        with self.subTest(case="marker in lower case, line in upper case"):
            self.repo.set_rows("README.md\t1\tkeep\tcc by-sa 4.0")
            try:
                self.refused("README.md:3: names a licence term and no allowlist row claims it",
                             also=("allowlist row 2 (keep, marker 'cc by-sa 4.0') is stale: it claims 0 line(s), "
                                   "the allowlist says 1",))
            finally:
                self.repo.set_rows(ROW)
            self.control()
        with self.subTest(case="marker in upper case, line in lower case"):
            self.repo.track("README.md", b"# Example\n\nLicence: cc by-sa 4.0\n")
            self.refused("README.md:3: names a licence term and no allowlist row claims it",
                         also=("allowlist row 2 (keep, marker 'CC BY-SA 4.0') is stale: it claims 0 line(s), "
                               "the allowlist says 1",))
            self.repo.track("README.md", README)
            self.control()

    def test_marker_is_not_a_pattern(self):
        # As a regular expression, the dot of 4.0 would match the x of 4x0 and claim the line.
        self.control()
        self.repo.track("dotted.md", b"Licence: CC BY-SA 4x0\n")
        self.repo.add_row("dotted.md\t1\tkeep\tCC BY-SA 4.0")
        self.refused("dotted.md:1: names a licence term and no allowlist row claims it",
                     also=("dotted.md: allowlist row 3 (keep, marker 'CC BY-SA 4.0') is stale: it claims 0 line(s), "
                           "the allowlist says 1",))

    def test_whole_line_marker_claims_no_line_with_other_text(self):
        # Text before or after the marker's text, or a carriage return at the end of its line, leaves the line
        # unclaimed and the row, of count 1, stale.
        self.control()
        self.repo.track("whole.md", b"CC BY-SA 4.0\n")
        self.repo.add_row("whole.md\t1\tkeep\t^CC BY-SA 4.0$")
        self.passes(PREFIX + "checked: 2 lines in 2 files; 0 problem(s)\n")
        for name, data in (("before", b"x CC BY-SA 4.0\n"), ("after", b"CC BY-SA 4.0 x\n"),
                           ("carriage return", b"CC BY-SA 4.0\r\n")):
            with self.subTest(text=name):
                self.repo.track("whole.md", data)
                self.refused("whole.md:1: names a licence term and no allowlist row claims it",
                             also=("whole.md: allowlist row 3 (keep, marker '^CC BY-SA 4.0$') is stale: it claims "
                                   "0 line(s), the allowlist says 1",))

    def test_whole_line_exempt_is_empty(self):
        # The allowlist header states that no row, of any owner, is exempt from the whole-line form, so the case
        # below must check every row; a row added to WHOLE_LINE_EXEMPT would leave that row unchecked.
        self.assertEqual(WHOLE_LINE_EXEMPT, (), "WHOLE_LINE_EXEMPT names a row, but the allowlist header "
                         "exempts none")

    def test_each_row_claims_no_line_with_other_text(self):
        # Each row of the repository's own allowlist, of every owner, but those that WHOLE_LINE_EXEMPT names, with
        # the lines that it claims as the work tree holds them: its marker must be in the whole-line form that the
        # header states, starting with ^ and ending with $, and text added before or after a claimed line must
        # leave that line unclaimed and the row stale.
        self.control()
        rows = [line.split("\t") for line in (HERE.parent / ALLOWLIST).read_text(encoding="utf-8").split("\n")
                if line and not line.startswith("#")]
        for fields in rows:
            self.assertEqual(len(fields), 4, f"{ALLOWLIST} has a row without 4 fields: {fields}")
        for exempt in WHOLE_LINE_EXEMPT:
            self.assertIn(exempt, [(fields[0], fields[3]) for fields in rows],
                          f"{ALLOWLIST} has no row that WHOLE_LINE_EXEMPT names: {exempt}")
        checked = [fields for fields in rows if (fields[0], fields[3]) not in WHOLE_LINE_EXEMPT]
        self.assertNotEqual(checked, [], f"{ALLOWLIST} has no row to check")
        for path, count, owner, marker in checked:
            with self.subTest(path=path, owner=owner, marker=marker):
                self.assertTrue(len(marker) > 2 and marker.startswith("^") and marker.endswith("$"),
                                f"{path}: the {owner} row's marker is not in the whole-line form that the "
                                f"allowlist header states: {marker!r}")
                lines = [line for line in (HERE.parent / path).read_bytes().split(b"\n") if holds_marker(line, marker)]
                self.assertEqual(str(len(lines)), count, f"{path}: the row claims another number of lines")
                self.repo.track(path, b"".join(line + b"\n" for line in lines))
                self.repo.set_rows(ROW, "\t".join((path, count, owner, marker)))
                self.passes(PREFIX + f"checked: {len(lines) + 1} lines in 2 files; 0 problem(s)\n")
                for number, line in enumerate(lines, 1):
                    for side, data in (("before", ADDED + b" " + line), ("after", line + b" " + ADDED)):
                        with self.subTest(line=number, side=side):
                            changed = [data if at == number else other for at, other in enumerate(lines, 1)]
                            self.repo.track(path, b"".join(other + b"\n" for other in changed))
                            self.refused(f"{path}:{number}: names a licence term and no allowlist row claims it",
                                         also=(f"{path}: allowlist row 3 ({owner}, marker '{escaped(marker)}') is stale: "
                                               f"it claims {len(lines) - 1} line(s), the allowlist says {count}",))
                self.repo.git("rm", "-q", "-f", "--", path)
                self.repo.set_rows(ROW)
                self.control()

    def test_removed_line_leaves_a_stale_row(self):
        self.control()
        # An empty file is read and holds no line, so its row is stale, unlike the row of a file that cannot be read.
        for data in (b"# Example\n", b""):
            with self.subTest(data=data):
                self.repo.track("README.md", data)
                self.refused("is stale: it claims 0 line(s), the allowlist says 1")

    def test_count_off_by_one(self):
        self.control()
        self.repo.set_rows("README.md\t2\tkeep\tCC BY-SA 4.0")
        self.refused("is stale: it claims 1 line(s), the allowlist says 2")

    def test_new_line_of_a_claimed_kind_leaves_a_stale_row(self):
        self.control()
        self.repo.track("README.md", README + b"Licence: CC BY-SA 4.0\n")
        self.refused("README.md: allowlist row 2 (keep, marker 'CC BY-SA 4.0') is stale: it claims 2 line(s), "
                     "the allowlist says 1", out_text=PREFIX + "checked: 2 lines in 1 files; 1 problem(s)\n")

    def test_count_of_any_length_is_read(self):
        self.control()
        count = "1" + "0" * 5000
        self.repo.set_rows(f"README.md\t{count}\tkeep\tCC BY-SA 4.0")
        self.refused(f"is stale: it claims 1 line(s), the allowlist says {count}")

    def test_two_markers_on_one_line(self):
        self.control()
        self.repo.add_row("README.md\t1\tunit-3\tBY-SA 4.0")
        # A line that holds the markers of 2 rows is claimed by neither, so each row, of count 1, claims 0
        # lines and is stale.
        self.refused("README.md:3: holds the markers of allowlist rows 2, 3, so it is ambiguous and no row claims it",
                     also=("allowlist row 2 (keep, marker 'CC BY-SA 4.0') is stale: it claims 0 line(s)",
                           "allowlist row 3 (unit-3, marker 'BY-SA 4.0') is stale: it claims 0 line(s)"))

    def test_three_markers_on_one_line(self):
        # A line that holds the markers of 3 rows is claimed by none, as with 2. The problem lines are
        # compared whole, so a line that showed any of the file's text would fail.
        self.control()
        self.repo.set_rows(ROW, "README.md\t1\tunit-3\tBY-SA 4.0", "README.md\t1\tunit-2\tLicence:")
        stale = "README.md: allowlist row {} ({}, marker '{}') is stale: it claims 0 line(s), the allowlist says 1"
        lines = (PREFIX + "README.md:3: holds the markers of allowlist rows 2, 3, 4, so it is ambiguous and no row "
                 "claims it", PREFIX + stale.format(2, "keep", "CC BY-SA 4.0"),
                 PREFIX + stale.format(3, "unit-3", "BY-SA 4.0"), PREFIX + stale.format(4, "unit-2", "Licence:"))
        err = self.refused(lines[0], also=lines[1:], out_text=PREFIX + "checked: 1 lines in 1 files; 4 problem(s)\n")
        self.assertEqual(err, "".join(line + "\n" for line in lines))

    def test_malformed_rows(self):
        self.control()
        cases = [
            ("README.md\t1\tkeep", "it has 3 tab-separated field(s), not 4"),
            ("README.md\t1\tkeep\tLicence:\tmore", "it has 5 tab-separated field(s), not 4"),
            ("README.md\t1\tkeep\tLicence:\r", "it holds a carriage return"),
            ("README.md\t1\tunit-9\tLicence:", "the owner 'unit-9' is none of unit-2, unit-3, keep"),
            ("README.md\t1\tkeep\t", "the marker is empty"),
            (ROW, "it repeats the path and marker of row 2"),
            ("missing.md\t1\tkeep\tLicence:", "missing.md is not a tracked path"),
        ]
        cases += [(f"{path}\t1\tkeep\tLicence:", f"{path} is a named exception") for path in NAMED_EXCEPTIONS]
        counts = (("0", "0"), ("01", "01"), ("00", "00"), ("+1", "+1"), ("-1", "-1"), (" 1", " 1"), ("1 ", "1 "),
                  ("", ""), ("1x", "1x"), ("1_0", "1_0"), ("1.0", "1.0"), ("0x1", "0x1"), ("1e3", "1e3"),
                  ("\u0661", "\\u0661"), ("1\u0663", "1\\u0663"), ("\uff11", "\\uff11"), ("\u00b9", "\\xb9"))
        cases += [(f"README.md\t{count}\tkeep\tLicence:", f"the count '{shown}' {BAD_COUNT}") for count, shown in counts]
        for row, cause in cases:
            with self.subTest(row=row):
                self.repo.add_row(row)
                self.refused(f"{ALLOWLIST}:3: malformed row: {cause}")

    def test_repeat_of_a_malformed_row(self):
        self.control()
        self.repo.set_rows(ROW, "README.md\t0\tkeep\tLicence:", "README.md\t1\tkeep\tLicence:")
        self.refused(f"{ALLOWLIST}:3: malformed row: the count '0' {BAD_COUNT}",
                     also=(f"{ALLOWLIST}:4: malformed row: it repeats the path and marker of row 3",))

    def test_row_without_4_fields_or_with_a_carriage_return_is_no_earlier_row(self):
        self.control()
        cases = (("README.md\t1\r\tkeep\tCC BY-SA 4.0", "it holds a carriage return"),
                 ("README.md\t1\tkeep\tCC BY-SA 4.0\tmore", "it has 5 tab-separated field(s), not 4"))
        for row, cause in cases:
            with self.subTest(row=row):
                # The well-formed row after it repeats no earlier row, so it claims the README.md line.
                self.repo.set_rows(row, ROW)
                self.refused(f"{ALLOWLIST}:2: malformed row: {cause}")

    def test_shown_fields_are_escaped_once(self):
        self.control()
        # An escape byte, a backslash, DEL (0x7f), a Latin-1 letter, a character of the BMP and 1 above it.
        name = "a\x1bb\\c\x7f\u00e9\u2028\U0001f600.md"
        shown = "a\\x1bb\\\\c\\x7f\\xe9\\u2028\\U0001f600.md"
        with self.subTest(field="path"):
            self.repo.track(name, b"CC BY-SA 4.0\n")
            try:
                self.refused(f"{PREFIX}{shown}:1: names a licence term and no allowlist row claims it")
                self.passes(f"README.md:1\n{shown}:1\ntotal: 2 lines in 2 files\n", "--list")
            finally:
                self.repo.git("rm", "-q", "-f", "--", name)
            self.control()
        rows = (
            ("README.md\t1\tkeep\tx\x1by",
             f"{PREFIX}README.md: allowlist row 3 (keep, marker 'x\\x1by') is stale: it claims 0 line(s), "
             "the allowlist says 1"),
            ("README.md\t1\x1b\tkeep\tLicence:", f"{PREFIX}{ALLOWLIST}:3: malformed row: the count '1\\x1b' {BAD_COUNT}"),
            ("README.md\t1\tke\x1bep\tLicence:",
             f"{PREFIX}{ALLOWLIST}:3: malformed row: the owner 'ke\\x1bep' is none of unit-2, unit-3, keep"),
            ("mi\x1bss.md\t1\tkeep\tLicence:", f"{PREFIX}{ALLOWLIST}:3: malformed row: mi\\x1bss.md is not a tracked path"),
        )
        for row, line in rows:
            with self.subTest(row=row):
                self.repo.add_row(row)
                self.refused(line)
        self.repo.set_rows(ROW)
        self.control()
        with self.subTest(field="mode and stage"):
            # A stand-in git lists an entry whose mode, and 1 whose stage, holds an escape byte, a backslash
            # and a byte that is not ASCII, which the gate reads as U+FFFD; stage.md is in the work tree.
            self.repo.write("stage.md", b"no term\n")
            listing = (LISTING + b"10\x1b\\\xff644 " + b"0" * 40 + b" 0\tmode.md\0"
                       + b"100644 " + b"0" * 40 + b" \x1b\\\xff\tstage.md\0")
            mode_line = (f"{PREFIX}mode.md: tracked with mode 10\\x1b\\\\\\ufffd644, not as a regular file (a "
                         "symbolic link or a submodule), so the gate cannot read it")
            stage_line = (f"{PREFIX}stage.md: an unmerged index entry (stage \\x1b\\\\\\ufffd), so the gate cannot "
                          "tell which version is tracked")
            env = self.fake_git(listing, b"", 0)
            # The stage is read as git lists the entries, before any file is read, so its line comes first.
            for args, out_text in (((), PREFIX + "checked: 1 lines in 1 files; 2 problem(s)\n"),
                                   (("--list",), "README.md:1\ntotal: 1 lines in 1 files\n")):
                err = self.refused(stage_line, *args, also=(mode_line,), env=env, out_text=out_text)
                self.assertEqual(err, stage_line + "\n" + mode_line + "\n")
            (self.repo.root / "stage.md").unlink()
        with self.subTest(field="root"):
            # A root path, which no folder holds, with an escape byte, a backslash and a letter outside ASCII.
            odd = str(self.repo.base / "r\x1bo\\ot\xe9")
            cause = f"{PREFIX}{escaped(odd)}: cannot open the root folder: FileNotFoundError"
            self.refused(cause, "--root", odd, out_text=PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n")
            self.refused(cause, "--list", "--root", odd, out_text="total: 0 lines in 0 files\n")

    def test_tracked_path_is_escaped_in_each_problem_line(self):
        # Each problem line here shows a tracked path that holds ODD_PART, so a line that showed the path
        # without its escapes fails. The first line ends with an error's text, which holds the path as
        # well, so it is matched from its start; each other line is compared whole.
        self.control()
        name, shown = f"{ODD_PART}.md", f"{ODD_PART_SHOWN}.md"
        with self.subTest(line="a file deleted from the work tree"):
            self.repo.track(name, b"no term\n")
            (self.repo.root / name).unlink()
            try:
                self.refused(f"{PREFIX}{shown}: cannot read the tracked file: FileNotFoundError")
            finally:
                self.repo.git("rm", "-q", "--cached", "--", name)
            self.control()
        with self.subTest(line="a tracked symbolic link"):
            os.symlink("README.md", self.repo.root / name)
            self.repo.git("add", "--", name)
            line = (f"{PREFIX}{shown}: tracked with mode 120000, not as a regular file (a symbolic link or a "
                    "submodule), so the gate cannot read it")
            try:
                self.assertEqual(self.refused(line), line + "\n")
            finally:
                self.repo.git("rm", "-q", "--cached", "--", name)
                (self.repo.root / name).unlink()
            self.control()
        with self.subTest(line="a parent that is a file"):
            path = f"{ODD_PART}/notes.md"
            self.repo.track(path, b"no term\n")
            shutil.rmtree(self.repo.root / ODD_PART)
            (self.repo.root / ODD_PART).write_bytes(b"no term\n")
            line = (f"{PREFIX}{ODD_PART_SHOWN}/notes.md: the tracked path is not a regular file in the work tree, "
                    f"since its parent {ODD_PART_SHOWN} is not a folder in the work tree")
            try:
                self.assertEqual(self.refused(line), line + "\n")
            finally:
                (self.repo.root / ODD_PART).unlink()
                self.repo.git("rm", "-q", "--cached", "--", path)
            self.control()
        with self.subTest(line="an unmerged entry"):
            self.repo.track(name, b"no term\n")
            blob = self.repo.git("hash-object", "-w", name).strip()
            info = f"0 {'0' * 40}\t{name}\n100644 {blob} 1\t{name}\n".encode("utf-8")
            self.repo.git("update-index", "--index-info", stdin=info)
            line = (f"{PREFIX}{shown}: an unmerged index entry (stage 1), so the gate cannot tell which version is "
                    "tracked")
            try:
                self.assertEqual(self.refused(line), line + "\n")
            finally:
                self.repo.git("rm", "-q", "--cached", "--", name)
                (self.repo.root / name).unlink()
            self.control()
        with self.subTest(line="a line that holds the markers of 2 rows, and their stale rows"):
            self.repo.track(name, b"CC BY-SA 4.0\n")
            self.repo.set_rows(ROW, f"{name}\t1\tkeep\tCC BY-SA 4.0", f"{name}\t1\tunit-3\tBY-SA 4.0")
            lines = (f"{PREFIX}{shown}:1: holds the markers of allowlist rows 3, 4, so it is ambiguous and no row "
                     "claims it",
                     f"{PREFIX}{shown}: allowlist row 3 (keep, marker 'CC BY-SA 4.0') is stale: it claims 0 line(s), "
                     "the allowlist says 1",
                     f"{PREFIX}{shown}: allowlist row 4 (unit-3, marker 'BY-SA 4.0') is stale: it claims 0 line(s), "
                     "the allowlist says 1")
            err = self.refused(lines[0], also=lines[1:])
            self.assertEqual(err, "".join(line + "\n" for line in lines))

    def test_refusal_helper_needs_a_pass_on_the_repository_as_built(self):
        # Each change below, a file whose line no row claims, is 1 that the gate refuses, so a helper
        # without its rule would check the refusal and pass. The helper must fail first: with no run of
        # the gate before it, after a run that passed on a changed index alone, and after a run that
        # passed on changed bytes of a tracked file alone.
        guard = "before any run of the gate passed on the unchanged repository"
        unclaimed = "other.md:1: names a licence term and no allowlist row claims it"
        befores = {
            "no run of the gate": lambda: None,
            "a pass on a changed index": lambda: self.repo.git("update-index", "--chmod=+x", "--", "README.md"),
            "a pass on changed bytes of a tracked file": lambda: self.repo.write("README.md", README + b"plain\n"),
        }
        for before, change in befores.items():
            with self.subTest(before=before):
                try:
                    change()
                    if before != "no run of the gate":
                        self.passes()
                    self.repo.track("other.md", b"CC BY-SA 4.0\n")
                    with self.assertRaises(AssertionError) as caught:
                        self.refused(unclaimed)
                    self.assertIn(guard, str(caught.exception))
                finally:
                    # Back to the repository as Repo built it. The bytes come back first, since update-index
                    # also reads README.md from the work tree.
                    self.repo.git("rm", "-q", "--cached", "--ignore-unmatch", "--", "other.md")
                    (self.repo.root / "other.md").unlink(missing_ok=True)
                    self.repo.write("README.md", README)
                    self.repo.git("update-index", "--chmod=-x", "--", "README.md")
                self.assertEqual(self.repo.state(), self.built)
        # After a run that passed on the repository as built, the helper checks the refusal.
        self.control()
        self.repo.track("other.md", b"CC BY-SA 4.0\n")
        self.refused(unclaimed)

    def test_missing_allowlist(self):
        self.control()
        (self.repo.root / ALLOWLIST).unlink()
        # The allowlist is read 2 times, as a named exception and as the allowlist, and with no row
        # left the README.md line is unclaimed.
        self.refused("the allowlist cannot be read",
                     also=(f"{ALLOWLIST}: cannot read the tracked file: FileNotFoundError",
                           f"{ALLOWLIST}: cannot read the tracked file: FileNotFoundError",
                           "README.md:3: names a licence term and no allowlist row claims it"))

    def test_allowlist_not_utf8(self):
        self.control()
        self.repo.write(ALLOWLIST, (HEADER + ROW + "\n# \xff\n").encode("latin-1"))
        self.repo.git("add", ALLOWLIST)
        # With the allowlist refused, no row claims the README.md line.
        self.refused("the allowlist is not UTF-8",
                     also=("README.md:3: names a licence term and no allowlist row claims it",))

    def test_tracked_file_deleted_from_the_work_tree(self):
        self.control()
        self.repo.track("gone.md", b"no term\n")
        (self.repo.root / "gone.md").unlink()
        self.refused("gone.md: cannot read the tracked file: FileNotFoundError")

    def test_tracked_symbolic_link(self):
        self.control()
        os.symlink("README.md", self.repo.root / "link.md")
        self.repo.git("add", "link.md")
        self.refused("link.md: tracked with mode 120000")

    def test_work_tree_symbolic_link_at_a_regular_entry(self):
        self.control()
        outside = self.repo.base / "outside.md"
        outside.write_bytes(README + b"ShareAlike\n")
        (self.repo.root / "README.md").unlink()
        os.symlink(outside, self.repo.root / "README.md")
        # Compared whole, since the cause is also the start of the line of another cause.
        line = f"{PREFIX}README.md: the tracked path is not a regular file in the work tree"
        err = self.refused(line, out_text=PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n")
        self.assertEqual(err, line + "\n")

    def test_parent_that_is_not_a_folder_in_the_work_tree(self):
        # The file that a parent link would reach holds no term, so a gate that read through the link
        # would report the row of the tracked file as stale in place of this cause.
        self.control()
        outside = self.repo.base / "outside"
        outside.mkdir()
        (outside / "notes.md").write_bytes(b"no term\n")
        (self.repo.root / "elsewhere").mkdir()
        (self.repo.root / "elsewhere" / "notes.md").write_bytes(b"no term\n")
        cases = (("sub/notes.md", "sub", "a link to a folder outside the work tree"),
                 ("deep/sub/notes.md", "deep/sub", "a link to a folder outside the work tree"),
                 ("sub/notes.md", "sub", "a link to a folder inside the work tree"),
                 ("deep/sub/notes.md", "deep", "a file"))
        for path, parent, kind in cases:
            with self.subTest(path=path, parent=parent, kind=kind):
                try:
                    self.repo.track(path, b"ShareAlike\n")
                    self.repo.add_row(f"{path}\t1\tkeep\tShareAlike")
                    self.passes(PREFIX + "checked: 2 lines in 2 files; 0 problem(s)\n")
                    shutil.rmtree(self.repo.root / parent)
                    if kind == "a file":
                        (self.repo.root / parent).write_bytes(b"no term\n")
                    else:
                        target = outside if "outside" in kind else Path("elsewhere")
                        os.symlink(target, self.repo.root / parent)
                    self.refused(f"{PREFIX}{path}: the tracked path is not a regular file in the work tree, since "
                                 f"its parent {parent} is not a folder in the work tree",
                                 out_text=PREFIX + "checked: 1 lines in 1 files; 1 problem(s)\n")
                finally:
                    # The parent is a link or a file once the change is made, and a folder before it.
                    entry = self.repo.root / parent
                    if entry.is_symlink() or entry.is_file():
                        entry.unlink()
                    else:
                        shutil.rmtree(entry, ignore_errors=True)
                    self.repo.git("rm", "-q", "--cached", "--ignore-unmatch", "--", path)
                    self.repo.set_rows(ROW)
                self.control()

    def test_list_fails_on_a_parent_that_is_not_a_folder(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        self.repo.track("sub/notes.md", b"ShareAlike\n")
        self.passes("README.md:1\nsub/notes.md:1\ntotal: 2 lines in 2 files\n", "--list")
        outside = self.repo.base / "outside"
        outside.mkdir()
        (outside / "notes.md").write_bytes(b"no term\n")
        shutil.rmtree(self.repo.root / "sub")
        os.symlink(outside, self.repo.root / "sub")
        self.refused(f"{PREFIX}sub/notes.md: the tracked path is not a regular file in the work tree, since its "
                     "parent sub is not a folder in the work tree", "--list",
                     out_text="README.md:1\ntotal: 1 lines in 1 files\n")

    def test_path_that_is_not_plain_relative(self):
        # Each path would reach a file with a matching line if the gate opened it as written: 1 outside
        # the work tree, 1 the copy of the gate, 1 a file with a name outside ASCII and the others
        # README.md. The only part of tools//check-licence-names.py that is refused is its empty part, and
        # the absolute paths are written in the file system's encoding, whatever the temporary folder holds.
        self.control()
        (self.repo.base / "outside.md").write_bytes(b"CC BY-SA 4.0\n")
        (self.repo.root / "d\xe9j\xe0.md").write_bytes(b"CC BY-SA 4.0\n")
        paths = ("../outside.md", str(self.repo.root / "README.md"), str(self.repo.root / "d\xe9j\xe0.md"),
                 "./README.md", "tools//../README.md", "tools//check-licence-names.py", "tools/../README.md")
        listing = LISTING + b"".join(b"100644 " + b"0" * 40 + b" 0\t" + os.fsencode(path) + b"\0"
                                     for path in paths)
        env = self.fake_git(listing, b"", 0)
        causes = [f"{PREFIX}{escaped(path)}:{NOT_PLAIN}" for path in paths]
        self.refused(causes[0], also=tuple(causes[1:]), env=env,
                     out_text=PREFIX + f"checked: 1 lines in 1 files; {len(paths)} problem(s)\n")
        self.refused(causes[0], "--list", also=tuple(causes[1:]), env=env,
                     out_text="README.md:1\ntotal: 1 lines in 1 files\n")

    def test_work_tree_fifo_at_a_regular_entry(self):
        self.control()
        (self.repo.root / "README.md").unlink()
        os.mkfifo(self.repo.root / "README.md")
        # Compared whole, since the cause is also the start of the line of another cause.
        line = f"{PREFIX}README.md: the tracked path is not a regular file in the work tree"
        err = self.refused(line, out_text=PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n")
        self.assertEqual(err, line + "\n")

    def test_tracked_submodule_entry(self):
        self.control()
        self.repo.git("update-index", "--add", "--cacheinfo", f"160000,{'1' + '0' * 39},sub")
        self.refused("sub: tracked with mode 160000")

    def test_folder_in_place_of_a_tracked_file(self):
        self.control()
        self.repo.track("place.md", b"no term\n")
        (self.repo.root / "place.md").unlink()
        (self.repo.root / "place.md").mkdir()
        # Compared whole, since the cause is also the start of the line of another cause.
        line = f"{PREFIX}place.md: the tracked path is not a regular file in the work tree"
        err = self.refused(line)
        self.assertEqual(err, line + "\n")

    def test_descriptor_that_is_not_a_regular_file(self):
        os.mkfifo(self.repo.root / "fifo")
        self.assertEqual(self.probe("descriptor", "fifo", "README.md"),
                         {"data": None, "problems": ["fifo: the tracked path is not a regular file in the work tree"]})

    def test_symbolic_link_after_the_lstat_check(self):
        os.symlink("README.md", self.repo.root / "link.md")
        result = self.probe("swap", "link.md", "README.md")
        self.assertIsNone(result["data"])
        self.assertEqual(len(result["problems"]), 1, result)
        self.assertTrue(result["problems"][0].startswith(
            f"link.md: cannot read the tracked file: OSError: [Errno {errno.ELOOP}]"), result)

    def test_parent_link_after_the_lstat_check(self):
        # Each link leads to a folder outside the work tree whose notes.md holds a term, so a reader
        # that followed it would return those bytes.
        outside = self.repo.base / "outside"
        outside.mkdir()
        (outside / "notes.md").write_bytes(b"OUTSIDE BYTES CC BY-SA 4.0\n")
        (self.repo.root / "deep").mkdir()
        os.symlink(outside, self.repo.root / "sub")
        os.symlink(outside, self.repo.root / "deep" / "sub")
        # The controls: real folders at the same depths, read through the same replaced os.lstat.
        (self.repo.root / "real" / "sub").mkdir(parents=True)
        (self.repo.root / "real" / "notes.md").write_bytes(b"inside\n")
        (self.repo.root / "real" / "sub" / "notes.md").write_bytes(b"inside\n")
        # Opened without following it, a link is refused as not a folder with os.O_DIRECTORY, and as a
        # link (ELOOP) without it, so a read error of another kind does not pass.
        refusals = {"parent": f"NotADirectoryError: [Errno {errno.ENOTDIR}]",
                    "parent-bare": f"OSError: [Errno {errno.ELOOP}]"}
        for mode, refusal in refusals.items():
            for name, real in (("sub/notes.md", "real/notes.md"), ("deep/sub/notes.md", "real/sub/notes.md")):
                with self.subTest(mode=mode, name=real):
                    self.assertEqual(self.probe(mode, real, "tools"), {"data": "inside\n", "problems": []})
                with self.subTest(mode=mode, name=name):
                    result = self.probe(mode, name, "tools")
                    self.assertIsNone(result["data"], result)
                    self.assertEqual(len(result["problems"]), 1, result)
                    self.assertTrue(result["problems"][0].startswith(f"{name}: cannot read the tracked file: {refusal}"),
                                    result)

    def test_parent_file_after_the_lstat_check(self):
        # A file and a FIFO with no writer, each in place of a parent after the lstat check.
        (self.repo.root / "flat").write_bytes(b"no term\n")
        os.mkfifo(self.repo.root / "pipe")
        for parent in ("flat", "pipe"):
            with self.subTest(mode="parent", parent=parent):
                # Opened as a folder, the entry is refused at once.
                result = self.probe("parent", f"{parent}/notes.md", "tools")
                self.assertIsNone(result["data"], result)
                self.assertEqual(len(result["problems"]), 1, result)
                self.assertTrue(result["problems"][0].startswith(
                    f"{parent}/notes.md: cannot read the tracked file: NotADirectoryError: [Errno {errno.ENOTDIR}]"),
                    result)
            with self.subTest(mode="parent-bare", parent=parent):
                # Without os.O_DIRECTORY the entry opens, the FIFO without waiting for a writer since the
                # gate opens it with O_NONBLOCK, and the check of what was opened refuses it.
                self.assertEqual(self.probe("parent-bare", f"{parent}/notes.md", "tools"),
                                 {"data": None, "problems": [f"{parent}/notes.md: the tracked path is not a regular "
                                                             f"file in the work tree, since its parent {parent} is not "
                                                             "a folder in the work tree"]})

    def test_entry_moved_out_after_the_open(self):
        # Each entry moves out of the work tree just after the gate opens it, or with move-read while
        # the gate reads the file, and the file then holds bytes that name a term, so a reader that did
        # not check each entry after the read would return those bytes. With move-read the move comes
        # after every open, so a reader that checked before the read would return them too. The folder
        # deep, above the folder sub that holds the file, is checked too. The folder ODD_PART pins the
        # escaping of the path and of the moved entry in the problem line.
        cases = (("sub/notes.md", "sub"), ("deep/sub/notes.md", "deep/sub"), ("deep/sub/notes.md", "deep"),
                 ("sub/notes.md", "sub/notes.md"), (f"{ODD_PART}/notes.md", ODD_PART))
        for mode, (name, moved) in [(mode, case) for mode in ("move", "move-read") for case in cases]:
            with self.subTest(mode=mode, name=name, moved=moved):
                for folder in ("sub", "deep", "away", ODD_PART):
                    shutil.rmtree(self.repo.root / folder, ignore_errors=True)
                    shutil.rmtree(self.repo.base / folder, ignore_errors=True)
                (self.repo.base / "away").mkdir()
                (self.repo.root / name).parent.mkdir(parents=True)
                (self.repo.root / name).write_bytes(b"inside\n")
                self.assertEqual(self.probe("plain", name, name), {"data": "inside\n", "problems": []})
                self.assertEqual(self.probe(mode, name, moved),
                                 {"data": None, "problems": [f"{as_shown(name)}: the work tree changed while the gate "
                                                             f"read the file, since {as_shown(moved)} is no longer "
                                                             "where the gate opened it"]})

    def test_entry_replaced_after_the_open(self):
        # As in test_entry_moved_out_after_the_open, and then a new entry of the same kind, or a symbolic
        # link to the moved entry, takes its name, so a reader that checked only that an entry is at the
        # name, or that followed a link there, would return the bytes outside the work tree.
        cases = (("sub/notes.md", "sub"), ("deep/sub/notes.md", "deep/sub"), ("deep/sub/notes.md", "deep"),
                 ("sub/notes.md", "sub/notes.md"), (f"{ODD_PART}/notes.md", ODD_PART))
        for mode in ("replace", "relink"):
            for name, moved in cases:
                with self.subTest(mode=mode, name=name, moved=moved):
                    for folder in ("sub", "deep", "away", ODD_PART):
                        for place in (self.repo.root / folder, self.repo.base / folder):
                            if place.is_symlink():
                                place.unlink()
                            shutil.rmtree(place, ignore_errors=True)
                    (self.repo.base / "away").mkdir()
                    (self.repo.root / name).parent.mkdir(parents=True)
                    (self.repo.root / name).write_bytes(b"inside\n")
                    self.assertEqual(self.probe("plain", name, name), {"data": "inside\n", "problems": []})
                    self.assertEqual(self.probe(mode, name, moved),
                                     {"data": None, "problems": [f"{as_shown(name)}: the work tree changed while the "
                                                                 f"gate read the file, since {as_shown(moved)} is no "
                                                                 "longer where the gate opened it"]})

    def test_entry_moved_out_while_the_gate_runs(self):
        # The launcher moves the entry out of the work tree just after the gate opens it, or with
        # move-read while the gate reads the file, through the whole gate and --list, so each must
        # report the move and exit 1.
        self.control()
        cases = (("sub/notes.md", "sub"), ("deep/sub/notes.md", "deep"), ("sub/notes.md", "sub/notes.md"))
        for mode, (name, moved) in [(mode, case) for mode in ("move", "move-read") for case in cases]:
            for args, out_text in (((), PREFIX + "checked: 1 lines in 1 files; 1 problem(s)\n"),
                                   (("--list",), "README.md:1\ntotal: 1 lines in 1 files\n")):
                with self.subTest(mode=mode, name=name, moved=moved, args=args):
                    for folder in ("sub", "deep", "away"):
                        shutil.rmtree(self.repo.root / folder, ignore_errors=True)
                        shutil.rmtree(self.repo.base / folder, ignore_errors=True)
                    (self.repo.base / "away").mkdir()
                    self.repo.git("rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", "sub", "deep")
                    self.repo.track(name, b"ShareAlike\n")
                    self.repo.set_rows(ROW, f"{name}\t1\tkeep\tShareAlike")
                    self.passes(PREFIX + "checked: 2 lines in 2 files; 0 problem(s)\n")
                    self.passes(f"README.md:1\n{name}:1\ntotal: 2 lines in 2 files\n", "--list")
                    self.refused(f"{PREFIX}{name}: the work tree changed while the gate read the file, since {moved} "
                                 "is no longer where the gate opened it", *args,
                                 launch=(mode, str(self.repo.root), name, moved), out_text=out_text)

    def test_reader_without_o_nofollow(self):
        # The opener and the reader each refuse, so neither falls back to an open that follows a link. The
        # path that holds ODD_PART pins the escaping of the path in the reader's problem line.
        for name in ("README.md", f"{ODD_PART}.md"):
            with self.subTest(name=name):
                problems = [f"{NO_NOFOLLOW}, and the gate runs no git and reads no file",
                            f"{as_shown(name)}: cannot read the tracked file: {NO_NOFOLLOW}"]
                self.assertEqual(self.probe("no-nofollow", name, "README.md"), {"data": None, "problems": problems})

    def test_read_error(self):
        self.assertEqual(self.probe("read-error", "README.md", "README.md"),
                         {"data": None, "problems": [f"README.md: cannot read the tracked file: OSError: [Errno "
                                                     f"{errno.EIO}] {os.strerror(errno.EIO)}"]})

    def test_error_text_is_one_line_cut_and_escaped(self):
        # The text is made 1 line and cut to 300 characters before it is escaped, so no escape is cut.
        prefix = f"[Errno {errno.EIO}] "
        detail = prefix + ODD_SHOWN + "\\xe9" * (300 - len(prefix) - ODD_RAW_LENGTH)
        self.assertEqual(self.probe("odd-error", "README.md", "README.md"),
                         {"data": None, "problems": [f"README.md: cannot read the tracked file: OSError: {detail}"]})

    def test_unmerged_entry_at_each_stage(self):
        self.control()
        blob = self.repo.git("hash-object", "-w", "README.md").strip()
        for stage in ("1", "2", "3"):
            with self.subTest(stage=stage):
                info = f"0 {'0' * 40}\tREADME.md\n100644 {blob} {stage}\tREADME.md\n".encode("ascii")
                self.repo.git("update-index", "--index-info", stdin=info)
                try:
                    self.refused(f"{PREFIX}README.md: an unmerged index entry (stage {stage}), so the gate cannot "
                                 "tell which version is tracked")
                finally:
                    self.repo.git("add", "README.md")
                self.control()

    def test_named_exception_untracked(self):
        self.control()
        for path in NAMED_EXCEPTIONS:
            with self.subTest(path=path):
                self.repo.git("rm", "--cached", "-q", path)
                try:
                    self.refused(f"{PREFIX}{path}: a named exception that git does not track")
                finally:
                    self.repo.git("add", path)
                self.control()

    def test_named_exception_without_a_matching_line(self):
        self.control()
        contents = {ALLOWLIST: (HEADER + "README.md\t1\tkeep\tLicence:\n").encode("utf-8")}
        # An empty file is read and holds no matching line, unlike a file that cannot be read; an empty
        # allowlist has no row, so the line of README.md is unclaimed as well.
        unclaimed = {ALLOWLIST: (PREFIX + "README.md:3: names a licence term and no allowlist row claims it",)}
        for path in NAMED_EXCEPTIONS:
            for data, also in ((contents.get(path, b"print('no term')\n"), ()), (b"", unclaimed.get(path, ()))):
                with self.subTest(path=path, empty=not data):
                    before = (self.repo.root / path).read_bytes()
                    self.repo.track(path, data)
                    try:
                        self.refused(f"{PREFIX}{path}: a named exception that holds no matching line", also=also)
                    finally:
                        self.repo.track(path, before)
                    self.control()

    def test_not_a_git_repository(self):
        self.control()
        shutil.rmtree(self.repo.root / ".git")
        self.refused(f"{PREFIX}git ls-files exited 128, so no tracked file can be listed: fatal: not a git repository")

    def test_system_without_o_nofollow(self):
        self.control()
        cause = f"{PREFIX}{NO_NOFOLLOW}, and the gate runs no git and reads no file"
        self.refused(cause, without_nofollow=True, out_text=PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n")
        self.refused(cause, "--list", without_nofollow=True, out_text="total: 0 lines in 0 files\n")

    def put_at_root(self, kind: str) -> None:
        """Move the root folder aside and put a file that names a term, or a FIFO with no writer, at its path."""
        self.repo.root.rename(self.repo.base / "held")
        if kind == "a file":
            self.repo.root.write_bytes(b"CC BY-SA 4.0\n")
        else:
            os.mkfifo(self.repo.root)

    def restore_root(self) -> None:
        self.repo.root.unlink()
        (self.repo.base / "held").rename(self.repo.root)

    def test_root_that_is_not_a_folder(self):
        # Opened as a folder, a file or a FIFO is refused at once, so the gate never waits on a FIFO.
        self.control()
        cause = f"{PREFIX}{escaped(str(self.repo.root))}: cannot open the root folder: NotADirectoryError"
        for kind in ("a file", "a FIFO"):
            with self.subTest(kind=kind):
                self.put_at_root(kind)
                try:
                    self.refused(cause, out_text=PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n")
                    self.refused(cause, "--list", out_text="total: 0 lines in 0 files\n")
                finally:
                    self.restore_root()
                self.control()

    def test_root_that_is_not_a_folder_without_o_directory(self):
        # Without os.O_DIRECTORY a file or a FIFO opens as the root, the FIFO without waiting for a writer
        # since the gate opens it with O_NONBLOCK, and the check of what was opened refuses it.
        launch = ("no-directory", str(self.repo.root), "", "")
        self.passes(launch=launch)
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list", launch=launch)
        cause = f"{PREFIX}{escaped(str(self.repo.root))}: cannot open the root folder: it is not a folder"
        for kind in ("a file", "a FIFO"):
            for args, out_text in (((), PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n"),
                                   (("--list",), "total: 0 lines in 0 files\n")):
                with self.subTest(kind=kind, args=args):
                    self.put_at_root(kind)
                    try:
                        err = self.refused(cause, *args, launch=launch, out_text=out_text)
                        self.assertEqual(err, cause + "\n")
                    finally:
                        self.restore_root()
                    self.passes(launch=launch)

    def test_root_that_git_cannot_start_in(self):
        # The launcher makes the change into the root folder fail, as on a root folder of mode 0600, which
        # the gate can open and git cannot enter, whoever runs the case.
        self.control()
        launch = ("no-entry", str(self.repo.root), "", "")
        for args, out_text in (((), PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n"),
                               (("--list",), "total: 0 lines in 0 files\n")):
            with self.subTest(args=args):
                self.refused(CANNOT_ENTER, *args, launch=launch, out_text=out_text)

    def test_git_cannot_run(self):
        self.control()
        empty = self.repo.base / "no-commands"
        empty.mkdir()
        self.refused(f"{PREFIX}cannot run git ls-files, so no tracked file can be listed: FileNotFoundError",
                     env=dict(self.repo.env, PATH=str(empty)))

    def test_git_message_is_one_line_cut_and_escaped(self):
        self.control()
        # The byte 0xff is read as U+FFFD; with "fatal: " that makes 8 characters before the odd tail.
        detail = "\\" + "ufffdfatal: " + ODD_SHOWN + "\\xe9" * (300 - 8 - ODD_RAW_LENGTH)
        line = f"{PREFIX}git ls-files exited 3, so no tracked file can be listed: {detail}"
        err = self.refused(line, env=self.fake_git(b"", b"\xfffatal:" + ODD_TAIL.encode("utf-8"), 3),
                           out_text=PREFIX + "checked: 0 lines in 0 files; 1 problem(s)\n")
        self.assertEqual(err, line + "\n")

    def test_entry_of_git_ls_files_that_cannot_be_read(self):
        self.control()
        self.refused(BAD_ENTRY_PROBLEMS[0], also=BAD_ENTRY_PROBLEMS[1:],
                     env=self.fake_git(LISTING + BAD_ENTRIES, b"", 0),
                     out_text=PREFIX + "checked: 1 lines in 1 files; 3 problem(s)\n")

    def test_only_entries_that_cannot_be_read(self):
        # git listed entries, so the gate names each and not an empty listing as a cause.
        self.control()
        self.refused(BAD_ENTRY_PROBLEMS[0], also=BAD_ENTRY_PROBLEMS[1:], env=self.fake_git(BAD_ENTRIES, b"", 0),
                     out_text=PREFIX + "checked: 0 lines in 0 files; 3 problem(s)\n")

    def test_empty_index(self):
        self.control()
        self.repo.git("rm", "-r", "--cached", "-q", ".")
        self.refused("git ls-files lists no tracked file")

    def test_list_fails_on_an_unreadable_file(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        os.symlink("README.md", self.repo.root / "link.md")
        self.repo.git("add", "link.md")
        self.refused("link.md: tracked with mode 120000", "--list")

    def test_list_fails_on_a_named_exception(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        self.repo.git("rm", "--cached", "-q", ALLOWLIST)
        self.refused(f"{ALLOWLIST}: a named exception that git does not track", "--list")

    def test_list_fails_on_an_entry_that_cannot_be_read(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        self.refused(BAD_ENTRY_PROBLEMS[0], "--list", also=BAD_ENTRY_PROBLEMS[1:],
                     env=self.fake_git(LISTING + BAD_ENTRIES, b"", 0),
                     out_text="README.md:1\ntotal: 1 lines in 1 files\n")

    def test_list_fails_on_only_entries_that_cannot_be_read(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        self.refused(BAD_ENTRY_PROBLEMS[0], "--list", also=BAD_ENTRY_PROBLEMS[1:],
                     env=self.fake_git(BAD_ENTRIES, b"", 0), out_text="total: 0 lines in 0 files\n")

    def test_list_fails_when_git_cannot_run(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        empty = self.repo.base / "no-commands"
        empty.mkdir()
        self.refused(f"{PREFIX}cannot run git ls-files, so no tracked file can be listed: FileNotFoundError", "--list",
                     env=dict(self.repo.env, PATH=str(empty)), out_text="total: 0 lines in 0 files\n")

    def test_list_fails_outside_a_git_repository(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        shutil.rmtree(self.repo.root / ".git")
        self.refused(f"{PREFIX}git ls-files exited 128, so no tracked file can be listed: fatal: not a git repository",
                     "--list", out_text="total: 0 lines in 0 files\n")

    def test_list_fails_on_an_empty_index(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        self.repo.git("rm", "-r", "--cached", "-q", ".")
        self.refused(f"{PREFIX}git ls-files lists no tracked file, so there is nothing to compare", "--list",
                     out_text="total: 0 lines in 0 files\n")

    def test_list_fails_on_an_unmerged_entry(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        blob = self.repo.git("hash-object", "-w", "README.md").strip()
        for stage in ("1", "2", "3"):
            with self.subTest(stage=stage):
                info = f"0 {'0' * 40}\tREADME.md\n100644 {blob} {stage}\tREADME.md\n".encode("ascii")
                self.repo.git("update-index", "--index-info", stdin=info)
                try:
                    self.refused(f"{PREFIX}README.md: an unmerged index entry (stage {stage}), so the gate cannot "
                                 "tell which version is tracked", "--list",
                                 out_text="README.md:1\ntotal: 1 lines in 1 files\n")
                finally:
                    self.repo.git("add", "README.md")
                self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")

    def test_list_fails_on_a_file_that_cannot_be_read(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        with self.subTest(path="gone.md"):
            self.repo.track("gone.md", b"no term\n")
            (self.repo.root / "gone.md").unlink()
            try:
                self.refused(f"{PREFIX}gone.md: cannot read the tracked file: FileNotFoundError", "--list",
                             out_text="README.md:1\ntotal: 1 lines in 1 files\n")
            finally:
                self.repo.git("rm", "-q", "--cached", "--", "gone.md")
            self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        with self.subTest(path=ALLOWLIST):
            # --list reads the allowlist only as a named exception, so it reports 1 problem.
            before = (self.repo.root / ALLOWLIST).read_bytes()
            (self.repo.root / ALLOWLIST).unlink()
            self.refused(f"{PREFIX}{ALLOWLIST}: cannot read the tracked file: FileNotFoundError", "--list",
                         out_text="README.md:1\ntotal: 1 lines in 1 files\n")
            self.repo.write(ALLOWLIST, before)
            self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")

    def test_list_fails_on_a_named_exception_without_a_matching_line(self):
        self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
        contents = {ALLOWLIST: (HEADER + "README.md\t1\tkeep\tLicence:\n").encode("utf-8")}
        for path in NAMED_EXCEPTIONS:
            # An empty file is read and holds no matching line, unlike a file that cannot be read.
            for data in (contents.get(path, b"print('no term')\n"), b""):
                with self.subTest(path=path, empty=not data):
                    before = (self.repo.root / path).read_bytes()
                    self.repo.track(path, data)
                    try:
                        self.refused(f"{PREFIX}{path}: a named exception that holds no matching line", "--list",
                                     out_text="README.md:1\ntotal: 1 lines in 1 files\n")
                    finally:
                        self.repo.track(path, before)
                    self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")

    def test_file_content_is_data(self):
        self.control()
        # The gate runs in the temporary folder, so the relative touch of the name and the absolute touch
        # of the content would each make the 1 file that the case checks.
        marker = self.repo.base / "ran"
        name = "$(touch ran);x.md"
        self.repo.track(name, f"`touch {marker}` $(touch {marker}) --root / CC BY-SA 4.0\n".encode("utf-8"))
        line = PREFIX + "$(touch ran);x.md:1: names a licence term and no allowlist row claims it"
        err = self.refused(line, out_text=PREFIX + "checked: 2 lines in 2 files; 1 problem(s)\n")
        self.assertFalse(marker.exists(), "a file's name or content ran as a command")
        # Compared whole, so a problem line that showed any of the file's text would fail.
        self.assertEqual(err, line + "\n")

    def test_unreadable_file(self):
        self.control()
        path = self.repo.root / "README.md"
        path.chmod(0)
        self.addCleanup(path.chmod, 0o644)
        try:
            with open(path, "rb"):
                readable = True
        except PermissionError:
            readable = False
        if readable:
            self.skipTest("this process can read a file of mode 000, as root can")
        # The README.md row is not reported stale, since the lines of a file that cannot be read are unknown.
        self.refused("README.md: cannot read the tracked file: PermissionError")


# The squash message of the change that last edited a block below; a later change that edits a block
# names its own squash message here, so the record of an earlier change stays as it was merged.
SQUASH_TEXT = HERE.parent / ".github" / "squash" / "299.txt"
# The texts for review, a description and a squash message, are the files that the caller names with these
# options, both or neither, at the start of the command line that runs the suite: {option: path}, or None when
# the caller names neither. Nothing in the tree says whose texts a file is, so no file at the root or under
# .github/squash is read in their place.
REVIEW_OPTIONS = ("--description", "--squash")
NAMED_TEXTS = None
REVIEW_USAGE = ("usage: python3 -I tools/test-check-licence-names.py [--description PATH --squash PATH] "
                "[unittest arguments], each option also as --option=PATH and both before any unittest argument")
# The blocks that RepeatedText holds the same in each text that states them: for each, its name, its
# opening words, its closing words and the tracked texts that must state it: gate, the gate's docstring;
# tests, this file's docstring; and squash, SQUASH_TEXT. Each text for review, the description and the squash
# message that the caller names, such as PR-BODY.md and SQUASH-MSG, must state every block.
BLOCKS = (
    ("the first sentence of the change", "Make the text cases of", "and skip them otherwise.", ("squash",)),
    ("the git settings", "Git gets the gate's environment without", "than the one it finds at the root.",
     ("gate", "squash")),
    ("the failure rules", "The gate fails on a matching line", "whether or not that earlier row is well formed.",
     ("gate", "squash")),
    ("the count", "It compares a count as text", "gives a named problem.", ("squash",)),
    ("the fail-closed causes", "The gate fails closed,", "it names each entry and no other cause.",
     ("gate", "squash")),
    ("the confinement claim and its remaining cases", "The work tree is the root folder as the gate opens it",
     "and not waited on.", ("gate", "squash")),
    ("the file content", "File content is data:", "printed whole", ("gate", "squash")),
    ("the escaping", "It makes git's message and an error's text 1 line", "once as a backslash escape.",
     ("squash",)),
    ("the named exceptions", "Its own 3 files are its named exceptions;", "must hold a matching line.",
     ("squash",)),
    ("the row fields", "1 row per kind of line in a file:", "a literal marker.", ("squash",)),
    ("the owner check", "The gate refuses an owner other than", "the gate does not check it.", ("squash",)),
    ("the lead of not covered", "The gate's docstring states", "what it does not cover.", ("squash",)),
    # Layer 2 changed the gate's own "Not covered" paragraph, so the record of #299 alone states this block, and a
    # LayerTwo case requires it to be SQUASH_NOT_COVERED word for word; the LayerTwo case for the docstring requires
    # the gate's paragraph to name each residual of LAYER_TWO_RESIDUALS.
    ("not covered", "Not covered:", "in the same file passes.", ("squash",)),
    ("the tests' setting", "with no setting of git taken", "environment or configuration.", ("squash",)),
    ("the refusal cases", "Each refusal case that runs the gate", "outside printable ASCII.", ("squash",)),
    ("the refusal helper", "helper that checks a refusal fails the case", "the same bytes in each tracked file.",
     ("tests", "squash")),
    ("the escaped path case", "1 case requires the gate to escape a tracked path", "and a stale row.",
     ("tests", "squash")),
    ("the refusal helper case", "1 case pins the rule of the helper", "as it was built.", ("tests", "squash")),
    ("the reader cases", "10 cases call the gate's file reader", "gives its file's bytes.", ("tests", "squash")),
    ("the stand-in cases", "9 cases give the gate a stand-in git", "must show the message the same way.",
     ("tests", "squash")),
    ("the launcher without O_NOFOLLOW", "1 case runs the gate through a python3 -I launcher", "to --list.",
     ("tests", "squash")),
    ("the launcher cases", "4 cases run the gate through another python3 -I launcher", "git cannot enter.",
     ("tests", "squash")),
    ("the relative PATH case", "1 case loads the test file", "to be an absolute path.", ("tests", "squash")),
    ("the digest", "tools/test-run-all-checks.py records the new digest", "of that script.", ("squash",)),
)
# The paragraphs that RepeatedText holds the same, each compared whole: for each, its name, its opening
# words, which must start it, and the tracked texts that must state it, named as in BLOCKS. Each text for
# review must state every paragraph.
PARAGRAPHS = (
    ("the text cases", "3 cases, in RepeatedText,", ("tests", "squash")),
)


def plain(text: str, markdown: bool = False) -> str:
    """text with each run of whitespace as 1 space, and without backticks when it is Markdown."""
    return " ".join((text.replace("`", "") if markdown else text).split())


def paragraphs(text: str) -> list:
    """The paragraphs of text: each run of lines between lines of whitespace alone or an end of the text."""
    found, current = [], []
    for line in text.split("\n"):
        if line.strip():
            current.append(line)
        elif current:
            found.append("\n".join(current))
            current = []
    if current:
        found.append("\n".join(current))
    return found


def docstring(path: Path) -> str:
    return ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")), clean=False) or ""


def review_arguments(argv: list) -> tuple:
    """(named, rest) from argv, the arguments of the suite. named is {option: path} for the texts for review
    that the caller names with --description and --squash, or None when the caller names neither; rest is
    every other argument, for unittest. The 2 options are taken only before the first argument meant for
    unittest, each as --option PATH or as --option=PATH: the first argument that is neither option nor the path
    after one ends the parse, and it and every argument after it are rest, unchanged and in order. So an option
    after --, after a test name or a unittest option, or in the place of the value of a unittest option, as
    after -k, is never taken, and --, when it comes first, ends the parse and is passed on as given. A path is
    the str given, never normalized, so a relative one is read from the folder in which the suite was started,
    and each message shows it as given. Each option is matched whole and exactly, so a longer name, a prefix,
    another letter case or a single hyphen is an argument for unittest and ends the parse. ValueError names the
    option when 1 of the 2 is given without the other, when one is given twice, in either form or in both, when
    one has no path after it, when its path is empty, and when the argument after it starts with a hyphen,
    since only the --option=PATH form can give such a path."""
    named, args = {}, list(argv)
    while args:
        option, equals, path = args[0].partition("=")
        if option not in REVIEW_OPTIONS:
            break
        args.pop(0)
        if option in named:
            raise ValueError(f"{option} is given twice")
        if not equals:
            if not args:
                raise ValueError(f"{option} has no path after it")
            path = args.pop(0)
            if path.startswith("-"):
                raise ValueError(f"{option} is followed by an argument that starts with a hyphen; a path that starts "
                                 f"with a hyphen must be given as {option}=PATH")
        if not path:
            raise ValueError(f"the path of {option} is empty")
        named[option] = path
    if len(named) == 1:
        (given,) = named
        missing = next(option for option in REVIEW_OPTIONS if option != given)
        raise ValueError(f"{given} is given without {missing}")
    return named or None, args


# main's licence heading, site-src/pages/license.html line 2 of main, with its letters written as references: decimal
# for the C, hexadecimal for the S, named for the space (&nbsp;, which NFKC makes a space) and decimal for the hyphen.
ENCODED_HEADING = ("<h1>&#67;reative&nbsp;Commons Attribution-&#x53;hareAlike 4.0 International "
                   "(CC BY&#45;SA 4.0)</h1>")
# Lines that layer 2 reads as a term and layer 1 does not: a long s, 2 spaces, a tab, fullwidth letters, a soft
# hyphen, a zero width space, 4 terms written with references, and 3 terms with a format character outside Cf
# (EXTRA_FORMAT of tools/licence_text.py) inside them: the combining grapheme joiner, a Hangul filler (U+3164, which
# NFKC makes U+1160) and a variation selector.
LAYER_TWO_TERMS = ("\u017fhareAlike", "Creative  Commons", "Creative\tCommons", "\uff22\uff39-\uff33\uff21",
                   "Share\u00adAlike", "Creative\u200b Commons", "BY&#x2d;SA", "&#83;hareAlike", "Creative&#32;Commons",
                   "Creative&nbsp;Commons", "Share\u034fAlike", "Creative\u3164 Commons", "BY-\ufe0fSA")
# References that do not decode, each with the reason that tools/licence_text.py gives.
BAD_REFERENCES = (("&#0;", "reference to zero"), ("&#xD800;", "reference to a surrogate"),
                  ("&#x110000;", "reference out of range"),
                  ("&#1;", "reference to a character that HTML does not allow"),
                  ("&#xFFFF;", "reference to a character that HTML does not allow"),
                  ("&notaname;", "unknown named reference"))
# Decimal and hexadecimal references with 5000 digits, each with the reason that the gate gives in a file of a
# markup kind and in another kind, or None where it passes: 5000 nines, above U+10FFFF; 5000 zeros and 65, an A
# that Python's int() cannot convert from 5002 digits; and 5000 letters f, which int() converts in base 16.
LONG_REFERENCES = (("&#" + "9" * 5000 + ";", "reference out of range", "reference too long to decode"),
                   ("&#" + "0" * 5000 + "65;", "reference too long to decode", "reference too long to decode"),
                   ("&#x" + "f" * 5000 + ";", "reference out of range", None))
BINARY_KINDS = ("image.png", "font.woff2", "font.otf", "font.ttf", "icon.ico")
MARKUP_KINDS = ("page.html", "page.htm", "image.svg", "feed.xml", "notes.md")
NOT_UTF8 = b"\x89PNG\r\n\x1a\n\xff\xfe\x00\n"
CANNOT_DECODE = "cannot be decoded, so layer 2 cannot read it"
# The residuals of layer 2 that the "Not covered" paragraph of the gate's docstring must name.
LAYER_TWO_RESIDUALS = ("another spelling of a licence", "a term split over 2 lines",
                       "a lookalike character that NFKC does not fold to ASCII, such as a Cyrillic or Greek letter",
                       "text in an image or a font", "text that a script builds or that CSS adds (content values)",
                       "a reference that does not decode in a file outside MARKUP_KINDS",
                       "a generated file outside the build that the tree does not track",
                       "a term with a character inside it that the normalization of layer 2 keeps")
# The "Not covered" paragraph of the gate's docstring, word for word, from its opening words to the end of the
# paragraph, with each run of whitespace as 1 space. The row of BLOCKS named "not covered" names only the merged
# record of #299, which SQUASH_NOT_COVERED pins below, so this pins the gate's paragraph; a change to the paragraph
# updates it here.
GATE_NOT_COVERED = (
    'Not covered: another spelling of a licence, such as one in words without the 3 terms, a term split over 2 '
    'lines, a term with a character inside it that the normalization of layer 2 keeps, such as a hyphen or a '
    'combining mark, or a lookalike character that NFKC does not fold to ASCII, such as a Cyrillic or Greek letter;'
    ' text in an image or a font, which layer 2 skips; text that a script builds or that CSS adds (content values) '
    'when the page is shown, from parts that no 1 tracked line holds whole; a reference that does not decode in a '
    'file outside MARKUP_KINDS, which is left as text; a generated file outside the build that the tree does not '
    'track; untracked and ignored files; the index copy of a file whose work-tree copy differs (in CI they are '
    'equal); a folder or file of the work tree that is a mount point, such as a bind mount over a tracked file, and'
    ' a file that is a hard link, each read where it stands; a folder or file that another process moves out of the'
    ' work tree after the gate opens it, whose bytes the gate reads wherever it is, and refuses only when that '
    'folder or file is not back in its place at the check after the read, since that check sees only where it is '
    'then; the reads of git ls-files, of the repository that git finds from the open root folder, its index and its'
    ' configuration, which can lie outside the work tree; whether a line is a true statement of a licence; whether '
    "the owner of a row is right, which is reviewed prose; and the named exceptions' own lines. A row counts lines "
    'per file, so fixing 1 line and adding another of the same kind in the same file passes.'
)
# The "Not covered" paragraph of SQUASH_TEXT, the merged record of #299, word for word, read as GATE_NOT_COVERED is
# read. That record keeps the text it was merged with, so this never changes.
SQUASH_NOT_COVERED = (
    'Not covered: another spelling of a licence, such as one in words without the 3 terms, a term split over 2 '
    'lines or a lookalike character outside ASCII; untracked and ignored files; the index copy of a file whose '
    'work-tree copy differs (in CI they are equal); a folder or file of the work tree that is a mount point, such '
    'as a bind mount over a tracked file, and a file that is a hard link, each read where it stands; a folder or '
    'file that another process moves out of the work tree after the gate opens it, whose bytes the gate reads '
    'wherever it is, and refuses only when that folder or file is not back in its place at the check after the '
    'read, since that check sees only where it is then; the reads of git ls-files, of the repository that git '
    'finds from the open root folder, its index and its configuration, which can lie outside the work tree; '
    'whether a line is a true statement of a licence; whether the owner of a row is right, which is reviewed '
    "prose; and the named exceptions' own lines. A row counts lines per file, so fixing 1 line and adding another "
    'of the same kind in the same file passes.'
)
# The attributes whose values tools/licence_text.py must read, each as a reading of its own, written out here so
# that the case fails when 1 is taken out of TEXT_ATTRIBUTES.
READ_ATTRIBUTES = ("title", "alt", "aria-label", "aria-description", "aria-placeholder", "aria-valuetext",
                   "aria-roledescription", "aria-braillelabel", "aria-brailleroledescription", "aria-colindextext",
                   "aria-rowindextext", "aria-keyshortcuts", "accesskey", "xlink:title", "alttext", "lquote", "rquote",
                   "open", "close", "separators", "placeholder", "label", "summary", "abbr", "value", "srcdoc")


class LayerTwo(GateCase):
    def undecodable(self, *causes: str, args: tuple = (), out_text: str = "") -> None:
        """Exit 2 and problem lines that are exactly PREFIX and each of causes, in order."""
        self.assertTrue(self.passed_on_built, "the case refuses a change before any run of the gate passed on "
                        "the unchanged repository")
        code, out, err = self.run_gate(*args)
        self.assertEqual(code, 2, f"the gate must refuse this file with exit 2:\n{out}{err}")
        self.assertEqual(err.splitlines(), [PREFIX + cause for cause in causes])
        if out_text:
            self.assertEqual(out, out_text)

    def drop(self, rel: str) -> None:
        self.repo.git("rm", "-q", "-f", "--", rel)

    def test_a_heading_written_with_references_is_a_matching_line(self):
        self.control()
        self.repo.track("page.html", ("<div>\n" + ENCODED_HEADING + "\n</div>\n").encode("utf-8"))
        self.refused("page.html:2: names a licence term and no allowlist row claims it",
                     out_text=PREFIX + "checked: 2 lines in 2 files; 1 problem(s)\n")
        self.repo.add_row("page.html\t1\tkeep\t^" + ENCODED_HEADING + "$")
        self.passes(PREFIX + "checked: 2 lines in 2 files; 0 problem(s)\n")
        self.passes("README.md:1\npage.html:1\ntotal: 2 lines in 2 files\n", "--list")

    def test_lookalikes_spaces_format_characters_and_references_make_a_term(self):
        self.control()
        for text in LAYER_TWO_TERMS:
            with self.subTest(text=text):
                self.repo.track("notes.md", ("x\n" + text + " 4.0\n").encode("utf-8"))
                self.refused("notes.md:2: names a licence term and no allowlist row claims it",
                             out_text=PREFIX + "checked: 2 lines in 2 files; 1 problem(s)\n")

    def test_a_file_that_is_not_utf8_is_refused_unless_of_a_binary_kind(self):
        self.control()
        for name in BINARY_KINDS:
            with self.subTest(kind=name):
                self.repo.track(name, NOT_UTF8)
                self.passes()
                self.passes("README.md:1\ntotal: 1 lines in 1 files\n", "--list")
                self.drop(name)
        for name in ("data.dat", "notes.txt", "page.html", "image.PNG", "image.png.txt"):
            with self.subTest(kind=name):
                self.repo.track(name, NOT_UTF8)
                self.undecodable(f"{name}: {CANNOT_DECODE}: it is not UTF-8",
                                 out_text=PREFIX + "checked: 1 lines in 1 files; 1 problem(s)\n")
                self.undecodable(f"{name}: {CANNOT_DECODE}: it is not UTF-8", args=("--list",),
                                 out_text="README.md:1\ntotal: 1 lines in 1 files\n")
                self.drop(name)
        with self.subTest(kind="a file of a binary kind that is UTF-8"):
            self.repo.track("notes.png", b"Creative&#32;Commons\n")
            self.refused("notes.png:1: names a licence term and no allowlist row claims it",
                         out_text=PREFIX + "checked: 2 lines in 2 files; 1 problem(s)\n")

    def test_a_reference_that_does_not_decode_is_refused_in_markup(self):
        self.control()
        for reference, reason in BAD_REFERENCES:
            for name in MARKUP_KINDS:
                with self.subTest(reference=reference, kind=name):
                    self.repo.track(name, f"ok\nbad {reference} here\n".encode("ascii"))
                    self.undecodable(f"{name}:2: {CANNOT_DECODE}: {reason}",
                                     out_text=PREFIX + "checked: 1 lines in 1 files; 1 problem(s)\n")
                    self.drop(name)
            with self.subTest(reference=reference, kind="notes.txt"):
                self.repo.track("notes.txt", f"ok\nbad {reference} here\n".encode("ascii"))
                self.passes()
                self.drop("notes.txt")

    def test_the_gate_exits_2_without_its_normalizer(self):
        self.control()
        (self.repo.root / "tools" / "licence_text.py").unlink()
        code, out, err = self.run_gate(default_root=True)
        self.assertEqual((code, out, err), (2, "", PREFIX + "tools/licence_text.py cannot be loaded, so layer 2 "
                                            "cannot run: FileNotFoundError\n"))

    def test_the_docstring_names_each_residual_of_layer_2(self):
        text = " ".join(docstring(GATE).split())
        self.assertEqual(text.count("Not covered:"), 1)
        block = text[text.index("Not covered:"):text.index("in the same file passes.")]
        for residual in LAYER_TWO_RESIDUALS:
            with self.subTest(residual=residual):
                self.assertIn(residual, block)

    def test_the_docstring_states_its_not_covered_paragraph_word_for_word(self):
        text = plain(docstring(GATE))
        self.assertEqual(text.count("Not covered:"), 1)
        begin = text.index("Not covered:")
        end = text.index("in the same file passes.", begin) + len("in the same file passes.")
        self.assertEqual(text[begin:end], GATE_NOT_COVERED,
                         "the Not covered paragraph of the gate is not GATE_NOT_COVERED word for word")

    def test_the_record_of_299_states_its_not_covered_paragraph_word_for_word(self):
        text = plain(SQUASH_TEXT.read_text(encoding="utf-8"))
        self.assertEqual(text.count("Not covered:"), 1)
        begin = text.index("Not covered:")
        end = text.index("in the same file passes.", begin) + len("in the same file passes.")
        self.assertEqual(text[begin:end], SQUASH_NOT_COVERED,
                         f"the Not covered paragraph of {SQUASH_TEXT.name} is not SQUASH_NOT_COVERED word for word")

    def test_a_reference_too_long_to_decode_is_refused_in_every_file(self):
        self.control()
        for reference, markup, other in LONG_REFERENCES:
            for name, reason in (("page.html", markup), ("notes.txt", other)):
                with self.subTest(reference=reference[:4] + reference[-3:], kind=name):
                    self.repo.track(name, f"ok\nbad {reference} here\n".encode("ascii"))
                    if reason is None:
                        self.passes()
                    else:
                        self.undecodable(f"{name}:2: {CANNOT_DECODE}: {reason}",
                                         out_text=PREFIX + "checked: 1 lines in 1 files; 1 problem(s)\n")
                    self.drop(name)
        with self.subTest(reference="an A with 4300 digits, the most that int() converts"):
            self.repo.track("page.html", ("ok\n&#" + "0" * 4298 + "65;\n").encode("ascii"))
            self.passes()

    def test_the_reader_refuses_a_reference_too_long_for_its_parser(self):
        # read_page() checks every reference before the parse, so the check is set aside here to show that the
        # parser's own decoding, of a text node, an attribute value and a CDATA section, fails closed as well.
        keep = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec = importlib.util.spec_from_file_location("licence_text_copy", NORMALIZER)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = keep
        long = "&#" + "0" * 5000 + "65;"
        with self.assertRaises(module.TextError) as raised:
            module.check_references(long)
        self.assertEqual(raised.exception.reason, "reference too long to decode")
        module.check_references = lambda text: None
        for page in (f"<p>{long}</p>", f'<p title="{long}">x</p>', f"<p><![CDATA[{long}]]></p>"):
            with self.subTest(page=page[:12]):
                with self.assertRaises(module.TextError) as raised:
                    module.read_page(page)
                self.assertEqual(raised.exception.reason, "reference too long to decode")

    def normalizer_copy(self):
        """A copy of tools/licence_text.py of its own, loaded without writing bytecode, which a case may change."""
        keep = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec = importlib.util.spec_from_file_location("licence_text_copy", NORMALIZER)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = keep
        return module

    def test_the_reader_refuses_a_reference_too_long_for_its_parser_at_the_end_of_the_page(self):
        # The page ends in the reference, with text after it and no closing tag, so the parser keeps that text in its
        # buffer after feed() and decodes it only in close(). The check before the parse is set aside, as above.
        module = self.normalizer_copy()
        module.check_references = lambda text: None
        with self.assertRaises(module.TextError) as raised:
            module.read_page("<p>x</p>&#" + "0" * 5000 + "65; tail &amp")
        self.assertEqual(raised.exception.reason, "reference too long to decode")

    def test_the_reader_reads_each_text_attribute_on_its_own(self):
        module = self.normalizer_copy()
        for name in READ_ATTRIBUTES:
            with self.subTest(attribute=name):
                reader = module.read_page(f'<p class="x" {name}="Creative Commons">x</p>')
                self.assertIn(module.Reading("attribute", f"p.x[1]@{name}", 1, "Creative Commons"), reader.readings)

    def test_a_problem_of_layer_2_shows_no_text_of_the_file(self):
        self.control()
        secret = "Secret words"
        self.repo.track("page.md", f"{secret} &#0; {secret}\n".encode("ascii"))
        self.repo.track("data.dat", secret.encode("ascii") + b"\xff\n")
        code, out, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertNotIn(secret, out + err)
        self.assertEqual(err.splitlines(), [PREFIX + f"data.dat: {CANNOT_DECODE}: it is not UTF-8",
                                            PREFIX + f"page.md:1: {CANNOT_DECODE}: reference to zero"])


class RepeatedText(unittest.TestCase):
    """Each block and paragraph that a row of BLOCKS or PARAGRAPHS names is the same, word for word, in
    every text that states it, and the squash message that the caller names equals SQUASH_TEXT byte for
    byte."""

    def paragraph(self, name: str, source: str, raw: str, start: str, markdown: bool = False) -> str:
        """The whole paragraph of raw that starts with start, which must occur once in raw, made plain."""
        count = plain(raw, markdown).count(start)
        self.assertEqual(count, 1,
                         f"{source}: the opening words of {name}, {start!r}, occur {count} times, not once")
        starting = [plain(part, markdown) for part in paragraphs(raw) if plain(part, markdown).startswith(start)]
        self.assertEqual(len(starting), 1, f"{source}: no paragraph starts with the opening words of {name}, "
                         f"{start!r}")
        return starting[0]

    def pieces(self, source: str, raw: str, markdown: bool = False, kind: str | None = None) -> dict:
        """{name: block or paragraph} for each row that names kind as a tracked text, or for every row
        when kind is None, as a text for review states them all."""
        text = plain(raw, markdown)
        found = {}
        for name, start, end, sources in BLOCKS:
            if kind is None or kind in sources:
                found[name] = self.block(name, source, text, start, end)
        for name, start, sources in PARAGRAPHS:
            if kind is None or kind in sources:
                found[name] = self.paragraph(name, source, raw, start, markdown)
        return found

    def block(self, name: str, source: str, text: str, start: str, end: str) -> str:
        count = text.count(start)
        self.assertEqual(count, 1,
                         f"{source}: the opening words of {name}, {start!r}, occur {count} times, not once")
        begin = text.index(start)
        close = text.find(end, begin + len(start))
        self.assertNotEqual(close, -1, f"{source}: {name} has no closing words {end!r} after {start!r}")
        return text[begin:close + len(end)]

    def same(self, name: str, copies: dict) -> None:
        (first, reference), *others = copies.items()
        for source, copy in others:
            if copy != reference:
                words, theirs = reference.split(), copy.split()
                at = next((i for i, pair in enumerate(zip(words, theirs)) if pair[0] != pair[1]),
                          min(len(words), len(theirs)))
                self.fail(f"{name} differs between {first} and {source} at word {at + 1}: "
                          f"{' '.join(words[at:at + 8])!r} against {' '.join(theirs[at:at + 8])!r}")

    def tracked_blocks(self) -> dict:
        """{name: {text: block or paragraph}} for the 3 tracked texts: the 2 docstrings and SQUASH_TEXT."""
        texts = {"gate": ("the docstring of " + GATE.name, docstring(GATE)),
                 "tests": ("the docstring of " + SELF.name, docstring(SELF)),
                 "squash": (SQUASH_TEXT.name, SQUASH_TEXT.read_text(encoding="utf-8"))}
        copies = {}
        for kind, (source, raw) in texts.items():
            for name, piece in self.pieces(source, raw, kind=kind).items():
                copies.setdefault(name, {})[source] = piece
        return copies

    def test_each_block_is_the_same_in_the_tracked_texts(self):
        names = [row[0] for row in BLOCKS + PARAGRAPHS]
        self.assertEqual(len(names), len(set(names)), "2 rows of BLOCKS and PARAGRAPHS have the same name")
        for name, copies in self.tracked_blocks().items():
            with self.subTest(block=name):
                self.same(name, copies)

    def named_text(self, option: str) -> tuple:
        """(path, bytes) of the text for review that the caller named with option. The case skips when the
        caller named no text, and this decision reads no file; once named, the text is read, and the case
        fails, naming the option, the path and what it found, when the path is absent, is not a regular file
        once opened, or cannot be read."""
        if NAMED_TEXTS is None:
            self.skipTest(f"{option} is not compared, since the caller named no text for review; to compare both, "
                          "run the suite with --description PATH --squash PATH")
        path = NAMED_TEXTS[option]
        found, data = None, b""
        try:
            # A symbolic link is followed, so a dangling one is absent; O_NONBLOCK opens a FIFO without
            # waiting, so that the check below refuses it.
            descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        except FileNotFoundError:
            found = "is absent"
        except OSError as error:
            found = f"cannot be read: {type(error).__name__}"
        else:
            try:
                if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                    found = "is not a regular file"
                else:
                    with open(descriptor, "rb", closefd=False) as handle:
                        data = handle.read()
            except OSError as error:
                found = f"cannot be read: {type(error).__name__}"
            finally:
                os.close(descriptor)
        if found is not None:
            self.fail(f"{option} {path} {found}")
        return path, data

    def test_each_block_is_the_same_in_the_texts_for_review(self):
        for option, markdown in (("--description", True), ("--squash", False)):
            with self.subTest(text=option):
                path, data = self.named_text(option)
                source = f"{option} {path}"
                try:
                    text = data.decode("utf-8")
                except UnicodeDecodeError as error:
                    text, start = None, error.start
                if text is None:
                    self.fail(f"{source} is not UTF-8 at byte {start + 1}")
                found = self.tracked_blocks()
                if markdown:
                    # The description is the body of the pull request, from the third line of its file: all
                    # after its second line feed, since a line ends only at a line feed, never at a form feed
                    # or another end of a line for str.splitlines.
                    text = "".join(text.split("\n", 2)[2:])
                for name, piece in self.pieces(source, text, markdown).items():
                    copies = dict(found[name])
                    copies[source] = piece
                    self.same(name, copies)

    def test_squash_message_equals_its_committed_copy(self):
        path, data = self.named_text("--squash")
        committed = SQUASH_TEXT.read_bytes()
        # Compared as bytes, never decoded.
        if data != committed:
            at = next((i for i, pair in enumerate(zip(data, committed)) if pair[0] != pair[1]),
                      min(len(data), len(committed)))
            self.fail(f"--squash {path} differs from {SQUASH_TEXT.relative_to(HERE.parent)}: {len(data)} bytes "
                      f"against {len(committed)}, the first difference at byte {at + 1}")


# The texts and rows on which TextRules runs the cases of RepeatedText, by path from the root of a
# temporary folder: a block that the gate's docstring and the squash message state, a paragraph that
# the test docstring and the squash message state, each with other line breaks in each text, and in
# PR-BODY.md backticks and the block's opening words in its first line, which is not read.
RULE_TEXTS = {
    "tools/gate.py": '"""Lead of the gate.\n\nOpen words of the block run\nto its close words.\n"""\n',
    "tools/tests.py": '"""Lead of the tests.\n\nPara words start this paragraph\nand end it here.\n"""\n',
    ".github/squash/287.txt": ("Title of the squash (#287)\n\nOpen words of the block run to its close words.\n\n"
                               "Para words start this paragraph and end\nit here.\n"),
    "PR-BODY.md": ("Open words in a title\n\nOpen words of the `block` run to\nits close words.\n\n"
                   "Para words start `this` paragraph\nand end it here.\n"),
    "SQUASH-MSG": ("Title of the squash (#287)\n\nOpen words of the block run to its close words.\n\n"
                   "Para words start this paragraph and end\nit here.\n"),
}
RULE_BLOCKS = (("the block", "Open words", "close words.", ("gate", "squash")),)
RULE_PARAGRAPHS = (("the paragraph", "Para words", ("tests", "squash")),)
TEXT_CASES = ("test_each_block_is_the_same_in_the_tracked_texts",
              "test_each_block_is_the_same_in_the_texts_for_review",
              "test_squash_message_equals_its_committed_copy")
PASSES, FAILS, ERRS = ("pass", ()), ("fail", ()), ("error", ())
# The texts for review that a run of TextRules names, as the caller would with --description and --squash,
# unless its row says otherwise: by path from the root of the temporary folder.
ROOT_TEXTS = ("PR-BODY.md", "SQUASH-MSG")
# The outcomes when the caller names no text for review: the 2 cases that read one skip each text and say why.
NOT_NAMED = ("{} is not compared, since the caller named no text for review; to compare both, run the suite with "
             "--description PATH --squash PATH")
UNNAMED_SKIPS = [PASSES, ("pass", (NOT_NAMED.format("--description"), NOT_NAMED.format("--squash"))),
                 ("pass", (NOT_NAMED.format("--squash"),))]
# Unknown options close to 1 of the 2: a longer name, also in the --option=PATH form, a prefix, another letter
# case and a single hyphen. Each ends the parse, as any other argument for unittest does.
CLOSE_OPTIONS = ("--squash-x", "--descriptionx", "--squash-x=s.txt", "--squ", "--desc", "--Squash", "-squash")
# The kinds of line of the 64 shapes of the grid of PR-BODY.md texts, each with no line feed: an empty line, a
# title that holds the block's opening words, the block on 1 line, and other words with a form feed, where
# str.splitlines would end a line but the description does not. The rows of each other line end are built
# from line_ends.
GRID_LINES = {"empty": "", "title": "Open words in a title",
              "block": "Open words of the `block` run to its close words.", "other": "Other words\x0cof a line"}


def line_ends() -> list:
    """Each line end of str.splitlines but the line feed, found by testing it and not listed by hand: every
    character at which str.splitlines ends a line, and every pair of those characters or the line feed that
    it ends as 1 line, in the order of their code points."""
    ends = [chr(point) for point in range(0x110000)
            if chr(point) != "\n" and len(f"a{chr(point)}b".splitlines()) == 2]
    return ends + [first + second for first in ends + ["\n"] for second in ends + ["\n"]
                   if len(f"a{first}{second}b".splitlines()) == 2]


def code_points(text: str) -> str:
    """The code points of text, such as U+000D U+000A."""
    return " ".join(f"U+{ord(char):04X}" for char in text)


def description_by_hand(text: str) -> str:
    """The description of a PR-BODY.md text by the rule alone, counted here character by character and
    independent of the code that the suite runs: all after the second line feed, and empty when there are
    fewer than 2."""
    feeds = 0
    for at, char in enumerate(text):
        if char == "\n":
            feeds += 1
            if feeds == 2:
                return text[at + 1:]
    return ""


def description_grid() -> dict:
    """{name: (PR-BODY.md text, outcomes)} for the grid, run with the block as the only row: every shape of
    the first 3 lines, each a kind of GRID_LINES and each ended by a line feed, followed by the block on a
    fourth line; texts of 0, 1, 2 and 3 line feeds in all, with the block in each line in turn and every
    other line empty or of other words; and for each line end of line_ends, 2 texts with other words that hold
    it: in the first line, followed by the block, an empty line and the block, and in the second line, after a
    title and before the block's opening words, followed by the block. In each of the 2, a reader that also
    ended a line at that line end would start the description at another place, where it holds the block's
    opening words twice, but for the carriage return then line feed, which ends with a line feed, so that a
    reader that ends a line at that pair starts the description where the rule does. With the block as the
    only row and these kinds of line, the case that compares a text passes exactly when the description holds
    the block's opening words once and the block whole; the other 2 cases read no PR-BODY.md and pass."""
    rows = {}
    for first, second, third in ((a, b, c) for a in GRID_LINES for b in GRID_LINES for c in GRID_LINES):
        rows[f"lines 1 to 3 {first}, {second} and {third}, then the block"] = "".join(
            GRID_LINES[kind] + "\n" for kind in (first, second, third, "block"))
    for feeds in range(4):
        for at in range(feeds + 1):
            for filler in ("empty", "other"):
                kinds = [filler] * (feeds + 1)
                kinds[at] = "block"
                rows.setdefault(f"{feeds} line feed{'s' * (feeds > 1)}, the block in line {at + 1} of {feeds + 1}, "
                                f"other lines {filler}" if feeds else "no line feed, the block in the only line",
                                "\n".join(GRID_LINES[kind] for kind in kinds))
    block = GRID_LINES["block"]
    # The first line of a line-end row starts with words that no kind of GRID_LINES starts with, so the row
    # for the form feed is no shape row with other words in its first line.
    for end in line_ends():
        rows[f"the line end {code_points(end)} in line 1, then the block, an empty line and the block"] = (
            f"More words{end}of a line\n{block}\n\n{block}\n")
        rows[f"the line end {code_points(end)} in line 2, after a title, then the block"] = (
            f"A title\nOther words{end}Open words in a line\n{block}\n")
    grid = {}
    for name, text in rows.items():
        description = description_by_hand(text)
        kept = description.count("Open words") == 1 and GRID_LINES["block"] in description
        grid[name] = (text, [PASSES, PASSES if kept else FAILS, PASSES])
    return grid


def repeats(paths: dict) -> list:
    """(change, option, arguments) for each option given twice, in each ordered pair of its 2 forms, with the
    other option between the 2 copies; paths is {option: path}."""
    forms = {"spaced": lambda option: (option, paths[option]), "=": lambda option: (f"{option}={paths[option]}",)}
    found = []
    for option in REVIEW_OPTIONS:
        (other,) = (name for name in REVIEW_OPTIONS if name != option)
        for first, second in (("spaced", "spaced"), ("spaced", "="), ("=", "spaced"), ("=", "=")):
            found.append((f"{option} given twice, {first} then {second}", option,
                          (*forms[first](option), other, paths[other], *forms[second](option))))
    return found


class Link:
    """A symbolic link to target, in place of a text that TextRules writes."""

    def __init__(self, target: str):
        self.target = target


class TextRules(unittest.TestCase):
    """The cases of RepeatedText, run on texts and rows of their own, keep the rules that the module
    docstring names for TextRules."""

    def outcomes(self, texts: dict, blocks: tuple = RULE_BLOCKS, paragraphs: tuple = RULE_PARAGRAPHS,
                 squash: str = ".github/squash/287.txt", messages: bool = False,
                 named: tuple | None = ROOT_TEXTS) -> list:
        """(outcome, skip reasons) of each case of RepeatedText, run in this process on texts, where None
        leaves a text out, bytes are written as they are and a Link is a symbolic link, on blocks and
        paragraphs, with SQUASH_TEXT bound to squash, and with the 2 paths of named, each written after the
        temporary folder and a separator as given, as the texts that the caller names with --description and
        --squash, or with no text named when named is None. When messages, each also has the message of each of
        its failures, in order, with the temporary folder left out of each path. No git runs, and the folder is
        no repository."""

        def write(path: Path, text) -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(text, Link):
                path.symlink_to(text.target)
            elif isinstance(text, bytes):
                path.write_bytes(text)
            else:
                path.write_text(text, encoding="utf-8")

        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "tools").mkdir()
            for rel, text in texts.items():
                if text is not None:
                    write(base / rel, text)
            # Joined as text, not as a Path, so that ./, a doubled slash and a trailing slash in rel reach the case.
            chosen = (None if named is None
                      else {option: f"{base}{os.sep}{rel}" for option, rel in zip(REVIEW_OPTIONS, named)})
            found = []
            with mock.patch.multiple(sys.modules[__name__], HERE=base / "tools", GATE=base / "tools" / "gate.py",
                                     SELF=base / "tools" / "tests.py", SQUASH_TEXT=base / squash,
                                     NAMED_TEXTS=chosen, BLOCKS=blocks, PARAGRAPHS=paragraphs):
                for name in TEXT_CASES:
                    result = unittest.TestResult()
                    RepeatedText(name).run(result)
                    outcome = "error" if result.errors else "fail" if result.failures else "pass"
                    found.append((outcome, tuple(sorted(reason for _, reason in result.skipped))))
                    if messages:
                        found[-1] += (tuple(trace.rstrip("\n").rsplit("\n", 1)[-1].removeprefix("AssertionError: ")
                                            .replace(f"{base}{os.sep}", "") for _, trace in result.failures),)
        return found

    def test_the_text_cases_keep_their_rules(self):
        self.assertIn(("the text cases", "3 cases, in RepeatedText,", ("tests", "squash")), PARAGRAPHS,
                      "no row of PARAGRAPHS names the paragraph that states the text cases")
        # The control: every case passes on the texts as written, named as the caller names them.
        with self.subTest(change="the texts as written"):
            self.assertEqual(self.outcomes(RULE_TEXTS), [PASSES, PASSES, PASSES])

        def changed(rel: str, old: str, new: str, *more: str, texts: dict = RULE_TEXTS) -> dict:
            texts = dict(texts)
            for name in (rel, *more):
                self.assertEqual(texts[name].count(old), 1, (name, old))
                texts[name] = texts[name].replace(old, new)
            return texts

        damaged = changed("SQUASH-MSG", "of the block", "of a block", texts=changed("PR-BODY.md", "it here.", "it there."))
        changes = {
            "a word of a block differs": (changed("tools/gate.py", "of the block", "of a block"),
                                          [FAILS, FAILS, PASSES]),
            # Each text for review: a word of a block, a word inside a paragraph and the last word of a
            # paragraph, so each kind of piece is compared in each text; SQUASH-MSG also fails the byte
            # comparison. The 2 cases that compare words compare only the pieces that a row names, so a
            # word changed outside them, such as in the first line of PR-BODY.md, fails neither; the byte
            # comparison reads SQUASH-MSG and .github/squash/287.txt whole, so a word changed anywhere in 1
            # of them, and not in the other, fails it.
            "a word of a block differs in a text for review": (
                changed("PR-BODY.md", "of the `block`", "of a `block`"), [PASSES, FAILS, PASSES]),
            "a word of a block differs in SQUASH-MSG": (
                changed("SQUASH-MSG", "of the block", "of a block"), [PASSES, FAILS, FAILS]),
            "a word inside a paragraph differs in SQUASH-MSG": (
                changed("SQUASH-MSG", "this paragraph", "that paragraph"), [PASSES, FAILS, FAILS]),
            "the last word of a paragraph differs in SQUASH-MSG": (
                changed("SQUASH-MSG", "it here.", "it there."), [PASSES, FAILS, FAILS]),
            "the last word of a paragraph differs in a tracked text": (
                changed("tools/tests.py", "it here.", "it there."), [FAILS, FAILS, PASSES]),
            "the last word of a paragraph differs in a text for review": (
                changed("PR-BODY.md", "it here.", "it there."), [PASSES, FAILS, PASSES]),
            # A word inside a paragraph, which leaves its opening words and its last word as they were.
            "a word inside a paragraph differs in a tracked text": (
                changed("tools/tests.py", "this paragraph", "that paragraph"), [FAILS, FAILS, PASSES]),
            "a word inside a paragraph differs in a text for review": (
                changed("PR-BODY.md", "`this` paragraph", "`that` paragraph"), [PASSES, FAILS, PASSES]),
            "a text for review lacks a block": (
                changed("PR-BODY.md", "Open words of the `block` run to\nits close words.\n\n", ""),
                [PASSES, FAILS, PASSES]),
            # 2 form feeds in the first line of PR-BODY.md, where str.splitlines would end 2 more lines, so a
            # reader that counted lines so would take the block's opening words there into the body.
            "2 form feeds in the first line of a text for review": (
                changed("PR-BODY.md", "Open words in a title", "A\x0ctitle\x0cOpen words in a title"),
                [PASSES, PASSES, PASSES]),
            # The block's opening words in the second line of PR-BODY.md, which is not empty, so a reader
            # that took the body from the second line, not the third, would read them twice.
            "the block's opening words in the second line of a text for review": (
                changed("PR-BODY.md", "Open words in a title\n\n", "Open words in a title\nOpen words in a line\n\n"),
                [PASSES, PASSES, PASSES]),
            # The block's opening words in the third line of PR-BODY.md, after a second line that is not empty
            # and holds none of them, so a reader that took the body from after the first empty line, not from
            # the third line, would lack the block.
            "the block's opening words in the third line of a text for review, after a second line": (
                changed("PR-BODY.md", "Open words in a title\n\n", "Open words in a title\nA second line\n"),
                [PASSES, PASSES, PASSES]),
            "opening words occur twice": (changed("tools/gate.py", '\n"""\n', '\n\nOpen words again.\n"""\n'),
                                          [FAILS, FAILS, PASSES]),
            # The opening words of a paragraph again, in a paragraph that they do not start, so the paragraph
            # that they start is as it was and only the rule that they occur once fails.
            "opening words of a paragraph occur twice in a tracked text": (
                changed("tools/tests.py", '\n"""\n', '\n\nThen Para words again.\n"""\n'), [FAILS, FAILS, PASSES]),
            "opening words of a paragraph occur twice in a text for review": (
                changed("PR-BODY.md", "it here.\n", "it here.\n\nThen Para words again.\n"), [PASSES, FAILS, PASSES]),
            "opening words do not start their paragraph": (
                changed("tools/tests.py", "Para words", "So Para words", ".github/squash/287.txt", "PR-BODY.md",
                        "SQUASH-MSG"), [FAILS, FAILS, PASSES]),
            "SQUASH-MSG gains 1 byte": (changed("SQUASH-MSG", "it here.\n", "it here. \n"), [PASSES, PASSES, FAILS]),
            "the gate's docstring is not there": (dict(RULE_TEXTS, **{"tools/gate.py": None}), [ERRS, ERRS, PASSES]),
            "the test docstring is not there": (dict(RULE_TEXTS, **{"tools/tests.py": None}), [ERRS, ERRS, PASSES]),
            "the squash message is not there": (dict(RULE_TEXTS, **{".github/squash/287.txt": None}),
                                                [ERRS, ERRS, ERRS]),
            # The texts of another change, named: no block or paragraph of these rows is in them.
            "the texts of another change are named": (
                dict(RULE_TEXTS, **{"PR-BODY.md": "Another title\n\nOther words of another change.\n",
                                    "SQUASH-MSG": "Another title (#288)\n\nOther words of another change.\n"}),
                [PASSES, FAILS, FAILS]),
        }
        for change, (texts, wanted) in changes.items():
            with self.subTest(change=change):
                self.assertEqual(self.outcomes(texts), wanted)
        with self.subTest(change="2 rows have the same name"):
            self.assertEqual(self.outcomes(RULE_TEXTS, RULE_BLOCKS + RULE_BLOCKS), [FAILS, PASSES, PASSES])
        with self.subTest(change="2 rows of PARAGRAPHS have the same name"):
            self.assertEqual(self.outcomes(RULE_TEXTS, paragraphs=RULE_PARAGRAPHS + RULE_PARAGRAPHS),
                             [FAILS, PASSES, PASSES])
        # PR-BODY.md with 1 line feed, the block in its second line, and with none, the block in its only line,
        # each with the block as the only row: the description, from the third line, is empty and lacks the
        # block, so a reader that took the last line as the body would pass, and one that took the third line
        # by its index would end in an error.
        with self.subTest(change="a text for review has 1 line feed, the block in its second line"):
            self.assertEqual(self.outcomes(dict(RULE_TEXTS, **{
                "PR-BODY.md": "Open words in a title\nOpen words of the `block` run to its close words."}),
                paragraphs=()), [PASSES, FAILS, PASSES])
        with self.subTest(change="a text for review has no line feed, the block in its only line"):
            self.assertEqual(self.outcomes(dict(RULE_TEXTS, **{
                "PR-BODY.md": "Open words of the `block` run to its close words."}), paragraphs=()),
                [PASSES, FAILS, PASSES])
        # The line ends of the grid are those of str.splitlines but the line feed: the carriage return, the
        # carriage return then line feed, the vertical tab, the form feed, U+001C to U+001E, U+0085, U+2028 and
        # U+2029, all 10, so a later Python whose str.splitlines ends a line at another fails here.
        with self.subTest(change="the line ends of the grid"):
            ends = line_ends()
            self.assertEqual([code_points(end) for end in ends],
                             ["U+000B", "U+000C", "U+000D", "U+001C", "U+001D", "U+001E", "U+0085", "U+2028",
                              "U+2029", "U+000D U+000A"])
            for end in ends:
                self.assertEqual(f"a{end}b".splitlines(), ["a", "b"], code_points(end))
        # The grid of PR-BODY.md texts, with the block as the only row: each outcome is worked out by
        # description_by_hand from the rule alone, so a reader that started the description at another line
        # feed, counted lines after leading empty lines or also ended a line at any line end of str.splitlines
        # but the line feed, the carriage return then line feed aside, fails some text of it. Each row has a
        # text of its own, so a count of the grid's rows is also a count of its texts.
        grid = description_grid()
        with self.subTest(change="grid: each row has a text of its own"):
            self.assertEqual(len({text for text, _ in grid.values()}), len(grid))
        for change, (text, wanted) in grid.items():
            with self.subTest(change=f"grid: {change}"):
                self.assertEqual(self.outcomes(dict(RULE_TEXTS, **{"PR-BODY.md": text}), paragraphs=()), wanted)

        # No text named: each case that reads a text for review skips it and says why, whatever the root and
        # .github/squash hold, as in CI, which holds no text for review, and in a review export of another
        # change. Each row but the first 2 holds damaged texts at the root, a word of a block changed in
        # SQUASH-MSG and the last word of a paragraph in PR-BODY.md, so a case that read them would fail.
        number = "1" * 301
        unnamed = {
            "no text for review is at the root": dict(RULE_TEXTS, **{"PR-BODY.md": None, "SQUASH-MSG": None}),
            "the texts as written are at the root": RULE_TEXTS,
            "damaged texts are at the root": damaged,
            "damaged texts with (#288) beside a .github/squash/288.txt equal to SQUASH-MSG": dict(
                changed("SQUASH-MSG", "(#287)", "(#288)", texts=damaged),
                **{".github/squash/288.txt": changed("SQUASH-MSG", "(#287)", "(#288)", texts=damaged)["SQUASH-MSG"]}),
            "damaged texts with (#288) beside a symbolic link at .github/squash/288.txt to SQUASH-MSG": dict(
                changed("SQUASH-MSG", "(#287)", "(#288)", texts=damaged),
                **{".github/squash/288.txt": Link("../../SQUASH-MSG")}),
            "damaged texts with (#288) beside a symbolic link at .github/squash to a folder that holds 288.txt": dict(
                {rel: text for rel, text in changed("SQUASH-MSG", "(#287)", "(#288)", texts=damaged).items()
                 if rel != ".github/squash/287.txt"},
                **{"squash/287.txt": RULE_TEXTS[".github/squash/287.txt"],
                   "squash/288.txt": changed("SQUASH-MSG", "(#287)", "(#288)", texts=damaged)["SQUASH-MSG"],
                   ".github/squash": Link("../squash")}),
            "damaged texts with a number of 301 digits": changed("SQUASH-MSG", "(#287)", f"(#{number})",
                                                                 texts=damaged),
        }
        for change, texts in unnamed.items():
            with self.subTest(change=change, named=None):
                self.assertEqual(self.outcomes(texts, named=None), UNNAMED_SKIPS)
        with self.subTest(change="the squash message and the texts for review are not there", named=None):
            # The skip comes before any tracked text is read.
            self.assertEqual(self.outcomes(dict(RULE_TEXTS, **{".github/squash/287.txt": None, "PR-BODY.md": None,
                                                               "SQUASH-MSG": None}), named=None),
                             [ERRS, *UNNAMED_SKIPS[1:]])

        def difference(ours, theirs, squash: str = ".github/squash/287.txt") -> str:
            """The message of the byte comparison when the named SQUASH-MSG holds ours and squash holds theirs."""
            ours, theirs = (text.encode("utf-8") if isinstance(text, str) else text for text in (ours, theirs))
            return (f"--squash SQUASH-MSG differs from {squash}: {len(ours)} bytes against {len(theirs)}, the first "
                    f"difference at byte {len(os.path.commonprefix([ours, theirs])) + 1}")

        # Named: this change's texts, bound to .github/squash/299.txt, each with SQUASH-MSG changed in a way
        # that no word comparison sees, so the byte comparison alone must fail, naming the first byte that
        # differs; and with a damaged block or paragraph, which the word comparison fails as well. A first
        # line that names another change gets no skip, also beside a squash message of that number equal to
        # SQUASH-MSG.
        own = {rel: text.replace("(#287)", "(#299)") for rel, text in RULE_TEXTS.items()}
        own[".github/squash/299.txt"] = own.pop(".github/squash/287.txt")
        own_squash = own["SQUASH-MSG"]
        own_rest = own_squash.split("\n", 1)[1]
        subjects = {
            "SQUASH-MSG ends its first line with (#2990)": dict(own, **{"SQUASH-MSG": own_squash.replace("(#299)",
                                                                                                         "(#2990)")}),
            "SQUASH-MSG ends its first line with (#29)": dict(own, **{"SQUASH-MSG": own_squash.replace("(#299)",
                                                                                                       "(#29)")}),
            "SQUASH-MSG ends its first line with (#298) beside a .github/squash/298.txt equal to it": dict(
                own, **{"SQUASH-MSG": own_squash.replace("(#299)", "(#298)"),
                        ".github/squash/298.txt": own_squash.replace("(#299)", "(#298)")}),
            "SQUASH-MSG ends its lines with CRLF": dict(own, **{"SQUASH-MSG": own_squash.replace("\n", "\r\n")}),
            "the first line of SQUASH-MSG is empty": dict(own, **{"SQUASH-MSG": "\n" + own_rest}),
        }
        with self.subTest(change="this change's texts", squash=".github/squash/299.txt"):
            self.assertEqual(self.outcomes(own, squash=".github/squash/299.txt", messages=True),
                             [("pass", (), ())] * 3)
        for change, texts in subjects.items():
            with self.subTest(change=change, squash=".github/squash/299.txt"):
                self.assertEqual(self.outcomes(texts, squash=".github/squash/299.txt", messages=True),
                                 [("pass", (), ()), ("pass", (), ()),
                                  ("fail", (), (difference(texts["SQUASH-MSG"], own_squash,
                                                           ".github/squash/299.txt"),))])
        for change, texts in {"a word of a block differs in SQUASH-MSG": changed("SQUASH-MSG", "of the block",
                                                                                 "of a block", texts=own),
                              "a word of a paragraph differs in SQUASH-MSG": changed("SQUASH-MSG", "this paragraph",
                                                                                     "that paragraph", texts=own)}.items():
            with self.subTest(change=change, squash=".github/squash/299.txt"):
                self.assertEqual(self.outcomes(texts, squash=".github/squash/299.txt"), [PASSES, FAILS, FAILS])

        # The byte comparison, on SQUASH-MSG and .github/squash/287.txt: the same length with the first, the
        # second, a middle or the last byte changed; SQUASH-MSG without the last byte or with 1 more; and 2
        # texts that differ only in bytes that are not UTF-8, which decoding with replacement would make equal.
        text = RULE_TEXTS["SQUASH-MSG"]
        middle = len(text) // 2
        pairs = {
            "the first byte differs": ("X" + text[1:], text),
            "the second byte alone differs": (text[0] + "X" + text[2:], text),
            "a middle byte differs": (text[:middle] + ("X" if text[middle] != "X" else "Y") + text[middle + 1:], text),
            "the last byte differs": (text[:-1] + "X", text),
            "SQUASH-MSG lacks the last byte": (text[:-1], text),
            "SQUASH-MSG has 1 byte more at its end": (text + "\n", text),
            "the 2 differ only in bytes that are not UTF-8": (text.encode() + b"\xfe\n", text.encode() + b"\xff\n"),
        }
        for change, (ours, theirs) in pairs.items():
            with self.subTest(change=change):
                self.assertEqual(self.outcomes(dict(RULE_TEXTS, **{"SQUASH-MSG": ours, ".github/squash/287.txt": theirs}),
                                               messages=True)[2], ("fail", (), (difference(ours, theirs),)))

        # A named path that cannot give a text fails, naming the option, the path as given and what was found;
        # it is never skipped. A symbolic link to a text is read through it. A FIFO, which a run that waited on
        # it would never end, is named in a run of the suite as a script, in the case below.
        held = dict(RULE_TEXTS, **{"held/notes.txt": "held\n", "dangling": Link("missing"), "linked": Link("SQUASH-MSG"),
                                   "device": Link(os.devnull)})
        passed = ("pass", (), ())
        paths = {
            "the named description is absent": (dict(held, **{"PR-BODY.md": None}), ROOT_TEXTS,
                                                [passed, ("fail", (), ("--description PR-BODY.md is absent",)), passed]),
            "both named texts are absent": (dict(held, **{"PR-BODY.md": None, "SQUASH-MSG": None}), ROOT_TEXTS,
                                            [passed, ("fail", (), ("--description PR-BODY.md is absent",
                                                                   "--squash SQUASH-MSG is absent")),
                                             ("fail", (), ("--squash SQUASH-MSG is absent",))]),
            "the named squash message is a folder": (held, ("PR-BODY.md", "held"),
                                                     [passed, ("fail", (), ("--squash held is not a regular file",)),
                                                      ("fail", (), ("--squash held is not a regular file",))]),
            "the named squash message is a symbolic link to a character device": (
                held, ("PR-BODY.md", "device"), [passed, ("fail", (), ("--squash device is not a regular file",)),
                                                 ("fail", (), ("--squash device is not a regular file",))]),
            "the named paths hold ./, a doubled slash and a slash after a file": (
                dict(held, **{"PR-BODY.md": None}), ("./PR-BODY.md", ".//SQUASH-MSG/"),
                [passed, ("fail", (), ("--description ./PR-BODY.md is absent",
                                       "--squash .//SQUASH-MSG/ cannot be read: NotADirectoryError")),
                 ("fail", (), ("--squash .//SQUASH-MSG/ cannot be read: NotADirectoryError",))]),
            "the named squash message is a dangling symbolic link": (
                held, ("PR-BODY.md", "dangling"), [passed, ("fail", (), ("--squash dangling is absent",)),
                                                   ("fail", (), ("--squash dangling is absent",))]),
            "the named description is below a file": (
                held, ("PR-BODY.md/below", "SQUASH-MSG"),
                [passed, ("fail", (), ("--description PR-BODY.md/below cannot be read: NotADirectoryError",)), passed]),
            "the named description is not UTF-8": (
                dict(held, **{"PR-BODY.md": b"\xff" + RULE_TEXTS["PR-BODY.md"].encode()}), ROOT_TEXTS,
                [passed, ("fail", (), ("--description PR-BODY.md is not UTF-8 at byte 1",)), passed]),
            "the named squash message is a symbolic link to SQUASH-MSG": (held, ("PR-BODY.md", "linked"),
                                                                          [passed] * 3),
            "the squash message and the texts for review are not there": (
                dict(held, **{".github/squash/287.txt": None, "PR-BODY.md": None, "SQUASH-MSG": None}), ROOT_TEXTS,
                [("error", (), ()), ("fail", (), ("--description PR-BODY.md is absent", "--squash SQUASH-MSG is absent")),
                 ("fail", (), ("--squash SQUASH-MSG is absent",))]),
        }
        for change, (texts, named, wanted) in paths.items():
            with self.subTest(change=change, named=named):
                self.assertEqual(self.outcomes(texts, messages=True, named=named), wanted)

    def test_the_options_are_taken_only_at_the_start(self):
        # review_arguments called directly: the exact named and rest that it returns, or the 1 line of its
        # refusal, written out here apart from the code, so a change to either fails.
        def hyphen(option: str) -> str:
            return (f"{option} is followed by an argument that starts with a hyphen; a path that starts with a "
                    f"hyphen must be given as {option}=PATH")

        both = {"--description": "d.md", "--squash": "s.txt"}
        options = ("--description", "d.md", "--squash", "s.txt")
        given = {
            "no option": (("RepeatedText", "-v"), (None, ["RepeatedText", "-v"])),
            "both options, each followed by its path": ((*options, "-v", "RepeatedText"),
                                                        (both, ["-v", "RepeatedText"])),
            "both options in the --option=PATH form": (("--squash=s.txt", "--description=d.md"), (both, [])),
            "the 2 forms mixed, then --": (("--description=d.md", "--squash", "s.txt", "--"), (both, ["--"])),
            "the options after --": (("--", *options), (None, ["--", *options])),
            "the options after a test name": (("RepeatedText", *options), (None, ["RepeatedText", *options])),
            "the options after -v": (("-v", *options), (None, ["-v", *options])),
            "the options in the place of the value of -k": (("-k", *options, "RepeatedText"),
                                                            (None, ["-k", *options, "RepeatedText"])),
            "the options again after -- that follows them": ((*options, "--", *options), (both, ["--", *options])),
            "paths that start with a hyphen, in the --option=PATH form": (
                ("--description=-d.md", "--squash=--s.txt"), ({"--description": "-d.md", "--squash": "--s.txt"}, [])),
            "paths with ./, a doubled slash and a trailing slash": (
                ("--description", "./d.md", "--squash=.//s.txt/"), ({"--description": "./d.md", "--squash": ".//s.txt/"},
                                                                     [])),
            "unittest arguments with values, in order": (
                (*options, "-k", "b", "-v", "-b", "-f", "--locals", "-k", "a", "--", "RepeatedText"),
                (both, ["-k", "b", "-v", "-b", "-f", "--locals", "-k", "a", "--", "RepeatedText"])),
        }
        # An unknown option close to 1 of the 2, first, alone and followed by both options: it ends the parse,
        # so no text is named and every argument goes to unittest unchanged and in order.
        for unknown in CLOSE_OPTIONS:
            for after in ((), options):
                given[f"{unknown} first" + (", then both options" if after else "")] = (
                    (unknown, *after), (None, [unknown, *after]))
        refused = {
            "--squash alone": (("--squash", "s.txt", "RepeatedText"), "--squash is given without --description"),
            "--description alone, in the --option=PATH form": (("--description=d.md",),
                                                               "--description is given without --squash"),
            "an option without its path": (("--description", "d.md", "--squash"), "--squash has no path after it"),
            "a path that starts with a hyphen after the option": (("--description", "d.md", "--squash", "-s.txt"),
                                                                  hyphen("--squash")),
            "an option followed by the other": (("--squash", "--description", "d.md"), hyphen("--squash")),
            "an empty path after the option": (("--description", "", "--squash", "s.txt"),
                                               "the path of --description is empty"),
            "an empty path in the --option=PATH form": (("--description", "d.md", "--squash="),
                                                        "the path of --squash is empty"),
        }
        refused.update({change: (args, f"{option} is given twice") for change, option, args in repeats(both)})
        for change, (args, wanted) in given.items():
            with self.subTest(change=change):
                self.assertEqual(review_arguments(list(args)), wanted)
        for change, (args, problem) in refused.items():
            with self.subTest(change=change):
                with self.assertRaises(ValueError) as caught:
                    review_arguments(list(args))
                self.assertEqual(str(caught.exception), problem)

    def report_arguments(self):
        """Not a test, so a run loads it only when the caller names it, as TextRules.report_arguments. It writes
        to standard output, past any buffer of unittest, 1 line of JSON: the arguments that this process, run as
        a script, gives unittest, the texts for review that it names, its working folder, its environment and
        its UTF-8 mode, so that a case can read what the suite gives unittest once it has started itself again.
        A value that is not JSON, such as a Path, is written as its repr."""
        os.write(1, (json.dumps({"arguments": globals().get("ARGUMENTS"), "named": NAMED_TEXTS, "folder": os.getcwd(),
                                 "environment": dict(os.environ), "utf8_mode": sys.flags.utf8_mode}, default=repr)
                     + "\n").encode("utf-8"))

    def test_the_command_line_names_the_texts(self):
        # The suite run as a script, as a caller runs it, in a temporary folder that holds 3 copies of
        # SQUASH_TEXT, which are this change's texts for review, and a FIFO, under LANG=C.UTF-8, so the suite
        # starts itself again before any case runs. A run that does not end within its bound fails.
        def suite(folder: str, *args: str, bound: int = 120) -> tuple:
            try:
                done = subprocess.run([sys.executable, "-I", str(SELF), *args], capture_output=True,
                                      env={"LANG": "C.UTF-8"}, cwd=folder, stdin=subprocess.DEVNULL, timeout=bound)
            except subprocess.TimeoutExpired:
                self.fail(f"the suite run with {args} did not end within {bound} seconds")
            return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")

        def hyphen(option: str) -> str:
            return (f"{option} is followed by an argument that starts with a hyphen; a path that starts with a "
                    f"hyphen must be given as {option}=PATH")

        with tempfile.TemporaryDirectory() as folder:
            for name in ("named-description.md", "named-squash.txt", "-named-squash.txt"):
                (Path(folder) / name).write_bytes(SQUASH_TEXT.read_bytes())
            os.mkfifo(Path(folder) / "named-fifo")
            named = ("--description", "named-description.md", "--squash", "named-squash.txt")
            # Each is refused before any case runs: exit 2, nothing on standard output, and 1 line that names
            # the option and the usage. The options come first, since an option after a test name is not taken,
            # and the case selector follows, but where an option must end the command line.
            refused = {
                "--squash alone": (("--squash", "named-squash.txt", "RepeatedText"),
                                   "--squash is given without --description"),
                "--description alone": (("--description", "named-description.md", "RepeatedText"),
                                        "--description is given without --squash"),
                "--squash alone, in the --option=PATH form": (("--squash=named-squash.txt", "RepeatedText"),
                                                             "--squash is given without --description"),
                "an option without its path": (("--description", "named-description.md", "--squash"),
                                               "--squash has no path after it"),
                "a path that starts with a hyphen after the option": (
                    ("--description", "named-description.md", "--squash", "-named-squash.txt", "RepeatedText"),
                    hyphen("--squash")),
                "an empty path after the option": (("--description", "named-description.md", "--squash", "",
                                                    "RepeatedText"), "the path of --squash is empty"),
                "an empty path in the --option=PATH form": (("--description=", "--squash", "named-squash.txt",
                                                             "RepeatedText"), "the path of --description is empty"),
            }
            refused.update({change: ((*args, "RepeatedText"), f"{option} is given twice") for change, option, args
                            in repeats({"--description": "named-description.md", "--squash": "named-squash.txt"})})
            # Written out here apart from REVIEW_USAGE, which the end of this file prints, so a change to the
            # usage that a refusal gives fails.
            usage = ("usage: python3 -I tools/test-check-licence-names.py [--description PATH --squash PATH] "
                     "[unittest arguments], each option also as --option=PATH and both before any unittest argument")
            for change, (args, problem) in refused.items():
                with self.subTest(change=change):
                    self.assertEqual(suite(folder, *args),
                                     (2, "", f"test-check-licence-names: {problem}; {usage}\n"))
            # What unittest gets in the process that the suite starts again: every argument after the options,
            # unchanged and in order, the texts that the options name, as given, and the same working folder.
            with self.subTest(change="both options, then unittest arguments with values"):
                code, out, err = suite(folder, "--description", "./named-description.md", "--squash=.//named-squash.txt",
                                       "-v", "-b", "-f", "--locals", "-k", "report", "-k", "arguments", "--",
                                       "TextRules.report_arguments")
                self.assertEqual(code, 0, err)
                self.assertEqual(json.loads(out), {
                    "arguments": ["-v", "-b", "-f", "--locals", "-k", "report", "-k", "arguments", "--",
                                  "TextRules.report_arguments"],
                    "named": {"--description": "./named-description.md", "--squash": ".//named-squash.txt"},
                    "folder": str(Path(folder).resolve()), "environment": {"LC_ALL": "C"}, "utf8_mode": 1})
            with self.subTest(change="the options after --"):
                code, out, err = suite(folder, "--", "TextRules.report_arguments", *named)
                # unittest reads each argument after -- as a test name, and the 4 that name no test fail to load.
                self.assertEqual(code, 1, err)
                self.assertEqual(json.loads(out)["arguments"], ["--", "TextRules.report_arguments", *named])
                self.assertIsNone(json.loads(out)["named"])
            # An option after a test name or a unittest option, or in the place of the value of -k, reaches
            # unittest, which refuses it with its own usage, so no case runs; so does an unknown option close to 1
            # of the 2, first, alone or followed by both options, which the suite does not take.
            reaching = {"the options after a test name": ("TextRules.report_arguments", *named),
                        "the options after -v": ("-v", *named, "TextRules.report_arguments"),
                        "the options in the place of the value of -k": ("-k", *named, "TextRules.report_arguments")}
            for unknown in CLOSE_OPTIONS:
                reaching[f"{unknown} first"] = (unknown, "TextRules.report_arguments")
                reaching[f"{unknown} first, then both options"] = (unknown, *named, "TextRules.report_arguments")
            for change, args in reaching.items():
                with self.subTest(change=change):
                    code, out, err = suite(folder, *args)
                    self.assertEqual((code, out), (2, ""), err)
                    self.assertTrue(err.startswith("usage: "), err)
                    self.assertIn("error: ", err)
                    self.assertNotIn("test-check-licence-names: ", err)
            # Named by paths relative to the folder in which the suite starts, which it keeps when it starts
            # itself again: both texts are compared, and no case skips.
            with self.subTest(change="both texts named"):
                code, out, err = suite(folder, *named, "RepeatedText")
                self.assertEqual(code, 0, err)
                self.assertIn("Ran 3 tests", err)
                self.assertTrue(err.endswith("\nOK\n"), err)
            # A selection that matches no test runs none, so the run fails with its own status and 1 line,
            # written out here apart from NO_TEST_STATUS and NO_TEST_LINE, which the end of this file uses, so
            # a change to either fails.
            with self.subTest(change="a selection that matches no test"):
                code, out, err = suite(folder, "-k", "zzzznomatch")
                self.assertEqual(code, 5, err)
                self.assertIn("Ran 0 tests", err)
                self.assertTrue(err.endswith("\ntest-check-licence-names: no test ran\n"), err)
            with self.subTest(change="a path that starts with a hyphen, in the --option=PATH form"):
                code, out, err = suite(folder, "--description", "named-description.md", "--squash=-named-squash.txt",
                                       "RepeatedText")
                self.assertEqual(code, 0, err)
                self.assertIn("Ran 3 tests", err)
                self.assertTrue(err.endswith("\nOK\n"), err)
            # A named path that is not a regular file fails, shown as given: a slash after a file, which names
            # no file, and a FIFO, which the suite must refuse without waiting on it, within a bound.
            for change, (path, found, bound) in {
                    "a slash after the named squash message": ("named-squash.txt/", "cannot be read: NotADirectoryError",
                                                               120),
                    "the named squash message is a FIFO": ("named-fifo", "is not a regular file", 60)}.items():
                with self.subTest(change=change):
                    code, out, err = suite(folder, "--description", "named-description.md", "--squash", path,
                                           "RepeatedText", bound=bound)
                    self.assertEqual(code, 1, err)
                    self.assertEqual(err.count(f"AssertionError: --squash {path} {found}\n"), 2, err)
                    self.assertTrue(err.endswith("\nFAILED (failures=2)\n"), err)
            with self.subTest(change="the named squash message has 1 byte more"):
                with open(Path(folder) / "named-squash.txt", "ab") as handle:
                    handle.write(b"\n")
                code, out, err = suite(folder, *named, "RepeatedText")
                self.assertEqual(code, 1, err)
                self.assertIn(f"--squash named-squash.txt differs from {SQUASH_TEXT.relative_to(HERE.parent)}", err)
                self.assertTrue(err.endswith("\nFAILED (failures=1)\n"), err)


class Startup(unittest.TestCase):
    """The suite runs in the C locale in UTF-8 mode, so it writes the file names of its cases in UTF-8,
    whatever the caller's locale."""

    def test_file_names_are_written_in_utf8(self):
        self.assertEqual(sys.getfilesystemencoding(), "utf-8")

    def test_process_runs_in_the_c_locale(self):
        # Written out here apart from FIXED_ENVIRONMENT, so a change to the restart below fails.
        variables = {name: value for name, value in os.environ.items()
                     if name.startswith("LC_") or name in ("LANG", "LANGUAGE")}
        self.assertEqual(variables, {"LC_ALL": "C"}, "the variables of the locale are not LC_ALL=C alone")
        self.assertEqual(sys.flags.utf8_mode, 1, "this process does not run in Python's UTF-8 mode")
        self.assertEqual(locale.setlocale(locale.LC_CTYPE), "C")

    def test_suite_starts_again_in_utf8_mode_under_another_locale(self):
        # Under LC_ALL=C with Python's UTF-8 mode turned off, Python on Linux writes file names in ASCII;
        # LANG=C.UTF-8 is a UTF-8 locale that is not the C locale. So the 2 cases above pass in each of
        # these processes only when the suite starts itself again with LC_ALL=C in UTF-8 mode.
        callers = ((("-X", "utf8=0"), {"LC_ALL": "C"}), ((), {"LANG": "C.UTF-8"}))
        for flags, env in callers:
            with self.subTest(env=env), tempfile.TemporaryDirectory() as folder:
                done = subprocess.run([sys.executable, "-I", *flags, str(SELF),
                                       "Startup.test_file_names_are_written_in_utf8",
                                       "Startup.test_process_runs_in_the_c_locale"], capture_output=True,
                                      env=env, cwd=folder, stdin=subprocess.DEVNULL, timeout=60)
                report = done.stderr.decode("utf-8", "replace")
                self.assertEqual(done.returncode, 0, report)
                self.assertIn("Ran 2 tests", report)


# The caller's environment with LC_ALL=C in place of each variable of the locale: the environment in
# which the suite, run as a script, runs its cases.
UNLOCALIZED = {name: value for name, value in os.environ.items()
               if not name.startswith("LC_") and name not in ("LANG", "LANGUAGE")}
FIXED_ENVIRONMENT = dict(UNLOCALIZED, LC_ALL="C")
# The status and the line on standard error of a run of the suite as a script that runs no test.
NO_TEST_STATUS = 5
NO_TEST_LINE = "test-check-licence-names: no test ran"


if __name__ == "__main__":
    try:
        NAMED_TEXTS, ARGUMENTS = review_arguments(sys.argv[1:])
    except ValueError as problem:
        print(f"test-check-licence-names: {problem}; {REVIEW_USAGE}", file=sys.stderr)
        sys.exit(2)
    if not sys.flags.utf8_mode or dict(os.environ) != FIXED_ENVIRONMENT:
        # The caller's locale would set the encoding in which this process writes the file names of the
        # cases, which need not hold every name a case uses; the C locale in UTF-8 mode fixes the locale
        # and makes those names UTF-8. Started so, the suite does not start itself again. Every argument is
        # passed on, the texts for review that it names included, and the working folder stays the same, so
        # a relative path names the same file.
        os.execve(sys.executable, [sys.executable, "-I", "-X", "utf8", str(SELF), *sys.argv[1:]],
                  FIXED_ENVIRONMENT)
    result = unittest.main(argv=[sys.argv[0], *ARGUMENTS], exit=False, verbosity=1).result
    if not result.testsRun:
        # A run that selects no test checks nothing, so it must not pass; 5 is the status that
        # unittest.main itself gives such a run from Python 3.12.
        print(NO_TEST_LINE, file=sys.stderr)
        sys.exit(NO_TEST_STATUS)
    sys.exit(0 if result.wasSuccessful() else 1)
