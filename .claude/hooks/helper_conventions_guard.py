#!/usr/bin/env python3
r"""Deny Bash commands whose text matches one of 4 helper-convention patterns.

Claude Code runs this script as a PreToolUse hook that .claude/settings.json registers for Bash,
with python3 -I and a 10-second timeout. It reads only the hook payload from stdin, rejects any
command-line argument, opens no file named in any command, and runs nothing. It is a purely
lexical check over the Bash command string: it denies a command whose text matches one of the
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
  verdict: deny, with the cause "guard internal error: <TypeName>";
- a payload that is not a JSON object: deny ("malformed hook payload: not a JSON object");
- a "tool_name" that is missing or not a string: deny ("malformed hook payload: no string
  "tool_name"");
- a tool other than Bash: allow, silently;
- on a Bash call, a "tool_input" that is not an object, or a "tool_input.command" that is not a
  string: deny ("malformed hook payload: no string "command" in "tool_input"");
- otherwise the command text is normalized, split into lexical segments, and matched against
  forms 1 to 4 in that order; the first match decides, so diff -u a b >
  dist/edit-scripts/bundles/x.diff prints the form 3 verdict; no match allows, silently.

A deny prints 1 json.dumps line, {"hookSpecificOutput": {"hookEventName": "PreToolUse",
"permissionDecision": "deny", "permissionDecisionReason": <reason>}, "systemMessage": <banner>},
and exits 0; an allow exits 0 with no output. Every reason and banner is a fixed sentence, so no
command text is echoed into them.

Normalization and the lexical split: each run of / is collapsed to 1 and each /./ to /, then the
text is split with SPLIT between ||, &&, ;, newline, (, a backquote, $(, an & that is not part of
&> or >&, and a | that is not the | of >|. Quotes are not honoured, by design.

The patterns, exactly as the code below holds them:

- form 1: the text holds a CAP word and a READER word, unless the whole text is the exact feed:
  FEED matches it, its feed word starts with /opt/cleanlanguage/tmp/, the feed word's basename
  fullmatches CAP, and the rest after the | holds no CAP word;
- form 2: INTERP + OPTS + whitespace + PWORD anywhere in the text; or a segment whose command
  word, after NAME=VALUE words, matches PWORD; or BODY, an optional ./, then PWORD in a segment;
- form 3: a > or >> (>| included) followed by a word holding BUN, anywhere in the text; or a
  segment holding the word tee and BUN; or a segment holding the word sed or perl, BUN, and an
  option word matching \s(?:-[A-Za-z]*i\S*|--in-place\S*)(?:\s|$); or a text holding an INTERP
  or awk word, BUN, and a WRITE token;
- form 4: in a segment, DIFFSTART matches and DIFFEXEMPT does not match from the start of that
  match (the segment start, or the option word before the quote) to the end of the segment.

dist/ is untracked (.gitignore ignores it), so dist/edit-scripts/bundles/ exists only in a working
checkout; the guard matches the path textually whether or not it exists.

Accepted gaps: the guard is a purely lexical check over the Bash command string, in sessions that
load this checkout's .claude/settings.json; it reads no file, reads no payload member besides
tool_name and tool_input.command, and runs nothing; it denies a command whose text matches one of
the stated patterns and passes every other text silently, whatever bash would do with it.
Over-denies it accepts, stated by class, each class pinned by a test case; the examples in each
class illustrate it and do not exhaust it: the capture-shaped-word over-deny, a capture-shaped word
(text holding dispatch-, then characters other than space, quote, /, ;, |, &, <, >, and parentheses,
then .out at a word boundary or *) and a reader word in one text, outside the exact feed, for
example a find piped to grep -c that names dispatch-*, grep -c dispatch-x.out on another file,
command -v cat on a capture, or a message or here-document body that names both (cases 23, 85, 86,
and 127; the feed exemption is the exact unquoted text tail -n +2 <W> | <rest>, so a double-quoted
feed path also denies). The unrun-pristine-word over-deny, an interpreter word, its option words,
then a pristine word that is not run, for example sh -n pristine/run.sh (case 87). The bundles-text
over-deny, a bundles path after > anywhere in the text, quoted strings included, and a write token
with an interpreter word anywhere, for example echo 'see > dist/edit-scripts/bundles/x' | wc -c, or
grep -n write_text on a bundles file beside python3 -V, and a segment holding the word sed or perl
anywhere, a search operand included, the bundles sequence, and a single-dash option word whose
letters reach an i (such as -ri or -Mstrict), or --in-place, with no in-place edit, for example perl
-Mstrict -ne 'print if /x/' dist/edit-scripts/bundles/x.md or grep -ri perl
dist/edit-scripts/bundles/ (cases 90, 91, 142, and 143). The console-diff over-deny, diff at a
segment start whose segment holds no stdout redirect to a file outside /dev and /proc and no brief,
help, or version option, for example diff -u a b | wc -l or diff a b > /dev/null, and a quoted
string that begins with the word diff and a space, right after an option word holding c or S, for
example grep -c "diff a" x (cases 88, 114, and 139). Each deny text names the sanctioned spelling
(feed from tail -n +2, copy out of pristine, the Write tool, redirect diff output to a file), so a
routine caught by any of these 4 over-denies has a 1-step legitimate rewrite. Under-denies it
accepts, stated by category, each category pinned by a case; the examples in each category
illustrate it and do not exhaust it: the expansion under-deny, an expansion that supplies the
guarded literal itself, so that the text never holds it, an alias, shell function, eval, encoding
such as base64, or a program that composes the path through its own file API included (grep x
"$CAP", case 92; P=pristine/a.py; python3 $P, a variable set in an earlier segment and used later,
case 93). The name-or-position under-deny, a name or position outside the patterns: a capture
renamed without .out (case 94), a relative path after cd (cases 140 and 141), .., a symbolic or hard
link, or a pristine script fed by a < redirect, which no form 2 branch reads. The unlisted-word
under-deny, a word outside the word lists: readers other than the 6 (tail -n +1 and bare tail on a
capture, cases 128 and 129, unless tail is added, the tail-reader parameter), python3 -m (case 95),
the dot builtin, cp and mv into the bundles folder (case 96, the copy-into-bundles default), the
write indicators .writelines(, os.replace(, os.rename(, os.symlink(, and os.link(, which the form 3
write tokens do not match, and a diff behind a brace group or a wrapper word outside form 4's
wrapper list, which hides the diff from the segment start. The option-spelling under-deny, an option
spelling the patterns do not list: timeout --signal KILL 5 diff -u a b (case 97), diff --brx a b
(case 98, the --br prefix exemption), and an exempting token that form 4 lets in through one of 4
mechanisms, each shown by examples that do not exhaust it: the match scope, since the exemption is
searched from the match's start, never from the diff word, so a listed wrapper's own -v before the
diff word exempts (timeout -v 5 diff -u a b, case 144; env -v diff -u a b, case 145); the
single-character lookbehind, which bars only 2 to 9, & and > before a >, so a > that redirects no
stdout yet follows another character exempts, for example a > after a file descriptor whose last
digit is 0 or 1 (diff -u a b 0> /opt/cleanlanguage/tmp/x, case 147; diff -u a b 10>
/opt/cleanlanguage/tmp/x, case 148; 11> and 21> alike), the read-write <> (diff -u a b <> x, case
150), a named descriptor {fd}> (diff -u a b {fd}> x, case 151), or a backslash-escaped > (diff -u
--label=x\>y a b, case 152); the lexical split, which can cut a redirect's target away so that the >
stands at its segment end, where the /dev and /proc lookahead sees no target, for example a process
substitution (diff -u a b > >(cat), case 149), a $( substitution, or a backquote; and a quoted
operand, which the lexical scan does not honour, so a > inside it (diff -u 'a>b' c, case 146) or an
exempting option word inside it (diff -u "x -q y" b, case 153) exempts. The non-Bash-tool
under-deny, tools that are not Bash (the Read, Grep, and Glob tools can read a capture without a
Bash command; case 135), a script written now and run later, and an awk -f or other on-disk program
whose guarded writes are never named in the command text. Scope limits, not pattern gaps: a diff
redirected to a file and then printed by a second command (diff -u a b > x.diff; cat x.diff) passes
form 4 and lands the diff in the tool result; dist/ is untracked (.gitignore ignores it), so the
folder exists only in a working checkout and the guard matches its path textually; the guard covers
only Bash calls in sessions that load this checkout's .claude/settings.json, not other checkouts,
other repositories, or non-Claude worker families; whether it covers an in-session helper rests on
the assumption that the helper's Bash calls run this checkout's PreToolUse hooks, confirmed or
refuted by the recorded helper observation in the change's verification notes; a session that can
edit the guard or .claude/settings.json can disarm it, and the edit shows in review only once
committed; an untracked settings file such as .claude/settings.local.json, which .gitignore ignores,
or a user settings file outside the checkout, never shows in review, and nothing in this repository
tests whether such a file can disable or override this hook; and before main() runs, if python3 -I
cannot open the script it exits 2, which blocks every Bash call, while a start failure or a failure
while writing the verdict that ends with a status other than 0 or 2 is a non-blocking error that
lets the command through.

Tests: tools/test-helper-conventions-guard.py, run by tools/run_all_checks.sh and the
orchestration-registry workflow.
"""
import json
import re
import sys

CAP = r"dispatch-[^\s'\"/;|&<>()]*(?:\.out\b|\*)"
READER = r"(?<![\w.-])(?:grep|cat|head|sed|awk|less)(?![\w.-])"
FEED = re.compile(r"^\s*tail -n \+2 (\S+) \| (.*)$", re.S)
INTERP = r"(?<![\w.-])(?:python[0-9.]*|bash|sh|dash|zsh|ksh|perl|ruby|node|source)(?![\w.-])"
OPTS = r"(?:\s+(?:[-+][A-Za-z]*[WXoO]\s+\S+|[-+]\S+))*"
PWORD = r"['\"]?[^\s'\"]*(?<![\w.-])pristine/[^\s'\"]*"
BODY = r"\s-[A-Za-z]*[cS][A-Za-z]*\s+['\"]\s*"
BUN = r"edit-scripts/bundles/"
WRITE = r"(?:write_text|write_bytes|(?<![\w.])open\s*\(|\.write\s*\(|shutil\.|copyfile|printf?\s*>)"
WRAP = r"(?:(?:env|nice|nohup|stdbuf|timeout|command|time|exec|xargs|sudo)(?:\s+(?:-\S+|[0-9][\w.]*|\w+=\S*))*\s+)"
DIFFSTART = re.compile(
    r"(?:^|" + BODY + r")\s*(?:\w+=\S*\s+)*" + WRAP + r"*(?:\S*/)?diff(?:\s|$)")
DIFFEXEMPT = re.compile(
    r"(?:\s-[A-Za-z]*q[A-Za-z]*(?:\s|$)|\s--br\w*|\s--help|\s--version|\s-v(?:\s|$)"
    r"|(?:(?<![2-9&>])>{1,2}|&>{1,2})(?!&)"
    r"(?![\s'\"|>]*/(?:dev|proc)(?:/|['\"\s]|$)))")
SPLIT = r"\|\||&&|(?<![>&])&(?![>&])|(?<!>)\||[;\n(`]|\$\("

V1_REASON = (
    "Helper convention BLOCKED (dispatch capture read): this command's text holds a "
    "capture-shaped word (dispatch-, then characters other than space, quote, /, ;, |, &, <, >, "
    "and parentheses, then .out at a word boundary or *) together with a reader word (grep, cat, "
    "head, sed, awk, or less), and this project's convention withholds a capture's line 1 from "
    "direct reads. Allowed alternative: feed the capture from tail -n +2, for example: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN.")
V1_BANNER = (
    "Repository guard: denied a command whose text holds a capture-shaped word together with a "
    "reader word (grep, cat, head, sed, awk, or less); feed the capture from tail -n +2.")
V2_REASON = (
    "Helper convention BLOCKED (pristine execution): this command's text names a path under a "
    "folder named pristine after an interpreter or shell word and its option words, as a lexical "
    "segment's command word, or right after a quote that follows an option word holding c or S, "
    "and this project's convention never executes a pristine copy in place. Allowed alternative: "
    "copy the script out of pristine before you run it.")
V2_BANNER = (
    "Repository guard: denied a command whose text holds a pristine/ path after an interpreter or "
    "shell word, as a command word, or right after a quote; copy the script out of pristine before "
    "you run it.")
V3_REASON = (
    "Helper convention BLOCKED (bundles Bash write): this command's text holds the sequence "
    "edit-scripts/bundles/ in a word after a > character, in a lexical segment beside the word "
    "tee, in a segment beside sed or perl and an option word holding i or opening with "
    "--in-place, or anywhere in a text that also holds an interpreter or awk word and a write "
    "token, quoted strings included, and this project's convention authors bundle files only with "
    "the Write tool. Allowed alternative: write the file with the Write tool, or update an "
    "existing file with the Edit tool.")
V3_BANNER = (
    "Repository guard: denied a command whose text holds edit-scripts/bundles/ after a > "
    "character, beside tee, beside sed or perl and an option word holding i, or with an "
    "interpreter or awk word and a write token; write the file with the Write tool.")
V4_REASON = (
    "Helper convention BLOCKED (console diff): this command's text holds the word diff, or a word "
    "ending in /diff, at a lexical segment's start or right after a quote that follows an option "
    "word holding c or S, in either place after any assignment words and listed wrapper words "
    "with their option and number words, and from that diff word to the end of its segment holds "
    "no stdout redirect (>, >>, >|, 1>, &>, or &>>) except one whose target, past any spaces, "
    "quotes, or | characters, starts with /dev or /proc, no single-dash option word of letters "
    "holding q, no word opening with --br, and no --help, --version, or -v, and this project's "
    "convention sends every diff to a file; the vendored cnsdif guard covers only git producers. "
    "Allowed alternative: redirect the diff to a file, for example: diff -u FILE_A FILE_B > "
    "PATH.diff, or use diff -q for a brief status.")
V4_BANNER = (
    "Repository guard: denied a command whose text holds a diff word at a segment start or right "
    "after a quote, after any wrapper or assignment words and their option and number words, with "
    "no exempting stdout redirect or option word after it in its segment; redirect the diff "
    "output to a file.")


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
    """Collapse each run of / and each /./ in the command text."""
    m = re.sub(r"/+", "/", command)
    while "/./" in m:
        m = m.replace("/./", "/")
    return m


def segments(m):
    """The lexical segments of the normalized text; quotes are not honoured, by design."""
    return re.split(SPLIT, m)


def form(command):
    """The VERDICTS key of the first form whose pattern the command text matches, or None."""
    m = normalize(command)
    # Form 1: a capture-shaped word and a reader word, outside the exact feed.
    if re.search(CAP, m) and re.search(READER, m):
        f = FEED.match(m)
        if not (f and f.group(1).startswith("/opt/cleanlanguage/tmp/")
                and re.fullmatch(CAP, f.group(1).split("/")[-1])
                and not re.search(CAP, f.group(2))):
            return "V1"
    # Form 2: a pristine word after an interpreter, as a command word, or after a body quote.
    if re.search(INTERP + OPTS + r"\s+" + PWORD, m):
        return "V2"
    for s in segments(m):
        if (re.match(r"\s*(?:\w+=\S*\s+)*(?!\w+=)" + PWORD, s)
                or re.search(BODY + r"(?:\./)?" + PWORD, s)):
            return "V2"
    # Form 3: the bundles sequence after >, beside tee, beside sed or perl with an i option, or
    # with an interpreter or awk word and a write token.
    if re.search(r">{1,2}\|?\s*['\"]?[^\s'\"]*" + BUN, m):
        return "V3"
    for s in segments(m):
        if re.search(r"(?<![\w.-])tee(?![\w.-])", s) and BUN in s:
            return "V3"
        if (re.search(r"(?<![\w.-])(?:sed|perl)(?![\w.-])", s) and BUN in s
                and re.search(r"\s(?:-[A-Za-z]*i\S*|--in-place\S*)(?:\s|$)", s)):
            return "V3"
    if ((re.search(INTERP, m) or re.search(r"(?<![\w.-])awk(?![\w.-])", m))
            and BUN in m and re.search(WRITE, m)):
        return "V3"
    # Form 4: a diff word at a segment start, or after a body quote, with no exemption.
    for s in segments(m):
        d = DIFFSTART.search(s)
        if d and not DIFFEXEMPT.search(s[d.start():]):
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
    found = form(command)
    return VERDICTS[found] if found else None


def main(argv):
    try:
        if argv:
            raise ValueError("unknown argument {!r}".format(argv[0]))
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        verdict = decide(payload)
    except Exception as exc:  # fail closed: any error before the verdict denies the call
        verdict = deny_cause("guard internal error: {}".format(type(exc).__name__))
    if verdict is not None:
        sys.stdout.write(json.dumps(verdict) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
