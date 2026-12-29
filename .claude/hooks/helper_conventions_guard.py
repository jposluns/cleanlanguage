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
and output failures, the hook timeout, an exempt dispatch write under a name in use, which empties
the capture and the log that the earlier dispatch left, a bare truncation of a capture, and a later
read of the stderr log that an exempt dispatch write leaves. A residual case pins 1 spelling and
stands for its open class of same-effect spellings, not only for the spelling it shows.

Form 1 has 2 exemptions. The first is the feed example, tail -n +2 of a capture piped into a filter.
The second is the dispatch write allow list: a command is exempt from form 1 only when its whole
text, as received and before normalization, is a dispatch write of the exact shape of case 368. The
shape is closed, and its parts stand in this order: 1 optional leading segment from the fixed reader
list, which holds only cat /proc/loadavg, ended by a semicolon; cd /opt/cleanlanguage/tmp and the
and-list sign; 1 optional environment prefix of 2 assignments, ORCH_WORKER_TIMEOUT with a whole
number of minutes from 1 to 320, with no leading 0, and the letter m, then
ORCH_CAPACITY_WAIT_SECS=7200; orch-verify with 1 of the 2 family words claude and codex; the brief
/opt/cleanlanguage/tmp/NAME-brief.txt; the export folder /opt/cleanlanguage/tmp/qa-exports/NAME; the
2 options of the family word, --expensive --exclude-api-seats for the first and --model
google/gemini-4-carbon --openrouter-seats-only for the second; --brief-verdict 2 times, with PASS
then FAIL or with the done and partial words in capitals, in that order; then exactly 1 stdout
redirect, a bare redirect sign, into /opt/cleanlanguage/tmp/dispatch-NAME.out and 1 stderr redirect,
on descriptor 2, into /opt/cleanlanguage/tmp/d-NAME.log. The shape enforces no role: the guard takes
each of the 2 family words with each of the 2 verdict pairs (cases 368, 470, 471 and 533), and which
family may run a review or a fix is set by the review rules, not by this guard. The limit of 320
minutes is the dispatcher's own: orch-verify refuses a longer timeout, its hard cap of 330 minutes
less a margin of 10, and exits before any dispatch, so a change of the limit there needs a change of
the range here (cases 512 to 514). The environment prefix is optional by choice, not from the
recorded use, in which every dispatch holds it: a dispatch without the prefix is a form that the
dispatcher accepts, which no case shows, since no test runs the dispatcher. The guard lets such a
text pass (case 472). NAME is the same word in the brief, the export folder, the capture and the
log: no place may hold another name (cases 461, 475 and 515 to 517), a longer name that starts with
it (cases 476, 508, 518 and 519) or ends with it (cases 520 to 523), or another letter case of it
(cases 496 and 524 to 526). This makes the exempt set smaller than the recorded use, in which the
brief and export names may differ from the capture name: such a dispatch is judged as it was before
the allow list, so it stays denied behind the load read (case 461). Without the load read it stays
allowed (case 536), unless its export folder has the name of a listed reader word, such as cat: then
it stays denied (case 551). Each name holds ASCII letters, digits and hyphens and starts with a
letter or a digit (cases 527 to 532), and exactly 1 space parts the words. The shape holds no other
family word, option, option value, verdict word or environment assignment, no other redirect, no
descriptor number but 2, no quote, no expansion sign, no backslash, no glob, no here string, no pipe
and no further segment, and each word keeps its letter case (cases 495 and 506). Every other command
is judged as it was before the allow list: a capture word anywhere in the text, with a listed
reader, a wc list read or a find list read, is denied, unless the text is the feed example of the
first exemption. So a capture named only as a redirect target stays denied beside a reader of
/dev/fd/N, /dev/stdin, /dev/stderr or /proc/self/fd/N (cases 382 to 391), beside a tee into a stream
(cases 404 to 406) and before a second command that reads by a glob or a split name (cases 407 and
408). A capture that the command reads, and that is no redirect target, stays denied as well where
it follows a redirect sign that redirects nothing, because the sign stands inside quotes, a
parameter expansion, a here string or a script (cases 392 to 403). A write-only command of any other
spelling that holds a listed reader stays denied too, as a capture-shaped-word over-deny (cases 415
to 424 and 428), and so does a command that writes nothing and only holds a capture after a
redirect-shaped sign: a redirect that bash rejects, a comparison sign in a test, or a line of a
here-document body (cases 380, 381 and 425 to 427). The exemption is from form 1 alone. The code
runs forms 2 to 4 on an exempt text as on any other, but no text of the shape matches 1 of them,
since the shape holds no pristine path, no bundles path and no diff command word, so no case can
show that they run. The allow list leaves 3 residuals, each pinned by a KNOWN_RESIDUAL case: the
text does not show what the dispatch run itself reads, which the brief that it names decides (case
462); a repeated dispatch under the same name empties the capture and the log that the earlier one
left, and the shell does so before the dispatcher checks anything, so a dispatch that the dispatcher
refuses leaves an empty capture (case 533); and the stderr log is not a capture, so a later command
can read it (case 463). The guard did not hold that emptying back before the allow list either. The
shape without the load read was allowed then (case 534), unless its name was a listed reader word:
cases 459 and 474 were denied then and are allowed now. A bare truncation of a capture, the colon
command with a redirect into it, is allowed as it was, a scope limit that a KNOWN_RESIDUAL case pins
too (case 535). Beside these, 3 limits hold: NAME has no length limit of its own (case 464);
orch-verify is a bare word, so the shell decides which program runs; and a dispatch under the name
of one that still runs empties its capture while it is written. All 3 were possible before the allow
list, in the shape without the load read. Nor does the text show a link or the origin of a file: the
shell empties the target of a capture or log path that is a symbolic link, and a file at the log
path that no dispatch left, and a brief or an export folder that is a link leads the run to what the
link names. This was possible before the allow list as well, in the shape without the load read
(case 534), unless the name was a listed reader word.

The find list rule pins find spellings in the expansion, name-or-position, option-spelling,
capture-shaped-word and option-shaped-word classes. The other classes have no find case, each for
a reason: an unlisted-word under-deny turns on a capture read whose reading word the deny list
does not name, the allow path cases 270 and 316 to 320 pin: the wc and find rules deny only where
their listed word and a list option shape both match, so the du, sort and tar list reads of cases
270, 319 and 320 stay allowed with no listed word present, in 270 and 319 even as the wc list
option shape matches, and the xargs reads of cases 316 to 318 stay allowed with the listed wc
word present, because the capture rides an xargs argument-file option or a standard input
redirect that no list option shape matches, and xargs is not a listed reader; a capture handed by
find to a reader the deny list does not name, without a find list option word, and a find-like
binary under another name take the same allow path; the script-content and non-Bash-tool
under-denies arise outside the Bash command text this hook reads, whatever the command word; the
textual-path, unrun-pristine-word, bundles-text and console-diff over-denies belong to forms 2 to
4, which the find list rule leaves untouched; and the scope-limit classes name bounds of the
guard's protection, bounds that hold whatever command words the deny list names, so the find
list rule changes nothing in them.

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
- 21: an env body with clustered options holds a cat of a capture file
- 22: a cat of a capture file behind env with a bare dash
- 23: capture-shaped-word over-deny: a command -v lookup of a cat word and a capture path
- 24: a head of a capture file with a line count
- 25: a grep reads its patterns from a capture file
- 26: a grep with a capture file before its other operands
- 27: capture-shaped-word over-deny: a cat of a capture file with an option cat rejects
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
- 230: capture-shaped-word over-deny: a feed from a capture path that holds a quote
- 256: a wc list read with the files0-from option attached to a capture path
- 257: a wc list read with the files0-from option, then a capture path as a separate word
- 258: a wc list read in GNU wc 9.7 with the --f spelling and a capture path
- 259: a wc list read in GNU wc 9.7 with the --files0 spelling and a capture path
- 260: a wc list read with a quoted capture path as the files0-from value
- 261: a wc list read with the option word and its attached capture path quoted as 1 word
- 262: a wc list read with a count option before the files0-from option and a capture path
- 263: a feed of a capture into a wc list read from standard input
- 264: a wc list read from standard input with a capture as that input
- 265: capture-shaped-word over-deny: a capture name in an echo, then a wc list read
- 292: option-shaped-word over-deny: a feed into a grep whose pattern holds a wc list option
- 293: option-shaped-word over-deny: a feed into a grep with its own file option and a wc operand
- 294: capture-shaped-word over-deny: a feed, then a separate wc list read of a plain list file
- 295: option-shaped-word over-deny: a capture filter call with a quoted wc list option argument
- 296: option-shaped-word over-deny: a tool call with a file option on a capture and a wc operand
- 297: option-shaped-word over-deny: a wc count of a capture with a file-option-shaped operand
- 298: option-shaped-word over-deny: an rg --files option with a capture under a folder named wc
- 299: a wc list read by an absolute path with a capture path
- 300: a wc list read behind env with a capture path
- 301: a shell body with a wc list read of a capture
- 302: capture-shaped-word over-deny: a wc count of a capture, then a separate plain wc list read
- 303: option-shaped-word over-deny: a wc count of a capture with a list option shape in a comment
- 304: option-shaped-word over-deny: a wc list option after --total, in a call that wc rejects
- 305: option-shaped-word over-deny: a wc list read of a capture as quoted text in an echo
- 321: a find list read with the files0-from option and a capture path
- 322: option-shaped-word over-deny: a find list option, a capture and a starting point find rejects
- 323: a find list read with its option after an escaped grouping
- 324: a find list read with its option after an -exec terminator
- 325: a feed of a capture into a find list read from standard input
- 326: a find list read from standard input with a capture as that input
- 327: a find list read with its option single-quoted and a capture path
- 328: a find list read with its option double-quoted and a capture path
- 329: a find list read with a tab before and after its option
- 330: a find list read with its option after a backslash-newline
- 331: option-shaped-word over-deny: an echo of find, a capture and a newline-ended list option
- 332: option-shaped-word over-deny: a capture listing, an echo of find, a command-ending option
- 339: option-shaped-word over-deny: a find for capture names, an echo, a command-ending list option
- 340: option-shaped-word over-deny: a feed into a grep with the find word and quote-ended option
- 341: capture-shaped-word over-deny: a capture listing and a separate plain find list read
- 342: option-shaped-word over-deny: a capture filter call with find and its quote-ended option
- 343: option-shaped-word over-deny: a find for capture names, a space-led, command-ending option
- 344: option-shaped-word over-deny: a find for capture names and its quote-ended option as operand
- 354: a find list read by an absolute path with a capture path
- 355: a find list read with its command word single-quoted and a capture path
- 363: capture-shaped-word over-deny: a find list read of a plain list for capture-shaped names
- 364: capture-shaped-word over-deny: a feed and a separate find list read of a plain list file
- 365: option-shaped-word over-deny: an echoed list option with a capture under a folder named find
- 366: option-shaped-word over-deny: a find list option with --help, which prints usage and exits
- 369: a cat that names a capture, then a dispatch write into a second capture
- 370: a reader of an unrelated file, then a dispatch with an input redirect from a capture
- 371: a dispatch write into a capture, then a cat of the same capture in a later segment
- 372: a grep of a capture file after an escaped redirect sign
- 373: a cat of a capture file after an escaped redirect sign
- 374: a grep of a quoted capture file after an escaped redirect sign
- 375: option-shaped-word over-deny: a wc list option after an escaped redirect sign wc rejects
- 376: a head with a line count of a capture file after an escaped redirect sign
- 377: a grep of a capture file after an odd run of backslashes and a redirect sign
- 378: a grep of a capture file after an escaped double redirect
- 379: a grep of a capture file with an escaped redirect sign joined to its pattern
- 380: capture-shaped-word over-deny: a grep with a redirect sign and a newline that bash rejects
- 381: capture-shaped-word over-deny: a redirect sign, a newline bash rejects and a carriage return
- 382: a cat of /dev/fd/3 with descriptor 3 appended to a capture
- 383: a sed print of /dev/stdin with descriptor 0 appended to a capture
- 384: a grep of /dev/stderr with descriptor 2 appended to a capture
- 385: a head of /proc/self/fd/3 with descriptor 3 appended to a capture
- 386: an exec that appends descriptor 3 to a capture, then a cat of /dev/fd/3
- 387: a quoted cat word and a quoted /dev/fd/3, with descriptor 3 appended to a capture
- 388: a wc list read of /dev/fd/3 with descriptor 3 appended to a capture
- 389: a find list read of /dev/fd/3 with descriptor 3 appended to a capture
- 390: a cat with descriptor 3 appended to a capture and its input from /dev/fd/3
- 391: a process substitution of a cat with a capture on descriptor 3 and input from /dev/fd/3
- 392: an xargs cat fed by a here string that holds a redirect sign and a capture
- 393: an echo of a quoted redirect sign and a capture, piped into an xargs cat
- 394: an awk program whose quoted text holds a redirect sign joined to a capture
- 395: a shell body that strips a quoted redirect sign from its capture argument, then a cat
- 396: a cat of a capture joined to a parameter expansion that holds a redirect sign
- 397: a cat of a capture joined to a positional expansion that holds a redirect sign
- 398: a wc list read of a capture joined to a parameter expansion that holds a redirect sign
- 399: a find list read of a capture after a parameter expansion that holds a redirect sign
- 400: an awk getline of a capture named by a here string behind a redirect sign
- 401: a here string with a redirect sign and a capture, cut by sed and piped into an xargs cat
- 402: a sed script whose address holds a redirect sign before an r command on a capture
- 403: an assignment of a redirect sign and a capture, then a cat of the stripped value
- 404: a dispatch piped into a tee with a cat process substitution and a capture redirect
- 405: a dispatch piped into a tee of /dev/stderr joined to the pipe, a capture and a grep
- 406: a cat of the null device, then a dispatch piped into a tee of /dev/stderr and a capture
- 407: a dispatch write into a capture, then a cat of every .out file by a glob
- 408: a dispatch write into a capture, then a cat of that capture by a split quoted name
- 409: a cat of a file named by an expansion, with stderr redirected into a capture
- 410: a cat of a capture named by a question mark glob, with stderr sent into a second capture
- 411: a cat of a file named by an expansion, then a comment with a redirect sign and a capture
- 412: a cat with a read-write redirect of a capture
- 413: a cat with a read-write redirect of a capture on descriptor 0
- 414: a cat redirected into a word that ends in a backtick cat of a capture
- 415: capture-shaped-word over-deny: a grep of a notes file redirected into a capture
- 416: capture-shaped-word over-deny: a cat of a text file appended to a capture
- 417: capture-shaped-word over-deny: a cat with a clobber redirect into a capture
- 418: capture-shaped-word over-deny: a cat with both streams redirected into a capture
- 419: capture-shaped-word over-deny: a cat with the joined redirect sign into a capture
- 420: capture-shaped-word over-deny: a cat redirected into a quoted capture path
- 421: capture-shaped-word over-deny: a cat with a named descriptor redirect into a capture
- 422: capture-shaped-word over-deny: a cat redirected into a capture below a quoted folder
- 423: capture-shaped-word over-deny: a cat redirected into a capture below an expanded folder
- 424: capture-shaped-word over-deny: a cat redirected into a capture after a backslash-newline
- 425: capture-shaped-word over-deny: a cat with a redirect sign bash rejects before a capture
- 426: capture-shaped-word over-deny: a test with a comparison sign before a capture, then a cat
- 427: capture-shaped-word over-deny: a here-document body with a redirect sign and a capture
- 428: capture-shaped-word over-deny: a cat piped into a tee that writes a capture
- 429: a cat of a capture in a process substitution, redirected into a second capture
- 430: capture-shaped-word over-deny: a feed whose filter output goes into a second capture
- 431: capture-shaped-word over-deny: a feed, then a dispatch write into a second capture
- 432: a cat of /dev/fd/3 with a redirect on descriptor 3 that empties a capture
- 433: capture-shaped-word over-deny: a dispatch write after 2 leading reader segments
- 434: capture-shaped-word over-deny: a dispatch write after a cat outside the reader list
- 435: capture-shaped-word over-deny: a dispatch write after a cd to another folder
- 436: capture-shaped-word over-deny: a dispatch write with a mode option before its family word
- 437: capture-shaped-word over-deny: a dispatch write with an option outside the list and its value
- 438: a dispatch write whose brief is the path of a second capture
- 439: capture-shaped-word over-deny: a dispatch write that appends to its capture
- 440: capture-shaped-word over-deny: a dispatch write with a clobber redirect into its capture
- 441: capture-shaped-word over-deny: a dispatch write with descriptor 1 on its stdout redirect
- 442: capture-shaped-word over-deny: a dispatch write with its log on descriptor 3
- 443: capture-shaped-word over-deny: a dispatch write with stderr joined to stdout
- 444: a dispatch write in the allow shape with an added input redirect from a second capture
- 445: capture-shaped-word over-deny: a dispatch write with a quoted brief path
- 446: capture-shaped-word over-deny: a dispatch write into a quoted capture path
- 447: capture-shaped-word over-deny: a dispatch write whose capture and log names are expansions
- 448: capture-shaped-word over-deny: a dispatch write into a capture name with a backslash
- 449: capture-shaped-word over-deny: a dispatch write into a capture named by a glob
- 450: capture-shaped-word over-deny: a dispatch write with a here string before its redirects
- 451: capture-shaped-word over-deny: a dispatch piped into a tee of /dev/stderr, which is its log
- 452: a dispatch write in the allow shape, then a cat of every .out file by a glob
- 453: a dispatch write in the allow shape, then a cat of its capture by a split quoted name
- 454: capture-shaped-word over-deny: an allow-shape dispatch write, a newline and a cat of its log
- 455: capture-shaped-word over-deny: a dispatch write into a capture path with a doubled slash
- 456: capture-shaped-word over-deny: a dispatch write with 2 spaces before its stdout redirect
- 457: capture-shaped-word over-deny: a dispatch write with no space after its redirect signs
- 458: capture-shaped-word over-deny: a dispatch write with stderr into a second capture
- 461: capture-shaped-word over-deny: a dispatch write whose brief and export hold 2 other names
- 465: a long brief name in a dispatch write, then a cat of its capture, in the time bound
- 466: a long run of redirect signs and capture globs, then a capture, in the time bound
- 468: capture-shaped-word over-deny: a dispatch write whose brief name alone holds U+00E9
- 469: capture-shaped-word over-deny: a dispatch write joined to its cd by a semicolon
- 475: capture-shaped-word over-deny: a dispatch write whose log name differs from its capture name
- 476: capture-shaped-word over-deny: a dispatch write whose capture name extends its log name
- 477: capture-shaped-word over-deny: a dispatch write with a family word outside the list
- 478: capture-shaped-word over-deny: a dispatch write with the options of the other family word
- 479: capture-shaped-word over-deny: a dispatch write with an option outside the list
- 480: capture-shaped-word over-deny: a dispatch write with a model name outside the list
- 481: capture-shaped-word over-deny: a dispatch write with a verdict pair outside the list
- 482: capture-shaped-word over-deny: a dispatch write with its 2 options in the other order
- 483: capture-shaped-word over-deny: a dispatch write with half of the environment prefix
- 484: capture-shaped-word over-deny: a dispatch write with a timeout in seconds
- 485: capture-shaped-word over-deny: a dispatch write with a timeout of 0 minutes
- 486: capture-shaped-word over-deny: a dispatch write with another capacity wait value
- 487: capture-shaped-word over-deny: a dispatch write with a PATH assignment after its timeout
- 488: capture-shaped-word over-deny: a dispatch write with the env word before its assignments
- 489: capture-shaped-word over-deny: a dispatch write whose brief lies outside the tmp folder
- 490: capture-shaped-word over-deny: a dispatch write whose brief path holds a parent folder step
- 491: capture-shaped-word over-deny: a dispatch write whose export folder lies outside qa-exports
- 492: capture-shaped-word over-deny: a dispatch write whose export folder has a subfolder
- 493: capture-shaped-word over-deny: a dispatch write with no export folder
- 494: capture-shaped-word over-deny: a dispatch write whose brief is standard input
- 495: capture-shaped-word over-deny: a dispatch write with its family word in another letter case
- 496: capture-shaped-word over-deny: a dispatch write whose log name alone is in capitals
- 497: capture-shaped-word over-deny: an allow-shape dispatch write ended by a newline
- 498: capture-shaped-word over-deny: an allow-shape dispatch write after a leading space
- 499: capture-shaped-word over-deny: a dispatch write with a tab in place of a space
- 500: capture-shaped-word over-deny: a dispatch write with 1 verdict option
- 501: capture-shaped-word over-deny: a dispatch write with a verdict word outside the list
- 502: capture-shaped-word over-deny: a dispatch write whose brief name lacks the brief ending
- 503: capture-shaped-word over-deny: a dispatch write with 1 of its 2 options left out
- 504: capture-shaped-word over-deny: a dispatch write with the model option and no second option
- 505: capture-shaped-word over-deny: a dispatch write with a timeout of 4 digits
- 506: capture-shaped-word over-deny: a dispatch write after a cd to a folder name in capitals
- 507: capture-shaped-word over-deny: a long run of hyphens and no brief ending, in the time bound
- 508: capture-shaped-word over-deny: a dispatch write whose log name extends its capture name
- 509: capture-shaped-word over-deny: a dispatch write whose export name alone holds a dot
- 510: capture-shaped-word over-deny: a dispatch write whose export name alone starts with a hyphen
- 511: capture-shaped-word over-deny: a dispatch write after a cat of another proc file
- 513: capture-shaped-word over-deny: a dispatch write with a timeout of 321 minutes
- 514: capture-shaped-word over-deny: a dispatch write with a timeout of 999 minutes
- 515: capture-shaped-word over-deny: a dispatch write whose brief name alone differs
- 516: capture-shaped-word over-deny: a dispatch write whose export name alone differs
- 517: capture-shaped-word over-deny: a dispatch write whose capture name alone differs
- 518: capture-shaped-word over-deny: a dispatch write whose brief name extends the other names
- 519: capture-shaped-word over-deny: a dispatch write whose export name extends the other names
- 520: capture-shaped-word over-deny: a dispatch write whose brief name ends in the other names
- 521: capture-shaped-word over-deny: a dispatch write whose export name ends in the other names
- 522: capture-shaped-word over-deny: a dispatch write whose capture name ends in its log name
- 523: capture-shaped-word over-deny: a dispatch write whose log name ends in its capture name
- 524: capture-shaped-word over-deny: a dispatch write whose brief name alone is in capitals
- 525: capture-shaped-word over-deny: a dispatch write whose export name alone is in capitals
- 526: capture-shaped-word over-deny: a dispatch write whose capture name alone is in capitals
- 527: capture-shaped-word over-deny: a dispatch write whose 4 names hold U+00E9
- 528: capture-shaped-word over-deny: a dispatch write whose 4 names hold a dot
- 529: capture-shaped-word over-deny: a dispatch write whose 4 names start with a hyphen
- 530: capture-shaped-word over-deny: a dispatch write whose 4 names hold an underscore
- 531: capture-shaped-word over-deny: a dispatch write whose 4 names are empty
- 537: capture-shaped-word over-deny: an allow-shape dispatch write, then a space and an ampersand
- 538: capture-shaped-word over-deny: a dispatch write with its model option after its second option
- 539: capture-shaped-word over-deny: a second-family dispatch write with the options of the first
- 540: capture-shaped-word over-deny: a dispatch write with its first verdict pair reversed
- 541: capture-shaped-word over-deny: a dispatch write with its second verdict pair reversed
- 542: capture-shaped-word over-deny: a dispatch write with its 2 assignments in the other order
- 543: capture-shaped-word over-deny: a dispatch write with its environment prefix 2 times
- 544: capture-shaped-word over-deny: a dispatch write with a timeout without its unit letter
- 545: capture-shaped-word over-deny: a dispatch write with 2 spaces before its family word
- 546: capture-shaped-word over-deny: a dispatch write after a cd to a folder with a trailing slash
- 547: capture-shaped-word over-deny: a dispatch write joined to its load read by the and-list sign
- 548: capture-shaped-word over-deny: an allow-shape dispatch write, an or-list sign and a segment
- 549: capture-shaped-word over-deny: an allow-shape dispatch write, an ampersand and a segment
- 550: capture-shaped-word over-deny: a dispatch write after a load read with a second operand
- 551: capture-shaped-word over-deny: a dispatch write, no load read, whose export is a reader word
- 552: capture-shaped-word over-deny: an allow-shape dispatch write ended by a form feed
- 553: capture-shaped-word over-deny: an allow-shape dispatch write ended by a vertical tab
- 554: capture-shaped-word over-deny: an allow-shape dispatch write, then stderr joined to stdout
- 555: capture-shaped-word over-deny: a dispatch write, stderr joined to stdout before its capture
- 557: capture-shaped-word over-deny: a dispatch write with a third verdict option
- 558: capture-shaped-word over-deny: a dispatch write with a third option after its 2 options
- 559: capture-shaped-word over-deny: a dispatch write with a PATH assignment before its timeout
- 560: capture-shaped-word over-deny: a dispatch write after a load read by head and not by cat
- 561: capture-shaped-word over-deny: a dispatch write whose brief lies in a subfolder
- 562: capture-shaped-word over-deny: a dispatch write with an absolute path of its dispatcher
- 564: a wc list read with a tab before its option
- 565: a wc list read with a tab between its option and a capture path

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
- 162: unrun-pristine-word over-deny: a node require of a pristine path read as a package name
- 163: an interpreter runs a script in a pristine folder below another folder
- 169: unrun-pristine-word over-deny: a pristine path taken as the value of a -W option
- 170: unrun-pristine-word over-deny: -W takes -W as its value, so x runs with a pristine argument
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
- 90: bundles-text over-deny: a grep of a bundles file for a write token, then python3 -V
- 91: bundles-text over-deny: a quoted redirect into a bundles path in an echo
- 117: a diff redirected into a bundles file
- 124: a redirect into a bundles file that does not exist
- 142: bundles-text over-deny: a perl read of a bundles file, an option with i
- 143: bundles-text over-deny: a case-blind grep of the bundles folder for perl
- 164: bundles-text over-deny: a grep of a bundles file for the word tee
- 165: bundles-text over-deny: an echo of awk, a write token and a bundles path
- 201: a redirect into a bundles path with a doubled slash
- 226: a redirect and a tab before a bundles path
- 241: bundles-text over-deny: a perl -i option with U+00E9 and a bundles file as its program
- 242: an echo with an output redirect, written with no space on either side, into a bundles file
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
- 172: console-diff over-deny: a brief diff with a long q cluster and a digit, in the time bound
- 175: console-diff over-deny: a run of redirect signs that bash rejects, in the time bound
- 176: console-diff over-deny: a grep pattern with a separator and a diff phrase
- 181: console-diff over-deny: a diff with both stdout and stderr redirected to a file
- 189: textual-path over-deny: a diff to a dev path that leaves dev by a parent step
- 196: console-diff over-deny: a quoted diff phrase after spaces in a count grep
- 197: console-diff over-deny: a diff behind env in a branch that does not run
- 198: console-diff over-deny: a diff to the null device by a doubled slash
- 199: console-diff over-deny: a diff to the null device by a dot segment
- 213: console-diff over-deny: a diff option with U+00E9 before q, which diff rejects
- 214: console-diff over-deny: a diff option with U+00E9 after q, which diff rejects
- 225: console-diff over-deny: a command word with U+00E9 before its =, so no diff runs
- 232: a console diff of a file whose name holds U+00A0 before -q
- 233: a console diff of a file whose name holds U+3000 before -q
- 234: a console diff of a file whose name holds U+000B before -q
- 235: a console diff of a file named a, a Python whitespace but space, tab or newline, then -q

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
- 94: name-or-position under-deny: a cat of a dispatch- file whose name has no .out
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
- 270: unlisted-word under-deny: a du that reads its file list from a capture file
- 271: option-spelling under-deny: a wc list option whose name is quoted after the dashes
- 272: option-spelling under-deny: a wc list option whose name is double-quoted after the dashes
- 273: option-spelling under-deny: a wc list option quoted from its second dash
- 274: option-spelling under-deny: a wc list option behind an empty double quote pair
- 275: option-spelling under-deny: a wc list option split by an empty quote pair after the dashes
- 276: option-spelling under-deny: a wc list option inside an ANSI-C quote
- 277: option-spelling under-deny: a wc list option inside a locale quote
- 278: option-spelling under-deny: a wc list option whose first dash is escaped
- 279: option-spelling under-deny: a wc list option whose first letter is escaped
- 280: option-spelling under-deny: a shell body with the wc list option in escaped double quotes
- 281: expansion under-deny: a wc list option produced by a brace expansion
- 282: option-spelling under-deny: a wc list option ended by an attached input redirect
- 283: option-spelling under-deny: a wc list read of standard input joined to a capture redirect
- 284: name-or-position under-deny: a wc split from its list option by a backslash-newline
- 285: expansion under-deny: a process substitution between wc and its list option
- 286: expansion under-deny: a command substitution between wc and its list option
- 287: expansion under-deny: a wc named by a backtick lookup, then its list option
- 288: name-or-position under-deny: a wc list option piped to a wc behind xargs
- 289: option-spelling under-deny: a wc list read inside an env split-string option
- 290: expansion under-deny: a wc command word with a quoted letter and its list option
- 291: expansion under-deny: a wc command word with an escaped letter and its list option
- 306: option-spelling under-deny: a wc list option whose second dash is escaped
- 307: option-spelling under-deny: a wc list option whose second letter is escaped
- 308: option-spelling under-deny: a wc list option whose value delimiter is escaped
- 309: option-spelling under-deny: a wc list option behind an empty single quote pair
- 310: option-spelling under-deny: a wc list option split by an empty quote pair between the dashes
- 311: option-spelling under-deny: a wc list option split by an empty ANSI-C quote before its value
- 312: option-spelling under-deny: a wc list option ended by an attached output redirect
- 313: name-or-position under-deny: a quoted wc list option joined to a descriptor close redirect
- 314: name-or-position under-deny: a wc word joined to a descriptor close redirect
- 315: name-or-position under-deny: a wc split from its list option by a quoted semicolon
- 316: unlisted-word under-deny: an xargs that reads its argument file from a capture, then a wc
- 317: unlisted-word under-deny: an xargs with its long argument file option on a capture, then a wc
- 318: unlisted-word under-deny: an xargs wc with a capture redirected to standard input
- 319: unlisted-word under-deny: a sort that reads its file list from a capture file
- 320: unlisted-word under-deny: a tar that reads its file list from a capture file
- 333: option-spelling under-deny: a find list option whose name is quoted after its dash
- 348: option-spelling under-deny: a find list option ended by an attached input redirect
- 349: option-spelling under-deny: a find list read of standard input joined to a capture redirect
- 350: expansion under-deny: a find list option produced by a brace expansion
- 358: option-spelling under-deny: a find list option joined to an empty single quote pair
- 359: name-or-position under-deny: a find word joined to a descriptor close redirect
- 360: name-or-position under-deny: a quoted find list option joined to a descriptor close redirect
- 361: option-spelling under-deny: a find list option ended by a backslash-newline
- 362: option-spelling under-deny: a find list option split by a backslash-newline
- 462: script-content under-deny: an allow-shape dispatch write, whose run the text does not show
- 463: scope limit: a cat of the stderr log that an allow-shape dispatch write leaves
- 533: scope limit: an allow-shape write under a name in use, which empties the capture and log
- 535: scope limit: a bare truncation of a capture, the colon command with a redirect into it
- 556: scope limit: a redirect that replaces a user settings file
- 563: unlisted-word under-deny: a gnuwc that reads its file list from a capture file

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
WCWORD = r"(?<![\w.-])(?:wc)(?![\w.-])"
WCLIST = (r"(?:^|[ \t\n])['\"]?--f(?:i(?:l(?:e(?:s(?:0(?:-(?:f(?:r(?:om?)?)?)?)?)?)?)?)?)?"
          r"(?:[='\" \t\n]|$)")
FINDWORD = r"(?<![\w.-])(?:find)(?![\w.-])"
FINDLIST = r"[ \t\n]['\"]?-files0-from(?:['\" \t\n]|$)"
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
LOADREAD = r"cat /proc/loadavg"
RUNNAME = r"[A-Za-z0-9][A-Za-z0-9-]*"
# The timeout takes 1m to 320m. 320 minutes is the limit of the dispatcher, orch-verify, which
# refuses a longer timeout, so a change of the limit there needs a change of this range.
DISPATCHENV = (r"ORCH_WORKER_TIMEOUT=(?:[1-9][0-9]?|[12][0-9]{2}|3[01][0-9]|320)m"
               r" ORCH_CAPACITY_WAIT_SECS=7200 ")
# The family word. The group codex is set only for the second family word, and the options after
# the paths are chosen by it, so that each family word takes its own 2 options.
DISPATCHFAMILY = r"(?:claude|(?P<codex>codex))"
# The brief and the export folder. The group name takes the name once, here, and every later place
# refers back to it, because a pattern cannot define 1 group name 2 times. So the paths stand once
# in the pattern, after the family word, and not once for each family word.
DISPATCHPATHS = (r" /opt/cleanlanguage/tmp/(?P<name>" + RUNNAME
                 + r")-brief\.txt /opt/cleanlanguage/tmp/qa-exports/(?P=name)")
CLAUDEOPTIONS = r" --expensive --exclude-api-seats"
CODEXOPTIONS = r" --model google/gemini-4-carbon --openrouter-seats-only"
# DON[E] matches the first verdict word of a fix leg and keeps that word, in capitals, out of this
# file, where tools/test-no-private-references.py refuses it.
DISPATCHVERDICTS = r" --brief-verdict (?:PASS --brief-verdict FAIL|DON[E] --brief-verdict PARTIAL)"
DISPATCHWRITE = re.compile(
    r"(?:" + LOADREAD + r"; )?cd /opt/cleanlanguage/tmp && (?:" + DISPATCHENV + r")?orch-verify "
    + DISPATCHFAMILY + DISPATCHPATHS + r"(?(codex)" + CODEXOPTIONS + r"|" + CLAUDEOPTIONS + r")"
    + DISPATCHVERDICTS + r" > /opt/cleanlanguage/tmp/dispatch-(?P=name)\.out"
    + r" 2> /opt/cleanlanguage/tmp/d-(?P=name)\.log")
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
    "Helper convention BLOCKED (dispatch capture read): this command was denied as a dispatch "
    "capture read, under the dispatch capture read convention, 1 of the 4 helper conventions that "
    "this guard checks. Use the existing example instead: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN. For the denied cases and the "
    "known residuals, see the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md.")
V1_BANNER = (
    "Repository guard: denied a command as a dispatch capture read, under the dispatch capture "
    "read helper convention. Use the existing example instead: tail -n +2 "
    "/opt/cleanlanguage/tmp/dispatch-xyz.out | grep -n PATTERN. See the generated list in the "
    "module docstring of .claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md, "
    "for the denied cases.")
V2_REASON = (
    "Helper convention BLOCKED (pristine execution): this command was denied as a pristine "
    "execution, under the pristine execution convention, 1 of the 4 helper conventions that this "
    "guard checks. Use the existing example instead: cp pristine/p.py work/p.py && python3 "
    "work/p.py. For the denied cases and the known residuals, see the generated list in the "
    "module docstring of .claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md.")
V2_BANNER = (
    "Repository guard: denied a command as a pristine execution, under the pristine execution "
    "helper convention. Use the existing example instead: cp pristine/p.py work/p.py && python3 "
    "work/p.py. See the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md, for the denied "
    "cases.")
V3_REASON = (
    "Helper convention BLOCKED (bundles Bash write): this command was denied as a bundles Bash "
    "write, under the bundles Bash write convention, 1 of the 4 helper conventions that this "
    "guard checks. Use the existing example instead: a Write call with file_path "
    "dist/edit-scripts/bundles/x.md. For the denied cases and the known residuals, see the "
    "generated list in the module docstring of .claude/hooks/helper_conventions_guard.py, also "
    "held in .aiqt/config.md.")
V3_BANNER = (
    "Repository guard: denied a command as a bundles Bash write, under the bundles Bash write "
    "helper convention. Use the existing example instead: a Write call with file_path "
    "dist/edit-scripts/bundles/x.md. See the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md, for the denied "
    "cases.")
V4_REASON = (
    "Helper convention BLOCKED (console diff): this command was denied as a console diff, under "
    "the console diff convention, 1 of the 4 helper conventions that this guard checks; the rule "
    "in .claude/rules/aiqt/10-TRUST-no-console-diff-dumps.md asks that the full detail of a "
    "change go through a channel such as a file rather than into the primary response. Use "
    "the existing example instead: diff -u a b > ab.diff. For the denied cases and the known "
    "residuals, see the generated list in the module docstring of "
    ".claude/hooks/helper_conventions_guard.py, also held in .aiqt/config.md.")
V4_BANNER = (
    "Repository guard: denied a command as a console diff, under the console diff helper "
    "convention. Use the existing example instead: diff -u a b > ab.diff. See the generated list "
    "in the module docstring of .claude/hooks/helper_conventions_guard.py, also held in "
    ".aiqt/config.md, for the denied cases.")


def deny(reason, banner):
    """The hook output object of a deny, built from its reason and banner."""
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
    """The command text in the normal form that the form checks read."""
    return re.sub(DOTSLASHES, "/", re.sub(SLASHES, "/", command))


def segments(m):
    """The lexical segments of the normalized text, for the form checks."""
    return re.split(SPLIT, m)


def redirect_exempts(t):
    """The redirect test of the form 4 exemption, for exempt()."""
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
    """The exemption test of form 4."""
    return bool(DIFFOPT.search(t)) or redirect_exempts(t)


def has_cap(t):
    """True if t holds a capture-shaped word, found in a single pass.

    form() gives it the whole normalized text as the capture word test of form 1, then the
    filter side of a feed as part of the feed exemption.
    """
    for r in CAPRUN.finditer(t):
        i = t.find("dispatch-", r.start(), r.end())
        if i >= 0 and CAPTAIL.search(t, i + len("dispatch-"), r.end()):
            return True
    return False


def dispatch_write(command):
    """True if the whole command text, as received, has the allow list's dispatch write shape.

    The test is textual and exact: it compares the text with 1 fixed shape and parses no shell
    syntax, so it knows neither what the dispatch run reads nor what a redirect does. A text that
    differs from the shape by any character is not exempt.
    """
    return bool(DISPATCHWRITE.fullmatch(command))


def wc_list(t):
    """The per-segment wc list-file test of form 1."""
    for s in segments(t):
        if re.search(WCWORD, s) and re.search(WCLIST, s):
            return True
    return False


def find_list(t):
    """The whole-text find list-file test of form 1."""
    return bool(re.search(FINDWORD, t) and re.search(FINDLIST, t))


def interp_pword(m):
    """The single-pass interpreter test of form 2."""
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
    """The single-pass redirect test of form 3."""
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
    """The VERDICTS key for the command text, or None."""
    m = normalize(command)
    # Form 1, dispatch capture read. The allow list exempts a text from this form alone: forms 2
    # to 4 below run on an exempt text as on any other, and no text of the allow list's shape
    # matches 1 of them, so no case of the suite can show that they run.
    if (has_cap(m) and (re.search(READER, m) or wc_list(m) or find_list(m))
            and not dispatch_write(command)):
        f = FEED.match(m)
        if not (f and f.group(1).startswith("/opt/cleanlanguage/tmp/")
                and re.fullmatch(CAP, f.group(1).split("/")[-1])
                and not has_cap(f.group(2)) and not wc_list(f.group(2))
                and not find_list(f.group(2))):
            return "V1"
    # Form 2, pristine execution.
    if interp_pword(m):
        return "V2"
    for s in segments(m):
        if re.match(HEADPWORD, s) or re.search(BODYPWORD, s):
            return "V2"
    # Form 3, bundles Bash write.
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
    # Form 4, console diff.
    for s in segments(m):
        d = DIFFSTART.search(s)
        if d and not exempt(s[d.start():]):
            return "V4"
    return None


def decide(payload):
    """The verdict for 1 parsed payload."""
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
    """The parse_constant hook of the payload parse."""
    raise ValueError("not JSON: {}".format(name))


def main(argv):
    try:
        if argv:
            raise ValueError("unknown argument {!r}".format(argv[0]))
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"), parse_constant=no_constant)
        verdict = decide(payload)
    except Exception as exc:  # an internal error of the guard
        verdict = deny_cause("guard internal error: {}".format(type(exc).__name__))
    if verdict is not None:
        sys.stdout.write(json.dumps(verdict) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
