#!/usr/bin/env bash
#
# Runs on this machine the run text of the workflow steps that
# tools/test-run-all-checks.py reads, the steps of the 21 workflows under
# .github/workflows that a pull_request or a push to main triggers, in the order
# of their files and of their steps, a command that an earlier workflow already
# runs being run once. Each distinct run text of those steps has a run line of
# its own, apart from the 5 run texts of the Plugin manifests job, for which the
# 1 run line plugin_manifests stands in (see below), and the event step of
# pr-text.yml, which checks the pull request's own event payload, a file that
# only CI provides; the run line of the text gate's suite, which runs that check
# on payload fixtures, stands in for it. The bash --version step of
# workflow-isolation.yml, which only prints the runner's bash version, has no
# run line either; the run line of tools/test-run-all-checks.py stands in for
# it. That test fails when this header lacks the words that its exception table
# holds for a step. plugin-drift.yml (a schedule and a
# manual dispatch) and release-skill.yml (a tag push and a manual dispatch) are
# not triggered by a pull request or a push to main, so neither is mirrored.
# The script reads each run line through its function run, which refuses an
# empty argument and an argument holding white space, and appends the command
# to the declared array, and then runs the declared commands from the
# repository root in a pool of at most RUN_ALL_CHECKS_JOBS background jobs,
# reaped with wait -n -p, which needs bash 5.1 or later; on an older bash the
# script names that floor and exits 1 before running anything.
# RUN_ALL_CHECKS_JOBS, when set, must be an integer from 1 to 64, or the script
# exits 1 before running anything; when unset, the job count is the smaller of
# the processor count, read through python3, and 8, and the script exits 1
# when what python3 prints is not an integer from 1 to 8. A TMPDIR from the
# caller is resolved to an absolute path before the cd below, keeping every
# byte of the resolved path, a trailing newline included, so a path that a
# command substitution would truncate cannot stand in for another entry; a
# TMPDIR of - names the folder ./-, never OLDPWD; and the script
# refuses one that is set but empty, one that cannot be entered and one that
# lies inside the repository, so its work folder cannot land in the tree. At
# 1 job the commands run 1 at a time in the order of their run lines,
# exactly as the serial form of this script ran them. At 2 jobs or more the
# jobs start longest first, from the
# reviewed static order of the longest_first array below, and the 4 commands
# of the serial_class array each run as a job of their own, started 1 at a
# time by the parent, which starts the next member only after the job of the
# member before it was reaped: they are the commands that add or remove git
# worktrees on this repository, make porcelain commits, prove that no ref
# moved, or clone the repository, so no 2 of them may overlap, while every
# other command may run beside them. Both arrays are validated against the
# run lines at every job count. The script turns on job control (set -m), so
# each job runs in a process group of its own, with its standard input from
# /dev/null, its standard output and standard error on a private regular
# file, never a pipe or a FIFO, and a private new folder exported as TMPDIR;
# each job is also detached from the standard output and standard error that
# the script inherited, so a stopped or orphaned child of a job cannot hold a
# caller's pipe open. Each job writes the command it runs and, as its last
# act, its numeric exit status to receipt files of its own, each written to a
# temporary file first and renamed, so a receipt is whole or absent, and a
# receipt write that fails leaves no status record, which fails the run.
# After the pool drains, the script replays, in the order of the run lines,
# the ==> banner of each command, its captured output in full, and for a
# failure the ==> exit line; no output is read before the receipt of its
# command is final and none interleaves, though it appears at replay rather
# than as a command runs, and during the run the script prints 1 short
# progress line per finished job. A failure does not stop the run or the
# replay: a command with no recorded status, such as the commands of a killed
# job, has what output it captured replayed and is named with no exit status
# was recorded; a recorded status is matched as an integer from 0 to 255 and
# compared as text, and each receipt is trusted only when it is a regular
# file and not a symlink, holding exactly 1 newline-terminated line and
# nothing else: no second line, no unterminated tail and no NUL byte, which
# a bare read would drop silently. A captured output is replayed only from
# a regular file that is not a symlink, and the replay looks for a receipt
# or output entry without following a symlink: every such look runs its -L
# test first, so the -e and -f tests beside it, which read the target of a
# symlink in the kernel, never run on one, and a symlink, dangling or
# not, a FIFO, whose open would block, a folder or another non-regular
# entry standing at a receipt or output path is that command's failure,
# never followed and never opened. A malformed status, a receipt of another
# shape, a recorded command that is
# not the declared one, a captured output that cannot be read back, or a
# recorded status whose captured output file is missing, is that command's
# failure, after which the replay continues, so 1 bad receipt or 1 unreadable
# or missing output cannot discard the output of the commands after it. The
# script ends by naming the commands that failed and exiting 1, or
# exits 0 when all of them passed. Every write of the script's own output,
# every receipt write and the removal of the work folder are checked, and a
# failed write or removal fails the run, so a full disk or a closed stream
# cannot pass silently, and the work folder is made writable again before
# each removal, so a read-only folder that a command leaves behind cannot
# block it. Before the pool, the script counts the run lines of
# its own file against the declared array and exits 1 on a mismatch, so a
# refactor that bypasses the function run is caught. As each job is reaped,
# the script kills that job's process group, TERM then KILL at once, since
# the job's own command has already exited and only a stray child remains,
# and prunes its pid, so a background child that a command leaves in the
# job's process group does not outlive the run (one that starts a session of
# its own, as a detached daemon does, is out of the script's reach); the
# residual at the pool names the pid-reuse window that stays. A wait -n that reaps
# nothing, as when every remaining job is stopped, is a structural failure,
# not an unbound variable; that treatment of a fully stopped pool is
# verified on bash 5.3 only, and on bash 5.1 or 5.2, which the floor above
# admits but which were not available to test, wait -n may instead report
# the stopped job, named then as recording no exit status, or block until
# the caller kills the script, so an all-stopped pool never passes, though
# its named failure can differ. Cleanup first takes the pids of bash's own job
# table, so a job forked before its pid was recorded is covered, then sends
# each job's process group TERM and CONT, so a stopped group receives the
# TERM, waits about 1 second through python3 as a bounded grace for TERM
# handlers, then sends KILL and CONT again, so the closing waits can reap a
# group that was stopped, reaps each recorded job leader with a wait of its
# own, since after a trapped signal interrupts the pool's wait -n a bare
# wait can loop forever and never return, and only then removes the work
# folder. Cleanup runs
# from a trap on EXIT, installed, with the signal traps, before the work
# folder is made, with work empty and live declared, so no window stands
# between the making of the work folder and the trap that removes it,
# through the checked removal of the work folder, and a
# trap on HUP, INT, TERM, QUIT and PIPE exits 1 through it; a trapped signal
# kills the process group of each live job and exits 1 before the replay, so
# the unfinished commands are not named then, and a caller that kills the
# whole script with an untrapped signal, such as KILL, gets no exit status,
# cleanup or naming from the script itself. No command has a time limit here,
# as none had in the serial form. The script puts no pipe on the command of a
# run line or on a claude plugin validate of plugin_manifests, though
# plugin_manifests reads the output of some commands, such as sed and claude
# --version, through a command substitution, which is a pipe. It unsets
# CDPATH before its cd, so that cd does not resolve its relative folder
# through CDPATH and the commands it runs do not inherit it.
#
# The Plugin manifests job installs the Claude Code CLI at the version that
# plugin-validate.yml pins in CLAUDE_CODE_VERSION. This script installs nothing:
# plugin_manifests reads that pin, fails when claude is missing or when claude
# --version reports another version, and otherwise runs the 3 validations of
# that job, the staged skills directory included.
#
# tools/test-run-all-checks.py fails when a run text that it reads is neither a
# command line here nor one of its listed exceptions, when a command line here
# is not such a run text, or when the sha256 of this script is not the one it
# records, so a change here records the new digest there.
#
# Residual: the script runs all of its commands whatever a change touches, and
# it needs what CI provides, including the pinned CLI, PyYAML, the full git
# history, and network access with gh signed in for the live release checksum
# check, whose step in CI takes GH_TOKEN from the workflow. Each run text runs
# with bash in this machine's environment, so what a workflow sets around a step
# through a key that tools/test-run-all-checks.py does not read is not
# reproduced; that test's docstring says which keys it reads. Some commands
# write temporary files or temporary git worktrees, as in CI. The full run of
# tools/test-gensrc-regenerate.py needs the Linux inotify interface, so on a
# system without it that command fails and so does the script; its GateTest
# run starts no command and so no inotify watch. Commands now run beside each
# other, so suites that load a gate from the real tools/ folder write their
# untracked, git-ignored __pycache__ folders during, rather than between,
# other commands; those writes are atomic, and no in-tree walker that the
# battery runs fails on such an entry. The longest_first order is a reviewed
# estimate from the reference serial run, so a wrong estimate costs time, not
# correctness, and the serial class rests on the verified absence of other
# commands that mutate this repository's git state.
set -uo pipefail

if [ "${BASH_VERSINFO[0]:-0}" -lt 5 ] || { [ "${BASH_VERSINFO[0]:-0}" -eq 5 ] && [ "${BASH_VERSINFO[1]:-0}" -lt 1 ]; }; then
  echo "run_all_checks: bash ${BASH_VERSION:-unknown} has no wait -n -p; bash 5.1 or later is required" >&2
  exit 1
fi

# The count of run lines of this file, read before the cd while $0 still
# resolves, and compared below with the declared array, so that a refactor
# that bypasses the function run is caught.
self_run_lines=0
while IFS= read -r self_line || [ -n "$self_line" ]; do
  case $self_line in
    "run "*) self_run_lines=$((self_run_lines + 1)) ;;
  esac
done < "$0" || exit 1
unset self_line

unset CDPATH

# A caller's TMPDIR: one that is set but empty is refused, like an invalid
# RUN_ALL_CHECKS_JOBS, rather than read as unset, and the rest are resolved
# to an absolute physical path before the cd, so that a relative TMPDIR
# cannot resolve through the repository root below. A TMPDIR of exactly -
# is read as ./-, the folder named -, since a bare cd - would go to OLDPWD
# even after --. The printf x after pwd -P, stripped again below, keeps
# every byte of the resolved path: a command substitution drops trailing
# newlines, so without it a path that ends in a newline would be cut to a
# shorter text that can name another entry, such as a symlink into the
# repository, and slip past the inside-the-repository check below.
if [ -n "${TMPDIR+set}" ] && [ -z "${TMPDIR}" ]; then
  echo "run_all_checks: TMPDIR is set but empty, neither a folder nor unset" >&2
  exit 1
fi
if [ -n "${TMPDIR:-}" ]; then
  if [ "$TMPDIR" = - ]; then
    TMPDIR=./-
  fi
  resolved_tmpdir="$(cd -- "$TMPDIR" > /dev/null 2>&1 && pwd -P && printf x)" || {
    echo "run_all_checks: TMPDIR $TMPDIR is not an enterable folder" >&2
    exit 1
  }
  export TMPDIR="${resolved_tmpdir%$'\nx'}"
  unset resolved_tmpdir
fi

# dirname is checked on its own, and dirname and cd both read -- before the
# path, so a $0 that starts with - is a path, never an option, and a failed
# dirname can no longer feed cd an empty folder. repo_root keeps every byte
# of the physical path through the same printf x as the TMPDIR above.
script_dir="$(dirname -- "$0")" || exit 1
cd -- "$script_dir/.." || exit 1
unset script_dir
repo_root="$(pwd -P && printf x)" || exit 1
repo_root="${repo_root%$'\nx'}"
if [ -n "${TMPDIR:-}" ]; then
  case ${TMPDIR}/ in
    "${repo_root}"/*)
      echo "run_all_checks: TMPDIR $TMPDIR is inside the repository, so the work folder would land in the tree" >&2
      exit 1
      ;;
  esac
fi

if [ -n "${RUN_ALL_CHECKS_JOBS+set}" ]; then
  if [[ ${RUN_ALL_CHECKS_JOBS} =~ ^[0123456789]{1,2}$ ]] && [ "${RUN_ALL_CHECKS_JOBS}" -ge 1 ] && [ "${RUN_ALL_CHECKS_JOBS}" -le 64 ]; then
    jobs=$((10#${RUN_ALL_CHECKS_JOBS}))
  else
    echo "run_all_checks: RUN_ALL_CHECKS_JOBS is ${RUN_ALL_CHECKS_JOBS:-empty}, not an integer from 1 to 64" >&2
    exit 1
  fi
else
  jobs="$(python3 -I -c 'import os; print(min(os.cpu_count() or 1, 8))')" || {
    echo "run_all_checks: python3 reported no processor count for the default job count" >&2
    exit 1
  }
  case $jobs in
    [12345678]) ;;
    *)
      echo "run_all_checks: python3 printed ${jobs:-nothing}, not a default job count from 1 to 8" >&2
      exit 1
      ;;
  esac
fi

failed=()
declared=()

# run COMMAND...: append the command to the declared array; the pool below
# runs it. An empty argument and an argument holding white space are refused,
# since neither would survive the pool's re-split of the declared text.
run() {
  local arg
  if [ "$#" -eq 0 ]; then
    echo "run_all_checks: a run line declares no command" >&2
    exit 1
  fi
  for arg in "$@"; do
    case $arg in
      '')
        echo "run_all_checks: a run line holds an empty argument" >&2
        exit 1
        ;;
      *[[:space:]]*)
        echo "run_all_checks: the run argument $arg holds white space" >&2
        exit 1
        ;;
    esac
  done
  declared+=("$*")
}

# plugin_manifests: the Plugin manifests job of plugin-validate.yml, on the
# pinned CLI, which this script never installs.
plugin_manifests() {
  local pin version staged status=0
  pin="$(sed -n 's/^  CLAUDE_CODE_VERSION: "\([0-9][0-9.]*\)"$/\1/p' .github/workflows/plugin-validate.yml)"
  if [ -z "$pin" ]; then
    echo "run_all_checks: plugin-validate.yml pins no CLAUDE_CODE_VERSION" >&2
    return 1
  fi
  if ! command -v claude >/dev/null 2>&1; then
    echo "run_all_checks: claude is not installed; install @anthropic-ai/claude-code@${pin}" >&2
    return 1
  fi
  version="$(claude --version)" || return 1
  case "$version" in
    "$pin" | "$pin "*) ;;
    *)
      echo "run_all_checks: claude --version reports ${version:-nothing}, not the pinned ${pin}" >&2
      return 1
      ;;
  esac
  claude plugin validate . --strict || status=1
  claude plugin validate ./cleanlanguage --strict || status=1
  staged="$(mktemp -d)" || return 1
  mkdir -p "${staged}/skills" || status=1
  cp -r cleanlanguage/skills/. "${staged}/skills/" || status=1
  claude plugin validate "${staged}/skills" --strict || status=1
  rm -rf "$staged"
  return "$status"
}

# The serial class: the commands that add or remove git worktrees on this
# repository, make porcelain commits, prove that no ref moved, or clone the
# repository. At 2 jobs or more each member runs as a job of its own, started
# only after the job of the member before it was reaped, longest first, so no
# 2 of them overlap; each entry must equal the text of exactly 1 run line
# below.
serial_class=(
  "python3 -I tools/test-release-package-dist.py"
  "python3 -I tools/test-release-dry-run-refs.py"
  "tools/release-dry-run.sh"
  "python3 -I tools/test-skill-version-consumers.py"
)

# The reviewed static start order at 2 jobs or more, longest first, estimated
# from the reference serial run; the serial chain starts before these, and
# every command not named here starts after them, in the order of the run
# lines. A wrong estimate costs time, not correctness. Each entry must equal
# the text of exactly 1 run line below and name no member of the serial class.
longest_first=(
  "python3 -I tools/test-release-links.py"
  "python3 -I tools/test-build-site.py"
  "python3 -I tools/test-run-all-checks.py"
  "bash tools/test-ci-status.sh"
  "python3 -I tools/test-install-page.py"
  "python3 -I tools/test-release-checksum-live.py"
  "python3 -I tools/test-release-skill-workflow.py"
  "python3 -I tools/test-check-pr-text.py"
  "python3 -I tools/test-check-flow-mode.py"
  "python3 -I tools/test-orch-stage2-hooks.py"
  "python3 -I tools/test-page-metadata.py"
  "bash tools/test-version-selectors.sh"
  "python3 -I tools/test-orch-enumerate-backlog.py"
  "python3 -I tools/test-skill-release-date-client.py"
  "bash tools/test-portable-text-release-date.sh"
  "python3 -I tools/test-check-licence-names.py"
  "bash tools/pages-build.sh"
)

# agent-plugin-manifest.yml
run python3 -I tools/test-agent-plugin-manifest.py
run python3 -I tools/check-agent-plugin-manifest.py
run python3 -I tools/test-check-licence-names.py
run python3 -I tools/check-licence-names.py
# ci-status-test.yml
run bash tools/test-ci-status.sh
# draft-guard.yml
run python3 -I tools/build-site.py --main-guard
# gensrc-regenerate.yml
run python3 -I tools/check-python-version.py
run python3 -I tools/test-gensrc-regenerate.py
# install-page.yml, after tools/check-python-version.py above
run python3 -I tools/test-install-page.py
run python3 -I tools/check-install-page.py
# link-check.yml
run python3 -I tools/check-links.py
run python3 -I tools/test-release-links.py
run python3 -I tools/check-release-links.py
# manifest-icon.yml
run python3 -I tools/test-manifest-icon.py
run python3 -I tools/check-manifest-icon.py
# orchestration-registry.yml
run python3 -I tools/check-orchestration-registry.py
run python3 -I tools/test-orchestration-registry.py
run python3 -I tools/test-no-qa-labels.py
run python3 -I tools/test-no-worker-identifiers.py
run python3 -I tools/test-no-private-references.py
run python3 -I tools/test-orch-stage1-hooks.py
run python3 -I tools/test-orch-enumerate-backlog.py
run python3 -I tools/test-orch-migrate-todo.py
run python3 -I tools/test-orch-stage2-hooks.py
run python3 -I tools/test-gate-weakening-probes.py
run python3 -I tools/test-ask-mode-guard.py
run python3 -I tools/test-helper-conventions-guard.py
run python3 -I tools/check-flow-mode.py
run python3 -I tools/test-check-flow-mode.py
run python3 -I tools/check-orchestration-registry.py .aiqt/orchestration.json
# page-metadata.yml
run python3 -I tools/test-web-metadata.py
run python3 -I tools/test-page-metadata.py
run python3 -I tools/check-page-metadata.py
# pages-build.yml, after tools/check-python-version.py above
run python3 -I tools/test-pages-build.py
run bash tools/pages-build.sh
# plugin-distribution.yml
run python3 -I tools/test-check-plugin-distribution.py
run python3 -I tools/check-plugin-distribution.py
# plugin-validate.yml
run plugin_manifests
# portable-text-sync.yml, after tools/check-python-version.py above
run python3 -I tools/test-portable-text-sync-workflow.py
run python3 -I tools/test-skill-release-date.py
run python3 -I tools/test-skill-release-date-client.py
run bash tools/test-portable-text-release-date.sh
run tools/check-portable-text-sync.sh
run python3 -I tools/test-build-changelog.py
run python3 -I tools/build-changelog.py --check
run python3 -I tools/test-check-skill-consistency.py
run python3 -I tools/check-skill-consistency.py
run python3 -I tools/test-instructions-page.py
run python3 -I tools/check-instructions-page.py
# pr-text.yml, after tools/check-python-version.py above
run python3 -I tools/test-check-pr-text.py
# release-checksum-live.yml
run python3 -I tools/test-release-checksum-live.py
run python3 -I tools/check-release-checksum-live.py
# release-dry-run.yml, after the 3 of its steps above
run python3 -I tools/test-skill-version-consumers.py
run python3 -I tools/test-release-skill-workflow.py
run python3 -I tools/test-release-package-dist.py
run bash tools/test-version-selectors.sh
run python3 -I tools/test-release-dry-run-refs.py
run tools/release-dry-run.sh
# site-draft.yml
run python3 -I tools/test-baseline-pin.py
run python3 -I tools/check-baseline-pin.py
run python3 -I tools/test-build-site.py
run python3 -I tools/build-site.py --check
run python3 -I tools/test-check-palette.py
run python3 -I tools/check-palette.py
# site-hardening.yml, after tools/check-python-version.py above
run python3 -I tools/test-headers.py
run python3 -I tools/check-headers.py
run python3 -I tools/test-security-txt.py
run python3 -I tools/check-security-txt.py
run python3 -I tools/test-inline-code.py
run python3 -I tools/check-inline-code.py
# sitemap.yml, after tools/test-web-metadata.py above
run python3 -I tools/generate-sitemap.py
run python3 -I tools/test-sitemap.py
# skill-discovery.yml
run python3 -I tools/test-skill-discovery.py
run python3 -I tools/check-skill-discovery.py
run python3 -I tools/test-check-standalone-skill.py
run python3 -I tools/check-standalone-skill.py
# workflow-isolation.yml, after tools/test-portable-text-sync-workflow.py above
run python3 -I tools/test-workflow-launch-isolation.py
run python3 -I tools/test-shell-launch-isolation.py
run python3 -I tools/test-tools-sys-path.py
run python3 -I tools/test-action-pins.py
run python3 -I tools/test-run-all-checks.py
run python3 -I tools/test-gensrc-regenerate.py GateTest

if [ "$self_run_lines" -ne "${#declared[@]}" ]; then
  echo "run_all_checks: this file holds $self_run_lines run lines, but ${#declared[@]} commands are declared" >&2
  exit 1
fi

# work stays empty, and live declared, until the traps below are installed,
# so cleanup can run from the EXIT trap at any point after it and remove
# only a work folder that exists.
work=""
declare -A live=()
prev_bg=""

# cleanup: take the pids of bash's own job table too, so a job forked before
# its pid was recorded is covered, send the process group of every live job
# TERM and then CONT, so a stopped group receives the TERM, give TERM
# handlers a bounded grace of about 1 second, then send KILL and CONT again,
# so the closing waits can reap a group that was stopped, reap each
# recorded job leader with a wait of its own, make the work folder
# writable and remove it. The reap names each leader: after a trapped
# signal interrupts the pool's wait -n, a bare wait can loop forever in
# bash printing wait: pid N is not a child of this shell and never
# return (seen on bash 5.3.9 while jobs were exiting), while a wait with an
# explicit pid returns at once for a leader that bash already reaped, with
# the status bash kept or, when bash no longer knows the pid, with 1
# suppressed error line. That removal is
# checked: a removal that fails is named on stderr and exits 1, so it
# cannot pass silently, though every path that reaches it with a work
# folder still present already exits nonzero, so unlike the checked
# removal after the replay this check keeps a failure named rather than
# turning a would-be pass into one; it runs from the
# EXIT trap, so every exit path passes through it, up to that removal.
# tools/test-run-all-checks.py fails on a bare wait in this function and on
# a missing per-leader wait, and tools/test-run-all-checks-term-stress.py is
# a manual tool, run by no suite, that can reproduce the hang on a copy of
# this script whose cleanup ends in a bare wait.
cleanup() {
  trap '' HUP INT TERM QUIT PIPE
  local pid
  for pid in $(jobs -p); do
    live[$pid]=1
  done
  for pid in "${!live[@]}"; do
    kill -s TERM -- "-$pid" 2>/dev/null
    kill -s CONT -- "-$pid" 2>/dev/null
  done
  if [ "${#live[@]}" -gt 0 ]; then
    python3 -I -c 'import time; time.sleep(1)' 2>/dev/null
  fi
  for pid in "${!live[@]}"; do
    kill -s KILL -- "-$pid" 2>/dev/null
    kill -s CONT -- "-$pid" 2>/dev/null
  done
  for pid in "${!live[@]}"; do
    wait -- "$pid" 2>/dev/null
  done
  if [ -n "${work:-}" ]; then
    chmod -R u+rwx "$work" 2>/dev/null
    rm -rf "$work" || { echo "run_all_checks: the work folder could not be removed" >&2; exit 1; }
  fi
}

# structural CAUSE...: name the cause and exit 1; the EXIT trap runs cleanup,
# which kills the process group of each live job and removes the work folder.
structural() {
  trap '' HUP INT TERM QUIT PIPE
  echo "run_all_checks: $*" >&2
  exit 1
}

# emit FORMAT ARG...: write this script's own output, and fail the run when
# the write fails, so a full disk or a closed stream cannot lose output
# silently.
emit() {
  printf "$@" || structural "the runner output could not be written"
}

trap cleanup EXIT
trap 'structural "stopped by HUP, INT, TERM, QUIT or PIPE"' HUP INT TERM QUIT PIPE

# The work folder is made only after the traps above, so a signal that
# arrives from here on runs cleanup, which removes it; before the traps
# there was nothing to leak, since work was empty.
work="$(mktemp -d)" || structural "no work folder could be made"

# find_declared COMMAND: set found_index to the index of the 1 run line whose
# command is COMMAND and mark it queued, refusing a command that no run line
# or more than 1 run line declares, or that is already queued.
find_declared() {
  local target=$1 i
  found_index=""
  for i in "${!declared[@]}"; do
    if [ "${declared[i]}" = "$target" ]; then
      if [ -n "$found_index" ]; then
        structural "the start order names $target, which more than 1 run line declares"
      fi
      found_index=$i
    fi
  done
  if [ -z "$found_index" ]; then
    structural "the start order names $target, which no run line declares"
  fi
  if [ -n "${queued[$found_index]:-}" ]; then
    structural "the start order names $target twice"
  fi
  queued[$found_index]=1
}

# The job queues, validated at every job count: each serial_class and
# longest_first entry must name exactly 1 run line, once. At 1 job the free
# queue is the declared order, 1 command at a time, exactly as the serial
# form of this script ran them, and the serial queue is empty, since nothing
# overlaps; at 2 jobs or more the serial queue holds the serial-class members
# and the free queue the longest_first commands, then the rest in declared
# order.
queued=()
serial_idx=()
longest_idx=()
for entry in "${serial_class[@]}"; do
  find_declared "$entry"
  serial_idx+=("$found_index")
done
for entry in "${longest_first[@]}"; do
  find_declared "$entry"
  longest_idx+=("$found_index")
done
serial_queue=()
free_queue=()
if [ "$jobs" -eq 1 ]; then
  for i in "${!declared[@]}"; do
    free_queue+=("$i")
  done
else
  serial_queue=("${serial_idx[@]}")
  free_queue=("${longest_idx[@]}")
  for i in "${!declared[@]}"; do
    if [ -z "${queued[$i]:-}" ]; then
      free_queue+=("$i")
    fi
  done
fi

# start_job INDEX: run the declared command of the index as 1 background job
# in a process group of its own, detached from the standard output and
# standard error this script inherited, with its standard input from
# /dev/null, its standard output and standard error on its own regular file,
# and its own new folder as TMPDIR. The job writes the command it runs and,
# as its last act, its numeric exit status to the receipt files of the index,
# each through a temporary file and a rename, so a receipt is whole or
# absent, and a write that fails leaves no status record, which the replay
# names. The declared text is re-split on white space with globbing off;
# every run line is plain unquoted words, which run enforces, so the split is
# faithful. The fork is checked before the job's pid is recorded: a failed
# fork leaves $! empty or holding a pid this script already tracks or
# already reaped.
start_job() {
  local i=$1
  mkdir "$work/tmp.$i" || structural "no private TMPDIR could be made for ${declared[$i]}"
  (
    exec < /dev/null > /dev/null 2>&1
    export TMPDIR="$work/tmp.$i"
    printf '%s\n' "${declared[$i]}" > "$work/cmd.tmp.$i" || exit 1
    mv "$work/cmd.tmp.$i" "$work/cmd.$i" || exit 1
    set -f
    set -- ${declared[$i]}
    set +f
    "$@" < /dev/null > "$work/out.$i" 2>&1
    job_status=$?
    printf '%s\n' "$job_status" > "$work/status.tmp.$i" || exit 1
    mv "$work/status.tmp.$i" "$work/status.$i" || exit 1
  ) &
  last_pid=${!:-}
  if [ -z "$last_pid" ] || [ "$last_pid" = "$prev_bg" ] || [ -n "${live[$last_pid]:-}" ]; then
    structural "bash started no new background job for ${declared[$i]}"
  fi
  prev_bg=$last_pid
  live[$last_pid]=1
}

# The pool: start the next serial-class member only when none is in flight,
# then fill the free slots from the free queue. Each reaped job's process
# group is killed, TERM then KILL at once, with no grace, since the job's
# own command has already exited and only a stray child remains, and its pid
# pruned, so a background child a command leaves behind does not outlive the
# run; the residual below names the pid-reuse window that stays; the bounded
# grace belongs to cleanup, where the commands themselves are still running.
set -m
serial_total=${#serial_queue[@]}
free_total=${#free_queue[@]}
total_jobs=$((serial_total + free_total))
serial_next=0
free_next=0
running=0
finished=0
serial_running=""
while [ "$serial_next" -lt "$serial_total" ] || [ "$free_next" -lt "$free_total" ] || [ "$running" -gt 0 ]; do
  if [ "$running" -lt "$jobs" ] && [ "$serial_next" -lt "$serial_total" ] && [ -z "$serial_running" ]; then
    start_job "${serial_queue[$serial_next]}"
    serial_running=$prev_bg
    serial_next=$((serial_next + 1))
    running=$((running + 1))
  elif [ "$running" -lt "$jobs" ] && [ "$free_next" -lt "$free_total" ]; then
    start_job "${free_queue[$free_next]}"
    free_next=$((free_next + 1))
    running=$((running + 1))
  else
    reaped=""
    wait -n -p reaped
    if [ -z "${reaped:-}" ] || [ -z "${live[$reaped]:-}" ]; then
      structural "wait -n reaped no started job, so a job was lost or stopped"
    fi
    # Residual: the reaped leader's pid is free from the moment wait -n
    # returned it, so in the instant before these 2 kills a full pid-space
    # wraparound could hand the same id to an unrelated new process group,
    # which would then be signalled once; that window is accepted as
    # negligible. Cleanup shares it: bash reaps an exited job leader in
    # the kernel as soon as it exits, so a pid cleanup signals can already
    # be free, though a group id stands while any member of its group
    # lives; live is kept across cleanup's grace so a surviving member
    # still receives the KILL, and once the last member of a group has
    # exited, the same wraparound window stands there and is accepted as
    # negligible too.
    kill -s TERM -- "-$reaped" 2>/dev/null
    kill -s KILL -- "-$reaped" 2>/dev/null
    unset "live[$reaped]"
    if [ "$reaped" = "$serial_running" ]; then
      serial_running=""
    fi
    running=$((running - 1))
    finished=$((finished + 1))
    emit 'run_all_checks: %s of %s jobs have finished\n' "$finished" "$total_jobs"
  fi
done
set +m

# read_receipt FILE: set receipt to the one line of FILE and return 0 only
# when FILE is a regular file and not a symlink, holding exactly 1
# newline-terminated line and nothing else. The NUL probe reads with read -d
# '', which succeeds only when a NUL byte stands in the file, since a plain
# read would drop a NUL silently; the second line read must then fail with
# nothing left over, so a second line and an unterminated tail are both
# refused. The -L test runs first, so the -f test after it never reads the
# target of a symlink in the kernel; the -f test also keeps the reads off a
# FIFO, whose open would block. The -L and -f tests and the 2 reads behind
# them open the file
# separately, so this guard holds only for a receipt that nothing rewrites
# while it is read: when it runs, every process of the job's group has been
# killed, and only a process outside that group, such as the detached
# daemon the preamble above already names as out of reach, could swap the
# file between those opens; that residual window is accepted.
read_receipt() {
  local file=$1 nul extra
  receipt=""
  if [ -L "$file" ] || [ ! -f "$file" ]; then
    return 1
  fi
  nul=""
  if IFS= read -r -d '' nul < "$file"; then
    return 1
  fi
  extra=""
  {
    IFS= read -r receipt || return 1
    if IFS= read -r extra || [ -n "$extra" ]; then
      return 1
    fi
  } < "$file"
}

# Replay in declared order, reading no output before the receipt of its
# command is final. A command with no status record still has the output it
# captured replayed, then is named; a status that is not an integer from 0 to
# 255, matched and compared as text, a status or command receipt that
# read_receipt above refuses, a recorded command that is not the
# declared one, a captured output that is not a regular non-symlink file or
# that cat cannot read back, or a recorded
# status whose captured output file is missing is that command's failure, and
# the replay continues, so 1 bad receipt or 1 unreadable or missing output
# cannot discard the output of the commands after it. An out or status
# entry is looked for with -L or -e together, so a dangling symlink is an
# entry, not an absence, and the output is replayed only when -L and -f
# name a regular file that is no symlink, so a symlink is never followed
# and a FIFO, whose open would block, is never opened; each -L test runs
# before the -e or -f beside it, so neither reads the target of a symlink
# in the kernel, and the tests and the cat open the out entry separately,
# so that entry carries the same accepted concurrent-swap residual as
# read_receipt, which holds the same line on both receipts.
for i in "${!declared[@]}"; do
  cmd=${declared[$i]}
  emit '==> %s\n' "$cmd"
  if [ -L "$work/out.$i" ] || [ -e "$work/out.$i" ]; then
    if [ -L "$work/out.$i" ] || [ ! -f "$work/out.$i" ] || ! cat "$work/out.$i"; then
      emit '==> the output of %s could not be replayed\n' "$cmd"
      failed+=("$cmd (its output could not be replayed)")
      continue
    fi
  elif [ -L "$work/status.$i" ] || [ -e "$work/status.$i" ]; then
    emit '==> the captured output of %s is missing\n' "$cmd"
    failed+=("$cmd (its captured output is missing)")
    continue
  fi
  if [ ! -L "$work/status.$i" ] && [ ! -e "$work/status.$i" ]; then
    emit '==> no exit status was recorded: %s\n' "$cmd"
    failed+=("$cmd (no exit status was recorded)")
    continue
  fi
  if ! read_receipt "$work/status.$i"; then
    emit '==> the status receipt of %s is not 1 whole line on a regular file\n' "$cmd"
    failed+=("$cmd (a malformed status receipt was recorded)")
    continue
  fi
  status=$receipt
  if ! read_receipt "$work/cmd.$i"; then
    emit '==> the command receipt of %s is missing or not 1 whole line on a regular file\n' "$cmd"
    failed+=("$cmd (no whole command receipt was recorded)")
    continue
  fi
  recorded=$receipt
  if [ "$recorded" != "$cmd" ]; then
    emit '==> the recorded command %s is not the declared: %s\n' "${recorded:-(none)}" "$cmd"
    failed+=("$cmd (another command was recorded)")
    continue
  fi
  case $status in
    0) ;;
    [123456789] | [123456789][0123456789] | 1[0123456789][0123456789] | 2[01234][0123456789] | 25[012345])
      emit '==> exit %s: %s\n' "$status" "$cmd"
      failed+=("$cmd (exit $status)")
      ;;
    *)
      emit '==> the recorded exit status is %s, not an exit status from 0 to 255: %s\n' "${status:-empty}" "$cmd"
      failed+=("$cmd (a malformed exit status was recorded)")
      ;;
  esac
done
chmod -R u+rwx "$work" 2>/dev/null
rm -rf "$work" || structural "the work folder could not be removed"
work=""

if [ "${#failed[@]}" -gt 0 ]; then
  emit '==> %s of the commands failed:\n' "${#failed[@]}"
  emit '  %s\n' "${failed[@]}"
  exit 1
fi
emit '==> every command passed\n'
exit 0
