#!/usr/bin/env bash
#
# Keeps the portable renderings of the skill in step with the source and within
# their size labels.
#
# The size-labelled family in site/downloads/:
#   cleanlanguage-instructions.md      the canonical file; always byte-equal to the largest
#                                      size-labelled rendering (29k for now).
#   cleanlanguage-instructions-29k.md  the largest rendering; GENERATED from the skill by
#                                      tools/build-portable-text.py, byte-equal to
#                                      cleanlanguage-instructions.md (<= 29000 chars).
#   cleanlanguage-instructions-11k.md  a hand-maintained condensed rendering (<= 11000 chars).
#   cleanlanguage-instructions-8k.md   a hand-maintained further-condensed rendering (<= 8000
#                                      chars) for assistants that cap instruction length.
#
# The generated files are checked byte-for-byte by build-portable-text.py --check.
# The instructions page embeds cleanlanguage-instructions.md; tools/build-site.py generates
# it, --update regenerates it, and build-site.py --check and
# check-instructions-page.py verify the embed.
# The hand-maintained files cannot be compared byte for byte, so this gate records
# a hash of the skill source (SKILL.md and every reference); when the skill changes
# the hash no longer matches and the gate fails until a maintainer reconciles both
# hand-maintained files and the short skill of the plugin, and re-records with
# --update. It also checks that every
# file opens with the canonical first line, that the Version agrees across the
# skill and all files, that the skill carries a well-formed Released line when
# its version sorts above the undated baseline and that every file carries the
# same Released value as the skill (or none when the skill has none), that
# cleanlanguage-instructions.md and cleanlanguage-instructions-29k.md are byte-equal, and that every
# size-labelled file is within its label.
#
# Last, after the source hash, it checks the release notes of the skill's
# version: release-notes/<version>.md, which the release workflow publishes
# with --notes-file, must pass the release notes checker that the workflow
# runs before it publishes, tools/release-notes-text.py. It refuses a file
# that is missing, is not a regular file, lies behind a symbolic link or is
# not named <version>.md, and one that does not follow the release notes
# format: valid UTF-8 with a line feed at the end of every line, a first
# line that is exactly "<!-- Release notes of version <version> -->" for the
# version in its name, then empty lines and at least 1 bullet line of plain
# text from a closed set of characters with at least 1 letter and no version
# number other than the version of the file. The checker prints its reason
# before the message of this gate; a reason about a line names the first
# line that breaks a rule. It checks the shape of the notes only; what they
# say, and whether they describe the release, is checked by human review, in
# the reviewed pull request that adds the notes and in the maintainer's merge
# of it. The check job of portable-text-sync.yml runs this gate on every pull
# request and push to main, apart from the release workflow and its
# triggers, so missing or invalid notes of a version bump are reported here,
# on its pull request. The release workflow checks the notes again in its
# publish step, before its own tag operations and the create call: on a
# dispatch, before it pushes or moves the tag; on a tag push, after that push
# has already put the tag on origin. --update does not check the notes, so a
# bump can be recorded before its notes are written.
#
# Usage:
#   tools/check-portable-text-sync.sh            Check; exit non-zero on drift.
#   tools/check-portable-text-sync.sh --update   Regenerate, verify, record the hash.

set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_root}"

recorded_file="tools/portable-text-skill-source.sha256"
canonical="site/downloads/cleanlanguage-instructions.md"
twin29="site/downloads/cleanlanguage-instructions-29k.md"
eleven="site/downloads/cleanlanguage-instructions-11k.md"
eight="site/downloads/cleanlanguage-instructions-8k.md"
# The short skill of the plugin, hand-maintained from the skill as the 2 files above are.
short_skill="cleanlanguage/skills/cleanlanguage-short/SKILL.md"
hand_maintained=("${eleven}" "${eight}" "${short_skill}")
all_files=("${canonical}" "${twin29}" "${eleven}" "${eight}")
opening="This is the Clean Language skill, written out as rules. Apply it to the writing in this conversation unless I tell you not to."

# The first Version: line is authoritative and must be a bare X.Y.Z, the same
# strict rule the release gates apply. A malformed first line is rejected (empty
# output), never skipped to a later matching line; callers treat empty as an
# error.
#
# One shared strict extractor, tools/skill-version.py, does the reading and
# validation, so this helper agrees with the workflow, the dry run, and the
# Python gates byte for byte (including on CRLF, a lone CR, and a NUL). It reads
# the file directly, so there is no early-quit pipe and no SIGPIPE on a large
# file. The contract callers rely on under set -e is unchanged: exit 0 always,
# printing the version on success and nothing on any failure (2>/dev/null || true
# absorbs the extractor's error message and non-zero exit).
version_of() {
  python3 -I tools/skill-version.py "$1" 2>/dev/null || true
}

# released_of FILE: print the Released date of FILE, or nothing when it has no
# line, and return 0; otherwise report why the line cannot be accepted and
# return 1. The one shared strict extractor, tools/skill-release-date.py, does
# the reading, run in its --json mode by tools/skill-release-date-client.py
# as its client, which gives a content verdict only from a reply that meets the
# contract: exit 0 prints the date, 13 means no line, 11 is malformed content,
# 14 is an unreadable file, and anything else (16 when the client found the
# extractor unavailable, 1 or 2 from a broken or missing client, 127, an
# interpreter failure) means the tool itself is unavailable or crashed, which
# is reported as that, never as malformed content. Every exit but 0 and 13
# fails closed.
# The client writes to one stream only: on exit 0 the value on stdout, and on
# any other exit its message on stderr with nothing on stdout. The first read
# in released_of, the baseline probe and the requires-date call below capture
# both streams, so an unavailable branch can relay the line in which the
# client names its reason (relay_client) before its own message, and a value
# is checked for its form before it is used. The second read in released_of,
# for a malformed line (exit 11) or an unreadable file (exit 14), captures
# stderr only, where the client writes its reason, and discards stdout.
relay_client() {
  [ -z "$1" ] || printf '%s\n' "$1" >&2
}
released_of() {
  local out rc=0
  out="$(python3 -I tools/skill-release-date-client.py extract-file "$1" 2>&1)" || rc=$?
  case "${rc}" in
    0)
      if ! [[ "${out}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
        echo "tools/skill-release-date.py gave an unexpected answer (${out:-nothing}) for the Released line of $1." >&2
        return 1
      fi
      printf '%s\n' "${out}"
      ;;
    13) ;;
    11)
      echo "Malformed Released: line in $1: $(python3 -I tools/skill-release-date-client.py extract-file "$1" 2>&1 >/dev/null || true)" >&2
      return 1
      ;;
    14)
      echo "Could not read $1 for its Released line: $(python3 -I tools/skill-release-date-client.py extract-file "$1" 2>&1 >/dev/null || true)" >&2
      return 1
      ;;
    *)
      relay_client "${out}"
      echo "tools/skill-release-date.py is unavailable or crashed (exit ${rc}) reading $1, so its Released line could not be checked." >&2
      return 1
      ;;
  esac
}

check_common() {
  local f
  for f in "${all_files[@]}"; do
    [ -f "${f}" ] || { echo "Missing ${f}." >&2; return 1; }
    if [ "$(head -1 "${f}")" != "${opening}" ]; then
      echo "${f} does not open with the canonical first line." >&2; return 1
    fi
  done
  local sv
  sv="$(version_of cleanlanguage/skills/cleanlanguage/SKILL.md)"
  [ -n "${sv}" ] || { echo "No valid bare X.Y.Z Version: line in cleanlanguage/skills/cleanlanguage/SKILL.md." >&2; return 1; }
  for f in "${all_files[@]}"; do
    if [ "$(version_of "${f}")" != "${sv}" ]; then
      echo "Version disagreement: SKILL.md=${sv}, ${f}=$(version_of "${f}")." >&2; return 1
    fi
  done
  # The Released line, read everywhere through released_of. G1: the
  # skill must carry the line when its version sorts above the baseline the
  # extractor declares (the last undated release), and may omit it at or below
  # that baseline; the extractor decides that comparison (its
  # requires_release_date op), so
  # no copy of the rule lives here. G2: every rendering carries the same parsed
  # value as the skill, or none when the skill has none; parsed values are
  # compared because the hand-maintained files carry no trailing hard-break
  # spaces. The client is probed first (baseline), so a missing or broken tool
  # is reported as unavailable before any content is judged.
  local sr baseline requirement fr prc=0
  baseline="$(python3 -I tools/skill-release-date-client.py baseline 2>&1)" || prc=$?
  if [ "${prc}" -ne 0 ] || ! [[ "${baseline}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    relay_client "${baseline}"
    echo "tools/skill-release-date.py is unavailable or broken (probe exit ${prc}), so the Released lines could not be checked." >&2
    return 1
  fi
  sr="$(released_of cleanlanguage/skills/cleanlanguage/SKILL.md)" || return 1
  if [ -z "${sr}" ]; then
    prc=0
    requirement="$(python3 -I tools/skill-release-date-client.py requires-date "${sv}" 2>&1)" || prc=$?
    case "${prc}" in
      0) ;;
      11) echo "tools/skill-release-date.py rejected the version ${sv} as malformed: ${requirement}" >&2; return 1 ;;
      *)
        relay_client "${requirement}"
        echo "tools/skill-release-date.py is unavailable or crashed (exit ${prc}) deciding whether ${sv} needs a Released line." >&2
        return 1
        ;;
    esac
    if [ "${requirement}" = "required" ]; then
      echo "cleanlanguage/skills/cleanlanguage/SKILL.md is version ${sv}, above the undated baseline ${baseline}, but has no Released: YYYY-MM-DD line directly after its Version line." >&2
      return 1
    elif [ "${requirement}" != "optional" ]; then
      echo "tools/skill-release-date.py gave an unexpected answer (${requirement:-nothing}) for whether ${sv} needs a Released line." >&2
      return 1
    fi
  fi
  for f in "${all_files[@]}"; do
    fr="$(released_of "${f}")" || return 1
    if [ "${fr}" != "${sr}" ]; then
      echo "Released disagreement: SKILL.md=${sr:-absent}, ${f}=${fr:-absent}." >&2; return 1
    fi
  done
  # The canonical file mirrors the largest rendering byte-for-byte.
  if ! cmp -s "${canonical}" "${twin29}"; then
    echo "${canonical} is not byte-equal to ${twin29}." >&2; return 1
  fi
  # Every size-labelled file must stay within its label. The 29k twin is
  # byte-equal to the canonical file (checked above), so 1 count covers both.
  # Each count is that of wc -m; where wc -m gives bytes, the gate compares a
  # file's bytes, not its characters, with its label. On a UTF-8 file, GNU
  # coreutils 9.7 wc -m gave its bytes in the C and POSIX locales and its
  # characters in the C.UTF-8 and en_US.UTF-8 locales; uutils coreutils
  # 0.10.0 wc -m gave its characters in all 4.
  local n
  n="$(wc -m < "${eight}")"
  [ "${n}" -le 8000 ] || { echo "${eight} is ${n} chars, over its 8000 label." >&2; return 1; }
  n="$(wc -m < "${eleven}")"
  [ "${n}" -le 11000 ] || { echo "${eleven} is ${n} chars, over its 11000 label." >&2; return 1; }
  n="$(wc -m < "${canonical}")"
  [ "${n}" -le 29000 ] || { echo "${canonical} is ${n} chars, over its 29000 label." >&2; return 1; }
}

mapfile -t skill_files < <(printf '%s\n' "cleanlanguage/skills/cleanlanguage/SKILL.md"; find cleanlanguage/skills/cleanlanguage/references -type f -name '*.md' | sort)
for f in "${skill_files[@]}"; do [ -f "${f}" ] || { echo "Missing skill file: ${f}" >&2; exit 1; }; done
computed="$(for f in "${skill_files[@]}"; do printf '%s  %s\n' "$(sha256sum "${f}" | cut -d' ' -f1)" "${f}"; done | sha256sum | cut -d' ' -f1)"

if [ "${1:-}" = "--update" ]; then
  # Refuse to bless stale condensed files: if the source hash changed but a
  # hand-maintained rendering was not touched, the reconciliation did not happen.
  if [ -f "${recorded_file}" ] && [ "${computed}" != "$(tr -d '[:space:]' < "${recorded_file}")" ]; then
    for f in "${hand_maintained[@]}"; do
      if git -C "${repo_root}" diff --quiet HEAD -- "${f}" 2>/dev/null && [ "${2:-}" != "--force" ]; then
        echo "The skill source changed but ${f} was not modified; reconcile it, or pass --force if no change is needed." >&2
        exit 1
      fi
    done
  fi
  python3 -I tools/build-portable-text.py >/dev/null
  python3 -I tools/build-site.py >/dev/null
  check_common || { echo "Refusing to record: the portable files failed a common check." >&2; exit 1; }
  python3 -I tools/build-portable-text.py --check || { echo "Refusing to record: a generated file is out of date." >&2; exit 1; }
  printf '%s\n' "${computed}" > "${recorded_file}"
  echo "Recorded skill-source hash ${computed}. Reconcile the condensed files with the skill before committing."
  exit 0
fi

python3 -I tools/build-portable-text.py --check
check_common

[ -f "${recorded_file}" ] || { echo "Missing ${recorded_file}. Record with --update." >&2; exit 1; }
recorded="$(tr -d '[:space:]' < "${recorded_file}")"
if [ "${computed}" != "${recorded}" ]; then
  cat >&2 <<EOF
The skill source changed but the condensed portable files were not reconciled.
Review ${eleven}, ${eight} and ${short_skill}, bring them into line with the skill, then re-record:
  tools/check-portable-text-sync.sh --update
Recorded: ${recorded}
Computed: ${computed}
EOF
  exit 1
fi
# check_common has read a valid version from SKILL.md, so this read succeeds.
skill_version="$(version_of cleanlanguage/skills/cleanlanguage/SKILL.md)"
notes="release-notes/${skill_version}.md"
if ! python3 -I tools/release-notes-text.py "${notes}"; then
  echo "SKILL.md names version ${skill_version}, but its release notes file ${notes} is missing, is not a regular file, or does not follow the release notes format, whose first line names version ${skill_version} (see the reason above). Commit the high-level notes of version ${skill_version} as ${notes} with the version bump: the release workflow publishes that file as the notes of v${skill_version} and refuses to publish without it." >&2
  exit 1
fi
echo "Portable files reconciled with the skill source (${computed}); generated files are current; the release notes of version ${skill_version} are in ${notes}."
