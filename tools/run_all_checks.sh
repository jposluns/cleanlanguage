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
# file names and, at its end, publishes a status record at the status path,
# which must name nothing before the run. Select mode has no mandatory checks:
# it runs exactly the run lines that the select file names and no other, not
# tools/test-run-all-checks.py, which pins this script, and not a check that a
# workflow runs before a named one, such as tools/check-python-version.py
# before tools/pages-build.sh. Each line of the select file is the text after
# "run " of 1 run line of this script, and ends in a line feed; an empty file
# selects no run line. The script reads its own file and the select file each
# through python3 -I, which opens the file without waiting, as on a FIFO,
# checks that what it opened is a regular file and reads it to the end, and a
# read error at any point of either is a refusal, never a shorter list.
#
# Before it runs any command, the script refuses with exit 2, names the cause
# on standard error and publishes no status record when only 1 of the 2
# variables is set, when either is not an absolute path, when it cannot run
# python3 -I, when it cannot read its own file or reads no run line from it, as
# when bash reads the script from its standard input, when what it opens as its
# own file is not a regular file, when a run line of it holds a tab, which a
# record cannot hold, when the select file, or what it opens as the select
# file, is not a regular file or cannot be read, when the 2 variables name the
# same path or the same file, when the select file holds a NUL byte, a line
# that repeats an earlier one or a last line that ends in no line feed, when a
# line of it, an empty line included, is no run line of this script, when it
# cannot enter the repository root, when the status path names something other
# than a regular file, such as a folder or a FIFO, when it names a file or a
# symbolic link that exists already, such as an earlier status record, an
# empty file, the status path of a run still going, this script or a check,
# when it cannot create the empty status file, its private folder or its
# progress file, when it cannot open the progress file, and when it cannot
# write its first record there. An unknown line is an error, never a skip. A
# refusal after the create of the empty status file removes that file when the
# status path still names it, and removes the private folder.
#
# The progress file. python3 -I first creates an empty file at the status path
# with an exclusive create, which fails without waiting when the path names
# anything, a symbolic link or a FIFO included. That empty file holds no
# record; it marks the status path as taken, so that a second run on the same
# path refuses at its own create, and nothing in the run reads it or writes to
# it later. python3 -I then creates a private folder of mode 700, named
# .run_all_checks. and a random part, in the folder of the status path, and in
# it, with an exclusive create, the progress file, of mode 600. The script opens the progress file once, for reading and writing,
# and writes every record through that 1 descriptor, which it closes for each
# command that it runs, so it alone holds the file open: 1 record per line, its
# fields separated by tabs, first "mode select-v1"; then "seen CMD" for each run
# line it reaches, in order, selected or not; after each selected command
# "result CMD RC SECONDS", where RC is the exit status and SECONDS the time the
# command took; and "never-run CMD" for each selected line that never ran,
# which is a failure. Once a record cannot be written, the script writes no
# further record and publishes none.
#
# The publish. The script prints its summary, and only once the last line of
# it has been written does python3 -I publish the status record, in 1 atomic
# step: it reads the progress file through the script's descriptor, opens the
# private folder and checks by its descriptor that it is the folder that the
# run created (the same device and inode), writes the records and then "exit
# CODE", the exit status of the script, to the file record, which it creates
# exclusively in that folder through the folder's descriptor, sets the mode 600
# on that file, whatever the umask and whatever a default ACL of the folder
# gave it (on a file with an ACL, that mode also sets the ACL mask to grant
# nothing), calls fsync on it, checks through the folder's descriptor that the
# name record still names the file it wrote (the same device and inode as its
# open descriptor), and renames it, through the descriptors of the 2 folders,
# over the status path. The private folder has the mode 700, so no other user
# can replace an entry in it, and it is in the folder of the status path, so
# the rename stays on 1 file system; the name record is short and fixed, so a
# status path whose last part is as long as the file system allows publishes
# as any other. When either check fails, the publish fails closed: it renames
# nothing and leaves in place what it did not create. So whatever another
# process wrote at the status path during the run, the file published there is
# the file that the run wrote and holds exactly the records of the run, and a
# reader of the path finds either what was there before the rename or the
# whole record. A publish that fails at any step, as when another process put a
# folder at the status path, removes its record file, when the name still
# names it, and leaves the status path as it was. The script removes the
# private folder at its end, whether it published or not, unless the publish
# found another folder in its place, which it keeps.
#
# The consumer rule. A consumer starts the script, waits for it to exit, and
# accepts a pass only when the script exited with status 3 and the file at the
# status path, read after that exit, holds exactly the record of the selection
# it asked for: "mode select-v1", a "seen" record for each run line in order, a
# "result" record with exit status 0 for each selected line, no "never-run"
# record, and last "exit 3". Anything else is no pass, and so is anything read
# at the status path before the script exits: the empty file, or whatever
# another process wrote there. A run that does not publish, as when a record or
# a line of its summary cannot be written or the publish fails, exits 1 and
# leaves at the status path whatever is there, the empty file or what another
# process wrote there, even a record that ends in "exit 3"; under this rule
# that is no pass, since the exit status is not 3. A run killed before the
# publish, as by a closed standard output while it prints its summary, leaves
# the empty file at the status path, and its private folder, and a run killed
# after the rename leaves a record whose script did not exit 3; under this rule
# neither is a pass.
#
# The script ignores SIGXFSZ only while it writes a record, so that a file size
# limit makes that write fail rather than end the script, and every command
# inherits the disposition of SIGXFSZ that the script was given. The time comes
# from EPOCHREALTIME, to 6 decimals; where bash lacks it, where it has another
# form at the start or at the end, or where it runs backwards, the time comes
# from SECONDS, in whole seconds and never below 0. A run line that is not
# selected prints nothing and runs nothing. Select mode itself runs no command
# but bash builtins and python3 -I, which reads the 2 files, creates the empty
# status file, the private folder and the progress file, publishes the record
# and removes the private folder; it finds the repository root by parameter
# expansion, not dirname, puts no pipe on the command of a run line, and reads
# what python3 -I prints through a command substitution. It exits 3 when every
# selected command passed, so that a selected run never reads as the full pass
# of exit 0, and it exits 1, naming what failed, when a selected command
# failed, when a selected line was never run or when a record could not be
# written. When a line of the summary cannot be written, the script publishes
# nothing and exits 1. When the publish fails, it names that in 1 line after
# the summary and exits 1.
#
# Select mode first unsets each variable and function of select mode, all
# named select_ and a word, and it unsets RUN_ALL_CHECKS_SELECT and
# RUN_ALL_CHECKS_STATUS once it has read them, so the environment presets none
# of them and no command that it runs inherits one. With neither variable set,
# the script runs every run line, as described above, and defines, sets and
# unsets no variable or function that it did not before select mode, so each
# command inherits what it inherited before, a variable or function named
# select_ and a word included. The mode is kept in the positional parameters,
# which no command inherits: 1 parameter in select mode, none without it, so a
# run without select mode drops any argument that it was given, which the
# script ignored before select mode.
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
# the empty status file binds only runs of this script: a process that removes
# it lets a second run take the path, and then the run that publishes last
# gives the record. A process that can write in the folder of the status path
# can still replace the published file after the run, so a consumer that needs
# the record to be the script's uses a status folder that no other user can
# write in. A process of the same user, or root, can reach the private folder
# and the progress file, as it can reach any file of that user, and can replace
# the record file in the moment between the last check and the rename. Select
# mode needs a bash with {var} redirections, bash 4.1 or later, and a python3
# whose os.open, os.stat, os.unlink and os.rename take a folder descriptor.
# That an open for reading that is told not to wait returns at once on a FIFO
# holds on Linux.
set -uo pipefail

if [ -n "${RUN_ALL_CHECKS_SELECT+x}" ] || [ -n "${RUN_ALL_CHECKS_STATUS+x}" ]; then
  # The state and the functions of select mode, unset so that no variable or
  # function of the environment presets them and no command inherits them.
  unset -v select_file select_status select_fd select_broken select_roster \
    select_chosen select_ran select_text select_name select_entry select_rc \
    select_seconds select_start_us select_start_s select_clock_us \
    select_clock_s select_py select_made select_dir select_dir_id
  unset -f select_refuse select_read select_setup select_enter select_record \
    select_clock select_run select_finish
  set -- select
  select_broken=0
  select_roster=()
  select_chosen=()
  select_ran=()
  # The Python program that select mode runs with python3 -I, its first argument
  # naming the action. read PATH: open PATH without waiting, as on a FIFO, and
  # print the whole file and a full stop, or exit 1 when it cannot be opened or
  # read, 2 when it holds a NUL byte and 3 when it is not a regular file. create
  # PATH: create an empty file at PATH exclusively, never following a symbolic
  # link or waiting, asking for the mode 600; then create, under a umask of
  # 077 whatever the umask that the script was given, a private folder of
  # mode 700 in the folder of PATH, of this user, and in it, exclusively and
  # through the folder's descriptor, the file progress, of mode 600 whatever
  # the umask or a default ACL gave it; print the device and inode of the empty
  # file, a space, the device and inode of the private folder, a space and the
  # private folder, as bytes, within the same cleanup as the creates; exit 3
  # when PATH names a regular file or a symbolic link that names no file, 4
  # when it names anything else, and 1 when a create fails otherwise, the mode
  # cannot be set or the print fails, after removing the empty file, when PATH
  # still names it, and the private folder. discard PATH ID FOLDER: remove PATH
  # when it names the file ID, and remove the private folder FOLDER. drop
  # FOLDER: remove the private folder FOLDER. publish FD FOLDER FOLDERID PATH
  # RECORD: read the whole file of the descriptor FD from its start; open
  # FOLDER and check that it is the folder FOLDERID; write the file and then
  # RECORD to the new file record in it, created exclusively through its
  # descriptor; set the mode 600 on it and call fsync on it; check that the
  # name record still names that file, and rename it over PATH; exit 1, after
  # removing the record file when the name still names it, when any of these
  # fails; remove FOLDER either way, unless it is not the folder FOLDERID.
  select_py='import os, stat, sys, tempfile
act, arg = sys.argv[1], sys.argv[2]
def ident(st):
    return "%d:%d" % (st.st_dev, st.st_ino)
def names(path, made):
    try:
        return ident(os.lstat(path)) == made
    except OSError:
        return False
def remove(path):
    try:
        os.unlink(path)
    except OSError:
        pass
def drop(folder):
    remove(os.path.join(folder, "progress"))
    try:
        os.rmdir(folder)
    except OSError:
        pass
if act == "read":
    try:
        fd = os.open(arg, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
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
elif act == "create":
    try:
        fd = os.open(arg, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOCTTY, 0o600)
    except FileExistsError:
        try:
            other = not stat.S_ISREG(os.stat(arg).st_mode)
        except OSError:
            other = False
        sys.exit(4 if other else 3)
    except OSError:
        sys.exit(1)
    made, folder = None, None
    try:
        try:
            made = ident(os.fstat(fd))
        finally:
            os.close(fd)
        mask = os.umask(0o077)
        try:
            folder = tempfile.mkdtemp(prefix=".run_all_checks.", dir=os.path.dirname(arg))
        finally:
            os.umask(mask)
        home = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            st = os.fstat(home)
            if st.st_uid != os.geteuid():
                raise OSError("the private folder belongs to another user")
            os.fchmod(home, 0o700)
            fd = os.open("progress", os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOCTTY | os.O_NOFOLLOW, 0o600,
                         dir_fd=home)
            try:
                os.fchmod(fd, 0o600)
            finally:
                os.close(fd)
        finally:
            os.close(home)
        sys.stdout.buffer.write(os.fsencode("%s %s %s" % (made, ident(st), folder)))
        sys.stdout.flush()
    except Exception:
        if folder is not None:
            drop(folder)
        if made is not None and names(arg, made):
            remove(arg)
        sys.exit(1)
elif act == "discard":
    if names(arg, sys.argv[3]):
        remove(arg)
    drop(sys.argv[4])
elif act == "drop":
    drop(arg)
elif act == "publish":
    fd, folder, home_id, path = int(arg), sys.argv[3], sys.argv[4], sys.argv[5]
    record = os.fsencode(sys.argv[6])
    code, home, parent, out, mine, foreign = 1, None, None, None, None, False
    try:
        data = b""
        while True:
            chunk = os.pread(fd, 65536, len(data))
            if not chunk:
                break
            data += chunk
        home = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        if ident(os.fstat(home)) != home_id:
            foreign = True
            raise OSError("the private folder is not the one that this run created")
        parent = os.open(os.path.dirname(path), os.O_RDONLY | os.O_DIRECTORY)
        out = os.open("record", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOCTTY | os.O_NOFOLLOW, 0o600,
                      dir_fd=home)
        mine = ident(os.fstat(out))
        os.fchmod(out, 0o600)
        view = memoryview(data + record)
        while view:
            done = os.write(out, view)
            if done <= 0:
                raise OSError("a write of the record file wrote nothing")
            view = view[done:]
        os.fsync(out)
        if ident(os.stat("record", dir_fd=home, follow_symlinks=False)) != mine:
            raise OSError("the record file was replaced before the rename")
        os.rename("record", os.path.basename(path), src_dir_fd=home, dst_dir_fd=parent)
        mine, code = None, 0
        try:
            os.fsync(parent)
        except OSError:
            pass
    except OSError:
        pass
    finally:
        if out is not None:
            os.close(out)
        if home is not None:
            try:
                if mine is not None and ident(os.stat("record", dir_fd=home, follow_symlinks=False)) == mine:
                    os.unlink("record", dir_fd=home)
            except OSError:
                pass
            os.close(home)
        if parent is not None:
            os.close(parent)
        if not foreign:
            drop(folder)
    sys.exit(code)
else:
    sys.exit(1)
'

  # select_refuse MESSAGE: report a select-mode setting that the script refuses.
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

  # select_setup SCRIPT: read the run lines of SCRIPT and the select file, and
  # refuse a setting or a malformed or unknown line that select mode cannot use.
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
    select_read "$1"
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
      4) select_refuse "it cannot run python3 -I, which select mode needs"; return 1 ;;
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
  }

  # select_enter SCRIPT: enter the repository root, the parent of the folder of
  # SCRIPT, found by parameter expansion; create the empty status file
  # exclusively, the private folder and the progress file in it; open the
  # progress file once, for reading and writing; and write the mode record.
  select_enter() {
    local dir=. made
    case $1 in
      */*) dir=${1%/*} ;;
    esac
    if ! cd -- "${dir:-/}/.." 2>/dev/null; then
      select_refuse "it cannot enter the repository root"
      return 1
    fi
    made=$(python3 -I -c "$select_py" create "$select_status" 2>/dev/null)
    case $? in
      0) ;;
      3) select_refuse "RUN_ALL_CHECKS_STATUS names a path that exists already"; return 1 ;;
      4) select_refuse "RUN_ALL_CHECKS_STATUS names something other than a regular file"; return 1 ;;
      *) select_refuse "it cannot create the status file and its progress file"; return 1 ;;
    esac
    select_made=${made%% *}
    made=${made#* }
    select_dir_id=${made%% *}
    select_dir=${made#* }
    if ! { exec {select_fd}<> "$select_dir/progress"; } 2>/dev/null; then
      python3 -I -c "$select_py" discard "$select_status" "$select_made" "$select_dir" 2>/dev/null
      select_refuse "it cannot open its progress file"
      return 1
    fi
    select_record mode select-v1
    if [ "$select_broken" -ne 0 ]; then
      exec {select_fd}>&-
      python3 -I -c "$select_py" discard "$select_status" "$select_made" "$select_dir" 2>/dev/null
      select_refuse "it cannot write its progress file"
      return 1
    fi
  }

  # select_record FIELD...: write 1 record to the progress file, its fields
  # separated by tabs, with SIGXFSZ ignored during the write only; note a
  # record that could not be written, after which it writes none.
  select_record() {
    local IFS=$'\t' record
    [ "$select_broken" -eq 0 ] || return 0
    record="$*"$'\n'
    trap '' XFSZ
    printf '%s' "$record" >&"$select_fd" 2>/dev/null || select_broken=1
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
  # the command, unpiped and without the descriptor of the progress file, only
  # when the select file names it, recording its result and its time. It
  # declares no local variable, since a command inherits the exported value of
  # a local one.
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

  # select_finish: record and count as failed each selected line that never ran,
  # count as failed a record that could not be written, and name what failed;
  # then, only once the last line of the summary has been written and no record
  # failed, publish the status record, with the exit record last, and exit 1,
  # or 3 when nothing failed. When a line of the summary cannot be written, it
  # publishes nothing and exits 1; when the publish fails, it names that in 1
  # more line and exits 1.
  select_finish() {
    local entry item found code=3 printed=0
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
    if [ "$select_broken" -ne 0 ]; then
      printf '==> a record could not be written to the progress file\n'
      failed+=("the progress file (a record could not be written)")
    fi
    if [ "${#failed[@]}" -gt 0 ]; then
      code=1
      printf '==> %s of the commands failed:\n' "${#failed[@]}" && printf '  %s\n' "${failed[@]}" && printed=1
    else
      printf '==> every selected command passed\n' && printed=1
    fi
    # The record reaches the status path only after the last line of the
    # summary has been written, so that a run killed or stopped while it
    # prints, as by a closed standard output, publishes no exit status that it
    # did not live to give.
    if [ "$select_broken" -ne 0 ] || [ "$printed" -eq 0 ]; then
      code=1
      python3 -I -c "$select_py" drop "$select_dir" 2>/dev/null
    elif ! python3 -I -c "$select_py" publish "$select_fd" "$select_dir" "$select_dir_id" "$select_status" \
        "exit"$'\t'"$code"$'\n' 2>/dev/null; then
      printf '==> the status record could not be published\n'
      code=1
    fi
    exec {select_fd}>&-
    exit "$code"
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
