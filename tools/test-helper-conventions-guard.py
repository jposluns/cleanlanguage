#!/usr/bin/env python3
"""Behaviour tests for .claude/hooks/helper_conventions_guard.py, the repository Bash guard.

Each behaviour case runs the guard in a subprocess with python3 -I, passes it 1 hook payload on
stdin, and asserts exit 0, empty stderr, and the whole stdout: the exact deny line for a deny, or
the empty string for a silent allow. The deny texts are written out here in full, apart from the
guard, so any wording drift fails the comparison. A missing guard fails every behaviour case in
setUp rather than skipping it, so an absent file cannot read as a green run. Every case is 1 test
method, so the final count of the run is the number of numbered cases, 207.

Cases 1 to 130 and 138 to 207 are Bash command texts; cases 171 to 175 and 180 also hold the
guard's whole run, start included, under TIME_BOUND seconds on long adversarial texts. Cases 131 to 136 are
payload cases with no command text; case 137 reads only .claude/settings.json and checks every
hook, under every event and matcher, whose definition names helper_conventions_guard: exactly 1
must, as the Bash entry. Representative examples of each accepted over-deny class and under-deny
category that .aiqt/config.md states are pinned here by case number, so a change to a pattern that
moves a pinned example fails a named case; the docstring's scope limits are not tested here.

Usage: python3 -I tools/test-helper-conventions-guard.py
"""
import json
import subprocess
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
GUARD = REPO_ROOT / ".claude" / "hooks" / "helper_conventions_guard.py"
SETTINGS = REPO_ROOT / ".claude" / "settings.json"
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
    "capture-shaped word (dispatch-, then characters other than space, quote, /, ;, |, &, <, >, "
    "and parentheses, then .out at a word boundary or *) together with a reader word (grep, cat, "
    "head, sed, awk, or less), and this project's convention withholds a capture's line 1 from "
    "direct reads. Allowed alternative: feed the capture from tail -n +2, for example: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN.",
    "Repository guard: denied a command whose text holds a capture-shaped word together with a "
    "reader word (grep, cat, head, sed, awk, or less); feed the capture from tail -n +2.")
V2 = deny_line(
    "Helper convention BLOCKED (pristine execution): this command's text, once runs of / and of "
    "/./ are collapsed to 1 /, holds a word in which pristine/ starts the word past any quote, "
    "follows a /, or follows the = that ends an option-shaped name (a + or -, then any run of -, "
    "_, and characters for which Python's str.isalnum() is true), a branch that also matches a "
    "word holding no component named pristine; that word stands after an interpreter or shell "
    "word and any option words and their values, first in a lexical segment after any "
    "NAME=VALUE-shaped words, or after a match of BODY, the pattern that the guard's docstring "
    "defines, and an optional ./, and this project's convention never executes a pristine "
    "copy in place. Allowed alternative: copy the script out of pristine before you run it.",
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds pristine/ at a word's start past any quote, after a /, or after an option-shaped name "
    "and =, in a word after an interpreter or shell word, first in a segment after any "
    "NAME=VALUE-shaped words, or after a match of the guard's BODY pattern and an optional ./; "
    "copy the script out of pristine before you run it.")
V3 = deny_line(
    "Helper convention BLOCKED (bundles Bash write): this command's text, once runs of / and of "
    "/./ are collapsed to 1 /, holds the sequence edit-scripts/bundles/ in a word after a > "
    "character, in a lexical segment beside the word tee, in a segment beside sed or perl and an "
    "option word holding i or opening with --in-place, or anywhere in a text that also holds an "
    "interpreter or awk word and a write token, quoted strings included, and this project's "
    "convention authors bundle files only with the Write tool. Allowed alternative: write the "
    "file with the Write tool, or update an existing file with the Edit tool.",
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds edit-scripts/bundles/ after a > character, beside tee, beside sed or perl and an "
    "option word holding i, or with an interpreter or awk word and a write token; write the file "
    "with the Write tool.")
V4 = deny_line(
    "Helper convention BLOCKED (console diff): this command's text, once runs of / and of /./ "
    "are collapsed to 1 /, holds the word diff, or a word ending in /diff, at a lexical segment's "
    "start or after a match of BODY, the pattern that the guard's docstring defines, in either "
    "place after any NAME=VALUE-shaped words and listed wrapper words, each with its option, "
    "number, and NAME=VALUE-shaped words, and from that diff word to the end of its segment "
    "holds no stdout redirect (>, >>, >|, 1>, &>, or &>>; a > followed by & is not read as one, "
    "so >& counts as none) except one whose target, past any whitespace, quotes, |, or > "
    "characters, starts with /dev or /proc followed by a /, a quote, whitespace, or the segment "
    "end, no single-dash option word of letters holding q, no word opening with --br, and no "
    "--help, --version, or -v, and this project's convention sends every diff to a file; the "
    "vendored cnsdif guard covers only git producers. Allowed alternative: redirect the diff to "
    "a file, for example: diff -u FILE_A FILE_B > PATH.diff, or use diff -q for a brief status.",
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds a diff word at a segment start or after a match of the guard's BODY pattern, after "
    "any NAME=VALUE-shaped words and wrapper words with their option, "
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
    # Routines and allowed near misses: each must allow.
    (49, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | grep -n X", ALLOW),
    (50, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-$ID.out | grep -n X", ALLOW),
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
    # The bundles-text over-deny's sed or perl member: a single-dash option word whose letters reach
    # an i, no in-place edit.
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
]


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


if __name__ == "__main__":
    unittest.main()
