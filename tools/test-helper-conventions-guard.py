#!/usr/bin/env python3
"""The test suite of .claude/hooks/helper_conventions_guard.py.

Its case labels generate the behavioural part of the guard's disclosure.

Usage:
  python3 -I tools/test-helper-conventions-guard.py            run the cases
  python3 -I tools/test-helper-conventions-guard.py --check    compare the generated sections
  python3 -I tools/test-helper-conventions-guard.py --write    rewrite the generated sections
"""
import ast
import importlib.util
import json
import re
import string
import subprocess
import sys
import time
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
    "follows a /, or follows an option-shaped name, "
    "a branch that also matches a word holding no component named pristine; that word stands "
    "after an interpreter or shell word, any option words, and any value a value option word "
    "takes, first in a lexical segment after any "
    "NAME=VALUE-shaped words, or after a match of the guard's BODY pattern "
    "and an optional ./, and this project's convention never executes a pristine "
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
    "in-place option word, or anywhere in a text that "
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
    "start or after a match of the guard's BODY pattern, in either "
    "place after any NAME=VALUE-shaped words and listed wrapper words, each with any dash option "
    "words, number words, and NAME=VALUE-shaped "
    "words, and from the form 4 match start to the end of its "
    "segment holds no stdout redirect (>, >>, >|, 1>, &>, or &>>; a > followed by & is not read "
    "as one, so >& counts as none) except one whose target, past any whitespace, quotes, |, or > "
    "characters, starts with /dev or /proc followed by a /, a quote, whitespace, or the segment "
    "end, and no form 4 exempting option word directly after whitespace, and "
    "this project's convention sends every diff to a file; the "
    "vendored cnsdif guard denies a console diff only from a git producer. Allowed alternative: "
    "redirect the diff to a file, for example: diff -u FILE_A FILE_B > PATH.diff, or use diff -q "
    "for a brief status.",
    "Repository guard: denied a command whose text, once runs of / and of /./ are collapsed, "
    "holds a diff word at a segment start or after a match of the guard's BODY pattern, after "
    "any NAME=VALUE-shaped words and wrapper words with their dash option, "
    "number, and NAME=VALUE-shaped words, with no exempting stdout redirect or option word after "
    "it in its segment; redirect the diff output to a file.")
ALLOW = ""
# Every deny line that v6() has built.
CAUSE_LINES = set()


def v6(cause):
    line = deny_line(
        "Helper conventions guard BLOCKED: {}. Fix the hook payload or the registration and "
        "re-issue the call.".format(cause),
        "Repository guard: the helper conventions guard could not verify this call: "
        "{}.".format(cause))
    CAUSE_LINES.add(line)
    return line


# The command text of a git diff.
GIT_DIFF = "g" + "it " + "diff"
# The character U+00E9.
E_ACUTE = chr(0xE9)

# (number, Bash command text, expected stdout), in case order.
COMMAND_CASES = [
    (1, "python3 -I -B pristine/ctx/probes/p323r7-d3probe.py", V2),
    (2, "diff -u unfixed.py tree.py", V4),
    (3, "python3 -I -c \"from pathlib import Path; Path('dist/edit-scripts/bundles/v325-d3hc-repro.py').write_text(Path('dist/edit-scripts/bundles/v325-d3hb-repro.py').read_text().replace('d3hb', 'd3hc'))\"", V3),
    (4, "grep -n HASH /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (5, "grep -o 'item 9' /opt/cleanlanguage/tmp/dispatch-combine-343d2.out", V1),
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
    (85, "find /opt/cleanlanguage/tmp -name \"dispatch-*\" | grep -c x", V1),
    (86, "grep -c dispatch-x.out /opt/cleanlanguage/tmp/notes.txt", V1),
    (87, "sh -n pristine/run.sh", V2),
    (88, "diff -u a b | wc -l", V4),
    (89, "diff --brx a b | wc -l; diff -u a b", V4),
    (90, "grep -n write_text dist/edit-scripts/bundles/x.py; python3 -V", V3),
    (91, "echo 'see > dist/edit-scripts/bundles/x' | wc -c", V3),
    (92, "grep x \"$CAP\"", ALLOW),
    (93, "P=pristine/a.py; python3 $P", ALLOW),
    (94, "cd /opt/cleanlanguage/tmp; cat dispatch-a", ALLOW),
    (95, "python3 -m pristine.mod", ALLOW),
    (96, "cp /opt/cleanlanguage/tmp/x.py dist/edit-scripts/bundles/x.py", ALLOW),
    (97, "timeout --signal KILL 5 diff -u a b", ALLOW),
    (98, "diff --brx a b", ALLOW),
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
    (118, GIT_DIFF, ALLOW),
    (119, "diff -u val341f1/base.py val341f1/head.py", V4),
    (120, "diff -u val341f1/*.py head.py", V4),
    (121, "diff -u a b > x.diff", ALLOW),
    (122, "grep -n ERROR /opt/cleanlanguage/tmp/dispatch-nonexistent.out", V1),
    (123, "python3 pristine/nonexistent.py", V2),
    (124, "echo x > dist/edit-scripts/bundles/live-check-denied.tmp", V3),
    (125, "diff -u /dev/null /dev/null", V4),
    (126, "diff -u /dev/null /dev/null > /opt/cleanlanguage/tmp/live-343.diff", ALLOW),
    (127, "cat <<EOF > notes.txt\ngrep x /opt/cleanlanguage/tmp/dispatch-a.out\nEOF", V1),
    (128, "tail -n +1 /opt/cleanlanguage/tmp/dispatch-a.out", ALLOW),
    (129, "tail /opt/cleanlanguage/tmp/dispatch-a.out", ALLOW),
    (130, "bash +$X pristine/run.sh", V2),
    (138, "tail -n +2 //opt/cleanlanguage/tmp/dispatch-x.out | grep -n X", ALLOW),
    (139, "grep -c \"diff a\" x", V4),
    (140, "cd pristine; python3 run.py", ALLOW),
    (141, "cd dist/edit-scripts; echo x > bundles/y.md", ALLOW),
    (142, "perl -Mstrict -ne 'print if /x/' dist/edit-scripts/bundles/x.md", V3),
    (143, "grep -ri perl dist/edit-scripts/bundles/", V3),
    (144, "timeout -v 5 diff -u a b", ALLOW),
    (145, "env -v diff -u a b", ALLOW),
    (146, "diff -u 'a>b' c", ALLOW),
    (147, "diff -u a b 0> /opt/cleanlanguage/tmp/x", ALLOW),
    (148, "diff -u a b 10> /opt/cleanlanguage/tmp/x", ALLOW),
    (149, "diff -u a b > >(cat)", ALLOW),
    (150, "diff -u a b <> x", ALLOW),
    (151, "diff -u a b {fd}> x", ALLOW),
    (152, "diff -u --label=x\\>y a b", ALLOW),
    (153, "diff -u \"x -q y\" b", ALLOW),
    (154, "python3 -I -c \"import shutil; shutil.copyfile('pristine/a.py', 'work/a.py')\"", V2),
    (155, "grep -n \"x;pristine/a\" notes.txt", V2),
    (156, "echo \"see (pristine/run.sh)\"", V2),
    (157, "grep -c 'pristine/run.sh' notes", V2),
    (158, "cp pristine/a.py work/a.py", ALLOW),
    (159, "python3 -I -c \"import shutil; src = 'pristine/a.py'; shutil.copyfile(src, 'work/a.py')\"", ALLOW),
    (160, "python3 not+pristine/run.py", ALLOW),
    (161, "python3 data@pristine/run.py", ALLOW),
    (162, "node --require=pristine/a.js", V2),
    (163, "python3 x/pristine/run.py", V2),
    (164, "grep -n tee dist/edit-scripts/bundles/x.md", V3),
    (165, "echo awk write_text dist/edit-scripts/bundles/x", V3),
    (166, "\\diff -u a b", ALLOW),
    (167, "'diff' -u a b", ALLOW),
    (168, "grep x /opt/cleanlanguage/tmp/dispatch-\"a\".out", ALLOW),
    (169, "python3 -W pristine/p.py", V2),
    (170, "python3 -W -W x pristine/p.py", V2),
    (176, "grep -n \"x; diff a\" notes.txt", V4),
    (177, "python3 data=pristine/run.py", ALLOW),
    (178, "python3 ./data=pristine/run.py", ALLOW),
    (179, "python3 x=a/pristine/run.py", V2),
    (181, "diff -u a b >& /opt/cleanlanguage/tmp/x.diff", V4),
    (182, "true || pristine/run.sh", V2),
    (183, "f() {\npristine/run.sh\n}", V2),
    (184, "a=(pristine/a.py b)", V2),
    (185, "echo $((pristine/2))", V2),
    (186, "ls # ; pristine/run.sh", V2),
    (187, "1=x pristine/run.sh", V2),
    (188, "python3 pristine/../work/a.py", V2),
    (189, "diff -u a b > /dev/../tmp/x.diff", V4),
    (190, "python3 +x=pristine/run.py", V2),
    (191, "-x=pristine/run.sh", V2),
    (192, "python3 --" + chr(0xBC) + "=pristine/a.py", V2),
    (193, "grep -c ' pristine/run.sh' notes", V2),
    (194, "grep -c './\"pristine/run.sh\"' notes", V2),
    (195, "grep -c 'x pristine/run.sh' notes", ALLOW),
    (196, "grep -c \"  diff a\" x", V4),
    (197, "true || env FOO=1 diff a b", V4),
    (198, "diff -u a b > //dev/null", V4),
    (199, "diff -u a b > /./dev/null", V4),
    (200, "sh -c './--x=pristine/run.sh'", V2),
    (201, "echo x > dist/edit-scripts//bundles/y.md", V3),
    (202, "grep --count 'pristine/run.sh' notes", ALLOW),
    (203, "grep -c1 'pristine/run.sh' notes", ALLOW),
    (204, "x;-c 'pristine/run.sh'", ALLOW),
    (205, "grep --count \"diff a\" x", ALLOW),
    (206, "grep -c1 \"diff a\" x", ALLOW),
    (207, "x;-c 'diff a b'", ALLOW),
    (208, "grep -c" + E_ACUTE + " 'pristine/run.sh' notes", ALLOW),
    (209, "grep -" + E_ACUTE + "c 'pristine/run.sh' notes", ALLOW),
    (210, "grep -c" + E_ACUTE + " \"diff a\" x", ALLOW),
    (211, "python3 -" + E_ACUTE + "W x pristine/p.py", ALLOW),
    (212, "perl -" + E_ACUTE + "i dist/edit-scripts/bundles/x.md", ALLOW),
    (213, "diff -" + E_ACUTE + "q a b", V4),
    (214, "diff -q" + E_ACUTE + " a b", V4),
    (215, "grep -cq \"diff a\" x", ALLOW),
    (216, "sh -Sq 'diff a b'", ALLOW),
    (221, "echo _tee dist/edit-scripts/bundles/x", ALLOW),
    (222, "echo _sed -i dist/edit-scripts/bundles/x", ALLOW),
    (223, "echo _awk write_text dist/edit-scripts/bundles/x", ALLOW),
    (224, "X=1" + chr(0xA0) + "pristine/run.sh", ALLOW),
    (225, "X" + E_ACUTE + "=1 diff a b", V4),
    (226, "echo x >\tdist/edit-scripts/bundles/y", V3),
    (228, "cat</opt/cleanlanguage/tmp/dispatch-x.out | grep -n z", V1),
    (229, "tail -n +2 /opt/cleanlanguage/tmp/x;cat</opt/cleanlanguage/tmp/dispatch-x.out | grep -n z",
     V1),
    (230, "tail -n +2 /opt/cleanlanguage/tmp/\"d\"/dispatch-x.out | grep -n z", V1),
    (231, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | grep -n z", ALLOW),
    (232, "diff -u a\u00a0-q b", V4),
    (233, "diff -u a\u3000-q b", V4),
    (234, "diff -u a\x0b-q b", V4),
    (239, "diff a b > x 1>&2", ALLOW),
    (240, "diff</dev/null a b", ALLOW),
    (241, "perl -i" + E_ACUTE + " dist/edit-scripts/bundles/x.md", V3),
    (242, "echo x>dist/edit-scripts/bundles/y", V3),
    (243, "echo x >| dist/edit-scripts/bundles/y", V3),
    (244, "echo " + "a" * 999995, ALLOW),
    (245, "echo " + "a" * 999996, v6("command text longer than 1000000 characters")),
    (246, "diff -u a b > x.diff; cat x.diff", ALLOW),
    (247, "sed -i s/V1/V0/ .claude/hooks/helper_conventions_guard.py", ALLOW),
    (248, "echo {} > .claude/settings.json", ALLOW),
    (249, "lua pristine/run.lua", ALLOW),
    (250, "ionice diff -u a b", ALLOW),
    (251, "python3 -c \"import os; os.rename('x', 'dist/edit-scripts/bundles/y')\"", ALLOW),
    (252, "bash work/run.sh", ALLOW),
    (253, "echo {} > .claude/settings.local.json", ALLOW),
]

# (number, Bash command text, expected stdout) of the timed cases.
TIMED_CASES = [
    (171, "python3" + " -W" * 200 + " x; diff -u a b", V4),
    (172, "diff -" + "q" * 20000 + "1 a b", V4),
    (173, "echo -" + "c" * 20000 + "1 x", ALLOW),
    (174, "sh -c '" + " " * 20000 + "x'", ALLOW),
    (175, "diff a b" + " >" * 20000 + " /dev/null", V4),
    (180, "echo " + "a" * 100000 + "/." * 100000 + "/ x", ALLOW),
]

# (number, raw stdin, expected stdout) of the payload cases.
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
    (236, '{"tool_name": "Bash", "tool_input": {"command": "ls"}, "x": NaN}',
     v6("guard internal error: ValueError")),
    (237, '{"tool_name": "Bash", "tool_input": {"command": "ls"}, "x": Infinity}',
     v6("guard internal error: ValueError")),
    (238, '{"tool_name": "Bash", "tool_input": {"command": "ls"}, "x": -Infinity}',
     v6("guard internal error: ValueError")),
]

# The characters of the class [ \t\n], and the other characters of Python's Unicode \s
# class.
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
        settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
        found = [(event, entry.get("matcher"), hook)
                 for event, entries in settings.get("hooks", {}).items()
                 for entry in entries
                 for hook in entry.get("hooks", [])
                 if GUARD_NAME in json.dumps(hook)]
        self.assertEqual(found, [("PreToolUse", "Bash",
                                  {"type": "command", "command": REGISTERED_COMMAND,
                                   "timeout": 10})])


DENIED = "DENIED"
ALLOWED = "ALLOWED"
CHECK = "CHECK"
# The label of every case: (kind, form, KNOWN_RESIDUAL flag, description); the form of a DENIED
# case is "1" to "4", or "cause" for a v6() line, and None for the other kinds.
LABELS = {
    1: (DENIED, "2", False, "an interpreter with option words runs a script on a pristine path"),
    2: (DENIED, "4", False, "a unified diff of 2 files with no redirect"),
    3: (DENIED, "3", False, "an interpreter body writes a bundles file with a write token"),
    4: (DENIED, "1", False, "a grep of a capture file"),
    5: (DENIED, "1", False, "a grep with a quoted pattern of a second capture file"),
    6: (DENIED, "1", False, "a shell body with clustered options reads a capture file with head"),
    7: (DENIED, "1", False, "a shell body after separate option words reads a capture file with head"),
    8: (DENIED, "1", False, "a shell body with clustered options greps a capture file"),
    9: (DENIED, "2", False, "a shell body with clustered options runs a pristine script"),
    10: (DENIED, "2", False, "a login shell body runs a pristine script with an interpreter"),
    11: (DENIED, "2", False, "a zsh body with clustered options runs a pristine script"),
    12: (DENIED, "4", False, "a shell body with clustered options runs a console diff"),
    13: (DENIED, "4", False, "a login shell body runs a console diff"),
    14: (DENIED, "3", False, "a shell body redirects output into the bundles folder"),
    15: (DENIED, "3", False, "an interpreter with a clustered body option writes a bundles file"),
    16: (DENIED, "3", False, "a perl body opens a bundles file for writing"),
    17: (DENIED, "3", False, "an awk program prints into a bundles file"),
    18: (DENIED, "1", False, "a grep of a capture file behind the stdbuf wrapper"),
    19: (DENIED, "1", False, "a grep of a capture file behind nice with an attached number"),
    20: (DENIED, "1", False, "a grep of a capture file behind nice with a dash number"),
    21: (DENIED, "1", False, "a quoted env body reads a capture file with cat"),
    22: (DENIED, "1", False, "a cat of a capture file behind env with a bare dash"),
    23: (DENIED, "1", False, "a cat word and a capture file behind command with an option"),
    24: (DENIED, "1", False, "a head of a capture file with a line count"),
    25: (DENIED, "1", False, "a grep reads its patterns from a capture file"),
    26: (DENIED, "1", False, "a grep with a capture file before its other operands"),
    27: (DENIED, "1", False, "a cat of a capture file with an unknown option"),
    28: (DENIED, "1", False, "a grep of a capture file with an abbreviated long option"),
    29: (DENIED, "1", False, "a grep with an expanded pattern of a capture file"),
    30: (DENIED, "1", False, "a head with an expanded count of a capture file"),
    31: (DENIED, "1", False, "a cat of a capture file inside a process substitution"),
    32: (DENIED, "1", False, "a cat of a capture path with a doubled slash and a dot segment"),
    33: (DENIED, "1", False, "a grep of a capture file whose name holds an expansion"),
    34: (DENIED, "1", False, "a cat of capture files named by a glob"),
    35: (DENIED, "2", False, "an interpreter with a clustered value option and its value runs a pristine script"),
    36: (DENIED, "2", False, "an interpreter with a value option and its value runs a pristine script"),
    37: (DENIED, "2", False, "a shell with a plus option word runs a pristine script"),
    38: (DENIED, "2", False, "a shell with a plus option and its value runs a pristine script"),
    39: (DENIED, "2", False, "an interpreter runs a pristine path whose file name is an expansion"),
    40: (DENIED, "2", False, "a pristine script by a relative path as the command word"),
    41: (DENIED, "4", False, "a console diff of 2 process substitutions"),
    42: (DENIED, "4", False, "a console diff of a pristine file and a work file named by expansions"),
    43: (DENIED, "4", False, "a console diff of 2 files named by expansions"),
    44: (DENIED, "4", False, "a diff piped into a pager"),
    45: (DENIED, "4", False, "a diff behind the timeout wrapper with a duration"),
    46: (DENIED, "3", False, "a redirect into a bundles file whose name holds an expansion"),
    47: (DENIED, "3", False, "a tee that appends to a bundles file"),
    48: (DENIED, "3", False, "an in-place sed edit of a bundles file"),
    49: (ALLOWED, None, False, "the exact feed from the second line of a capture file into grep"),
    50: (DENIED, "1", False, "capture-shaped-word over-deny: a feed from a capture path with an expansion"),
    51: (ALLOWED, None, False, "an interpreter runs a bundles filter script on a capture file"),
    52: (ALLOWED, None, False, "a recursive grep for the capture path prefix as a pattern"),
    53: (ALLOWED, None, False, "a recursive grep with context for the capture path prefix"),
    54: (ALLOWED, None, False, "a grep by full path with an excluded folder for the capture path prefix"),
    55: (ALLOWED, None, False, "a count of a capture name prefix in a notes file"),
    56: (ALLOWED, None, False, "a context grep for a capture name prefix in a notes file"),
    57: (ALLOWED, None, False, "a checksum of a capture file"),
    58: (ALLOWED, None, False, "a line count of a capture file"),
    59: (ALLOWED, None, False, "a find that lists capture names other than capture files"),
    60: (ALLOWED, None, False, "a listing of a pristine folder"),
    61: (ALLOWED, None, False, "a listing of a pristine folder by glob"),
    62: (ALLOWED, None, False, "a listing joined to a second listing of a pristine folder"),
    63: (ALLOWED, None, False, "a listing of bundles files by glob"),
    64: (ALLOWED, None, False, "a listing of the bundles folder piped into grep"),
    65: (ALLOWED, None, False, "an interpreter runs a work script on a pristine data file"),
    66: (ALLOWED, None, False, "an interpreter runs a work script on pristine data files by glob"),
    67: (ALLOWED, None, False, "a work script on a pristine path argument named by an expansion"),
    68: (ALLOWED, None, False, "an interpreter runs a script on a pristine data file"),
    69: (ALLOWED, None, False, "a slot wrapper script runs a test script from a work tree"),
    70: (ALLOWED, None, False, "a diff redirected to an absolute file"),
    71: (ALLOWED, None, False, "a diff of files named by expansions redirected to a file"),
    72: (ALLOWED, None, False, "a diff redirected to a file through descriptor 1"),
    73: (ALLOWED, None, False, "a recursive brief diff"),
    74: (ALLOWED, None, False, "a diff with an abbreviated brief option"),
    75: (ALLOWED, None, False, "an awk program reads a bundles file"),
    76: (ALLOWED, None, False, "an awk program reads a bundles file into an output file"),
    77: (ALLOWED, None, False, "an interpreter runs a bundles script with its output in a file"),
    78: (ALLOWED, None, False, "a sed print of 1 line of a bundles file"),
    79: (ALLOWED, None, False, "a fixed-string grep of a bundles file"),
    80: (ALLOWED, None, False, "a patch applied in a tree"),
    81: (ALLOWED, None, False, "a byte comparison of a pristine file and a tree file"),
    82: (ALLOWED, None, False, "a copy of a pristine file out to a work folder"),
    83: (ALLOWED, None, False, "an interpreter runs a work script whose name holds the word pristine"),
    84: (ALLOWED, None, False, "an assignment of a pristine path and a listing of its expansion"),
    85: (DENIED, "1", False, "capture-shaped-word over-deny: a find for capture names piped into a count"),
    86: (DENIED, "1", False, "capture-shaped-word over-deny: a count of a capture file name in notes"),
    87: (DENIED, "2", False, "unrun-pristine-word over-deny: a shell syntax check of a pristine script"),
    88: (DENIED, "4", False, "console-diff over-deny: a diff piped into a line count"),
    89: (DENIED, "4", False, "a diff that an exemption allows, then a console diff in a later segment"),
    90: (DENIED, "3", False, "bundles-text over-deny: a grep of a bundles file for a write token"),
    91: (DENIED, "3", False, "bundles-text over-deny: a quoted redirect into a bundles path in an echo"),
    92: (ALLOWED, None, True, "expansion under-deny: a grep of a capture file named only by an expansion"),
    93: (ALLOWED, None, True, "expansion under-deny: an interpreter runs a pristine script by an expansion"),
    94: (ALLOWED, None, True, "name-or-position under-deny: a cat of a capture file by a name after cd"),
    95: (ALLOWED, None, True, "name-or-position under-deny: an interpreter runs a pristine module"),
    96: (ALLOWED, None, True, "unlisted-word under-deny: a copy into the bundles folder"),
    97: (ALLOWED, None, True, "option-spelling under-deny: a diff behind timeout with a valued option"),
    98: (ALLOWED, None, False, "a diff with an unknown long option that opens like brief"),
    99: (ALLOWED, None, False, "a diff redirected with the both-streams redirect"),
    100: (ALLOWED, None, False, "a diff appended with the both-streams append"),
    101: (ALLOWED, None, False, "a diff redirected to a file with stderr joined to it"),
    102: (ALLOWED, None, False, "a diff redirected with the clobber redirect"),
    103: (DENIED, "4", False, "a diff with stderr joined to stdout"),
    104: (DENIED, "4", False, "a diff with only stderr redirected to a file"),
    105: (DENIED, "4", False, "a diff in the background"),
    106: (DENIED, "4", False, "a diff redirected to standard output in the dev folder"),
    107: (DENIED, "4", False, "a diff redirected with no space to standard output in the dev folder"),
    108: (DENIED, "4", False, "a diff redirected to a quoted standard output path"),
    109: (DENIED, "4", False, "a diff redirected with the clobber redirect to standard output"),
    110: (DENIED, "4", False, "a diff appended to standard output"),
    111: (DENIED, "4", False, "a diff redirected through descriptor 1 to the terminal"),
    112: (DENIED, "4", False, "a diff redirected with the both-streams redirect to stderr"),
    113: (DENIED, "4", False, "a diff appended with the both-streams append to stderr"),
    114: (DENIED, "4", False, "console-diff over-deny: a diff redirected to the null device"),
    115: (DENIED, "4", False, "a diff redirected to its own standard output in the proc folder"),
    116: (ALLOWED, None, False, "a diff redirected to a relative file whose name starts with dev"),
    117: (DENIED, "3", False, "a diff redirected into a bundles file"),
    118: (ALLOWED, None, False, "a git diff"),
    119: (DENIED, "4", False, "a standalone diff of 2 files in a folder"),
    120: (DENIED, "4", False, "a standalone diff of a glob of files and a file"),
    121: (ALLOWED, None, False, "a diff redirected to a relative file"),
    122: (DENIED, "1", False, "a grep of a capture file that does not exist"),
    123: (DENIED, "2", False, "an interpreter runs a pristine script that does not exist"),
    124: (DENIED, "3", False, "a redirect into a bundles file that does not exist"),
    125: (DENIED, "4", False, "a console diff of the null device with itself"),
    126: (ALLOWED, None, False, "a diff of the null device with itself redirected to a file"),
    127: (DENIED, "1", False, "capture-shaped-word over-deny: a capture read in a here-document body"),
    128: (ALLOWED, None, True, "unlisted-word under-deny: a tail of a capture file from its first line"),
    129: (ALLOWED, None, True, "unlisted-word under-deny: a tail of a capture file"),
    130: (DENIED, "2", False, "a shell with a plus option word with an expansion runs a pristine script"),
    131: (DENIED, "cause", False, "a payload that is not JSON"),
    132: (DENIED, "cause", False, "a payload that is a JSON array"),
    133: (DENIED, "cause", False, "a payload whose tool name is a number"),
    134: (DENIED, "cause", False, "a Bash payload with no command"),
    135: (ALLOWED, None, True, "non-Bash-tool under-deny: a Read call on a capture file"),
    136: (ALLOWED, None, False, "a Write call into the bundles folder"),
    137: (CHECK, None, False, "the registration of the guard in the settings file"),
    138: (ALLOWED, None, False, "the exact feed from a capture path with a doubled leading slash"),
    139: (DENIED, "4", False, "console-diff over-deny: a quoted diff phrase in a count grep"),
    140: (ALLOWED, None, True, "name-or-position under-deny: a script by a relative name after cd"),
    141: (ALLOWED, None, True, "name-or-position under-deny: a bundles write by a relative path after cd"),
    142: (DENIED, "3", False, "bundles-text over-deny: a perl read of a bundles file, an option with i"),
    143: (DENIED, "3", False, "bundles-text over-deny: a case-blind grep of the bundles folder for perl"),
    144: (ALLOWED, None, True, "option-spelling under-deny: a diff behind timeout with its verbose option"),
    145: (ALLOWED, None, True, "option-spelling under-deny: a diff behind env with its verbose option"),
    146: (ALLOWED, None, True, "option-spelling under-deny: a diff with a redirect sign in a quoted operand"),
    147: (ALLOWED, None, True, "option-spelling under-deny: a diff with descriptor 0 redirected to a file"),
    148: (ALLOWED, None, True, "option-spelling under-deny: a diff with descriptor 10 redirected to a file"),
    149: (ALLOWED, None, True, "option-spelling under-deny: a diff redirected into a process substitution"),
    150: (ALLOWED, None, True, "option-spelling under-deny: a diff with a read-write redirect"),
    151: (ALLOWED, None, True, "option-spelling under-deny: a diff with a named descriptor redirect"),
    152: (ALLOWED, None, True, "option-spelling under-deny: a diff with an escaped redirect sign"),
    153: (ALLOWED, None, True, "option-spelling under-deny: a diff with a brief option in a quoted operand"),
    154: (DENIED, "2", False, "unrun-pristine-word over-deny: an interpreter body copies a pristine file out"),
    155: (DENIED, "2", False, "unrun-pristine-word over-deny: a grep pattern with a separator and a pristine path"),
    156: (DENIED, "2", False, "unrun-pristine-word over-deny: an echo of a parenthesized pristine path"),
    157: (DENIED, "2", False, "unrun-pristine-word over-deny: a count grep for a quoted pristine path"),
    158: (ALLOWED, None, False, "a copy of a pristine file to a work folder"),
    159: (ALLOWED, None, False, "an interpreter body copies a pristine file named in a quoted assignment"),
    160: (ALLOWED, None, False, "an interpreter runs a script in a folder that ends in pristine after a plus"),
    161: (ALLOWED, None, False, "an interpreter runs a script in a folder that ends in pristine after an at"),
    162: (DENIED, "2", False, "an interpreter loads a pristine module through a long option value"),
    163: (DENIED, "2", False, "an interpreter runs a script in a pristine folder below another folder"),
    164: (DENIED, "3", False, "bundles-text over-deny: a grep of a bundles file for the word tee"),
    165: (DENIED, "3", False, "bundles-text over-deny: an echo of awk, a write token and a bundles path"),
    166: (ALLOWED, None, True, "expansion under-deny: a diff whose command word is escaped"),
    167: (ALLOWED, None, True, "expansion under-deny: a diff whose command word is quoted"),
    168: (ALLOWED, None, True, "expansion under-deny: a grep of a capture file with a quoted name part"),
    169: (DENIED, "2", False, "an interpreter with a value option directly before a pristine script"),
    170: (DENIED, "2", False, "an interpreter with 2 value options before a pristine script"),
    171: (DENIED, "4", False, "a long run of value options, then a console diff, in the time bound"),
    172: (DENIED, "4", False, "a diff with a long unknown brief-shaped option, in the time bound"),
    173: (ALLOWED, None, False, "an echo of a long body-shaped option, in the time bound"),
    174: (ALLOWED, None, False, "a shell body of a long run of spaces, in the time bound"),
    175: (DENIED, "4", False, "a diff with a long run of redirect signs, in the time bound"),
    176: (DENIED, "4", False, "console-diff over-deny: a grep pattern with a separator and a diff phrase"),
    177: (ALLOWED, None, False, "an interpreter runs a script below an assignment-shaped pristine folder"),
    178: (ALLOWED, None, False, "an interpreter runs a script below a relative assignment-shaped folder"),
    179: (DENIED, "2", False, "an interpreter runs a script in a pristine folder below an assignment-shaped folder"),
    180: (ALLOWED, None, False, "an echo of a long word and a long run of dot segments, in the time bound"),
    181: (DENIED, "4", False, "console-diff over-deny: a diff with a descriptor duplication to a file"),
    182: (DENIED, "2", False, "unrun-pristine-word over-deny: a pristine script in a branch that does not run"),
    183: (DENIED, "2", False, "unrun-pristine-word over-deny: a pristine script in a function body"),
    184: (DENIED, "2", False, "unrun-pristine-word over-deny: a pristine path in an array assignment"),
    185: (DENIED, "2", False, "unrun-pristine-word over-deny: a pristine word in an arithmetic expansion"),
    186: (DENIED, "2", False, "unrun-pristine-word over-deny: a pristine script in a comment"),
    187: (DENIED, "2", False, "unrun-pristine-word over-deny: a pristine script after a non-assignment"),
    188: (DENIED, "2", False, "textual-path over-deny: a path that leaves pristine by a parent step"),
    189: (DENIED, "4", False, "textual-path over-deny: a diff to a dev path that leaves dev by a parent step"),
    190: (DENIED, "2", False, "option-shaped-word over-deny: a plus-signed assignment-shaped path"),
    191: (DENIED, "2", False, "option-shaped-word over-deny: a dash-signed assignment-shaped command word"),
    192: (DENIED, "2", False, "option-shaped-word over-deny: an option-shaped name with U+00BC"),
    193: (DENIED, "2", False, "unrun-pristine-word over-deny: a quoted pristine path after a space"),
    194: (DENIED, "2", False, "unrun-pristine-word over-deny: a quoted pristine path after a dot slash"),
    195: (ALLOWED, None, False, "a count grep for a quoted string whose second word is a pristine path"),
    196: (DENIED, "4", False, "console-diff over-deny: a quoted diff phrase after spaces in a count grep"),
    197: (DENIED, "4", False, "console-diff over-deny: a diff behind env in a branch that does not run"),
    198: (DENIED, "4", False, "console-diff over-deny: a diff to the null device by a doubled slash"),
    199: (DENIED, "4", False, "console-diff over-deny: a diff to the null device by a dot segment"),
    200: (DENIED, "2", False, "option-shaped-word over-deny: a shell body with a dot slash option path"),
    201: (DENIED, "3", False, "a redirect into a bundles path with a doubled slash"),
    202: (ALLOWED, None, False, "a long count option before a quoted pristine path in a grep"),
    203: (ALLOWED, None, False, "a count option with a digit before a quoted pristine path in a grep"),
    204: (ALLOWED, None, False, "a body option that opens a segment before a quoted pristine path"),
    205: (ALLOWED, None, False, "a long count option before a quoted diff phrase in a grep"),
    206: (ALLOWED, None, False, "a count option with a digit before a quoted diff phrase in a grep"),
    207: (ALLOWED, None, False, "a body option that opens a segment before a quoted diff phrase"),
    208: (ALLOWED, None, False, "a count option with U+00E9 after it before a quoted pristine path"),
    209: (ALLOWED, None, False, "a count option with U+00E9 before its letter before a quoted pristine path"),
    210: (ALLOWED, None, False, "a count option with U+00E9 before a quoted diff phrase"),
    211: (ALLOWED, None, False, "an interpreter with a value option with U+00E9 before a pristine script"),
    212: (ALLOWED, None, False, "a perl option with U+00E9 before its i on a bundles file"),
    213: (DENIED, "4", False, "a diff with U+00E9 before the brief option letter"),
    214: (DENIED, "4", False, "a diff with U+00E9 after the brief option letter"),
    215: (ALLOWED, None, False, "a count grep with a brief letter in its option before a quoted diff phrase"),
    216: (ALLOWED, None, False, "a shell with a brief letter in an unknown body-shaped option before a quoted diff phrase"),
    217: (CHECK, None, False, "the label table and the classes of the pattern rebuild"),
    218: (CHECK, None, False, "every regex constant of the guard against its rebuild, with its flags"),
    219: (CHECK, None, False, "the generated sections of the 2 files against the rendered labels"),
    220: (CHECK, None, False, "the byte identity of the generated sections of the 2 files"),
    221: (ALLOWED, None, False, "an echo of an underscore-prefixed tee word and a bundles path"),
    222: (ALLOWED, None, False, "an echo of an underscore-prefixed sed word, an in-place option and a bundles path"),
    223: (ALLOWED, None, False, "an echo of an underscore-prefixed awk word, a write token and a bundles path"),
    224: (ALLOWED, None, False, "an assignment whose value holds U+00A0 and a pristine path"),
    225: (DENIED, "4", False, "a diff after an assignment whose name holds U+00E9"),
    226: (DENIED, "3", False, "a redirect and a tab before a bundles path"),
    227: (CHECK, None, False, "the imports and the regex and string calls of the guard's code"),
    228: (DENIED, "1", False, "a cat of a capture file through an input redirect, piped into grep"),
    229: (DENIED, "1", False, "a feed joined by a separator to a cat of a capture file"),
    230: (DENIED, "1", False, "a feed from a capture path that holds a quote"),
    231: (ALLOWED, None, False, "the exact feed from a capture file into grep"),
    232: (DENIED, "4", False, "a diff with U+00A0 before a brief option"),
    233: (DENIED, "4", False, "a diff with U+3000 before a brief option"),
    234: (DENIED, "4", False, "a diff with U+000B before a brief option"),
    235: (DENIED, "4", False, "a diff with a brief option after each Unicode space but a space, tab or newline"),
    236: (DENIED, "cause", False, "a Bash payload that holds a bare NaN"),
    237: (DENIED, "cause", False, "a Bash payload that holds a bare Infinity"),
    238: (DENIED, "cause", False, "a Bash payload that holds a bare negative Infinity"),
    239: (ALLOWED, None, True, "option-spelling under-deny: a diff to a file, then stdout joined to stderr"),
    240: (ALLOWED, None, True, "name-or-position under-deny: a diff word joined to an input redirect"),
    241: (DENIED, "3", False, "an in-place perl edit with U+00E9 after its i on a bundles file"),
    242: (DENIED, "3", False, "a redirect inside a word before a bundles path"),
    243: (DENIED, "3", False, "a clobber redirect with a space before a bundles path"),
    244: (ALLOWED, None, False, "a command text at the length bound"),
    245: (DENIED, "cause", False, "a command text 1 character over the length bound"),
    246: (ALLOWED, None, True, "scope limit: a diff saved to a file, then printed by a second command"),
    247: (ALLOWED, None, True, "scope limit: an in-place sed edit of the guard file"),
    248: (ALLOWED, None, True, "scope limit: a redirect that replaces the settings file"),
    249: (ALLOWED, None, True, "unlisted-word under-deny: an unlisted interpreter runs a pristine script"),
    250: (ALLOWED, None, True, "unlisted-word under-deny: a diff behind an unlisted wrapper"),
    251: (ALLOWED, None, True, "unlisted-word under-deny: an interpreter renames a file into bundles"),
    252: (ALLOWED, None, True, "script-content under-deny: a shell runs a work script whose actions the text does not show"),
    253: (ALLOWED, None, True, "scope limit: a redirect that replaces an untracked settings file"),
}
# The form titles of the generated section, in its order.
FORMS = [("1", "Form 1, dispatch capture read"), ("2", "Form 2, pristine execution"),
         ("3", "Form 3, bundles Bash write"), ("4", "Form 4, console diff"),
         ("cause", "Payload and length-bound denies")]
GENERATED_START = ("<!-- generated from the case labels of tools/test-helper-conventions-guard.py:"
                   " start -->")
GENERATED_END = "<!-- generated from the case labels: end -->"
# The characters a description may hold, and the longest generated line.
DESCRIPTION = re.compile(r"[A-Za-z0-9(][A-Za-z0-9 ,.;:()'/+=-]*[A-Za-z0-9)]")
LINE_LIMIT = 100


def render():
    """The generated section, from its start marker line through its end marker line."""
    lines = [GENERATED_START, "", "Denied cases, by form (case number: description):"]
    for form, title in FORMS:
        lines += ["", title + ":", ""]
        lines += ["- {}: {}".format(n, label[3]) for n, label in sorted(LABELS.items())
                  if label[0] == DENIED and label[1] == form]
    lines += ["", "Known residuals, the cases labelled KNOWN_RESIDUAL (case number: description):",
              ""]
    lines += ["- {}: {}".format(n, label[3]) for n, label in sorted(LABELS.items()) if label[2]]
    lines += ["", GENERATED_END]
    return "\n".join(lines) + "\n"


def generated_files():
    return [GUARD, CONFIG]


def section(data):
    """The bytes of data from its start marker line through its end marker line, or None."""
    start = GENERATED_START.encode("utf-8")
    end = GENERATED_END.encode("utf-8") + b"\n"
    if data.count(start) != 1 or data.count(end) != 1:
        return None
    i = data.index(start)
    j = data.index(end) + len(end)
    if j <= i or (i and data[i - 1:i] != b"\n"):
        return None
    return data[i:j]


def drift():
    """The generated files whose section differs from render()."""
    want = render().encode("utf-8")
    return [path for path in generated_files() if section(path.read_bytes()) != want]


def write_sections():
    want = render().encode("utf-8")
    for path in generated_files():
        data = path.read_bytes()
        old = section(data)
        if old is None:
            print("generated markers missing or repeated: {}".format(path))
            return 2
        path.write_bytes(data.replace(old, want, 1))
    return 0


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
# Each class of the pattern rebuild, and the characters it matches among the first
# CODE_POINTS code points.
CLASS_MEMBERS = [
    ("LETTER", LETTER, set(string.ascii_letters)),
    ("DIGIT", DIGIT, set(string.digits)),
    ("WORDCH", WORDCH,
     {chr(i) for i in range(CODE_POINTS) if chr(i).isalnum() or chr(i) == "_"}),
    ("SPACE", SPACE, set(SEPARATORS)),
    ("SIGN", SIGN, set("+-")),
    ("QUOTE", QUOTE, set("'\"")),
    ("_FEEDCHAR", _FEEDCHAR,
     {chr(i) for i in range(CODE_POINTS) if chr(i) not in SEPARATORS + ";&|<>()`$'\"\\"}),
]


def _named(names):
    return "(?<![" + WORDCH + ".-])(?:" + names + ")(?![" + WORDCH + ".-])"


# Every regex constant of the guard, rebuilt from the classes above.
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
# The compile flags of every pinned constant.
PINNED_FLAGS = {name: re.UNICODE for name in PINNED_PATTERNS}
PINNED_FLAGS["FEED"] = re.UNICODE | re.DOTALL
RE_ARITY = {"search": 2, "match": 2, "fullmatch": 2, "finditer": 2, "findall": 2, "split": 2,
            "sub": 3}
PATTERN_METHODS = {"match", "search", "fullmatch", "finditer", "findall", "sub", "subn"}
STR_TESTS = {name for name in dir(str) if name.startswith("is")}


def load_guard():
    spec = importlib.util.spec_from_file_location("helper_conventions_guard", str(GUARD))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def is_re(node, attr):
    """True if node is a call of re.<attr> (of any re function when attr is None)."""
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == "re"
            and attr in (None, node.func.attr))


def is_str(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def case_numbers():
    return [int(name[len("test_case_"):]) for cls in (Behaviour, Registration, Design)
            for name in dir(cls) if name.startswith("test_case_")]


def expected_stdout():
    """The expected stdout of every behaviour case, by case number."""
    expected = {n: e for n, _, e in COMMAND_CASES + TIMED_CASES + PAYLOAD_CASES}
    # The stdout case 235 expects for each character of NON_SEPARATORS.
    expected[235] = V4
    return expected


class Design(unittest.TestCase):
    def setUp(self):
        if not GUARD.is_file():
            self.fail("guard missing: {}".format(GUARD))
        self.guard = load_guard()

    def test_case_217(self):
        for name, cls, members in CLASS_MEMBERS:
            matched = {chr(i) for i in range(CODE_POINTS) if re.fullmatch(cls, chr(i))}
            self.assertEqual(matched, members, name)
        self.assertFalse(re.fullmatch(LETTER, E_ACUTE))
        self.assertTrue(re.fullmatch(WORDCH, E_ACUTE))
        numbers = case_numbers()
        self.assertEqual(len(numbers), len(set(numbers)))
        self.assertEqual(sorted(numbers), sorted(LABELS))
        expected = expected_stdout()
        self.assertEqual(set(expected), {n for n, label in LABELS.items() if label[0] != CHECK})
        forms = {V1: "1", V2: "2", V3: "3", V4: "4"}
        for number, (kind, form, residual, description) in sorted(LABELS.items()):
            self.assertIn(kind, (DENIED, ALLOWED, CHECK), number)
            self.assertIsInstance(residual, bool, number)
            self.assertTrue(DESCRIPTION.fullmatch(description), (number, description))
            self.assertNotIn("  ", description, number)
            self.assertLessEqual(len("- {}: {}".format(number, description)), LINE_LIMIT, number)
            if kind == CHECK:
                self.assertEqual((form, residual), (None, False), number)
                continue
            stdout = expected[number]
            if stdout == ALLOW:
                want = (ALLOWED, None)
            elif stdout in forms:
                want = (DENIED, forms[stdout])
            else:
                self.assertIn(stdout, CAUSE_LINES, number)
                want = (DENIED, "cause")
            self.assertEqual((kind, form), want, number)
            if residual:
                self.assertEqual(kind, ALLOWED, number)
        for line in render().split("\n"):
            self.assertLessEqual(len(line), LINE_LIMIT, line)
            self.assertEqual(line, line.rstrip(), line)
            self.assertTrue(line.isascii(), line)

    def test_case_218(self):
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

    def test_case_219(self):
        want = render().encode("utf-8")
        for path in generated_files():
            self.assertEqual(section(path.read_bytes()), want, str(path))

    def test_case_220(self):
        guard, config = (section(path.read_bytes()) for path in generated_files())
        self.assertIsNotNone(guard)
        self.assertEqual(guard, config)
        self.assertIn(guard.decode("utf-8"), self.guard.__doc__)

    def test_case_227(self):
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


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        _stale = drift()
        for _path in _stale:
            print("generated section differs: {}".format(_path))
        print("generated sections: {} differing file(s)".format(len(_stale)))
        sys.exit(1 if _stale else 0)
    if sys.argv[1:] == ["--write"]:
        sys.exit(write_sections())
    unittest.main()
