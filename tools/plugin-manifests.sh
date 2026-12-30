#!/usr/bin/env bash
#
# The Plugin manifests job of plugin-validate.yml, on the pinned Claude Code
# CLI, which this script never installs. tools/run_all_checks.sh runs it as the
# run line bash tools/plugin-manifests.sh, from the repository root, and the
# script reads the workflow and the skills by paths relative to that folder.
# plugin_manifests reads the version that plugin-validate.yml pins in
# CLAUDE_CODE_VERSION. It fails when the workflow pins none, when claude is
# missing, when claude --version fails or reports another version, and when
# no staging folder can be made. Otherwise it runs the 3 validations of that
# job, the staged skills directory included, each to its end, and returns 1
# when any of them, or the mkdir or the cp that stages the skills, failed. It
# puts no pipe on a claude plugin validate; it
# reads the output of sed and of claude --version through a command
# substitution, which is a pipe. tools/test-run-all-checks.py reads the
# validations from the lines of the function that start with "  claude " and
# end with " || status=1", runs this file with a stub claude, and fails unless
# the sha256 of this file is the one it records.
set -uo pipefail

plugin_manifests() {
  local pin version staged status=0
  pin="$(sed -n 's/^  CLAUDE_CODE_VERSION: "\([0-9][0-9.]*\)"$/\1/p' .github/workflows/plugin-validate.yml)"
  if [ -z "$pin" ]; then
    echo "plugin-manifests: plugin-validate.yml pins no CLAUDE_CODE_VERSION" >&2
    return 1
  fi
  if ! command -v claude >/dev/null 2>&1; then
    echo "plugin-manifests: claude is not installed; install @anthropic-ai/claude-code@${pin}" >&2
    return 1
  fi
  version="$(claude --version)" || return 1
  case "$version" in
    "$pin" | "$pin "*) ;;
    *)
      echo "plugin-manifests: claude --version reports ${version:-nothing}, not the pinned ${pin}" >&2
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

plugin_manifests
