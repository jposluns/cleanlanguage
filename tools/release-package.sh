#!/usr/bin/env bash
#
# Builds the skill release zip and proves its contents before anything ships.
#
# Everything here reads the git tree at HEAD, never the checkout's filesystem
# metadata. Filesystem permission bits vary by machine (an ACL can add execute
# bits the repository never recorded), so a check that read them would pass on
# one machine and fail on another. The git tree is identical everywhere the
# commit exists, and the archive is stamped from the commit and ordered, so
# the same commit rebuilt with the same zip binary gives the same
# bytes and checksum; different zip builds can differ, so a digest is
# comparable only between builds made with the same zip binary.
#
# Each step resolves HEAD anew when it reads it, so a HEAD that moves during a
# build (a commit or checkout in the same repository while it runs) can give
# the skill zip and the plugin zip 2 commits; the cross-archive check catches
# only a shared file that differs. Do not move HEAD while a build runs.
#
# What it does, in order:
#
#   1. Reads the version from the first Version: line in cleanlanguage/skills/cleanlanguage/SKILL.md
#      at HEAD and requires a bare X.Y.Z, the rule the 2 release gates apply
#      (tools/check-release-links.py also refuses an X.Y.Z that is not in
#      canonical form, such as 01.0.14);
#      with --tag, fails unless the tag is v<version>. Also requires the
#      skill name line and at least 1 Markdown reference, the 2 structural
#      checks the previous inline validation enforced. Reads the Released line
#      through tools/skill-release-date.py, run in its --json mode by
#      tools/skill-release-date-client.py, and fails on a malformed
#      one, and on a missing one when the version sorts above the undated
#      baseline, whether or not --release-date is given; --release-date adds
#      the check that the line is present, at any version, and names that date.
#      When the Claude Code manifest at HEAD declares the short skill, by
#      ./skills/cleanlanguage-8k in its skills list, also requires
#      cleanlanguage/skills/cleanlanguage-8k/SKILL.md at HEAD and fails
#      unless its Version and Released lines, read in the same 2 ways, name
#      the version and the date of cleanlanguage/skills/cleanlanguage/SKILL.md.
#   2. Requires every git entry under cleanlanguage/ to carry mode 100644,
#      which rejects executable files (100755), symlinks (120000), and
#      submodules (160000) in 1 comparison.
#   3. Requires every path to match the package allowlist by shape:
#      skills/cleanlanguage/SKILL.md, the short skill at
#      skills/cleanlanguage-8k/SKILL.md, the Claude manifest at
#      .claude-plugin/plugin.json, the Agent Plugins manifest at plugin.json,
#      agent configuration in agents/, the CL_icon files in assets/, Markdown
#      references in skills/cleanlanguage/references/, and the licence files
#      LICENSE and NOTICE.md, and the files of updates/ that
#      tools/plugin-updates.sha256 at HEAD names, each of which must be at
#      HEAD with the sha256 that the table records; any other path under
#      updates/ fails. Apart from those files, this checks path shape and git mode, not file
#      content: a new flat Markdown reference under
#      skills/cleanlanguage/references/ is allowed, while a new directory, a
#      script extension, or any other nested path fails. So the bytes of a
#      program pass under an allowed name, such as a .md file in references/
#      or a .yaml file in agents/, and so do a table and a folder that change
#      together, with fewer or more files: tools/test-plugin-updates.py alone
#      holds the table to its 4 names. Then requires
#      cleanlanguage/LICENSE and cleanlanguage/NOTICE.md to exist at HEAD with
#      the same git blob as the root LICENSE and NOTICE.md, so the copies that
#      the skill zip and the plugin, which installs the cleanlanguage/ tree,
#      take from that tree hold the root files' bytes at HEAD; step 6 checks
#      the zip's own LICENSE and NOTICE.md against those blobs.
#   4. Requires every icon the ChatGPT interface configuration references to
#      exist in the package, whether the YAML quotes the path with double
#      quotes, single quotes, or none.
#   5. Lays out the package from git archive in src/ of its work folder,
#      removes both plugin manifests, which ship through the marketplace
#      rather than the zip, removes the short skill and the files of
#      updates/, which ship in the plugin zip only, moves SKILL.md and references/ from
#      skills/cleanlanguage/ up to cleanlanguage/, and zips the files under
#      1 top-level cleanlanguage/ folder (cleanlanguage/SKILL.md,
#      cleanlanguage/agents/, cleanlanguage/assets/,
#      cleanlanguage/references/, cleanlanguage/LICENSE,
#      cleanlanguage/NOTICE.md), the skill folder named as the skill, so the
#      zip holds exactly what git records under cleanlanguage/, licence files
#      included, minus both manifests, the short skill, updates/ and the
#      skills/cleanlanguage/ nesting,
#      whatever state the checkout is in.
#   6. Verifies the archive against an expected entry list derived from the
#      same git tree, less both manifests, the short skill and updates/ and with the
#      skills/cleanlanguage/ nesting removed, and verifies every
#      archived file's bytes against its git blob under cleanlanguage/, so a
#      git attribute such as export-subst cannot change the shipped bytes
#      unnoticed. Then holds the skill zip to the skill-only limits:
#      exactly 1 entry named SKILL.md, no .claude-plugin/ path component at
#      any depth, no entry under updates/, no entry whose name ends in .py,
#      .sh or .ps1, and at most 200 file entries.
#   7. Lays out the plugin zip from a 2nd, untouched git archive extraction in
#      plugin/ of the work folder, stamped and moded as in step 5, and zips it
#      with the same recipe under its 1 top-level cleanlanguage/ folder, so
#      the plugin zip holds exactly what git records under cleanlanguage/,
#      both manifests, the skills/cleanlanguage/ nesting, the files of
#      updates/, which the check of its structure requires, and, when HEAD
#      holds it, the short skill included. Writes
#      SHA256SUMS, the .sha256 files of the version-named skill zip and of
#      the plugin zip joined in LC_ALL=C name
#      order. Verifies the plugin zip's entry list against the git tree, its
#      structure (1 top-level folder, both manifests, the nested SKILL.md
#      and, when the Claude Code manifest declares it, the short skill), and
#      every entry's bytes against its git blob, then that
#      each skill zip entry equals its plugin zip entry byte for byte.
#   8. When flat_due reads the version as due, zips the files of
#      src/cleanlanguage/ with the same recipe, run in that folder, as
#      cleanlanguage-flat-<version>.zip, the flat zip, whose files stand at
#      its top level, and writes its .sha256. Requires its entry list to
#      equal the skill zip's with the cleanlanguage/ folder taken off each
#      name, no entry under a cleanlanguage/ folder or under updates/, no
#      entry whose name ends in .py, .sh or .ps1, and each entry to equal
#      its skill zip entry byte for byte. SHA256SUMS does not name the flat
#      zip.
#   9. Moves the 3 verified zips into dist/, then the flat zip when step 8
#      built it, then their .sha256 files, then SHA256SUMS. Steps 5 to 8 run
#      in 1 work folder that the build makes in dist/ with mktemp
#      (dist/.release-package.XXXXXX, mode 0700), so no unverified output
#      ever sits under an output name in dist/.
#
# It writes dist/cleanlanguage.zip, dist/cleanlanguage-<version>.zip,
# dist/cleanlanguage-plugin-<version>.zip, a .sha256 beside each, and
# dist/SHA256SUMS, 7 outputs, and when flat_due reads the version as due
# also dist/cleanlanguage-flat-<version>.zip and its .sha256, 9 outputs,
# only after every check passes. It writes no unversioned plugin zip.
#
# What it removes. Recursively, it removes only its own work folder, by the
# path that mktemp gave in this run; it never removes recursively a folder
# that it did not make in this run. Non-recursively, it removes each regular
# file in dist/ named cleanlanguage.zip, cleanlanguage-X.Y.Z.zip,
# cleanlanguage-plugin-X.Y.Z.zip or cleanlanguage-flat-X.Y.Z.zip (X, Y and Z
# each 1 or more ASCII digits),
# the .sha256 of any of them, or SHA256SUMS, before every
# check but the refusal of a linked or non-folder dist, and again on a
# failed exit, so that a refused build leaves no zip and no .sha256 that a
# reader could take for its own. It keeps every other entry of dist/,
# among them a folder with a work-folder name (.release-package. and 6
# characters) that an earlier build left: it removes such a folder only
# when this run made it. It makes dist/ before it lays out the package, so a
# build that fails after that point and started with no dist/ leaves an
# empty dist/.
#
# What it refuses, each with exit 1 and a message: a dist that is a
# symbolic link or that exists and is not a folder, before it removes
# anything; a removal at the start that fails; an object other than a
# regular file at 1 of the 7 names it writes or of the 2 flat names of the
# version, whether or not the version is due, once it knows the version
# and before it makes dist/ or its work folder; and a dist that is a
# symbolic link after it makes dist/. It moves each output from its work
# folder to the folder that holds the work folder, so the outputs land
# beside the folder that this run made; if that folder is no longer at the
# path that mktemp gave, the move fails, and so does the build.
#
# What it does not defend against, by decision: another process of the
# same user that renames or replaces dist/, the work folder or an entry of
# either while the build runs. Such a process can write to dist/ directly,
# and the packager reaches dist/ and its work folder by their paths, which
# such a process can change between 2 uses, so a use can reach another
# folder than the one that a check just before saw. The packager makes no
# claim for that case.
#
# A signal whose default action ends a process ends the build with exit 128
# plus the signal's number, such as 129, 130 or 143 for SIGHUP, SIGINT or
# SIGTERM, once the command in progress has ended, and counts as a failed
# exit, unless the signal was ignored when the build started (as SIGHUP is
# under nohup): bash cannot trap such a signal, so it does not end the
# build. A signal whose name the kill -l of the running shell does not
# know is left out of the traps, rather than ending the build at its
# start (see the traps below). The exit trap ignores the trapped signals
# while it runs, so 1 that arrives then leaves the exit code as it was,
# and its own commands inherit that, so 1 sent to the whole process group
# cannot end them either. A signal that arrives before the exit trap is
# set, when the build has removed and written nothing, leaves dist/ as it
# was. A refused build therefore leaves in dist/ no zip, no .sha256
# and no SHA256SUMS, unless a removal itself fails: the build then still
# fails, and an output that it could not remove stays. 3 signals that end
# a process run no trap: SIGKILL, which no process can trap, and signals 32
# and 33, which the C library keeps for its own use, so that a trap that
# bash sets for them does not take effect. Such a signal can leave the work
# folder in dist/ and, during the moves, a zip without its .sha256 or the
# .sha256 files without SHA256SUMS; the next build removes such outputs and
# keeps the folder.
# It never tags, pushes, or talks to the network.
#
# Usage:
#   tools/release-package.sh                 Build and verify at HEAD.
#   tools/release-package.sh --tag v1.0.12   Also require the tag to match.
#   tools/release-package.sh --release-date 2026-11-15
#                                            Also require the Released line
#                                            to be present and to name that
#                                            UTC day.
#
# Exit codes:
#   0  built and verified
#   1  a validation or layout check failed
#   128 + n      ended by the signal numbered n, from 129 to 192, such as
#                129, 130 and 143 for SIGHUP, SIGINT and SIGTERM, unless
#                that signal was ignored when the build started
#   other codes  the exit code of a command that failed, such as zip, mv
#                or git, which set -e passes through unchanged and the
#                exit trap keeps; such a command can also give 1 or 1 of
#                the codes from 129 to 192

set -euo pipefail

# Glob and match options can come from the environment (BASHOPTS or
# SHELLOPTS) or from a file that BASH_ENV names: failglob would end the
# removal below at a glob that matches nothing, noglob would hide the
# entries of dist/ from it, and nocasematch would let its name test match
# a name in another letter case. A GLOBIGNORE that the shell assigns drops
# the names it matches from what a glob gives. Bash 5.3.9 does not apply a
# GLOBIGNORE taken from the environment, but it does apply one that a
# BASH_ENV file assigns. So GLOBIGNORE is unset and these options are set
# here: the glob * in dist/ gives the entries of dist/, names that start
# with a dot included, and the name test alone chooses what is removed. With
# no entry in dist/, the glob gives the word * itself, which the name test
# does not match and which is not a file, so the removal
# does nothing, as it would with nullglob. CDPATH is unset as well, so that
# cd enters the folder that its relative name gives here, not 1 that CDPATH
# gives. An option that the running shell does not know cannot be on, so it
# is left alone rather than ending the build under set -e, as a signal name
# that the shell does not know is below; shopt -p prints a line only for an
# option that the shell knows, and each such option is turned off.
unset GLOBIGNORE CDPATH
set +f
for shell_option in extglob failglob globstar nocaseglob nocasematch; do
  if [ -n "$(shopt -p "${shell_option}" 2>/dev/null)" ]; then
    shopt -u "${shell_option}"
  fi
done
shopt -s dotglob

# Without a trap, bash meets a signal whose default action ends a process
# in 1 of 3 ways, none of them a failed exit that the exit trap below can
# rely on: it ends at once and runs no exit trap; it runs the exit trap at
# once, with the status of the last command, which is 0 after a command
# that succeeded, so that the trap reads a good exit, while a command in
# progress, such as a move into dist/, still runs; or, for SIGINT and
# SIGQUIT that arrive while a command runs, it can go on with the build. So
# each such signal that bash can trap exits with 128 plus its number; bash
# runs such a trap once the command in progress has ended. They are the
# signals from 1 to the last real-time signal, except SIGKILL, which no
# process can trap; SIGSTOP, SIGTSTP, SIGTTIN and SIGTTOU, which stop a
# process; SIGCHLD, SIGCONT, SIGURG and SIGWINCH, which do not end one; and
# signals 32 and 33, for which a trap does not take effect. The exit trap
# ignores the signals of signal_numbers while it runs. The numbers come
# from the kill -l of the running shell, and a name that it does not know
# is left out rather than ending the build under set -e: not every
# platform has SIGSTKFLT, SIGPWR or the real-time signals, whose range is
# left out unless the shell knows both SIGRTMIN and SIGRTMAX. POSIX
# requires every shell to know SIGHUP, SIGINT and SIGTERM, so the list is
# never empty.
signal_numbers=()
for signal_name in HUP INT QUIT ILL TRAP ABRT BUS FPE USR1 SEGV USR2 PIPE \
  ALRM TERM STKFLT XCPU XFSZ VTALRM PROF IO PWR SYS; do
  if signal_number="$(kill -l "${signal_name}" 2>/dev/null)"; then
    signal_numbers+=("${signal_number}")
  fi
done
if first_signal="$(kill -l RTMIN 2>/dev/null)" && last_signal="$(kill -l RTMAX 2>/dev/null)"; then
  for ((signal_number = first_signal; signal_number <= last_signal; signal_number++)); do
    signal_numbers+=("${signal_number}")
  done
fi
for signal_number in "${signal_numbers[@]}"; do
  trap "exit $((128 + signal_number))" "${signal_number}"
done

cd "$(dirname "${BASH_SOURCE[0]}")/.."

fail() {
  printf 'release-package: %s\n' "$1" >&2
  exit 1
}

# The first version for which flat_due succeeds; mirrors FIRST_FLAT_VERSION
# of tools/set-release-links.py and the 3 gates, as first_flat_version of
# tools/release-dry-run.sh does (tools/test-release-links.py pins their
# value). While it is empty, flat_due fails for every version, and no build
# writes a flat zip.
first_flat_version="1.0.20"
# comparable_version and flat_due are the text of the functions of those
# names in tools/release-dry-run.sh; tools/test-release-links.py holds the 2
# texts of each equal. comparable_version VERSION: succeed only when VERSION
# is X.Y.Z with canonical components (no leading zero), each of at most 18
# digits, and then leave the 3 components in BASH_REMATCH[1] to
# BASH_REMATCH[3].
comparable_version() {
  local i
  [[ "$1" =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] || return 1
  for i in 1 2 3; do
    [ "${#BASH_REMATCH[i]}" -le 18 ] || return 1
  done
  return 0
}
# flat_due VERSION: succeed only when VERSION and first_flat_version are each
# X.Y.Z with canonical components and VERSION is not below
# first_flat_version.
flat_due() {
  local candidate found i
  comparable_version "$1" || return 1
  candidate=("${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}")
  comparable_version "${first_flat_version}" || return 1
  found=("${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}")
  for i in 0 1 2; do
    if [ "${candidate[i]}" -gt "${found[i]}" ]; then
      return 0
    fi
    if [ "${candidate[i]}" -lt "${found[i]}" ]; then
      return 1
    fi
  done
  return 0
}

# A dist that is a symbolic link would send every removal and every output to
# wherever it points, which may lie outside this checkout, and a dist that is
# a file cannot hold the outputs, so both are refused before anything is
# removed.
if [ -L dist ]; then
  fail "dist is a symbolic link; the packager writes only into a real dist/ folder"
elif [ -e dist ] && [ ! -d dist ]; then
  fail "dist exists and is not a folder"
fi

# Remove each regular file in dist/ with an output name, and nothing else: no
# folder, no symbolic link and no entry of any other name, so a folder with
# a work-folder name that an earlier build left stays. An output name is
# cleanlanguage.zip, cleanlanguage-X.Y.Z.zip, cleanlanguage-plugin-X.Y.Z.zip,
# cleanlanguage-flat-X.Y.Z.zip, the .sha256 of any of them, or SHA256SUMS,
# where X, Y and Z are 1 or more ASCII digits; an unversioned
# cleanlanguage-plugin.zip or cleanlanguage-flat.zip is not an output
# name, since no build writes one. The name test lists each digit, not
# a range such as [0-9]: a range in a bash =~ test follows the locale, and
# under LC_ALL=en_US.UTF-8 it also takes digits outside ASCII, such as an
# Arabic-Indic digit. The removal enters dist/ once, in a subshell, and
# removes each entry by its name there; rm -f removes a symbolic link put at
# that name in between without following it. Each removal is tried, so a
# failed removal does not stop the others; the status is 1 if 1 or more
# failed or cd cannot enter dist/. With no dist/ folder there is nothing to
# remove.
remove_outputs() {
  local output_name='^(cleanlanguage(-[0123456789]+\.[0123456789]+\.[0123456789]+)?\.zip(\.sha256)?|cleanlanguage-(plugin|flat)-[0123456789]+\.[0123456789]+\.[0123456789]+\.zip(\.sha256)?|SHA256SUMS)$'
  { [ -d dist ] && [ ! -L dist ]; } || return 0
  (
    cd -P -- ./dist || exit 1
    rc=0
    for name in *; do
      if [[ "${name}" =~ ${output_name} ]] && [ -f "./${name}" ] && [ ! -L "./${name}" ]; then
        rm -f -- "./${name}" || rc=1
      fi
    done
    exit "${rc}"
  )
}

# The path of the 1 work folder of this run, as mktemp gave it; empty until
# mktemp has made it.
work=""
# On each exit that runs this trap (SIGKILL and signals 32 and 33 do not):
# on a failed exit, which includes an exit through 1 of the signal traps
# above, remove the outputs in dist/ again, so that a failure during the
# first removal below or during the moves leaves none, unless a removal
# fails; then, on any exit, remove the work folder of this run by the path
# that mktemp gave. This rm -rf is the only recursive removal of the
# packager. Each removal runs whatever the one before it returned, since a
# failed command would otherwise end the trap under set -e; what a failed
# removal leaves stays, and the build keeps its exit code, 0 included. The
# trap ignores the signals that the traps above catch while it runs, so 1
# of them cannot cut its removals short: the subshell and the rm of each
# removal inherit an ignored signal, while a handler, even 1 that does
# nothing, would be reset to the default action in them, and a signal
# sent to the whole process group would end them. It ends with the build's
# own exit code. It is set before the first removal, so a signal that ends
# that removal half done still has the rest of the outputs removed.
cleanup() {
  local rc=$?
  trap '' "${signal_numbers[@]}"
  if [ "${rc}" -ne 0 ]; then
    remove_outputs || true
  fi
  if [ -n "${work}" ]; then
    rm -rf -- "${work}" || true
  fi
  exit "${rc}"
}
trap cleanup EXIT

# Remove an earlier build's outputs directly after the refusal of a linked or
# non-folder dist and before every other check, so a build refused at a
# later check does not leave them in dist/ for a reader to take for its
# own. A failed removal ends the build here; the exit trap then tries the
# removal of each output once more, and what neither could remove stays.
remove_outputs \
  || fail "could not remove every earlier output from dist/; any it could not remove is still there"

tag=""
release_date=""
release_date_given=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tag)
      [ $# -ge 2 ] || fail "--tag needs a value, for example --tag v1.0.12"
      shift; tag="$1" ;;
    --release-date)
      [ $# -ge 2 ] || fail "--release-date needs a YYYY-MM-DD value"
      shift; release_date="$1"; release_date_given=1 ;;
    *) fail "unknown argument $1" ;;
  esac
  shift
done

git cat-file -e HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md 2>/dev/null \
  || fail "cleanlanguage/skills/cleanlanguage/SKILL.md is missing at HEAD"
# The skill lives only under skills/cleanlanguage/ for Agent Plugins discovery;
# a stray copy at the legacy root would silently regress the layout, so fail on it.
if git cat-file -e HEAD:cleanlanguage/SKILL.md 2>/dev/null; then
  fail "cleanlanguage/SKILL.md must live only at cleanlanguage/skills/cleanlanguage/SKILL.md; a copy exists at the legacy root"
fi
skill="$(git show HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md)" \
  || fail "could not read cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD"
# Read the version with the patterns of the 2 release gates, so all 3 consumers
# agree on every input but 1 kind by construction instead of re-implementing
# the gates' parse in shell (3 QA rounds found byte-level divergences that a
# shell re-implementation cannot fully reconcile: NUL location, invalid UTF-8,
# and CR line endings). This decodes the blob as UTF-8 with universal newlines,
# exactly as Path.read_text does, and applies the gates' own VERSION_LINE and
# SKILL_VERSION patterns verbatim (check-release-links.py and
# check-release-checksum-live.py), so the verdict and the extracted value are
# identical here and there, but for an X.Y.Z that is not in canonical form,
# such as 01.0.14: check-release-links.py refuses it (exit 3), this read reads
# it.
# skill_version prints the version that the SKILL.md at the path $1 names at
# HEAD, so that the short skill, further down, is read by the same program.
# It exits 2 when the blob holds no Version: line, 3 when the first one is not
# a bare X.Y.Z and 4 when the blob is not valid UTF-8. When git show fails,
# pipefail gives the exit of the Python part if that is not 0, so a failed
# read that wrote nothing exits 2 and is reported as no Version: line, and it
# gives the exit of git show only when the Python part exits 0.
skill_version() {
  git show "HEAD:$1" | python3 -I -c '
import io
import re
import sys

try:
    text = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", newline=None).read()
except UnicodeDecodeError:
    sys.exit(4)
line = re.search(r"^Version:[^\n]*", text, re.M)
if line is None:
    sys.exit(2)
match = re.match(r"^Version:[ \t]*([0-9]+\.[0-9]+\.[0-9]+)[ \t]*$", line.group(0))
if match is None:
    sys.exit(3)
sys.stdout.write(match.group(1))
'
}
if version="$(skill_version cleanlanguage/skills/cleanlanguage/SKILL.md)"; then
  :
else
  case "$?" in
    2) fail "no Version: line found in cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD" ;;
    3) fail "the first Version: line in cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD is not a bare X.Y.Z version" ;;
    4) fail "cleanlanguage/skills/cleanlanguage/SKILL.md is not valid UTF-8 at HEAD" ;;
    *) fail "could not read the version from cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD" ;;
  esac
fi
if [ -n "${tag}" ] && [ "v${version}" != "${tag}" ]; then
  fail "SKILL.md version (${version}) does not match the tag (${tag})"
fi
# The outputs reach dist/ by a rename, which replaces whatever holds the
# name, and the exit trap then removes what it moved there. The removal above
# has removed every regular file at an output name, or the build has exited,
# so an object still at an output name is one that the packager does not
# write: a symbolic link (followed or not), folder, FIFO or other special
# file at 1 of the 7 names this build writes, or at 1 of the 2 flat names of
# the version, which it writes only when the version is due, is refused
# here, before the build makes dist/ or its work folder or writes anything
# to dist/, and is left as it is.
for path in dist/cleanlanguage.zip "dist/cleanlanguage-${version}.zip" \
  "dist/cleanlanguage-plugin-${version}.zip" "dist/cleanlanguage-flat-${version}.zip" \
  dist/cleanlanguage.zip.sha256 "dist/cleanlanguage-${version}.zip.sha256" \
  "dist/cleanlanguage-plugin-${version}.zip.sha256" "dist/cleanlanguage-flat-${version}.zip.sha256" \
  dist/SHA256SUMS; do
  if [ -L "${path}" ] || { [ -e "${path}" ] && [ ! -f "${path}" ]; }; then
    fail "${path} exists and is not a regular file that the packager wrote; move it out of dist/ and build again"
  fi
done
# The Released line, read from HEAD through the 1 shared strict
# extractor, tools/skill-release-date.py, run in its --json mode by
# tools/skill-release-date-client.py. The client gives a content
# verdict only from a reply that meets the contract: exit 0 prints the date,
# 13 means no line, 11 is a malformed line, 14 means the client could not read
# its input (reported as unreadable input), and any other exit (16 when the
# client found the extractor unavailable, 1 or 2 from a broken or missing
# client, 127, an interpreter failure) means the tool is unavailable or
# crashed, which is reported as that, never as malformed content. The client
# is probed first (baseline), so a missing or broken tool fails here, before
# any content is judged. A malformed line fails whether or not --release-date
# is given. Both pipeline statuses are printed on a last line of their own and
# read explicitly, so a failed blob read never surfaces as the client exit 13
# (absent) that pipefail would otherwise report. A non-zero blob status is
# reported as a failed blob read, with 1 exception: a blob status of 141
# (git show ended by SIGPIPE) beside a client exit that is not a content
# verdict (0, 11 or 13) means the client ended before it read the whole blob,
# so the client's own exit and reason are reported instead. A content verdict
# is never taken beside a non-zero blob status, since it may rest on part of
# the blob.
# The client writes to 1 stream only: on exit 0 the value on stdout, and on
# any other exit its message on stderr with nothing on stdout. The probe, the
# check-date call, the first Released read and the requires-date call below
# capture both streams, so 5 branches relay the line in which the client
# names its reason (relay_client) before their own message: a failed probe, a
# check-date exit other than 0 or 11, a Released read exit of 14 (unreadable
# input) or of any exit other than 0, 11, 13 or 14, and a requires-date exit
# other than 0 or 11. The second Released read, for a malformed line (exit
# 11), captures stderr only, where the client writes its reason, and
# discards stdout. A value is checked for its form before it is used.
relay_client() {
  [ -z "$1" ] || printf '%s\n' "$1" >&2
}
probe_rc=0
baseline="$(python3 -I tools/skill-release-date-client.py baseline 2>&1)" || probe_rc=$?
if [ "${probe_rc}" -ne 0 ] || ! [[ "${baseline}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  relay_client "${baseline}"
  fail "tools/skill-release-date.py is unavailable or broken (probe exit ${probe_rc}), so the Released line could not be checked"
fi
if [ -n "${release_date_given}" ]; then
  check_rc=0
  checked="$(python3 -I tools/skill-release-date-client.py check-date "${release_date}" 2>&1)" || check_rc=$?
  case "${check_rc}" in
    0)
      # The client prints the day it was given; anything else is refused.
      [[ "${checked}" == "${release_date}" ]] \
        || fail "tools/skill-release-date.py gave an unexpected answer (${checked:-nothing}) checking --release-date ${release_date}"
      ;;
    11) fail "--release-date must be a real YYYY-MM-DD date, got ${release_date:-nothing}" ;;
    *)
      relay_client "${checked}"
      fail "tools/skill-release-date.py is unavailable or crashed (exit ${check_rc}) checking --release-date ${release_date:-nothing}"
      ;;
  esac
fi
# The substitution turns errexit off for itself, so its statuses are printed
# even when errexit is inherited (shopt -s inherit_errexit, or POSIX mode),
# where a failing client would otherwise end it, and set -e the packager,
# before any status was read.
read_out="$(
  set +e
  git show HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md | python3 -I tools/skill-release-date-client.py extract-stdin 2>&1
  statuses=("${PIPESTATUS[@]}")
  printf '\n%s %s' "${statuses[0]}" "${statuses[1]}"
)"
read_statuses="${read_out##*$'\n'}"
released="${read_out%$'\n'*}"
released="${released%$'\n'}"
blob_rc="${read_statuses% *}"
released_rc="${read_statuses#* }"
case "${blob_rc}:${released_rc}" in
  0:*) ;;
  141:0 | 141:11 | 141:13) fail "could not read cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD for its Released line" ;;
  141:*) ;;
  *) fail "could not read cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD for its Released line" ;;
esac
case "${released_rc}" in
  0)
    [[ "${released}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] \
      || fail "tools/skill-release-date.py gave an unexpected answer (${released:-nothing}) for the Released line of cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD"
    ;;
  13) released="" ;;
  14)
    relay_client "${released}"
    fail "could not read cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD for its Released line: the client could not read its input (exit 14)"
    ;;
  11)
    fail "the Released line in cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD is malformed: $(git show HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md | python3 -I tools/skill-release-date-client.py extract-stdin 2>&1 >/dev/null || true)"
    ;;
  *)
    relay_client "${released}"
    fail "tools/skill-release-date.py is unavailable or crashed (exit ${released_rc}) reading the Released line of cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD"
    ;;
esac
if [ -z "${released}" ]; then
  # Without --release-date, absence is legitimate only at or below the
  # undated baseline (the release of an undated version, for example a re-run
  # of it); the extractor decides the comparison. A given --release-date has
  # no line to check, so its absence fails here at any version.
  req_rc=0
  requirement="$(python3 -I tools/skill-release-date-client.py requires-date "${version}" 2>&1)" || req_rc=$?
  case "${req_rc}" in
    0) ;;
    11) fail "tools/skill-release-date.py rejected the version ${version} as malformed: ${requirement}" ;;
    *)
      relay_client "${requirement}"
      fail "tools/skill-release-date.py is unavailable or crashed (exit ${req_rc}) deciding whether ${version} needs a Released line"
      ;;
  esac
  case "${requirement}" in
    optional)
      if [ -n "${release_date_given}" ]; then
        fail "--release-date ${release_date} was given, but SKILL.md at HEAD has no Released: line to check it against; add Released: ${release_date} directly after the Version line, or omit --release-date for an undated release at or below the undated baseline ${baseline}"
      fi
      ;;
    required)
      fail "SKILL.md at HEAD has no Released: line, but version ${version} sorts above the undated baseline ${baseline}; add Released: YYYY-MM-DD (the UTC release day) directly after the Version line"
      ;;
    *) fail "tools/skill-release-date.py gave an unexpected answer (${requirement:-nothing}) for whether ${version} needs a Released line" ;;
  esac
elif [ -n "${release_date_given}" ] && [ "${released}" != "${release_date}" ]; then
  fail "SKILL.md Released date (${released}) at HEAD does not match the release date (${release_date}); re-stamp the Released line, and that of the short skill, for the UTC day the release is published"
fi
# grep -Eq exits on the first match, so a here-string (not a printf pipe) avoids
# a SIGPIPE that set -o pipefail would turn into a spurious failure on a large
# SKILL.md.
grep -Eq '^name:[[:space:]]*cleanlanguage[[:space:]]*$' <<< "${skill}" \
  || fail "cleanlanguage/skills/cleanlanguage/SKILL.md is missing the 'name: cleanlanguage' line"

# The plugin manifests live in 2 places: marketplace.json at the repository
# root, which is what makes this repository a marketplace, and plugin.json
# inside cleanlanguage/.claude-plugin/, which makes cleanlanguage/ the plugin
# root so a marketplace install copies only the skill tree. The plugin
# manifest therefore sits inside the tree this script archives, and the
# layout step in the work folder below deliberately keeps it out of the
# skill zip: the skill zip is the skill artefact, and the plugin ships
# through the marketplace and as the plugin zip, which keeps both
# manifests. The version, name, and source checks run here because this
# is the script that runs at release time. A version that disagrees with SKILL.md is exactly what would
# ship a plugin pinned to the wrong release, and a source that regresses to
# "./" is exactly what would ship the whole repository. Read from the git
# tree at HEAD, like everything else above, so a dirty working tree cannot
# pass a check the release would fail.
git cat-file -e HEAD:cleanlanguage/.claude-plugin/plugin.json 2>/dev/null \
  || fail "cleanlanguage/.claude-plugin/plugin.json is missing at HEAD"
git cat-file -e HEAD:.claude-plugin/marketplace.json 2>/dev/null \
  || fail ".claude-plugin/marketplace.json is missing at HEAD"

# The plugin zip carries 2 manifests that name a version, the Claude Code
# manifest and the Agent Plugins manifest.
# Each must name the SKILL.md version, so a build whose manifests a version
# bump left behind is refused, naming the file. A manifest that is missing,
# cannot be read as JSON, or whose version is not a string is refused too.
for manifest in cleanlanguage/.claude-plugin/plugin.json cleanlanguage/plugin.json; do
  git cat-file -e "HEAD:${manifest}" 2>/dev/null \
    || fail "${manifest} is missing at HEAD"
  manifest_version="$(git show "HEAD:${manifest}" \
    | python3 -I -c 'import json,sys; v=json.load(sys.stdin).get("version",""); print(v if isinstance(v,str) else repr(v))')" \
    || fail "could not read the version of ${manifest} at HEAD"
  [ "${manifest_version}" = "${version}" ] \
    || fail "${manifest} version (${manifest_version}) does not match SKILL.md (${version})"
done

# The short skill, cleanlanguage/skills/cleanlanguage-8k/SKILL.md, ships
# in the plugin zip and names a version and a release date of its own. The
# Claude Code manifest declares it by ./skills/cleanlanguage-8k in its
# skills list. When the manifest at HEAD declares it, it must be at HEAD,
# and its Version and Released lines must name the version and the date that
# SKILL.md names there, so a build whose short skill a version bump or a
# re-stamp left behind is refused. The version is read by skill_version and
# the date through the client, as for SKILL.md above; a Released line that
# neither file holds counts as the same date. The read of the date is
# simpler than the one above: any blob status or client exit that the 3
# arms below do not name fails the build, after the line in which the
# client names its reason. A tree whose manifest does not declare the short
# skill builds without these checks, whether or not HEAD holds that file.
short_skill="cleanlanguage/skills/cleanlanguage-8k/SKILL.md"
short_declared="$(git show HEAD:cleanlanguage/.claude-plugin/plugin.json \
  | python3 -I -c 'import json,sys; s=json.load(sys.stdin).get("skills"); print("yes" if isinstance(s,list) and "./skills/cleanlanguage-8k" in s else "no")')" \
  || fail "could not read the skills list of cleanlanguage/.claude-plugin/plugin.json at HEAD"
if [ "${short_declared}" = "yes" ]; then
  git cat-file -e "HEAD:${short_skill}" 2>/dev/null \
    || fail "${short_skill} is missing at HEAD, but cleanlanguage/.claude-plugin/plugin.json declares ./skills/cleanlanguage-8k"
  if short_version="$(skill_version "${short_skill}")"; then
    :
  else
    case "$?" in
      2) fail "no Version: line found in ${short_skill} at HEAD" ;;
      3) fail "the first Version: line in ${short_skill} at HEAD is not a bare X.Y.Z version" ;;
      4) fail "${short_skill} is not valid UTF-8 at HEAD" ;;
      *) fail "could not read the version from ${short_skill} at HEAD" ;;
    esac
  fi
  [ "${short_version}" = "${version}" ] \
    || fail "${short_skill} version (${short_version}) does not match SKILL.md (${version})"
  short_out="$(
    set +e
    git show "HEAD:${short_skill}" | python3 -I tools/skill-release-date-client.py extract-stdin 2>&1
    statuses=("${PIPESTATUS[@]}")
    printf '\n%s %s' "${statuses[0]}" "${statuses[1]}"
  )"
  short_statuses="${short_out##*$'\n'}"
  short_released="${short_out%$'\n'*}"
  short_released="${short_released%$'\n'}"
  case "${short_statuses}" in
    "0 0")
      [[ "${short_released}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] \
        || fail "the Released line of ${short_skill} at HEAD was read as ${short_released:-nothing}, which is not a YYYY-MM-DD date"
      ;;
    "0 13") short_released="" ;;
    "0 11")
      relay_client "${short_released}"
      fail "the Released line in ${short_skill} at HEAD is malformed"
      ;;
    *)
      relay_client "${short_released}"
      fail "could not read the Released line of ${short_skill} at HEAD (git show exit ${short_statuses% *}, client exit ${short_statuses#* })"
      ;;
  esac
  [ "${short_released}" = "${released}" ] \
    || fail "${short_skill} Released date (${short_released:-none}) at HEAD does not match SKILL.md (${released:-none})"
fi

plugin_name="$(git show HEAD:cleanlanguage/.claude-plugin/plugin.json \
  | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("name",""))')"
marketplace_name="$(git show HEAD:.claude-plugin/marketplace.json \
  | python3 -I -c 'import json,sys; d=json.load(sys.stdin); p=d.get("plugins") or [{}]; print(p[0].get("name",""))')"
[ -n "${plugin_name}" ] || fail "plugin.json has no name at HEAD"
[ "${marketplace_name}" = "${plugin_name}" ] \
  || fail "marketplace.json plugins[0].name (${marketplace_name}) does not match plugin.json name (${plugin_name})"

marketplace_source="$(git show HEAD:.claude-plugin/marketplace.json \
  | python3 -I -c 'import json,sys; d=json.load(sys.stdin); p=d.get("plugins") or [{}]; print(p[0].get("source",""))')"
[ "${marketplace_source}" = "./cleanlanguage" ] \
  || fail "marketplace.json plugins[0].source (${marketplace_source}) must be ./cleanlanguage so an install ships only the skill tree"

bad_modes="$(git ls-tree -r HEAD -- cleanlanguage | awk '$1 != "100644"')"
if [ -n "${bad_modes}" ]; then
  printf 'release-package: every packaged file must be a regular, non-executable file (git mode 100644); found:\n%s\n' "${bad_modes}" >&2
  exit 1
fi

files="$(git ls-tree -r HEAD --name-only -- cleanlanguage)"
[ -n "${files}" ] || fail "git records no files under cleanlanguage/"
grep -Eq '^cleanlanguage/skills/cleanlanguage/references/[a-z0-9]([a-z0-9-]*[a-z0-9])?\.md$' <<< "${files}" \
  || fail "cleanlanguage/skills/cleanlanguage/references holds no Markdown reference at HEAD"
# The files of cleanlanguage/updates/, the 1 folder of the plugin that holds
# a program. tools/plugin-updates.sha256 at HEAD is the 1 place that names
# them and records the sha256 of each, in the form that sha256sum writes: for
# each file 1 line of 64 lower-case hexadecimal digits, 2 blanks and its bare
# name, ended by a line feed, the names in byte order and each once. That is
# the rule by which tools/check-plugin-updates.py reads the table of the work
# tree, so this script refuses each table that the check refuses; 1 table of
# faults in tools/test-plugin-updates.py is tried on both. Each named file
# must be at HEAD under cleanlanguage/updates/ with
# that sha256; the name test lists each character, since a
# range in a bash =~ test follows the locale. updates_paths then holds their
# paths, and every later step takes the files from it: the allowlist below
# admits these exact paths and nothing else under updates/, the layout takes
# them out of src/, and the plugin zip must hold each. So a new file for that
# folder is the file and its line in the table, and no line here names one.
updates_table="tools/plugin-updates.sha256"
git cat-file -e "HEAD:${updates_table}" 2>/dev/null \
  || fail "${updates_table} is missing at HEAD"
updates_rows="$(git show "HEAD:${updates_table}")" \
  || fail "could not read ${updates_table} at HEAD"
[ -n "${updates_rows}" ] || fail "${updates_table} names no file at HEAD"
# The command substitution drops every line feed at the end of the table, so
# updates_rows cannot show how the table ends. The table ends with exactly 1
# line feed when its blob is that of updates_rows and 1 line feed.
[ "$(printf '%s\n' "${updates_rows}" | git hash-object --stdin)" = "$(git rev-parse "HEAD:${updates_table}")" ] \
  || fail "${updates_table} at HEAD does not end with exactly 1 line feed after its last line"
updates_letters='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
updates_row_form="^([0123456789abcdef]{64})  ([${updates_letters}][${updates_letters}._-]*)\$"
updates_paths=()
while IFS= read -r updates_row; do
  [[ "${updates_row}" =~ ${updates_row_form} ]] \
    || fail "a line of ${updates_table} at HEAD is not 64 lower-case hexadecimal digits, 2 blanks and a bare file name: ${updates_row}"
  updates_digest="${BASH_REMATCH[1]}"
  updates_path="cleanlanguage/updates/${BASH_REMATCH[2]}"
  for updates_known in ${updates_paths[@]+"${updates_paths[@]}"}; do
    [ "${updates_known}" != "${updates_path}" ] \
      || fail "${updates_table} at HEAD names ${BASH_REMATCH[2]} more than once"
  done
  grep -Fqx -- "${updates_path}" <<< "${files}" \
    || fail "${updates_path} is missing at HEAD, but ${updates_table} names it"
  updates_held="$(git cat-file blob "HEAD:${updates_path}" | sha256sum)" \
    || fail "could not read ${updates_path} at HEAD"
  [ "${updates_held%% *}" = "${updates_digest}" ] \
    || fail "${updates_path} at HEAD has sha256 ${updates_held%% *}, not the ${updates_digest} that ${updates_table} records"
  updates_paths+=("${updates_path}")
done <<< "${updates_rows}"
[ "$(printf '%s\n' "${updates_paths[@]}")" = "$(printf '%s\n' "${updates_paths[@]}" | LC_ALL=C sort)" ] \
  || fail "${updates_table} at HEAD does not name its files in byte order"

unexpected="$(printf '%s\n' "${files}" | grep -Ev \
  '^cleanlanguage/(LICENSE|NOTICE\.md|plugin\.json|skills/cleanlanguage/SKILL\.md|skills/cleanlanguage-8k/SKILL\.md|\.claude-plugin/plugin\.json|agents/[a-z0-9]([a-z0-9-]*[a-z0-9])?\.yaml|assets/CL_icon\.(png|svg)|skills/cleanlanguage/references/[a-z0-9]([a-z0-9-]*[a-z0-9])?\.md)$' \
  || true)"
# The paths of updates_paths are admitted as whole lines, so any other path
# under cleanlanguage/updates/ stays in the list and fails below.
unexpected="$(grep -Fvx -f <(printf '%s\n' "${updates_paths[@]}") <<< "${unexpected}" || true)"
if [ -n "${unexpected}" ]; then
  printf 'release-package: paths outside the package allowlist:\n%s\n' "${unexpected}" >&2
  exit 1
fi

# The skill zip takes LICENSE and NOTICE.md from cleanlanguage/, and the plugin
# installs that tree, so both install routes carry these copies. Each must be
# present and hold the same git blob as the root file, which is the licence
# text the repository states; a blob id is a digest of the bytes, so equal ids
# mean equal bytes.
for licence_file in LICENSE NOTICE.md; do
  copy_blob="$(git rev-parse --verify --quiet "HEAD:cleanlanguage/${licence_file}")" \
    || fail "cleanlanguage/${licence_file} is missing at HEAD; it must be a copy of the root ${licence_file}"
  root_blob="$(git rev-parse --verify --quiet "HEAD:${licence_file}")" \
    || fail "${licence_file} is missing at HEAD"
  [ "${copy_blob}" = "${root_blob}" ] \
    || fail "cleanlanguage/${licence_file} differs from the root ${licence_file} at HEAD; copy the root file over it"
done

# Any icon the ChatGPT interface config references must exist in the package,
# so a shipped skill never points at a missing asset. The path may be quoted
# with double quotes, single quotes, or left bare.
if git cat-file -e HEAD:cleanlanguage/agents/openai.yaml 2>/dev/null; then
  # Validate the ChatGPT icon references entirely in Python, so nothing is
  # serialized through newline-delimited shell: parse the YAML, walk it at any
  # depth, reject a value that is missing, empty, or carries a control
  # character, resolve an optional ./, confirm the git blob exists at HEAD, and
  # require at least 1 icon_ key so the check can never become vacuous.
  git show HEAD:cleanlanguage/agents/openai.yaml | python3 -I -c '
import sys, subprocess
try:
    import yaml
except ImportError:
    sys.stderr.write("release-package: PyYAML is required to validate agents/openai.yaml icons.\n")
    sys.exit(1)
data = yaml.safe_load(sys.stdin)
bad = False
found = 0
def check(key, value):
    global bad
    if not isinstance(value, str) or not value.strip():
        sys.stderr.write("release-package: icon key %s has no usable path.\n" % key); bad = True; return
    p = value.strip()
    if any(ord(c) < 32 for c in p):
        sys.stderr.write("release-package: icon key %s has a control character.\n" % key); bad = True; return
    rel = p[2:] if p.startswith("./") else p
    if not rel:
        sys.stderr.write("release-package: icon key %s resolves to an empty path.\n" % key); bad = True; return
    if subprocess.call(["git", "cat-file", "-e", "HEAD:cleanlanguage/" + rel],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        sys.stderr.write("release-package: icon referenced in agents/openai.yaml is missing: %s\n" % rel); bad = True
def walk(node):
    global found
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(k, str) and k.startswith("icon_"):
                found += 1; check(k, v)
            else:
                walk(v)
    elif isinstance(node, list):
        for item in node:
            walk(item)
walk(data)
if found == 0:
    sys.stderr.write("release-package: no icon_ keys found in agents/openai.yaml; the icon check would be vacuous.\n")
    sys.exit(1)
sys.exit(1 if bad else 0)
' || exit 1
fi

# The work folder: 1 folder that this run makes in dist/ with mktemp, mode
# 0700, on the filesystem of dist/, so that each move into dist/ is a
# rename. dist/ is made here, before the layout, and a dist that is a
# symbolic link at this point is refused before mktemp runs. The layout
# goes in src/ of the work folder and the outputs beside src/. The exit
# trap removes the work folder by the path that mktemp gave.
mkdir -p dist
[ ! -L dist ] || fail "dist is a symbolic link; the packager writes only into a real dist/ folder"
work="$(mktemp -d "${PWD}/dist/.release-package.XXXXXX")"
mkdir "${work}/src"
git archive --format=tar HEAD cleanlanguage | tar -xf - -C "${work}/src"
# Keep the downloadable skill zip free of plugin metadata: the Claude
# manifest (.claude-plugin/plugin.json) and the Agent Plugins manifest (the
# root plugin.json) both ship through the marketplace install and the
# plugin zip, never through the skill zip. rmdir, not rm -rf, so an unexpected extra file under
# .claude-plugin/ fails the build loudly instead of being discarded.
rm "${work}/src/cleanlanguage/plugin.json"
rm "${work}/src/cleanlanguage/.claude-plugin/plugin.json"
rmdir "${work}/src/cleanlanguage/.claude-plugin"
# The source keeps SKILL.md and references/ under skills/cleanlanguage/ for
# Agent Plugins discovery; Claude support article 12512198 asks for the
# skill folder, named as the skill, at the zip root, so SKILL.md and
# references/ move up to cleanlanguage/ here.
# rmdir, not rm -rf, so an unexpected extra entry under skills/ fails loudly.
# The short skill ships in the plugin zip only, so it leaves src/ here. A
# tree without it, which reaches this step only when the Claude Code
# manifest does not declare the short skill, skips the removal.
if [ -e "${work}/src/cleanlanguage/skills/cleanlanguage-8k" ]; then
  rm "${work}/src/cleanlanguage/skills/cleanlanguage-8k/SKILL.md"
  rmdir "${work}/src/cleanlanguage/skills/cleanlanguage-8k"
fi
# The files of updates/ ship in the plugin zip only, so each leaves src/ here
# by its path in updates_paths. rmdir, not rm -rf, so an entry of updates/
# that the table does not name fails the build loudly.
for updates_path in "${updates_paths[@]}"; do
  rm "${work}/src/${updates_path}"
done
rmdir "${work}/src/cleanlanguage/updates"
mv "${work}/src/cleanlanguage/skills/cleanlanguage/SKILL.md" "${work}/src/cleanlanguage/SKILL.md"
mv "${work}/src/cleanlanguage/skills/cleanlanguage/references" "${work}/src/cleanlanguage/references"
rmdir "${work}/src/cleanlanguage/skills/cleanlanguage"
rmdir "${work}/src/cleanlanguage/skills"
# LICENSE and NOTICE.md need no step here: git archive laid them out in src/
# from cleanlanguage/. It applies export attributes, so a copy in src/ can
# differ from the blob that the licence-copy check above proved equal to the
# root file (an eol=crlf attribute writes CR LF, for example). The byte check
# below compares each zip entry with its cleanlanguage/ blob and fails the
# build when they differ.

# A byte-reproducible archive: stamp every path in src/ with the
# commit's own timestamp, order the entries, and read the DOS times in UTC,
# so the same commit always yields the same zip and therefore the same
# checksum, on any machine and at any clock time. Without this a file
# written to src/ by any step other than git archive would carry the build
# clock, so a later rebuild of the same commit would not match.
commit_epoch="$(git show -s --format=%ct HEAD)"
# Canonical, umask-independent modes for a distributed artefact: the packaged
# files carry only regular content (the mode gate above rejects anything but
# 100644), so normalize every directory to 0755 and every file to 0644. Zip
# records the Unix mode in each entry, so without this an ambient umask would
# change the central-directory bytes and the checksum for the same commit.
(
  cd -- "${work}/src"
  find . -type d -exec chmod 755 {} +
  find . -type f -exec chmod 644 {} +
  find . -exec touch -h -d "@${commit_epoch}" {} +
)

# Clear ZIP and ZIPOPT so an ambient option (for example ZIPOPT=-0) cannot
# change the archive bytes; -D omits directory records (whose modes and order
# would otherwise vary); -X drops uid/gid and the extra timestamp fields; the
# sorted list and TZ=UTC fix entry order and the DOS times. Same commit, same
# bytes at any clock time and umask, given the same zip binary. zip runs in
# src/, so every entry name starts with the 1 top-level cleanlanguage/
# folder, and writes the archive beside src/ in the
# work folder, where the build also makes the version-named copy and both
# .sha256 files; the checks below read that staged zip.
(
  cd -- "${work}/src"
  find . -type f -printf '%P\n' | LC_ALL=C sort \
    | env -u ZIP -u ZIPOPT TZ=UTC zip -q -X -D -@ "${work}/cleanlanguage.zip"
)
(
  cd -- "${work}"
  cp cleanlanguage.zip "cleanlanguage-${version}.zip"
  sha256sum cleanlanguage.zip > cleanlanguage.zip.sha256
  sha256sum "cleanlanguage-${version}.zip" > "cleanlanguage-${version}.zip.sha256"
)

expected="$(
  {
    printf '%s\n' "${files}" \
      | grep -Fvx 'cleanlanguage/.claude-plugin/plugin.json' \
      | grep -Fvx 'cleanlanguage/plugin.json' \
      | grep -Fvx 'cleanlanguage/skills/cleanlanguage-8k/SKILL.md' \
      | grep -Fvx -f <(printf '%s\n' "${updates_paths[@]}") \
      | sed 's#^cleanlanguage/skills/cleanlanguage/#cleanlanguage/#'
  } | LC_ALL=C sort
)"
actual="$(unzip -Z1 "${work}/cleanlanguage.zip" | grep -v '/$' | LC_ALL=C sort)"
if [ "${expected}" != "${actual}" ]; then
  echo "release-package: the archive entry list does not match the git tree:" >&2
  diff <(printf '%s\n' "${expected}") <(printf '%s\n' "${actual}") >&2 || true
  exit 1
fi

# Lock in the wrapped layout. Claude support article 12512198 asks for the
# skill folder, named as the skill, at the zip root, so fail if the build
# ever regresses to files at the archive root or to any other top-level
# folder. The entry-list check above proves the zip matches its own expected
# list; this proves that list sits under 1 cleanlanguage/ folder, which a
# coordinated revert of the zip and expected-list lines would otherwise slip
# past.
if grep -qv '^cleanlanguage/' <<< "${actual}"; then
  fail "every skill zip entry must sit under 1 top-level cleanlanguage/ folder"
fi
grep -qx 'cleanlanguage/SKILL.md' <<< "${actual}" \
  || fail "SKILL.md is not directly in the cleanlanguage/ folder of the skill zip"

# The source nests the skill under skills/cleanlanguage/; the layout step in
# the work folder above moves it up, so a surviving skills/ entry means
# that move was dropped.
if grep -q '^cleanlanguage/skills/' <<< "${actual}"; then
  echo "release-package: the archive must not carry a skills/ subtree" >&2
  exit 1
fi

# The entry-list check above already excludes the plugin manifest, but a
# coordinated revert of the rm in the work folder and the expected-list
# filter would put the manifest in both lists and slip past it, the same
# shape the wrapped-layout check above guards for its own pair of lines. This
# proves the shipped zip itself carries no plugin metadata.
if grep -q '^cleanlanguage/\.claude-plugin/' <<< "${actual}"; then
  echo "release-package: the plugin manifest must not ship in the skill zip" >&2
  exit 1
fi

if grep -qx 'cleanlanguage/plugin.json' <<< "${actual}"; then
  echo "release-package: the Agent Plugins manifest (plugin.json) must not ship in the skill zip" >&2
  exit 1
fi

# The skill zip holds no program. The allowlist and the entry-list check
# above already keep the files of updates/ out of a zip built from an allowed
# tree; these 2 checks read the archive's own entry list, the same defence
# against a coordinated revert of the removal in the work folder and the
# expected-list filter that the checks above give: no entry under updates/,
# and no entry whose name has an ending of program_ending, in any letter
# case. The flat zip is held to the same 2 checks below.
program_ending='\.(py|sh|ps1)$'
if grep -q '^cleanlanguage/updates/' <<< "${actual}"; then
  fail "the skill zip must hold no file of updates/, which ships in the plugin zip only"
fi
if grep -Eiq "${program_ending}" <<< "${actual}"; then
  fail "the skill zip must hold no program, but an entry has an ending that ${program_ending} matches"
fi

# Every archived byte must equal its git blob, so a git attribute such as
# export-subst cannot alter the shipped content while leaving the names intact.
while IFS= read -r entry; do
  [ -n "${entry}" ] || continue
  case "${entry}" in
    cleanlanguage/SKILL.md) blob="HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md" ;;
    cleanlanguage/references/*) blob="HEAD:cleanlanguage/skills/cleanlanguage/${entry#cleanlanguage/}" ;;
    *) blob="HEAD:${entry}" ;;
  esac
  if ! cmp -s <(unzip -p "${work}/cleanlanguage.zip" "${entry}") <(git cat-file blob "${blob}"); then
    echo "release-package: archived ${entry} differs from its git blob (${blob})" >&2
    exit 1
  fi
done <<EOF_ENTRIES
${actual}
EOF_ENTRIES

# The skill-only limits on the built skill zip, read from its own
# entry list: exactly 1 entry whose basename is SKILL.md, no .claude-plugin/
# path component at any depth, and at most 200 file entries. The allowlist
# and the entry-list check above already keep these out of a zip built from
# an allowed tree; these checks hold the archive itself to the limits, the
# same defence against a coordinated revert that the wrapped-layout and
# manifest checks above give.
skill_md_count="$(grep -Ec '(^|/)SKILL\.md$' <<< "${actual}" || true)"
[ "${skill_md_count}" = "1" ] \
  || fail "the skill zip must hold exactly 1 SKILL.md entry, but holds ${skill_md_count}"
if grep -Eq '(^|/)\.claude-plugin(/|$)' <<< "${actual}"; then
  fail "the skill zip must hold no .claude-plugin/ entry at any depth"
fi
skill_entry_count="$(grep -c '' <<< "${actual}")"
[ "${skill_entry_count}" -le 200 ] \
  || fail "the skill zip holds ${skill_entry_count} files; the skill-only limit is 200"

# The plugin zip: a 2nd, untouched git archive extraction in plugin/ of the
# work folder, since the layout in src/ above has removed both manifests and
# the short skill and moved the skill up out of skills/cleanlanguage/. It is
# stamped and moded as src/ is, and zipped by the
# same recipe from plugin/, so every entry carries the 1 top-level
# cleanlanguage/ folder and the same commit gives the same bytes, given the
# same zip binary. Its .sha256 is written in the form of the skill zip's.
mkdir "${work}/plugin"
git archive --format=tar HEAD cleanlanguage | tar -xf - -C "${work}/plugin"
(
  cd -- "${work}/plugin"
  find . -type d -exec chmod 755 {} +
  find . -type f -exec chmod 644 {} +
  find . -exec touch -h -d "@${commit_epoch}" {} +
)
(
  cd -- "${work}/plugin"
  find . -type f -printf '%P\n' | LC_ALL=C sort \
    | env -u ZIP -u ZIPOPT TZ=UTC zip -q -X -D -@ "${work}/cleanlanguage-plugin-${version}.zip"
)
(
  cd -- "${work}"
  sha256sum "cleanlanguage-plugin-${version}.zip" > "cleanlanguage-plugin-${version}.zip.sha256"
)
# SHA256SUMS is the .sha256 files of the version-named skill zip and of the
# plugin zip joined in LC_ALL=C name order,
# so it cannot disagree with the per-asset manifests: 1 hashing of each zip.
# It lists versioned names only, never the stable cleanlanguage.zip.
sums_order="$(printf '%s\n' "cleanlanguage-${version}.zip.sha256" \
  "cleanlanguage-plugin-${version}.zip.sha256" | LC_ALL=C sort)"
(
  cd -- "${work}"
  while IFS= read -r manifest; do
    cat -- "./${manifest}"
  done <<< "${sums_order}" > SHA256SUMS
)
# Hold SHA256SUMS to the grammar every reader of the published file takes:
# exactly 2 lines, each ending with LF, in sha256sum form (64 lower-case hex
# digits, 2 spaces, a name), naming the version-named skill zip and the
# plugin zip in LC_ALL=C name
# order. grep -c counts a last line with no LF, so the final byte is read
# apart; a CR stays in the name sed reads and so fails the comparison. A
# command substitution drops NUL bytes, so a file holding any NUL byte is
# refused first, by comparing it with itself less its NUL bytes.
sums_names="$(printf '%s\n' "cleanlanguage-${version}.zip" \
  "cleanlanguage-plugin-${version}.zip" | LC_ALL=C sort)"
sums_named="$(LC_ALL=C sed -E -n 's/^[0-9a-f]{64}  (.*)$/\1/p' "${work}/SHA256SUMS")"
if ! LC_ALL=C tr -d '\000' < "${work}/SHA256SUMS" | cmp -s - "${work}/SHA256SUMS" \
  || [ "$(LC_ALL=C grep -c '' "${work}/SHA256SUMS")" != "2" ] \
  || [ -n "$(tail -c 1 -- "${work}/SHA256SUMS")" ] \
  || [ "${sums_named}" != "${sums_names}" ]; then
  fail "SHA256SUMS must be exactly 2 LF-ended lines in sha256sum form naming the version-named skill zip and the plugin zip"
fi

# The plugin zip's entry list must equal the git tree under cleanlanguage/
# exactly, with no filter: both manifests, the skills/cleanlanguage/ nesting
# and, when HEAD holds it, the short skill stay.
plugin_zip="${work}/cleanlanguage-plugin-${version}.zip"
plugin_expected="$(printf '%s\n' "${files}" | LC_ALL=C sort)"
plugin_actual="$(unzip -Z1 "${plugin_zip}" | grep -v '/$' | LC_ALL=C sort)"
if [ "${plugin_expected}" != "${plugin_actual}" ]; then
  echo "release-package: the plugin archive entry list does not match the git tree:" >&2
  diff <(printf '%s\n' "${plugin_expected}") <(printf '%s\n' "${plugin_actual}") >&2 || true
  exit 1
fi
# Lock in the plugin layout against a coordinated revert of the zip and the
# expected list: 1 top-level cleanlanguage/ folder, both manifests, the
# nested SKILL.md and, when the Claude Code manifest declares it, the short
# skill.
if grep -qv '^cleanlanguage/' <<< "${plugin_actual}"; then
  fail "every plugin archive entry must sit under 1 top-level cleanlanguage/ folder"
fi
plugin_required=(cleanlanguage/.claude-plugin/plugin.json cleanlanguage/plugin.json
  cleanlanguage/skills/cleanlanguage/SKILL.md)
if [ "${short_declared}" = "yes" ]; then
  plugin_required+=("${short_skill}")
fi
# Each file of updates/ that the table names must be in the plugin zip.
plugin_required+=("${updates_paths[@]}")
for required in "${plugin_required[@]}"; do
  grep -Fqx "${required}" <<< "${plugin_actual}" \
    || fail "the plugin archive is missing ${required}"
done
# Every plugin archive byte must equal its git blob at the same path, so a
# git attribute such as export-subst cannot alter the shipped content, the
# same threat the skill zip check above names; the plugin zip carries the 2
# manifests and, when HEAD holds it, the short skill, which no skill zip
# check reads.
while IFS= read -r entry; do
  [ -n "${entry}" ] || continue
  if ! cmp -s <(unzip -p "${plugin_zip}" "${entry}") <(git cat-file blob "HEAD:${entry}"); then
    echo "release-package: archived ${entry} in the plugin zip differs from its git blob (HEAD:${entry})" >&2
    exit 1
  fi
done <<EOF_PLUGIN_ENTRIES
${plugin_actual}
EOF_PLUGIN_ENTRIES
# Every skill zip entry must equal, byte for byte, the plugin zip entry that
# the layout step's move out of skills/cleanlanguage/ maps it from, so the 2 archives cannot ship
# different skill files.
while IFS= read -r entry; do
  [ -n "${entry}" ] || continue
  case "${entry}" in
    cleanlanguage/SKILL.md | cleanlanguage/references/*) plugin_entry="cleanlanguage/skills/cleanlanguage/${entry#cleanlanguage/}" ;;
    *) plugin_entry="${entry}" ;;
  esac
  if ! cmp -s <(unzip -p "${work}/cleanlanguage.zip" "${entry}") <(unzip -p "${plugin_zip}" "${plugin_entry}"); then
    echo "release-package: ${entry} in the skill zip differs from ${plugin_entry} in the plugin zip" >&2
    exit 1
  fi
done <<EOF_CROSS_ENTRIES
${actual}
EOF_CROSS_ENTRIES

# The flat zip, only when the version is due: the files of src/cleanlanguage/
# zipped by the same recipe, run in that folder, which src/ above has already
# stamped and moded, so no entry name carries the cleanlanguage/ folder and
# the same commit gives the same bytes, given the same zip binary. Its
# .sha256 is written in the form of the skill zip's; SHA256SUMS, written
# above, does not name it. moves_zips and moves_sums take its 2 names for
# the moves below.
moves_zips=(cleanlanguage.zip "cleanlanguage-${version}.zip" "cleanlanguage-plugin-${version}.zip")
moves_sums=(cleanlanguage.zip.sha256 "cleanlanguage-${version}.zip.sha256" \
  "cleanlanguage-plugin-${version}.zip.sha256")
if flat_due "${version}"; then
  flat_zip="${work}/cleanlanguage-flat-${version}.zip"
  (
    cd -- "${work}/src/cleanlanguage"
    find . -type f -printf '%P\n' | LC_ALL=C sort \
      | env -u ZIP -u ZIPOPT TZ=UTC zip -q -X -D -@ "${flat_zip}"
  )
  (
    cd -- "${work}"
    sha256sum "cleanlanguage-flat-${version}.zip" > "cleanlanguage-flat-${version}.zip.sha256"
  )
  # The flat zip's entry list must equal the skill zip's with the
  # cleanlanguage/ folder taken off each name.
  flat_expected="$(sed 's#^cleanlanguage/##' <<< "${actual}" | LC_ALL=C sort)"
  flat_actual="$(unzip -Z1 "${flat_zip}" | grep -v '/$' | LC_ALL=C sort)"
  if [ "${flat_expected}" != "${flat_actual}" ]; then
    echo "release-package: the flat archive entry list does not match the skill zip:" >&2
    diff <(printf '%s\n' "${flat_expected}") <(printf '%s\n' "${flat_actual}") >&2 || true
    exit 1
  fi
  # Lock in the flat layout against a coordinated revert of the zip and the
  # expected list, the inverse of the wrapped-layout check of the skill zip.
  if grep -q '^cleanlanguage/' <<< "${flat_actual}"; then
    fail "no flat zip entry may sit under a cleanlanguage/ folder"
  fi
  # The flat zip holds no program, as the skill zip holds none.
  if grep -q '^updates/' <<< "${flat_actual}"; then
    fail "the flat zip must hold no file of updates/, which ships in the plugin zip only"
  fi
  if grep -Eiq "${program_ending}" <<< "${flat_actual}"; then
    fail "the flat zip must hold no program, but an entry has an ending that ${program_ending} matches"
  fi
  # Every flat zip entry must equal, byte for byte, the skill zip entry of
  # its name under cleanlanguage/, so the 2 archives cannot ship different
  # files.
  while IFS= read -r entry; do
    [ -n "${entry}" ] || continue
    if ! cmp -s <(unzip -p "${flat_zip}" "${entry}") <(unzip -p "${work}/cleanlanguage.zip" "cleanlanguage/${entry}"); then
      echo "release-package: ${entry} in the flat zip differs from cleanlanguage/${entry} in the skill zip" >&2
      exit 1
    fi
  done <<EOF_FLAT_ENTRIES
${flat_actual}
EOF_FLAT_ENTRIES
  moves_zips+=("cleanlanguage-flat-${version}.zip")
  moves_sums+=("cleanlanguage-flat-${version}.zip.sha256")
fi

# Every check passed. Move the 3 zips into dist/, then the flat zip when it
# was built, then their .sha256 files,
# then SHA256SUMS, so a .sha256 that a build moved into dist/ has its zip
# beside it and SHA256SUMS has the version-named skill zip, the plugin zip
# and their .sha256 files
# beside it, unless a removal, at the start of a later build or in an exit
# trap, removed that zip and then failed to remove the .sha256, or a signal
# that runs no trap (SIGKILL, or signal 32 or 33) ended a later build during
# its first removal. Each of the 7 moves, or 9 with the flat zip, is a
# rename from the work folder to
# the folder that holds it, named as .. of the work folder,
# so the outputs land beside the work folder of this run; if that folder is
# no longer at the path that mktemp gave, the move fails. -T makes mv treat
# the target as a name, never as a folder to move into, so a folder put at
# an output name after the refusal above makes the move fail.
for name in "${moves_zips[@]}" "${moves_sums[@]}" SHA256SUMS; do
  mv -fT -- "${work}/${name}" "${work}/../${name}"
done

echo "release-package: dist/cleanlanguage-${version}.zip built and verified for version ${version}."
printf '%s\n' "${actual}" | sed 's/^/  /'
