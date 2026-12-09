#!/usr/bin/env bash
#
# Runs on this machine the run text of the workflow steps that
# tools/test-run-all-checks.py reads, the steps of the 20 workflows under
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
# write temporary files or temporary git worktrees, as in CI.
#
# The site ledger: before the first run line, tools/battery-site-ledger.py
# create builds a venv in a temporary folder, with system site packages, whose
# site-packages holds a .pth hook that appends one record per child in which
# site runs, and this script puts the venv's bin at the head of PATH and the
# physical folder that holds the temporary folder in TMPDIR. Each run
# line is enclosed in a begin mark and an end mark that carries its exit status.
# After the last run line, or from the EXIT trap that the lines before the first
# run line set when no line has checked the ledger (a job of a split battery
# that runs those lines, one run line and a tail of its own), check compares
# every record with the reviewed
# allowlist tools/battery-site-ledger.tsv and fails the run on a record that no
# row of its run line matches, on a row with no match under a run line that
# exited 0, on a malformed ledger or allowlist, and on a lost arming or a failed
# closing canary; it removes the folder on success and keeps and prints it on
# failure. The first record of each run line's own python3, the one whose argv
# is that run line, is exempt. A failed create stops the script before the
# first run line; a failed mark or check is recorded as a failed command, and a
# check that fails in the EXIT trap makes the script exit 1. A
# hook error ends the child with exit 97 and leaves no record, so a command that
# checks the exit fails visibly; one that tolerates any exit hides it, and check
# then sees it only as a stale row. No setting turns the ledger off.
set -uo pipefail

unset CDPATH
cd "$(dirname "$0")/.." || exit 1

failed=()

# The site ledger: a venv whose site-packages records every child in which site
# runs, put at the head of PATH for every command below. A relative TMPDIR gives
# a relative folder, which a child that changes its folder would read from there
# and so miss the venv; the folder is made absolute from the repository root,
# then physical (no symlink and no .. component), so that create, mark, check
# and every child name one folder by one spelling. Every command below gets the
# folder that holds the ledger folder, so spelled, as TMPDIR, so check knows the
# temporary root exactly from the ledger folder and never has to guess it; the
# root is TMPDIR's own folder with no folder added below it, so a socket path
# under it grows by no more than the physical spelling adds.
ledger_dir="$(mktemp -d)" || exit 1
case "$ledger_dir" in
  /*) ;;
  *) ledger_dir="$PWD/$ledger_dir" ;;
esac
ledger_dir="$(cd -P -- "$ledger_dir" && pwd -P)" || exit 1
python3 -I -S tools/battery-site-ledger.py create "$ledger_dir" || exit 1
PATH="$ledger_dir/venv/bin:$PATH"
TMPDIR="${ledger_dir%/*}"
export PATH TMPDIR
ledger_checked=0

# ledger_check: check the site ledger once and record a failure.
ledger_check() {
  ledger_checked=1
  if ! python3 -I -S tools/battery-site-ledger.py check "$ledger_dir" "$$"; then
    failed+=("site ledger check (exit 1)")
    return 1
  fi
}

# ledger_exit: the EXIT trap. The build host may split this script into jobs
# that each run the lines above, one run line and a tail of their own, never the
# check after the last run line; so a shell that exits with its ledger still
# unchecked checks it here and exits 1 when that check fails.
ledger_exit() {
  local status=$?
  if [ "$ledger_checked" -eq 0 ] && ! ledger_check; then
    printf '==> site ledger check (exit 1)\n'
    exit 1
  fi
  exit "$status"
}
trap ledger_exit EXIT

# run COMMAND...: mark its start in the site ledger, print the command, run it
# unpiped, record a nonzero exit, and mark its end with its exit status.
run() {
  python3 -I -S tools/battery-site-ledger.py mark "$ledger_dir" begin "$*" ||
    failed+=("site ledger begin mark: $* (exit 1)")
  printf '==> %s\n' "$*"
  "$@"
  local status=$?
  if [ "$status" -ne 0 ]; then
    printf '==> exit %s: %s\n' "$status" "$*"
    failed+=("$* (exit $status)")
  fi
  python3 -I -S tools/battery-site-ledger.py mark "$ledger_dir" end "$status" "$*" ||
    failed+=("site ledger end mark: $* (exit 1)")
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
# draft-guard.yml
run python3 -I tools/build-site.py --main-guard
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
run python3 -I tools/test-child-launch-site.py
run python3 -I tools/test-battery-site-ledger.py

ledger_check

if [ "${#failed[@]}" -gt 0 ]; then
  printf '==> %s of the commands failed:\n' "${#failed[@]}"
  printf '  %s\n' "${failed[@]}"
  exit 1
fi
printf '==> every command passed\n'
exit 0
