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
`.claude/settings.json` and the local marketplace at `plugin/`. The plugin registers 32
hooks: 12 orchestrator hooks and 20 others. The refresh to pack commit 9d249b47 added 9 of
them: 2 orchestrator hooks (`orch_lease_heartbeat_post` and `orch_lease_heartbeat_stop`) and
7 others (`clock_inject_failure`, `clock_inject_post`, `git_stash_ref`, `inline_errexit`,
`pgrep_self_match`, `review_dispatch_pin` and `review_workdir_hold`). The 2 clock hooks refuse
nothing: by the hook source, `clock_inject_post` (PostToolUse) and `clock_inject_failure`
(PostToolUseFailure) each add 1 context line holding the host clock read at that hook event,
after a tool call that ran; a call refused before it runs gets no reading, and the reading goes
stale as time passes. `gensrc_guard` was armed by authoring `.aiqt/gensrc.json` (PR #156),
which lists this repository's 5 generated artefacts (the sitemap, `site/_redirects`, the 2
portable texts and `tools/portable-text-skill-source.sha256`), and
since that refresh it also watches Bash commands as well as Write and Edit calls.
`write_scope_guard` remains partly armed: without its per-slice `write-scope.json`
declaration, and with no committed `.aiqt/frozen.json` floor, its slice confinement and
frozen-floor denial are un-armed, but its structural cross-repository and nested-repository
write denial stays active. That denial now exempts 1 declared companion store: the
orchestration registry below names `/opt/cleanlanguage/private`, the durable record store,
so a guarded-tool write into that store, by a path that the hooks read as absolute, is permitted
and audited rather than denied (`absolute_paths` denies any other path, and a write to 1 of the
store's own 2 orchestration registry files is denied), while a
guarded-tool write to any other outside repository is still denied.

`git_discard` (prsunc) is not registered. By a maintainer decision, made after the hook
misfired, its entry was removed from
`plugin/aiqt-guardrails-hooks/hooks/hooks.json` until a guardrails pack with a fixed hook ships;
every other hook stays registered, and the 2026-12-10 note in `.aiqt/pin.toml` records how to
re-wire it. Its handler
stays in the vendored `aiqt_hooks.py` and its rule stays in the rule corpus, so the rule
preserve-uncommitted-work is advisory only here. No registered hook now judges a git command for
whether it discards uncommitted work, or takes a recovery snapshot under `refs/aiqt-recovery/`
before one, such as `git reset --hard`, `git checkout -- <path>`, `git restore <path>`, `git rm`,
`git clean` or `git stash drop`. The same handler was also the only one that denied a
`git reset --soft`, `--mixed` or no-mode reset to a commit that is not an ancestor of HEAD
(rule brnrot), so a reset of a branch onto a newer main now goes ahead, and the next commit can
revert every change that main made in between. It also judged a stash drop, clear or export, a
`checkout -B` or `switch -C` that overwrites a branch ref, a forced branch delete, rename, copy
or reset, and a delete of remote-tracking branches; and it denied a `git clean` that would remove
ignored files or a nested repository, a lossy verb or reset under a redirected or ambient
repository binding (rule expbnd), which `git_explicit_binding` only notes, an unparseable command
that names git and a lossy verb, `-p` or `--patch` on checkout, restore, reset or stash (patch
mode runs the configured `interactive.diffFilter` program), and an unvetted option such as
`git grep -O` or `git log --output=<path>` inside a command that names a lossy verb. No
registered hook judges these now, though `branch_root`, `gate_weakening` and `protected_line`
still deny a git alias defined on the command line. Where this file reports a denial by
`git_discard` below, it records a run made while the hook was registered.

`commit_identity` (cmtidn) denies a git command whose tokens attribute a commit to a
recognized AI identity, Claude, Anthropic, OpenAI, Codex, Copilot, or Gemini among them, as
author, committer, or co-author, whether in a `Co-Authored-By` trailer, an `--author` value, a
`GIT_AUTHOR` or `GIT_COMMITTER` assignment, or a `user.name` or `user.email` config set. A
detected identity is denied absolutely, with no escape hatch. Detection scans the command
itself: it ignores an AI product name in an ordinary commit message, and it does not inspect an
identity already inherited from existing git config, so a session configures a human commit
identity rather than relying on the scan alone. This repository requires the same for Claude in
its [root `CLAUDE.md`](../CLAUDE.md): Jeff Posluns is the commit author, with no Claude
co-author or session trailer.

A minimal orchestration registry (`.aiqt/orchestration.json`, version 1) arms part of the
orchestrator suite. It declares `companion_stores`, `record`, `lease`, `state_dir`, and an
empty `dispatch_tools`. 2 of the 12 orchestrator hooks deny on the presence of the registry
alone: `orch_truncation_guard` and `orch_untracked_wait_loop`.
These deny an untracked background detach (a bare `&`), a truncated background capture (a
background dispatch piped into `head` or `tail`), and a backgrounded poll loop.
`orch_truncation_guard` also denies, in every session, a Bash call whose payload it cannot
read or whose working directory it cannot walk. How the detach scan reads here-document
bodies and quotes comes from the decision-table run for pull request 275 that a maintainer
decision asked for, over 256 named forms (table sha256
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
the run that the maintainer decision asked for and 15 of the forms added after review;
the pull request 275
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
by `bash` that holds `coproc true` or `setsid sleep 100` and no `&`. Neither denies a body run by
`sh` that holds
`setsid true`, a `python3 -I -` here-document with an `&` or an apostrophe inside a
double-quoted Python string, under either delimiter, with or without a `2>&1` on its line or
after it, or a `perl` body with an `&` inside a Perl string. Outside both decision-table runs,
`sh -c 'sleep 100 &'`, which starts a background job, was observed to get no decision from the
refreshed hook: none of its Bash handlers decides it. It is not a form of either run, and no
authorization is claimed for it.

The maintainer decision that asked for the run accepted the pack's decisions verbatim and
named the list, by class, of every form of the run that the refreshed hook no longer denies, in
the pull request 275 description, as the recorded authorization for those forms. A further
maintainer decision extends that authorization to the 15 forms that were added to the run
after review, from the third review's run. 2 earlier maintainer decisions had
already authorized 4 of the forms, all `cat > file` writes. Any form Maintainer Prime later
objects to goes to guardrails as a seed. Against the earlier pin of this change,
730c039b, the run of the first 256 forms moved 13 rows from deny to no decision, all data
here-documents written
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
That run was made while `git_discard` was registered; `gate_weakening` by itself still denies
each of the 5, as `tools/test-gate-weakening-probes.py` shows.
`review_workdir_hold` can also deny a probe when it cannot probe the git identity of a
directory that the probe names (below). In the decision-table run, `gate_weakening` also denied 4
further
write-then-run commit forms that the hook before the refresh did not decide: a script written
by `tee` from a here-document and
run with bash, a script written by `echo` and run with bash, a here-document script run with
`source`, and a here-document script made executable with `chmod +x` and run by its path. It
does not deny every write-then-run commit that skips hooks. In hook runs on a branch and on a
detached HEAD, a script written under a quoted delimiter that runs
`git -c core.hooksPath=/dev/null commit` (or `/var/empty`), and a script decoded from base64
and then run with bash, got no decision from any of the 18 Bash handlers that stay registered,
nor from `git_discard`, when the script's
path was absolute and git could probe the git identity of the directory that it names, inside
the work tree or outside any repository alike. `git_discard` (prsunc) denied the
core.hooksPath script, on either HEAD and wherever its path pointed, when the command text also
held a word that it reads as a git verb that can lose work, such as `branch`, `clean` or
`reset` in a directory name of the path, since a heredoc and a redirection to a script are
outside its closed allowlist grammar; it did not decide the base64 script, whose command text
holds no git word. The core.hooksPath denial by `git_discard` was observed while it was
registered and no longer happens. When git could not probe the directory, for a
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
the refresh did not decide and the refreshed hook denies. 4 are the detached-HEAD commits above
(`git commit -m`,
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
- `branch_root`, `gate_weakening` and `protected_line` each deny (and `git_discard`, while it
  was registered, denied) a git alias
  defined on the command line (`git -c alias.c='commit --no-verify' c` and
  `git -c alias.s=status s`) and `git -C $D log`; `gate_weakening` denies `git -C "$D" log`;
- `gate_weakening` denies the 5 probes and the 4 further write-then-run forms above;
  `git_discard`, while it was registered, also denied probe 1, and `protected_line` also denies
  probe 4 (probes 4 and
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
write-then-run commits with `--no-verify` or `-n`; and `git_discard`, while it was registered,
denied `git reset --hard && git clean -fd`, and the record names no other handler for it.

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
not write, it reads the record as `"attended-autonomous"`, never as `"unattended"`, under
Maintainer Prime's decision of 2026-11-07 adopting lab_infra's rule FLEET-05, and allows the question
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

The PreToolUse hook `.claude/hooks/helper_conventions_guard.py` is registered in
`.claude/settings.json` for the Bash matcher with `python3 -I` and a timeout of 10 seconds. It is a
Bash guard for 4 helper conventions: dispatch capture read, pristine execution, bundles Bash write
and console diff. The check is best-effort and lexical, so it over-denies and under-denies. The case
labels of `tools/test-helper-conventions-guard.py` are the authority for what the guard denies and
allows; the generated section below is rendered from them.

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

Form 1 has 2 exemptions. The first is the feed example, `tail -n +2` of a capture piped into a
filter. The second is the dispatch write allow list: a command is exempt from form 1 only when its
whole text, as received and before normalization, is a dispatch write of the exact shape of case
368. The shape is closed, and its parts stand in this order: 1 optional leading segment from the
fixed reader list, which holds only `cat /proc/loadavg`, ended by a semicolon; `cd
/opt/cleanlanguage/tmp` and the and-list sign; 1 optional environment prefix of 2 assignments,
`ORCH_WORKER_TIMEOUT` with a whole number of minutes from 1 to 320, with no leading 0, and the
letter m, then `ORCH_CAPACITY_WAIT_SECS=7200`; `orch-verify` with 1 of the 2 family words `claude`
and `codex`; the brief `/opt/cleanlanguage/tmp/NAME-brief.txt`; the export folder
`/opt/cleanlanguage/tmp/qa-exports/NAME`; the 2 options of the family word, `--expensive
--exclude-api-seats` for the first and `--model google/gemini-4-carbon --openrouter-seats-only` for
the second; `--brief-verdict` 2 times, with `PASS` then `FAIL` or with the done and partial words in
capitals, in that order; then exactly 1 stdout redirect, a bare redirect sign, into
`/opt/cleanlanguage/tmp/dispatch-NAME.out` and 1 stderr redirect, on descriptor 2, into
`/opt/cleanlanguage/tmp/d-NAME.log`. The shape enforces no role: the guard takes each of the 2
family words with each of the 2 verdict pairs (cases 368, 470, 471 and 533). The limit of 320
minutes is the
dispatcher's own: `orch-verify` refuses a longer timeout, its hard cap of 330 minutes less a margin
of 10, and exits before any dispatch, so a change of the limit there needs a change of the range
here (cases 512 to 514). The environment prefix is optional by choice, not from the recorded use, in
which every dispatch holds it: a dispatch without the prefix is a form that the dispatcher accepts,
which no case shows, since no test runs the dispatcher. The guard lets such a text pass (case 472).
NAME is the same word in the brief, the export folder, the capture and the log: no place may hold
another name (cases 461, 475 and 515 to 517), a longer name that starts with it (cases 476, 508, 518
and 519) or ends with it (cases 520 to 523), or another letter case of it (cases 496 and 524 to
526). This makes the exempt set smaller than the recorded use, in which the brief and export names
may differ from the capture name: such a dispatch is judged as it was before the allow list, so it
stays denied behind the load read (case 461). Without the load read it stays allowed (case 536),
unless its export folder has the name of a listed reader word, such as `cat`: then it stays denied
(case 551). Each name holds ASCII letters, digits and hyphens and starts with a letter or a digit
(cases 527 to 532), and exactly 1 space parts the words. The shape holds no other family word,
option, option value, verdict word or environment assignment, no other redirect, no descriptor
number but 2, no quote, no expansion sign, no backslash, no glob, no here string, no pipe and no
further segment, and each word keeps its letter case (cases 495 and 506). Every other command is
judged as it was before the allow list: a capture word anywhere in the text, with a listed reader, a
wc list read or a find list read, is denied, unless the text is the feed example of the first
exemption. So a capture named only as a redirect target stays denied beside a reader of `/dev/fd/N`,
`/dev/stdin`, `/dev/stderr` or `/proc/self/fd/N` (cases 382 to 391), beside a tee into a stream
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
shape without the load read was allowed then, unless its name was a listed reader word:
cases 459 and 474 were denied then and are allowed now. A bare truncation of a capture, the colon
command with a redirect into it, is allowed as it was, a scope limit that a KNOWN_RESIDUAL case pins
too (case 535). Beside these, 4 limits hold: NAME has no length limit of its own (case 464);
`orch-verify` is a bare word, so the shell decides which program runs; a dispatch under the name of
one that still runs empties its capture while it is written; and the text shows neither a link nor
the origin of a file: the shell empties a file at the capture or log path whoever left it, empties
the target of either path that is a symbolic link, and can make the target of a link that points to
nothing. All 4 were possible before the allow list as well, in the shape without the load read,
unless the name was a listed reader word.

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

`dist/` is ignored by `.gitignore`, so the bundles folder exists only in a working checkout, and the
guard matches its path as text. The suite runs in `tools/run_all_checks.sh` and the
orchestration-registry workflow.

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

One caution: a malformed (`bad`) registry is fail-safe for the write path (`companion_stores`
empties, so cross-repository writes deny), but the scope-gated guards do not react to it
uniformly. `orch_stop_guard` fails open with a warning; `orch_dispatch_ledger` silently allows
without recording; and `orch_yield_tool` fails closed, denying a scheduling call, so a
malformed registry blocks scheduling immediately, even with no `lease` or `mode`. To keep a
corrupt registry from reaching a session, `tools/check-orchestration-registry.py` (run by the
Orchestration registry workflow) rejects a structurally invalid `.aiqt/orchestration.json`
before it lands. Stage 2 of the orchestration adoption, which arms the rest of the suite, is
deferred and
relies on that gate. It is planned as 2 pull requests. The first extends the gate to
validate the stage-2 keys (`enumerator`, `yield_tools`, `mode`, `staleness`, `escape`,
`attestations`, and `mistakes_register`) and adds the AEI backlog enumerator, the backlog
migration tool, the orchestration doctor, and their tests, with no registry change. The second
declares those keys, `attestations` and
`mistakes_register` only if Maintainer Prime adopts them, while the escape sentinel stays in
place, so the enumerator first runs in shadow; the sentinel is removed only after that shadow
period and an acknowledged notice to lab_infra. `truth` has no reader in the vendored hook and
stays rejected. A value review flagged 3 past incidents that `orch_dispatch_ledger`,
`orch_truncation_guard`, and `orch_resume_audit` would mechanically prevent.
