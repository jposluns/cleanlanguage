# Repository workflow

## Merging pull requests

Claude may merge a pull request to `main` automatically once its required CI
checks are green and the battery below has passed, or a recorded run stands
in for it (below), without waiting for further approval. On this repository the
required checks are the GitHub Actions checks `Plugin manifests`, `Skill
discovery`, and `Agent Plugins manifest`, each of the 3 pinned to the GitHub
Actions app. `tools/ci-status.sh` insists on those 3 checks and also on the
GitHub Actions checks `CI status tests` and `Draft guard`; it does not insist
on the Cloudflare Pages build. Of the 5 GitHub Actions checks it insists on, it
reads any conclusion other than success, skipped and neutral included, as a
failure. The ruleset for `main` does not require `CI status tests` or `Draft
guard`; adding `Draft guard` to it is a maintainer action outside this
repository. Do not merge a pull request into `main` until `tools/ci-status.sh
<sha>` reads the head green, which includes `Draft guard`. `Draft guard` runs
only for `main`, and the `draft` branch holds the content it refuses, so for a
pull request into `draft`, read the head with `tools/ci-status.sh --base draft
<sha>`: it insists on the other 4 checks and not on `Draft guard`, and a `Draft
guard` run that failed still reads red. Pass `--base draft` only when the base
the pull request shows is `draft`; the tool does not read the base itself. A
pull request into a branch other than `main` or `draft` never reads green
when read with the default or `--base main`, unless its head commit carries
a passing `Draft guard` run. The tool matches a `Draft guard` run by its
name and app, not by its event or branch, so any passing `github-actions`
run of that name on the commit counts, for example one from a pull request
into `main` or a push to `main`. Do not merge while any
required check is failing or still pending, and do not merge a pull request
that has any unresolved review thread.

The 6 offline site gates of `tools/pages-build.sh` are not among those checks.
The GitHub Actions run of them (the `Pages build` workflow) is not a merge
condition: GitHub does not require it and `tools/ci-status.sh` does not insist
on it. A run of it can still block a green reading: `tools/ci-status.sh` reads
every run that GitHub reports, so a completed run of it whose conclusion is not
success, neutral or skipped turns a reading red, and an unfinished run keeps
the reading from green (pending, or red when another check has failed). A
missing run of it blocks nothing.

By Maintainer Prime's decision of 2026-12-07, recorded in the maintainer
decision record, the merge condition for the gates is a local run of them,
not their GitHub run: before every merge, unless a recorded run stands in
(next paragraph), the orchestrator runs the battery,
`bash tools/run_all_checks.sh`, which runs `bash tools/pages-build.sh`, on the
head to be merged, records its result, and does not merge unless it passes.
That step is procedural: no check in this tree enforces it, so neither GitHub
nor `tools/ci-status.sh` can tell whether it ran or on which revision.
Residual: a merge made without that step, or after a run on another revision,
is not gated by the 6 site gates; by the same decision this residual stays,
no GitHub check is added for it, and the Pages build command of
`cleanlanguage_site` is none. This departs from the pinned baseline row
`.baseline/SPECIFICATION.md:66`, which asks each site's Cloudflare Pages
build command to run the gates and fail the deploy.

By Maintainer Prime's decision of 2026-12-28 a recorded run of the battery
on the project's test host stands in for the local run under these 5
conditions, the 5th a duty after the merge. When one of the first 4 fails,
or that host cannot be used, the local run decides. The residual above
holds for either run, and the merge record holds 1 line for each condition.

1. The orchestrator's own notes list the run as 1 that it asked for, on the
   exact head to be merged.
2. The record, which this project cannot write, names
   `tools/run_all_checks.sh`, the full id of that commit, the user of the
   run and its effective user id, which is not 0, and an end at most 24
   hours before the merge, since the battery reads the clock and the
   network.
3. That record, and that of every other run of that commit that those notes
   or the host's list of runs show, shows exit 0 and a log that ends with
   `==> every command passed`, or exit 1 and a log that ends with
   `==> 1 of the commands failed:` and, indented, only
   `python3 -I tools/check-release-checksum-live.py (exit 2)`; so each
   command of the script ran and has its result. A run with no finished
   record fails this condition, and so does that list when it cannot be
   read.
4. Directly before the merge, after every other step of it, the
   orchestrator runs on its own host, on that commit,
   `python3 -I tools/check-release-checksum-live.py` and
   `python3 -I tools/check-security-txt.py`, whatever a record shows, and
   each command whose output in a record says, in any words, that it
   skipped a test, and sees exit 0 from each. A case name that only holds
   the word skipped is no such statement. Residual: a repeat that skips
   again can exit 0, as in a local run.
5. After the merge, if the tree that landed differs from the tested one, the
   orchestrator at once runs the battery on the landed commit; if that
   fails, a revert or a repair lands before any other merge.

An export of `site/` to
`cleanlanguage_site` goes through an export pull request that records at the
repository root the commit the site was built from, never a direct push to its
`main`, as fleet standards 4 and 14 set. The same gates are to run on the exact
tree at each export and refuse to create or push the export branch on any
failure; that export check lands in a later reviewed change and is not in this
tree. Residual: a push to `cleanlanguage_site` that skips the export pull
request is not gated.

A pull request whose head commit message carries a skip marker such as `[skip
ci]` gets no run of those GitHub Actions checks, and one whose merge with `main`
has conflicts gets no new run of them, so neither can merge until a commit that
clears the condition is pushed to it. Through `tools/ci-status.sh` a head that
lacks a check it insists on never reads green: a single reading is red when a
check that has run on that head did not pass, pending when every check that has
run on it passed or is still running, and unreadable when no check has run on
it; a wait (`--wait`) ends red at once when a check did not pass, and otherwise
ends not green when its window closes. A head that ran its checks before its
merge with `main` came to conflict keeps those runs, so `tools/ci-status.sh` can
read it green while GitHub refuses the merge. No workflow has a `merge_group`
trigger, so a merge queue would never see these checks; on 2026-10-31
Maintainer Prime decided not to add one now, and one must be added before any merge
queue is turned on.

## Adding a check to the local battery

`tools/run_all_checks.sh` runs every run line on every change.
`.fleetcheck.toml` declares which files each run line reads, for a selector
that no run uses yet. To add a check:

1. Add its step to a workflow under `.github/workflows` that a pull request
   or a push to `main` triggers, and the same run text as a `run` line of
   `tools/run_all_checks.sh`. `tools/test-run-all-checks.py` fails when the 2
   differ, and until `SCRIPT_SHA256` in it holds the new sha256 of the script.
2. Add a `[[check]]` entry to `.fleetcheck.toml` whose `command` holds the
   words of the run line, with `kinds = ["all"]`.
3. Mark the entry `always = true`, with the reason behind it, when the check
   reads the network or reads the clock for more than a limit on waiting,
   or when its command is not `python3 -I` or `bash`, 1 tracked script of
   `tools/` and then tracked files of its kinds: one that names no
   interpreter, or that holds an option of the script or a class name. The
   guard refuses the key `script_options`, so each command with such an
   option needs `always = true` here, though fleetcheck version 1 could
   narrow one that this key lists. Mark the entry `alone = true` when its
   run line is in `serial_class`.
4. Stage a new script with `git add`, then run
   `python3 -I tools/test-fleetcheck-table.py`. It fails when a run line
   has no entry, when an entry has no run line and when an entry breaks a rule
   that its docstring names, as when its script is not tracked and the entry
   is not `always = true`.

To narrow a slow check, one whose run line is in `longest_first` or
`serial_class`, to the files that it reads:

1. The check must be a Python test file that runs whole, and its entry may
   not be `always = true`. Change its run line, its entry in that array and
   its workflow step to
   `python3 -I tools/test-fleetcheck-table.py tools/test-<name>.py`, give the
   entry that command, and record the new sha256 of the script in
   `SCRIPT_SHA256` of `tools/test-run-all-checks.py`.
2. Add a `[[kind]]` whose `globs` name the test file and each file that it
   reads, each a plain path or `FOLDER/**`, and name that kind in the entry.
3. Run that line. It runs the test once and fails when the test fails, and
   when the test opens a file or lists a folder outside the kind, gives a
   child a word that names a file or a folder outside the kind, starts a
   program outside the list of the guard, raises the audit event
   `sqlite3.connect`, reads a `tools/` file that holds a clock word outside
   the reviewed list, or leaves a record that is not whole.

The guard catches an honest test that reads a file which its entry does not
name. It is no fence against a test that wants to deceive. Its docstring says
what it cannot see; read it before relying on a narrowed entry. Among others:

- what a child process opens; a test file that starts itself again is such a
  child, so it cannot be audited as a whole;
- a test that writes its own record, or that writes the end line and leaves
  by `os._exit(0)`;
- a run line that bash does not run, in a false condition or a
  here-document, and a run line that stands 2 times with 2 entries.

## Commit attribution

Do not credit Claude in commit metadata. Omit the `Co-authored-by` trailer
naming Claude or an Anthropic no-reply address, and omit the `Claude-Session`
trailer, so no commit adds Claude to the GitHub contributors list or carries an
assistant-session link. Credit human contributors as co-authors as usual, and
keep Jeff Posluns as the commit author.

## Writing conventions

All repository and website prose follows the Clean Language standard defined in
[`cleanlanguage/skills/cleanlanguage/SKILL.md`](cleanlanguage/skills/cleanlanguage/SKILL.md) and its references. That
skill is the authority. It requires Oxford English with -ize endings and no em
dashes or en dashes, and it governs tone, structure, and semantic preservation.

## Claude Code rules

Session guidance, the adopted governance disciplines, and the Clean Language
authoring rule live in [`.claude/`](.claude/CLAUDE.md).
