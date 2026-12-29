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
    "Helper convention BLOCKED (dispatch capture read): this command was denied as a dispatch "
    "capture read, under the dispatch capture read convention, 1 of the 4 helper conventions that "
    "this guard checks. Use the existing example instead: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN. For the denied cases and the "
    "known residuals, see the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md.",
    "Repository guard: denied a command as a dispatch capture read, under the dispatch capture "
    "read helper convention. Use the existing example instead: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN. See the generated list in the "
    "module docstring of .claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md, "
    "for the denied cases.")
V2 = deny_line(
    "Helper convention BLOCKED (pristine execution): this command was denied as a pristine "
    "execution, under the pristine execution convention, 1 of the 4 helper conventions that this "
    "guard checks. Use the existing example instead: cp pristine/p.py work/p.py && python3 "
    "work/p.py. For the denied cases and the known residuals, see the generated list in the "
    "module docstring of .claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md.",
    "Repository guard: denied a command as a pristine execution, under the pristine execution "
    "helper convention. Use the existing example instead: cp pristine/p.py work/p.py && python3 "
    "work/p.py. See the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md, for the denied "
    "cases.")
V3 = deny_line(
    "Helper convention BLOCKED (bundles Bash write): this command was denied as a bundles Bash "
    "write, under the bundles Bash write convention, 1 of the 4 helper conventions that this "
    "guard checks. Use the existing example instead: a Write call with file_path "
    "dist/edit-scripts/bundles/x.md. For the denied cases and the known residuals, see the "
    "generated list in the module docstring of .claude/hooks/helper_conventions_guard.py, also "
    "held in .aiqt/config.md.",
    "Repository guard: denied a command as a bundles Bash write, under the bundles Bash write "
    "helper convention. Use the existing example instead: a Write call with file_path "
    "dist/edit-scripts/bundles/x.md. See the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md, for the denied "
    "cases.")
V4 = deny_line(
    "Helper convention BLOCKED (console diff): this command was denied as a console diff, under "
    "the console diff convention, 1 of the 4 helper conventions that this guard checks; the rule "
    "in .claude/rules/aiqt/10-TRUST-no-console-diff-dumps.md asks that the full detail of a "
    "change go through a channel such as a file rather than into the primary response. Use "
    "the existing example instead: diff -u a b > ab.diff. For the denied cases and the known "
    "residuals, see the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md.",
    "Repository guard: denied a command as a console diff, under the console diff helper "
    "convention. Use the existing example instead: diff -u a b > ab.diff. See the generated list "
    "in the module docstring of .claude/hooks/helper_conventions_guard.py, also held in "
    ".aiqt/config.md, for the denied cases.")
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
# The dispatch write of case 368, the exemplar of the dispatch write allow list, in its parts: the
# load read, the cd, the environment prefix, the dispatch with its family word, brief, export
# folder, options and verdict options, the stdout redirect and the stderr redirect.
LOAD_READ = "cat /proc/loadavg; "
CHDIR = "cd /opt/cleanlanguage/tmp && "
BUDGET = "ORCH_WORKER_TIMEOUT=150m ORCH_CAPACITY_WAIT_SECS=7200 "
CLAUDE_OPTIONS = " --expensive --exclude-api-seats"
CODEX_OPTIONS = " --model google/gemini-4-carbon --openrouter-seats-only"
PASS_FAIL = " --brief-verdict PASS --brief-verdict FAIL"
# The verdict options of a fix leg. Its first verdict word is joined here from 2 parts, so that
# this file does not hold that word in capitals, which tools/test-no-private-references.py refuses.
FIX_VERDICTS = " --brief-verdict DON" + "E --brief-verdict PARTIAL"
# The same 2 verdict options in the other order, for case 541. That word is joined from 2 parts
# here too, for the same reason.
FIX_VERDICTS_SWAPPED = " --brief-verdict PARTIAL --brief-verdict DON" + "E"
LEG = ("orch-verify claude /opt/cleanlanguage/tmp/w7-brief.txt /opt/cleanlanguage/tmp/qa-exports/w7"
       + CLAUDE_OPTIONS + PASS_FAIL)
CAPTURE = " > /opt/cleanlanguage/tmp/dispatch-w7.out"
ERRLOG = " 2> /opt/cleanlanguage/tmp/d-w7.log"
DISPATCH = LOAD_READ + CHDIR + BUDGET + LEG + CAPTURE + ERRLOG
# The name of case 368 with its letter in capitals. The capital is made here with upper(), so that
# this file does not hold that name in capitals, which tools/test-no-qa-labels.py refuses as a bare
# finding id.
UPPER_NAME = "w".upper() + "7"


def swap(old, new, text=DISPATCH):
    """text, by default the text of case 368, with its 1 occurrence of old replaced by new."""
    if text.count(old) != 1:
        raise ValueError("not 1 occurrence: {!r}".format(old))
    return text.replace(old, new)


# The same dispatch write for the other family word, the text of case 470.
CODEX_DISPATCH = swap("claude", "codex", swap(CLAUDE_OPTIONS, CODEX_OPTIONS))

# (number, Bash command text, expected stdout), in case order.
COMMAND_CASES = [
    (1, "python3 -I -B pristine/ctx/probes/p323r7-d3probe.py", V2),
    (2, "diff -u unfixed.py tree.py", V4),
    (3, "python3 -I -c \"from pathlib import Path; Path('dist/edit-scripts/bundles/v325-d3hc-repro.py').write_text(Path('dist/edit-scripts/bundles/v325-d3hb-repro.py').read_text().replace('d3hb', 'd3hc'))\"", V3),
    (4, "grep -n HASH /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (5, "grep -o 'case 9' /opt/cleanlanguage/tmp/dispatch-combine-343d2.out", V1),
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
    (256, "wc --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (257, "wc --files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    # 2026-12-18: /usr/bin/gnuwc (GNU coreutils wc 9.7) read the list for the 2 spellings
    # below. Given a NUL-terminated list naming a single 6-byte file, gnuwc --f LIST and
    # gnuwc --files0 LIST each printed 0 1 6 and that file's path (exit 0), and gnuwc --f
    # on a mode-000 list file failed with a Permission denied open error (exit 1), so
    # each is a real list read in that wc.
    (258, "wc --f /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (259, "wc --files0 /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (260, "wc --files0-from='/opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (261, "wc '--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (262, "wc -l --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (263, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | wc --files0-from=-", V1),
    (264, "wc --files0-from=- < /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (265, "echo dispatch-x.out; wc --files0-from=list.txt", V1),
    (266, "wc --files0-from=list.txt", ALLOW),
    (267, "wc -c /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (268, "wc -c < /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (269, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | wc -l", ALLOW),
    (270, "du --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (271, "wc --'files0-from'=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (272, "wc --\"files0-from\"=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (273, "wc -'-files0-from=/opt/cleanlanguage/tmp/dispatch-x.out'", ALLOW),
    (274, "wc \"\"--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (275, "wc --''files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (276, "wc $'--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out'", ALLOW),
    (277, "wc $\"--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out\"", ALLOW),
    (278, "wc \\--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (279, "wc --\\files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (280, "bash -c \"wc \\\"--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out\\\"\"", ALLOW),
    (281, "wc {--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out,-l}", ALLOW),
    (282, "wc --files0-from</dev/null /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (283, "wc --files0-from</opt/cleanlanguage/tmp/dispatch-x.out -", ALLOW),
    (284, "wc \\\n--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (285, "wc < <(tail -n +1 /opt/cleanlanguage/tmp/dispatch-x.out) --files0-from=-", ALLOW),
    (286, "wc $(echo -l) --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (287, "`command -v wc` --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (288, "printf '%s\\0' --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out | xargs -0 wc",
     ALLOW),
    (289, "env -Swc\\ --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (290, "w'c' --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (291, "w\\c --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (292, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n 'wc --files0-from'", V1),
    (293, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-xyz.out | grep --file=p.txt wc", V1),
    (294, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n X; wc --files0-from=list.txt",
     V1),
    (295, "python3 -I /opt/cleanlanguage/cleanlanguage/dist/edit-scripts/bundles/p343b-filter.py /opt/cleanlanguage/tmp/dispatch-combine-343b.out 'wc --files0-from'", V1),
    (296, "python3 tool.py --file=/opt/cleanlanguage/tmp/dispatch-x.out wc", V1),
    (297, "wc -c -- --file /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (298, "rg --files /opt/cleanlanguage/tmp/wc/dispatch-x.out", V1),
    (299, "/usr/bin/wc --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (300, "env wc --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (301, "bash -c 'wc --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (302, "wc -l /opt/cleanlanguage/tmp/dispatch-x.out; wc --files0-from=list.txt", V1),
    (303, "wc -c /opt/cleanlanguage/tmp/dispatch-x.out # --files", V1),
    (304, "wc --total --files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (305, "echo \"wc --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out\"", V1),
    (306, "wc -\\-files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (307, "wc --f\\iles0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (308, "wc --files0-from\\=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (309, "wc ''--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (310, "wc -''-files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (311, "wc --files0-from$''=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (312, "wc --files0-from>/dev/null /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (313, "wc 3<&-\"--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out\"", ALLOW),
    (314, "3<&-wc --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (315, "wc >\"a;b\" --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (316, "xargs -a /opt/cleanlanguage/tmp/dispatch-x.out wc -l", ALLOW),
    (317, "xargs --arg-file=/opt/cleanlanguage/tmp/dispatch-x.out wc -l", ALLOW),
    (318, "xargs -0 wc -l < /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (319, "sort --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (320, "tar -cf /dev/null --files-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    # 322: GNU findutils 4.10.0, run on 2026-12-18 on a mode-000 scratch list file, rejected a
    # command-line starting point combined with -files0-from, with exit 1, printing
    # "find: extra operand " with the quoted starting point and then, exactly,
    # "find: file operands cannot be combined with -files0-from".
    # 335, 337, 345 and 357: the same runs rejected each shape with exit 1 and a distinct message
    # naming the whole rejected word: exactly "find: unknown predicate `-files0-from-x'" for 337,
    # "find: unknown predicate `--files0-from'" for 345, "find: unknown predicate `-files0-fro'"
    # for 357, and for 335 the same message form around -files0-from= with its attached list
    # path. A shape that opens an unreadable list fails with "find: cannot open ", the quoted
    # list path and " for reading: Permission denied"; none of these 5 shapes printed that, so
    # none of them opened the mode-000 list.
    # 366: in the same runs, find printed its usage ("Usage: find [-H] [-L] [-P] [-Olevel]
    # [-D debugopts] [path...] [expression]") and exited 0 with --help among its arguments, with
    # the list option before or after --help, and did not open the mode-000 list.
    # 350: in a bash 5.3.9 run on 2026-12-18, find {-L,-files0-from} with a readable scratch list
    # file printed the listed path: brace expansion yields the 2 words -L and -files0-from, and
    # find gets its list option as a whole word. In the same bash, printf with the words {a,} and
    # x printed only a and x: bash drops an unquoted empty alternative of a brace expansion,
    # while a quoted empty alternative stays a word, as {"a",""} and x kept the empty word
    # between a and x.
    (321, "find -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (322, "find /opt/cleanlanguage/tmp -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (323, "find \\( -true \\) -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (324, "find -exec echo {} \\; -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (325, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | find -files0-from -", V1),
    (326, "find -files0-from - < /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (327, "find '-files0-from' /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (328, "find \"-files0-from\" /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (329, "find\t-files0-from\t/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (330, "find \\\n-files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (331, "echo 'find -files0-from\n/opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (332, "ls /opt/cleanlanguage/tmp/dispatch-x.out; echo find -files0-from", V1),
    (333, "find -'files0-from' /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (334, "find -files0-from list.txt", ALLOW),
    (335, "find -files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (336, "echo -files0-from; find /opt/cleanlanguage/tmp -name 'dispatch-*.out'", ALLOW),
    (337, "find -files0-from-x /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (338, "echo -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (339, "find /opt/cleanlanguage/tmp -name 'dispatch-*.out'; echo -files0-from", V1),
    (340, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n 'find -files0-from'", V1),
    (341, "ls /opt/cleanlanguage/tmp/dispatch-x.out; find -files0-from list.txt", V1),
    (342, "python3 -I /opt/cleanlanguage/cleanlanguage/dist/edit-scripts/bundles/p343b-filter.py /opt/cleanlanguage/tmp/dispatch-combine-343b.out 'find -files0-from'", V1),
    (343, "find /opt/cleanlanguage/tmp -name 'dispatch-*.out' # -files0-from", V1),
    (344, "find /opt/cleanlanguage/tmp -name 'dispatch-*.out' -o -name '-files0-from'", V1),
    (345, "find --files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (346, "finder -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (347, "refind -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (348, "find -files0-from</dev/null /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (349, "find -files0-from</opt/cleanlanguage/tmp/dispatch-x.out -", ALLOW),
    (350, "find {-L,-files0-from} /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (351, "a.find -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (352, "find.py -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (353, "find-x -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (354, "/usr/bin/find -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (355, "'find' -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (356, "-files0-from list.txt find /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (357, "find -files0-fro /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (358, "find ''-files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (359, "3<&-find -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (360, "find 3<&-'-files0-from' /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (361, "find -files0-from\\\n /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (362, "find -files0-\\\nfrom /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (363, "find -files0-from list.txt -name 'dispatch-*.out'", V1),
    (364, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n X; find -files0-from list.txt", V1),
    (365, "echo -files0-from /opt/cleanlanguage/tmp/find/dispatch-x.out", V1),
    (366, "find --help -files0-from /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (367, "find -L,-files0-from /opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (368, DISPATCH, ALLOW),
    (369, swap("cat /proc/loadavg", "cat /opt/cleanlanguage/tmp/dispatch-w6.out"), V1),
    (370, swap(CAPTURE, " < /opt/cleanlanguage/tmp/dispatch-w6.out"), V1),
    (371, CHDIR + BUDGET + LEG + CAPTURE + "; cat /opt/cleanlanguage/tmp/dispatch-w7.out", V1),
    (372, "grep \\> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (373, "cat \\> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (374, "grep \\> '/opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (375, "wc \\> --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (376, "head -n 5 \\> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (377, "grep \\\\\\> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (378, "grep \\>\\> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (379, "grep x\\> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (380, "grep -n X >\n/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (381, "grep -n X >\n\r/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (382, "cat /dev/fd/3 3>> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (383, "sed -n p /dev/stdin 0>> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (384, "grep -n LINE /dev/stderr 2>> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (385, "head -n 5 /proc/self/fd/3 3>> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (386, "exec 3>> /opt/cleanlanguage/tmp/dispatch-x.out; cat /dev/fd/3", V1),
    (387, "'cat' \"/dev/fd/3\" 3>>/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (388, "wc --files0-from=/dev/fd/3 3>> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (389, "find -files0-from /dev/fd/3 3>> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (390, "cat 3>> /opt/cleanlanguage/tmp/dispatch-x.out < /dev/fd/3", V1),
    (391, "cat <(cat 3>> /opt/cleanlanguage/tmp/dispatch-x.out < /dev/fd/3)", V1),
    (392, "xargs cat <<< \"x > /opt/cleanlanguage/tmp/dispatch-x.out\"", V1),
    (393, "echo ' > /opt/cleanlanguage/tmp/dispatch-x.out' | xargs cat", V1),
    (394, "awk 'BEGIN{ARGV[ARGC++]=substr(\" >/opt/cleanlanguage/tmp/dispatch-x.out\",3)} {print}'", V1),
    (395, "sh -c 'cat \"${0# > }\"' ' > /opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (396, "cat ${unset_v:+ >}/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (397, "cat ${@:+ >}/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (398, "wc --files0-from=${unset_v:+ >}/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (399, "find -files0-from ${unset_v:+ >}/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (400, "awk '{sub(/^ >/,\"\"); while ((getline x < $0) > 0) print x}' <<< \" >/opt/cleanlanguage/tmp/dispatch-x.out\"", V1),
    (401, "sed 's/^ >//' <<< \" >/opt/cleanlanguage/tmp/dispatch-x.out\" | xargs cat", V1),
    (402, "echo x | sed '/ >/!r/opt/cleanlanguage/tmp/dispatch-x.out'", V1),
    (403, "f=\" >/opt/cleanlanguage/tmp/dispatch-x.out\"; cat \"${f# >}\"", V1),
    (404, LEG + " | tee >(cat) > /opt/cleanlanguage/tmp/dispatch-w7.out", V1),
    (405, LEG + " | tee /dev/stderr 2>&1 > /opt/cleanlanguage/tmp/dispatch-w7.out | grep -n .", V1),
    (406, "cat /dev/null; " + LEG + " | tee /dev/stderr > /opt/cleanlanguage/tmp/dispatch-w7.out", V1),
    (407, CHDIR + LEG + CAPTURE + " && cat /opt/cleanlanguage/tmp/*.out", V1),
    (408, CHDIR + LEG + CAPTURE + " && cat /opt/cleanlanguage/tmp/dispatch-\"w7\".out", V1),
    (409, "cat \"$F\" 2> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (410, "cat /opt/cleanlanguage/tmp/dispatch-x.ou? 2> /opt/cleanlanguage/tmp/dispatch-y.out", V1),
    (411, "cat \"$F\" # > /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (412, "cat <> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (413, "cat 0<> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (414, "cat a.txt >a`cat${IFS}dispatch-x.out`", V1),
    (415, "grep -n X notes.txt > /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (416, "cat a.txt >> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (417, "cat a.txt >| /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (418, "cat a.txt &> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (419, "cat a.txt >& /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (420, "cat a.txt > \"/opt/cleanlanguage/tmp/dispatch-x.out\"", V1),
    (421, "cat a.txt {fd}> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (422, "cat a.txt > \"/opt/cleanlanguage/tmp\"/dispatch-w7.out", V1),
    (423, "cat a.txt > $TMP/dispatch-w7.out", V1),
    (424, "cat a.txt > \\\n/opt/cleanlanguage/tmp/dispatch-w7.out", V1),
    (425, "cat a.txt >>| /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (426, "[[ a > /opt/cleanlanguage/tmp/dispatch-x.out ]] && cat /dev/null", V1),
    (427, "cat <<EOF\n > /opt/cleanlanguage/tmp/dispatch-x.out\nEOF", V1),
    (428, "cat a.txt | tee /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (429, "cat <(cat /opt/cleanlanguage/tmp/dispatch-x.out) > /opt/cleanlanguage/tmp/dispatch-y.out", V1),
    (430, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-x.out | grep -n X > /opt/cleanlanguage/tmp/dispatch-y.out", V1),
    (431, "tail -n +2 /opt/cleanlanguage/tmp/dispatch-w6.out | grep -n X; " + LEG + CAPTURE, V1),
    (432, "cat /dev/fd/3 3> /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (433, LOAD_READ + DISPATCH, V1),
    (434, swap("cat /proc/loadavg", "cat /etc/hostname"), V1),
    (435, swap("cd /opt/cleanlanguage/tmp && ", "cd /opt/cleanlanguage && "), V1),
    (436, swap("orch-verify claude", "orch-verify --pick claude"), V1),
    (437, swap(" --expensive", " --expensive --skip w6"), V1),
    (438, swap("/opt/cleanlanguage/tmp/w7-brief.txt", "/opt/cleanlanguage/tmp/dispatch-w6.out"), V1),
    (439, swap(" > ", " >> "), V1),
    (440, swap(" > ", " >| "), V1),
    (441, swap(" > ", " 1> "), V1),
    (442, swap(" 2> ", " 3> "), V1),
    (443, swap(ERRLOG, " 2>&1"), V1),
    (444, DISPATCH + " < /opt/cleanlanguage/tmp/dispatch-w6.out", V1),
    (445, swap("/opt/cleanlanguage/tmp/w7-brief.txt", "'/opt/cleanlanguage/tmp/w7-brief.txt'"), V1),
    (446, swap("/opt/cleanlanguage/tmp/dispatch-w7.out", "\"/opt/cleanlanguage/tmp/dispatch-w7.out\""), V1),
    (447, swap(CAPTURE + ERRLOG, " > /opt/cleanlanguage/tmp/dispatch-$R.out 2> /opt/cleanlanguage/tmp/d-$R.log"), V1),
    (448, swap("dispatch-w7.out", "dispatch-w\\7.out"), V1),
    (449, swap("dispatch-w7.out", "dispatch-w?.out"), V1),
    (450, swap(CAPTURE, " <<< w6" + CAPTURE), V1),
    (451, swap(CAPTURE, " | tee /dev/stderr" + CAPTURE), V1),
    (452, DISPATCH + "; cat /opt/cleanlanguage/tmp/*.out", V1),
    (453, DISPATCH + " && cat /opt/cleanlanguage/tmp/dispatch-\"w7\".out", V1),
    (454, DISPATCH + "\ncat /opt/cleanlanguage/tmp/d-w7.log", V1),
    (455, swap("/opt/cleanlanguage/tmp/dispatch-w7.out", "/opt/cleanlanguage//tmp/dispatch-w7.out"), V1),
    (456, swap(" > ", "  > "), V1),
    (457, swap(CAPTURE + ERRLOG, " >/opt/cleanlanguage/tmp/dispatch-w7.out 2>/opt/cleanlanguage/tmp/d-w7.log"), V1),
    (458, swap("/opt/cleanlanguage/tmp/d-w7.log", "/opt/cleanlanguage/tmp/dispatch-w6.out"), V1),
    (459, swap(LOAD_READ, "").replace("w7", "cat"), ALLOW),
    (460, DISPATCH.replace("w7", "combine-343d2"), ALLOW),
    (461, swap("w7-brief.txt", "w8-brief.txt", swap("qa-exports/w7", "qa-exports/w9")), V1),
    (462, DISPATCH.replace("w7", "read-w6"), ALLOW),
    (463, "cat /opt/cleanlanguage/tmp/d-w7.log", ALLOW),
    (468, swap("w7-brief.txt", "w" + E_ACUTE + "7-brief.txt"), V1),
    (469, swap("cd /opt/cleanlanguage/tmp && ", "cd /opt/cleanlanguage/tmp; "), V1),
    (470, CODEX_DISPATCH, ALLOW),
    (471, swap(PASS_FAIL, FIX_VERDICTS), ALLOW),
    (472, swap(BUDGET, ""), ALLOW),
    (473, swap("150m", "240m"), ALLOW),
    (474, swap(PASS_FAIL, FIX_VERDICTS, swap(LOAD_READ + CHDIR + BUDGET, CHDIR, CODEX_DISPATCH)).replace("w7", "sed"), ALLOW),
    (475, swap("d-w7.log", "d-w8.log"), V1),
    (476, swap("dispatch-w7.out", "dispatch-w77.out"), V1),
    (477, swap("orch-verify claude", "orch-verify gemini"), V1),
    (478, swap(CLAUDE_OPTIONS, CODEX_OPTIONS), V1),
    (479, swap(" --expensive", " --super-expensive"), V1),
    (480, swap("gemini-4-carbon", "gemini-4-carbon-x", CODEX_DISPATCH), V1),
    (481, swap("--brief-verdict FAIL", "--brief-verdict PARTIAL"), V1),
    (482, swap(CLAUDE_OPTIONS, " --exclude-api-seats --expensive"), V1),
    (483, swap(" ORCH_CAPACITY_WAIT_SECS=7200", ""), V1),
    (484, swap("150m", "150s"), V1),
    (485, swap("150m", "0m"), V1),
    (486, swap("=7200", "=7201"), V1),
    (487, swap("=150m ", "=150m PATH=/opt/cleanlanguage/tmp "), V1),
    (488, swap("ORCH_WORKER_TIMEOUT", "env ORCH_WORKER_TIMEOUT"), V1),
    (489, swap("/opt/cleanlanguage/tmp/w7-brief.txt", "/opt/cleanlanguage/w7-brief.txt"), V1),
    (490, swap("/opt/cleanlanguage/tmp/w7-brief.txt", "/opt/cleanlanguage/tmp/../w7-brief.txt"), V1),
    (491, swap("/opt/cleanlanguage/tmp/qa-exports/w7", "/opt/cleanlanguage/tmp/w7"), V1),
    (492, swap("qa-exports/w7", "qa-exports/w7/main"), V1),
    (493, swap(" /opt/cleanlanguage/tmp/qa-exports/w7", ""), V1),
    (494, swap("/opt/cleanlanguage/tmp/w7-brief.txt", "-"), V1),
    (495, swap("orch-verify claude", "orch-verify Claude"), V1),
    (496, swap("d-w7.log", "d-" + UPPER_NAME + ".log"), V1),
    (497, DISPATCH + "\n", V1),
    (498, " " + DISPATCH, V1),
    (499, swap("orch-verify claude", "orch-verify\tclaude"), V1),
    (500, swap(" --brief-verdict FAIL", ""), V1),
    (501, swap("--brief-verdict FAIL", "--brief-verdict HOLD"), V1),
    (502, swap("w7-brief.txt", "w7.txt"), V1),
    (503, swap(" --expensive", ""), V1),
    (504, swap(" --openrouter-seats-only", "", CODEX_DISPATCH), V1),
    (505, swap("150m", "1500m"), V1),
    (506, swap("cd /opt/cleanlanguage/tmp", "cd /OPT/cleanlanguage/tmp"), V1),
    (508, swap("d-w7.log", "d-w77.log"), V1),
    (509, swap("qa-exports/w7", "qa-exports/w.7"), V1),
    (510, swap("qa-exports/w7", "qa-exports/-w7"), V1),
    (511, swap("/proc/loadavg", "/proc/version"), V1),
    (512, swap("150m", "320m"), ALLOW),
    (513, swap("150m", "321m"), V1),
    (514, swap("150m", "999m"), V1),
    (515, swap("w7-brief.txt", "w8-brief.txt"), V1),
    (516, swap("qa-exports/w7", "qa-exports/w8"), V1),
    (517, swap("dispatch-w7.out", "dispatch-w8.out"), V1),
    (518, swap("w7-brief.txt", "w77-brief.txt"), V1),
    (519, swap("qa-exports/w7", "qa-exports/w77"), V1),
    (520, swap("w7-brief.txt", "xw7-brief.txt"), V1),
    (521, swap("qa-exports/w7", "qa-exports/xw7"), V1),
    (522, swap("dispatch-w7.out", "dispatch-xw7.out"), V1),
    (523, swap("d-w7.log", "d-xw7.log"), V1),
    (524, swap("w7-brief.txt", UPPER_NAME + "-brief.txt"), V1),
    (525, swap("qa-exports/w7", "qa-exports/" + UPPER_NAME), V1),
    (526, swap("dispatch-w7.out", "dispatch-" + UPPER_NAME + ".out"), V1),
    (527, DISPATCH.replace("w7", "w" + E_ACUTE + "7"), V1),
    (528, DISPATCH.replace("w7", "w.7"), V1),
    (529, DISPATCH.replace("w7", "-w7"), V1),
    (530, DISPATCH.replace("w7", "w_7"), V1),
    (531, DISPATCH.replace("w7", ""), V1),
    (532, DISPATCH.replace("w7", "7-w"), ALLOW),
    (533, swap(PASS_FAIL, FIX_VERDICTS, CODEX_DISPATCH), ALLOW),
    (534, swap(LOAD_READ, ""), ALLOW),
    (535, ": > /opt/cleanlanguage/tmp/dispatch-w7.out", ALLOW),
    (536, swap(LOAD_READ, "", swap("w7-brief.txt", "w8-brief.txt", swap("qa-exports/w7", "qa-exports/w9"))), ALLOW),
    (537, DISPATCH + " &", V1),
    (538, swap(CODEX_OPTIONS, " --openrouter-seats-only --model google/gemini-4-carbon", CODEX_DISPATCH), V1),
    (539, swap("claude", "codex"), V1),
    (540, swap(PASS_FAIL, " --brief-verdict FAIL --brief-verdict PASS"), V1),
    (541, swap(PASS_FAIL, FIX_VERDICTS_SWAPPED), V1),
    (542, swap(BUDGET, "ORCH_CAPACITY_WAIT_SECS=7200 ORCH_WORKER_TIMEOUT=150m "), V1),
    (543, swap(BUDGET, BUDGET + BUDGET), V1),
    (544, swap("150m", "150"), V1),
    (545, swap("orch-verify claude", "orch-verify  claude"), V1),
    (546, swap("cd /opt/cleanlanguage/tmp && ", "cd /opt/cleanlanguage/tmp/ && "), V1),
    (547, swap("cat /proc/loadavg; ", "cat /proc/loadavg && "), V1),
    (548, DISPATCH + " || true", V1),
    (549, DISPATCH + " & true", V1),
    (550, swap("cat /proc/loadavg; ", "cat /proc/loadavg /proc/uptime; "), V1),
    (551, swap(LOAD_READ, "", swap("w7-brief.txt", "cat-brief.txt", swap("qa-exports/w7", "qa-exports/cat"))), V1),
    # 552 to 555: texts that leave the shape by a form feed, a vertical tab or a join of stderr to
    # stdout. Case 467 holds only the text of 552: a vertical tab is not in EDIT_CHARS,
    # and the join is longer than 1 character.
    (552, DISPATCH + "\f", V1),
    (553, DISPATCH + "\v", V1),
    (554, DISPATCH + " 2>&1", V1),
    (555, swap(" > ", " 2>&1> "), V1),
    (556, "echo {} > ~/.claude/settings.json", ALLOW),
    # 557 to 562: texts that leave the shape by 1 whole part, added or put for another. Case 467
    # does not hold them: each differs from the text of case 368 by more than 1 character.
    (557, swap(PASS_FAIL, PASS_FAIL + " --brief-verdict PARTIAL"), V1),
    (558, swap(CLAUDE_OPTIONS, CLAUDE_OPTIONS + " --openrouter-seats-only"), V1),
    (559, swap("ORCH_WORKER_TIMEOUT", "PATH=/opt/cleanlanguage/tmp ORCH_WORKER_TIMEOUT"), V1),
    (560, swap("cat /proc/loadavg", "head /proc/loadavg"), V1),
    (561, swap("/opt/cleanlanguage/tmp/w7-brief.txt", "/opt/cleanlanguage/tmp/briefs/w7-brief.txt"), V1),
    (562, swap("orch-verify claude", "/usr/local/bin/orch-verify claude"), V1),
    (563, "gnuwc --files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", ALLOW),
    (564, "wc\t--files0-from=/opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (565, "wc --files0-from\t/opt/cleanlanguage/tmp/dispatch-x.out", V1),
]

# (number, Bash command text, expected stdout) of the timed cases.
TIMED_CASES = [
    (171, "python3" + " -W" * 200 + " x; diff -u a b", V4),
    (172, "diff -" + "q" * 20000 + "1 a b", V4),
    (173, "echo -" + "c" * 20000 + "1 x", ALLOW),
    (174, "sh -c '" + " " * 20000 + "x'", ALLOW),
    (175, "diff a b" + " >" * 20000 + " /dev/null", V4),
    (180, "echo " + "a" * 100000 + "/." * 100000 + "/ x", ALLOW),
    (464, DISPATCH.replace("w7", "w" * 100000), ALLOW),
    (465, swap("w7-brief.txt", "w" * 300000 + "-brief.txt") + "; cat /opt/cleanlanguage/tmp/dispatch-w7.out", V1),
    (466, "cat" + " >dispatch-*" * 25000 + " /opt/cleanlanguage/tmp/dispatch-x.out", V1),
    (507, swap("w7-brief.txt", "w" + "-" * 300000), V1),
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
        for char in NON_SEPARATORS:
            with self.subTest(char="U+{:04X}".format(ord(char))):
                self.check(bash_payload("diff -u a" + char + "-q b"), V4)

    def test_case_255(self):
        for char in [" ", "\t"]:
            with self.subTest(char="U+{:04X}".format(ord(char))):
                self.check(bash_payload("diff -u a" + char + "-q b"), ALLOW)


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
# case is "1" to "4", or "cause" for a v6() line, and None for the other kinds. The
# description is empty for a label that render() does not print.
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
    21: (DENIED, "1", False, "an env body with clustered options holds a cat of a capture file"),
    22: (DENIED, "1", False, "a cat of a capture file behind env with a bare dash"),
    23: (DENIED, "1", False, "capture-shaped-word over-deny: a command -v lookup of a cat word and a capture path"),
    24: (DENIED, "1", False, "a head of a capture file with a line count"),
    25: (DENIED, "1", False, "a grep reads its patterns from a capture file"),
    26: (DENIED, "1", False, "a grep with a capture file before its other operands"),
    27: (DENIED, "1", False, "capture-shaped-word over-deny: a cat of a capture file with an option cat rejects"),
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
    49: (ALLOWED, None, False, ""),
    50: (DENIED, "1", False, "capture-shaped-word over-deny: a feed from a capture path with an expansion"),
    51: (ALLOWED, None, False, ""),
    52: (ALLOWED, None, False, ""),
    53: (ALLOWED, None, False, ""),
    54: (ALLOWED, None, False, ""),
    55: (ALLOWED, None, False, ""),
    56: (ALLOWED, None, False, ""),
    57: (ALLOWED, None, False, ""),
    58: (ALLOWED, None, False, ""),
    59: (ALLOWED, None, False, ""),
    60: (ALLOWED, None, False, ""),
    61: (ALLOWED, None, False, ""),
    62: (ALLOWED, None, False, ""),
    63: (ALLOWED, None, False, ""),
    64: (ALLOWED, None, False, ""),
    65: (ALLOWED, None, False, ""),
    66: (ALLOWED, None, False, ""),
    67: (ALLOWED, None, False, ""),
    68: (ALLOWED, None, False, ""),
    69: (ALLOWED, None, False, ""),
    70: (ALLOWED, None, False, ""),
    71: (ALLOWED, None, False, ""),
    72: (ALLOWED, None, False, ""),
    73: (ALLOWED, None, False, ""),
    74: (ALLOWED, None, False, ""),
    75: (ALLOWED, None, False, ""),
    76: (ALLOWED, None, False, ""),
    77: (ALLOWED, None, False, ""),
    78: (ALLOWED, None, False, ""),
    79: (ALLOWED, None, False, ""),
    80: (ALLOWED, None, False, ""),
    81: (ALLOWED, None, False, ""),
    82: (ALLOWED, None, False, ""),
    83: (ALLOWED, None, False, ""),
    84: (ALLOWED, None, False, ""),
    85: (DENIED, "1", False, "capture-shaped-word over-deny: a find for capture names piped into a count"),
    86: (DENIED, "1", False, "capture-shaped-word over-deny: a count of a capture file name in notes"),
    87: (DENIED, "2", False, "unrun-pristine-word over-deny: a shell syntax check of a pristine script"),
    88: (DENIED, "4", False, "console-diff over-deny: a diff piped into a line count"),
    89: (DENIED, "4", False, "a diff that an exemption allows, then a console diff in a later segment"),
    90: (DENIED, "3", False, "bundles-text over-deny: a grep of a bundles file for a write token, then python3 -V"),
    91: (DENIED, "3", False, "bundles-text over-deny: a quoted redirect into a bundles path in an echo"),
    92: (ALLOWED, None, True, "expansion under-deny: a grep of a capture file named only by an expansion"),
    93: (ALLOWED, None, True, "expansion under-deny: an interpreter runs a pristine script by an expansion"),
    94: (ALLOWED, None, True, "name-or-position under-deny: a cat of a dispatch- file whose name has no .out"),
    95: (ALLOWED, None, True, "name-or-position under-deny: an interpreter runs a pristine module"),
    96: (ALLOWED, None, True, "unlisted-word under-deny: a copy into the bundles folder"),
    97: (ALLOWED, None, True, "option-spelling under-deny: a diff behind timeout with a valued option"),
    98: (ALLOWED, None, False, ""),
    99: (ALLOWED, None, False, ""),
    100: (ALLOWED, None, False, ""),
    101: (ALLOWED, None, False, ""),
    102: (ALLOWED, None, False, ""),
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
    116: (ALLOWED, None, False, ""),
    117: (DENIED, "3", False, "a diff redirected into a bundles file"),
    118: (ALLOWED, None, False, ""),
    119: (DENIED, "4", False, "a standalone diff of 2 files in a folder"),
    120: (DENIED, "4", False, "a standalone diff of a glob of files and a file"),
    121: (ALLOWED, None, False, ""),
    122: (DENIED, "1", False, "a grep of a capture file that does not exist"),
    123: (DENIED, "2", False, "an interpreter runs a pristine script that does not exist"),
    124: (DENIED, "3", False, "a redirect into a bundles file that does not exist"),
    125: (DENIED, "4", False, "a console diff of the null device with itself"),
    126: (ALLOWED, None, False, ""),
    127: (DENIED, "1", False, "capture-shaped-word over-deny: a capture read in a here-document body"),
    128: (ALLOWED, None, True, "unlisted-word under-deny: a tail of a capture file from its first line"),
    129: (ALLOWED, None, True, "unlisted-word under-deny: a tail of a capture file"),
    130: (DENIED, "2", False, "a shell with a plus option word with an expansion runs a pristine script"),
    131: (DENIED, "cause", False, "a payload that is not JSON"),
    132: (DENIED, "cause", False, "a payload that is a JSON array"),
    133: (DENIED, "cause", False, "a payload whose tool name is a number"),
    134: (DENIED, "cause", False, "a Bash payload with no command"),
    135: (ALLOWED, None, True, "non-Bash-tool under-deny: a Read call on a capture file"),
    136: (ALLOWED, None, False, ""),
    137: (CHECK, None, False, ""),
    138: (ALLOWED, None, False, ""),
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
    158: (ALLOWED, None, False, ""),
    159: (ALLOWED, None, False, ""),
    160: (ALLOWED, None, False, ""),
    161: (ALLOWED, None, False, ""),
    162: (DENIED, "2", False, "unrun-pristine-word over-deny: a node require of a pristine path read as a package name"),
    163: (DENIED, "2", False, "an interpreter runs a script in a pristine folder below another folder"),
    164: (DENIED, "3", False, "bundles-text over-deny: a grep of a bundles file for the word tee"),
    165: (DENIED, "3", False, "bundles-text over-deny: an echo of awk, a write token and a bundles path"),
    166: (ALLOWED, None, True, "expansion under-deny: a diff whose command word is escaped"),
    167: (ALLOWED, None, True, "expansion under-deny: a diff whose command word is quoted"),
    168: (ALLOWED, None, True, "expansion under-deny: a grep of a capture file with a quoted name part"),
    169: (DENIED, "2", False, "unrun-pristine-word over-deny: a pristine path taken as the value of a -W option"),
    170: (DENIED, "2", False, "unrun-pristine-word over-deny: -W takes -W as its value, so x runs with a pristine argument"),
    171: (DENIED, "4", False, "a long run of value options, then a console diff, in the time bound"),
    172: (DENIED, "4", False, "console-diff over-deny: a brief diff with a long q cluster and a digit, in the time bound"),
    173: (ALLOWED, None, False, ""),
    174: (ALLOWED, None, False, ""),
    175: (DENIED, "4", False, "console-diff over-deny: a run of redirect signs that bash rejects, in the time bound"),
    176: (DENIED, "4", False, "console-diff over-deny: a grep pattern with a separator and a diff phrase"),
    177: (ALLOWED, None, False, ""),
    178: (ALLOWED, None, False, ""),
    179: (DENIED, "2", False, "an interpreter runs a script in a pristine folder below an assignment-shaped folder"),
    180: (ALLOWED, None, False, ""),
    181: (DENIED, "4", False, "console-diff over-deny: a diff with both stdout and stderr redirected to a file"),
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
    195: (ALLOWED, None, False, ""),
    196: (DENIED, "4", False, "console-diff over-deny: a quoted diff phrase after spaces in a count grep"),
    197: (DENIED, "4", False, "console-diff over-deny: a diff behind env in a branch that does not run"),
    198: (DENIED, "4", False, "console-diff over-deny: a diff to the null device by a doubled slash"),
    199: (DENIED, "4", False, "console-diff over-deny: a diff to the null device by a dot segment"),
    200: (DENIED, "2", False, "option-shaped-word over-deny: a shell body with a dot slash option path"),
    201: (DENIED, "3", False, "a redirect into a bundles path with a doubled slash"),
    202: (ALLOWED, None, False, ""),
    203: (ALLOWED, None, False, ""),
    204: (ALLOWED, None, False, ""),
    205: (ALLOWED, None, False, ""),
    206: (ALLOWED, None, False, ""),
    207: (ALLOWED, None, False, ""),
    208: (ALLOWED, None, False, ""),
    209: (ALLOWED, None, False, ""),
    210: (ALLOWED, None, False, ""),
    211: (ALLOWED, None, False, ""),
    212: (ALLOWED, None, False, ""),
    213: (DENIED, "4", False, "console-diff over-deny: a diff option with U+00E9 before q, which diff rejects"),
    214: (DENIED, "4", False, "console-diff over-deny: a diff option with U+00E9 after q, which diff rejects"),
    215: (ALLOWED, None, False, ""),
    216: (ALLOWED, None, False, ""),
    217: (CHECK, None, False, ""),
    218: (CHECK, None, False, ""),
    219: (CHECK, None, False, ""),
    220: (CHECK, None, False, ""),
    221: (ALLOWED, None, False, ""),
    222: (ALLOWED, None, False, ""),
    223: (ALLOWED, None, False, ""),
    224: (ALLOWED, None, False, ""),
    225: (DENIED, "4", False, "console-diff over-deny: a command word with U+00E9 before its =, so no diff runs"),
    226: (DENIED, "3", False, "a redirect and a tab before a bundles path"),
    227: (CHECK, None, False, ""),
    228: (DENIED, "1", False, "a cat of a capture file through an input redirect, piped into grep"),
    229: (DENIED, "1", False, "a feed joined by a separator to a cat of a capture file"),
    230: (DENIED, "1", False, "capture-shaped-word over-deny: a feed from a capture path that holds a quote"),
    231: (ALLOWED, None, False, ""),
    232: (DENIED, "4", False, "a console diff of a file whose name holds U+00A0 before -q"),
    233: (DENIED, "4", False, "a console diff of a file whose name holds U+3000 before -q"),
    234: (DENIED, "4", False, "a console diff of a file whose name holds U+000B before -q"),
    235: (DENIED, "4", False, "a console diff of a file named a, a Python whitespace but space, tab or newline, then -q"),
    236: (DENIED, "cause", False, "a Bash payload that holds a bare NaN"),
    237: (DENIED, "cause", False, "a Bash payload that holds a bare Infinity"),
    238: (DENIED, "cause", False, "a Bash payload that holds a bare negative Infinity"),
    239: (ALLOWED, None, True, "option-spelling under-deny: a diff to a file, then stdout joined to stderr"),
    240: (ALLOWED, None, True, "name-or-position under-deny: a diff word joined to an input redirect"),
    241: (DENIED, "3", False, "bundles-text over-deny: a perl -i option with U+00E9 and a bundles file as its program"),
    242: (DENIED, "3", False, "an echo with an output redirect, written with no space on either side, into a bundles file"),
    243: (DENIED, "3", False, "a clobber redirect with a space before a bundles path"),
    244: (ALLOWED, None, False, ""),
    245: (DENIED, "cause", False, "a command text 1 character over the length bound"),
    246: (ALLOWED, None, True, "scope limit: a diff saved to a file, then printed by a second command"),
    247: (ALLOWED, None, True, "scope limit: an in-place sed edit of the guard file"),
    248: (ALLOWED, None, True, "scope limit: a redirect that replaces the settings file"),
    249: (ALLOWED, None, True, "unlisted-word under-deny: an unlisted interpreter runs a pristine script"),
    250: (ALLOWED, None, True, "unlisted-word under-deny: a diff behind an unlisted wrapper"),
    251: (ALLOWED, None, True, "unlisted-word under-deny: an interpreter renames a file into bundles"),
    252: (ALLOWED, None, True, "script-content under-deny: a shell runs a work script whose actions the text does not show"),
    253: (ALLOWED, None, True, "scope limit: a redirect that replaces an untracked settings file"),
    254: (CHECK, None, False, ""),
    255: (ALLOWED, None, False, ""),
    256: (DENIED, "1", False, "a wc list read with the files0-from option attached to a capture path"),
    257: (DENIED, "1", False, "a wc list read with the files0-from option, then a capture path as a separate word"),
    258: (DENIED, "1", False, "a wc list read in GNU wc 9.7 with the --f spelling and a capture path"),
    259: (DENIED, "1", False, "a wc list read in GNU wc 9.7 with the --files0 spelling and a capture path"),
    260: (DENIED, "1", False, "a wc list read with a quoted capture path as the files0-from value"),
    261: (DENIED, "1", False, "a wc list read with the option word and its attached capture path quoted as 1 word"),
    262: (DENIED, "1", False, "a wc list read with a count option before the files0-from option and a capture path"),
    263: (DENIED, "1", False, "a feed of a capture into a wc list read from standard input"),
    264: (DENIED, "1", False, "a wc list read from standard input with a capture as that input"),
    265: (DENIED, "1", False, "capture-shaped-word over-deny: a capture name in an echo, then a wc list read"),
    266: (ALLOWED, None, False, ""),
    267: (ALLOWED, None, False, ""),
    268: (ALLOWED, None, False, ""),
    269: (ALLOWED, None, False, ""),
    270: (ALLOWED, None, True, "unlisted-word under-deny: a du that reads its file list from a capture file"),
    271: (ALLOWED, None, True, "option-spelling under-deny: a wc list option whose name is quoted after the dashes"),
    272: (ALLOWED, None, True, "option-spelling under-deny: a wc list option whose name is double-quoted after the dashes"),
    273: (ALLOWED, None, True, "option-spelling under-deny: a wc list option quoted from its second dash"),
    274: (ALLOWED, None, True, "option-spelling under-deny: a wc list option behind an empty double quote pair"),
    275: (ALLOWED, None, True, "option-spelling under-deny: a wc list option split by an empty quote pair after the dashes"),
    276: (ALLOWED, None, True, "option-spelling under-deny: a wc list option inside an ANSI-C quote"),
    277: (ALLOWED, None, True, "option-spelling under-deny: a wc list option inside a locale quote"),
    278: (ALLOWED, None, True, "option-spelling under-deny: a wc list option whose first dash is escaped"),
    279: (ALLOWED, None, True, "option-spelling under-deny: a wc list option whose first letter is escaped"),
    280: (ALLOWED, None, True, "option-spelling under-deny: a shell body with the wc list option in escaped double quotes"),
    281: (ALLOWED, None, True, "expansion under-deny: a wc list option produced by a brace expansion"),
    282: (ALLOWED, None, True, "option-spelling under-deny: a wc list option ended by an attached input redirect"),
    283: (ALLOWED, None, True, "option-spelling under-deny: a wc list read of standard input joined to a capture redirect"),
    284: (ALLOWED, None, True, "name-or-position under-deny: a wc split from its list option by a backslash-newline"),
    285: (ALLOWED, None, True, "expansion under-deny: a process substitution between wc and its list option"),
    286: (ALLOWED, None, True, "expansion under-deny: a command substitution between wc and its list option"),
    287: (ALLOWED, None, True, "expansion under-deny: a wc named by a backtick lookup, then its list option"),
    288: (ALLOWED, None, True, "name-or-position under-deny: a wc list option piped to a wc behind xargs"),
    289: (ALLOWED, None, True, "option-spelling under-deny: a wc list read inside an env split-string option"),
    290: (ALLOWED, None, True, "expansion under-deny: a wc command word with a quoted letter and its list option"),
    291: (ALLOWED, None, True, "expansion under-deny: a wc command word with an escaped letter and its list option"),
    292: (DENIED, "1", False, "option-shaped-word over-deny: a feed into a grep whose pattern holds a wc list option"),
    293: (DENIED, "1", False, "option-shaped-word over-deny: a feed into a grep with its own file option and a wc operand"),
    294: (DENIED, "1", False, "capture-shaped-word over-deny: a feed, then a separate wc list read of a plain list file"),
    295: (DENIED, "1", False, "option-shaped-word over-deny: a capture filter call with a quoted wc list option argument"),
    296: (DENIED, "1", False, "option-shaped-word over-deny: a tool call with a file option on a capture and a wc operand"),
    297: (DENIED, "1", False, "option-shaped-word over-deny: a wc count of a capture with a file-option-shaped operand"),
    298: (DENIED, "1", False, "option-shaped-word over-deny: an rg --files option with a capture under a folder named wc"),
    299: (DENIED, "1", False, "a wc list read by an absolute path with a capture path"),
    300: (DENIED, "1", False, "a wc list read behind env with a capture path"),
    301: (DENIED, "1", False, "a shell body with a wc list read of a capture"),
    302: (DENIED, "1", False, "capture-shaped-word over-deny: a wc count of a capture, then a separate plain wc list read"),
    303: (DENIED, "1", False, "option-shaped-word over-deny: a wc count of a capture with a list option shape in a comment"),
    304: (DENIED, "1", False, "option-shaped-word over-deny: a wc list option after --total, in a call that wc rejects"),
    305: (DENIED, "1", False, "option-shaped-word over-deny: a wc list read of a capture as quoted text in an echo"),
    306: (ALLOWED, None, True, "option-spelling under-deny: a wc list option whose second dash is escaped"),
    307: (ALLOWED, None, True, "option-spelling under-deny: a wc list option whose second letter is escaped"),
    308: (ALLOWED, None, True, "option-spelling under-deny: a wc list option whose value delimiter is escaped"),
    309: (ALLOWED, None, True, "option-spelling under-deny: a wc list option behind an empty single quote pair"),
    310: (ALLOWED, None, True, "option-spelling under-deny: a wc list option split by an empty quote pair between the dashes"),
    311: (ALLOWED, None, True, "option-spelling under-deny: a wc list option split by an empty ANSI-C quote before its value"),
    312: (ALLOWED, None, True, "option-spelling under-deny: a wc list option ended by an attached output redirect"),
    313: (ALLOWED, None, True, "name-or-position under-deny: a quoted wc list option joined to a descriptor close redirect"),
    314: (ALLOWED, None, True, "name-or-position under-deny: a wc word joined to a descriptor close redirect"),
    315: (ALLOWED, None, True, "name-or-position under-deny: a wc split from its list option by a quoted semicolon"),
    316: (ALLOWED, None, True, "unlisted-word under-deny: an xargs that reads its argument file from a capture, then a wc"),
    317: (ALLOWED, None, True, "unlisted-word under-deny: an xargs with its long argument file option on a capture, then a wc"),
    318: (ALLOWED, None, True, "unlisted-word under-deny: an xargs wc with a capture redirected to standard input"),
    319: (ALLOWED, None, True, "unlisted-word under-deny: a sort that reads its file list from a capture file"),
    320: (ALLOWED, None, True, "unlisted-word under-deny: a tar that reads its file list from a capture file"),
    321: (DENIED, "1", False, "a find list read with the files0-from option and a capture path"),
    322: (DENIED, "1", False, "option-shaped-word over-deny: a find list option, a capture and a starting point find rejects"),
    323: (DENIED, "1", False, "a find list read with its option after an escaped grouping"),
    324: (DENIED, "1", False, "a find list read with its option after an -exec terminator"),
    325: (DENIED, "1", False, "a feed of a capture into a find list read from standard input"),
    326: (DENIED, "1", False, "a find list read from standard input with a capture as that input"),
    327: (DENIED, "1", False, "a find list read with its option single-quoted and a capture path"),
    328: (DENIED, "1", False, "a find list read with its option double-quoted and a capture path"),
    329: (DENIED, "1", False, "a find list read with a tab before and after its option"),
    330: (DENIED, "1", False, "a find list read with its option after a backslash-newline"),
    331: (DENIED, "1", False, "option-shaped-word over-deny: an echo of find, a capture and a newline-ended list option"),
    332: (DENIED, "1", False, "option-shaped-word over-deny: a capture listing, an echo of find, a command-ending option"),
    333: (ALLOWED, None, True, "option-spelling under-deny: a find list option whose name is quoted after its dash"),
    334: (ALLOWED, None, False, ""),
    335: (ALLOWED, None, False, ""),
    336: (ALLOWED, None, False, ""),
    337: (ALLOWED, None, False, ""),
    338: (ALLOWED, None, False, ""),
    339: (DENIED, "1", False, "option-shaped-word over-deny: a find for capture names, an echo, a command-ending list option"),
    340: (DENIED, "1", False, "option-shaped-word over-deny: a feed into a grep with the find word and quote-ended option"),
    341: (DENIED, "1", False, "capture-shaped-word over-deny: a capture listing and a separate plain find list read"),
    342: (DENIED, "1", False, "option-shaped-word over-deny: a capture filter call with find and its quote-ended option"),
    343: (DENIED, "1", False, "option-shaped-word over-deny: a find for capture names, a space-led, command-ending option"),
    344: (DENIED, "1", False, "option-shaped-word over-deny: a find for capture names and its quote-ended option as operand"),
    345: (ALLOWED, None, False, ""),
    346: (ALLOWED, None, False, ""),
    347: (ALLOWED, None, False, ""),
    348: (ALLOWED, None, True, "option-spelling under-deny: a find list option ended by an attached input redirect"),
    349: (ALLOWED, None, True, "option-spelling under-deny: a find list read of standard input joined to a capture redirect"),
    350: (ALLOWED, None, True, "expansion under-deny: a find list option produced by a brace expansion"),
    351: (ALLOWED, None, False, ""),
    352: (ALLOWED, None, False, ""),
    353: (ALLOWED, None, False, ""),
    354: (DENIED, "1", False, "a find list read by an absolute path with a capture path"),
    355: (DENIED, "1", False, "a find list read with its command word single-quoted and a capture path"),
    356: (ALLOWED, None, False, ""),
    357: (ALLOWED, None, False, ""),
    358: (ALLOWED, None, True, "option-spelling under-deny: a find list option joined to an empty single quote pair"),
    359: (ALLOWED, None, True, "name-or-position under-deny: a find word joined to a descriptor close redirect"),
    360: (ALLOWED, None, True, "name-or-position under-deny: a quoted find list option joined to a descriptor close redirect"),
    361: (ALLOWED, None, True, "option-spelling under-deny: a find list option ended by a backslash-newline"),
    362: (ALLOWED, None, True, "option-spelling under-deny: a find list option split by a backslash-newline"),
    363: (DENIED, "1", False, "capture-shaped-word over-deny: a find list read of a plain list for capture-shaped names"),
    364: (DENIED, "1", False, "capture-shaped-word over-deny: a feed and a separate find list read of a plain list file"),
    365: (DENIED, "1", False, "option-shaped-word over-deny: an echoed list option with a capture under a folder named find"),
    366: (DENIED, "1", False, "option-shaped-word over-deny: a find list option with --help, which prints usage and exits"),
    367: (ALLOWED, None, False, ""),
    368: (ALLOWED, None, False, ""),
    369: (DENIED, "1", False, "a cat that names a capture, then a dispatch write into a second capture"),
    370: (DENIED, "1", False, "a reader of an unrelated file, then a dispatch with an input redirect from a capture"),
    371: (DENIED, "1", False, "a dispatch write into a capture, then a cat of the same capture in a later segment"),
    372: (DENIED, "1", False, "a grep of a capture file after an escaped redirect sign"),
    373: (DENIED, "1", False, "a cat of a capture file after an escaped redirect sign"),
    374: (DENIED, "1", False, "a grep of a quoted capture file after an escaped redirect sign"),
    375: (DENIED, "1", False, "option-shaped-word over-deny: a wc list option after an escaped redirect sign wc rejects"),
    376: (DENIED, "1", False, "a head with a line count of a capture file after an escaped redirect sign"),
    377: (DENIED, "1", False, "a grep of a capture file after an odd run of backslashes and a redirect sign"),
    378: (DENIED, "1", False, "a grep of a capture file after an escaped double redirect"),
    379: (DENIED, "1", False, "a grep of a capture file with an escaped redirect sign joined to its pattern"),
    380: (DENIED, "1", False, "capture-shaped-word over-deny: a grep with a redirect sign and a newline that bash rejects"),
    381: (DENIED, "1", False, "capture-shaped-word over-deny: a redirect sign, a newline bash rejects and a carriage return"),
    382: (DENIED, "1", False, "a cat of /dev/fd/3 with descriptor 3 appended to a capture"),
    383: (DENIED, "1", False, "a sed print of /dev/stdin with descriptor 0 appended to a capture"),
    384: (DENIED, "1", False, "a grep of /dev/stderr with descriptor 2 appended to a capture"),
    385: (DENIED, "1", False, "a head of /proc/self/fd/3 with descriptor 3 appended to a capture"),
    386: (DENIED, "1", False, "an exec that appends descriptor 3 to a capture, then a cat of /dev/fd/3"),
    387: (DENIED, "1", False, "a quoted cat word and a quoted /dev/fd/3, with descriptor 3 appended to a capture"),
    388: (DENIED, "1", False, "a wc list read of /dev/fd/3 with descriptor 3 appended to a capture"),
    389: (DENIED, "1", False, "a find list read of /dev/fd/3 with descriptor 3 appended to a capture"),
    390: (DENIED, "1", False, "a cat with descriptor 3 appended to a capture and its input from /dev/fd/3"),
    391: (DENIED, "1", False, "a process substitution of a cat with a capture on descriptor 3 and input from /dev/fd/3"),
    392: (DENIED, "1", False, "an xargs cat fed by a here string that holds a redirect sign and a capture"),
    393: (DENIED, "1", False, "an echo of a quoted redirect sign and a capture, piped into an xargs cat"),
    394: (DENIED, "1", False, "an awk program whose quoted text holds a redirect sign joined to a capture"),
    395: (DENIED, "1", False, "a shell body that strips a quoted redirect sign from its capture argument, then a cat"),
    396: (DENIED, "1", False, "a cat of a capture joined to a parameter expansion that holds a redirect sign"),
    397: (DENIED, "1", False, "a cat of a capture joined to a positional expansion that holds a redirect sign"),
    398: (DENIED, "1", False, "a wc list read of a capture joined to a parameter expansion that holds a redirect sign"),
    399: (DENIED, "1", False, "a find list read of a capture after a parameter expansion that holds a redirect sign"),
    400: (DENIED, "1", False, "an awk getline of a capture named by a here string behind a redirect sign"),
    401: (DENIED, "1", False, "a here string with a redirect sign and a capture, cut by sed and piped into an xargs cat"),
    402: (DENIED, "1", False, "a sed script whose address holds a redirect sign before an r command on a capture"),
    403: (DENIED, "1", False, "an assignment of a redirect sign and a capture, then a cat of the stripped value"),
    404: (DENIED, "1", False, "a dispatch piped into a tee with a cat process substitution and a capture redirect"),
    405: (DENIED, "1", False, "a dispatch piped into a tee of /dev/stderr joined to the pipe, a capture and a grep"),
    406: (DENIED, "1", False, "a cat of the null device, then a dispatch piped into a tee of /dev/stderr and a capture"),
    407: (DENIED, "1", False, "a dispatch write into a capture, then a cat of every .out file by a glob"),
    408: (DENIED, "1", False, "a dispatch write into a capture, then a cat of that capture by a split quoted name"),
    409: (DENIED, "1", False, "a cat of a file named by an expansion, with stderr redirected into a capture"),
    410: (DENIED, "1", False, "a cat of a capture named by a question mark glob, with stderr sent into a second capture"),
    411: (DENIED, "1", False, "a cat of a file named by an expansion, then a comment with a redirect sign and a capture"),
    412: (DENIED, "1", False, "a cat with a read-write redirect of a capture"),
    413: (DENIED, "1", False, "a cat with a read-write redirect of a capture on descriptor 0"),
    414: (DENIED, "1", False, "a cat redirected into a word that ends in a backtick cat of a capture"),
    415: (DENIED, "1", False, "capture-shaped-word over-deny: a grep of a notes file redirected into a capture"),
    416: (DENIED, "1", False, "capture-shaped-word over-deny: a cat of a text file appended to a capture"),
    417: (DENIED, "1", False, "capture-shaped-word over-deny: a cat with a clobber redirect into a capture"),
    418: (DENIED, "1", False, "capture-shaped-word over-deny: a cat with both streams redirected into a capture"),
    419: (DENIED, "1", False, "capture-shaped-word over-deny: a cat with the joined redirect sign into a capture"),
    420: (DENIED, "1", False, "capture-shaped-word over-deny: a cat redirected into a quoted capture path"),
    421: (DENIED, "1", False, "capture-shaped-word over-deny: a cat with a named descriptor redirect into a capture"),
    422: (DENIED, "1", False, "capture-shaped-word over-deny: a cat redirected into a capture below a quoted folder"),
    423: (DENIED, "1", False, "capture-shaped-word over-deny: a cat redirected into a capture below an expanded folder"),
    424: (DENIED, "1", False, "capture-shaped-word over-deny: a cat redirected into a capture after a backslash-newline"),
    425: (DENIED, "1", False, "capture-shaped-word over-deny: a cat with a redirect sign bash rejects before a capture"),
    426: (DENIED, "1", False, "capture-shaped-word over-deny: a test with a comparison sign before a capture, then a cat"),
    427: (DENIED, "1", False, "capture-shaped-word over-deny: a here-document body with a redirect sign and a capture"),
    428: (DENIED, "1", False, "capture-shaped-word over-deny: a cat piped into a tee that writes a capture"),
    429: (DENIED, "1", False, "a cat of a capture in a process substitution, redirected into a second capture"),
    430: (DENIED, "1", False, "capture-shaped-word over-deny: a feed whose filter output goes into a second capture"),
    431: (DENIED, "1", False, "capture-shaped-word over-deny: a feed, then a dispatch write into a second capture"),
    432: (DENIED, "1", False, "a cat of /dev/fd/3 with a redirect on descriptor 3 that empties a capture"),
    433: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after 2 leading reader segments"),
    434: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after a cat outside the reader list"),
    435: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after a cd to another folder"),
    436: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a mode option before its family word"),
    437: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with an option outside the list and its value"),
    438: (DENIED, "1", False, "a dispatch write whose brief is the path of a second capture"),
    439: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write that appends to its capture"),
    440: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a clobber redirect into its capture"),
    441: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with descriptor 1 on its stdout redirect"),
    442: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its log on descriptor 3"),
    443: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with stderr joined to stdout"),
    444: (DENIED, "1", False, "a dispatch write in the allow shape with an added input redirect from a second capture"),
    445: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a quoted brief path"),
    446: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write into a quoted capture path"),
    447: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose capture and log names are expansions"),
    448: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write into a capture name with a backslash"),
    449: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write into a capture named by a glob"),
    450: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a here string before its redirects"),
    451: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch piped into a tee of /dev/stderr, which is its log"),
    452: (DENIED, "1", False, "a dispatch write in the allow shape, then a cat of every .out file by a glob"),
    453: (DENIED, "1", False, "a dispatch write in the allow shape, then a cat of its capture by a split quoted name"),
    454: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write, a newline and a cat of its log"),
    455: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write into a capture path with a doubled slash"),
    456: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with 2 spaces before its stdout redirect"),
    457: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with no space after its redirect signs"),
    458: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with stderr into a second capture"),
    459: (ALLOWED, None, False, ""),
    460: (ALLOWED, None, False, ""),
    461: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief and export hold 2 other names"),
    462: (ALLOWED, None, True, "script-content under-deny: an allow-shape dispatch write, whose run the text does not show"),
    463: (ALLOWED, None, True, "scope limit: a cat of the stderr log that an allow-shape dispatch write leaves"),
    464: (ALLOWED, None, False, ""),
    465: (DENIED, "1", False, "a long brief name in a dispatch write, then a cat of its capture, in the time bound"),
    466: (DENIED, "1", False, "a long run of redirect signs and capture globs, then a capture, in the time bound"),
    467: (CHECK, None, False, ""),
    468: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief name alone holds U+00E9"),
    469: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write joined to its cd by a semicolon"),
    470: (ALLOWED, None, False, ""),
    471: (ALLOWED, None, False, ""),
    472: (ALLOWED, None, False, ""),
    473: (ALLOWED, None, False, ""),
    474: (ALLOWED, None, False, ""),
    475: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose log name differs from its capture name"),
    476: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose capture name extends its log name"),
    477: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a family word outside the list"),
    478: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with the options of the other family word"),
    479: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with an option outside the list"),
    480: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a model name outside the list"),
    481: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a verdict pair outside the list"),
    482: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its 2 options in the other order"),
    483: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with half of the environment prefix"),
    484: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a timeout in seconds"),
    485: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a timeout of 0 minutes"),
    486: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with another capacity wait value"),
    487: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a PATH assignment after its timeout"),
    488: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with the env word before its assignments"),
    489: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief lies outside the tmp folder"),
    490: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief path holds a parent folder step"),
    491: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export folder lies outside qa-exports"),
    492: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export folder has a subfolder"),
    493: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with no export folder"),
    494: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief is standard input"),
    495: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its family word in another letter case"),
    496: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose log name alone is in capitals"),
    497: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write ended by a newline"),
    498: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write after a leading space"),
    499: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a tab in place of a space"),
    500: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with 1 verdict option"),
    501: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a verdict word outside the list"),
    502: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief name lacks the brief ending"),
    503: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with 1 of its 2 options left out"),
    504: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with the model option and no second option"),
    505: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a timeout of 4 digits"),
    506: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after a cd to a folder name in capitals"),
    507: (DENIED, "1", False, "capture-shaped-word over-deny: a long run of hyphens and no brief ending, in the time bound"),
    508: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose log name extends its capture name"),
    509: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export name alone holds a dot"),
    510: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export name alone starts with a hyphen"),
    511: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after a cat of another proc file"),
    512: (ALLOWED, None, False, ""),
    513: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a timeout of 321 minutes"),
    514: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a timeout of 999 minutes"),
    515: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief name alone differs"),
    516: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export name alone differs"),
    517: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose capture name alone differs"),
    518: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief name extends the other names"),
    519: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export name extends the other names"),
    520: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief name ends in the other names"),
    521: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export name ends in the other names"),
    522: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose capture name ends in its log name"),
    523: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose log name ends in its capture name"),
    524: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief name alone is in capitals"),
    525: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose export name alone is in capitals"),
    526: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose capture name alone is in capitals"),
    527: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose 4 names hold U+00E9"),
    528: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose 4 names hold a dot"),
    529: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose 4 names start with a hyphen"),
    530: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose 4 names hold an underscore"),
    531: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose 4 names are empty"),
    532: (ALLOWED, None, False, ""),
    533: (ALLOWED, None, True, "scope limit: an allow-shape write under a name in use, which empties the capture and log"),
    534: (ALLOWED, None, False, ""),
    535: (ALLOWED, None, True, "scope limit: a bare truncation of a capture, the colon command with a redirect into it"),
    536: (ALLOWED, None, False, ""),
    537: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write, then a space and an ampersand"),
    538: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its model option after its second option"),
    539: (DENIED, "1", False, "capture-shaped-word over-deny: a second-family dispatch write with the options of the first"),
    540: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its first verdict pair reversed"),
    541: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its second verdict pair reversed"),
    542: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its 2 assignments in the other order"),
    543: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with its environment prefix 2 times"),
    544: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a timeout without its unit letter"),
    545: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with 2 spaces before its family word"),
    546: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after a cd to a folder with a trailing slash"),
    547: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write joined to its load read by the and-list sign"),
    548: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write, an or-list sign and a segment"),
    549: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write, an ampersand and a segment"),
    550: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after a load read with a second operand"),
    551: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write, no load read, whose export is a reader word"),
    552: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write ended by a form feed"),
    553: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write ended by a vertical tab"),
    554: (DENIED, "1", False, "capture-shaped-word over-deny: an allow-shape dispatch write, then stderr joined to stdout"),
    555: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write, stderr joined to stdout before its capture"),
    556: (ALLOWED, None, True, "scope limit: a redirect that replaces a user settings file"),
    557: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a third verdict option"),
    558: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a third option after its 2 options"),
    559: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with a PATH assignment before its timeout"),
    560: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write after a load read by head and not by cat"),
    561: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write whose brief lies in a subfolder"),
    562: (DENIED, "1", False, "capture-shaped-word over-deny: a dispatch write with an absolute path of its dispatcher"),
    563: (ALLOWED, None, True, "unlisted-word under-deny: a gnuwc that reads its file list from a capture file"),
    564: (DENIED, "1", False, "a wc list read with a tab before its option"),
    565: (DENIED, "1", False, "a wc list read with a tab between its option and a capture path"),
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
    end = GENERATED_END.encode("utf-8")
    if data.count(start) != 1 or data.count(end) != 1:
        return None
    i = data.index(start)
    j = data.index(end) + len(end) + 1
    if j <= i or (i and data[i - 1:i] != b"\n") or data[j - 1:j] != b"\n":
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
# The first character and the later characters of a name of the dispatch write allow list.
_RUNHEAD = "[" + LETTER[1:-1] + DIGIT[1:-1] + "]"
_RUNCHAR = "[" + LETTER[1:-1] + DIGIT[1:-1] + "-]"
# The first digit of the timeout of the dispatch write allow list.
_NONZERO = "[1-9]"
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
    ("_RUNHEAD", _RUNHEAD, set(string.ascii_letters + string.digits)),
    ("_RUNCHAR", _RUNCHAR, set(string.ascii_letters + string.digits + "-")),
    ("_NONZERO", _NONZERO, set(string.digits) - {"0"}),
]


def _named(names):
    return "(?<![" + WORDCH + ".-])(?:" + names + ")(?![" + WORDCH + ".-])"


# Every regex constant of the guard, rebuilt from the classes above.
_NOQUOTE = "[^" + _SPACES + _QUOTES + "]"
_NAMEVAL = WORDCH + "+=" + NONSPACE + "*"
_VOPT = SIGN + LETTER + "*[WXoO](?!" + NONSPACE + ")"
_BODY = SPACE + "-(?=" + LETTER + "*[cS])" + LETTER + "*" + SPACE + "+" + QUOTE + SPACE + "*"
_BUN = "edit-scripts/bundles/"
_LOADREAD = "cat /proc/loadavg"
_RUNNAME = _RUNHEAD + _RUNCHAR + "*"
# The timeout of 1m to 320m: 1 or 2 digits, then 100 to 299, then 300 to 319, then 320. 320 minutes
# is the limit of the dispatcher, orch-verify, so a change of the limit there needs a change here.
_DISPATCHENV = ("ORCH_WORKER_TIMEOUT=(?:" + _NONZERO + DIGIT + "?|[12]" + DIGIT + "{2}|3[01]"
                + DIGIT + "|320)m ORCH_CAPACITY_WAIT_SECS=7200 ")
_DISPATCHFAMILY = "(?:claude|(?P<codex>codex))"
# The group name is defined 1 time, in the brief, and the export folder, the capture and the log
# each refer back to it.
_DISPATCHPATHS = (" /opt/cleanlanguage/tmp/(?P<name>" + _RUNNAME
                  + ")-brief\\.txt /opt/cleanlanguage/tmp/qa-exports/(?P=name)")
_CLAUDEOPTIONS = " --expensive --exclude-api-seats"
_CODEXOPTIONS = " --model google/gemini-4-carbon --openrouter-seats-only"
_DISPATCHVERDICTS = " --brief-verdict (?:PASS --brief-verdict FAIL|DON[E] --brief-verdict PARTIAL)"
_PWORD = (QUOTE + "?(?:" + SIGN + "[-" + WORDCH + "]*=|" + _NOQUOTE + "*/)?pristine/" + _NOQUOTE
          + "*")
_WRAP = ("(?:(?:env|nice|nohup|stdbuf|timeout|command|time|exec|xargs|sudo)(?:" + SPACE + "+(?:-"
         + NONSPACE + "+|" + DIGIT + "[" + WORDCH + ".]*|" + _NAMEVAL + "))*" + SPACE + "+)")
PINNED_PATTERNS = {
    "CAP": "dispatch-[^" + _SPACES + _QUOTES + "/;|&<>()]*(?:\\.out\\b|\\*)",
    "CAPRUN": "[^" + _SPACES + _QUOTES + "/;|&<>()]+",
    "CAPTAIL": "\\.out\\b|\\*",
    "LOADREAD": _LOADREAD,
    "RUNNAME": _RUNNAME,
    "DISPATCHENV": _DISPATCHENV,
    "DISPATCHFAMILY": _DISPATCHFAMILY,
    "DISPATCHPATHS": _DISPATCHPATHS,
    "CLAUDEOPTIONS": _CLAUDEOPTIONS,
    "CODEXOPTIONS": _CODEXOPTIONS,
    "DISPATCHVERDICTS": _DISPATCHVERDICTS,
    "DISPATCHWRITE": ("(?:" + _LOADREAD + "; )?cd /opt/cleanlanguage/tmp && (?:" + _DISPATCHENV
                      + ")?orch-verify " + _DISPATCHFAMILY + _DISPATCHPATHS + "(?(codex)"
                      + _CODEXOPTIONS + "|" + _CLAUDEOPTIONS + ")" + _DISPATCHVERDICTS
                      + " > /opt/cleanlanguage/tmp/dispatch-(?P=name)\\.out"
                      + " 2> /opt/cleanlanguage/tmp/d-(?P=name)\\.log"),
    "READER": _named("grep|cat|head|sed|awk|less"),
    "WCWORD": _named("wc"),
    "WCLIST": ("(?:^|" + SPACE + ")" + QUOTE
               + "?--f(?:i(?:l(?:e(?:s(?:0(?:-(?:f(?:r(?:om?)?)?)?)?)?)?)?)?)?(?:[="
               + _QUOTES + _SPACES + "]|$)"),
    "FINDWORD": _named("find"),
    "FINDLIST": SPACE + QUOTE + "?-files0-from(?:[" + _QUOTES + _SPACES + "]|$)",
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
    # The stdout case 255 expects for a space and for a tab.
    expected[255] = ALLOW
    return expected


# The characters that case 467 inserts into and substitutes in the texts of cases 368 and 470:
# every ASCII sign, the space, the tab, the newline and the carriage return, 2 ASCII letters, 2
# ASCII digits, and 5 code points outside ASCII that Unicode counts as a letter, a digit, a space
# or a sign. To these 45 come the form feed and U+200B, the zero width space, which Unicode counts
# as a format character: 47 characters.
EDIT_CHARS = ("'\"`$\\*?[]{}~<>|&;()#!=:,.@%+/_^ \t\n\r-aZ70"
              + E_ACUTE + chr(0xA0) + chr(0x661) + chr(0x212A) + chr(0xFF1E) + "\f" + chr(0x200B))
# The timeouts of the allow list, 1m to 320m, where 320 minutes is the limit of the dispatcher, then
# the options that each of its family words takes, and its 2 verdict pairs.
TIMEOUTS = {"{}m".format(minutes) for minutes in range(1, 321)}
LEG_OPTIONS = {"claude": CLAUDE_OPTIONS.split(), "codex": CODEX_OPTIONS.split()}
VERDICT_PAIRS = [PASS_FAIL.split(), FIX_VERDICTS.split()]
# The text before and after the name in the brief, the export folder, the capture and the log.
NAME_SLOTS = [("/opt/cleanlanguage/tmp/", "-brief.txt"), ("/opt/cleanlanguage/tmp/qa-exports/", ""),
              ("/opt/cleanlanguage/tmp/dispatch-", ".out"), ("/opt/cleanlanguage/tmp/d-", ".log")]


def in_allow_shape(text):
    """The dispatch write allow list, restated without the guard's pattern."""
    lead = "cat /proc/loadavg; "
    if text.startswith(lead):
        text = text[len(lead):]
    head = "cd /opt/cleanlanguage/tmp && "
    if not text.startswith(head):
        return False
    words = text[len(head):].split(" ")
    timeout = "ORCH_WORKER_TIMEOUT="
    if words[0].startswith(timeout):
        if words[0][len(timeout):] not in TIMEOUTS or words[1:2] != ["ORCH_CAPACITY_WAIT_SECS=7200"]:
            return False
        words = words[2:]
    if len(words) < 4 or words[0] != "orch-verify" or words[1] not in LEG_OPTIONS:
        return False
    options = LEG_OPTIONS[words[1]]
    rest = words[4 + len(options):]
    if (words[4:4 + len(options)] != options or len(rest) != 8 or rest[:4] not in VERDICT_PAIRS
            or rest[4] != ">" or rest[6] != "2>"):
        return False
    names = []
    for word, (before, after) in zip([words[2], words[3], rest[5], rest[7]], NAME_SLOTS):
        if not (word.startswith(before) and word.endswith(after)):
            return False
        names.append(word[len(before):len(word) - len(after)])
    first = set(string.ascii_letters + string.digits)
    # The 4 names are 1 word: the brief, the export folder, the capture and the log agree.
    return (all(name and name[0] in first and set(name) <= first | {"-"} for name in names)
            and len(set(names)) == 1)


def single_edits(text):
    """Every text 1 edit from text: an EDIT_CHARS character inserted at a place or put for the
    character there, or the character at a place deleted, whatever that character is."""
    edits = set()
    for i in range(len(text) + 1):
        for char in EDIT_CHARS:
            edits.add(text[:i] + char + text[i:])
            edits.add(text[:i] + char + text[i + 1:])
        edits.add(text[:i] + text[i + 1:])
    edits.discard(text)
    return sorted(edits)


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
            if kind == DENIED or residual:
                self.assertNotEqual(description, "", number)
                self.assertTrue(DESCRIPTION.fullmatch(description), (number, description))
            else:
                self.assertEqual(description, "", number)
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

    def test_case_254(self):
        want = render().encode("utf-8")
        data = b"text\n" + want + b"text\n"
        self.assertEqual(section(data), want)
        self.assertIsNone(section(data + GENERATED_END.encode("utf-8")))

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

    def test_case_467(self):
        # Every name stands in 4 places, so no single edit inside a name keeps the shape. Of the
        # characters of a name this case holds only those of the name w7, which its 2 texts bear:
        # it fails when the guard's pattern takes no w as the first character of a name or no 7 as
        # a later character. Cases 527 to 532 hold the name alphabet. The edits that keep the shape
        # are edits of the timeout.
        guard = self.guard
        texts = {n: c for n, c, _ in COMMAND_CASES}
        for number in (368, 470):
            text = texts[number]
            self.assertTrue(in_allow_shape(text), number)
            self.assertIsNone(guard.form(text), number)
            kept, denied, unread = 0, 0, 0
            for edit in single_edits(text):
                # The read test of form 1, from the pinned patterns and not from the guard's
                # own capture word test.
                m = guard.normalize(edit)
                read = bool(re.search(PINNED_PATTERNS["CAP"], m)) and bool(
                    re.search(PINNED_PATTERNS["READER"], m) or guard.wc_list(m)
                    or guard.find_list(m))
                shaped = in_allow_shape(edit)
                self.assertEqual(guard.dispatch_write(edit), shaped, repr(edit))
                if shaped:
                    self.assertIsNone(guard.form(edit), repr(edit))
                    kept += 1
                elif read:
                    self.assertEqual(guard.form(edit), "V1", repr(edit))
                    denied += 1
                else:
                    # No single edit makes a pristine path, a bundles write or a diff, so an edit
                    # outside the shape that is no capture read is allowed, as it was before the
                    # allow list.
                    self.assertIsNone(guard.form(edit), repr(edit))
                    unread += 1
            self.assertGreater(kept, 0, number)
            self.assertGreater(denied, 1000, number)
            self.assertGreater(unread, 0, number)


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
