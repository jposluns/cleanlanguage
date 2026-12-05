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
# Select mode. With RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS both set,
# each to an absolute path, the script runs only the run lines that the select
# file names, and records what it reached and ran in the status file, which it
# creates: the status path must name nothing before the run. Select mode has no
# mandatory checks: it runs exactly the run lines that the select file names
# and no other, not tools/test-run-all-checks.py, which pins this script, and
# not a check that a workflow runs before a named one, such as
# tools/check-python-version.py before tools/pages-build.sh. Each line of the
# select file is the text after "run " of 1 run line of this script, and ends in
# a line feed; an empty file selects no run line. The script reads its own file
# and the select file each through 1 open and 1 call of the builtin read, to
# the end, and a read error at any point of either is a refusal, never a
# shorter list.
#
# Before it runs any command, the script refuses with exit 2, names the cause
# on standard error and writes no status record when only 1 of the 2 variables
# is set, when either is not an absolute path, when it cannot read its own file
# or reads no run line from it, as when bash reads the script from its standard
# input, when what it opens as its own file is not a regular file, when a run
# line of it holds a tab, which a record cannot hold, when the select file, or
# what it opens as the select file, is not a regular file or cannot be read,
# when the 2 variables name the same path or the same file, when the select file
# holds a NUL byte, a line that repeats an earlier one or a last line that ends
# in no line feed, when a line of it, an empty line included, is no run line of
# this script, when the status path names something other than a regular file,
# when it names a file or a symbolic link that exists already, such as an
# earlier status file, the status file of a run still going, this script or a
# check, when it cannot enter the repository root, when it cannot open the
# status path, when what it opened there is not a regular file, is not empty or
# was reached through a symbolic link, and when it cannot write its first
# record. An unknown line is an error, never a skip. A refusal after the open
# leaves at the status path the empty file that the open created, or what the
# open found there, unchanged.
#
# Otherwise it opens the status path once, for reading and writing, an open
# that creates the file, truncates nothing and, on Linux, does not wait on a
# FIFO, and it writes every record through that 1 descriptor, which it closes
# for each command that it runs: 1 record per line, its fields separated by
# tabs, first "mode select-v1"; then "seen CMD" for each run line it reaches, in
# order, selected or not; after each selected command "result CMD RC SECONDS",
# where RC is the exit status and SECONDS the time the command took; "never-run
# CMD" for each selected line that never ran, which is a failure; and last
# "exit CODE", the exit status of the script. Once a record cannot be written,
# the script writes no further record, so a status file whose last record is
# not that exit record, as when the run is killed or a record could not be
# written, is incomplete.
# The script ignores SIGXFSZ only while it writes a record, so that a file size
# limit makes that write fail rather than end the script, and every command
# inherits the disposition of SIGXFSZ that the script was given. The time comes
# from EPOCHREALTIME, to 6 decimals; where bash lacks it, where it has another
# form at the start or at the end, or where it runs backwards, the time comes
# from SECONDS, in whole seconds and never below 0. A run line that is not
# selected prints nothing and runs nothing. Select mode itself runs no command
# but bash builtins: it finds the repository root by parameter expansion, not
# dirname, and it puts no pipe on a command. It exits 3 when every selected
# command passed, so that a selected run never reads as the full pass of exit 0,
# and it exits 1, naming what failed, when a selected command failed, when a
# selected line was never run, when a status record could not be written, when
# the status path no longer names the file that the records went to, or when
# that file, read anew before the exit record, holds anything other than the
# records that the run wrote to it, as when another process wrote to it.
#
# Select mode first unsets each variable and function of select mode, all
# named select_ and a word, and it unsets RUN_ALL_CHECKS_SELECT and
# RUN_ALL_CHECKS_STATUS once it has read them, so the environment presets none
# of them and no command that it runs inherits one. With neither variable set,
# the script runs every run line, as described above, and defines, sets and
# unsets no variable or function that it did not before select mode, so each
# command inherits what it inherited before, a variable or function named
# select_ and a word included. The mode is kept in the positional parameters,
# which no command inherits: 1 parameter in select mode, none without it.
#
# tools/test-run-all-checks.py fails when a run text that it reads is neither a
# command line here nor one of its listed exceptions, when a command line here
# is not such a run text, or when the sha256 of this script is not the one it
# records, so a change here records the new digest there.
#
# Residual: the script runs all of its commands whatever a change touches, or in
# select mode those that the select file names, which nothing here derives from
# a change, so a select file that leaves out an affected command passes; and
# it needs what CI provides, including the pinned CLI, PyYAML, the full git
# history, and network access with gh signed in for the live release checksum
# check, whose step in CI takes GH_TOKEN from the workflow. Each run text runs
# with bash in this machine's environment, so what a workflow sets around a step
# through a key that tools/test-run-all-checks.py does not read is not
# reproduced; that test's docstring says which keys it reads. Some commands
# write temporary files or temporary git worktrees, as in CI. In select mode,
# bash builtins can check the status path and then open it, but cannot create
# it exclusively without an open that can wait on a FIFO, so 2 runs that both
# find the path missing before either opens it both open the 1 file that the
# first creates; the check at the end of each run then fails a run whose file
# holds records that it did not write, but a write after that check is not
# seen. An empty regular file that takes the place of the status path between
# its check and its open, other than through a symbolic link, is written to,
# and a symbolic link that takes its place there and names no file makes the
# open create an empty file where the link points.
set -uo pipefail

if [ -n "${RUN_ALL_CHECKS_SELECT+x}" ] || [ -n "${RUN_ALL_CHECKS_STATUS+x}" ]; then
  # The state and the functions of select mode, unset so that no variable or
  # function of the environment presets them and no command inherits them.
  unset -v select_file select_status select_fd select_broken select_written \
    select_roster select_chosen select_ran select_text select_name select_entry \
    select_rc select_seconds select_start_us select_start_s select_clock_us \
    select_clock_s
  unset -f select_refuse select_read select_setup select_enter select_record \
    select_clock select_run select_intact select_finish
  set -- select
  select_broken=0
  select_written=
  select_roster=()
  select_chosen=()
  select_ran=()

  # select_refuse MESSAGE: report a select-mode setting that the script refuses.
  select_refuse() {
    printf 'run_all_checks: select mode refused: %s\n' "$1" >&2
  }

  # select_read PATH: set select_text to the whole of the file at PATH, read
  # through 1 open and 1 call of the builtin read, to its end. Return 0, or 1
  # when it cannot be opened or the read fails at any point, which leaves
  # select_text unset, 2 when it holds a NUL byte, or 3 when what is opened is
  # not a regular file.
  select_read() {
    local rc=
    unset -v select_text
    {
      if [ -f /dev/stdin ]; then
        IFS= read -r -d '' select_text
        rc=$?
      else
        rc=not-regular
      fi
    } 2>/dev/null < "$1"
    case $rc in
      not-regular) return 3 ;;
      0) return 2 ;;
      1) [ -n "${select_text+x}" ] || return 1 ;;
      *) return 1 ;;
    esac
  }

  # select_setup SCRIPT: read the run lines of SCRIPT and the select file, and
  # refuse a setting, a malformed or unknown line, or a status path, that select
  # mode cannot use.
  select_setup() {
    local text line entry known shown count=0
    if [ -z "${RUN_ALL_CHECKS_SELECT+x}" ] || [ -z "${RUN_ALL_CHECKS_STATUS+x}" ]; then
      select_refuse "it needs both RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS"
      return 1
    fi
    select_file=$RUN_ALL_CHECKS_SELECT
    select_status=$RUN_ALL_CHECKS_STATUS
    unset -v RUN_ALL_CHECKS_SELECT RUN_ALL_CHECKS_STATUS
    case $select_file in
      /*) ;;
      *) select_refuse "RUN_ALL_CHECKS_SELECT is not an absolute path"; return 1 ;;
    esac
    case $select_status in
      /*) ;;
      *) select_refuse "RUN_ALL_CHECKS_STATUS is not an absolute path"; return 1 ;;
    esac
    if ! select_read "$1"; then
      select_refuse "it cannot read this script's own file"
      return 1
    fi
    text=$select_text
    case $text in
      *$'\n' | '') ;;
      *) text+=$'\n' ;;
    esac
    while [ -n "$text" ]; do
      line=${text%%$'\n'*}
      text=${text#*$'\n'}
      case $line in
        *$'\t'*)
          case $line in
            "run "?*)
              printf -v shown '%q' "$line"
              select_refuse "a run line of this script holds a tab, which a record cannot hold: ${shown}"
              return 1
              ;;
          esac
          ;;
        "run "?*) select_roster+=("${line#run }") ;;
      esac
    done
    if [ "${#select_roster[@]}" -eq 0 ]; then
      select_refuse "it read no run line from this script's own file"
      return 1
    fi
    if [ ! -f "$select_file" ]; then
      select_refuse "the select file is not a regular file"
      return 1
    fi
    if [ "$select_file" = "$select_status" ] || [ "$select_file" -ef "$select_status" ]; then
      select_refuse "RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS name the same file"
      return 1
    fi
    select_read "$select_file"
    case $? in
      0) ;;
      2) select_refuse "the select file holds a NUL byte"; return 1 ;;
      3) select_refuse "the select file is not a regular file"; return 1 ;;
      *) select_refuse "the select file cannot be read"; return 1 ;;
    esac
    text=$select_text
    if [ -n "$text" ] && [ "${text: -1}" != $'\n' ]; then
      select_refuse "the last line of the select file ends in no line feed"
      return 1
    fi
    while [ -n "$text" ]; do
      line=${text%%$'\n'*}
      text=${text#*$'\n'}
      count=$((count + 1))
      printf -v shown '%q' "$line"
      for entry in ${select_chosen[@]+"${select_chosen[@]}"}; do
        if [ "$entry" = "$line" ]; then
          select_refuse "line ${count} of the select file repeats an earlier line: ${shown}"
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
        select_refuse "line ${count} of the select file is no run line of this script: ${shown}"
        return 1
      fi
      select_chosen+=("$line")
    done
    if [ -e "$select_status" ] && [ ! -f "$select_status" ]; then
      select_refuse "RUN_ALL_CHECKS_STATUS names something other than a regular file"
      return 1
    fi
    if [ -e "$select_status" ] || [ -L "$select_status" ]; then
      select_refuse "RUN_ALL_CHECKS_STATUS names a path that exists already"
      return 1
    fi
  }

  # select_enter SCRIPT: enter the repository root, the parent of the folder of
  # SCRIPT, found by parameter expansion, then open the status path once, for
  # reading and writing, which creates the file and does not wait on a FIFO,
  # check what it opened, and write the mode record.
  select_enter() {
    local dir=.
    case $1 in
      */*) dir=${1%/*} ;;
    esac
    if ! cd -- "${dir:-/}/.." 2>/dev/null; then
      select_refuse "it cannot enter the repository root"
      return 1
    fi
    if ! { exec {select_fd}<> "$select_status"; } 2>/dev/null; then
      select_refuse "it cannot open the status file"
      return 1
    fi
    if [ ! -f "/dev/fd/${select_fd}" ]; then
      select_refuse "RUN_ALL_CHECKS_STATUS names something other than a regular file"
      return 1
    fi
    if [ -s "/dev/fd/${select_fd}" ] || [ -L "$select_status" ]; then
      select_refuse "RUN_ALL_CHECKS_STATUS names a path that exists already"
      return 1
    fi
    select_record mode select-v1
    if [ "$select_broken" -ne 0 ]; then
      select_refuse "it cannot write the status file"
      return 1
    fi
  }

  # select_record FIELD...: write 1 status record, its fields separated by tabs,
  # with SIGXFSZ ignored during the write only, and add it to select_written;
  # note a record that could not be written, after which it writes none.
  select_record() {
    local IFS=$'\t' record
    [ "$select_broken" -eq 0 ] || return 0
    record="$*"$'\n'
    trap '' XFSZ
    if printf '%s' "$record" >&"$select_fd" 2>/dev/null; then
      select_written+=$record
    else
      select_broken=1
    fi
    trap - XFSZ
  }

  # select_clock: set select_clock_us to EPOCHREALTIME in microseconds, or to
  # nothing where bash lacks it or it has another form, and select_clock_s to
  # SECONDS, or to nothing where it is not a whole number.
  select_clock() {
    local form='^([0-9]{1,12})[.,]([0-9]{6})$' whole='^[0-9]{1,15}$'
    select_clock_us=
    select_clock_s=
    if [[ ${EPOCHREALTIME-} =~ $form ]]; then
      select_clock_us=$((10#${BASH_REMATCH[1]} * 1000000 + 10#${BASH_REMATCH[2]}))
    fi
    if [[ ${SECONDS-} =~ $whole ]]; then
      select_clock_s=$((10#$SECONDS))
    fi
  }

  # select_run COMMAND...: record that select mode reached the run line, and run
  # the command, unpiped and without the status descriptor, only when the select
  # file names it, recording its result and its time. It declares no local
  # variable, since a command inherits the exported value of a local one.
  select_run() {
    select_name="$*"
    select_record seen "$select_name"
    for select_entry in ${select_chosen[@]+"${select_chosen[@]}"}; do
      if [ "$select_entry" = "$select_name" ]; then
        printf '==> %s\n' "$select_name"
        select_clock
        select_start_us=$select_clock_us
        select_start_s=$select_clock_s
        "$@" {select_fd}>&-
        select_rc=$?
        select_clock
        if [ -n "$select_start_us" ] && [ -n "$select_clock_us" ] && [ "$select_clock_us" -ge "$select_start_us" ]; then
          printf -v select_seconds '%d.%06d' $(((select_clock_us - select_start_us) / 1000000)) \
            $(((select_clock_us - select_start_us) % 1000000))
        elif [ -n "$select_start_s" ] && [ -n "$select_clock_s" ] && [ "$select_clock_s" -ge "$select_start_s" ]; then
          select_seconds=$((select_clock_s - select_start_s))
        else
          select_seconds=0
        fi
        select_ran+=("$select_name")
        select_record result "$select_name" "$select_rc" "$select_seconds"
        if [ "$select_rc" -ne 0 ]; then
          printf '==> exit %s: %s\n' "$select_rc" "$select_name"
          failed+=("$select_name (exit $select_rc)")
        fi
        return 0
      fi
    done
  }

  # select_intact: return 0 when the status file, read anew through its
  # descriptor, holds exactly the records that this run wrote to it.
  select_intact() {
    select_read "/dev/fd/${select_fd}" && [ "$select_text" = "$select_written" ]
  }

  # select_finish: record and count as failed each selected line that never ran,
  # count as failed a status path that no longer names the file of the records,
  # a status file that holds what this run did not write and a record that
  # could not be written, write the exit record, name what failed, and exit 1,
  # or 3 when nothing failed.
  select_finish() {
    local entry item found code=3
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
        select_record never-run "$entry"
        failed+=("$entry (selected, never run)")
      fi
    done
    if ! [ "$select_status" -ef "/dev/fd/${select_fd}" ]; then
      printf '==> the status path no longer names the file that the records went to\n'
      failed+=("the status file ${select_status} (replaced during the run)")
    fi
    if [ "$select_broken" -eq 0 ] && ! select_intact; then
      printf '==> the status file holds what this run did not write to it\n'
      failed+=("the status file ${select_status} (written to by another process)")
    fi
    if [ "${#failed[@]}" -gt 0 ]; then
      code=1
    fi
    select_record exit "$code"
    if [ "$select_broken" -ne 0 ]; then
      printf '==> a record could not be written to the status file\n'
      failed+=("the status file ${select_status} (a record could not be written)")
    fi
    exec {select_fd}>&-
    if [ "${#failed[@]}" -gt 0 ]; then
      printf '==> %s of the commands failed:\n' "${#failed[@]}"
      printf '  %s\n' "${failed[@]}"
      exit 1
    fi
    printf '==> every selected command passed\n'
    exit 3
  }

  select_setup "$0" || exit 2
  unset CDPATH
  select_enter "$0" || exit 2

  # run COMMAND...: hand the command to select_run.
  run() {
    select_run "$@"
  }
else
  set --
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

if [ "$#" -gt 0 ]; then
  select_finish
fi
if [ "${#failed[@]}" -gt 0 ]; then
  printf '==> %s of the commands failed:\n' "${#failed[@]}"
  printf '  %s\n' "${failed[@]}"
  exit 1
fi
printf '==> every command passed\n'
exit 0
