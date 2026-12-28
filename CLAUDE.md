# Repository workflow

## Merging pull requests

Claude may merge a pull request to `main` automatically once its required CI
checks are green and the local battery below has passed, without waiting for
further approval. On this repository the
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
missing run of it blocks nothing. By Maintainer Prime's decision of 2026-12-07,
recorded in the maintainer
decision record, the merge condition for the gates is a local run of them,
not their GitHub run: before every merge, run
`bash tools/run_all_checks.sh`, which runs `bash tools/pages-build.sh`, and do
not merge unless it passes. Gate coverage before merge rests on that local
battery. It is a procedural step: the orchestrator runs it on the head to be
merged and records its result before the merge, and no check in this tree
enforces it, so neither GitHub nor `tools/ci-status.sh` can tell whether it
ran or on which revision. Residual: a merge made without that step, or after
a run on another revision, is not gated by the 6 site gates; by the same
decision this residual stays, and no GitHub check is added for it. This
departs from the pinned baseline row `.baseline/SPECIFICATION.md:66`, which
asks each site's Cloudflare Pages build command to run the gates and fail the
deploy; by the same decision the Pages
build command of `cleanlanguage_site` is none. An export of `site/` to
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
   words of the run line, with `kinds = ["all"]`. List in `literals` each word
   that names no file, such as an option. For a test file that runs in parts,
   give the class names in `tests`, put `{tests}` in their place in `command`
   and name the file in `parts_file`.
3. Mark the entry `always = true` when the check reads the clock or the
   network, and `alone = true` when its run line is in `serial_class`.
4. Run `python3 -I tools/test-fleetcheck-table.py`. It fails when a run line
   has no entry, when an entry has no run line and when an entry breaks a rule
   that its docstring names.

To narrow a slow check, one whose run line is in `longest_first` or
`serial_class`, to the files that it reads:

1. The check must be a Python test file. Change its run line, its entry in
   that array and its workflow step to
   `python3 -I tools/test-fleetcheck-table.py tools/test-<name>.py`, followed
   by its class names when it runs in parts, and give the entry that command.
2. Add a `[[kind]]` whose `globs` name the test file and each file that it
   reads, each a plain path or `FOLDER/**`, and name that kind in the entry.
3. Run that line. It runs the test once and fails when the test fails, and
   when the test opens a file or lists a folder outside the kind, or starts a
   program outside the list of the guard. Read the docstring of the guard for
   what it cannot see before relying on a narrowed entry.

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
