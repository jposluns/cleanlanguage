#!/usr/bin/env python3
"""Behaviour tests for .claude/hooks/helper_conventions_guard.py, the repository Bash guard.

Each behaviour case runs the guard in a subprocess with python3 -I, passes it 1 hook payload on
stdin, and asserts exit 0, empty stderr, and the whole stdout: the exact deny line for a deny, or
the empty string for a silent allow. The deny texts are written out here in full, apart from the
guard, so any wording drift fails the comparison. A missing guard fails every behaviour case in
setUp rather than skipping it, so an absent file cannot read as a green run. Every case is 1 test
method, so the final count of the run is the number of numbered cases, 245.

Cases 1 to 130, 138 to 216, 221 to 226, 228 to 235, and 239 to 245 are Bash command texts; case
235 runs 1 subtest for each character it names; cases 171 to 175 and 180 also hold the guard's
whole run, start included, under TIME_BOUND seconds on long adversarial texts. Cases 131 to 136
and 236 to 238 are payload cases with no command text; case 137 reads only .claude/settings.json
and checks every hook, under every event and matcher, whose definition names
helper_conventions_guard: exactly 1
must, as the Bash entry. Representative examples of each accepted over-deny class and under-deny
category that .aiqt/config.md states are pinned here by case number, so a change to a pattern that
moves a pinned example fails a named case; the docstring's scope limits are not tested here.
Cases 217 to 220 and 227 read the guard's source: case 217 pins each term of the docstring's
Terms list that names a character class to that class; case 218 pins the pattern string and the
compile flags of every regex constant to a rebuild from those classes; case 219 rejects the 9
fixed patterns of LOOSE_WORDING and BARE_EXEMPTING, each a phrasing that would restate a term
more widely (wording outside those patterns is not rejected), and checks the option word terms
and the form 4 exemption wording; case 220 reads the guard and .aiqt/config.md as bytes, with no
newline translation, and checks that .aiqt/config.md holds the docstring's gap paragraph byte
for byte; case 227 parses the guard and fails if a re call, other than a re.compile call that is
the whole value of a pinned constant, takes a pattern other than a pinned constant or takes a
flags argument, if a pattern method is called on anything other than a pinned compiled
constant, or if the guard makes a character test in 1 of 5 shapes: a str.is* method call, a
membership test with a string literal on either side, a comparison with a 1-character string
literal, a call of ord() or chr(), or a startswith() or endswith() call whose argument is not 1
string literal of 2 or more characters. Those shapes do not exhaust the ways code can test a
character, and no case checks how the code combines the constants; a drift of either kind fails
only a behaviour case whose verdict it moves. Cases 221 to 226 pin a verdict that a drift of the
class of TEE, SEDPERL, AWK, HEADPWORD, DIFFSTART's flags, or SPACECHAR would move; cases 242 and
243 pin the 2 bundles_redirect() branches that read GTCHAR and PIPECHAR.

Usage: python3 -I tools/test-helper-conventions-guard.py
"""
import ast
import importlib.util
import json
import re
import string
import subprocess
import sys
import time
import tokenize
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
GUARD = REPO_ROOT / ".claude" / "hooks" / "helper_conventions_guard.py"
SETTINGS = REPO_ROOT / ".claude" / "settings.json"
CONFIG = REPO_ROOT / ".aiqt" / "config.md"
REGISTERED_COMMAND = ("python3 -I \"$CLAUDE_PROJECT_DIR/.claude/hooks/"
                      "helper_conventions_guard.py\"")
GUARD_NAME = "helper_conventions_guard"
TIMEOUT = 30
TIME_BOUND = 1.0


def deny_line(reason, banner):
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                              "permissionDecision": "deny",
                                              "permissionDecisionReason": reason},
                       "systemMessage": banner}) + "\n"


V1 = deny_line(
    "Helper convention BLOCKED (dispatch capture read): this command's text holds a "
    "capture-shaped word (dispatch-, then characters other than whitespace, a quote, /, ;, |, &, "
    "<, >, (, and ), then .out at a word boundary or *) together with a reader word (grep, cat, "
    "head, sed, awk, or less), and this project's convention withholds a capture's line 1 from "
    "direct reads. Allowed alternative: feed the capture from tail -n +2, for example: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN.",
    "Repository guard: denied a command whose text holds a capture-shaped word together with a "
    "reader word (grep, cat, head, sed, awk, or less); feed the capture from tail -n +2.")
V2 = deny_line(
    "Helper convention BLOCKED (pristine execution): this command's text, once runs of / and of "
    "/./ are collapsed to 1 /, holds a word in which pristine/ starts the word past any quote, "
    "follows a /, or follows an option-shaped name, a term that the guard's docstring defines, "
    "a branch that also matches a word holding no component named pristine; that word stands "
    "after an interpreter or shell word, any option words, and any value a value option word "
    "takes (the guard's docstring defines both terms), first in a lexical segment after any "
    "NAME=VALUE-shaped words, or after a match of BODY, the pattern that the guard's docstring "
    "defines, and an optional ./, and this project's convention never executes a pristine "
    "copy in place. Allowed alternative: copy the script out of pristine before you run it.",
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds pristine/ at a word's start past any quote, after a /, or after an option-shaped name, "
    "in a word after an interpreter or shell word, first in a segment after any "
    "NAME=VALUE-shaped words, or after a match of the guard's BODY pattern and an optional ./; "
    "copy the script out of pristine before you run it.")
V3 = deny_line(
    "Helper convention BLOCKED (bundles Bash write): this command's text, once runs of / and of "
    "/./ are collapsed to 1 /, holds the sequence edit-scripts/bundles/ in a word after a > "
    "character, in a lexical segment beside the word tee, in a segment beside sed or perl and an "
    "in-place option word, a term that the guard's docstring defines, or anywhere in a text that "
    "also holds an interpreter or awk word and a write token, quoted strings included, and this "
    "project's "
    "convention authors bundle files only with the Write tool. Allowed alternative: write the "
    "file with the Write tool, or update an existing file with the Edit tool.",
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds edit-scripts/bundles/ after a > character, beside tee, beside sed or perl and an "
    "in-place option word, or with an interpreter or awk word and a write token; write the file "
    "with the Write tool.")
V4 = deny_line(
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
    "a file, for example: diff -u FILE_A FILE_B > PATH.diff, or use diff -q for a brief status.",
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds a diff word at a segment start or after a match of the guard's BODY pattern, after "
    "any NAME=VALUE-shaped words and wrapper words with their dash option, "
    "number, and NAME=VALUE-shaped words, with no exempting stdout redirect or option word after "
    "it in its segment; redirect the diff output to a file.")
ALLOW = ""


def v6(cause):
    return deny_line(
        "Helper conventions guard BLOCKED: {}. Fix the hook payload or the registration and "
        "re-issue the call.".format(cause),
        "Repository guard: the helper conventions guard could not verify this call: "
        "{}.".format(cause))


# The git producer that the vendored cnsdif guard covers: the boundary with that guard.
GIT_DIFF = "g" + "it " + "diff"
# U+00E9, a word character that is no ASCII letter.
E_ACUTE = chr(0xE9)

# (number, Bash command text, expected stdout), in case order.
COMMAND_CASES = [
    # 1 command per form that the guard must deny, and in case 5 a second capture read.
    (1, "python3 -I -B pristine/ctx/probes/p323r7-d3probe.py", V2),
    (2, "diff -u unfixed.py tree.py", V4),
    (3, "python3 -I -c \"from pathlib import Path; Path('dist/edit-scripts/bundles/v325-d3hc-repro.py').write_text(Path('dist/edit-scripts/bundles/v325-d3hb-repro.py').read_text().replace('d3hb', 'd3hc'))\"", V3),
    (4, "grep -n HASH /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (5, "grep -o 'item 9' /opt/cleanlanguage/tmp/dispatch-combine-343d2.out", V1),
    # Wrapped, clustered and other spellings.
    (6, "bash -ec 'head /opt/cleanlanguage/tmp/dispatch-abc.out'", V1),
    (7, "bash -c -x 'head /opt/cleanlanguage/tmp/dispatch-abc.out'", V1),
    (8, "bash -ce 'grep -n HASH /opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (9, "sh -ce 'python3 -I -B pristine/ctx/probes/p.py'", V2),
    (10, "sh -lc 'python3 pristine/run.py'", V2),
    (11, "zsh -Zc 'python3 pristine/run.py'", V2),
    (12, "sh -ce 'diff -u unfixed.py tree.py'", V4),
    (13, "sh -lc 'diff -u unfixed.py tree.py'", V4),
    (14, "sh -lc 'echo x > dist/edit-scripts/bundles/y.md'", V3),
    (15, "python3 -Ic \"from pathlib import Path; Path('dist/edit-scripts/bundles/b.py').write_text('x')\"", V3),
    (16, "perl -CSD -e \"open(F, '>dist/edit-scripts/bundles/x')\"", V3),
    (17, "awk -F: '{print > \"dist/edit-scripts/bundles/x\"}' f", V3),
    (18, "stdbuf -oL grep -n ERROR /opt/cleanlanguage/tmp/dispatch-abc.out", V1),
    (19, "nice -n10 grep -n ERROR /opt/cleanlanguage/tmp/dispatch-abc.out", V1),
    (20, "nice -10 grep -n ERROR /opt/cleanlanguage/tmp/dispatch-abc.out", V1),
    (21, "env -iS 'cat /opt/cleanlanguage/tmp/dispatch-a.out'", V1),
    (22, "env - cat /opt/cleanlanguage/tmp/dispatch-a.out", V1),
    (23, "command -v cat /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (24, "head -20 /opt/cleanlanguage/tmp/dispatch-abc.out", V1),
    (25, "grep -nf /opt/cleanlanguage/tmp/dispatch-a.out /opt/cleanlanguage/tmp/notes.txt", V1),
    (26, "grep /opt/cleanlanguage/tmp/dispatch-a.out -e X /opt/cleanlanguage/tmp/notes.txt", V1),
    (27, "cat -Z /opt/cleanlanguage/tmp/dispatch-a.out", V1),
    (28, "grep --aft 1 X /opt/cleanlanguage/tmp/dispatch-a.out", V1),
    (29, "grep -n \"$PAT\" /opt/cleanlanguage/tmp/dispatch-a.out", V1),
    (30, "head $N /opt/cleanlanguage/tmp/dispatch-a.out", V1),
    (31, "wc -c <(cat /opt/cleanlanguage/tmp/dispatch-x.out)", V1),
    (32, "cat //opt/cleanlanguage/./tmp/dispatch-a.out", V1),
    (33, "V=1; grep x /opt/cleanlanguage/tmp/dispatch-$V.out", V1),
    (34, "cat /opt/cleanlanguage/tmp/dispatch-*.out", V1),
    (35, "python3 -IW ignore -B pristine/p.py", V2),
    (36, "python3 -W ignore pristine/p.py", V2),
    (37, "bash +x pristine/run.sh", V2),
    (38, "bash +o posix pristine/run.sh", V2),
    (39, "python3 pristine/$S", V2),
    (40, "./pristine/run.sh", V2),
    (41, "diff <(sort a) <(sort b)", V4),
    (42, "diff -u pristine/$f work/$f", V4),
    (43, "diff -u $OLD $NEW", V4),
    (44, "diff -u a b | less", V4),
    (45, "timeout 5 diff -u a b", V4),
    (46, "echo x > dist/edit-scripts/bundles/$N.md", V3),
    (47, "printf x | tee -a dist/edit-scripts/bundles/x.md", V3),
    (48, "sed -i s/a/b/ dist/edit-scripts/bundles/x.md", V3),
    # Routines and allowed near misses: each must allow, except case 50, whose feed path holds a
    # $, which no feed word holds, so the exact feed does not match.
    (49, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | grep -n X", ALLOW),
    (50, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-$ID.out | grep -n X", V1),
    (51, "python3 -I /opt/cleanlanguage/cleanlanguage/dist/edit-scripts/bundles/p343b-filter.py /opt/cleanlanguage/tmp/dispatch-combine-343b.out all", ALLOW),
    (52, "grep -rn \"/opt/cleanlanguage/tmp/dispatch-\" .", ALLOW),
    (53, "grep -rnA 2 \"/opt/cleanlanguage/tmp/dispatch-\" .", ALLOW),
    (54, "/usr/bin/grep -rl --exclude-dir=ctx \"/opt/cleanlanguage/tmp/dispatch-\" /opt/cleanlanguage/tmp/qa-exports/combine-343f", ALLOW),
    (55, "grep -c dispatch-combine /opt/cleanlanguage/tmp/notes.txt", ALLOW),
    (56, "grep -nC 3 dispatch-combine /opt/cleanlanguage/tmp/notes.txt", ALLOW),
    (57, "sha256sum /opt/cleanlanguage/tmp/dispatch-combine-343f.out", ALLOW),
    (58, "wc -l /opt/cleanlanguage/tmp/dispatch-combine-343f.out", ALLOW),
    (59, "find /opt/cleanlanguage/tmp -maxdepth 1 -name \"dispatch-*\" ! -name \"*.out\" -printf \"%f\\n\"", ALLOW),
    (60, "ls -la pristine/ctx", ALLOW),
    (61, "ls pristine/*", ALLOW),
    (62, "ls *.md; ls pristine/ctx", ALLOW),
    (63, "ls -1 dist/edit-scripts/bundles/v343*", ALLOW),
    (64, "ls -1 /opt/cleanlanguage/cleanlanguage/dist/edit-scripts/bundles/ | grep -E \"343|premise\"", ALLOW),
    (65, "python3 work/compare.py pristine/data.txt", ALLOW),
    (66, "python3 work/compare.py pristine/*.txt", ALLOW),
    (67, "./tools/x.sh pristine/$f", ALLOW),
    (68, "python3 tool.py pristine/data.txt", ALLOW),
    (69, "python3 -I -B /opt/cleanlanguage/tmp/val/cl-slot.py -- python3 -I -B /opt/cleanlanguage/tmp/val/work/tree/tools/test-release-dry-run-refs.py -v", ALLOW),
    (70, "diff -u a b > /opt/cleanlanguage/tmp/val341f1/unfixed-vs-tree.diff", ALLOW),
    (71, "diff -u pristine/$f work/$f > /opt/cleanlanguage/tmp/x.diff", ALLOW),
    (72, "diff -u a b 1> /opt/cleanlanguage/tmp/x.diff", ALLOW),
    (73, "diff -rq a b", ALLOW),
    (74, "diff --bri a b", ALLOW),
    (75, "awk 'NR > 1' dist/edit-scripts/bundles/x.md", ALLOW),
    (76, "awk '{print}' dist/edit-scripts/bundles/x.md > /opt/cleanlanguage/tmp/o.txt", ALLOW),
    (77, "python3 -I dist/edit-scripts/bundles/x.py > /opt/cleanlanguage/tmp/o.txt 2>&1", ALLOW),
    (78, "sed -n 27p /opt/cleanlanguage/cleanlanguage/dist/edit-scripts/bundles/v323f8g-validation.md", ALLOW),
    (79, "grep -n -F cl-slot /opt/cleanlanguage/cleanlanguage/dist/edit-scripts/bundles/v344i-validation.md", ALLOW),
    (80, "patch -p1 -d /opt/cleanlanguage/tmp/val/tree -i /opt/cleanlanguage/tmp/val/h.diff", ALLOW),
    (81, "cmp /opt/cleanlanguage/tmp/val/pristine/a.py /opt/cleanlanguage/tmp/val/tree/a.py", ALLOW),
    (82, "cp -p /opt/cleanlanguage/tmp/val/pristine/a.py /opt/cleanlanguage/tmp/val/out/a.py", ALLOW),
    (83, "python3 work/pristine_check.py", ALLOW),
    (84, "X=pristine/a; ls $X", ALLOW),
    # Accepted over-denies (lexical), pinned so that they stay visible; case 89 pins the scope of
    # a segment, its last segment being a correct deny.
    (85, "find /opt/cleanlanguage/tmp -name \"dispatch-*\" | grep -c x", V1),
    (86, "grep -c dispatch-x.out /opt/cleanlanguage/tmp/notes.txt", V1),
    (87, "sh -n pristine/run.sh", V2),
    (88, "diff -u a b | wc -l", V4),
    (89, "diff --brx a b | wc -l; diff -u a b", V4),
    (90, "grep -n write_text dist/edit-scripts/bundles/x.py; python3 -V", V3),
    (91, "echo 'see > dist/edit-scripts/bundles/x' | wc -c", V3),
    # Stated under-denies (lexical), pinned so that the accepted gaps stay true.
    (92, "grep x \"$CAP\"", ALLOW),
    (93, "P=pristine/a.py; python3 $P", ALLOW),
    (94, "cd /opt/cleanlanguage/tmp; cat dispatch-a", ALLOW),
    (95, "python3 -m pristine.mod", ALLOW),
    (96, "cp /opt/cleanlanguage/tmp/x.py dist/edit-scripts/bundles/x.py", ALLOW),
    (97, "timeout --signal KILL 5 diff -u a b", ALLOW),
    (98, "diff --brx a b", ALLOW),
    # Redirect spellings, /dev and /proc targets, and the form order (form 3 before form 4).
    (99, "diff -u a b &> /opt/cleanlanguage/tmp/x.diff", ALLOW),
    (100, "diff -u a b &>> /opt/cleanlanguage/tmp/x.diff", ALLOW),
    (101, "diff -u a b > /opt/cleanlanguage/tmp/x.diff 2>&1", ALLOW),
    (102, "diff -u a b >| /opt/cleanlanguage/tmp/x.diff", ALLOW),
    (103, "diff -u a b 2>&1", V4),
    (104, "diff -u a b 2> /opt/cleanlanguage/tmp/err.txt", V4),
    (105, "diff -u a b & wait", V4),
    (106, "diff -u a b > /dev/stdout", V4),
    (107, "diff -u a b >/dev/stdout", V4),
    (108, "diff -u a b > \"/dev/stdout\"", V4),
    (109, "diff -u a b >| /dev/stdout", V4),
    (110, "diff -u a b >> /dev/stdout", V4),
    (111, "diff -u a b 1> /dev/tty", V4),
    (112, "diff -u a b &> /dev/stderr", V4),
    (113, "diff -u a b &>> /dev/stderr", V4),
    (114, "diff a b > /dev/null", V4),
    (115, "diff -u a b > /proc/self/fd/1", V4),
    (116, "diff -u a b > devnotes.diff", ALLOW),
    (117, "diff -u a b > dist/edit-scripts/bundles/x.diff", V3),
    # The boundary with the vendored cnsdif guard: a git diff allows here, a standalone diff denies.
    (118, GIT_DIFF, ALLOW),
    (119, "diff -u val341f1/base.py val341f1/head.py", V4),
    (120, "diff -u val341f1/*.py head.py", V4),
    # A redirect to a relative file, 1 command per form with a nonexistent or /dev/null target
    # (cases 122 to 125), and a diff of /dev/null to a file (case 126).
    (121, "diff -u a b > x.diff", ALLOW),
    (122, "grep -n ERROR /opt/cleanlanguage/tmp/dispatch-nonexistent.out", V1),
    (123, "python3 pristine/nonexistent.py", V2),
    (124, "echo x > dist/edit-scripts/bundles/live-check-denied.tmp", V3),
    (125, "diff -u /dev/null /dev/null", V4),
    (126, "diff -u /dev/null /dev/null > /opt/cleanlanguage/tmp/live-343.diff", ALLOW),
    # The capture-shaped-word over-deny in a here-document body.
    (127, "cat <<EOF > notes.txt\ngrep x /opt/cleanlanguage/tmp/dispatch-a.out\nEOF", V1),
    # The unlisted-word under-deny: tail reads a capture's line 1.
    (128, "tail -n +1 /opt/cleanlanguage/tmp/dispatch-a.out", ALLOW),
    (129, "tail /opt/cleanlanguage/tmp/dispatch-a.out", ALLOW),
    # An interpreter's + option word that holds an expansion.
    (130, "bash +$X pristine/run.sh", V2),
    # The normalization: the leading // collapses, so the exact feed holds.
    (138, "tail -n +2 //opt/cleanlanguage/tmp/dispatch-x.out | grep -n X", ALLOW),
    # The console-diff over-deny's quoted-diff member, and the name-or-position under-deny's
    # relative path after cd for forms 2 and 3.
    (139, "grep -c \"diff a\" x", V4),
    (140, "cd pristine; python3 run.py", ALLOW),
    (141, "cd dist/edit-scripts; echo x > bundles/y.md", ALLOW),
    # The bundles-text over-deny's sed or perl member: an in-place option word, no in-place edit.
    (142, "perl -Mstrict -ne 'print if /x/' dist/edit-scripts/bundles/x.md", V3),
    (143, "grep -ri perl dist/edit-scripts/bundles/", V3),
    # The option-spelling under-deny, the match scope: a listed wrapper's own -v before the diff word.
    (144, "timeout -v 5 diff -u a b", ALLOW),
    (145, "env -v diff -u a b", ALLOW),
    # The option-spelling under-deny, a quoted operand: a > inside it.
    (146, "diff -u 'a>b' c", ALLOW),
    # The option-spelling under-deny, the single-character lookbehind: a file descriptor whose last
    # digit is 0 or 1.
    (147, "diff -u a b 0> /opt/cleanlanguage/tmp/x", ALLOW),
    (148, "diff -u a b 10> /opt/cleanlanguage/tmp/x", ALLOW),
    # The option-spelling under-deny, the lexical split: a process substitution cuts the redirect's
    # target away.
    (149, "diff -u a b > >(cat)", ALLOW),
    # The option-spelling under-deny, the single-character lookbehind: <>, a named descriptor, and
    # an escaped >.
    (150, "diff -u a b <> x", ALLOW),
    (151, "diff -u a b {fd}> x", ALLOW),
    (152, "diff -u --label=x\\>y a b", ALLOW),
    # The option-spelling under-deny, a quoted operand: an exempting option word inside it.
    (153, "diff -u \"x -q y\" b", ALLOW),
    # The unrun-pristine-word over-deny: a segment head that the split opens inside a quoted
    # string (the python3 -I -c shutil copy-out included), and a quoted string after BODY.
    (154, "python3 -I -c \"import shutil; shutil.copyfile('pristine/a.py', 'work/a.py')\"", V2),
    (155, "grep -n \"x;pristine/a\" notes.txt", V2),
    (156, "echo \"see (pristine/run.sh)\"", V2),
    (157, "grep -c 'pristine/run.sh' notes", V2),
    # Copy-out spellings that allow: the pristine path is no segment head and does not follow BODY;
    # in case 159 it follows a quote inside the -c body.
    (158, "cp pristine/a.py work/a.py", ALLOW),
    (159, "python3 -I -c \"import shutil; src = 'pristine/a.py'; shutil.copyfile(src, 'work/a.py')\"", ALLOW),
    # The pristine component boundary: pristine/ starts the word, follows a /, or follows the = that
    # ends an option-shaped name (a + or -, then [-\w]*); any other = is part of the component.
    (160, "python3 not+pristine/run.py", ALLOW),
    (161, "python3 data@pristine/run.py", ALLOW),
    (162, "node --require=pristine/a.js", V2),
    (163, "python3 x/pristine/run.py", V2),
    # The bundles-text over-deny's tee and awk members.
    (164, "grep -n tee dist/edit-scripts/bundles/x.md", V3),
    (165, "echo awk write_text dist/edit-scripts/bundles/x", V3),
    # The expansion under-deny's quote removal on a guarded word.
    (166, "\\diff -u a b", ALLOW),
    (167, "'diff' -u a b", ALLOW),
    (168, "grep x /opt/cleanlanguage/tmp/dispatch-\"a\".out", ALLOW),
    # OPTS: a value-taking option word may still stand before the pristine word.
    (169, "python3 -W pristine/p.py", V2),
    (170, "python3 -W -W x pristine/p.py", V2),
    # Cases 171 to 175 are in TIMED_CASES. The console-diff over-deny: a segment head that the split
    # opens inside a quoted string.
    (176, "grep -n \"x; diff a\" notes.txt", V4),
    # The pristine component boundary: an = that ends no option-shaped name is part of the
    # component, so no component is named pristine; a later pristine/ after a / still matches.
    (177, "python3 data=pristine/run.py", ALLOW),
    (178, "python3 ./data=pristine/run.py", ALLOW),
    (179, "python3 x=a/pristine/run.py", V2),
    # Case 180 is in TIMED_CASES. The console-diff over-deny: >& is never read as a stdout redirect.
    (181, "diff -u a b >& /opt/cleanlanguage/tmp/x.diff", V4),
    # The unrun-pristine-word over-deny, by its mechanism: the guard does not model bash
    # execution, so a pristine word at the command head of any lexical segment denies whether or
    # not bash runs it: an inactive branch, a function body, an array, arithmetic, a comment, and
    # an assignment-shaped prefix that bash does not take as an assignment.
    (182, "true || pristine/run.sh", V2),
    (183, "f() {\npristine/run.sh\n}", V2),
    (184, "a=(pristine/a.py b)", V2),
    (185, "echo $((pristine/2))", V2),
    (186, "ls # ; pristine/run.sh", V2),
    (187, "1=x pristine/run.sh", V2),
    # The textual-path over-deny: no .. is resolved, so a pristine component denies though a later
    # .. leaves it, and a redirect target that starts with /dev counts as a console target.
    (188, "python3 pristine/../work/a.py", V2),
    (189, "diff -u a b > /dev/../tmp/x.diff", V4),
    # The option-shaped-word over-deny: PWORD's sign, [-\w]*, = branch applies in every position,
    # to a word that is not an option, and \w is Python's Unicode class (U+00BC is numeric).
    (190, "python3 +x=pristine/run.py", V2),
    (191, "-x=pristine/run.sh", V2),
    (192, "python3 --" + chr(0xBC) + "=pristine/a.py", V2),
    # The unrun-pristine-word over-deny after BODY: pristine/ is read at the start of the quoted
    # string, past any whitespace after the quote and an optional ./ (cases 193 and 194), and not
    # after another word of that string (case 195).
    (193, "grep -c ' pristine/run.sh' notes", V2),
    (194, "grep -c './\"pristine/run.sh\"' notes", V2),
    (195, "grep -c 'x pristine/run.sh' notes", ALLOW),
    # The console-diff over-deny: whitespace after the quote, NAME=VALUE-shaped words after a
    # wrapper word, and a redirect target that is /dev once runs of / and of /./ are collapsed.
    (196, "grep -c \"  diff a\" x", V4),
    (197, "true || env FOO=1 diff a b", V4),
    (198, "diff -u a b > //dev/null", V4),
    (199, "diff -u a b > /./dev/null", V4),
    # The option-shaped-word over-deny after BODY and ./: bash runs run.sh from ./--x=pristine.
    (200, "sh -c './--x=pristine/run.sh'", V2),
    # Form 3 reads the normalized text: the bundles sequence holds once // collapses.
    (201, "echo x > dist/edit-scripts//bundles/y.md", V3),
    # Where BODY does not match, no quoted string is read: after a --count or a -c1, or after a -c
    # that opens its segment, the unrun-pristine-word (cases 202 to 204) and console-diff (cases
    # 205 to 207) over-denies do not reach the string.
    (202, "grep --count 'pristine/run.sh' notes", ALLOW),
    (203, "grep -c1 'pristine/run.sh' notes", ALLOW),
    (204, "x;-c 'pristine/run.sh'", ALLOW),
    (205, "grep --count \"diff a\" x", ALLOW),
    (206, "grep -c1 \"diff a\" x", ALLOW),
    (207, "x;-c 'diff a b'", ALLOW),
    # The option word classes read ASCII letters only: with U+00E9 in it, an option word is no
    # body option word (cases 208 to 210), no value option word (case 211), and no brief option
    # word (cases 213 and 214); with U+00E9 before its i, it is no in-place option word (case
    # 212), while after the i an in-place option word takes any characters other than whitespace,
    # so -iU+00E9 is one (case 241).
    (208, "grep -c" + E_ACUTE + " 'pristine/run.sh' notes", ALLOW),
    (209, "grep -" + E_ACUTE + "c 'pristine/run.sh' notes", ALLOW),
    (210, "grep -c" + E_ACUTE + " \"diff a\" x", ALLOW),
    (211, "python3 -" + E_ACUTE + "W x pristine/p.py", ALLOW),
    (212, "perl -" + E_ACUTE + "i dist/edit-scripts/bundles/x.md", ALLOW),
    (213, "diff -" + E_ACUTE + "q a b", V4),
    (214, "diff -q" + E_ACUTE + " a b", V4),
    # The option-spelling under-deny, the match scope: the exemption is searched from the form 4
    # match start, so a body option word that is also a brief option word exempts.
    (215, "grep -cq \"diff a\" x", ALLOW),
    (216, "sh -Sq 'diff a b'", ALLOW),
    # A verdict that a drift of a pinned constant's class would move: a _ is a word character, so
    # _tee, _sed, and _awk are no named words (cases 221 to 223); U+00A0 is no whitespace, so
    # X=1U+00A0pristine/run.sh is 1 NAME=VALUE-shaped word and the command head reads no pristine
    # word after it (case 224); U+00E9 is a word character under the default flags,
    # so XU+00E9=1 is a NAME=VALUE-shaped word before the diff word (case 225); and a tab is
    # whitespace between > and a bundles path (case 226).
    (221, "echo _tee dist/edit-scripts/bundles/x", ALLOW),
    (222, "echo _sed -i dist/edit-scripts/bundles/x", ALLOW),
    (223, "echo _awk write_text dist/edit-scripts/bundles/x", ALLOW),
    (224, "X=1" + chr(0xA0) + "pristine/run.sh", ALLOW),
    (225, "X" + E_ACUTE + "=1 diff a b", V4),
    (226, "echo x >\tdist/edit-scripts/bundles/y", V3),
    # The exact feed takes 1 feed word, a term the guard's docstring defines: a capture read
    # through a < redirect (case 228), a second command joined to the feed path by a ; (case 229),
    # and a quote in the feed path (case 230) each deny; the plain feed allows (case 231).
    (228, "cat</opt/cleanlanguage/tmp/dispatch-x.out | grep -n z", V1),
    (229, "tail -n +2 /opt/cleanlanguage/tmp/x;cat</opt/cleanlanguage/tmp/dispatch-x.out | grep -n z",
     V1),
    (230, "tail -n +2 /opt/cleanlanguage/tmp/\"d\"/dispatch-x.out | grep -n z", V1),
    (231, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | grep -n z", ALLOW),
    # Whitespace is bash's word separators: U+00A0, U+3000, and U+000B leave a-q 1 word, so no -q
    # exempts (cases 232 to 234); case 235 runs every character of Python's Unicode \s class
    # other than the newline, which also splits a segment.
    (232, "diff -u a\u00a0-q b", V4),
    (233, "diff -u a\u3000-q b", V4),
    (234, "diff -u a\x0b-q b", V4),
    # The option-spelling under-deny, the redirect order: a later 1>&2 does not undo an exempting
    # redirect (case 239); the name-or-position under-deny: DIFFSTART reads no diff word that a
    # redirect operator follows directly (case 240).
    (239, "diff a b > x 1>&2", ALLOW),
    (240, "diff</dev/null a b", ALLOW),
    # An in-place option word takes any characters other than whitespace after its i.
    (241, "perl -i" + E_ACUTE + " dist/edit-scripts/bundles/x.md", V3),
    # The 2 bundles_redirect() branches that read GTCHAR and PIPECHAR: a > inside the word before
    # the bundles sequence (case 242), and a >| whose | stands apart from the word (case 243).
    (242, "echo x>dist/edit-scripts/bundles/y", V3),
    (243, "echo x >| dist/edit-scripts/bundles/y", V3),
    # The length bound: a command text of 1000000 characters is matched (case 244); 1 more
    # character denies before any pattern is read (case 245).
    (244, "echo " + "a" * 999995, ALLOW),
    (245, "echo " + "a" * 999996, v6("command text longer than 1000000 characters")),
]

# (number, Bash command text, expected stdout): long adversarial texts whose whole guard run, start
# included, must end under TIME_BOUND seconds; each pattern part they reach is linear.
TIMED_CASES = [
    (171, "python3" + " -W" * 200 + " x; diff -u a b", V4),
    (172, "diff -" + "q" * 20000 + "1 a b", V4),
    (173, "echo -" + "c" * 20000 + "1 x", ALLOW),
    (174, "sh -c '" + " " * 20000 + "x'", ALLOW),
    (175, "diff a b" + " >" * 20000 + " /dev/null", V4),
    (180, "echo " + "a" * 100000 + "/." * 100000 + "/ x", ALLOW),
]

# (number, raw stdin, expected stdout): payload cases with no command text.
PAYLOAD_CASES = [
    (131, "not json", v6("guard internal error: JSONDecodeError")),
    (132, "[1, 2]", v6("malformed hook payload: not a JSON object")),
    (133, json.dumps({"tool_name": 1}), v6('malformed hook payload: no string "tool_name"')),
    (134, json.dumps({"tool_name": "Bash", "tool_input": {}}),
     v6('malformed hook payload: no string "command" in "tool_input"')),
    (135, json.dumps({"tool_name": "Read", "tool_input": {
        "file_path": "/opt/cleanlanguage/tmp/dispatch-abc.out"}}), ALLOW),
    (136, json.dumps({"tool_name": "Write", "tool_input": {
        "file_path": "dist/edit-scripts/bundles/live-check-allowed.tmp", "content": "x\n"}}),
     ALLOW),
    # A bare NaN, Infinity, or -Infinity is not JSON, so the payload denies though its command
    # allows.
    (236, '{"tool_name": "Bash", "tool_input": {"command": "ls"}, "x": NaN}',
     v6("guard internal error: ValueError")),
    (237, '{"tool_name": "Bash", "tool_input": {"command": "ls"}, "x": Infinity}',
     v6("guard internal error: ValueError")),
    (238, '{"tool_name": "Bash", "tool_input": {"command": "ls"}, "x": -Infinity}',
     v6("guard internal error: ValueError")),
]

# Bash splits words only on a space, a tab, and a newline; every other character of Python's
# Unicode \s class, enumerated here from Python, is no word separator.
SEPARATORS = " \t\n"
NON_SEPARATORS = [chr(i) for i in range(0x110000)
                  if re.fullmatch(r"\s", chr(i)) and chr(i) not in SEPARATORS]


def bash_payload(command):
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                       "tool_input": {"command": command}})


class Behaviour(unittest.TestCase):
    def setUp(self):
        if not GUARD.is_file():
            self.fail("guard missing: {}".format(GUARD))

    def check(self, stdin, expected):
        proc = subprocess.run([sys.executable, "-I", str(GUARD)], input=stdin.encode("utf-8"),
                              capture_output=True, timeout=TIMEOUT, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr.decode("utf-8"), "")
        self.assertEqual(proc.stdout.decode("utf-8"), expected)

    def test_case_235(self):
        # Each character of Python's Unicode \s class that bash does not split words on leaves
        # a-q 1 word, so no -q exempts; a space or a tab before the -q exempts.
        self.assertTrue({chr(0xA0), chr(0x3000), chr(0x0B)} <= set(NON_SEPARATORS))
        for char in NON_SEPARATORS + [" ", "\t"]:
            with self.subTest(char="U+{:04X}".format(ord(char))):
                self.check(bash_payload("diff -u a" + char + "-q b"),
                           ALLOW if char in SEPARATORS else V4)


def add_case(number, stdin, expected):
    def test(self):
        self.check(stdin, expected)
    test.__name__ = "test_case_{:03d}".format(number)
    setattr(Behaviour, test.__name__, test)


def add_timed_case(number, command, expected):
    def test(self):
        start = time.monotonic()
        self.check(bash_payload(command), expected)
        self.assertLess(time.monotonic() - start, TIME_BOUND)
    test.__name__ = "test_case_{:03d}".format(number)
    setattr(Behaviour, test.__name__, test)


for _number, _command, _expected in COMMAND_CASES:
    add_case(_number, bash_payload(_command), _expected)
for _number, _command, _expected in TIMED_CASES:
    add_timed_case(_number, _command, _expected)
for _number, _stdin, _expected in PAYLOAD_CASES:
    add_case(_number, _stdin, _expected)


class Registration(unittest.TestCase):
    def test_case_137(self):
        # Every hook under every event and matcher whose definition names the guard, so a second
        # registration under another matcher or event, or with an argument, is counted too.
        settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
        found = [(event, entry.get("matcher"), hook)
                 for event, entries in settings.get("hooks", {}).items()
                 for entry in entries
                 for hook in entry.get("hooks", [])
                 if GUARD_NAME in json.dumps(hook)]
        self.assertEqual(found, [("PreToolUse", "Bash",
                                  {"type": "command", "command": REGISTERED_COMMAND,
                                   "timeout": 10})])


# The docstring's Terms list, each definition as the docstring holds it once its whitespace runs
# are collapsed to 1 space. A term with a character class maps to that class, to the class as its
# definition shows it (None: Python's own class, named as such), and to the exact set of
# characters it must match among the first CODE_POINTS code points, U+3000 included.
TERM_DEFINITIONS = [
    "an ASCII letter: a character from A to Z or from a to z, the class [A-Za-z]; no other "
    "character, U+00E9 included, is an ASCII letter;",
    "an ASCII digit: a character from 0 to 9, the class [0-9];",
    "a word character: a character of Python's Unicode \\w class, that is, _ or a character for "
    "which str.isalnum() is true, U+00E9 and numeric characters such as U+00BC included;",
    r"whitespace: a space, a tab, or a newline, the characters bash splits words on, the class "
    r"[ \t\n]; no other character is whitespace, U+000B, U+00A0, U+3000, and the other "
    r"characters of Python's Unicode \s class included;",
    "a sign: a + or a -, the class [-+];",
    "a quote: a ' or a \", the class ['\"];",
    "a word: a run of characters other than whitespace;",
    r"a feed word: a word of 1 or more characters, none of them whitespace, a quote, a backslash, "
    r"or 1 of ;, &, |, <, >, (, ), `, and $, the class [^ \t\n;&|<>()`$'\"\\]; so it holds no "
    r"command separator, redirect operator, quote, escape, or expansion;",
    "a named word: 1 of the names a pattern lists, with no word character, ., or - directly before "
    "or after it; the reader words, the interpreter or shell words, and the words tee, sed, perl, "
    "and awk below are named words;",
    r"a NAME=VALUE-shaped word: a word that matches \w+=[^ \t\n]*, that is, 1 or more word "
    r"characters, an =, and any characters other than whitespace (a NAME of ASCII digits "
    r"included);",
    "an option-shaped name: a sign, then any run of - and word characters, then an =;",
    "an option word: a word of a sign and 1 or more characters other than whitespace, such as -x "
    "or +x; each option word term below names a subset of these words;",
    "a dash option word: an option word whose sign is a -;",
    "a number word: a word of an ASCII digit and any word characters and .;",
    "a body option word: a word of a - and 1 or more ASCII letters, at least 1 of them a c or an S;",
    "a value option word: a word of a sign, any ASCII letters, and a final W, X, o, or O;",
    "an in-place option word: a word of a - and a run of ASCII letters that holds an i, then any "
    "characters other than whitespace (such as -ri, -Mstrict, or -i.bak), or a word of --in-place "
    "and any characters other than whitespace;",
    "a brief option word: a word of a - and 1 or more ASCII letters, at least 1 of them a q;",
    "a form 4 exempting option word: a brief option word, a word opening with --br, --help, or "
    "--version, or the word -v;",
    "the form 4 match start: the start of the leftmost DIFFSTART match in a segment, that is, the "
    "segment start, or the whitespace character directly before the body option word of a BODY "
    "match.",
]
LETTER = "[A-Za-z]"
DIGIT = "[0-9]"
WORDCH = r"\w"
SPACE = r"[ \t\n]"
NONSPACE = r"[^ \t\n]"
SIGN = "[-+]"
QUOTE = r"['\"]"
# The members of the whitespace class and of the quote class as the code writes them inside a
# larger class.
_SPACES = SPACE[1:-1]
_QUOTES = QUOTE[1:-1]
_FEEDCHAR = "[^" + _SPACES + ";&|<>()`$" + _QUOTES + "\\\\]"
CODE_POINTS = 0x3001
TERM_CLASSES = [
    ("an ASCII letter", LETTER, LETTER, set(string.ascii_letters)),
    ("an ASCII digit", DIGIT, DIGIT, set(string.digits)),
    ("a word character", WORDCH, None,
     {chr(i) for i in range(CODE_POINTS) if chr(i).isalnum() or chr(i) == "_"}),
    ("whitespace", SPACE, SPACE, set(SEPARATORS)),
    ("a sign", SIGN, SIGN, set("+-")),
    ("a quote", QUOTE, "['\"]", set("'\"")),
    ("a feed word", _FEEDCHAR, _FEEDCHAR,
     {chr(i) for i in range(CODE_POINTS) if chr(i) not in SEPARATORS + ";&|<>()`$'\"\\"}),
]


def _named(names):
    return "(?<![" + WORDCH + ".-])(?:" + names + ")(?![" + WORDCH + ".-])"


# Every regex constant of the guard, rebuilt from the term classes above, so a change to any class
# a constant uses (BODY's option word class [A-Za-z], for example) fails case 218.
_NOQUOTE = "[^" + _SPACES + _QUOTES + "]"
_NAMEVAL = WORDCH + "+=" + NONSPACE + "*"
_VOPT = SIGN + LETTER + "*[WXoO](?!" + NONSPACE + ")"
_BODY = SPACE + "-(?=" + LETTER + "*[cS])" + LETTER + "*" + SPACE + "+" + QUOTE + SPACE + "*"
_BUN = "edit-scripts/bundles/"
_PWORD = (QUOTE + "?(?:" + SIGN + "[-" + WORDCH + "]*=|" + _NOQUOTE + "*/)?pristine/" + _NOQUOTE
          + "*")
_WRAP = ("(?:(?:env|nice|nohup|stdbuf|timeout|command|time|exec|xargs|sudo)(?:" + SPACE + "+(?:-"
         + NONSPACE + "+|" + DIGIT + "[" + WORDCH + ".]*|" + _NAMEVAL + "))*" + SPACE + "+)")
PINNED_PATTERNS = {
    "CAP": "dispatch-[^" + _SPACES + _QUOTES + "/;|&<>()]*(?:\\.out\\b|\\*)",
    "CAPRUN": "[^" + _SPACES + _QUOTES + "/;|&<>()]+",
    "CAPTAIL": "\\.out\\b|\\*",
    "READER": _named("grep|cat|head|sed|awk|less"),
    "FEEDWORD": _FEEDCHAR + "+",
    "FEED": "^" + SPACE + "*tail -n \\+2 (" + _FEEDCHAR + "+) \\| (.*)$",
    "INTERP": _named("python[" + DIGIT[1:-1] + ".]*|bash|sh|dash|zsh|ksh|perl|ruby|node|source"),
    "VOPT": _VOPT,
    "OPTS": ("(?:" + SPACE + "+(?:" + _VOPT + "(?:" + SPACE + "+(?!" + SIGN + NONSPACE + ")"
             + NONSPACE + "+)?|(?!" + _VOPT + ")" + SIGN + NONSPACE + "+))*"),
    "WORD": NONSPACE + "+",
    "PWORD": _PWORD,
    "BODY": _BODY,
    "BUN": _BUN,
    "INPLACE": (SPACE + "(?:-" + LETTER + "*i" + NONSPACE + "*|--in-place" + NONSPACE + "*)(?:"
                + SPACE + "|$)"),
    "WRITE": ("(?:write_text|write_bytes|(?<![" + WORDCH + ".])open" + SPACE + "*\\(|\\.write"
              + SPACE + "*\\(|shutil\\.|copyfile|printf?" + SPACE + "*>)"),
    "WRAP": _WRAP,
    "DIFFSTART": ("(?:^" + SPACE + "*|" + _BODY + ")(?:" + _NAMEVAL + SPACE + "+)*" + _WRAP
                  + "*(?:" + NONSPACE + "*/)?diff(?:" + SPACE + "|$)"),
    "DIFFOPT": (SPACE + "-(?=" + LETTER + "*q)" + LETTER + "*(?:" + SPACE + "|$)|" + SPACE
                + "--br" + WORDCH + "*|" + SPACE + "--help|" + SPACE + "--version|" + SPACE
                + "-v(?:" + SPACE + "|$)"),
    "BUNREDIR": ">{1,2}\\|?" + SPACE + "*" + QUOTE + "?" + _NOQUOTE + "*" + _BUN,
    "BUNRUN": _NOQUOTE + "+",
    "RUN": "[" + _SPACES + _QUOTES + "|>]+",
    "DEVPROC": "/(?:dev|proc)(?:/|[" + _QUOTES + _SPACES + "]|$)",
    "SPLIT": "\\|\\||&&|(?<![>&])&(?![>&])|(?<!>)\\||[;\\n(`]|\\$\\(",
    "SLASHES": "/+",
    "DOTSLASHES": "/(?:\\./)+",
    "OPTWORD": SIGN + NONSPACE + "+",
    "HEADPWORD": (SPACE + "*(?:" + _NAMEVAL + SPACE + "+)*(?!" + WORDCH + "+=)" + _PWORD),
    "BODYPWORD": _BODY + "(?:\\./)?" + _PWORD,
    "TEE": _named("tee"),
    "SEDPERL": _named("sed|perl"),
    "AWK": _named("awk"),
    "SPACECHAR": SPACE,
    "QUOTECHAR": QUOTE,
    "NOREDIR": "[2-9&>]",
    "GTCHAR": ">",
    "AMPCHAR": "&",
    "PIPECHAR": "\\|",
}
# The compile flags of every constant: a compiled constant's own flags, or the flags a string
# constant compiles with (case 227 checks that no re call, other than a re.compile call that is
# the whole value of a pinned constant, takes a flags argument).
PINNED_FLAGS = {name: re.UNICODE for name in PINNED_PATTERNS}
PINNED_FLAGS["FEED"] = re.UNICODE | re.DOTALL
# Wording that would state a term more widely or loosely than its definition: each must be absent
# from every checked text (the docstring, the mirrored paragraph, and every reason and banner).
LOOSE_WORDING = [
    r"(?<!ASCII )\bletters?\b",
    r"\bother than space\b",
    r"as form 2 defines it",
    r"\boption word holding\b",
    r"\bfrom that position\b",
    r"\bsign and more characters\b",
    r"\(an option word\)",
    r"\bsingle-dash option word\b",
]
# Each option word term as the texts that name it must use it, so each says which words it means.
OPTION_WORD_USES = [
    ("docstring", "OPTS: any run of option words,"),
    ("docstring", "each a dash option word, a number word,"),
    ("V2_REASON", "any option words, and any value a value option word takes (the guard's "
                  "docstring defines both terms)"),
    ("V4_REASON", "each with any dash option words, number words (terms that the guard's "
                  "docstring defines)"),
]
# The option word class, stated once: in its definition in the docstring, in no other text.
OPTION_WORD_CLASS = "a sign and 1 or more characters other than whitespace"
# DIFFOPT reads an exempting word only directly after whitespace, so every use of the form 4
# exempting term other than its definition and the DIFFOPT entry says so.
BARE_EXEMPTING = (r"(?<!- a )(?<!then a )form 4 exempting option word"
                  r"(?! directly after whitespace)")
RE_ARITY = {"search": 2, "match": 2, "fullmatch": 2, "finditer": 2, "findall": 2, "split": 2,
            "sub": 3}
PATTERN_METHODS = {"match", "search", "fullmatch", "finditer", "findall", "sub", "subn"}
STR_TESTS = {name for name in dir(str) if name.startswith("is")}
MIRROR_START = "Accepted gaps of the lexical check, stated by mechanism."
MIRROR_END = "makes unlikely but does not rule out.\n"


def load_guard():
    spec = importlib.util.spec_from_file_location("helper_conventions_guard", str(GUARD))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def flat(text):
    return " ".join(text.split())


def comments(path):
    with path.open("rb") as f:
        return "\n".join(t.string for t in tokenize.tokenize(f.readline)
                         if t.type == tokenize.COMMENT)


def is_re(node, attr):
    """True if node is a call of re.<attr> (of any re function when attr is None)."""
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == "re"
            and attr in (None, node.func.attr))


def is_str(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def mirrored(doc):
    start = doc.index(MIRROR_START)
    return doc[start:doc.index(MIRROR_END, start) + len(MIRROR_END)]


class DefinedTerms(unittest.TestCase):
    def setUp(self):
        if not GUARD.is_file():
            self.fail("guard missing: {}".format(GUARD))
        self.guard = load_guard()
        self.doc = self.guard.__doc__
        self.texts = {"docstring": self.doc,
                      "config.md mirror": mirrored(self.doc)}
        for name in sorted(vars(self.guard)):
            if name.endswith(("_REASON", "_BANNER")):
                self.texts[name] = getattr(self.guard, name)
        self.comments = {"guard comments": comments(GUARD),
                         "suite comments": comments(Path(__file__).resolve())}
        for name, value in sorted(vars(self.guard).items()):
            if callable(value) and getattr(value, "__module__", "") == self.guard.__name__:
                self.comments[name + "() docstring"] = value.__doc__ or ""

    def test_case_217(self):
        # Each term is defined once in the docstring, and each class term's class matches exactly
        # the characters its definition names.
        flat_doc = flat(self.doc)
        for definition in TERM_DEFINITIONS:
            self.assertEqual(flat_doc.count(definition), 1, definition)
        for term, cls, shown, members in TERM_CLASSES:
            definition = [d for d in TERM_DEFINITIONS if d.startswith(term + ":")]
            self.assertEqual(len(definition), 1, term)
            if shown is None:
                self.assertIn("Python's Unicode " + cls + " class", definition[0])
            else:
                self.assertIn("the class " + shown, definition[0])
            matched = {chr(i) for i in range(CODE_POINTS) if re.fullmatch(cls, chr(i))}
            self.assertEqual(matched, members, term)
        self.assertFalse(re.fullmatch(LETTER, E_ACUTE))
        self.assertTrue(re.fullmatch(WORDCH, E_ACUTE))

    def test_case_218(self):
        # Every regex constant of the guard equals its rebuild from the term classes, no constant
        # is left unpinned, and the docstring describes each one by name.
        found = {}
        for name, value in vars(self.guard).items():
            if not name.isupper() or name.endswith(("_REASON", "_BANNER")) or name == "VERDICTS":
                continue
            if isinstance(value, re.Pattern):
                found[name] = value.pattern
            elif isinstance(value, str):
                found[name] = value
        self.assertEqual(found, PINNED_PATTERNS)
        flags = {name: (value if isinstance(value, re.Pattern) else re.compile(value)).flags
                 for name, value in ((n, getattr(self.guard, n)) for n in PINNED_PATTERNS)}
        self.assertEqual(flags, PINNED_FLAGS)
        for name in PINNED_PATTERNS:
            self.assertRegex(self.doc, r"\b" + name + r"(?::| is )", name)

    def test_case_219(self):
        # No checked text restates a term more widely, str.isalnum() is named only in the word
        # character definition, and each reason that names a defined term points to the docstring.
        # The option word class is stated once, each text that names an option word term uses the
        # term that says which words it means, and each use of the form 4 exempting term names
        # the whitespace DIFFOPT needs before the word.
        for label, text in list(self.texts.items()) + list(self.comments.items()):
            for pattern in LOOSE_WORDING + [BARE_EXEMPTING]:
                self.assertEqual(re.findall(pattern, flat(text)), [], (label, pattern))
            expected = 1 if label == "docstring" else 0
            self.assertEqual(flat(text).count(OPTION_WORD_CLASS), expected, label)
        for label, phrase in OPTION_WORD_USES:
            self.assertEqual(flat(self.texts[label]).count(phrase), 1, (label, phrase))
        for label, text in self.texts.items():
            expected = 1 if label == "docstring" else 0
            self.assertEqual(text.count("isalnum"), expected, label)
            if label.endswith("_REASON"):
                for term in ("option-shaped name", "in-place option word", "form 4 match start",
                             "form 4 exempting option word", "BODY", "option word",
                             "number word"):
                    if term in text:
                        self.assertIn("the guard's docstring", text, (label, term))

    def test_case_227(self):
        # Every re call in the guard, other than a re.compile call that is the whole value of a
        # pinned constant, takes a pinned constant as its pattern and no flags argument; re.compile
        # appears only as the whole value of a pinned constant, a pattern method is called only on
        # a pinned compiled constant, and the guard makes no character test in any of the 5 shapes
        # the guard's docstring lists.
        tree = ast.parse(GUARD.read_text(encoding="utf-8"))
        imports = [(a.name, a.asname) for n in ast.walk(tree)
                   if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names]
        self.assertEqual(imports, [("json", None), ("re", None), ("sys", None)])
        self.assertFalse([n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)])
        compiles = set()
        for node in tree.body:
            if isinstance(node, ast.Assign) and is_re(node.value, "compile"):
                self.assertEqual(len(node.targets), 1)
                self.assertIn(node.targets[0].id, PINNED_PATTERNS)
                self.assertLessEqual(len(node.value.args), 2)
                self.assertEqual(node.value.keywords, [])
                compiles.add(id(node.value))
        compiled = {name for name in PINNED_PATTERNS
                    if isinstance(getattr(self.guard, name), re.Pattern)}
        for node in ast.walk(tree):
            where = "line {}".format(getattr(node, "lineno", 0))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                self.assertNotIn(node.func.id, ("ord", "chr"), where)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                attr = node.func.attr
                self.assertNotIn(attr, STR_TESTS, where)
                if attr in ("startswith", "endswith"):
                    self.assertEqual(node.keywords, [], where)
                    self.assertEqual(len(node.args), 1, where)
                    self.assertTrue(is_str(node.args[0]) and len(node.args[0].value) >= 2, where)
                if is_re(node, None):
                    if id(node) in compiles:
                        continue
                    self.assertIn(attr, RE_ARITY, where)
                    self.assertEqual(len(node.args), RE_ARITY[attr], where)
                    self.assertEqual(node.keywords, [], where)
                    self.assertIsInstance(node.args[0], ast.Name, where)
                    self.assertIn(node.args[0].id, PINNED_PATTERNS, where)
                elif attr in PATTERN_METHODS:
                    self.assertIsInstance(node.func.value, ast.Name, where)
                    self.assertIn(node.func.value.id, compiled, where)
            if isinstance(node, ast.Compare):
                operands = [node.left] + node.comparators
                for k, op in enumerate(node.ops):
                    if isinstance(op, (ast.In, ast.NotIn)):
                        self.assertFalse(is_str(operands[k]) or is_str(operands[k + 1]), where)
                for operand in operands:
                    if is_str(operand):
                        self.assertNotEqual(len(operand.value), 1, where)

    def test_case_220(self):
        # .aiqt/config.md holds the docstring's gap paragraph byte for byte: both files are read
        # as bytes, with no newline translation, so a changed line ending in either fails.
        block = mirrored(GUARD.read_bytes().decode("utf-8"))
        self.assertEqual(self.doc.count(block), 1)
        self.assertEqual(CONFIG.read_bytes().count(block.encode("utf-8")), 1)


if __name__ == "__main__":
    unittest.main()
