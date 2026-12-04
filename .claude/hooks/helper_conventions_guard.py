#!/usr/bin/env python3
r"""Deny Bash commands whose text matches 1 of 4 helper-convention patterns.

Claude Code runs this script as a PreToolUse hook that .claude/settings.json registers for Bash,
with python3 -I and a 10-second timeout. It reads only the hook payload from stdin, rejects any
command-line argument, opens no file named in any command, and runs nothing. It is a purely
lexical check over the Bash command string: it denies a command whose text matches 1 of the
patterns below and passes every other text silently, whatever bash would do with it. A Bash
command gets 1 of 2 verdicts, a deny or a silent allow. The design states no shell model: no
option table, no option parse, no operand role, no rescan of a body, and no wrapper strip.

The 4 conventions, each with its allowed alternative:

- form 1, dispatch capture read: a capture's line 1 is withheld from direct reads; feed the
  capture from tail -n +2 instead;
- form 2, pristine execution: a pristine copy is never executed in place; copy the script out of
  pristine before you run it;
- form 3, bundles Bash write: bundle files under dist/edit-scripts/bundles/ are authored only with
  the Write tool (or updated with the Edit tool);
- form 4, console diff: every diff goes to a file; redirect the diff to a file, or use diff -q for
  a brief status. The vendored cnsdif guard (diff_source_pretool) covers only git producers, so a
  standalone diff passes it; this form covers that gap and leaves the vendored hook unedited.

Decisions, in the order the guard makes them:

- a command-line argument, stdin that is not UTF-8 JSON, or any other exception before the
  verdict: deny, with the cause "guard internal error: <TypeName>"; a bare NaN, Infinity, or
  -Infinity, which json.loads accepts by default, is not JSON, so no_constant() rejects it with
  a ValueError (cases 236 to 238);
- a payload that is not a JSON object: deny ("malformed hook payload: not a JSON object");
- a "tool_name" that is missing or not a string: deny ("malformed hook payload: no string
  "tool_name"");
- a tool other than Bash: allow, silently;
- on a Bash call, a "tool_input" that is not an object, or a "tool_input.command" that is not a
  string: deny ("malformed hook payload: no string "command" in "tool_input"");
- on a Bash call, a command text longer than MAX_COMMAND, 1,000,000 characters: deny ("command
  text longer than 1000000 characters"), before any pattern is read (cases 244 and 245);
- otherwise the command text is normalized, split into lexical segments, and matched against
  forms 1 to 4 in that order; the first match decides, so diff -u a b >
  dist/edit-scripts/bundles/x.diff prints the form 3 verdict; no match allows, silently.

A deny prints 1 json.dumps line, {"hookSpecificOutput": {"hookEventName": "PreToolUse",
"permissionDecision": "deny", "permissionDecisionReason": <reason>}, "systemMessage": <banner>},
and exits 0; an allow exits 0 with no output. Every reason and banner is a fixed sentence, so no
command text is echoed into them.

Normalization and the lexical split: each run of / is collapsed to 1, then each / followed by 1 or
more ./ is collapsed to / (so /././ becomes /), each step in 1 regex pass; then the text is split
with SPLIT between ||, &&, ;, newline, (, a backquote, $(, an & that is not part of &> or >&, and
a | that is not the | of >|. Quotes are not honoured, by design: a split token
inside a quoted string or a here-document cuts the text there too, and no backslash or quote is
removed from a word.

Terms. Each term below is defined here once, with the exact character class the code uses for
it. Every other text of this docstring, the paragraph that .aiqt/config.md mirrors from it, and
every deny reason and banner use the term with this meaning and do not restate its class. The
pins paragraph after the patterns below states what tools/test-helper-conventions-guard.py
pins of these terms and of the code. The terms:

- an ASCII letter: a character from A to Z or from a to z, the class [A-Za-z]; no other
  character, U+00E9 included, is an ASCII letter;
- an ASCII digit: a character from 0 to 9, the class [0-9];
- a word character: a character of Python's Unicode \w class, that is, _ or a character for
  which str.isalnum() is true, U+00E9 and numeric characters such as U+00BC included;
- whitespace: a space, a tab, or a newline, the characters bash splits words on, the class
  [ \t\n]; no other character is whitespace, U+000B, U+00A0, U+3000, and the other characters
  of Python's Unicode \s class included;
- a sign: a + or a -, the class [-+];
- a quote: a ' or a ", the class ['"];
- a word: a run of characters other than whitespace;
- a feed word: a word of 1 or more characters, none of them whitespace, a quote, a backslash,
  or 1 of ;, &, |, <, >, (, ), `, and $, the class [^ \t\n;&|<>()`$'\"\\]; so it holds no
  command separator, redirect operator, quote, escape, or expansion;
- a named word: 1 of the names a pattern lists, with no word character, ., or - directly before
  or after it; the reader words, the interpreter or shell words, and the words tee, sed, perl,
  and awk below are named words;
- a NAME=VALUE-shaped word: a word that matches \w+=[^ \t\n]*, that is, 1 or more word
  characters, an =, and any characters other than whitespace (a NAME of ASCII digits included);
- an option-shaped name: a sign, then any run of - and word characters, then an =;
- an option word: a word of a sign and 1 or more characters other than whitespace, such as
  -x or +x; each option word term below names a subset of these words;
- a dash option word: an option word whose sign is a -;
- a number word: a word of an ASCII digit and any word characters and .;
- a body option word: a word of a - and 1 or more ASCII letters, at least 1 of them a c or an S;
- a value option word: a word of a sign, any ASCII letters, and a final W, X, o, or O;
- an in-place option word: a word of a - and a run of ASCII letters that holds an i, then any
  characters other than whitespace (such as -ri, -Mstrict, or -i.bak), or a word of --in-place
  and any characters other than whitespace;
- a brief option word: a word of a - and 1 or more ASCII letters, at least 1 of them a q;
- a form 4 exempting option word: a brief option word, a word opening with --br, --help, or
  --version, or the word -v;
- the form 4 match start: the start of the leftmost DIFFSTART match in a segment, that is, the
  segment start, or the whitespace character directly before the body option word of a BODY
  match.

The patterns, exactly as the code below holds them, in the terms above:

- CAP: dispatch-, then any characters other than whitespace, a quote, /, ;, |, &, <, >, (, and ),
  then .out at a word boundary, or *; CAPRUN is a run of those characters, and CAPTAIL is the
  .out at a word boundary or the *;
- READER: the named words grep, cat, head, sed, awk, and less;
- FEEDWORD: a feed word; FEED: the whole text is any whitespace, tail -n +2, a space, a
  FEEDWORD match, a space, a |, a space, and the rest;
- INTERP: the named words python followed by any ASCII digits and ., bash, sh, dash, zsh, ksh,
  perl, ruby, node, and source;
- VOPT: a value option word;
- OPTS: any run of option words, each after whitespace, each read in 1 way: a VOPT word may take
  the next word as its value unless that word is an option word; any other option word takes no
  value (cases 35, 169, and 170); OPTWORD is an option word, WORD is a word, and interp_pword()
  reads the words 1 at a time;
- PWORD: an optional quote, then a run of characters other than whitespace and quotes in which
  pristine/ starts the run, follows a /, or follows an option-shaped name, as in
  --require=pristine/a.js. Outside that option-shaped branch, the path holds a component named
  exactly pristine (not+pristine/, data@pristine/, data=pristine/, and ./data=pristine/ do not
  match; cases 160 to 163 and 177 to 179); where the option-shaped branch matches a path with no
  component named pristine is stated once, in the option-shaped-word over-deny below;
- BODY: whitespace, a body option word, whitespace, a quote, and any whitespace;
- BUN: the sequence edit-scripts/bundles/; BUNREDIR: a > or >> (>| included), an optional |, any
  whitespace, an optional quote, then any characters other than whitespace and quotes, then BUN;
  BUNRUN is a run of characters other than whitespace and quotes;
- INPLACE: whitespace, an in-place option word, then whitespace or the segment end;
- WRITE: a write token, that is, write_text, write_bytes, open( with no word character or .
  directly before the open, .write(, shutil., copyfile, or print or printf followed by >, with any
  whitespace allowed before each ( and before the >;
- WRAP: 1 of the wrapper words env, nice, nohup, stdbuf, timeout, command, time, exec, xargs, and
  sudo, then any words, each after whitespace, each a dash option word, a number word, or a
  NAME=VALUE-shaped word, then whitespace;
- DIFFSTART: the segment start and any whitespace, or a BODY match; then any NAME=VALUE-shaped
  words, each followed by whitespace, then any WRAP matches, then diff or a word ending in /diff,
  followed by whitespace or the segment end;
- DIFFOPT: whitespace, then a form 4 exempting option word;
- RUN: a run of whitespace, quotes, |, and > characters; DEVPROC: /dev or /proc followed by a /, a
  quote, whitespace, or the end;
- SPLIT: the split tokens the normalization paragraph above lists;
- SLASHES: a run of /; DOTSLASHES: a / and 1 or more ./; the 2 normalization steps;
- HEADPWORD: any whitespace, any NAME=VALUE-shaped words, each followed by whitespace, then,
  where no NAME=VALUE-shaped word starts, PWORD; BODYPWORD: BODY, an optional ./, then PWORD;
- TEE: the named word tee; SEDPERL: the named words sed and perl; AWK: the named word awk;
- SPACECHAR: a whitespace character; QUOTECHAR: a quote; NOREDIR: 1 of 2 to 9, &, and >, the
  characters that bar a > directly after them from starting a redirect in redirect_exempts();
  GTCHAR: a >, AMPCHAR: an &, and PIPECHAR: a |, the other characters that redirect_exempts()
  and bundles_redirect() test for.

Pins: tools/test-helper-conventions-guard.py checks the class of each term above that names a
class (case 217), and the pattern string and the compile flags of each regex constant in the
list above against a rebuild from those classes (case 218). It fails if a re call in this file,
other than a re.compile call that is the whole value of 1 of those constants, takes a pattern
other than 1 of those constants or takes a flags argument, if a match, search, fullmatch,
finditer, findall, sub, or subn method is called on anything other than 1 of the compiled
constants, or if this file makes a character test in 1 of 5 shapes: a str.is* method call such
as str.isspace(), a membership test with a string literal on either side, a comparison with a
1-character string literal, a call of ord() or chr(), or a startswith() or endswith() call whose
argument is not 1 string literal of 2 or more characters (case 227). Those shapes do not exhaust
the ways code can test a character, and case 227 does not check how the code combines the
constants, so a drift of either kind fails only a behaviour case whose verdict it moves.

The forms, in those patterns:

- form 1: the text holds a CAP match and a READER match, unless the whole text is the exact feed:
  FEED matches it, its feed word starts with /opt/cleanlanguage/tmp/, the feed word's basename
  fullmatches CAP, and the rest after the | holds no CAP match;
- form 2: INTERP + OPTS + whitespace + PWORD anywhere in the text; or a segment whose command
  word, after any NAME=VALUE-shaped words, matches PWORD; or a BODY match, an optional ./, then
  PWORD in a segment;
- form 3: a BUNREDIR match anywhere in the text; or a segment holding the named word tee and BUN;
  or a segment holding the named word sed or perl, BUN, and an INPLACE match; or a text holding
  an INTERP match or the named word awk, BUN, and a WRITE match;
- form 4: in a segment, DIFFSTART matches and exempt() finds no exempting token from the form 4
  match start to the end of the segment: no DIFFOPT match, and no stdout redirect that
  redirect_exempts() accepts.

Running time: the guard has no timer of its own. Some patterns hold adjacent quantifiers that can
match the same characters, so a regex engine can try 1 text in more than 1 way: CAP's
[^ \t\n'\"/;|&<>()]* also matches the * after it; BUNREDIR's >{1,2} and \|? stand beside
[^ \t\n'\"]*, which also matches > and |, so >>x parses 2 ways; PWORD's [^ \t\n'\"]* can end at
any / of a word; and OPTS before PWORD can read a word either as an option's value or as the
PWORD word. The guard never runs any of these as a search that a regex engine would restart at
many positions: those searches and the form 4 redirect exemption run as 1-pass scans that give
the same answer: has_cap() for CAP, interp_pword() for INTERP + OPTS + whitespace + PWORD,
bundles_redirect() for BUNREDIR, and redirect_exempts() for the form 4 redirect exemption; PWORD
is otherwise matched only from a segment's command word or after BODY and an optional ./; and
the normalization is 1 regex pass for each of its 2 steps. The guard claims no linear bound on
the time of a verdict, since the regex matches it does run are not all linear: in a measurement
for this change, WRAP, matched inside DIFFSTART, took about 12 times as long on 100,000
characters of repeated wrapper option words as on 10,000, and about 23 times as long again on
1,000,000. Instead, a command text longer than MAX_COMMAND, 1,000,000 characters, denies before
any pattern is read (cases 244 and 245). Case 171 holds a command of 200 option words to a
1-second bound, cases 172 to 175 do the same for a long option word, a long run of spaces, and a
long run of redirects, and case 180 for a long word followed by a long chain of /./. What
happens when the hook passes its timeout is stated in the scope limits below.

Accepted gaps of the lexical check, stated by mechanism. Over-denies it accepts, stated by class,
each class pinned by representative test cases; the examples in each class illustrate it and do
not exhaust it: the capture-shaped-word over-deny, a capture-shaped word (a CAP match) and a
reader word in the same text, outside the exact feed, for example a find
piped to grep -c that names dispatch-*, grep -c dispatch-x.out on another file, command -v cat on
a capture, or a message or here-document body that names both (cases 23, 85, 86, and 127); the
feed exemption is the exact text tail -n +2 <W> | <rest>, where <W> is 1 feed word, so a feed
path that holds a quote, a backslash, a $, a backquote, or a shell operator also denies, for
example tail -n +2 /opt/cleanlanguage/tmp/"d"/dispatch-x.out | grep -n z or tail -n +2
/opt/cleanlanguage/tmp/dispatch-$ID.out | grep -n X (cases 230 and 50), and no second command
rides in the feed word: tail -n +2
/opt/cleanlanguage/tmp/x;cat</opt/cleanlanguage/tmp/dispatch-x.out | grep -n z is no exact
feed, since a feed word holds no ;, and denies (case 229). The unrun-pristine-word over-deny:
the guard is lexical and does not model bash
execution, so it denies a pristine word in each position its form 2 branches read, whether or not
bash would run the word there: after an interpreter or shell word anywhere in the text and its
option words, for example sh -n pristine/run.sh (case 87); at the command head of any lexical
segment, that is, at the segment start after any NAME=VALUE-shaped words, wherever the split
opens the segment, for example in an inactive branch of control flow (true || pristine/run.sh,
case 182), a function body (case 183), an array (a=(pristine/a.py b), case 184), arithmetic (echo
$((pristine/2)), case 185), a comment (ls # ; pristine/run.sh, case 186), after an
assignment-shaped prefix that bash does not take as an assignment (1=x pristine/run.sh, case
187), or a quoted string or here-document that the split cuts, such as the copy-out python3 -I -c
"import shutil; shutil.copyfile('pristine/a.py', 'work/a.py')", grep -n "x;pristine/a" notes.txt,
or echo "see (pristine/run.sh)" (cases 154, 155, and 156); and at the start of a quoted string,
after a BODY match and an optional ./, for example grep -c 'pristine/run.sh' notes,
grep -c ' pristine/run.sh' notes, or grep -c './"pristine/run.sh"' notes (cases 157, 193, and
194); a pristine word after another word of that string is not read there, so grep -c 'x
pristine/run.sh' notes allows (case 195); where no BODY match stands, as after a --count, a -c1,
a -cU+00E9, or a -U+00E9c (each U+00E9 written here in place of that character), none of them a
body option word, or a -c that opens its segment, no string is read there, so grep --count
'pristine/run.sh' notes, grep -c1 'pristine/run.sh' notes, x;-c 'pristine/run.sh', grep -cU+00E9
'pristine/run.sh' notes, and grep -U+00E9c 'pristine/run.sh' notes allow (cases 202 to 204, 208,
and 209). The split
over-deny stays because a guard that skipped quoted text would let bash -c "x; pristine/run.sh"
through; a copy out of pristine allows when its pristine path stands in none of these positions,
for example cp pristine/a.py work/a.py (case 158) or python3 -I -c "import shutil; src =
'pristine/a.py'; shutil.copyfile(src, 'work/a.py')" (case 159). The bundles-text over-deny, a
bundles path after > anywhere in the text, quoted strings included, for example echo 'see >
dist/edit-scripts/bundles/x' | wc -c (case 91); a write token with an interpreter or awk word
anywhere in the text, for example grep -n write_text on a bundles file beside python3 -V, or echo
awk write_text dist/edit-scripts/bundles/x (cases 90 and 165); a segment holding the word tee
anywhere, a search operand included, and the bundles sequence, for example grep -n tee
dist/edit-scripts/bundles/x.md (case 164); and a segment holding the word sed or perl anywhere, a
search operand included, the bundles sequence, and an in-place option word (such as -ri or
-Mstrict) with no in-place edit, for example perl -Mstrict -ne
'print if /x/' dist/edit-scripts/bundles/x.md or grep -ri perl dist/edit-scripts/bundles/ (cases
142 and 143). The console-diff over-deny: the word diff, or a word ending in /diff, after any
NAME=VALUE-shaped words and any WRAP matches, in either of 2 positions, whether or not bash runs
it there: at the
start of any lexical segment, wherever the split opens it (a quoted string, a here-document, an
inactive branch, an array, or a comment included), or at the start of a quoted string, after
a BODY match; it denies when the text from the form 4 match start to the segment end holds
no form 4 exempting option word directly after whitespace and no stdout redirect whose target,
past any whitespace, quotes, |, or > characters and once runs of / and /./ are collapsed as the
textual-path over-deny states, does not start with /dev or /proc followed by a /, a quote,
whitespace, or the segment end, for example diff -u a b | wc -l, diff a b > /dev/null, diff -u
a b > //dev/null,
diff -u a b > /./dev/null, true || diff a b, true || env FOO=1 diff a b, grep -n "x; diff a"
notes.txt, grep -c "diff a" x, grep -c "  diff a" x, or grep -c 'timeout 5 diff a b' notes
(cases 88, 114, 139, 176, and 196 to 199); where no BODY match stands, as after a --count, a
-c1, or a -cU+00E9, none of them a body option word, or a -c that opens its segment, no string
is read there, so grep --count "diff a" x, grep -c1 "diff a" x, x;-c 'diff a b', and grep
-cU+00E9 "diff a" x allow (cases 205 to 207 and 210); a stdout redirect spelled >& counts as
none, since the scan never reads a > followed by & as a redirect, though bash sends both stdout
and stderr to the file when the target after >& is a file name, for example diff -u a b >&
/opt/cleanlanguage/tmp/x.diff (case 181). The textual-path
over-deny: the guard compares paths as text; it collapses runs of / and /./ but resolves no ..
and follows no link, so a word with a component named pristine still matches when a later ..
leaves that folder (python3 pristine/../work/a.py, case 188), and a stdout redirect target that
starts with /dev or /proc counts as a console target even when a .. leads out of it (diff -u a
b > /dev/../tmp/x.diff, case 189). The option-shaped-word over-deny: PWORD also matches a word
made of an option-shaped name, then pristine/, in every position PWORD is
tried (after an interpreter or shell word and any option words and their values, at a segment's
command head, and after a BODY match and an optional ./), also where the word is not an option
and bash
or the interpreter takes it as a path with no component named pristine, for example python3
+x=pristine/run.py (case 190), the command word -x=pristine/run.sh (case 191), python3
--U+00BC=pristine/a.py with that character in place of its code (case 192), or sh -c
'./--x=pristine/run.sh', where bash runs run.sh from the folder ./--x=pristine (case 200). Each
deny text names
the sanctioned spelling of the convention it guards (feed from tail -n
+2, copy out of pristine, the Write tool, redirect diff output to a file); for a command that an
over-deny catches although it runs no guarded action, such as a grep or echo that only names a
pristine path (cases 155 to 157), that spelling is no rewrite, and the deny text names none.
Under-denies it accepts, stated by category, each
category pinned by representative cases; the examples in each category illustrate it and do not
exhaust it: the expansion under-deny, an expansion that supplies the guarded literal itself, so
that the text never holds it, an alias, shell function, eval, encoding such as base64, or a
program that composes the path through its own file API included (grep x "$CAP", case 92;
P=pristine/a.py; python3 $P, a variable set in an earlier segment and used later, case 93), a
variable that supplies the part of a path before pristine/, such as python3 ${D}pristine/a.py, and
quote removal on a guarded word, a backslash or quotes inside or around it that bash removes
before it runs the word (\diff -u a b, case 166; 'diff' -u a b, case 167; grep x
/opt/cleanlanguage/tmp/dispatch-"a".out, case 168). The name-or-position under-deny, a name or
position outside the patterns: a capture renamed without .out (case 94), a relative path after cd
(cases 140 and 141), .., a symbolic or hard link, a pristine script fed by a < redirect, which
no form 2 branch reads, or a redirect operator directly after the diff word, which DIFFSTART
does not read as a diff word, since it needs whitespace or the segment end after the word
(diff</dev/null a b, case 240). The unlisted-word under-deny, a word outside the word lists:
readers other
than the 6 (tail -n +1 and bare tail on a capture, cases 128 and 129, unless tail is added to the
reader list), python3 -m (case 95), the dot builtin, cp and mv into the bundles folder (case 96),
the write indicators .writelines(, os.replace(, os.rename(, os.symlink(, and os.link(, which the
form 3 write tokens do not match, and a diff behind a brace group or a wrapper word outside form
4's wrapper list, which hides the diff from the segment start. The option-spelling under-deny, an
option spelling the patterns do not list: timeout --signal KILL 5 diff -u a b (case 97), diff
--brx a b (case 98, the --br prefix exemption), and an exempting token that form 4 lets in through
1 of 5 mechanisms, each shown by examples that do not exhaust it: the match scope, since the
exemption is searched from the form 4 match start, never from the diff word, so a listed
wrapper's own -v before the diff word exempts (timeout -v 5 diff -u a b, case 144; env -v diff -u
a b, case 145), and so does a body option word that is also a brief option word (grep -cq "diff
a" x, case 215; sh -Sq 'diff a b', case 216); the single-character lookbehind, which bars only 2
to 9, & and > before a >, so a > that
redirects no stdout yet follows another character exempts, for example a > after a file
descriptor whose last digit is 0 or 1 (diff -u a b 0> /opt/cleanlanguage/tmp/x, case 147; diff -u
a b 10> /opt/cleanlanguage/tmp/x, case 148; 11> and 21> alike), the read-write <> (diff -u a b <>
x, case 150), a named descriptor {fd}> (diff -u a b {fd}> x, case 151), or a backslash-escaped >
(diff -u --label=x\>y a b, case 152); the lexical split, which can cut a redirect's target away so
that the > stands at its segment end, where the /dev and /proc check sees no target, for example a
process substitution (diff -u a b > >(cat), case 149), a $( substitution, or a backquote; a
quoted operand, which the lexical scan does not honour, so a > inside it (diff -u 'a>b' c, case
146) or an exempting option word inside it (diff -u "x -q y" b, case 153) exempts; and the
redirect order, since the scan accepts an
exempting redirect wherever it stands and reads no later redirect, so a later 1>&2 that sends
stdout to the tool's stderr does not undo the exemption (diff a b > x 1>&2, case 239). The
non-Bash-tool under-deny, tools that are not Bash (the Read, Grep, and Glob tools can read a
capture without a Bash command; case 135), a script written now and run later, and an awk -f or
other on-disk program whose guarded writes are never named in the command text. Scope limits, not
pattern gaps, none of them tested by the case table: a diff redirected to a file and then printed
by a second command (diff -u a b > x.diff; cat x.diff) passes form 4 and lands the diff in the
tool result; dist/ is untracked (.gitignore ignores it), so the folder exists only in a working
checkout and the guard matches its path textually; the guard covers only Bash calls in sessions
that load this checkout's .claude/settings.json, not other checkouts, other repositories, or
non-Claude worker families; whether it covers an in-session helper rests on the assumption,
which nothing in this repository tests, that the helper's Bash calls run this checkout's
PreToolUse hooks; a helper's Bash call of a command the guard denies, such as python3
pristine/nonexistent.py, would test it; a session that can edit the guard or
.claude/settings.json can disarm it, and the edit shows in review only once committed; an
untracked settings file such as .claude/settings.local.json, which .gitignore ignores, or a user
settings file outside the checkout, never shows in review, and nothing in this repository tests
whether such a file can disable or override this hook; before main() runs, if python3 -I cannot
open the script it exits 2, which blocks every Bash call, while a start failure or a failure while
writing the verdict that ends with a status other than 0 or 2 is a non-blocking error that lets
the command through; and the tests do not show what Claude Code does with the call when the hook
passes its 10-second timeout: if Claude Code treats a timeout like a non-blocking error, the
command runs, so a timeout is a possible fail-open path, which the length bound (a command text
longer than 1,000,000 characters denies, cases 244 and 245) makes unlikely but does not rule out.

Tests: tools/test-helper-conventions-guard.py, run by tools/run_all_checks.sh and the
orchestration-registry workflow.
"""
import json
import re
import sys

CAP = r"dispatch-[^ \t\n'\"/;|&<>()]*(?:\.out\b|\*)"
READER = r"(?<![\w.-])(?:grep|cat|head|sed|awk|less)(?![\w.-])"
FEEDWORD = r"[^ \t\n;&|<>()`$'\"\\]+"
FEED = re.compile(r"^[ \t\n]*tail -n \+2 (" + FEEDWORD + r") \| (.*)$", re.S)
INTERP = r"(?<![\w.-])(?:python[0-9.]*|bash|sh|dash|zsh|ksh|perl|ruby|node|source)(?![\w.-])"
VOPT = r"[-+][A-Za-z]*[WXoO](?![^ \t\n])"
OPTS = (r"(?:[ \t\n]+(?:" + VOPT + r"(?:[ \t\n]+(?![-+][^ \t\n])[^ \t\n]+)?|(?!" + VOPT
        + r")[-+][^ \t\n]+))*")
PWORD = r"['\"]?(?:[-+][-\w]*=|[^ \t\n'\"]*/)?pristine/[^ \t\n'\"]*"
BODY = r"[ \t\n]-(?=[A-Za-z]*[cS])[A-Za-z]*[ \t\n]+['\"][ \t\n]*"
BUN = r"edit-scripts/bundles/"
INPLACE = r"[ \t\n](?:-[A-Za-z]*i[^ \t\n]*|--in-place[^ \t\n]*)(?:[ \t\n]|$)"
WRITE = (r"(?:write_text|write_bytes|(?<![\w.])open[ \t\n]*\(|\.write[ \t\n]*\(|shutil\.|copyfile"
         r"|printf?[ \t\n]*>)")
WRAP = (r"(?:(?:env|nice|nohup|stdbuf|timeout|command|time|exec|xargs|sudo)"
        r"(?:[ \t\n]+(?:-[^ \t\n]+|[0-9][\w.]*|\w+=[^ \t\n]*))*[ \t\n]+)")
DIFFSTART = re.compile(
    r"(?:^[ \t\n]*|" + BODY + r")(?:\w+=[^ \t\n]*[ \t\n]+)*" + WRAP
    + r"*(?:[^ \t\n]*/)?diff(?:[ \t\n]|$)")
DIFFOPT = re.compile(
    r"[ \t\n]-(?=[A-Za-z]*q)[A-Za-z]*(?:[ \t\n]|$)|[ \t\n]--br\w*|[ \t\n]--help"
    r"|[ \t\n]--version|[ \t\n]-v(?:[ \t\n]|$)")
BUNREDIR = r">{1,2}\|?[ \t\n]*['\"]?[^ \t\n'\"]*" + BUN
CAPRUN = re.compile(r"[^ \t\n'\"/;|&<>()]+")
CAPTAIL = re.compile(r"\.out\b|\*")
WORD = re.compile(r"[^ \t\n]+")
BUNRUN = re.compile(r"[^ \t\n'\"]+")
RUN = re.compile(r"[ \t\n'\"|>]+")
DEVPROC = re.compile(r"/(?:dev|proc)(?:/|['\" \t\n]|$)")
SPLIT = r"\|\||&&|(?<![>&])&(?![>&])|(?<!>)\||[;\n(`]|\$\("
SLASHES = r"/+"
DOTSLASHES = r"/(?:\./)+"
OPTWORD = r"[-+][^ \t\n]+"
HEADPWORD = r"[ \t\n]*(?:\w+=[^ \t\n]*[ \t\n]+)*(?!\w+=)" + PWORD
BODYPWORD = BODY + r"(?:\./)?" + PWORD
TEE = r"(?<![\w.-])(?:tee)(?![\w.-])"
SEDPERL = r"(?<![\w.-])(?:sed|perl)(?![\w.-])"
AWK = r"(?<![\w.-])(?:awk)(?![\w.-])"
SPACECHAR = re.compile(r"[ \t\n]")
QUOTECHAR = re.compile(r"['\"]")
NOREDIR = re.compile(r"[2-9&>]")
GTCHAR = re.compile(r">")
AMPCHAR = re.compile(r"&")
PIPECHAR = re.compile(r"\|")
MAX_COMMAND = 1000000

V1_REASON = (
    "Helper convention BLOCKED (dispatch capture read): this command's text holds a "
    "capture-shaped word (dispatch-, then characters other than whitespace, a quote, /, ;, |, &, "
    "<, >, (, and ), then .out at a word boundary or *) together with a reader word (grep, cat, "
    "head, sed, awk, or less), and this project's convention withholds a capture's line 1 from "
    "direct reads. Allowed alternative: feed the capture from tail -n +2, for example: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN.")
V1_BANNER = (
    "Repository guard: denied a command whose text holds a capture-shaped word together with a "
    "reader word (grep, cat, head, sed, awk, or less); feed the capture from tail -n +2.")
V2_REASON = (
    "Helper convention BLOCKED (pristine execution): this command's text, once runs of / and of "
    "/./ are collapsed to 1 /, holds a word in which pristine/ starts the word past any quote, "
    "follows a /, or follows an option-shaped name, a term that the guard's docstring defines, "
    "a branch that also matches a word holding no component named pristine; that word stands "
    "after an interpreter or shell word, any option words, and any value a value option word "
    "takes (the guard's docstring defines both terms), first in a lexical segment after any "
    "NAME=VALUE-shaped words, or after a match of BODY, the pattern that the guard's docstring "
    "defines, and an optional ./, and this project's convention never executes a pristine "
    "copy in place. Allowed alternative: copy the script out of pristine before you run it.")
V2_BANNER = (
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds pristine/ at a word's start past any quote, after a /, or after an option-shaped name, "
    "in a word after an interpreter or shell word, first in a segment after any "
    "NAME=VALUE-shaped words, or after a match of the guard's BODY pattern and an optional ./; "
    "copy the script out of pristine before you run it.")
V3_REASON = (
    "Helper convention BLOCKED (bundles Bash write): this command's text, once runs of / and of "
    "/./ are collapsed to 1 /, holds the sequence edit-scripts/bundles/ in a word after a > "
    "character, in a lexical segment beside the word tee, in a segment beside sed or perl and an "
    "in-place option word, a term that the guard's docstring defines, or anywhere in a text that "
    "also holds an interpreter or awk word and a write token, quoted strings included, and this "
    "project's "
    "convention authors bundle files only with the Write tool. Allowed alternative: write the "
    "file with the Write tool, or update an existing file with the Edit tool.")
V3_BANNER = (
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds edit-scripts/bundles/ after a > character, beside tee, beside sed or perl and an "
    "in-place option word, or with an interpreter or awk word and a write token; write the file "
    "with the Write tool.")
V4_REASON = (
    "Helper convention BLOCKED (console diff): this command's text, once runs of / and of /./ "
    "are collapsed to 1 /, holds the word diff, or a word ending in /diff, at a lexical segment's "
    "start or after a match of BODY, the pattern that the guard's docstring defines, in either "
    "place after any NAME=VALUE-shaped words and listed wrapper words, each with any dash option "
    "words, number words (terms that the guard's docstring defines), and NAME=VALUE-shaped "
    "words, and from the form 4 match start to the end of its "
    "segment holds no stdout redirect (>, >>, >|, 1>, &>, or &>>; a > followed by & is not read "
    "as one, so >& counts as none) except one whose target, past any whitespace, quotes, |, or > "
    "characters, starts with /dev or /proc followed by a /, a quote, whitespace, or the segment "
    "end, and no form 4 exempting option word directly after whitespace (the guard's "
    "docstring defines both terms), and "
    "this project's convention sends every diff to a file; the "
    "vendored cnsdif guard covers only git producers. Allowed alternative: redirect the diff to "
    "a file, for example: diff -u FILE_A FILE_B > PATH.diff, or use diff -q for a brief status.")
V4_BANNER = (
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds a diff word at a segment start or after a match of the guard's BODY pattern, after "
    "any NAME=VALUE-shaped words and wrapper words with their dash option, "
    "number, and NAME=VALUE-shaped words, with no exempting stdout redirect or option word after "
    "it in its segment; redirect the diff output to a file.")


def deny(reason, banner):
    """A PreToolUse deny, in the shape the vendored hooks print on exit 0."""
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": "deny",
                                   "permissionDecisionReason": reason},
            "systemMessage": banner}


def deny_cause(cause):
    return deny("Helper conventions guard BLOCKED: {}. Fix the hook payload or the registration "
                "and re-issue the call.".format(cause),
                "Repository guard: the helper conventions guard could not verify this call: "
                "{}.".format(cause))


VERDICTS = {
    "V1": deny(V1_REASON, V1_BANNER),
    "V2": deny(V2_REASON, V2_BANNER),
    "V3": deny(V3_REASON, V3_BANNER),
    "V4": deny(V4_REASON, V4_BANNER),
}


def normalize(command):
    """Collapse each run of /, then each / followed by 1 or more ./, each in 1 regex pass.

    The second pass leaves no /./: a /./ in its output would need a / followed by ./ that the
    leftmost match had not already taken.
    """
    return re.sub(DOTSLASHES, "/", re.sub(SLASHES, "/", command))


def segments(m):
    """The lexical segments of the normalized text; quotes are not honoured, by design."""
    return re.split(SPLIT, m)


def redirect_exempts(t):
    """True if t holds a stdout redirect whose target does not start with /dev or /proc.

    A redirect is a > or >> that follows no 2 to 9, & or > (or starts t), or an &> or &>>, and is
    not followed by &; its target is the text after the run of whitespace, quotes, | and >
    characters
    that follows it. Each redirect is tried with 1 and with 2 > characters. The run ends come from
    1 pass of RUN, so the scan is linear in the length of t.
    """
    end = list(range(len(t) + 1))
    for r in RUN.finditer(t):
        for i in range(r.start(), r.end()):
            end[i] = r.end()
    for p in range(len(t)):
        if GTCHAR.match(t, p) and (p == 0 or not NOREDIR.match(t, p - 1)):
            start = p
        elif AMPCHAR.match(t, p) and GTCHAR.match(t, p + 1):
            start = p + 1
        else:
            continue
        for e in (start + 1, start + 2):
            if not GTCHAR.match(t, e - 1) or AMPCHAR.match(t, e):
                continue
            if not DEVPROC.match(t, end[e]):
                return True
    return False


def exempt(t):
    """True if t holds a DIFFOPT match, that is, a form 4 exempting option word directly after
    whitespace, or a stdout redirect that redirect_exempts() accepts."""
    return bool(DIFFOPT.search(t)) or redirect_exempts(t)


def has_cap(t):
    """True if t holds a CAP match: the same answer as re.search(CAP, t), in 1 pass.

    Every CAP match lies in 1 CAPRUN match, and a later dispatch- in a run can reach only part of
    what the first can, so only the first dispatch- of each run is tried.
    """
    for r in CAPRUN.finditer(t):
        i = t.find("dispatch-", r.start(), r.end())
        if i >= 0 and CAPTAIL.search(t, i + len("dispatch-"), r.end()):
            return True
    return False


def interp_pword(m):
    """The same answer as re.search(INTERP + OPTS + r"[ \\t\\n]+" + PWORD, m).

    Each word is tried at most once. A match has whitespace directly after INTERP, since OPTS
    opens each word it reads with whitespace and whitespace follows OPTS, so only an INTERP match
    that ends a word counts. From the next word, PWORD is tried at each word that OPTS can reach:
    after an option word, and after the value word that a VOPT word may take.
    """
    words = [(w.start(), w.group()) for w in WORD.finditer(m)]
    ends = {start + len(word): k for k, (start, word) in enumerate(words)}
    todo = [ends[i.end()] + 1 for i in re.finditer(INTERP, m) if i.end() in ends]
    seen = set()
    while todo:
        j = todo.pop()
        if j >= len(words) or j in seen:
            continue
        seen.add(j)
        start, word = words[j]
        if re.match(PWORD, m[start:start + len(word)]):
            return True
        if re.fullmatch(VOPT, word):
            todo.append(j + 1)
            if j + 1 < len(words) and not re.fullmatch(OPTWORD, words[j + 1][1]):
                todo.append(j + 2)
        elif re.fullmatch(OPTWORD, word):
            todo.append(j + 1)
    return False


def bundles_redirect(m):
    """The same answer as re.search(BUNREDIR, m), with each BUNRUN match tried once.

    A match is a word of characters other than whitespace and quotes that holds BUN, after a >
    inside that word before BUN, or after a > that precedes the word by an optional |, any
    whitespace and an optional quote.
    """
    for r in BUNRUN.finditer(m):
        last = m.rfind(BUN, r.start(), r.end())
        if last < 0:
            continue
        if GTCHAR.search(m, r.start(), last):
            return True
        k = r.start()
        if k and QUOTECHAR.match(m, k - 1):
            k -= 1
        while k and SPACECHAR.match(m, k - 1):
            k -= 1
        if k and PIPECHAR.match(m, k - 1):
            k -= 1
        if k and GTCHAR.match(m, k - 1):
            return True
    return False


def form(command):
    """The VERDICTS key of the first form whose pattern the command text matches, or None."""
    m = normalize(command)
    # Form 1: a capture-shaped word and a reader word, outside the exact feed.
    if has_cap(m) and re.search(READER, m):
        f = FEED.match(m)
        if not (f and f.group(1).startswith("/opt/cleanlanguage/tmp/")
                and re.fullmatch(CAP, f.group(1).split("/")[-1])
                and not has_cap(f.group(2))):
            return "V1"
    # Form 2: a pristine word after an interpreter, as a command word, or after a body quote.
    if interp_pword(m):
        return "V2"
    for s in segments(m):
        if re.match(HEADPWORD, s) or re.search(BODYPWORD, s):
            return "V2"
    # Form 3: the bundles sequence after >, beside tee, beside sed or perl with an in-place option
    # word, or with an interpreter or awk word and a write token.
    if bundles_redirect(m):
        return "V3"
    for s in segments(m):
        if re.search(TEE, s) and BUN in s:
            return "V3"
        if (re.search(SEDPERL, s) and BUN in s
                and re.search(INPLACE, s)):
            return "V3"
    if ((re.search(INTERP, m) or re.search(AWK, m))
            and BUN in m and re.search(WRITE, m)):
        return "V3"
    # Form 4: a diff word at a segment start, or after a body quote, with no exemption.
    for s in segments(m):
        d = DIFFSTART.search(s)
        if d and not exempt(s[d.start():]):
            return "V4"
    return None


def decide(payload):
    """The verdict for 1 parsed payload: a deny object, or None for a silent allow."""
    if not isinstance(payload, dict):
        return deny_cause("malformed hook payload: not a JSON object")
    tool = payload.get("tool_name")
    if not isinstance(tool, str):
        return deny_cause('malformed hook payload: no string "tool_name"')
    if tool != "Bash":
        return None
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        return deny_cause('malformed hook payload: no string "command" in "tool_input"')
    if len(command) > MAX_COMMAND:
        return deny_cause("command text longer than {} characters".format(MAX_COMMAND))
    found = form(command)
    return VERDICTS[found] if found else None


def no_constant(name):
    """Reject a bare NaN, Infinity, or -Infinity, which json.loads accepts but JSON does not."""
    raise ValueError("not JSON: {}".format(name))


def main(argv):
    try:
        if argv:
            raise ValueError("unknown argument {!r}".format(argv[0]))
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"), parse_constant=no_constant)
        verdict = decide(payload)
    except Exception as exc:  # fail closed: any error before the verdict denies the call
        verdict = deny_cause("guard internal error: {}".format(type(exc).__name__))
    if verdict is not None:
        sys.stdout.write(json.dumps(verdict) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
