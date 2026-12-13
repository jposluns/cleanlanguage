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
# on payload fixtures, stands in for it. plugin-drift.yml (a schedule and a
# manual dispatch) and release-skill.yml (a tag push and a manual dispatch) are
# not triggered by a pull request or a push to main, so neither is mirrored.
# The script reads each run line through its function run, which appends the
# command to the declared array, and then runs the declared commands from the
# repository root in a pool of at most RUN_ALL_CHECKS_JOBS background jobs,
# reaped with wait -n, which needs bash 4.3 or later; on an older bash the
# script names that floor and exits 1 before running anything.
# RUN_ALL_CHECKS_JOBS, when set, must be an integer from 1 to 64, or the script
# exits 1 before running anything; when unset, the job count is the smaller of
# the processor count, read through python3, and 8. At 1 job the commands run 1
# at a time in the order of their run lines, exactly as the serial form of this
# script ran them. At 2 jobs or more the jobs start longest first, from the
# reviewed static order of the longest_first array below, and the 4 commands of
# the serial_class array run as 1 chained job, 1 at a time: they are the
# commands that add or remove git worktrees on this repository, make porcelain
# commits (which can start git gc --auto), prove that no ref moved, or clone
# the repository, so no 2 of them may overlap, while every other command may
# run beside them. The script turns on job control (set -m), so each job runs
# in a process group of its own, with its standard input from /dev/null, its
# standard output and standard error on a private regular file, never a pipe
# or a FIFO, and a private new folder exported as TMPDIR. Each job writes the
# command it runs and, as its last act, its numeric exit status to receipt
# files of its own; after the pool drains, the script requires exactly 1
# recorded status per declared command, requires each recorded command to
# equal the declared one, counts the run lines of its own file against the
# declared array, and exits 1 naming the cause when any of that fails. It then
# replays, in the order of the run lines, the ==> banner of each command, its
# captured output in full, and for a failure the ==> exit line; no output is
# read before the status of its command is recorded and none interleaves,
# though it appears at replay rather than as a command runs, and during the
# run the script prints 1 short progress line per finished job. A failure does
# not stop the run, and the script ends by naming the commands that failed and
# exiting 1, or exits 0 when all of them passed; a command with no recorded
# status, such as the commands of a killed job, is named with no exit status
# was recorded, and the script exits 1. A trap on HUP, INT and TERM kills the
# process group of each job and exits 1. No command has a time limit here, as
# none had in the serial form, so a caller that kills the whole script still
# ends with exit 1 and the unfinished commands named as unrecorded. The script
# puts no pipe on the command of a run line or on a claude plugin validate of
# plugin_manifests, though plugin_manifests reads the output of some commands,
# such as sed and claude --version, through a command substitution, which is a
# pipe. It unsets CDPATH before its cd, so that cd does not resolve its
# relative folder through CDPATH and the commands it runs do not inherit it.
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
# other commands; those writes are atomic, and every in-tree walker that the
# battery runs ignores them. The longest_first order is a reviewed estimate
# from the reference serial run, so a wrong estimate costs time, not
# correctness, and the serial class rests on the verified absence of other
# commands that mutate this repository's git state.
set -uo pipefail

if [ "${BASH_VERSINFO[0]:-0}" -lt 4 ] || { [ "${BASH_VERSINFO[0]:-0}" -eq 4 ] && [ "${BASH_VERSINFO[1]:-0}" -lt 3 ]; }; then
  echo "run_all_checks: bash ${BASH_VERSION:-unknown} has no wait -n; bash 4.3 or later is required" >&2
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
cd "$(dirname "$0")/.." || exit 1

if [ -n "${RUN_ALL_CHECKS_JOBS+set}" ]; then
  if [[ ${RUN_ALL_CHECKS_JOBS} =~ ^[0-9]{1,2}$ ]] && [ "${RUN_ALL_CHECKS_JOBS}" -ge 1 ] && [ "${RUN_ALL_CHECKS_JOBS}" -le 64 ]; then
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
fi

failed=()
declared=()

# run COMMAND...: append the command to the declared array; the pool below
# runs it.
run() {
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
  cp -r cleanlanguage/skills/cleanlanguage "${staged}/skills/cleanlanguage" || status=1
  claude plugin validate "${staged}/skills" --strict || status=1
  rm -rf "$staged"
  return "$status"
}

# The serial class: the commands that add or remove git worktrees on this
# repository, make porcelain commits (which can start git gc --auto), prove
# that no ref moved, or clone the repository. At 2 jobs or more they run as 1
# chained job, longest first, so no 2 of them overlap; each entry must equal
# the text of exactly 1 run line below.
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

work="$(mktemp -d)" || exit 1
pids=()

# structural CAUSE...: name the cause, kill the process group of each job,
# remove the work folder, and exit 1; also the body of the signal trap.
structural() {
  echo "run_all_checks: $*" >&2
  local pid
  for pid in ${pids[@]+"${pids[@]}"}; do
    kill -- "-$pid" 2>/dev/null
  done
  rm -rf "$work"
  exit 1
}

trap 'structural "stopped by HUP, INT or TERM"' HUP INT TERM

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

# The queue: each entry is the declared indexes of 1 job, 1 index per job
# apart from the chained job of the serial class. At 1 job the queue is the
# declared order and needs no chain, since nothing overlaps.
queue=()
queued=()
if [ "$jobs" -eq 1 ]; then
  for i in "${!declared[@]}"; do
    queue+=("$i")
  done
else
  chain=""
  for entry in "${serial_class[@]}"; do
    find_declared "$entry"
    chain="${chain}${chain:+ }${found_index}"
  done
  queue+=("$chain")
  for entry in "${longest_first[@]}"; do
    find_declared "$entry"
    queue+=("$found_index")
  done
  for i in "${!declared[@]}"; do
    if [ -z "${queued[$i]:-}" ]; then
      queue+=("$i")
    fi
  done
fi

# start_job "INDEX...": run the declared commands of the indexes, 1 at a time,
# as 1 background job in a process group of its own. Each command runs with
# its standard input from /dev/null, its standard output and standard error on
# its own regular file, and its own new folder as TMPDIR, and its subshell
# writes the command and then, as its last act, its exit status to the receipt
# files of that index. The declared text is re-split on white space with
# globbing off; every run line is plain unquoted words, so the split is
# faithful.
start_job() {
  local spec=$1 i
  for i in $spec; do
    mkdir "$work/tmp.$i" || structural "no private TMPDIR could be made for ${declared[$i]}"
  done
  (
    for i in $spec; do
      (
        export TMPDIR="$work/tmp.$i"
        printf '%s\n' "${declared[$i]}" > "$work/cmd.$i"
        set -f
        set -- ${declared[$i]}
        set +f
        "$@" < /dev/null > "$work/out.$i" 2>&1
        printf '%s\n' "$?" > "$work/status.$i"
      )
    done
  ) &
  pids+=("$!")
}

set -m
total_jobs=${#queue[@]}
next=0
running=0
finished=0
while [ "$next" -lt "$total_jobs" ] || [ "$running" -gt 0 ]; do
  if [ "$next" -lt "$total_jobs" ] && [ "$running" -lt "$jobs" ]; then
    start_job "${queue[$next]}"
    next=$((next + 1))
    running=$((running + 1))
  else
    wait -n
    running=$((running - 1))
    finished=$((finished + 1))
    printf 'run_all_checks: %s of %s jobs have finished\n' "$finished" "$total_jobs"
  fi
done
set +m
trap - HUP INT TERM

# Replay in declared order, reading no output before the status of its
# command is recorded, and require exactly 1 recorded status per declared
# command and each recorded command to equal the declared one.
for i in "${!declared[@]}"; do
  cmd=${declared[$i]}
  printf '==> %s\n' "$cmd"
  if [ ! -e "$work/status.$i" ]; then
    printf '==> no exit status was recorded: %s\n' "$cmd"
    failed+=("$cmd (no exit status was recorded)")
    continue
  fi
  status=""
  IFS= read -r status < "$work/status.$i" || status=""
  if ! [[ ${status} =~ ^[0-9]+$ ]]; then
    structural "the recorded exit status of $cmd is ${status:-empty}, not a number"
  fi
  recorded=""
  if [ -e "$work/cmd.$i" ]; then
    IFS= read -r recorded < "$work/cmd.$i" || recorded=""
  fi
  if [ "$recorded" != "$cmd" ]; then
    structural "the recorded command ${recorded:-(none)} is not the declared $cmd"
  fi
  cat "$work/out.$i" || structural "the output of $cmd could not be read back"
  if [ "$status" -ne 0 ]; then
    printf '==> exit %s: %s\n' "$status" "$cmd"
    failed+=("$cmd (exit $status)")
  fi
done
rm -rf "$work"

if [ "${#failed[@]}" -gt 0 ]; then
  printf '==> %s of the commands failed:\n' "${#failed[@]}"
  printf '  %s\n' "${failed[@]}"
  exit 1
fi
printf '==> every command passed\n'
exit 0
