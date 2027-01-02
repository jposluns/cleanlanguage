#!/usr/bin/env bash
#
# Proves the local, side-effect-free part of the release path without publishing.
#
# The release path does 4 things a test can prove without touching GitHub:
# validate and package the skill, rewrite the site at the new release, stamp the
# modified dates that rewrite implies, and satisfy the gates the site pull
# request must pass. This script runs all 4 against a throwaway git worktree,
# at a synthetic next version, and asserts the results. The side-effecting steps
# are deliberately absent here: the tag push and gh release stay in the workflow,
# the site checksum flip and its pull request are performed by the orchestrator
# out of band after the release publishes, and this script contains no gh call
# and no git push. At exit it proves, reading the worktree that holds this
# script (repo_root, called the script's worktree below, which is the main
# worktree when the script is run from there, as release-dry-run.yml runs
# it), that it moved no tag, no note, and not the HEAD of the script's
# worktree (the branch HEAD names and the commit HEAD resolves to), and that
# no ref that git for-each-ref lists from the script's worktree contains the
# dry-run commit, read with replace refs, the graft file and the shallow file
# turned off. In a shallow clone, the leak check, which reads with the shallow
# file turned off, finds the parents of a commit at the shallow boundary
# missing, so there it can fail the run on git's message about them or naming
# a ref that does not contain the dry-run commit; release-dry-run.yml checks
# out the whole history, so its run is not shallow. The tag and note listing
# of each snapshot and the listing of the leak check fail the run when git
# writes anything to standard error while it lists, as when git for-each-ref
# skips a ref whose name it rejects, with a warning, and still exits 0. A ref
# that another worktree writes during the run fails the proof only when it is
# a tag or a note, when it is the HEAD of the script's worktree or the branch
# that worktree has checked out, when it is a ref that git for-each-ref lists
# from the script's worktree, created or moved onto the dry-run commit or a
# descendant of it, or when git fails or writes to standard error while it
# lists the refs of a snapshot or of the leak check, as it does for a ref whose
# name it rejects; any other such write is outside the proof. The dry-run
# commit is the commit that git commit-tree writes and prints, which the
# script saves and step 6 reads, never a later HEAD. Every git call of the
# script after the before snapshot other than the reads of step 6, the exit
# cleanup's git worktree remove included, runs with hooks, the core.fsmonitor
# program and a pager turned off, whatever the configuration asks, and every
# git process of the dry run runs with lazy fetching from a promisor remote
# turned off (GIT_NO_LAZY_FETCH=1). So in a partial clone, a git call of the
# dry run, its tools' included, that needs an object the clone lacks, such as
# the git show that reads the version at HEAD, fails the run where a fetch
# would have let it go on. Every git process of the dry run that starts after
# the first 3
# git calls that follow the before snapshot, its tools' included, reads no
# attribute file other than the info/attributes file of the repository and,
# in git archive, the .gitattributes files of the tree it archives and, in
# the git check-attr that reads the filter drivers of the dry-run commit,
# those of that commit,
# and runs with the clean, smudge and process commands turned off of every
# filter driver that the configuration read from the script's worktree
# defines or that the info/attributes file names, and, from step 1 on, of
# every one that an attribute gives a path of the dry-run commit; those 3
# calls list the filter drivers, find the info/attributes file and name the
# empty tree, read no index and pass no file content through a filter,
# although the configuration that they read can include a file that lies in
# a worktree. The run fails unless git refuses a GIT_ATTR_SOURCE that names
# no tree with exit 128 and its own message for that refusal, alone on
# standard error. The run fails when a name holds an equals sign among the
# filter driver names that it turns off: the name inside each filter setting
# that git config lists from the script's worktree, the rest of each word of
# the info/attributes file that starts with filter=, and each value that git
# check-attr prints for the filter attribute of a path of the dry-run commit;
# so a word of the info/attributes file that starts with filter= and holds
# another equals sign fails the run, even in a comment. The run fails
# whenever one of the script's own checks fails, or a tool that the script
# calls refuses or fails, unless the script handles that outcome itself. The
# checks that this header names are examples, not a full list.
#
# So no filter runs during a git call of the dry run, whatever the
# configuration that git reads in any worktree defines, other than a driver
# that the info/attributes file, or the tree that git archive archives, comes
# to name during the run.
#
# No git call of the script asks for a textconv or diff driver, a signature,
# an editor or automatic maintenance, and the reads of the 2 snapshots and the
# leak check read no index and no file content and write to no terminal. So no
# other program that git can run from its configuration or from attributes
# runs during a git call of the script, and the run fails unless the HEAD of
# the throwaway worktree is at the dry-run commit once the script has moved it
# there.
#
# The git calls of the tools that the script runs are covered only by the
# lazy-fetch, attribute and filter settings.
#
# Residual: the proof does not catch the deletion of any ref outside tags and
# notes other than the branch the script's worktree has checked out, such as
# another branch, a remote-tracking ref, refs/stash or a refs/replace/ ref; or
# a move or creation of such a ref at a commit that does not contain the
# dry-run commit, at an annotated tag that peels to such a commit, or at an
# object that peels to no commit, such as a tree or a blob. It does not see
# the HEAD or the per-worktree refs of any worktree other than the script's
# worktree, the throwaway worktree included, or a ref outside refs/ other than
# HEAD, such as ORIG_HEAD, of any worktree,
# the script's worktree included, so such a ref put on the dry-run commit does
# not fail it. It does not see a write to a ref made after the after snapshot,
# such as a tag that another worktree makes then, other than a ref that the
# leak check, which follows that snapshot, finds to contain the dry-run commit.
# It does not see anything the exit cleanup does, or a ref moved and then
# restored between the 2 snapshots. None of these limits holds for a ref whose
# name git rejects, that git for-each-ref would list from the script's
# worktree and that is there when a listing of the run meets it, as the tag
# and note listing of each snapshot meets a tag or a note and the listing
# of the leak check meets any such ref: such a ref fails the run, whoever
# writes it and whenever, at the first listing that meets it, where the run
# ends, since git writes a warning to standard error while that listing
# runs.
#
# To keep the date-stamp proof honest, the worktree's modified-date fields are
# first seeded with an old sentinel, so the gates and the assertions can only
# pass if the writer actually restamps them. Without the seed the proof would
# be vacuous on any day the pages were last stamped that same day.
#
# The dry run proves HEAD, never the working tree: commit first, then run it.
#
# Usage:
#   tools/release-dry-run.sh
#
# DRY_DATE overrides the stamped date (YYYY-MM-DD). It defaults to today in
# UTC, the date a real release run would stamp. The clock is read once, here,
# and injected everywhere a date is needed, so every assertion compares
# against the same value.
#
# Exit codes:
#   0  every step, gate, and assertion passed
#   1  something failed
# Any status other than 0 and 1 means that something failed too: the
# script's own checks exit 1, but a command that fails outside them ends the
# run with its own status, which set -e passes on, and a signal that ends the
# run gives the status of that signal.

set -euo pipefail

# Read every date in UTC, exactly as the release runner does, so a dry run
# west of UTC in the evening does not stamp tomorrow's local date and fail its
# own metadata gate.
export TZ=UTC
# A missing object fails a git call of the dry run, its tools' included,
# instead of fetching it from a promisor remote with the programs that a fetch
# starts.
export GIT_NO_LAZY_FETCH=1

# fail MESSAGE: write MESSAGE to standard error and end the run with exit 1.
# Every write of the script to standard error that comes before an exit of
# the run, this one included, runs in a subshell of its own whose status is
# left out, so a write that fails, or a signal that the write takes, such as
# the SIGPIPE of a pipe with no reader, ends only that subshell: the run
# still ends with the status that the script states for it.
fail() {
  (printf 'release-dry-run: %s\n' "$1" >&2) || true
  exit 1
}

# read_lines TEXT WHAT: set the array lines to the lines of TEXT, each without
# its newline, read with read from a here-string, or fail the run, naming WHAT.
# read exits 1 at the end of its input, but bash's read exits 1 too when it
# meets an error in reading, and above 1 when it fails in another way. So a
# status above 1 fails the run, and so do lines that, each followed by a
# newline, are not the whole of TEXT and its newline, as when a read error
# ends the reading before the end of TEXT; a failure of read is never taken
# for the end of TEXT, which would leave the rest of it unread. Every loop of
# the script over lines reads them through this function.
read_lines() {
  local line read_rc whole=""
  lines=()
  while :; do
    read_rc=0
    IFS= read -r line || read_rc=$?
    case "${read_rc}" in
      0) lines+=("${line}"); whole+="${line}"$'\n' ;;
      1) break ;;
      *) fail "could not read a line of $2 (read exit ${read_rc})" ;;
    esac
  done <<< "$1"
  [ "${whole}" = "$1"$'\n' ] \
    || fail "could not read every line of $2 (read exit 1 before the end of it)"
}

# The folder of the script is read in an assignment of its own, so a dirname
# that fails fails the run, rather than being lost in the argument of a cd that
# then succeeds.
script_dir="$(dirname "${BASH_SOURCE[0]}")" \
  || fail "could not find the folder that holds the script"
cd "${script_dir}/.."
repo_root="$(pwd)"

# ref_snapshot: print, reading the script's worktree at repo_root, the refs
# that step 6 compares: the branch HEAD names, or "detached"; the commit HEAD
# resolves to; and every tag and note with its object name. An empty tag and
# note listing is legitimate. Any git error fails the run, so an error is never
# read as an empty listing, and so does any text that git writes to standard
# error while it lists them (see listed_refs below).
ref_snapshot() {
  local head_ref head_rc=0 head_commit listing
  head_ref="$(git -C "${repo_root}" symbolic-ref -q HEAD)" || head_rc=$?
  case "${head_rc}" in
    0) ;;
    1) head_ref="detached" ;;
    *) fail "could not read the branch HEAD names in ${repo_root} (git symbolic-ref exit ${head_rc})" ;;
  esac
  head_commit="$(git -C "${repo_root}" rev-parse --verify -q HEAD)" \
    || fail "could not resolve HEAD to a commit in ${repo_root}"
  listing="$(git -C "${repo_root}" for-each-ref --format='ref %(objectname) %(refname)' refs/tags refs/notes 2>&1)" \
    || { [ -z "${listing}" ] || (printf '%s\n' "${listing}" >&2) || true; fail "could not list the tags and notes of ${repo_root}"; }
  listed_refs "${listing}" "the tags and notes of ${repo_root}"
  printf 'HEAD ref: %s\nHEAD commit: %s\n%s\n' "${head_ref}" "${head_commit}" "${listed}"
}

# listed_refs OUTPUT WHAT: set listed to OUTPUT, the standard output and
# standard error of a git for-each-ref whose format starts each ref's line with
# "ref ", with that start taken off each line, or show the other lines of
# OUTPUT and fail the run, naming WHAT, unless every line of OUTPUT starts so.
# git for-each-ref skips a ref whose name it rejects, with a warning on
# standard error, and still exits 0, so a listing during which git writes to
# standard error fails the run and is never read as complete without that ref.
# The lines of OUTPUT are read through read_lines.
listed_refs() {
  local line other=""
  local -a lines=()
  listed=""
  if [ -n "$1" ]; then
    read_lines "$1" "the listing of $2"
    for line in "${lines[@]}"; do
      case "${line}" in
        "ref "*) listed+="${line#ref }"$'\n' ;;
        *) other+="${line}"$'\n' ;;
      esac
    done
  fi
  if [ -n "${other}" ]; then
    (printf '%s' "${other}" >&2) || true
    fail "git wrote other text than the listing of $2, such as a warning for a ref that it skips, so that listing cannot be read as complete"
  fi
  listed="${listed%$'\n'}"
}

# ref_leak_check COMMIT: fail unless no ref that git for-each-ref lists from
# repo_root contains COMMIT, the dry-run commit, so a branch, tag, note,
# remote-tracking ref or other such ref created or moved onto it, or onto a
# descendant of it, fails the run, and so does such a ref that already
# contained it before the run, as a ref left on the same commit by an earlier
# run at the same HEAD can. So its message says that a ref contains the
# commit, not who wrote that ref. The HEAD and the per-worktree refs of any
# other worktree, and a ref outside refs/ other than HEAD, such as ORIG_HEAD,
# of any worktree, are not listed, so they are not checked. The listing reads
# every commit's parents as its object records them: replace refs are turned
# off, and the graft file and the shallow file are each set to an empty path,
# which git reads as no file, so no refs/replace/ ref, graft or shallow
# boundary can give a descendant of COMMIT other parents and hide a ref that
# contains it. The header states what the listing finds in a shallow clone.
# A failing git call fails
# the run and is never read as an empty listing, and so does any text that git
# writes to standard error while it lists them, such as the warning with which
# it skips a ref whose name it rejects (listed_refs).
ref_leak_check() {
  local holders
  holders="$(GIT_GRAFT_FILE='' git -C "${repo_root}" --no-replace-objects --shallow-file '' \
    for-each-ref --contains "$1" --format='ref %(refname)' 2>&1)" \
    || { [ -z "${holders}" ] || (printf '%s\n' "${holders}" >&2) || true
         fail "could not list the refs of ${repo_root} that contain the dry-run commit $1"; }
  listed_refs "${holders}" "the refs of ${repo_root} that contain the dry-run commit $1"
  [ -z "${listed}" ] \
    || fail "no git ref may contain the dry-run commit at the end of the run; these refs contain its commit $1:
${listed}"
}

dry_date="${DRY_DATE:-$(date -u +%F)}"
case "${dry_date}" in
  [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;;
  *) fail "DRY_DATE must be YYYY-MM-DD, got ${dry_date}" ;;
esac
# A date that predates the current page stamps, so a broken stamping step
# cannot pass by leaving the existing dates in place.
seed_date="2020-01-01"

refs_before="$(ref_snapshot)"

# git_off holds the options that turn off, for 1 git call, the hooks, the
# core.fsmonitor program and the pager that git can otherwise run from its
# configuration during the git calls of this script, whatever the
# configuration asks, and every later git call of the script, the exit
# cleanup's included, other than the reads of step 6, runs with them:
# --no-pager, so no pager that pager.<command> or core.pager names runs when
# the call writes to a terminal; core.hooksPath set to the null device, which
# holds no hook, so no hook of the repository runs, such as post-checkout here;
# and core.fsmonitor set to false, so no core.fsmonitor program runs, which git
# otherwise starts on reading the index.
git_off=(--no-pager -c core.hooksPath=/dev/null -c core.fsmonitor=false)

# export_settings SETTING...: append each SETTING, a name, an equals sign and a
# value, to GIT_CONFIG_PARAMETERS, quoted as git quotes it there. git -c passes
# its settings to the git processes it starts in that variable, and git reads
# them after every other configuration, so every later git process of the dry
# run, its tools' included, runs with each SETTING, whatever any other
# configuration asks.
export_settings() {
  local setting quoted
  for setting in "$@"; do
    quoted="${setting//\'/\'\\\'\'}"
    quoted="'${quoted//!/\'\\!\'}'"
    GIT_CONFIG_PARAMETERS="${GIT_CONFIG_PARAMETERS:+${GIT_CONFIG_PARAMETERS} }${quoted}"
  done
  export GIT_CONFIG_PARAMETERS
}

# turn_off_filters NAMES: for each filter driver in NAMES, each name ended by a
# newline, export its clean, smudge and process commands set to empty, which git
# reads as no command, and its required flag set to false, so that driver runs
# on checking out, staging, hashing or archiving no file. A name that holds an
# equals sign fails the run, since git would read that sign as the end of the
# setting's name and leave the driver on. The loop reads NAMES from a variable
# that a checked assignment sets, through read_lines, not from a process
# substitution, whose exit status bash drops, so a failure of the printf that
# writes NAMES fails the run and is never read as an empty list, or a shorter
# one, which would leave a driver on.
turn_off_filters() {
  local name names
  local -a settings=() lines=()
  names="$(printf '%s' "$1" && printf '.')" \
    || fail "could not read the names of the filter drivers to turn off"
  names="${names%.}"
  if [ -n "${names}" ]; then
    read_lines "${names%$'\n'}" "the names of the filter drivers to turn off"
    for name in "${lines[@]}"; do
      case "${name}" in
        *=*) fail "could not turn off the filter driver ${name}, whose name holds an equals sign" ;;
      esac
      settings+=("filter.${name}.clean=" "filter.${name}.smudge=" "filter.${name}.process="
        "filter.${name}.required=false")
    done
  fi
  [ "${#settings[@]}" -eq 0 ] || export_settings "${settings[@]}"
}

# A filter runs only on a path that an attribute gives a filter driver. So the
# dry run keeps every attribute file other than the info/attributes file out
# of reach of its git processes, other than the .gitattributes files of a tree
# that git archive, or the git check-attr below given --source, reads, and
# turns off every filter driver that the info/attributes file names and every
# one that the configuration read from repo_root defines, which git config
# lists; then no filter applies, whatever the configuration that git reads in
# any worktree defines, other than a driver that the info/attributes file, or
# the tree that git archive archives, comes to name during the run. The
# drivers that the attributes of the dry-run commit name are turned off below,
# before step 1 runs git archive. The first 3 git calls below run before these
# settings exist, and read no index and pass no file content through a filter,
# although the configuration that they read can include a file that lies in a
# worktree. A git error in
# any of them, or an error in reading the info/attributes file, fails the run.
filter_rc=0
filter_keys="$(git "${git_off[@]}" config --name-only --get-regexp '^filter\.')" || filter_rc=$?
case "${filter_rc}" in
  0|1) ;;
  *) fail "could not list the filter drivers of ${repo_root} (git config exit ${filter_rc})" ;;
esac
filter_drivers=""
read_lines "${filter_keys}" "the filter settings that git config lists from ${repo_root}"
for filter_key in "${lines[@]}"; do
  case "${filter_key}" in
    filter.*.*) filter_driver="${filter_key#filter.}"; filter_driver="${filter_driver%.*}" ;;
    *) continue ;;
  esac
  filter_drivers+="${filter_driver}"$'\n'
done
# The info/attributes file of the repository, which every worktree of it
# reads, is the attribute file that the settings below leave in reach. Every
# word of it that starts with filter= names a driver, the rest of the word, up
# to a space, a tab, a carriage return, a newline or a NUL byte, at which git
# ends a word; a word in a comment, or the pattern of a line, is read as one
# too, which turns off at most a driver that no attribute names. A missing
# file names none, as git reads it.
attributes_file="$(git "${git_off[@]}" rev-parse --git-path info/attributes)" \
  || fail "could not find the info/attributes file of ${repo_root}"
attributes_drivers="$(python3 -I - "${attributes_file}" <<'PYATTR'
import sys
try:
    with open(sys.argv[1], "rb") as attributes:
        data = attributes.read()
except (FileNotFoundError, NotADirectoryError):
    data = b""
names = set()
for blank in (b"\0", b"\t", b"\r", b"\n"):
    data = data.replace(blank, b" ")
for word in data.split(b" "):
    if word.startswith(b"filter="):
        names.add(word[len(b"filter="):])
sys.stdout.buffer.write(b"".join(name + b"\n" for name in sorted(names)) + b".")
PYATTR
)" || fail "could not read the filter drivers that ${attributes_file} names"
attributes_drivers="${attributes_drivers%.}"
empty_tree="$(git "${git_off[@]}" hash-object -t tree --stdin < /dev/null)" \
  || fail "could not name the empty tree of ${repo_root}"
# Every later git process of the dry run, its tools' included, reads no
# system attribute file (GIT_ATTR_NOSYSTEM), no attribute file that
# core.attributesFile or its default names (core.attributesFile set to the
# null device), and the .gitattributes files of the empty tree, which holds
# none, in place of those of its worktree, index or HEAD (GIT_ATTR_SOURCE), so
# only the info/attributes file stays in reach, and, in git archive, the
# .gitattributes files of the tree it archives, which git archive reads
# whatever GIT_ATTR_SOURCE names, and, in a git check-attr given --source,
# those of the tree it names, as in the read below of the filter drivers of
# the dry-run commit; step 1 runs git archive only after the drivers that
# those name are turned off below.
export GIT_ATTR_NOSYSTEM=1 GIT_ATTR_SOURCE="${empty_tree}"
export_settings core.attributesFile=/dev/null
turn_off_filters "${filter_drivers}${attributes_drivers}"
# The exit cleanup tries to remove what the run leaves in TMPDIR: the
# temporary file of the check of GIT_ATTR_SOURCE below, while the
# script holds its name, the throwaway worktree, once the script holds the
# name of its folder, and the temporary folder of step 1d, while the script
# holds its name. It is set before any of them exists, and bash runs it on every
# exit of the run from here on, an exit through fail or one that a signal such
# as HUP, INT or TERM causes included. It tries to unregister the worktree only
# once git worktree add has succeeded, which worktree_added records, and
# otherwise only removes its folder, so a git worktree add that fails is never
# reported as a registration that the exit cleanup could not remove. A removal
# that fails there leaves its entry behind; the exit cleanup then names each
# entry that it could not remove, the registration of a worktree that git
# worktree add has added included, and ends with exit 1 a
# run that would otherwise exit 0, while a run that already fails, or that a
# signal is ending, keeps its own status, even when the exit cleanup cannot
# write those names. A signal
# that no trap can catch, such as KILL, leaves them
# behind, and a signal that ends the run after mktemp has made the file or the
# folder and before the script holds its name leaves that entry behind, since
# the exit cleanup then has no name to remove; the run's own removal of the
# file, below, has a window of the same kind, and so has the record that git
# worktree add has succeeded, since a signal that ends the run after that git
# call and before that record leaves the registration behind. The exit
# cleanup also tries to remove the temporary folder of step 1d, which holds
# the copy of the worktree and the copies of the evicted files, with the same
# care: only while the script holds its name, which only the mktemp of step 1d
# gives it, so the folder is one that this run made. It names that folder too
# when it could not remove it. Step 1d clears that name before its own removal
# of the folder, so that removal has a window of the same kind as that of the
# file.
attr_source_log=""
worktree=""
worktree_added=""
pretag_dir=""
cleanup() {
  local status=$? left=""
  if [ -n "${attr_source_log}" ]; then
    rm -f "${attr_source_log}" \
      || left+="release-dry-run: the exit cleanup could not remove the temporary file ${attr_source_log}"$'\n'
  fi
  if [ -n "${worktree}" ]; then
    if [ -n "${worktree_added}" ]; then
      cd "${repo_root}" && git "${git_off[@]}" worktree remove --force "${worktree}" >/dev/null 2>&1 \
        || left+="release-dry-run: the exit cleanup could not unregister the worktree ${worktree} from ${repo_root}"$'\n'
    fi
    rm -rf "${worktree}" \
      || left+="release-dry-run: the exit cleanup could not remove the folder ${worktree}"$'\n'
  fi
  if [ -n "${pretag_dir}" ]; then
    rm -rf "${pretag_dir}" \
      || left+="release-dry-run: the exit cleanup could not remove the folder ${pretag_dir}"$'\n'
  fi
  if [ -n "${left}" ]; then
    # These names are written as fail writes its message (see fail).
    (printf '%s' "${left}" >&2) || true
    [ "${status}" -ne 0 ] || exit 1
  fi
}
trap cleanup EXIT
# A git that ignores GIT_ATTR_SOURCE would read the attribute files of the
# throwaway worktree, so the run fails unless git refuses a GIT_ATTR_SOURCE
# that names no tree. Only the refusal that git gives such a source counts:
# exit 128 with the message "fatal: bad --attr-source or GIT_ATTR_SOURCE" and
# nothing else on standard error, read in the C locale so that the message is
# not translated. Exit 0 fails the run as a git that ignores the variable,
# and any other exit status or message fails it too, since a git that ignores
# the variable can fail the call for another reason. Standard error is
# written to a temporary file, and cmp compares that file byte for byte with
# the message and its newline, so a NUL byte, a carriage return, a space, a
# blank line or another line anywhere in it fails the run. It is not compared
# in a shell variable, since a command substitution drops every NUL byte and
# every newline at the end of what it captures. On a failure the file is
# shown through cat -v, which shows a NUL byte as ^@ and a carriage return as
# ^M. The file is read so on every run, and a cat that cannot read it fails
# the run, after the checks for exit 0 of git and for a cmp that cannot
# compare, so a failed read is never taken for an empty file. Each printf of
# the check is checked on its own, after the check for a cmp that cannot
# compare and before that of cat: the printf that writes git's message to
# cmp, so a failed write is never taken for a mismatch or named as a failure
# of cmp, and the printf of the mark that follows what cat read, which keeps
# the newlines at its end and carries the status of cat, so a failed write is
# never named as a failure of cat. Before it goes
# on or fails, the run clears the name of the temporary file
# of the check of GIT_ATTR_SOURCE, so that the exit cleanup cannot remove a
# file that another process makes later under that name, and then tries to
# remove the file itself, and fails if that removal fails; a signal that ends
# the run between that clearing and that removal, or a failure of that
# removal, leaves the file behind, since the exit cleanup then has no name to
# remove. The exit cleanup above tries to
# remove the file on any other exit once the script holds its name, such as one
# that a signal causes while git runs.
attr_source_log="$(mktemp)" \
  || fail "could not make a temporary file for the standard error of the check of GIT_ATTR_SOURCE"
attr_source_rc=0
GIT_ATTR_SOURCE=.. LC_ALL=C git "${git_off[@]}" check-attr filter -- tools/release-dry-run.sh \
  2>"${attr_source_log}" >/dev/null || attr_source_rc=$?
attr_source_pipe=(0 0)
printf 'fatal: bad --attr-source or GIT_ATTR_SOURCE\n' | cmp -s - "${attr_source_log}" \
  || attr_source_pipe=("${PIPESTATUS[@]}")
attr_source_said="${attr_source_pipe[0]}"
attr_source_cmp="${attr_source_pipe[1]}"
attr_source_mark=0
attr_source_err="$(attr_source_read=0
  cat -v "${attr_source_log}" || attr_source_read=$?
  printf '.%s' "${attr_source_read}")" || attr_source_mark=$?
attr_source_file="${attr_source_log}"
attr_source_log=""
rm -f "${attr_source_file}" || fail "could not remove the temporary file ${attr_source_file}"
attr_source_read=""
if [ "${attr_source_mark}" -eq 0 ]; then
  attr_source_read="${attr_source_err##*.}"
  attr_source_err="${attr_source_err%.*}"
fi
if [ "${attr_source_rc}" -eq 0 ]; then
  fail "git ignores GIT_ATTR_SOURCE, so the dry run cannot keep the attribute files of its worktree out of reach"
fi
if [ "${attr_source_cmp}" -gt 1 ]; then
  fail "could not compare the standard error of the check of GIT_ATTR_SOURCE with git's message (cmp exit ${attr_source_cmp})"
fi
if [ "${attr_source_said}" -ne 0 ]; then
  fail "could not write git's message for cmp to compare with the standard error of the check of GIT_ATTR_SOURCE (printf exit ${attr_source_said})"
fi
if [ "${attr_source_mark}" -ne 0 ]; then
  fail "could not write the mark that ends what cat read of the standard error of the check of GIT_ATTR_SOURCE (printf exit ${attr_source_mark})"
fi
if [ "${attr_source_read}" -ne 0 ]; then
  fail "could not read the standard error of the check of GIT_ATTR_SOURCE to show it (cat exit ${attr_source_read})"
fi
if [ "${attr_source_rc}" -ne 128 ] || [ "${attr_source_cmp}" -ne 0 ]; then
  [ -z "${attr_source_err}" ] || (printf '%s\n' "${attr_source_err%$'\n'}" >&2) || true
  fail "git did not refuse a GIT_ATTR_SOURCE that names no tree as it refuses such a source, so the dry run cannot show that git reads that variable (git check-attr exit ${attr_source_rc})"
fi

# The first Version: line is authoritative and must be a bare X.Y.Z, the same
# strict rule the release gates apply; a malformed first line is rejected here,
# never skipped to a later matching line. 1 shared strict extractor,
# tools/skill-version.py, does the reading and validation for every site, so the
# shell, the workflow, and the Python gates agree byte for byte (including on a
# NUL, which the old capture-then-sed form silently stripped), but for an X.Y.Z
# that is not in canonical form, such as 01.0.14: tools/check-release-links.py
# refuses it (exit 3), tools/skill-version.py reads it. The raw blob is
# piped straight in: skill-version.py reads ALL of stdin, so git show completes
# and can take no SIGPIPE, and the ~64KB-pipe exit-141 regression cannot recur.
if ! version="$(git "${git_off[@]}" show HEAD:cleanlanguage/skills/cleanlanguage/SKILL.md | python3 -I tools/skill-version.py)"; then
  fail "could not read a valid bare X.Y.Z Version: line from cleanlanguage/skills/cleanlanguage/SKILL.md at HEAD"
fi
patch="${version##*.}"
dry_version="${version%.*}.$(( 10#${patch} + 1 ))"
dry_tag="v${dry_version}"
echo "release-dry-run: version ${version} at HEAD; dry-run version ${dry_version}; date ${dry_date}."

worktree="$(mktemp -d)"
# Like every later git call of the script other than the reads of step 6, the
# exit cleanup's included, git worktree add runs with git_off and the
# attribute and filter settings exported above, so no hook, core.fsmonitor
# program or pager runs inside it, and no filter other than a driver that the
# info/attributes file comes to name during the run.
git "${git_off[@]}" worktree add --detach "${worktree}" HEAD >/dev/null
worktree_added=yes
cd "${worktree}"

# Stand in for the human version-bump commit that precedes a real release.
# The commit lives on the worktree's detached HEAD and is discarded with it.
# The Version: line can carry trailing whitespace (a Markdown hard break),
# so replace the number in place and keep the rest of the line intact.
sed -i -E "s/^(Version:[[:space:]]*)[0-9][0-9.]*/\1${dry_version}/" cleanlanguage/skills/cleanlanguage/SKILL.md
grep -qE "^Version:[[:space:]]*${dry_version}([[:space:]]|\$)" cleanlanguage/skills/cleanlanguage/SKILL.md \
  || fail "could not set the dry-run version in SKILL.md"
# A real bump above the undated baseline also stamps the Released line
# with the UTC day of the release, so stamp the dry-run date directly after the
# Version line: insert the line when HEAD carries none (the undated baseline)
# and replace its value otherwise, keeping the 2-space hard break. The
# shared extractor then confirms the stamped value.
python3 -I - "${dry_date}" <<'PYDATE'
import sys
from pathlib import Path
d = sys.argv[1]
p = Path("cleanlanguage/skills/cleanlanguage/SKILL.md")
lines = p.read_bytes().decode("utf-8").split("\n")
vi = next(i for i, l in enumerate(lines) if l.startswith("Version:"))
if vi + 1 < len(lines) and lines[vi + 1].startswith("Released:"):
    lines[vi + 1] = "Released: " + d + "  "
else:
    lines.insert(vi + 1, "Released: " + d + "  ")
p.write_bytes("\n".join(lines).encode("utf-8"))
PYDATE
# The client, tools/skill-release-date-client.py, runs the extractor in its
# --json mode and is probed first, so a missing or broken tool is reported as
# that. Then exit 11 or 13 means the stamp did not produce a well-formed line,
# exit 14 means the stamped file could not be read, and any other exit means
# the tool is unavailable or crashed, reported as that. The probe captures
# both streams of the client (which writes the value on stdout on exit 0,
# and only its message on stderr otherwise), so its reason is relayed.
probe_rc=0
probe="$(python3 -I tools/skill-release-date-client.py baseline 2>&1)" || probe_rc=$?
case "${probe_rc}" in
  0) [[ "${probe}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "tools/skill-release-date.py is unavailable or broken (probe exit 0)" ;;
  *)
    [ -z "${probe}" ] || (printf '%s\n' "${probe}" >&2) || true
    fail "tools/skill-release-date.py is unavailable or broken (probe exit ${probe_rc})"
    ;;
esac
stamped_rc=0
stamped="$(python3 -I tools/skill-release-date-client.py extract-file cleanlanguage/skills/cleanlanguage/SKILL.md)" || stamped_rc=$?
case "${stamped_rc}" in
  0) ;;
  11|13) fail "could not set the dry-run Released date in SKILL.md (client exit ${stamped_rc})" ;;
  14) fail "could not read the stamped cleanlanguage/skills/cleanlanguage/SKILL.md for its Released line (client exit 14)" ;;
  *) fail "tools/skill-release-date.py is unavailable or crashed (exit ${stamped_rc}) reading the stamped SKILL.md" ;;
esac
[ "${stamped}" = "${dry_date}" ] \
  || fail "could not set the dry-run Released date in SKILL.md (read ${stamped}, wanted ${dry_date})"

# The short skill of the plugin names the version and the release day too,
# and the packager refuses a build whose short skill names another version
# or another day than SKILL.md, when the Claude Code manifest declares the
# short skill. A real bump stamps both skills, so the dry run stamps the
# short skill as it stamps SKILL.md: the number of its Version: line in
# place, and its Released line directly after that line, replaced in place
# with the rest of the line kept, or inserted when none stands there. 2
# greps then confirm the 2 stamped values; the packager of step 1 reads the
# Released line through the shared extractor. A short skill that is absent
# at HEAD is left absent, so the packager refuses the build when the
# manifest declares it.
short_skill="cleanlanguage/skills/cleanlanguage-8k/SKILL.md"
if [ -e "${short_skill}" ]; then
  sed -i -E "s/^(Version:[[:space:]]*)[0-9][0-9.]*/\1${dry_version}/" "${short_skill}"
  grep -qE "^Version:[[:space:]]*${dry_version}([[:space:]]|\$)" "${short_skill}" \
    || fail "could not set the dry-run version in ${short_skill}"
  python3 -I - "${dry_date}" "${short_skill}" <<'PY8K'
import re
import sys
from pathlib import Path
d, p = sys.argv[1], Path(sys.argv[2])
lines = p.read_bytes().decode("utf-8").split("\n")
vi = next(i for i, l in enumerate(lines) if l.startswith("Version:"))
if vi + 1 < len(lines) and lines[vi + 1].startswith("Released:"):
    lines[vi + 1] = re.sub(r"^Released:[ \t]*[^ \t]*", lambda m: "Released: " + d, lines[vi + 1])
else:
    lines.insert(vi + 1, "Released: " + d)
p.write_bytes("\n".join(lines).encode("utf-8"))
PY8K
  grep -qE "^Released:[[:space:]]*${dry_date}[[:space:]]*\$" "${short_skill}" \
    || fail "could not set the dry-run Released date in ${short_skill}"
fi

# The 2 plugin manifests, the Claude Code manifest and the Agent Plugins
# manifest, carry the same version, and release-package.sh asserts that each
# agrees with SKILL.md. A real release bumps SKILL.md, the short skill and
# the 2 manifests together, so the dry run
# must too, or it would fail on a mismatch it created itself. A manifest that
# is absent at HEAD is left absent, so the packager refuses it.
python3 -I - "${dry_version}" <<'PYVER'
import json, pathlib, sys
v = sys.argv[1]
for name in ("cleanlanguage/.claude-plugin/plugin.json", "cleanlanguage/plugin.json"):
    p = pathlib.Path(name)
    try:
        p.stat()
    except (FileNotFoundError, NotADirectoryError):
        continue
    d = json.loads(p.read_text(encoding="utf-8"))
    d["version"] = v
    p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
PYVER
for manifest in cleanlanguage/.claude-plugin/plugin.json cleanlanguage/plugin.json; do
  [ -e "${manifest}" ] || continue
  python3 -I -c 'import json,sys; v=json.load(open(sys.argv[1]))["version"]; sys.exit(0 if v==sys.argv[2] else 1)' "${manifest}" "${dry_version}" \
    || fail "could not set the dry-run version in ${manifest}"
done
# The dry-run commit, for the leak check of step 6. The script makes it with
# git commit-tree, from the staged tree, on the commit the HEAD of this
# worktree resolves to, with the dry run's identity, dates and message. git
# commit-tree prints the name of the commit it writes, so the saved name is the
# commit the dry run made, and the leak check reads it, never a later HEAD. git
# update-ref then moves the HEAD of this worktree from the parent to that
# commit, and fails if that HEAD is no longer at the parent.
# Every git call here runs with git_off and the attribute and filter settings,
# as git worktree add does above, so no hook, core.fsmonitor program or pager,
# and no filter other than a driver that the info/attributes file comes to
# name during the run, can change the commit, keep another or move that HEAD
# inside them; the run then fails unless that HEAD is at the dry-run commit,
# so the steps below read that commit. Its object is in the store the worktree
# shares with repo_root, so repo_root resolves it. git commit-tree runs with
# commit signing turned off, whatever the configuration asks, so the dry-run
# commit is never signed. Every git call here fails the run with exit 1 on an
# error.
dry_message="Dry run: version ${dry_version}"
git "${git_off[@]}" add -u || fail "could not stage the dry-run version bump"
dry_tree="$(git "${git_off[@]}" write-tree)" || fail "could not write the tree of the dry-run commit"
dry_parent="$(git "${git_off[@]}" rev-parse --verify HEAD)" \
  || fail "could not read the HEAD of the dry run's worktree before its commit"
dry_commit="$(GIT_AUTHOR_DATE="${dry_date}T12:00:00 +0000" GIT_COMMITTER_DATE="${dry_date}T12:00:00 +0000" \
  git "${git_off[@]}" -c user.name="release-dry-run" -c user.email="release-dry-run@invalid" \
  -c commit.gpgSign=false commit-tree -p "${dry_parent}" -m "${dry_message}" "${dry_tree}")" \
  || fail "could not make the dry-run commit"
git "${git_off[@]}" update-ref --no-deref -m "${dry_message}" HEAD "${dry_commit}" "${dry_parent}" \
  || fail "could not move the HEAD of the dry run's worktree from ${dry_parent} to the dry-run commit ${dry_commit}"
dry_head="$(git "${git_off[@]}" rev-parse --verify HEAD)" \
  || fail "could not read the HEAD of the dry run's worktree after its commit"
[ "${dry_head}" = "${dry_commit}" ] \
  || fail "the HEAD of the dry run's worktree is at ${dry_head}, not at the dry-run commit ${dry_commit}; another process moved that HEAD"
# git archive, which the packager of step 1 runs on HEAD, reads the
# .gitattributes files of the tree it archives whatever GIT_ATTR_SOURCE
# names, so every filter driver that an attribute gives a path of the dry-run
# commit, read as git archive reads them, is turned off too. git check-attr
# prints set, unset or unspecified both for an attribute that names no driver
# and for a driver of that name, so a driver of each of those names is turned
# off too. A git error in either call here, git ls-tree or git check-attr,
# fails the run.
tree_drivers="$(git "${git_off[@]}" ls-tree -r --name-only "${dry_commit}" \
  | git "${git_off[@]}" check-attr --source "${dry_commit}" --stdin filter \
  | sed 's/.*: //' | LC_ALL=C sort -u && printf '.')" \
  || fail "could not read the filter drivers that the attributes of the dry-run commit ${dry_commit} name"
turn_off_filters "${tree_drivers%.}"

# Seed the modified-date fields with an old sentinel so the writer must restamp
# them for the gates and assertions to pass: the modified dates of the install,
# verify and instructions pages in site-src/site.json, which the generator
# stamps into the pages, and the same stamps in the committed pages and the
# sitemap. The instructions page (site/for-ai/index.html) is seeded like the
# other 2 because a release always changes its embedded text, so the writer
# must restamp it too. Publish dates are left untouched.
python3 -I - "${seed_date}" <<'PYSEED'
import sys, re, pathlib
d = sys.argv[1]
sj = pathlib.Path("site-src/site.json"); t = sj.read_text(encoding="utf-8")
for page_id in ("install", "verify", "instructions"):
    t, n = re.subn(r'(\{"id": "' + page_id + r'", [^\n]*?"modified": ")\d{4}-\d{2}-\d{2}(")', rf'\g<1>{d}\g<2>', t, count=1)
    if n != 1:
        sys.exit(f"seed: expected 1 modified date for {page_id} in site-src/site.json, got {n}")
sj.write_text(t, encoding="utf-8")
for f in ("site/install/index.html", "site/verify/index.html", "site/for-ai/index.html"):
    p = pathlib.Path(f); t = p.read_text(encoding="utf-8")
    t, a = re.subn(r'(<meta property="article:modified_time" content=")\d{4}-\d{2}-\d{2}(")', rf'\g<1>{d}\g<2>', t, count=1)
    t, b = re.subn(r'("dateModified":\s*")\d{4}-\d{2}-\d{2}(")', rf'\g<1>{d}\g<2>', t, count=1)
    if a != 1 or b != 1:
        sys.exit(f"seed: expected 1 modified stamp and 1 dateModified in {f}, got {a} and {b}")
    p.write_text(t, encoding="utf-8")
sm = pathlib.Path("site/sitemap.xml"); t = sm.read_text(encoding="utf-8")
for slug in ("install", "verify", "for-ai"):
    t, n = re.subn(r'(<loc>https://cleanlanguage\.ai/' + slug + r'/</loc>\s*<lastmod>)\d{4}-\d{2}-\d{2}(</lastmod>)', rf'\g<1>{d}\g<2>', t, count=1)
    if n != 1:
        sys.exit(f"seed: expected 1 sitemap lastmod for /{slug}/, got {n}")
sm.write_text(t, encoding="utf-8")
PYSEED
grep -q "article:modified_time\" content=\"${seed_date}\"" site/install/index.html \
  || fail "the sentinel seed did not take on the install page"
grep -q "article:modified_time\" content=\"${seed_date}\"" site/for-ai/index.html \
  || fail "the sentinel seed did not take on the instructions page"
grep -q "\"id\": \"install\", .*\"modified\": \"${seed_date}\"" site-src/site.json \
  || fail "the sentinel seed did not take in site-src/site.json"

# comparable_version VERSION: succeed only when VERSION is X.Y.Z with canonical components (no leading zero), each of
# at most 18 digits, and then leave the 3 components in BASH_REMATCH[1] to BASH_REMATCH[3]. The length of every
# component is read before any 2 components are compared.
comparable_version() {
  local i
  [[ "$1" =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] || return 1
  for i in 1 2 3; do
    [ "${#BASH_REMATCH[i]}" -le 18 ] || return 1
  done
  return 0
}
# The first version for which flat_due succeeds; mirrors FIRST_FLAT_VERSION of tools/set-release-links.py and the 3
# gates (tools/test-release-links.py pins their value). While it is empty, flat_due fails for every version.
first_flat_version="1.0.21"
# flat_due VERSION: succeed only when VERSION and first_flat_version are each X.Y.Z with canonical components (no
# leading zero) and VERSION is not below first_flat_version, as flat_due of the 4 Python tools reads it; a version
# with a component longer than 18 digits, which those tools compare, is never due here.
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
# flat is yes when flat_due reads the dry-run version as due, and no otherwise. flat_option holds no word unless
# that version is due; step 1a then sets it to the option with which both writer runs of the flip, in steps 2 and 5,
# name the flat zip's checksum. flat_outputs names the 2 flat outputs of the build for the dry-run version.
flat=no
if flat_due "${dry_version}"; then
  flat=yes
fi
flat_option=()
flat_outputs=("cleanlanguage-flat-${dry_version}.zip" "cleanlanguage-flat-${dry_version}.zip.sha256")

# 1. Validate, package, and verify the zip, exactly as the release does,
#    including the release-date check, which the workflow runs with the day
#    that the Released line names and this run with the date stamped above.
tools/release-package.sh --tag "${dry_tag}" --release-date "${dry_date}"
# Every build writes these 7 outputs: the stable and version-named skill zips,
# the version-named plugin zip, a .sha256 beside each, and SHA256SUMS.
for output in cleanlanguage.zip "cleanlanguage-${dry_version}.zip" \
  "cleanlanguage-plugin-${dry_version}.zip" cleanlanguage.zip.sha256 \
  "cleanlanguage-${dry_version}.zip.sha256" "cleanlanguage-plugin-${dry_version}.zip.sha256" \
  SHA256SUMS; do
  [ -f "dist/${output}" ] \
    || fail "the build did not write dist/${output}"
done
# When the dry-run version is due (flat), the build must also have written
# the 2 flat outputs, the flat zip and its .sha256; otherwise dist/ must hold
# neither of them.
for output in "${flat_outputs[@]}"; do
  if [ "${flat}" = yes ]; then
    [ -f "dist/${output}" ] \
      || fail "the build did not write dist/${output}, which is due from version ${first_flat_version}"
  elif [ -e "dist/${output}" ] || [ -L "dist/${output}" ]; then
    fail "the build wrote dist/${output} for version ${dry_version}, for which no flat zip is due"
  fi
done

# 1a. Prove the build is REPRODUCIBLE: a second build under a different umask
#     and a hostile ZIPOPT must yield the identical archives and checksums, the
#     skill zip and the plugin zip alike, and the flat zip when the dry-run
#     version is due, so a third party who rebuilds the
#     commit to verify the release gets our bytes.
first_sum="$(cut -d' ' -f1 < dist/cleanlanguage.zip.sha256)"
first_plugin_sum="$(cut -d' ' -f1 < "dist/cleanlanguage-plugin-${dry_version}.zip.sha256")"
first_flat_sum=""
if [ "${flat}" = yes ]; then
  first_flat_sum="$(cut -d' ' -f1 < "dist/cleanlanguage-flat-${dry_version}.zip.sha256")"
fi
( umask 077; ZIPOPT="-0" ZIP="-1" tools/release-package.sh --tag "${dry_tag}" --release-date "${dry_date}" >/dev/null )
second_sum="$(cut -d' ' -f1 < dist/cleanlanguage.zip.sha256)"
second_plugin_sum="$(cut -d' ' -f1 < "dist/cleanlanguage-plugin-${dry_version}.zip.sha256")"
[ "${first_sum}" = "${second_sum}" ] \
  || fail "the build is not reproducible: ${first_sum} vs ${second_sum} under a different umask/ZIPOPT"
[ "${first_plugin_sum}" = "${second_plugin_sum}" ] \
  || fail "the plugin zip build is not reproducible: ${first_plugin_sum} vs ${second_plugin_sum} under a different umask/ZIPOPT"
# The real checksums of the skill zip and the plugin zip just built, for step
# 2. They are read here because the refused build in 1b removes the packager's
# outputs from dist/. For the same reason the 2 zips of the pair are copied
# into the worktree's site/downloads/ here, where the post-release pull
# request commits the published pair, and dist/SHA256SUMS and the dist
# manifests of those 2 zips are each held by their sha256 for step 4.
checksum="$(cut -d' ' -f1 < "dist/cleanlanguage-${dry_version}.zip.sha256")"
plugin_checksum="$(cut -d' ' -f1 < "dist/cleanlanguage-plugin-${dry_version}.zip.sha256")"
sums_digest="$(sha256sum < dist/SHA256SUMS)" || fail "could not hash dist/SHA256SUMS"
skill_sidecar_digest="$(sha256sum < "dist/cleanlanguage-${dry_version}.zip.sha256")" \
  || fail "could not hash dist/cleanlanguage-${dry_version}.zip.sha256"
plugin_sidecar_digest="$(sha256sum < "dist/cleanlanguage-plugin-${dry_version}.zip.sha256")" \
  || fail "could not hash dist/cleanlanguage-plugin-${dry_version}.zip.sha256"
# When the dry-run version is due, the flat zip of the second build is held
# to that of the first, and its checksum and the sha256 of its dist manifest
# are read here for the same reason, for the flip and for step 4; the flat zip is copied with the 2 zips of the pair.
flat_sidecar_digest=""
if [ "${flat}" = yes ]; then
  flat_checksum="$(cut -d' ' -f1 < "dist/cleanlanguage-flat-${dry_version}.zip.sha256")"
  [ "${first_flat_sum}" = "${flat_checksum}" ] \
    || fail "the flat zip build is not reproducible: ${first_flat_sum} vs ${flat_checksum} under a different umask/ZIPOPT"
  flat_sidecar_digest="$(sha256sum < "dist/cleanlanguage-flat-${dry_version}.zip.sha256")" \
    || fail "could not hash dist/cleanlanguage-flat-${dry_version}.zip.sha256"
  flat_option=(--flat-checksum "${flat_checksum}")
fi
# A tree that already hosts zips holds earlier files of the 2 hosted zip
# families in site/downloads/: version pairs of 4 files each, the skill and
# plugin zips of 1 version with a .zip.sha256 sidecar beside each, or a lone
# plugin zip kept from before pairs were hosted. A version that is due
# (flat_due) has 6 files, its flat zip and the .zip.sha256 sidecar of that
# zip with those 4: its pair is complete only with all 6, and all 6 go when
# it is evicted. The loops below find a version only by a file of those 2
# families, so they read a flat name only as 1 of the 6 files of such a
# version. The release pull request
# keeps each complete pair that fits under the cap of 5 hosted version pairs
# counted with this release's, and takes out, in the same pull request as it
# commits the new pair, the lone plugin zips of the pre-pair layout, below
# FIRST_PAIRED_VERSION and only while the version at HEAD is not above it, and the
# files of each oldest pair above that cap, 4 or 6, as the writer's pair refusals
# demand, so the dry run evicts the same files here, as git rm would, before
# it copies in the new pair. Once any skill-family file or .zip.sha256 sidecar
# is hosted (the paired layout), an incomplete pair is damage, never a
# planned state, so the dry run fails on it instead of evicting it, and a
# lone plugin zip at or above FIRST_PAIRED_VERSION is a rollback of the
# hosted skill side, never a pre-pair layout, so the dry run fails on it too
# instead of evicting it (its message names first_flat_version when flat_due
# reads the version of that zip as due), as it does on a lone plugin zip below
# FIRST_PAIRED_VERSION
# while the SKILL.md version at HEAD is above it (above_first_paired), since
# each release above it follows a flip that hosted the pair before. A regular
# file of either family whose version is not X.Y.Z in canonical form, each
# number without a leading zero and of at most 18 digits, stops the run,
# which names the file, before any file is kept or evicted, and a lone plugin
# zip below FIRST_PAIRED_VERSION stops it too while the SKILL.md version at
# HEAD is not in that form. An entry
# of such a name that is not a regular file is left in place, so the writer
# refuses it as it would in a real release.
family_files=()
for previous in site/downloads/cleanlanguage-[0-9]*.zip \
  site/downloads/cleanlanguage-[0-9]*.zip.sha256 \
  site/downloads/cleanlanguage-plugin-[0-9]*.zip \
  site/downloads/cleanlanguage-plugin-[0-9]*.zip.sha256; do
  if [ -f "${previous}" ] && [ ! -L "${previous}" ]; then
    family_files+=("${previous}")
  fi
done
# The writer counts each name that starts with cleanlanguage-plugin to the
# plugin family (family_entries of tools/set-release-links.py), and the 2
# plugin globs above take only a name with a digit directly after
# cleanlanguage-plugin-. So a regular file whose name starts with
# cleanlanguage-plugin and is not cleanlanguage-plugin-, digits and dots that
# start with a digit, and .zip or .zip.sha256 stops the run here, with a
# message that names the file; the loop below reads the version of every
# other file of family_files. The skill globs take each name that the writer
# counts to the skill family (SKILL_SIDE).
for previous in site/downloads/cleanlanguage-plugin*; do
  if [ -f "${previous}" ] && [ ! -L "${previous}" ]; then
    [[ "${previous##*/}" =~ ^cleanlanguage-plugin-[0-9][0-9.]*\.zip(\.sha256)?$ ]] \
      || fail "${previous} is hosted under a name that starts with cleanlanguage-plugin and is not cleanlanguage-plugin-X.Y.Z.zip or cleanlanguage-plugin-X.Y.Z.zip.sha256, so the dry run stops instead of keeping or evicting a file by that name"
  fi
done
# pair_files VERSION: set pair_files to the 4 file paths of the hosted pair of
# VERSION under site/downloads/, both zips and both sidecars, and after them,
# when flat_due reads VERSION as due, those of its flat zip and of the
# sidecar of that zip, 6 paths.
pair_files() {
  pair_files=("site/downloads/cleanlanguage-$1.zip"
    "site/downloads/cleanlanguage-$1.zip.sha256"
    "site/downloads/cleanlanguage-plugin-$1.zip"
    "site/downloads/cleanlanguage-plugin-$1.zip.sha256")
  if flat_due "$1"; then
    pair_files+=("site/downloads/cleanlanguage-flat-$1.zip"
      "site/downloads/cleanlanguage-flat-$1.zip.sha256")
  fi
}
# The first release whose post-publish site update hosts the version pair; mirrors FIRST_PAIRED_VERSION of
# tools/set-release-links.py and the 3 gates (tools/test-release-links.py pins their value).
first_paired_version="1.0.19"
# below_first_paired VERSION: succeed only when VERSION is X.Y.Z with canonical components (no leading zero) and
# below first_paired_version, as below_first_paired of the 4 Python tools reads it; any other spelling is never
# below, nor is a version with a component longer than 18 digits, which those tools compare, so an unreadable
# version fails closed (the dry run then stops instead of evicting).
below_first_paired() {
  local candidate found i
  comparable_version "$1" || return 1
  candidate=("${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}")
  comparable_version "${first_paired_version}" || return 1
  found=("${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}")
  for i in 0 1 2; do
    if [ "${candidate[i]}" -lt "${found[i]}" ]; then
      return 0
    fi
    if [ "${candidate[i]}" -gt "${found[i]}" ]; then
      return 1
    fi
  done
  return 1
}
# above_first_paired VERSION: succeed when VERSION is above first_paired_version or is not X.Y.Z with canonical
# components, as above_first_paired of the writer and the 2 release gates reads it, or has a component longer than
# 18 digits, which the writer compares, so an unreadable version counts as above (the dry run stops then, too).
above_first_paired() {
  local candidate found i
  comparable_version "$1" || return 0
  candidate=("${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}")
  comparable_version "${first_paired_version}" || return 0
  found=("${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}")
  for i in 0 1 2; do
    if [ "${candidate[i]}" -gt "${found[i]}" ]; then
      return 0
    fi
    if [ "${candidate[i]}" -lt "${found[i]}" ]; then
      return 1
    fi
  done
  return 1
}
paired=no
for previous in "${family_files[@]}"; do
  case "${previous##*/}" in
    cleanlanguage-plugin-*.zip) ;;
    *) paired=yes ;;
  esac
done
evicted_files=()
complete_versions=()
seen_versions=" "
for previous in "${family_files[@]}"; do
  found_version="${previous##*/}"
  found_version="${found_version#cleanlanguage-plugin-}"
  found_version="${found_version#cleanlanguage-}"
  found_version="${found_version%.zip.sha256}"
  found_version="${found_version%.zip}"
  comparable_version "${found_version}" \
    || fail "${previous} is hosted under the version ${found_version}, which is not X.Y.Z in canonical form, each number without a leading zero and of at most 18 digits, so the dry run stops instead of keeping or evicting a file by that version"
  case "${seen_versions}" in
    *" ${found_version} "*) continue ;;
  esac
  seen_versions="${seen_versions}${found_version} "
  pair_files "${found_version}"
  complete=yes
  for file in "${pair_files[@]}"; do
    if [ ! -f "${file}" ] || [ -L "${file}" ]; then
      complete=no
    fi
  done
  if [ "${complete}" = yes ]; then
    complete_versions+=("${found_version}")
  elif [ "${paired}" = yes ] && flat_due "${found_version}"; then
    fail "site/downloads/ hosts an incomplete pair of version ${found_version}; from version ${first_flat_version} every hosted pair is complete with its flat zip, the 3 zips and a .zip.sha256 sidecar beside each, so the dry run stops instead of evicting it"
  elif [ "${paired}" = yes ]; then
    fail "site/downloads/ hosts an incomplete pair of version ${found_version}; in the paired layout every hosted pair is complete, both zips and both .zip.sha256 sidecars, so the dry run stops instead of evicting it"
  elif ! below_first_paired "${found_version}" && flat_due "${found_version}"; then
    fail "site/downloads/ hosts the plugin zip of version ${found_version} without its pair; from version ${first_flat_version} a hosted version is a complete pair with its flat zip, in the pre-tag window as in the published state, so the dry run stops instead of evicting it"
  elif ! below_first_paired "${found_version}"; then
    fail "site/downloads/ hosts the plugin zip of version ${found_version} without its pair; from version ${first_paired_version} a hosted version is a complete pair, in the pre-tag window as in the published state, so the dry run stops instead of evicting it"
  elif ! comparable_version "${version}"; then
    fail "site/downloads/ hosts the plugin zip of version ${found_version} without its pair, and SKILL.md at HEAD names version ${version}, which is not X.Y.Z in canonical form, each number without a leading zero and of at most 18 digits, so the dry run cannot compare it with ${first_paired_version} and stops instead of evicting this lone zip"
  elif above_first_paired "${version}"; then
    fail "site/downloads/ hosts the plugin zip of version ${found_version} without its pair, and SKILL.md at HEAD names version ${version}, above ${first_paired_version}, whose release followed a flip that hosted the pair, so this lone zip is a rollback and the dry run stops instead of evicting it"
  else
    for file in "${pair_files[@]}"; do
      if [ -f "${file}" ] && [ ! -L "${file}" ]; then
        evicted_files+=("${file}")
      fi
    done
  fi
done
# The newest 4 complete pairs stay, so with the new pair at most 5 version
# pairs are hosted; each older complete pair goes whole.
if [ "${#complete_versions[@]}" -gt 4 ]; then
  ordered="$(printf '%s\n' "${complete_versions[@]}" | LC_ALL=C sort -t . -k 1,1n -k 2,2n -k 3,3n)" \
    || fail "could not order the versions of the hosted pairs"
  read_lines "${ordered}" "the versions of the hosted pairs, oldest first"
  evict_count=$(( ${#lines[@]} - 4 ))
  for found_version in "${lines[@]}"; do
    [ "${evict_count}" -gt 0 ] || break
    evict_count=$(( evict_count - 1 ))
    pair_files "${found_version}"
    for file in "${pair_files[@]}"; do
      evicted_files+=("${file}")
    done
  done
fi
# Step 1d reads the hosted files as a version-bump pull request ships them,
# the evicted ones included, so each evicted file is copied, before it goes,
# into a folder that is made here in the worktree, and step 1d moves that
# folder out of the worktree before it copies the worktree. mkdir fails the
# run when an entry of that name is there already. On an exit of the run
# before that move, the folder goes with the worktree that holds it, which
# the exit cleanup tries to remove.
evicted_hold=".release-dry-run-evicted"
if [ "${#evicted_files[@]}" -gt 0 ]; then
  mkdir -- "${evicted_hold}" || fail "could not make the folder ${evicted_hold} for the evicted files"
fi
for previous in "${evicted_files[@]}"; do
  cp -- "${previous}" "${evicted_hold}/${previous##*/}" \
    || fail "could not keep a copy of the previously hosted ${previous} for step 1d"
  rm -f -- "${previous}" || fail "could not remove the previously hosted ${previous}"
done
cp -- "dist/cleanlanguage-${dry_version}.zip" "site/downloads/cleanlanguage-${dry_version}.zip" \
  || fail "could not copy dist/cleanlanguage-${dry_version}.zip into site/downloads/"
cp -- "dist/cleanlanguage-plugin-${dry_version}.zip" "site/downloads/cleanlanguage-plugin-${dry_version}.zip" \
  || fail "could not copy dist/cleanlanguage-plugin-${dry_version}.zip into site/downloads/"
if [ "${flat}" = yes ]; then
  cp -- "dist/cleanlanguage-flat-${dry_version}.zip" "site/downloads/cleanlanguage-flat-${dry_version}.zip" \
    || fail "could not copy dist/cleanlanguage-flat-${dry_version}.zip into site/downloads/"
fi

# 1b. Prove the release-date check is live: the same commit, asked to release
#     on the sentinel day its Released line does not name, must be refused for
#     exactly that reason, before anything is built, and must leave no zip,
#     no .sha256 and no SHA256SUMS in dist/, the 2 flat outputs included.
if date_err="$(tools/release-package.sh --tag "${dry_tag}" --release-date "${seed_date}" 2>&1 >/dev/null)"; then
  fail "the packager accepted a release date (${seed_date}) that the Released line does not name"
fi
case "${date_err}" in
  *"does not match the release date (${seed_date})"*) ;;
  *) fail "the packager refused the sentinel release date for another reason: ${date_err}" ;;
esac
for output in cleanlanguage.zip cleanlanguage.zip.sha256 \
  "cleanlanguage-${dry_version}.zip" "cleanlanguage-${dry_version}.zip.sha256" \
  "cleanlanguage-plugin-${dry_version}.zip" "cleanlanguage-plugin-${dry_version}.zip.sha256" \
  "${flat_outputs[@]}" SHA256SUMS; do
  [ ! -e "dist/${output}" ] \
    || fail "the refused build left dist/${output} in place"
done

# 1c. The human version-bump commit that the synthetic bump stands in for
#     also reconciles the 4 portable renderings under site/downloads/ with
#     the bumped skill, which tools/check-portable-text-sync.sh holds a real
#     bump to: tools/build-portable-text.py regenerates the 2 generated
#     renderings, and the maintainer brings the 2 hand-maintained condensed
#     ones into line, whose Version and Released lines the stamp below
#     rewrites in place, keeping whatever follows them on each line. The
#     writer of step 2 then regenerates every page whose output changes, so
#     site/for-ai/index.html embeds the regenerated text and names the
#     dry-run version, as the site does once a real bump lands. Without this
#     reconciliation, that page and the renderings keep the version the bump
#     replaced, so the gates of step 3 would read a tree that no release
#     produces.
#     This reconciliation runs in the working tree after the synthetic bump
#     commit rather than inside it, and that split is faithful to a real
#     release: every gate of step 3 reads the working tree, where this step
#     has been applied, and the release packager archives only the
#     cleanlanguage/ directory of HEAD (git archive HEAD cleanlanguage in
#     tools/release-package.sh), so nothing under site/downloads/ is ever a
#     packaging input and the split cannot make the packaged artefacts and
#     the gated tree diverge.
python3 -I tools/build-portable-text.py
python3 -I - "${dry_version}" "${dry_date}" <<'PYCOND'
import re
import sys
from pathlib import Path
version, date = sys.argv[1], sys.argv[2]
for name in ("site/downloads/cleanlanguage-instructions-11k.md",
             "site/downloads/cleanlanguage-instructions-8k.md"):
    p = Path(name)
    lines = p.read_bytes().decode("utf-8").split("\n")
    vi = next((i for i, l in enumerate(lines) if l.startswith("Version:")), None)
    if vi is None:
        sys.exit(f"stamp: {name} has no Version: line")
    lines[vi], n = re.subn(r"^(Version:[ \t]*)[0-9][0-9.]*", r"\g<1>" + version,
                           lines[vi], count=1)
    if n != 1:
        sys.exit(f"stamp: the Version: line of {name} holds no number to replace")
    if vi + 1 < len(lines) and lines[vi + 1].startswith("Released:"):
        lines[vi + 1], n = re.subn(r"^(Released:[ \t]*)[0-9]{4}-[0-9]{2}-[0-9]{2}",
                                   r"\g<1>" + date, lines[vi + 1], count=1)
        if n != 1:
            sys.exit(f"stamp: the Released: line of {name} holds no date to replace")
    else:
        lines.insert(vi + 1, "Released: " + date)
    p.write_bytes("\n".join(lines).encode("utf-8"))
PYCOND
for rendering in site/downloads/cleanlanguage-instructions.md \
  site/downloads/cleanlanguage-instructions-29k.md \
  site/downloads/cleanlanguage-instructions-11k.md \
  site/downloads/cleanlanguage-instructions-8k.md; do
  grep -qE "^Version:[[:space:]]*${dry_version}([[:space:]]|\$)" "${rendering}" \
    || fail "could not set the dry-run version in the rendering ${rendering}"
done

# 1d. The pre-tag placeholder state. A version-bump pull request ships the
#     bumped skill, the reconciled renderings and the zero-placeholder
#     record, with every page regenerated from them, and the required gates
#     read that tree in CI, so the dry run holds the same gates to the same
#     state here: in a throwaway copy of the worktree, with the zips of
#     step 1a removed (a bump pull request commits no artefact), the files
#     that step 1a evicted from the worktree put back, each at its path (a
#     bump pull request deletes no hosted file), and dist/
#     and the .git link removed (no gate below reads history, and the copy
#     must never act on the repository), the real writer is run with the
#     zero placeholder and the pages and sitemap are regenerated, then each
#     gate of step 3 that reads the release-dependent surfaces must pass.
#     3 gates of step 3 are not run here. check-page-metadata reads each
#     page's git history, which the copy deliberately lacks. The check mode
#     of generate-sitemap is left out because this step writes the sitemap
#     itself, with --write, so that check would compare the file with the
#     output of the generator that has just written it. check-baseline-pin
#     is left out because the pin and the files that it pins are untouched:
#     neither the writer nor the sitemap generator writes them, so step 3
#     checks them once for the whole run. The flip of step 2 then
#     continues from the worktree itself, in which this step changes 1
#     thing, and only when step 1a evicted a file: before it copies the
#     worktree, it moves the folder of the evicted files, which step 1a
#     made there, into its own temporary folder, so that the worktree is
#     without that folder again. It then moves each evicted file from
#     there into the copy. When 1 of these moves or the copy fails, the
#     run fails at once and leaves that temporary folder to the exit
#     cleanup. Once the gates have run, the step first fails the run on a
#     gate that refused, which again leaves the folder to the exit
#     cleanup, so a removal that fails never keeps the message of that
#     refusal from the run. Only then does it clear the name of the
#     folder, so that the exit cleanup cannot remove a folder that another
#     process makes later under that name, and then remove the folder
#     itself, through a second variable: a removal that fails there fails
#     the run with a message that names the folder. The folder stays
#     behind when that removal fails, and when a signal ends the run after
#     the step has cleared the name and before it has removed the folder,
#     since the exit cleanup has no name to remove by then.
placeholder_checksum="0000000000000000000000000000000000000000000000000000000000000000"
pretag_dir="$(mktemp -d)" || fail "could not make a folder for the pre-tag placeholder state"
if [ "${#evicted_files[@]}" -gt 0 ]; then
  mv -- "${evicted_hold}" "${pretag_dir}/evicted" \
    || fail "could not move the folder ${evicted_hold} of the evicted files out of the worktree"
fi
cp -R . "${pretag_dir}/tree" || fail "could not copy the worktree for the pre-tag placeholder state"
rm -rf "${pretag_dir}/tree/.git" "${pretag_dir}/tree/dist"
rm -f "${pretag_dir}/tree/site/downloads/cleanlanguage-${dry_version}.zip" \
  "${pretag_dir}/tree/site/downloads/cleanlanguage-plugin-${dry_version}.zip" \
  "${pretag_dir}/tree/site/downloads/cleanlanguage-${dry_version}.zip.sha256" \
  "${pretag_dir}/tree/site/downloads/cleanlanguage-plugin-${dry_version}.zip.sha256" \
  "${pretag_dir}/tree/site/downloads/${flat_outputs[0]}" \
  "${pretag_dir}/tree/site/downloads/${flat_outputs[1]}"
for previous in "${evicted_files[@]}"; do
  mv -- "${pretag_dir}/evicted/${previous##*/}" "${pretag_dir}/tree/${previous}" \
    || fail "could not put the evicted ${previous} into the copy for the pre-tag placeholder state"
done
# Inside the ( ) below set -e is suspended, because the subshell's status is
# tested by the || that follows it, so the steps are chained with && and the
# first failing one ends the subshell with its own status.
pretag_rc=0
(
  cd "${pretag_dir}/tree" \
    && python3 -I tools/set-release-links.py --version "${dry_version}" --tag "${dry_tag}" \
      --checksum "${placeholder_checksum}" --date "${dry_date}" \
    && python3 -I tools/generate-sitemap.py --write \
    && grep -q "\"checksum\": \"${placeholder_checksum}\"" site-src/release.json \
    && python3 -I tools/check-release-links.py \
    && python3 -I tools/check-links.py \
    && python3 -I tools/check-install-page.py \
    && python3 -I tools/build-site.py --check \
    && python3 -I tools/check-instructions-page.py \
    && python3 -I tools/check-headers.py
) || pretag_rc=$?
[ "${pretag_rc}" -eq 0 ] \
  || fail "a gate refused the pre-tag placeholder state (exit ${pretag_rc}), which a version-bump pull request ships"
pretag_folder="${pretag_dir}"
pretag_dir=""
rm -rf "${pretag_folder}" || fail "could not remove the folder ${pretag_folder} of the pre-tag placeholder state"

# 2. Point the site at the dry-run release, exactly as the orchestrator's
#    post-release flip does,
#    including the real checksum of the skill zip built in step 1, read
#    after 1a, and flip the hosted side to the version pair copied there in
#    step 1a, with the plugin zip's real checksum (--plugin-checksum), in
#    the same pass, and with the flat zip's (--flat-checksum, in
#    flat_option) exactly when the dry-run version is due.
python3 -I tools/set-release-links.py --version "${dry_version}" --tag "${dry_tag}" \
  --checksum "${checksum}" --plugin-checksum "${plugin_checksum}" "${flat_option[@]}" --date "${dry_date}"

# The sitemap is regenerated from the restamped pages, repairing the sentinel
# dates seeded above. set-release-links no longer edits the sitemap; the
# generator owns it.
python3 -I tools/generate-sitemap.py --write

# 3. The writer's own gate, then these gates that the site pull request
#    also triggers: link check, page metadata, the sitemap, and the install
#    page. The portable text gate runs on every pull request, the site pull
#    request included, but it is not run here: it compares a recorded
#    skill-source hash that the maintainer re-records with its --update on a
#    real bump, and the dry run records no hash under tools/, so step 1c
#    stamps and regenerates the renderings that the gates below read, while
#    that gate's own proof stays with the real bump pull request. Of that
#    workflow's steps, only the instructions page gate runs
#    below. check-page-metadata can only pass if the writer restamped the
#    sentinel dates seeded above.
python3 -I tools/check-release-links.py
python3 -I tools/check-page-metadata.py
python3 -I tools/generate-sitemap.py
python3 -I tools/check-links.py
python3 -I tools/check-install-page.py
# The pages under site/ are generated from site-src/release.json and site-src/site.json,
# which the writer above rewrote and then regenerated from; the generator's check mode
# proves the output now matches a fresh build, and the pin is untouched.
python3 -I tools/build-site.py --check
python3 -I tools/check-baseline-pin.py
python3 -I tools/check-instructions-page.py
# The headers gate, on the site/_headers rules the writer owns for the
# hosted zips, their .zip.sha256 sidecars and SHA256SUMS.
python3 -I tools/check-headers.py

# 4. Assertions on the rewritten site. Because the dates were seeded old, a
#    passing stamp assertion here proves the writer changed them.
assert_contains() {
  grep -q "$2" "$1" || fail "expected $1 to contain: $2"
}
# assert_lacks FILE MESSAGE GREP_ARG...: fail with MESSAGE when grep, given
# GREP_ARG... and then FILE, finds a match in FILE, and fail on any other exit
# status of grep than 0 or 1, as grep exits 2 when it cannot read FILE, so an
# error of grep is never read as no match.
assert_lacks() {
  local file="$1" message="$2" rc=0
  shift 2
  grep -q "$@" "${file}" || rc=$?
  case "${rc}" in
    0) fail "${message}" ;;
    1) ;;
    *) fail "could not search ${file} for a text that must be absent from it (grep exit ${rc})" ;;
  esac
}
assert_contains site/_redirects "releases/download/${dry_tag}/cleanlanguage-${dry_version}.zip"
assert_contains site/install/index.html "cleanlanguage-${dry_version}.zip"
assert_contains site/verify/index.html "cleanlanguage-${dry_version}.zip.sha256"
assert_contains site/verify/index.html "${checksum}"
assert_contains site/verify/index.html "published checksum for version ${dry_version} is"
# No page may still name the release it replaced, in a URL or written out bare
# (the hash commands of the install page and of the verify page).
for page in site/install/index.html site/verify/index.html; do
  assert_lacks "${page}" "${page} still names cleanlanguage-${version}.zip after the rewrite" \
    -F "cleanlanguage-${version}.zip"
done
# The generated pages name the new version everywhere: the download block, the
# version labels, the checksum and the hash commands, and no old version. The
# label of the install page's skill download names the zip by its kind.
assert_contains site-src/release.json "\"version\": \"${dry_version}\""
assert_contains site-src/release.json "\"checksum\": \"${checksum}\""
assert_contains site/install/index.html "releases/download/${dry_tag}/cleanlanguage-${dry_version}.zip"
assert_contains site/install/index.html "Download the skill (zip"
assert_contains site/install/index.html "shasum -a 256 -c cleanlanguage-${dry_version}.zip.sha256"
# The command for Windows, from its first character to its last. grep reads
# the text as a basic regular expression without anchors, so the $ of the
# command is written [$] and its [0] as \[0\]. Each . of the text matches any
# character, and the line may hold other text before and after the command.
dry_zip="cleanlanguage-${dry_version}.zip"
assert_contains site/install/index.html "if ((Get-FileHash ${dry_zip} -Algorithm SHA256).Hash -eq ((Select-String -Path ${dry_zip}.sha256 -Pattern ' ${dry_zip}[$]').Line -split ' ')\[0\]) { '${dry_zip}: OK' } else { '${dry_zip}: FAILED' }"
assert_contains site/verify/index.html "<code class=\"sum\" id=\"published-checksum\">${checksum}</code>"
assert_contains site/verify/index.html "sha256sum cleanlanguage-${dry_version}.zip"
for page in site/install/index.html site/verify/index.html; do
  assert_lacks "${page}" "${page} still names version ${version} after the flip" "version ${version}\b"
done
for page in site/install/index.html site/verify/index.html site/for-ai/index.html; do
  assert_contains "${page}" "article:modified_time\" content=\"${dry_date}\""
  assert_contains "${page}" "\"dateModified\": \"${dry_date}\""
  assert_lacks "${page}" "the sentinel date survived in ${page}; stamping did not run" "${seed_date}"
done
for name in install verify instructions; do
  assert_contains site-src/site.json "\"id\": \"${name}\", .*\"modified\": \"${dry_date}\""
done
assert_lacks site-src/site.json "the sentinel date survived in site-src/site.json; stamping did not run" "${seed_date}"
# The writer rewrites site/_redirects whole, so the fixed redirects kept since
# promotion must survive the flip.
assert_contains site/_redirects "^/privacy https://posluns.ca/privacy/ 301$"
assert_contains site/_redirects "^/privacy/ https://posluns.ca/privacy/ 301$"
assert_contains site/_redirects "^/favicon.svg /assets/baseline/logos/cleanlanguage-favicon.svg 301$"
assert_contains site/_redirects "^/apple-touch-icon.png /assets/baseline/logos/cleanlanguage-touch.png 301$"
# The 8 moved and folded page addresses keep their 301 lines across the
# flip, each with and without its trailing slash, so no recorded move is
# lost when the writer rewrites the file whole.
for line in "/standard /details/ 301" \
  "/standard/ /details/ 301" \
  "/demo /use/ 301" \
  "/demo/ /use/ 301" \
  "/instructions /for-ai/ 301" \
  "/instructions/ /for-ai/ 301" \
  "/install/claude /install/ 301" \
  "/install/claude/ /install/ 301" \
  "/install/chatgpt /install/ 301" \
  "/install/chatgpt/ /install/ 301" \
  "/install/gemini /install/ 301" \
  "/install/gemini/ /install/ 301" \
  "/install/copilot /install/ 301" \
  "/install/copilot/ /install/ 301" \
  "/install/other-ai /install/ 301" \
  "/install/other-ai/ /install/ 301"; do
  moved_line_rc=0
  grep -qxF -- "${line}" site/_redirects || moved_line_rc=$?
  case "${moved_line_rc}" in
    0) ;;
    1) fail "expected site/_redirects to hold the moved-page line: ${line}" ;;
    *) fail "could not search site/_redirects for a moved-page line (grep exit ${moved_line_rc})" ;;
  esac
done
# The instructions page was rebuilt from the renderings of step 1c, so its
# embedded text names the dry-run version and no longer the replaced one.
assert_contains site/for-ai/index.html "Version: ${dry_version}\b"
assert_lacks site/for-ai/index.html \
  "site/for-ai/index.html still embeds version ${version} after the bump" \
  "Version: ${version}\b"
# The hosted side after the flip: the plugin latest line, and
# site/downloads/SHA256SUMS byte for byte the dist/SHA256SUMS of the build,
# compared by the sha256 held before 1b.
grep -qxF "/downloads/cleanlanguage-plugin-latest.zip /downloads/cleanlanguage-plugin-${dry_version}.zip 302" site/_redirects \
  || fail "expected site/_redirects to hold the plugin latest line for ${dry_version}"
[ "$(sha256sum < site/downloads/SHA256SUMS)" = "${sums_digest}" ] \
  || fail "site/downloads/SHA256SUMS is not byte-equal to the dist/SHA256SUMS of the build"
# The flip hosts the new version as a complete pair: its 4 files, or its 6
# with the flat zip and the sidecar of that zip when the dry-run version is
# due, are regular
# files under site/downloads/, with each written sidecar byte for byte the
# version-named dist manifest of the build (a real flip commits the published
# manifest's bytes), compared by the sha256s held before 1b. When the dry-run
# version is not due, neither flat name of it is an entry there.
pair_files "${dry_version}"
for file in "${pair_files[@]}"; do
  if [ ! -f "${file}" ] || [ -L "${file}" ]; then
    fail "${file} is not a regular file after the flip, which hosts the complete pair of ${dry_version}"
  fi
done
if [ "${flat}" = yes ]; then
  [ "$(sha256sum < "site/downloads/cleanlanguage-flat-${dry_version}.zip.sha256")" = "${flat_sidecar_digest}" ] \
    || fail "site/downloads/cleanlanguage-flat-${dry_version}.zip.sha256 is not byte-equal to the version-named dist manifest of the build"
else
  for output in "${flat_outputs[@]}"; do
    if [ -e "site/downloads/${output}" ] || [ -L "site/downloads/${output}" ]; then
      fail "site/downloads/${output} is in place after the flip of version ${dry_version}, for which no flat zip is due"
    fi
  done
fi
[ "$(sha256sum < "site/downloads/cleanlanguage-${dry_version}.zip.sha256")" = "${skill_sidecar_digest}" ] \
  || fail "site/downloads/cleanlanguage-${dry_version}.zip.sha256 is not byte-equal to the version-named dist manifest of the build"
[ "$(sha256sum < "site/downloads/cleanlanguage-plugin-${dry_version}.zip.sha256")" = "${plugin_sidecar_digest}" ] \
  || fail "site/downloads/cleanlanguage-plugin-${dry_version}.zip.sha256 is not byte-equal to the version-named dist manifest of the build"
# The 3 skill-side redirect lines of the paired layout, each exactly as check 9
# requires it: /claude/download and /download to the hosted skill zip, and the
# skill latest line beside the plugin latest line.
for line in "/claude/download /downloads/cleanlanguage-${dry_version}.zip 302" \
  "/download /downloads/cleanlanguage-${dry_version}.zip 302" \
  "/downloads/cleanlanguage-skill-latest.zip /downloads/cleanlanguage-${dry_version}.zip 302"; do
  skill_line_rc=0
  grep -qxF -- "${line}" site/_redirects || skill_line_rc=$?
  case "${skill_line_rc}" in
    0) ;;
    1) fail "expected site/_redirects to hold the skill-side line: ${line}" ;;
    *) fail "could not search site/_redirects for a skill-side line (grep exit ${skill_line_rc})" ;;
  esac
done
# The cap: at most 5 version pairs stay hosted once the flip is done, counted
# by their skill zips.
hosted_pair_count=0
for file in site/downloads/cleanlanguage-[0-9]*.zip; do
  if [ -e "${file}" ]; then
    hosted_pair_count=$(( hosted_pair_count + 1 ))
  fi
done
[ "${hosted_pair_count}" -le 5 ] \
  || fail "${hosted_pair_count} version pairs are hosted after the flip, where at most 5 may stay"
# Each family file the run evicted before the flip is gone, and no header rule,
# redirect or static entry names it any more. The search is grep with the
# exit handling of assert_lacks, written out here rather than as a call of
# assert_lacks: its list of words holds the files the run evicted, which only a
# run knows, so it is not 1 of the searches that the call case of
# tools/test-release-dry-run-refs.py holds to its 2 lists.
for previous in "${evicted_files[@]}"; do
  [ ! -e "${previous}" ] || fail "${previous} is still in place after the flip"
  for file in site/_headers site/_redirects site-src/site.json; do
    removed_rc=0
    grep -qF -- "${previous#site/}" "${file}" || removed_rc=$?
    case "${removed_rc}" in
      0) fail "${file} still names the removed ${previous} after the flip" ;;
      1) ;;
      *) fail "could not search ${file} for the removed ${previous} (grep exit ${removed_rc})" ;;
    esac
  done
done
# grep -q exits on its first match, so the entry is captured first and read
# from a here-string: a pipe into it would rest on the writer making only 1
# write, and any later write would take a SIGPIPE that pipefail reports.
for name in install verify for-ai; do
  entry_rc=0
  entry="$(grep -A1 "<loc>https://cleanlanguage.ai/${name}/</loc>" site/sitemap.xml)" || entry_rc=$?
  case "${entry_rc}" in
    0) grep -q "<lastmod>${dry_date}</lastmod>" <<< "${entry}" \
         || fail "the sitemap lastmod for /${name}/ was not stamped to ${dry_date}" ;;
    1) fail "the sitemap lastmod for /${name}/ was not stamped to ${dry_date}" ;;
    *) fail "could not search site/sitemap.xml for the lastmod of /${name}/ (grep exit ${entry_rc})" ;;
  esac
done

# 5. A second run must find nothing left to change.
python3 -I tools/set-release-links.py --version "${dry_version}" --tag "${dry_tag}" \
  --checksum "${checksum}" --plugin-checksum "${plugin_checksum}" "${flat_option[@]}" --date "${dry_date}" --check

# 6. Prove that the dry run moved no tag, no note and not the HEAD of the
#    script's worktree, and that no ref that git for-each-ref lists from it
#    contains the dry-run commit. The header states the proof and its
#    residual in full.
#    The comparison sees that a ref changed, not who changed it, since a
#    write that another worktree makes fails it too, so its message says that
#    a ref changed during the run, not that the dry run changed it.
refs_after="$(ref_snapshot)"
[ "${refs_before}" = "${refs_after}" ] \
  || fail "a git ref that the dry run must never move changed during the run; the HEAD of ${repo_root}, and every tag and note, before:
${refs_before}
and after:
${refs_after}"
ref_leak_check "${dry_commit}"

# Whether the flat path ran: the checks of the flat zip in steps 1, 1a and 4,
# and --flat-checksum in both writer runs of the flip.
if [ "${flat}" = yes ]; then
  echo "release-dry-run: the flat zip path ran for version ${dry_version}, which is due from version ${first_flat_version}."
else
  echo "release-dry-run: the flat zip path did not run; no flat zip is due for version ${dry_version}."
fi
echo "release-dry-run: every step, gate, and assertion passed for ${dry_tag} (nothing was published)."
