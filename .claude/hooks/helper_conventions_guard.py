#!/usr/bin/env python3
r"""A Bash guard for 4 helper conventions: dispatch capture read, pristine execution, bundles Bash
write and console diff.

The check is best-effort and lexical, so it over-denies and under-denies.

The case labels of tools/test-helper-conventions-guard.py are the authority for what the guard
denies and allows; the generated section below is rendered from them.

Residual classes, with the categories left open: the under-deny classes include the expansion,
name-or-position, unlisted-word, option-spelling, script-content and non-Bash-tool under-denies; the
over-deny classes include the capture-shaped-word, unrun-pristine-word, bundles-text, console-diff,
textual-path and option-shaped-word over-denies; the scope-limit classes include a diff shown by a
later command, sessions, checkouts and worker families outside this registration, in-session
helpers, edits of the guard or its registration, untracked or user settings files, hook start, exit
and output failures, and the hook timeout.

dist/ is ignored by .gitignore, so the bundles folder exists only in a working checkout, and the
guard matches its path as text.

The suite runs in tools/run_all_checks.sh and the orchestration-registry workflow.

<!-- generated from the case labels of tools/test-helper-conventions-guard.py: start -->

Denied cases, by form (case number: description):

Form 1, dispatch capture read:

- 4: a grep of a capture file
- 5: a grep with a quoted pattern of a second capture file
- 6: a shell body with clustered options reads a capture file with head
- 7: a shell body after separate option words reads a capture file with head
- 8: a shell body with clustered options greps a capture file
- 18: a grep of a capture file behind the stdbuf wrapper
- 19: a grep of a capture file behind nice with an attached number
- 20: a grep of a capture file behind nice with a dash number
- 21: a quoted env body reads a capture file with cat
- 22: a cat of a capture file behind env with a bare dash
- 23: a cat word and a capture file behind command with an option
- 24: a head of a capture file with a line count
- 25: a grep reads its patterns from a capture file
- 26: a grep with a capture file before its other operands
- 27: a cat of a capture file with an unknown option
- 28: a grep of a capture file with an abbreviated long option
- 29: a grep with an expanded pattern of a capture file
- 30: a head with an expanded count of a capture file
- 31: a cat of a capture file inside a process substitution
- 32: a cat of a capture path with a doubled slash and a dot segment
- 33: a grep of a capture file whose name holds an expansion
- 34: a cat of capture files named by a glob
- 50: capture-shaped-word over-deny: a feed from a capture path with an expansion
- 85: capture-shaped-word over-deny: a find for capture names piped into a count
- 86: capture-shaped-word over-deny: a count of a capture file name in notes
- 122: a grep of a capture file that does not exist
- 127: capture-shaped-word over-deny: a capture read in a here-document body
- 228: a cat of a capture file through an input redirect, piped into grep
- 229: a feed joined by a separator to a cat of a capture file
- 230: a feed from a capture path that holds a quote

Form 2, pristine execution:

- 1: an interpreter with option words runs a script on a pristine path
- 9: a shell body with clustered options runs a pristine script
- 10: a login shell body runs a pristine script with an interpreter
- 11: a zsh body with clustered options runs a pristine script
- 35: an interpreter with a clustered value option and its value runs a pristine script
- 36: an interpreter with a value option and its value runs a pristine script
- 37: a shell with a plus option word runs a pristine script
- 38: a shell with a plus option and its value runs a pristine script
- 39: an interpreter runs a pristine path whose file name is an expansion
- 40: a pristine script by a relative path as the command word
- 87: unrun-pristine-word over-deny: a shell syntax check of a pristine script
- 123: an interpreter runs a pristine script that does not exist
- 130: a shell with a plus option word with an expansion runs a pristine script
- 154: unrun-pristine-word over-deny: an interpreter body copies a pristine file out
- 155: unrun-pristine-word over-deny: a grep pattern with a separator and a pristine path
- 156: unrun-pristine-word over-deny: an echo of a parenthesized pristine path
- 157: unrun-pristine-word over-deny: a count grep for a quoted pristine path
- 162: an interpreter loads a pristine module through a long option value
- 163: an interpreter runs a script in a pristine folder below another folder
- 169: an interpreter with a value option directly before a pristine script
- 170: an interpreter with 2 value options before a pristine script
- 179: an interpreter runs a script in a pristine folder below an assignment-shaped folder
- 182: unrun-pristine-word over-deny: a pristine script in a branch that does not run
- 183: unrun-pristine-word over-deny: a pristine script in a function body
- 184: unrun-pristine-word over-deny: a pristine path in an array assignment
- 185: unrun-pristine-word over-deny: a pristine word in an arithmetic expansion
- 186: unrun-pristine-word over-deny: a pristine script in a comment
- 187: unrun-pristine-word over-deny: a pristine script after a non-assignment
- 188: textual-path over-deny: a path that leaves pristine by a parent step
- 190: option-shaped-word over-deny: a plus-signed assignment-shaped path
- 191: option-shaped-word over-deny: a dash-signed assignment-shaped command word
- 192: option-shaped-word over-deny: an option-shaped name with U+00BC
- 193: unrun-pristine-word over-deny: a quoted pristine path after a space
- 194: unrun-pristine-word over-deny: a quoted pristine path after a dot slash
- 200: option-shaped-word over-deny: a shell body with a dot slash option path

Form 3, bundles Bash write:

- 3: an interpreter body writes a bundles file with a write token
- 14: a shell body redirects output into the bundles folder
- 15: an interpreter with a clustered body option writes a bundles file
- 16: a perl body opens a bundles file for writing
- 17: an awk program prints into a bundles file
- 46: a redirect into a bundles file whose name holds an expansion
- 47: a tee that appends to a bundles file
- 48: an in-place sed edit of a bundles file
- 90: bundles-text over-deny: a grep of a bundles file for a write token
- 91: bundles-text over-deny: a quoted redirect into a bundles path in an echo
- 117: a diff redirected into a bundles file
- 124: a redirect into a bundles file that does not exist
- 142: bundles-text over-deny: a perl read of a bundles file, an option with i
- 143: bundles-text over-deny: a case-blind grep of the bundles folder for perl
- 164: bundles-text over-deny: a grep of a bundles file for the word tee
- 165: bundles-text over-deny: an echo of awk, a write token and a bundles path
- 201: a redirect into a bundles path with a doubled slash
- 226: a redirect and a tab before a bundles path
- 241: an in-place perl edit with U+00E9 after its i on a bundles file
- 242: a redirect inside a word before a bundles path
- 243: a clobber redirect with a space before a bundles path

Form 4, console diff:

- 2: a unified diff of 2 files with no redirect
- 12: a shell body with clustered options runs a console diff
- 13: a login shell body runs a console diff
- 41: a console diff of 2 process substitutions
- 42: a console diff of a pristine file and a work file named by expansions
- 43: a console diff of 2 files named by expansions
- 44: a diff piped into a pager
- 45: a diff behind the timeout wrapper with a duration
- 88: console-diff over-deny: a diff piped into a line count
- 89: a diff that an exemption allows, then a console diff in a later segment
- 103: a diff with stderr joined to stdout
- 104: a diff with only stderr redirected to a file
- 105: a diff in the background
- 106: a diff redirected to standard output in the dev folder
- 107: a diff redirected with no space to standard output in the dev folder
- 108: a diff redirected to a quoted standard output path
- 109: a diff redirected with the clobber redirect to standard output
- 110: a diff appended to standard output
- 111: a diff redirected through descriptor 1 to the terminal
- 112: a diff redirected with the both-streams redirect to stderr
- 113: a diff appended with the both-streams append to stderr
- 114: console-diff over-deny: a diff redirected to the null device
- 115: a diff redirected to its own standard output in the proc folder
- 119: a standalone diff of 2 files in a folder
- 120: a standalone diff of a glob of files and a file
- 125: a console diff of the null device with itself
- 139: console-diff over-deny: a quoted diff phrase in a count grep
- 171: a long run of value options, then a console diff, in the time bound
- 172: a diff with a long unknown brief-shaped option, in the time bound
- 175: a diff with a long run of redirect signs, in the time bound
- 176: console-diff over-deny: a grep pattern with a separator and a diff phrase
- 181: console-diff over-deny: a diff with a descriptor duplication to a file
- 189: textual-path over-deny: a diff to a dev path that leaves dev by a parent step
- 196: console-diff over-deny: a quoted diff phrase after spaces in a count grep
- 197: console-diff over-deny: a diff behind env in a branch that does not run
- 198: console-diff over-deny: a diff to the null device by a doubled slash
- 199: console-diff over-deny: a diff to the null device by a dot segment
- 213: a diff with U+00E9 before the brief option letter
- 214: a diff with U+00E9 after the brief option letter
- 225: a diff after an assignment whose name holds U+00E9
- 232: a diff with U+00A0 before a brief option
- 233: a diff with U+3000 before a brief option
- 234: a diff with U+000B before a brief option
- 235: a diff with a brief option after each Unicode space but a space, tab or newline

Payload and length-bound denies:

- 131: a payload that is not JSON
- 132: a payload that is a JSON array
- 133: a payload whose tool name is a number
- 134: a Bash payload with no command
- 236: a Bash payload that holds a bare NaN
- 237: a Bash payload that holds a bare Infinity
- 238: a Bash payload that holds a bare negative Infinity
- 245: a command text 1 character over the length bound

Known residuals, the cases labelled KNOWN_RESIDUAL (case number: description):

- 92: expansion under-deny: a grep of a capture file named only by an expansion
- 93: expansion under-deny: an interpreter runs a pristine script by an expansion
- 94: name-or-position under-deny: a cat of a capture file by a name after cd
- 95: name-or-position under-deny: an interpreter runs a pristine module
- 96: unlisted-word under-deny: a copy into the bundles folder
- 97: option-spelling under-deny: a diff behind timeout with a valued option
- 128: unlisted-word under-deny: a tail of a capture file from its first line
- 129: unlisted-word under-deny: a tail of a capture file
- 135: non-Bash-tool under-deny: a Read call on a capture file
- 140: name-or-position under-deny: a script by a relative name after cd
- 141: name-or-position under-deny: a bundles write by a relative path after cd
- 144: option-spelling under-deny: a diff behind timeout with its verbose option
- 145: option-spelling under-deny: a diff behind env with its verbose option
- 146: option-spelling under-deny: a diff with a redirect sign in a quoted operand
- 147: option-spelling under-deny: a diff with descriptor 0 redirected to a file
- 148: option-spelling under-deny: a diff with descriptor 10 redirected to a file
- 149: option-spelling under-deny: a diff redirected into a process substitution
- 150: option-spelling under-deny: a diff with a read-write redirect
- 151: option-spelling under-deny: a diff with a named descriptor redirect
- 152: option-spelling under-deny: a diff with an escaped redirect sign
- 153: option-spelling under-deny: a diff with a brief option in a quoted operand
- 166: expansion under-deny: a diff whose command word is escaped
- 167: expansion under-deny: a diff whose command word is quoted
- 168: expansion under-deny: a grep of a capture file with a quoted name part
- 239: option-spelling under-deny: a diff to a file, then stdout joined to stderr
- 240: name-or-position under-deny: a diff word joined to an input redirect
- 246: scope limit: a diff saved to a file, then printed by a second command
- 247: scope limit: an in-place sed edit of the guard file
- 248: scope limit: a redirect that replaces the settings file
- 249: unlisted-word under-deny: an unlisted interpreter runs a pristine script
- 250: unlisted-word under-deny: a diff behind an unlisted wrapper
- 251: unlisted-word under-deny: an interpreter renames a file into bundles
- 252: script-content under-deny: a shell runs a work script whose actions the text does not show
- 253: scope limit: a redirect that replaces an untracked settings file

<!-- generated from the case labels: end -->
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
    "follows a /, or follows an option-shaped name, "
    "a branch that also matches a word holding no component named pristine; that word stands "
    "after an interpreter or shell word, any option words, and any value a value option word "
    "takes, first in a lexical segment after any "
    "NAME=VALUE-shaped words, or after a match of the guard's BODY pattern "
    "and an optional ./, and this project's convention never executes a pristine "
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
    "in-place option word, or anywhere in a text that "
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
    "for a brief status.")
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
    1 pass of RUN.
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
    except Exception as exc:  # fail closed: an Exception raised in this try block denies the call
        verdict = deny_cause("guard internal error: {}".format(type(exc).__name__))
    if verdict is not None:
        sys.stdout.write(json.dumps(verdict) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
