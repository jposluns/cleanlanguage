#!/usr/bin/env python3
r"""Deny Bash commands whose text matches 1 of 4 helper-convention patterns.

Claude Code runs this script as a PreToolUse hook that .claude/settings.json registers for Bash,
with python3 -I and a 10-second timeout. It reads only the hook payload from stdin, rejects any
command-line argument, opens no file named in any command, and runs nothing. It is a purely
lexical check over the Bash command string: it denies a command whose text matches 1 of the
patterns below, whatever bash would do with it. A Bash command gets 1 of 2 verdicts, a deny or
a silent allow. The design states no shell model: no option table, no option parse, no operand
role, no rescan of a body, and no wrapper strip.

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
  -Infinity is not JSON, so a payload that holds one denies;
- a payload that is not a JSON object: deny ("malformed hook payload: not a JSON object");
- a "tool_name" that is missing or not a string: deny ("malformed hook payload: no string
  "tool_name"");
- a tool other than Bash: allow, silently;
- on a Bash call, a "tool_input" that is not an object, or a "tool_input.command" that is not a
  string: deny ("malformed hook payload: no string "command" in "tool_input"");
- on a Bash call, a command text longer than MAX_COMMAND, 1,000,000 characters: deny ("command
  text longer than 1000000 characters"), before any pattern is read;
- otherwise the command text is normalized, split into lexical segments, and matched against
  forms 1 to 4 in that order; the first match decides; no match allows, silently.

A deny prints 1 json.dumps line, {"hookSpecificOutput": {"hookEventName": "PreToolUse",
"permissionDecision": "deny", "permissionDecisionReason": <reason>}, "systemMessage": <banner>},
and exits 0; an allow exits 0 with no output. Every reason and banner is a fixed sentence, so no
command text is echoed into them.

Normalization and the lexical split: each run of / is collapsed to 1, then each / followed by 1 or
more ./ is collapsed to / (so /././ becomes /), each step in 1 regex pass; then the text is split
at each SPLIT match. Quotes are not honoured, by design: a SPLIT match inside a quoted string or a
here-document cuts the text there too, and no backslash or quote is removed from a word.

Terms:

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
  or 1 of ;, &, |, <, >, (, ), `, and $, the class [^ \t\n;&|<>()`$'\"\\];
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
- SPLIT: the pattern of the lexical split, as the code below holds it;
- SLASHES: a run of /; DOTSLASHES: a / and 1 or more ./; the 2 normalization steps;
- HEADPWORD: any whitespace, any NAME=VALUE-shaped words, each followed by whitespace, then,
  where no NAME=VALUE-shaped word starts, PWORD; BODYPWORD: BODY, an optional ./, then PWORD;
- TEE: the named word tee; SEDPERL: the named words sed and perl; AWK: the named word awk;
- SPACECHAR: a whitespace character; QUOTECHAR: a quote; NOREDIR: 1 of 2 to 9, &, and >, the
  characters that bar a > directly after them from starting a redirect in redirect_exempts();
  GTCHAR: a >, AMPCHAR: an &, and PIPECHAR: a |, the other characters that redirect_exempts()
  and bundles_redirect() test for.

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

Running time: the guard has no timer of its own; the MAX_COMMAND deny above bounds the length of
the text.

Accepted gaps of the lexical check, stated by mechanism. The check is lexical and does not honour
quotes, so its verdict follows the text, not what bash runs. Over-denies it accepts: the check
denies wherever a form matches, whether or not bash runs the guarded action there: the
capture-shaped-word over-deny, a CAP match and a READER match in a text that is no exact feed; the
unrun-pristine-word over-deny, a PWORD match in a position that a form 2 branch reads; the
bundles-text over-deny, a form 3 match where bash writes no bundle file; the console-diff
over-deny, a form 4 match where bash runs no diff, or runs one whose output does not reach the
console; the textual-path over-deny, a path read as text, with no .. resolved and no link followed,
where a .. or a link leads out of the folder the text names; and the option-shaped-word over-deny,
a PWORD match through its option-shaped-name branch on a word that bash or the interpreter takes as
a path with no component named pristine. Under-denies it accepts: a guarded action is allowed
whenever its command text matches no form and neither a malformed payload nor the length bound
denies the call; the categories include these: the expansion under-deny, a guarded literal that
bash or a program produces only when the command runs, so that the text does not hold the literal
where a pattern reads it, and a guarded word that bash forms by quote removal; the name-or-position
under-deny, a guarded file named by another name or path, or a guarded word in a position that no
pattern reads; the unlisted-word under-deny, a reader, interpreter, wrapper, writing command, or
write token outside the word lists of the patterns; the option-spelling under-deny, an option or
redirect spelling that no pattern reads, or a text that the form 4 exemption accepts, while the
diff output still reaches the console; and the non-Bash-tool under-deny, a guarded action through a
tool other than Bash, or through a script or on-disk program whose guarded action the command text
does not name. Scope limits, not pattern gaps, none of them tested by the case table: a diff
redirected to a file and then printed by a second command (diff -u a b > x.diff; cat x.diff) passes
form 4 and lands the diff in the tool result; the guard covers only Bash calls in sessions that
load this checkout's .claude/settings.json, not other checkouts, other repositories, or non-Claude
worker families; whether it covers an in-session helper rests on the assumption, which nothing in
this repository tests, that the helper's Bash calls run this checkout's PreToolUse hooks; a session
that can edit the guard or .claude/settings.json can disarm it, and the edit shows in review only
once committed; an untracked settings file such as .claude/settings.local.json, which .gitignore
ignores, or a user settings file outside the checkout, never shows in review, and nothing in this
repository tests whether such a file can disable or override this hook; before main() runs, if
python3 -I cannot open the script it exits 2, which blocks every Bash call, while a start failure
or a failure while writing the verdict that ends with a status other than 0 or 2 is a non-blocking
error that lets the command through; and the tests do not show what Claude Code does with the call
when the hook passes its 10-second timeout: if Claude Code treats a timeout like a non-blocking
error, the command runs, so a timeout is a possible fail-open path,
which the length bound does not rule out.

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
