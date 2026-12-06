#!/usr/bin/env bash
#
# Runs on this machine the run text of the workflow steps that
# tools/test-run-all-checks.py reads, the steps of the 19 workflows under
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
# The script runs the command of a run line from the repository root
# through its function run, which records a nonzero exit status; a failure does
# not stop the run, and the script ends by naming the commands that failed and
# exiting 1, or exits 0 when all of them passed. It puts no pipe on the command
# of a run line or on a claude plugin validate of plugin_manifests, though
# plugin_manifests reads the output of some commands, such as sed and claude
# --version, through a command substitution, which is a pipe. It unsets CDPATH
# before its cd, so that cd does not resolve its relative folder through CDPATH
# and the commands it runs do not inherit it.
#
# The Plugin manifests job installs the Claude Code CLI at the version that
# plugin-validate.yml pins in CLAUDE_CODE_VERSION. This script installs nothing:
# plugin_manifests reads that pin, fails when claude is missing or when claude
# --version reports another version, and otherwise runs the 3 validations of
# that job, the staged skills directory included.
#
# Select mode. Given the first argument select and 1 or more arguments after
# it, as in tools/run_all_checks.sh select CMD..., the script runs only the run
# lines whose text after "run " equals 1 of those arguments, in the order of
# this script, whatever the order of the arguments. Select mode has no
# mandatory checks: it runs exactly the run lines that its arguments name and
# no other, not tools/test-run-all-checks.py, which pins this script, and not
# a check that a workflow runs before a named one, such as
# tools/check-python-version.py before tools/pages-build.sh. It reads the run
# lines from its own file through python3 -I, which opens the file without
# waiting, as on a FIFO, checks that what it opened is a regular file and
# reads it to the end, and a read error at any point is a refusal, never a
# shorter list of run lines.
#
# Before it runs any command, the script exits 2 and names the cause in 1 line
# on standard error when its first argument is not select, when select is its
# only argument, so that it selects no run line, when an argument after select
# repeats an earlier one, when such an argument, an empty one included, is no
# run line of this script, when it cannot run python3 -I, when it cannot read
# its own file, as when bash reads the script from its standard input, so that
# $0 names no file of it, when what it opens as its own file is not a regular
# file, such as /dev/null, or holds a NUL byte, when it reads no run line from
# it, and when it cannot enter the repository root. An unknown argument is an
# error, never a skip. Arguments are counted from 1, select being argument 1.
#
# The verdict of select mode is its exit status, which the caller that started
# the script reads when it waits for it: 3 when at least 1 run line was
# selected and every selected command passed, so that a selected run never
# reads as the full pass of exit 0; 1 when a selected command failed, when a
# selected run line was never run, or when a line of its summary could not be
# written; and 2 for each refusal above. A run whose standard output is closed,
# with SIGPIPE at its default, is ended by that signal, possibly before any
# selected command runs, and never exits 3. Its standard output holds "==> CMD"
# before each selected command, the lines that name what failed, the summary,
# and last 1 fixed line: "run_all_checks: select-v1: N of N selected commands
# passed" for exit 3, or, for exit 1, "run_all_checks: select-v1: F of N
# selected commands failed: " and the entries of the summary, separated by
# "; ". That line confirms the verdict and names what failed. A caller reads it
# as the last line of the output only, never by searching the output, since a
# command's own output can hold any line, that one included. Select mode
# writes no file of its own: a caller that wants a record redirects the
# standard output to a file that it owns and records the exit status itself.
#
# Select mode first clears allexport, which bash can inherit through
# SHELLOPTS, so that no assignment or function of select mode is exported and,
# where the caller exports SHELLOPTS, the SHELLOPTS that a command inherits no
# longer names allexport. It then unsets each variable and function of select
# mode, all named select_ and a word, so the environment presets none of them
# and no command that it runs inherits one. It runs each selected command as
# the condition of an if, where bash ignores errexit, so an errexit inherited
# through SHELLOPTS neither ends select mode nor turns a command's status into
# its verdict, though a bash that it runs still inherits that errexit. It
# reads no environment variable to choose its run lines. With no argument, the
# script runs every run line, as described above, as it did before select
# mode, clears no shell option, and defines, sets and unsets
# no variable or function that it did not before select mode, so each command
# inherits what it inherited before, a variable or function named select_ and
# a word included. Select mode itself runs only bash builtins and python3 -I;
# it finds the repository root by parameter expansion, not dirname, puts no
# pipe on the command of a run line, and reads what python3 -I prints through
# a command substitution. It keeps the mode in the positional parameters,
# which no command inherits: 1 parameter in select mode, none without it. It
# tests their count with arithmetic, not with [, so with no argument a
# function [ that the environment defines sees the calls that it saw before
# select mode. A diagnostic of bash that names a line of this script, as when
# a command cannot be run, names a later line than before select mode, since
# the code of select mode stands before the code that runs with no argument.
#
# tools/test-run-all-checks.py fails when a run text that it reads is neither a
# command line here nor one of its listed exceptions, when a command line here
# is not such a run text, or when the sha256 of this script is not the one it
# records, so a change here records the new digest there.
#
# Residual: the script runs all of its commands whatever a change touches, or in
# select mode those that its arguments name, which nothing here derives from a
# change, so a selection that leaves out an affected command passes; and
# it needs what CI provides, including the pinned CLI, PyYAML, the full git
# history, and network access with gh signed in for the live release checksum
# check, whose step in CI takes GH_TOKEN from the workflow. Each run text runs
# with bash in this machine's environment, so what a workflow sets around a step
# through a key that tools/test-run-all-checks.py does not read is not
# reproduced; that test's docstring says which keys it reads. Some commands
# write temporary files or temporary git worktrees, as in CI. Select mode keeps
# no durable record: its verdict reaches only the caller that started it. A
# command's output can hold a line of the form of the fixed last line, so the
# exit status, not the output, is the verdict. Nothing serializes 2 select runs
# at once. The argument limit of the system bounds a selection. A process of
# the same user, or root, can still interfere with the run, this script or the
# repository. Select mode needs a bash with += on arrays and printf -v, bash 3.1
# or later. With no argument, an errexit that bash inherits through SHELLOPTS
# ends the run at the first failed command, with that command's nonzero status,
# as on main. Under bash -x the trace also shows the 2 tests of the argument
# count. Select mode clears allexport and is not ended by an inherited errexit.
# Other shell options inherited through SHELLOPTS or BASHOPTS were not tested.
set -uo pipefail

if (($# > 0)); then
  # allexport, which bash can inherit through SHELLOPTS, cleared before any
  # assignment or function of select mode, so that no command inherits one.
  set +o allexport
  # The state and the functions of select mode, unset so that no variable or
  # function of the environment presets them and no command inherits them.
  unset -v select_roster select_chosen select_ran select_text select_name \
    select_entry select_rc select_py
  unset -f select_refuse select_read select_setup select_run select_finish
  select_roster=()
  select_chosen=()
  select_ran=()
  # The Python program that select mode runs with python3 -I, its first argument
  # naming the action. read PATH: open PATH without waiting, as on a FIFO, and
  # print the whole file and a full stop, or exit 1 when it cannot be opened or
  # read, 2 when it holds a NUL byte and 3 when it is not a regular file.
  select_py='import os, stat, sys
if sys.argv[1] != "read":
    sys.exit(1)
try:
    fd = os.open(sys.argv[2], os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        sys.exit(3)
    data = b""
    while True:
        chunk = os.pread(fd, 65536, len(data))
        if not chunk:
            break
        data += chunk
except OSError:
    sys.exit(1)
if b"\0" in data:
    sys.exit(2)
sys.stdout.buffer.write(data + b".")
'

  # select_refuse MESSAGE: report an invocation of select mode that the script
  # refuses.
  select_refuse() {
    printf 'run_all_checks: select mode refused: %s\n' "$1" >&2
  }

  # select_read PATH: set select_text to the whole of the file at PATH, which
  # select_py reads. Return 0, or 1 when it cannot be opened or the read fails
  # at any point, 2 when it holds a NUL byte, 3 when what is opened is not a
  # regular file, or 4 when python3 cannot be run, each of which leaves
  # select_text unset.
  select_read() {
    local rc
    unset -v select_text
    select_text=$(python3 -I -c "$select_py" read "$1" 2>/dev/null)
    rc=$?
    case $rc in
      0) select_text=${select_text%.}; return 0 ;;
      2 | 3) ;;
      126 | 127) rc=4 ;;
      *) rc=1 ;;
    esac
    unset -v select_text
    return "$rc"
  }

  # select_setup SCRIPT ARGUMENT...: refuse a first argument other than select
  # and an empty selection, read the run lines of SCRIPT, and refuse a repeated
  # or unknown argument after select; otherwise set select_chosen to the
  # arguments after select.
  select_setup() {
    local script=$1 text line entry known shown count=1
    shift
    if [ "$1" != select ]; then
      printf -v shown '%q' "$1"
      select_refuse "argument 1 is ${shown}, not select"
      return 1
    fi
    shift
    if [ "$#" -eq 0 ]; then
      select_refuse "it selects no run line"
      return 1
    fi
    select_read "$script"
    case $? in
      0) ;;
      4) select_refuse "it cannot run python3 -I, which select mode needs"; return 1 ;;
      *) select_refuse "it cannot read this script's own file"; return 1 ;;
    esac
    text=$select_text
    case $text in
      *$'\n' | '') ;;
      *) text+=$'\n' ;;
    esac
    while [ -n "$text" ]; do
      line=${text%%$'\n'*}
      text=${text#*$'\n'}
      case $line in
        "run "?*) select_roster+=("${line#run }") ;;
      esac
    done
    if [ "${#select_roster[@]}" -eq 0 ]; then
      select_refuse "it read no run line from this script's own file"
      return 1
    fi
    for line in "$@"; do
      count=$((count + 1))
      printf -v shown '%q' "$line"
      for entry in ${select_chosen[@]+"${select_chosen[@]}"}; do
        if [ "$entry" = "$line" ]; then
          select_refuse "argument ${count} repeats an earlier argument: ${shown}"
          return 1
        fi
      done
      known=0
      for entry in "${select_roster[@]}"; do
        if [ "$entry" = "$line" ]; then
          known=1
          break
        fi
      done
      if [ "$known" -eq 0 ]; then
        select_refuse "argument ${count} is no run line of this script: ${shown}"
        return 1
      fi
      select_chosen+=("$line")
    done
  }

  # select_run COMMAND...: run the command, unpiped, only when it is selected,
  # and record a nonzero exit. It runs the command as the condition of an if,
  # where bash ignores errexit, so an errexit inherited through SHELLOPTS does
  # not turn the command's status into the exit status of the script. It
  # declares no local variable, since a command inherits the exported value of
  # a local one.
  select_run() {
    select_name="$*"
    for select_entry in ${select_chosen[@]+"${select_chosen[@]}"}; do
      if [ "$select_entry" = "$select_name" ]; then
        printf '==> %s\n' "$select_name"
        if "$@"; then
          select_rc=0
        else
          select_rc=$?
        fi
        select_ran+=("$select_name")
        if [ "$select_rc" -ne 0 ]; then
          printf '==> exit %s: %s\n' "$select_rc" "$select_name"
          failed+=("$select_name (exit $select_rc)")
        fi
        return 0
      fi
    done
  }

  # select_finish: count as failed each selected line that never ran, print the
  # summary and the fixed last line, and exit 3 when at least 1 line was
  # selected, every selected command passed and both lines were written, or 1
  # otherwise.
  select_finish() {
    local entry item found joined
    for entry in ${select_chosen[@]+"${select_chosen[@]}"}; do
      found=0
      for item in ${select_ran[@]+"${select_ran[@]}"}; do
        if [ "$item" = "$entry" ]; then
          found=1
          break
        fi
      done
      if [ "$found" -eq 0 ]; then
        printf '==> never run: %s\n' "$entry"
        failed+=("$entry (selected, never run)")
      fi
    done
    if [ "${#failed[@]}" -eq 0 ] && [ "${#select_chosen[@]}" -gt 0 ]; then
      printf '==> every selected command passed\n' &&
        printf 'run_all_checks: select-v1: %s of %s selected commands passed\n' \
          "${#select_chosen[@]}" "${#select_chosen[@]}" &&
        exit 3
      exit 1
    fi
    if [ "${#failed[@]}" -eq 0 ]; then
      failed+=("no run line was selected")
    fi
    printf '==> %s of the commands failed:\n' "${#failed[@]}"
    printf '  %s\n' "${failed[@]}"
    printf -v joined '%s; ' "${failed[@]}"
    printf 'run_all_checks: select-v1: %s of %s selected commands failed: %s\n' \
      "${#failed[@]}" "${#select_chosen[@]}" "${joined%; }"
    exit 1
  }

  select_setup "$0" "$@" || exit 2
  set -- select
  unset CDPATH
  case $0 in
    */*) cd -- "${0%/*}/.." 2>/dev/null ;;
    *) cd .. 2>/dev/null ;;
  esac || {
    select_refuse "it cannot enter the repository root"
    exit 2
  }

  # run COMMAND...: hand the command to select_run.
  run() {
    select_run "$@"
  }
else
  unset CDPATH
  cd "$(dirname "$0")/.." || exit 1

  # run COMMAND...: print the command, run it unpiped, and record a nonzero exit.
  run() {
    printf '==> %s\n' "$*"
    "$@"
    local status=$?
    if [ "$status" -ne 0 ]; then
      printf '==> exit %s: %s\n' "$status" "$*"
      failed+=("$* (exit $status)")
    fi
  }
fi

failed=()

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

# agent-plugin-manifest.yml
run python3 -I tools/test-agent-plugin-manifest.py
run python3 -I tools/check-agent-plugin-manifest.py
run python3 -I tools/test-check-licence-names.py
run python3 -I tools/check-licence-names.py
# ci-status-test.yml
run bash tools/test-ci-status.sh
# install-page.yml
run python3 -I tools/check-python-version.py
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

if (($# > 0)); then
  select_finish
fi
if [ "${#failed[@]}" -gt 0 ]; then
  printf '==> %s of the commands failed:\n' "${#failed[@]}"
  printf '  %s\n' "${failed[@]}"
  exit 1
fi
printf '==> every command passed\n'
exit 0
