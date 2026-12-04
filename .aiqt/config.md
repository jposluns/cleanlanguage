# AIQT Guardrails adoption config

Adopter-owned. The pack updater does not overwrite this file. See `.aiqt/pin.toml`
for provenance and the adopted version.

## Profile

Active condition set: `always`, `tools-retrieval`, `writes-code`, `agent-harness`,
`multi-agent`; `personal-data` off. Equivalent to the Coding profile plus
`agent-harness` and `multi-agent`, since this repository is maintained with Claude
Code and a multi-agent orchestrator (worker dispatch, a concurrency lease, a durable
handoff store, attended-autonomous and sometimes unattended operation).

## Active rule set

107 of 126 rules auto-load under `.claude/rules/aiqt/` and `.claude/rules/security/`.
The full 126-rule corpus is vendored as reference under `.aiqt/core/rules/`.

Excluded (19), grouped by exclusion reason (not by the rules' AIQT facet; for example
log-redaction is a SECI rule listed here for its personal-data subject). Full per-rule
reasoning is in the codex applicability assessment in the durable store.

- No application-code surface (9): authentication, authorization, federated-identity-flow,
  key-management, least-privilege-retrieval, symlink-resolution, ssrf-prevention,
  session-token-management, file-upload-handling.
- No end-user personal data in scope (5): data-minimization, data-residency-retention,
  purpose-limitation, log-redaction, synthetic-fixture-data.
- No shared-claim-pool surface (1): atomic-claim-from-pool. Judgement call: this repository
  dispatches workers concurrently, which is arguably a shared pool, but the orchestrator holds
  a single session lease and does not implement atomic pool claiming in its own code. Re-include
  if it gains a shared claim pool.
- Low value for a small content repository (4): match-surrounding-code, test-hermeticity,
  compatibility-or-migration, minimize-dependencies.

Basis: an expensive codex applicability assessment and a fable value ranking, both
2026-09-05, preserved in the durable store.

## Hooks

The AIQT Guardrails hooks plugin is enabled for dev-time sessions through
`.claude/settings.json` and the local marketplace at `plugin/`. The plugin registers 33
hooks: 12 orchestrator hooks and 21 others. The refresh to pack commit 9d249b47 added 9 of
them: 2 orchestrator hooks (`orch_lease_heartbeat_post` and `orch_lease_heartbeat_stop`) and
7 others (`clock_inject_failure`, `clock_inject_post`, `git_stash_ref`, `inline_errexit`,
`pgrep_self_match`, `review_dispatch_pin` and `review_workdir_hold`). The 2 clock hooks refuse
nothing: by the hook source, `clock_inject_post` (PostToolUse) and `clock_inject_failure`
(PostToolUseFailure) each add 1 context line holding the host clock read at that hook event,
after a tool call that ran; a call refused before it runs gets no reading, and the reading goes
stale as time passes. `gensrc_guard` was armed by authoring `.aiqt/gensrc.json` (PR #156),
which lists this repository's generated artefacts (the sitemap and the portable text), and
since that refresh it also watches Bash commands as well as Write and Edit calls.
`write_scope_guard` remains partly armed: without its per-slice `write-scope.json`
declaration, and with no committed `.aiqt/frozen.json` floor, its slice confinement and
frozen-floor denial are un-armed, but its structural cross-repository and nested-repository
write denial stays active. That denial now exempts 1 declared companion store: the
orchestration registry below names `/opt/cleanlanguage/private`, the durable record store,
so a guarded-tool write into that store is permitted and audited rather than denied, while a
guarded-tool write to any other outside repository is still denied.

`commit_identity` (cmtidn) denies a git command whose tokens attribute a commit to a
recognized AI identity, Claude, Anthropic, OpenAI, Codex, Copilot, or Gemini among them, as
author, committer, or co-author, whether in a `Co-Authored-By` trailer, an `--author` value, a
`GIT_AUTHOR` or `GIT_COMMITTER` assignment, or a `user.name` or `user.email` config set. A
detected identity is denied absolutely, with no escape hatch. Detection scans the command
itself: it ignores an AI product name in an ordinary commit message, and it does not inspect an
identity already inherited from existing git config, so a session configures a human commit
identity rather than relying on the scan alone. This repository requires the same for Claude in
its [root `CLAUDE.md`](../CLAUDE.md): the maintainer is the sole author, with no Claude
co-author or session trailer.

A minimal orchestration registry (`.aiqt/orchestration.json`, version 1) arms part of the
orchestrator suite. It declares `companion_stores`, `record`, `lease`, `state_dir`, and an
empty `dispatch_tools`. 2 of the 12 orchestrator hooks deny on the presence of the registry
alone: `orch_truncation_guard` and `orch_untracked_wait_loop`.
These deny an untracked background detach (a bare `&`), a truncated background capture (a
background dispatch piped into `head` or `tail`), and a backgrounded poll loop.
`orch_truncation_guard` also denies, in every session, a Bash call whose payload it cannot
read or whose working directory it cannot walk. How the detach scan reads here-document
bodies and quotes comes from the decision-table run for pull request 275 that maintainer
decision Entry 99 asked for, over 256 named forms (table sha256
f2c518a0d1ee3da56c26f20f4615e9b4103cec8379c1061aba8308c38c07d0a2), and from its extension
after review with the 72 forms that the third review ran. The extended run passed 328 named
forms, in 407 rows of a form and a working directory (326 on a branch, 79 on a detached HEAD,
for each git form, and 2 in a missing directory, for the 2 forms run there), to every Bash
handler of the hook before the refresh and of the refreshed hook (table sha256
ba0f9b6fc7c39d5f57f4cd94f9f906d1d19b4a7b9fe3646ee66106ca89f53a93, class summary sha256
b4870a6ea63388179ee62750e36eae45f54cc4b3ede0cf8670095045f34f829d); forms not named here were
not tried. Through `orch_truncation_guard` the refreshed hook denies:

- a here-document body that a shell runs and that holds a bare `&`: `bash`, `sh`, `bash -s` or
  `sh -s`, directly or piped from `cat`, under a quoted, partly quoted, backslashed or `<<-`
  delimiter, such as `bash <<'EOF'` with `sleep 100 &` in its body, the same through
  `cat <<'EOF' | bash`, and `sh <<'EOF'` with `sleep 100 &` and `wait`;
- a file written by `cat` from a quoted-delimiter body holding `sleep 100 &` and then run with
  `bash` or `source`;
- a bare `&` in a quoted-delimiter body that `tee`, `python3 -I -`, `ruby`, `wc -c`,
  `sed -n 1p` or a bare `> file` redirect reads, and a quoted-delimiter `cat > file` write of
  such a body followed by `ls 2>&1`;
- a bare `&` outside quotes in a body under an unquoted delimiter (`<<EOF`), whatever command
  reads it (the run tried `cat > file`, `python3 -I -` and `bash`);
- an apostrophe that leaves a quote open in a command that also holds an `&` (a bare `&`, a
  `2>&1` or an `&&`), unless the whole command is a plain `cat > file` or `cat >> file` write
  under `<<'EOF'` or `<<"EOF"`: the run denied such a write under `<<EOF` or `<<\EOF`,
  `cat <<'EOF' | tee file` and `tee file <<"EOF"` with `it's a & b` in the body, a
  quoted-delimiter write of `it's` followed by `ls 2>&1`, and `echo it's # a & b`;
- an apostrophe in a command that also holds, outside the here-document body, a word that can
  start a background job without an `&`: a quoted-delimiter write of `it's` followed by
  `setsid true`, or by `.` running the written file.

The refreshed hook does not deny the following forms, which the hook before the refresh denied
through `orch_truncation_guard` (80 rows of the extended run, 57 distinct commands: 65 rows of
the run that Entry 99 asked for and 15 of the forms added after review; the pull request 275
description lists every form id by class):

- a here-document of data written by `cat` (to a file, appended or to standard output), by
  `tee` or by a bare `> file` redirect, or read by a `while read` loop, whose body holds an
  apostrophe (for a `cat` write, also
  an unterminated double quote), including an apostrophe beside a word that can start a
  background job (`coproc`, `disown`, `eval`, `setsid`, `source`, `.`, `<<<` or `<(`), and
  such a `cat` write followed by `echo done`;
- a `cat` write whose body, under `<<'EOF'` or `<<"EOF"`, holds an ampersand in data
  (`a & b`), with or without an apostrophe, including 2 such writes in 1 command, and, with no
  apostrophe, the same under `<<\EOF`;
- a `cat` to standard output whose body under `<<'EOF'` holds an ampersand in data (`a & b`)
  and no apostrophe; with an apostrophe as well, under `<<'EOF'` or `<<"EOF"`, the run shows
  it denied (above);
- `python3 -I -` with `print('it\'s')` in a quoted-delimiter body;
- a body run by `bash` or `sh` that leaves a quote open and holds no `&`: `bash <<'EOF'` with
  `echo "unfinished` or `echo 'unfinished`, `bash <<'EOF'` or `bash <<EOF` with `echo it's`,
  and `sh <<'EOF'` with `echo it's`;
- a command with an open quote and no here-document: `echo it's`, `echo "unfinished`,
  `echo 'unfinished` and `echo "it`.

None of these 80 rows starts a command in the background. Neither hook denies these forms of
the extended run, each of which starts a background job: `bash -c "$(cat <<'EOF' ... EOF)"` and
`out="$(bash <<'EOF' ... EOF)"` with `sleep 100 &` in the body, `bash <<< 'sleep 100 &'`,
`bash -c 'sleep 100 &'`, a script written by `printf 'sleep 100 &\n'` and then run with `bash`
or `sh`, a `python3 -` here-document whose body runs `os.system('sleep 100 &')`, and a body run
by `bash` that holds `coproc true` or `setsid sleep 100` and no `&`. Neither denies a body run by `sh` that holds
`setsid true`, a `python3 -I -` here-document with an `&` or an apostrophe inside a
double-quoted Python string, under either delimiter, with or without a `2>&1` on its line or
after it, or a `perl` body with an `&` inside a Perl string. Outside both decision-table runs,
`sh -c 'sleep 100 &'`, which starts a background job, was observed to get no decision from the
refreshed hook: none of its Bash handlers decides it. It is not a form of either run, and no
authorization is claimed for it.

Maintainer decision Entry 99 accepted the pack's decisions verbatim and named the list, by
class, of every form of the run it asked for that the refreshed hook no longer denies, in the
pull request 275 description, as the recorded authorization for those forms. The 15 forms
that were added to the run after review, from the third review's run, are covered by Entry 99
as well (maintainer decision Entry 126). Maintainer decisions Entry 59 and Entry 62 had
already authorized 4 of the forms, all `cat > file` writes. Any form the maintainer later
objects to goes to guardrails as a seed. Against the earlier pin of this change,
730c039b, the run of the first 256 forms moved 13 rows from deny to no decision, all data here-documents written
by `cat` whose body holds an apostrophe beside a word that can start a background job, and 40
rows from no decision to deny: the bodies that a shell runs, the write-then-run detach forms,
and the `tee`, `python3 -I -`, other-reader and `cat` write with `ls 2>&1` forms with a bare
`&` in a quoted-delimiter body. No form that starts a command in the background moved from
deny to no decision. Write multi-line content through the Write or Edit tool (which these Bash
guards never see) or through `printf` when the body carries such characters.

`gate_weakening` (gatdis) denies the 5 write-then-run commit probes that
`tools/test-gate-weakening-probes.py` holds: a script written by a here-document or by
`printf` that runs `git commit --no-verify` or `git commit -n`, then run with bash, sh or
python3. Other handlers deny some of them as well. In a recorded run of the probes whose hook
process could read every path that they name, the refreshed hook denied probe 1 through
`gate_weakening` and `git_discard`, probes 2, 3 and 5 through `gate_weakening` alone, and
probe 4 through `gate_weakening` and `protected_line`; probes 4 and 5 ran on a branch only.
`review_workdir_hold` can also deny a probe when it cannot probe the git identity of a
directory that the probe names (below). In the decision-table run, `gate_weakening` also denied 4 further
write-then-run commit forms that the hook before the refresh did not decide: a script written
by `tee` from a here-document and
run with bash, a script written by `echo` and run with bash, a here-document script run with
`source`, and a here-document script made executable with `chmod +x` and run by its path. It
does not deny every write-then-run commit that skips hooks. In hook runs on a branch and on a
detached HEAD, a script written under a quoted delimiter that runs
`git -c core.hooksPath=/dev/null commit` (or `/var/empty`), and a script decoded from base64
and then run with bash, got no decision from any of the 19 Bash handlers when the script's
path was absolute and git could probe the git identity of the directory that it names, inside
the work tree or outside any repository alike. `git_discard` (prsunc) denied the
core.hooksPath script, on either HEAD and wherever its path pointed, when the command text also
held a word that it reads as a git verb that can lose work, such as `branch`, `clean` or
`reset` in a directory name of the path, since a heredoc and a redirection to a script are
outside its closed allowlist grammar; it did not decide the base64 script, whose command text
holds no git word. When git could not probe the directory, for a
directory that git cannot enter, `review_workdir_hold` (rvwpin) failed closed and denied the
core.hooksPath script, the only handler that did, and none decided the base64 script. With a
relative script path, `bash_absolute_paths` (abspth)
denied each of these scripts written with `>`, the base64 one included, since `>` is a
truncating redirect to a relative target. Written to a relative path by `>>` or `tee`, each
got no decision, as with an absolute path: the core.hooksPath script appended with
`cat >> FILE <<'EOF'` or written with `cat <<'EOF' | tee FILE > /dev/null`, and the base64
script written with `base64 -d >> FILE` or `base64 -d | tee FILE > /dev/null`. The direct
`git -c core.hooksPath=/dev/null commit` and
`echo --no-verify | xargs git commit` forms get no decision from `gate_weakening`, as before
the refresh; in runs on a branch and on a detached HEAD, `protected_line` (artbr1) denied
both as a segment outside its commit grammar, which the hook before the refresh did not.

Since the refresh, `protected_line` (artbr1) denies a Bash `git commit` on a detached HEAD,
with the reason "Git or filesystem probe did not succeed cleanly", where the hook before the
refresh gave no decision: its probe of the branch that HEAD names fails when HEAD names none.

Over its first 256 forms, the decision-table run found 39 distinct forms that the hook before
the refresh did not decide and the refreshed hook denies. 4 are the detached-HEAD commits above (`git commit -m`,
`git commit --allow-empty` and `git commit -F` with 2 paths); the other 35:

- `protected_line` (artbr1), on a branch and on a detached HEAD, denies 14 commit forms: the
  2 direct core.hooksPath forms and the xargs form above, `command git commit`,
  `env git commit`, `git -c commit.gpgsign=false commit`, `git --literal-pathspecs commit`,
  `git -C . commit`, `git status && git commit`, `echo ready && git commit`,
  `git commit -m probe && echo done` and a commit with its output redirected to a file, as a
  segment outside its commit grammar; `git commit -m probe; true`, as not an uninterrupted
  `&&` chain; and `git commit -m $'probe'`, for its ANSI-C quoting. `gate_weakening` also
  denies the redirected and the `$'probe'` forms. On a detached HEAD only, it also denies
  `git commit --amend --no-edit`, `git commit -am probe` and `true && git commit -m probe`;
- `protected_line` denies ANSI-C or locale quoting in a command with no git word:
  `printf '%s\n' $'hello'`, `printf $'a\nb'`, `echo $'hello'` and `echo $"hello"`;
- `branch_root`, `gate_weakening`, `git_discard` and `protected_line` each deny a git alias
  defined on the command line (`git -c alias.c='commit --no-verify' c` and
  `git -c alias.s=status s`) and `git -C $D log`; `gate_weakening` denies `git -C "$D" log`;
- `gate_weakening` denies the 5 probes and the 4 further write-then-run forms above;
  `git_discard` also denies probe 1, and `protected_line` also denies probe 4 (probes 4 and
  5 ran on a branch only);
  `review_workdir_hold` fails closed when it cannot probe the git identity of a directory
  that an absolute path in the command names, so it can also deny a probe: in the extended
  run of 328 forms it denied probe 1 that way, and in the run of the first 256 forms it did
  not;
- `orch_truncation_guard` denies a Bash call whose working directory does not exist.

In the extended run, the 72 forms that the third review ran add 15 such rows: `protected_line` denies
`git -c core.hooksPath=/dev/null commit -m x`, a commit message holding an apostrophe on a
detached HEAD, and a script written under an unquoted delimiter that runs
`git -c core.hooksPath=/var/empty commit` with `sh`; `gate_weakening` denies 4 more
write-then-run commits with `--no-verify` or `-n`; and `git_discard` denies
`git reset --hard && git clean -fd`.

In 10 further forms of the first 256 both hooks deny and the denying handlers differ, most
often because `protected_line` joins them; the forms of the third review add 3 such rows, where
`protected_line` joins `gate_weakening` on a detached HEAD.

The declared `lease` makes scope live: while the lease file is present, non-empty, and
fresh, every session whose working directory resolves to this checkout and which can
reach the lease file
is in scope, so the scope-gated hooks fire. `orch_dispatch_ledger` records each background
launch in `dispatch-ledger.jsonl`, and `orch_prompt_stamp` stamps each human prompt in
`turn-state.json`, both under `state_dir`. `orch_stop_guard` and `orch_teammate_idle` share
1 decision core. With no AEI enumerator declared, a turn-end Stop in scope is denied on
`NO_ENUMERATOR` unless the operator escape sentinel `ESCAPE-ALLOW-YIELD` in `state_dir`
releases it; on the maintainer host that sentinel is a root-owned file (observed 2026-10-29),
and each release is logged as an operator escape event. The denial has 2 further exits.
It is bounded: after 2 denials since the last human prompt (the loop bound), or when the
Stop event reports that a stop hook is already active, the Stop is allowed with the
unresolved items reported as findings, and the forced exit is recorded for the next resume
audit while open work remains or the backlog is not enumerable. An unreadable denial counter
counts as the bound reached. If the denial counter cannot be saved to `turn-state.json`, the
guard fails open instead: it allows the Stop with a warning, since an unsaved counter could
never reach the bound. `orch_yield_tool` is in scope but
finds no `yield_tools` roster, so it allows every scheduling call as out of roster.
`orch_ask_guard` denies only in `unattended` mode; no `mode` record is declared, so it allows
every question and, when it can resolve the repository and read a usable registry, tries to
append a fail-open audit event, an append that is best effort; otherwise it returns without
logging. `orch_resume_audit` reads the registry at every
SessionStart and writes `resume-barrier.json` under `state_dir`, arming the barrier only when
it finds divergence; while a barrier is armed, `orch_resume_barrier` surfaces a one-time
warning on a mutation outside the record surfaces and blocks nothing. The refreshed hook writes
the barrier to a new temporary file and replaces the old file with it, so each audit gives the
barrier the mode of a new file in `state_dir`, not the mode of the file it replaces: 0666 less the
umask, or, where `state_dir` has a default ACL, the mode that the ACL gives a new file. Without
such an ACL, a barrier restricted to 0600 is 0644 after an audit under umask 022, and so readable
by every user who can reach `state_dir`. The writer, `_orch_barrier_write`, is the
pack's and is not edited here; until a re-vendored hook keeps the mode, the permissions of
`state_dir` and the directories above it, not those of the barrier file, decide who can read it.

The host's operating-mode file is JSON. The refreshed `orch_ask_guard` can read a JSON mode
record of that form, an object whose keys are `mode` and, optionally, `phase`, `set_by` and
`set_at` (`_orch_mode_object_ok` in the vendored hook; `tools/test-orch-stage2-hooks.py` tests it on
a file in a temporary tree), but this repository's registry declares no `mode` record, so the hook
never reads the host's file, and this repository adds its own guard for AskUserQuestion. The
docstring of the vendored `orch_ask_guard` still says that a JSON marker must hold `mode` alone;
its reader accepts the record above, and the docstring is upstream's to correct, since the
vendored hook is not edited here. `.claude/hooks/ask_mode_guard.py`, registered in
`.claude/settings.json`, reads `/opt/orch-operator/operating-mode`, a JSON object whose `"mode"`
member holds 1 mode for the whole host. The guard takes 2 values from the file's only writer,
the host's `orch-set-mode`, which the operator runs through `orchmod` and which accepts exactly
`"attended-autonomous"` (`orchmod aa`) and `"unattended"` (`orchmod ua`); a change to that list is
a change to this guard. It allows a question when `"mode"` is exactly `"attended-autonomous"`,
and in 1 other case: when `"mode"` is exactly `"attended"`, a legacy value that the writer does
not write, it reads the record as `"attended-autonomous"`, never as `"unattended"`, under the
maintainer's decision of 2026-11-07 adopting lab_infra's rule FLEET-05, and allows the question
with 1 warning that names the file and `"attended-autonomous"`. It denies,
naming the cause, when the hook payload has no string `tool_name`; when `/opt/orch-operator`
itself is absent, since the host then declares no operating-mode and removing that root-owned
directory must not disarm the guard, and that deny names the operator's remedy, which is to create
the directory, owned by root, writable by neither its group nor others, and searchable by the
session's user, for example with mode 0755, to run `orchmod aa`, and to let the session's user
read the mode file in it;
when `lstat` on `/opt/orch-operator`, which does not follow a symlink there, fails for any other
reason, such as a path component that is a regular file; when `/opt/orch-operator` itself is a
symlink, is not a directory, is not owned by uid 0, or is writable by its group or by others; when
the file is missing while `/opt/orch-operator` exists, unreadable, a symlink, on a path that holds
a symlink loop or too many symlinks, not a regular file, not owned by uid 0, writable by its group
or by others, over 4096 bytes, not strict UTF-8, not 1 JSON object, or holding a duplicate key;
when `"mode"` is absent, not a string, `"unattended"`, or any other value, including a case or
spacing variant of `"attended-autonomous"`, `"attended"`, or `"unattended"`; and when
the guard raises an exception before it prints its verdict. The `"unattended"` deny names the
remedy: the operator runs `orchmod aa`, since the file is root-owned and `orch-set-mode` writes it.
Every deny reason carries the record-and-continue instruction that `orch_ask_guard` gives, but
the guard writes no `pending-asks.jsonl` row. `tools/test-ask-mode-guard.py`, run by the
Orchestration registry workflow, tests it against files and directories that it creates under a
temporary directory, with 2 exceptions: the device case puts the mode file below `/dev/null`,
and the 2 owner rename cases have the guard open a readable file that another uid owns, the first
suitable one among `/etc/passwd`, `/etc/group`, `/etc/hosts` and the Python interpreter, or, run
as root, a file that they create and give to uid 65534. The guard stays as a second layer if the
registry later declares a `mode` record that points `orch_ask_guard` at the host's file, under the
adopted defence-in-depth default. Residual: the guard covers only AskUserQuestion calls in sessions
that load this checkout's `.claude/settings.json`; it does not cover other checkouts,
other repositories, or non-Claude worker families; a session that can edit the guard or
`.claude/settings.json` can disarm it, and the edit shows in review only once it is committed; a
settings file that the repository does not track, such as `.claude/settings.local.json`, which
`.gitignore` ignores, or a user settings file outside the checkout, never shows in review, and
nothing in this repository shows or tests whether such a file can disable or override this hook;
on a host where `/opt/orch-operator` is absent, every AskUserQuestion call is denied with the
record-and-continue instruction; the guard trusts root, and it does not check `/opt` or any
directory above `/opt/orch-operator`: it checks `/opt/orch-operator` by path before it opens the
file, so whoever can write `/opt` can replace `/opt/orch-operator`, including between that check
and the open, and root controls the decision only while only root can write those directories;
the file holds 1 mode for the
whole host, so a session with the operator present is blocked while the host says unattended; the
4096-byte bound limits size, not time: the `lstat` of `/opt/orch-operator`, the open of whatever is
at the file's path, including a device node, which the guard opens before it checks for a regular
file, and the read of a regular file can each block, and each is bounded only by the hook's
10-second timeout, and the tests do not show what Claude Code does with the call when that timeout
expires; the guard's fail-closed handler covers only its argument parse, payload read and decision,
so before that handler runs the outcome depends on how the hook process ends: when `python3 -I`
cannot open the script, for example because the file is missing, it exits 2, which Claude Code's
hook contract treats as blocking for PreToolUse, so every AskUserQuestion call would be blocked, in
any mode, without the record-and-continue instruction, and if the hook process cannot start, such
as when `python3` is not on the hook shell's `PATH` (exit 127), is killed by a signal, or fails
while it writes its verdict, it ends without a complete verdict and with a status other than 0 or
2, which the contract treats as a non-blocking error, so the question would go through; both
outcomes are what the contract says, not something the tests observe; the legacy warning repeats
on every question while a usable record holds `"attended"`, since the guard keeps no state and
writes no file, and a session without root cannot rewrite the root-owned record; the operator runs
`orchmod aa` to rewrite it as `"attended-autonomous"`; the tests check only the warning the guard
prints, not whether Claude Code shows it to the user or to the model; and while the registry
declares no `mode` record, `orch_ask_guard` allows every question and, when it can resolve the
repository and read a usable registry, tries to append a fail-open audit event, an append that is
best effort.

The repository's second PreToolUse hook, `.claude/hooks/helper_conventions_guard.py`, is
registered in `.claude/settings.json` for the Bash matcher with `python3 -I` and a timeout of 10
seconds. It enforces 4 helper conventions by matching the Bash command text: a dispatch capture's
line 1 is withheld from direct reads (allowed alternative: feed the capture from `tail -n +2`); a
pristine copy is never executed in place (allowed alternative: copy the script out of pristine
before you run it); bundle files under `dist/edit-scripts/bundles/` are authored only with the
Write tool (allowed alternative: the Write tool, or the Edit tool for an existing file); and every
diff goes to a file (allowed alternative: redirect the diff to a file, or use `diff -q` for a
brief status). Its contract: it denies a Bash command whose text matches 1 of the stated
patterns and passes every other text silently, whatever bash would do with it; a Bash command gets
a deny or a silent allow, and a malformed payload or an internal error denies, fail closed. The
console-diff form covers a gap of the vendored `diff_source_pretool` (rule cnsdif), which covers
git producers only (`plugin/aiqt-guardrails-hooks/hooks/scripts/aiqt_hooks.py`, its
`_is_console_dump` and the silent allow of a standalone diff); the vendored hook is not edited.
The script's docstring states the exact patterns, the decision order, and the running time.
`tools/test-helper-conventions-guard.py`, run by `tools/run_all_checks.sh` and the Orchestration
registry workflow, pins every verdict text whole and representative cases of each accepted gap
class and category below; it does not test the scope limits.
Accepted gaps of the lexical check, stated by mechanism. Over-denies it accepts, stated by class,
each class pinned by representative test cases; the examples in each class illustrate it and do
not exhaust it: the capture-shaped-word over-deny, a capture-shaped word (a CAP match) and a
reader word in the same text, outside the exact feed, for example a find
piped to grep -c that names dispatch-*, grep -c dispatch-x.out on another file, command -v cat on
a capture, or a message or here-document body that names both (cases 23, 85, 86, and 127); the
feed exemption is the exact text tail -n +2 <W> | <rest>, where <W> is 1 feed word, so a feed
path that holds a quote, a backslash, a $, a backquote, or a shell operator also denies, for
example tail -n +2 /opt/cleanlanguage/tmp/"d"/dispatch-x.out | grep -n z or tail -n +2
/opt/cleanlanguage/tmp/dispatch-$ID.out | grep -n X (cases 230 and 50), and no second command
rides in the feed word: tail -n +2
/opt/cleanlanguage/tmp/x;cat</opt/cleanlanguage/tmp/dispatch-x.out | grep -n z is no exact
feed, since a feed word holds no ;, and denies (case 229). The unrun-pristine-word over-deny:
the guard is lexical and does not model bash
execution, so it denies a pristine word in each position its form 2 branches read, whether or not
bash would run the word there: after an interpreter or shell word anywhere in the text and its
option words, for example sh -n pristine/run.sh (case 87); at the command head of any lexical
segment, that is, at the segment start after any NAME=VALUE-shaped words, wherever the split
opens the segment, for example in an inactive branch of control flow (true || pristine/run.sh,
case 182), a function body (case 183), an array (a=(pristine/a.py b), case 184), arithmetic (echo
$((pristine/2)), case 185), a comment (ls # ; pristine/run.sh, case 186), after an
assignment-shaped prefix that bash does not take as an assignment (1=x pristine/run.sh, case
187), or a quoted string or here-document that the split cuts, such as the copy-out python3 -I -c
"import shutil; shutil.copyfile('pristine/a.py', 'work/a.py')", grep -n "x;pristine/a" notes.txt,
or echo "see (pristine/run.sh)" (cases 154, 155, and 156); and at the start of a quoted string,
after a BODY match and an optional ./, for example grep -c 'pristine/run.sh' notes,
grep -c ' pristine/run.sh' notes, or grep -c './"pristine/run.sh"' notes (cases 157, 193, and
194); a pristine word after another word of that string is not read there, so grep -c 'x
pristine/run.sh' notes allows (case 195); where no BODY match stands, as after a --count, a -c1,
a -cU+00E9, or a -U+00E9c (each U+00E9 written here in place of that character), none of them a
body option word, or a -c that opens its segment, no string is read there, so grep --count
'pristine/run.sh' notes, grep -c1 'pristine/run.sh' notes, x;-c 'pristine/run.sh', grep -cU+00E9
'pristine/run.sh' notes, and grep -U+00E9c 'pristine/run.sh' notes allow (cases 202 to 204, 208,
and 209). The split
over-deny stays because a guard that skipped quoted text would let bash -c "x; pristine/run.sh"
through; a copy out of pristine allows when its pristine path stands in none of these positions,
for example cp pristine/a.py work/a.py (case 158) or python3 -I -c "import shutil; src =
'pristine/a.py'; shutil.copyfile(src, 'work/a.py')" (case 159). The bundles-text over-deny, a
bundles path after > anywhere in the text, quoted strings included, for example echo 'see >
dist/edit-scripts/bundles/x' | wc -c (case 91); a write token with an interpreter or awk word
anywhere in the text, for example grep -n write_text on a bundles file beside python3 -V, or echo
awk write_text dist/edit-scripts/bundles/x (cases 90 and 165); a segment holding the word tee
anywhere, a search operand included, and the bundles sequence, for example grep -n tee
dist/edit-scripts/bundles/x.md (case 164); and a segment holding the word sed or perl anywhere, a
search operand included, the bundles sequence, and an in-place option word (such as -ri or
-Mstrict) with no in-place edit, for example perl -Mstrict -ne
'print if /x/' dist/edit-scripts/bundles/x.md or grep -ri perl dist/edit-scripts/bundles/ (cases
142 and 143). The console-diff over-deny: the word diff, or a word ending in /diff, after any
NAME=VALUE-shaped words and any WRAP matches, in either of 2 positions, whether or not bash runs
it there: at the
start of any lexical segment, wherever the split opens it (a quoted string, a here-document, an
inactive branch, an array, or a comment included), or at the start of a quoted string, after
a BODY match; it denies when the text from the form 4 match start to the segment end holds
no form 4 exempting option word directly after whitespace and no stdout redirect whose target,
past any whitespace, quotes, |, or > characters and once runs of / and /./ are collapsed as the
textual-path over-deny states, does not start with /dev or /proc followed by a /, a quote,
whitespace, or the segment end, for example diff -u a b | wc -l, diff a b > /dev/null, diff -u
a b > //dev/null,
diff -u a b > /./dev/null, true || diff a b, true || env FOO=1 diff a b, grep -n "x; diff a"
notes.txt, grep -c "diff a" x, grep -c "  diff a" x, or grep -c 'timeout 5 diff a b' notes
(cases 88, 114, 139, 176, and 196 to 199); where no BODY match stands, as after a --count, a
-c1, or a -cU+00E9, none of them a body option word, or a -c that opens its segment, no string
is read there, so grep --count "diff a" x, grep -c1 "diff a" x, x;-c 'diff a b', and grep
-cU+00E9 "diff a" x allow (cases 205 to 207 and 210); a stdout redirect spelled >& counts as
none, since the scan never reads a > followed by & as a redirect, though bash sends both stdout
and stderr to the file when the target after >& is a file name, for example diff -u a b >&
/opt/cleanlanguage/tmp/x.diff (case 181). The textual-path
over-deny: the guard compares paths as text; it collapses runs of / and /./ but resolves no ..
and follows no link, so a word with a component named pristine still matches when a later ..
leaves that folder (python3 pristine/../work/a.py, case 188), and a stdout redirect target that
starts with /dev or /proc counts as a console target even when a .. leads out of it (diff -u a
b > /dev/../tmp/x.diff, case 189). The option-shaped-word over-deny: PWORD also matches a word
made of an option-shaped name, then pristine/, in every position PWORD is
tried (after an interpreter or shell word and any option words and their values, at a segment's
command head, and after a BODY match and an optional ./), also where the word is not an option
and bash
or the interpreter takes it as a path with no component named pristine, for example python3
+x=pristine/run.py (case 190), the command word -x=pristine/run.sh (case 191), python3
--U+00BC=pristine/a.py with that character in place of its code (case 192), or sh -c
'./--x=pristine/run.sh', where bash runs run.sh from the folder ./--x=pristine (case 200). Each
deny text names
the sanctioned spelling of the convention it guards (feed from tail -n
+2, copy out of pristine, the Write tool, redirect diff output to a file); for a command that an
over-deny catches although it runs no guarded action, such as a grep or echo that only names a
pristine path (cases 155 to 157), that spelling is no rewrite, and the deny text names none.
Under-denies it accepts, stated by category, each
category pinned by representative cases; the examples in each category illustrate it and do not
exhaust it: the expansion under-deny, an expansion that supplies the guarded literal itself, so
that the text never holds it, an alias, shell function, eval, encoding such as base64, or a
program that composes the path through its own file API included (grep x "$CAP", case 92;
P=pristine/a.py; python3 $P, a variable set in an earlier segment and used later, case 93), a
variable that supplies the part of a path before pristine/, such as python3 ${D}pristine/a.py, and
quote removal on a guarded word, a backslash or quotes inside or around it that bash removes
before it runs the word (\diff -u a b, case 166; 'diff' -u a b, case 167; grep x
/opt/cleanlanguage/tmp/dispatch-"a".out, case 168). The name-or-position under-deny, a name or
position outside the patterns: a capture renamed without .out (case 94), a relative path after cd
(cases 140 and 141), .., a symbolic or hard link, a pristine script fed by a < redirect, which
no form 2 branch reads, or a redirect operator directly after the diff word, which DIFFSTART
does not read as a diff word, since it needs whitespace or the segment end after the word
(diff</dev/null a b, case 240). The unlisted-word under-deny, a word outside the word lists:
readers other
than the 6 (tail -n +1 and bare tail on a capture, cases 128 and 129, unless tail is added to the
reader list), python3 -m (case 95), the dot builtin, cp and mv into the bundles folder (case 96),
the write indicators .writelines(, os.replace(, os.rename(, os.symlink(, and os.link(, which the
form 3 write tokens do not match, and a diff behind a brace group or a wrapper word outside form
4's wrapper list, which hides the diff from the segment start. The option-spelling under-deny, an
option spelling the patterns do not list: timeout --signal KILL 5 diff -u a b (case 97), diff
--brx a b (case 98, the --br prefix exemption), and an exempting token that form 4 lets in through
1 of 5 mechanisms, each shown by examples that do not exhaust it: the match scope, since the
exemption is searched from the form 4 match start, never from the diff word, so a listed
wrapper's own -v before the diff word exempts (timeout -v 5 diff -u a b, case 144; env -v diff -u
a b, case 145), and so does a body option word that is also a brief option word (grep -cq "diff
a" x, case 215; sh -Sq 'diff a b', case 216); the single-character lookbehind, which bars only 2
to 9, & and > before a >, so a > that
redirects no stdout yet follows another character exempts, for example a > after a file
descriptor whose last digit is 0 or 1 (diff -u a b 0> /opt/cleanlanguage/tmp/x, case 147; diff -u
a b 10> /opt/cleanlanguage/tmp/x, case 148; 11> and 21> alike), the read-write <> (diff -u a b <>
x, case 150), a named descriptor {fd}> (diff -u a b {fd}> x, case 151), or a backslash-escaped >
(diff -u --label=x\>y a b, case 152); the lexical split, which can cut a redirect's target away so
that the > stands at its segment end, where the /dev and /proc check sees no target, for example a
process substitution (diff -u a b > >(cat), case 149), a $( substitution, or a backquote; a
quoted operand, which the lexical scan does not honour, so a > inside it (diff -u 'a>b' c, case
146) or an exempting option word inside it (diff -u "x -q y" b, case 153) exempts; and the
redirect order, since the scan accepts an
exempting redirect wherever it stands and reads no later redirect, so a later 1>&2 that sends
stdout to the tool's stderr does not undo the exemption (diff a b > x 1>&2, case 239). The
non-Bash-tool under-deny, tools that are not Bash (the Read, Grep, and Glob tools can read a
capture without a Bash command; case 135), a script written now and run later, and an awk -f or
other on-disk program whose guarded writes are never named in the command text. Scope limits, not
pattern gaps, none of them tested by the case table: a diff redirected to a file and then printed
by a second command (diff -u a b > x.diff; cat x.diff) passes form 4 and lands the diff in the
tool result; dist/ is untracked (.gitignore ignores it), so the folder exists only in a working
checkout and the guard matches its path textually; the guard covers only Bash calls in sessions
that load this checkout's .claude/settings.json, not other checkouts, other repositories, or
non-Claude worker families; whether it covers an in-session helper rests on the assumption,
which nothing in this repository tests, that the helper's Bash calls run this checkout's
PreToolUse hooks; a helper's Bash call of a command the guard denies, such as python3
pristine/nonexistent.py, would test it; a session that can edit the guard or
.claude/settings.json can disarm it, and the edit shows in review only once committed; an
untracked settings file such as .claude/settings.local.json, which .gitignore ignores, or a user
settings file outside the checkout, never shows in review, and nothing in this repository tests
whether such a file can disable or override this hook; before main() runs, if python3 -I cannot
open the script it exits 2, which blocks every Bash call, while a start failure or a failure while
writing the verdict that ends with a status other than 0 or 2 is a non-blocking error that lets
the command through; and the tests do not show what Claude Code does with the call when the hook
passes its 10-second timeout: if Claude Code treats a timeout like a non-blocking error, the
command runs, so a timeout is a possible fail-open path, which the length bound (a command text
longer than 1,000,000 characters denies, cases 244 and 245) makes unlikely but does not rule out.

One caution: a malformed (`bad`) registry is fail-safe for the write path (`companion_stores`
empties, so cross-repository writes deny), but the scope-gated guards do not react to it
uniformly. `orch_stop_guard` fails open with a warning; `orch_dispatch_ledger` silently allows
without recording; and `orch_yield_tool` fails closed, denying a scheduling call, so a
malformed registry blocks scheduling immediately, even with no `lease` or `mode`. To keep a
corrupt registry from reaching a session, `tools/check-orchestration-registry.py` (run by the
Orchestration registry workflow) rejects a structurally invalid `.aiqt/orchestration.json`
before it lands. Stage 2 of item 28.2, which arms the rest of the suite, is deferred and
relies on that gate. It is planned as 2 pull requests. The first extends the gate to
validate the stage-2 keys (`enumerator`, `yield_tools`, `mode`, `staleness`, `escape`,
`attestations`, and `mistakes_register`) and adds the AEI backlog enumerator, the backlog
migration tool, the orchestration doctor, and their tests, with no registry change. The second
declares those keys, `attestations` and
`mistakes_register` only if the maintainer adopts them, while the escape sentinel stays in
place, so the enumerator first runs in shadow; the sentinel is removed only after that shadow
period and an acknowledged notice to lab_infra. `truth` has no reader in the vendored hook and
stays rejected. A value review flagged 3 past incidents that `orch_dispatch_ledger`,
`orch_truncation_guard`, and `orch_resume_audit` would mechanically prevent.
