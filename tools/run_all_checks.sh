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
# file names, and records what it reached and ran in the status file. Each line
# of the select file is the text after "run " of 1 run line of this script, and
# ends in a line feed; an empty file selects no run line. Before it runs any
# command, the script refuses with exit 2, and writes no status record, when
# only 1 of the 2 variables is set, when either is not an absolute path, when
# it reads no run line from its own file, as when bash reads the script from
# its standard input, when the select file is not a regular file or cannot be
# read, when it holds a NUL byte, a line that repeats an earlier one or a last
# line that ends in no line feed, when a line of it, an empty line included, is
# no run line of this script, and when it cannot write the status file. An
# unknown line is an error, never a skip. Otherwise it writes the status file
# anew, 1 record per line and its fields separated by tabs: first
# "mode select-v1"; then "seen CMD" for each run line it reaches, in order,
# selected or not; and after each selected command "result CMD RC SECONDS",
# where RC is the exit status and SECONDS the time the command took. That time
# comes from EPOCHREALTIME, to 6 decimals; where bash lacks it, or it runs
# backwards, the time comes from SECONDS, in whole seconds and never below 0.
# A run line that is not selected prints nothing and runs nothing. Select mode
# uses bash builtins only and puts no pipe on a command. It exits 3 when every
# selected command passed, so that a selected run never reads as the full pass
# of exit 0, and it exits 1, naming what failed, when a selected command failed,
# when a selected line was never run, or when a status record could not be
# written. With neither variable set, the script runs every run line, as
# described above.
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
# write temporary files or temporary git worktrees, as in CI.
set -uo pipefail

# The state of select mode that is read before select mode sets it, set here so
# that no variable of the environment presets it.
select_mode=0
status_broken=0
roster=()
chosen=()
ran=()

# refuse MESSAGE: report a select-mode setting that the script refuses.
refuse() {
  printf 'run_all_checks: select mode refused: %s\n' "$1" >&2
}

# select_setup SCRIPT: read the run lines of SCRIPT and the select file, refuse
# a malformed or unknown line of it, and write the mode record.
select_setup() {
  local line entry known shown count=0
  if [ -z "${RUN_ALL_CHECKS_SELECT+x}" ] || [ -z "${RUN_ALL_CHECKS_STATUS+x}" ]; then
    refuse "it needs both RUN_ALL_CHECKS_SELECT and RUN_ALL_CHECKS_STATUS"
    return 1
  fi
  select_file=$RUN_ALL_CHECKS_SELECT
  status_file=$RUN_ALL_CHECKS_STATUS
  case $select_file in
    /*) ;;
    *) refuse "RUN_ALL_CHECKS_SELECT is not an absolute path"; return 1 ;;
  esac
  case $status_file in
    /*) ;;
    *) refuse "RUN_ALL_CHECKS_STATUS is not an absolute path"; return 1 ;;
  esac
  while IFS= read -r line || [ -n "$line" ]; do
    case $line in
      "run "?*) roster+=("${line#run }") ;;
    esac
  done < "$1"
  if [ "${#roster[@]}" -eq 0 ]; then
    refuse "it read no run line from this script's own file"
    return 1
  fi
  if [ ! -f "$select_file" ]; then
    refuse "the select file is not a regular file"
    return 1
  fi
  if IFS= read -r -d '' line < "$select_file"; then
    refuse "the select file holds a NUL byte"
    return 1
  fi
  while IFS= read -r line; do
    count=$((count + 1))
    printf -v shown '%q' "$line"
    for entry in ${chosen[@]+"${chosen[@]}"}; do
      if [ "$entry" = "$line" ]; then
        refuse "line ${count} of the select file repeats an earlier line: ${shown}"
        return 1
      fi
    done
    known=0
    for entry in "${roster[@]}"; do
      if [ "$entry" = "$line" ]; then
        known=1
        break
      fi
    done
    if [ "$known" -eq 0 ]; then
      refuse "line ${count} of the select file is no run line of this script: ${shown}"
      return 1
    fi
    chosen+=("$line")
  done < "$select_file" || {
    refuse "the select file cannot be read"
    return 1
  }
  if [ -n "$line" ]; then
    refuse "the last line of the select file ends in no line feed"
    return 1
  fi
  if ! printf 'mode\tselect-v1\n' > "$status_file"; then
    refuse "it cannot write the status file"
    return 1
  fi
}

# record FIELD...: append 1 status record, its fields separated by tabs, and
# note a record that could not be written.
record() {
  local IFS=$'\t'
  printf '%s\n' "$*" >> "$status_file" || status_broken=1
}

# clock: set clock_us to EPOCHREALTIME in microseconds, or to nothing where bash
# lacks it or it has another form, and clock_s to SECONDS.
clock() {
  local form='^([0-9]+)[.,]([0-9]{6})$'
  clock_s=${SECONDS-0}
  clock_us=
  if [[ ${EPOCHREALTIME-} =~ $form ]]; then
    clock_us=$((10#${BASH_REMATCH[1]} * 1000000 + 10#${BASH_REMATCH[2]}))
  fi
}

# run_selected COMMAND...: record that select mode reached the run line, and
# run the command, unpiped, only when the select file names it, recording its
# result and its time.
run_selected() {
  local name="$*" entry start_us start_s status seconds
  record seen "$name"
  for entry in ${chosen[@]+"${chosen[@]}"}; do
    if [ "$entry" = "$name" ]; then
      printf '==> %s\n' "$name"
      clock
      start_us=$clock_us
      start_s=$clock_s
      "$@"
      status=$?
      clock
      if [ -n "$start_us" ] && [ -n "$clock_us" ] && [ "$clock_us" -ge "$start_us" ]; then
        printf -v seconds '%d.%06d' $(((clock_us - start_us) / 1000000)) $(((clock_us - start_us) % 1000000))
      else
        seconds=$((clock_s - start_s))
        if [ "$seconds" -lt 0 ]; then
          seconds=0
        fi
      fi
      ran+=("$name")
      record result "$name" "$status" "$seconds"
      if [ "$status" -ne 0 ]; then
        printf '==> exit %s: %s\n' "$status" "$name"
        failed+=("$name (exit $status)")
      fi
      return 0
    fi
  done
}

# select_finish: count as failed each selected line that never ran, and the
# status file when a record could not be written to it.
select_finish() {
  local entry item found
  for entry in ${chosen[@]+"${chosen[@]}"}; do
    found=0
    for item in ${ran[@]+"${ran[@]}"}; do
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
  if [ "$status_broken" -ne 0 ]; then
    printf '==> a record could not be written to the status file\n'
    failed+=("the status file ${status_file} (a record could not be written)")
  fi
}

if [ -n "${RUN_ALL_CHECKS_SELECT+x}" ] || [ -n "${RUN_ALL_CHECKS_STATUS+x}" ]; then
  select_mode=1
  select_setup "$0" || exit 2
fi

unset CDPATH
cd "$(dirname "$0")/.." || exit 1

failed=()

# run COMMAND...: print the command, run it unpiped, and record a nonzero exit;
# in select mode, hand the command to run_selected.
run() {
  if [ "$select_mode" -eq 1 ]; then
    run_selected "$@"
    return 0
  fi
  printf '==> %s\n' "$*"
  "$@"
  local status=$?
  if [ "$status" -ne 0 ]; then
    printf '==> exit %s: %s\n' "$status" "$*"
    failed+=("$* (exit $status)")
  fi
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

if [ "$select_mode" -eq 1 ]; then
  select_finish
fi
if [ "${#failed[@]}" -gt 0 ]; then
  printf '==> %s of the commands failed:\n' "${#failed[@]}"
  printf '  %s\n' "${failed[@]}"
  exit 1
fi
if [ "$select_mode" -eq 1 ]; then
  printf '==> every selected command passed\n'
  exit 3
fi
printf '==> every command passed\n'
exit 0
