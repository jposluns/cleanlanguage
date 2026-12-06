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
# and the select file each through python3 -I, which opens the file without
# waiting, as on a FIFO, checks that what it opened is a regular file and reads
# it to the end, and a read error at any point of either is a refusal, never a
# shorter list.
#
# Before it runs any command, the script refuses with exit 2, names the cause
# on standard error and leaves no status record when only 1 of the 2 variables
# is set, when either is not an absolute path, when it cannot run python3 -I,
# when it cannot read its own file or reads no run line from it, as when bash
# reads the script from its standard input, when what it opens as its own file
# is not a regular file, when a run line of it holds a tab, which a record
# cannot hold, when the select file, or what it opens as the select file, is
# not a regular file or cannot be read, when the 2 variables name the same path
# or the same file, when the select file holds a NUL byte, a line that repeats
# an earlier one or a last line that ends in no line feed, when a line of it, an
# empty line included, is no run line of this script, when it cannot enter the
# repository root, when the status path names something other than a regular
# file, such as a folder or a FIFO, when it names a file or a symbolic link that
# exists already, such as an earlier status file, an empty file, the status
# file of a run still going, this script or a check, when the status file
# cannot be created or, once created, opened, when the status path no longer
# names the file that the run created when the run has opened it, when another
# process holds the lock on that file, and when it cannot write its first
# record. An unknown line is an error, never a skip. A refusal at the open of
# the created file or at its first write removes that file when the status path
# still names it; a refusal at the lock leaves the empty file, and a refusal at
# the check of the opened file leaves what the status path then names.
#
# Otherwise python3 -I creates the status file with an exclusive create, which
# fails without waiting when the path names anything, a symbolic link or a FIFO
# included, asking for the mode 600, and then sets the mode 600 on the open
# file, read and write for its owner only, whatever the umask and whatever a
# default ACL of its folder gave it: on a file with an ACL, that mode also sets
# the ACL mask to grant nothing, so a named user or group entry that the file
# inherited grants nothing. A failure to set the mode removes the file when the
# status path still names it, and is a refusal. The create leaves a child
# process holding the file open until the file holds a byte, the script ends or
# 60 seconds pass. The script then opens the created file once, for reading and
# writing, through that child's descriptor under /proc, never through the
# status path, so a symbolic link put in place of the status path makes the
# open create nothing; and python3 -I, given that descriptor, checks
# that the path and the descriptor both name the file that the create made,
# takes an exclusive flock on the descriptor, which holds until the script
# closes it at its end, sets the descriptor to append, so that each write goes
# at the end of the file and none goes over a byte that another process wrote,
# and writes the first record in 1 write, truncating and removing the file
# when the descriptor cannot be set to append or that write is short or fails.
# The child closes its standard streams but the descriptor of the file, which
# is 0 when the script was started with its standard input closed and bash
# leaves descriptor 0 closed in a command substitution, so that case runs as
# any other. So 2 runs on 1 status
# path never share a file: the second fails at the create, and a run that
# reaches the file of another fails at the check or at the lock. The script
# writes every later record
# through that 1 descriptor, which it closes for each command that it runs: 1
# record per line, its fields separated by tabs, first "mode select-v1"; then
# "seen CMD" for each run line it reaches, in order, selected or not; after each selected command "result CMD RC SECONDS",
# where RC is the exit status and SECONDS the time the command took; "never-run
# CMD" for each selected line that never ran, which is a failure; and last
# "exit CODE", the exit status of the script, written after the summary, the
# last line of output, so that a run killed while it prints, as by a closed
# standard output, leaves no exit record. Once a record cannot be written,
# the script writes no further record, and it cuts off any part of that record
# that the write left at the end of the file, so the file ends in a line feed
# unless another process wrote there; a status file whose last record is not
# that exit record, as when the run is killed or a record could not be
# written, is incomplete, and a last line that ends in no line feed is no
# record.
# The script ignores SIGXFSZ only while it writes a record, so that a file size
# limit makes that write fail rather than end the script, and every command
# inherits the disposition of SIGXFSZ that the script was given. The time comes
# from EPOCHREALTIME, to 6 decimals; where bash lacks it, where it has another
# form at the start or at the end, or where it runs backwards, the time comes
# from SECONDS, in whole seconds and never below 0. A run line that is not
# selected prints nothing and runs nothing. Select mode itself runs no command
# but bash builtins and python3 -I, which reads the 2 files, creates, claims and
# reads back the status file, moves to its end and cuts off a part of a record
# there; it finds the repository root
# by parameter expansion, not dirname, puts no pipe on the command of a run
# line, and reads what python3 -I prints through a command substitution. It
# exits 3 when every selected command passed, so that a selected run never
# reads as the full pass of exit 0, and it exits 1, naming what failed, when a
# selected command failed, when a selected line was never run, when a status
# record could not be written, when the status path no longer names the file
# that the records went to, or when that file, read anew through its
# descriptor before the exit record, cannot be read or holds anything other
# than the records that the run wrote to it, a NUL byte included, as when
# another process wrote to it. Since every record goes at the end of the file,
# bytes that another process adds, few or many, stay there, before the later
# records, and the read back finds them, as it finds a file cut short or
# written over. In those last 2 cases the exit record goes on a line of its
# own: when the file ends in no line feed, a line feed goes before it. When
# the exit record itself cannot be written, the script names that in 1 line
# after the summary and exits 1.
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
# the flock binds only processes that take it, so a process other than a run of
# this script can still write to the status file; the check at the end of the
# run then fails the run, but a write after that check is not seen. The open of
# the created file needs /proc, which Linux provides; without it the script
# refuses. That an open of a FIFO for reading and writing, and an open for
# reading that is told not to wait, return at once holds on Linux.
set -uo pipefail

if [ -n "${RUN_ALL_CHECKS_SELECT+x}" ] || [ -n "${RUN_ALL_CHECKS_STATUS+x}" ]; then
  # The state and the functions of select mode, unset so that no variable or
  # function of the environment presets them and no command inherits them.
  unset -v select_file select_status select_fd select_broken select_written \
    select_roster select_chosen select_ran select_text select_name select_entry \
    select_rc select_seconds select_start_us select_start_s select_clock_us \
    select_clock_s select_py select_made select_head select_holder
  unset -f select_refuse select_read select_setup select_enter select_record \
    select_clock select_run select_finish
  set -- select
  select_broken=0
  select_written=
  select_roster=()
  select_chosen=()
  select_ran=()
  select_head=$'mode\tselect-v1\n'
  # The Python program that select mode runs with python3 -I, its first argument
  # naming the action. read PATH: open PATH without waiting, as on a FIFO, and
  # print the whole file and a full stop; read-fd FD: the same for the open file
  # FD, read from its start without moving its offset; each exits 1 when the
  # file cannot be opened or read, 2 when it holds a NUL byte and 3 when it is
  # not a regular file. create PATH PID: create PATH exclusively, never
  # following a symbolic link or waiting, asking for the mode 600, set the mode
  # 600 on the open file, whatever the umask or a default ACL gave it, start a
  # child process that keeps the file open until the file holds a byte, the
  # process PID ends or 60 seconds pass, closing its standard streams but the
  # descriptor of the file, which can be 0 when standard input was closed, and
  # print the device and inode of the
  # file, a space and the path under /proc of the child's descriptor of it;
  # exit 3 when PATH names a regular file or a symbolic link that names no
  # file, 4 when it names anything else, 1 when the create fails otherwise, the
  # mode cannot be set or the child cannot be started. discard PATH ID: remove
  # PATH when it names the file ID. claim FD PATH ID HEAD: exit 5 unless FD and
  # PATH, not through a symbolic link, both name the file ID, take an exclusive
  # flock on FD without waiting, or exit 6, set FD to append, so that every
  # later write through it goes at the end of the file, and write HEAD in 1
  # write, or, when FD cannot be set to append or that write is short or fails,
  # truncate FD and remove PATH when it names the file ID, and exit 7. end FD:
  # move the offset of FD to the end of its file and, when the file then ends
  # in a byte other than a line feed, write a line feed there, or exit 1. cut
  # FD RECORD: when the offset of FD is at the end of its file and the file
  # ends in a part of RECORD that holds no line feed, cut that part off; exit 1
  # when the offset is elsewhere or the file ends in anything else after its
  # last line feed.
  select_py='import fcntl, os, stat, sys, time
act, arg = sys.argv[1], sys.argv[2]
def ident(st):
    return "%d:%d" % (st.st_dev, st.st_ino)
def names(path, made):
    try:
        return ident(os.lstat(path)) == made
    except OSError:
        return False
if act in ("read", "read-fd"):
    try:
        fd = int(arg) if act == "read-fd" else os.open(arg, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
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
        fd = os.open(arg, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOCTTY, 0o600)
    except FileExistsError:
        try:
            other = not stat.S_ISREG(os.stat(arg).st_mode)
        except OSError:
            other = False
        sys.exit(4 if other else 3)
    except OSError:
        sys.exit(1)
    made = ident(os.fstat(fd))
    try:
        os.fchmod(fd, 0o600)
        child = os.fork()
        if child:
            sys.stdout.write("%s /proc/%d/fd/%d" % (made, child, fd))
            sys.stdout.flush()
    except OSError:
        if names(arg, made):
            os.unlink(arg)
        sys.exit(1)
    if child == 0:
        for stream in (0, 1, 2):
            if stream == fd:
                continue
            try:
                os.close(stream)
            except OSError:
                pass
        for _ in range(6000):
            try:
                if os.fstat(fd).st_size:
                    break
                os.kill(int(sys.argv[3]), 0)
            except (OSError, ValueError):
                break
            time.sleep(0.01)
        os._exit(0)
elif act == "discard":
    if names(arg, sys.argv[3]):
        os.unlink(arg)
elif act == "claim":
    fd, path, made, head = int(arg), sys.argv[3], sys.argv[4], os.fsencode(sys.argv[5])
    if ident(os.fstat(fd)) != made or not names(path, made):
        sys.exit(5)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(6)
    try:
        fcntl.fcntl(fd, fcntl.F_SETFL, fcntl.fcntl(fd, fcntl.F_GETFL) | os.O_APPEND)
        done = os.write(fd, head) if fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_APPEND else -1
    except OSError:
        done = -1
    if done != len(head):
        try:
            os.ftruncate(fd, 0)
        finally:
            if names(path, made):
                os.unlink(path)
        sys.exit(7)
elif act == "end":
    fd = int(arg)
    try:
        size = os.lseek(fd, 0, os.SEEK_END)
        if size and os.pread(fd, 1, size - 1) != b"\n" and os.write(fd, b"\n") != 1:
            sys.exit(1)
    except OSError:
        sys.exit(1)
elif act == "cut":
    fd, record = int(arg), os.fsencode(sys.argv[3])
    try:
        size = os.fstat(fd).st_size
        if os.lseek(fd, 0, os.SEEK_CUR) != size:
            sys.exit(1)
        tail = os.pread(fd, min(size, len(record)), size - min(size, len(record)))
        part = tail[tail.rfind(b"\n") + 1:]
        if part:
            if len(part) >= len(record) or not record.startswith(part):
                sys.exit(1)
            os.ftruncate(fd, size - len(part))
            os.lseek(fd, size - len(part), os.SEEK_SET)
    except OSError:
        sys.exit(1)
else:
    sys.exit(1)
'

  # select_refuse MESSAGE: report a select-mode setting that the script refuses.
  select_refuse() {
    printf 'run_all_checks: select mode refused: %s\n' "$1" >&2
  }

  # select_read ACTION ARG: set select_text to the whole of a file, which
  # select_py reads for the action read, the file at the path ARG, or read-fd,
  # the file of the descriptor ARG. Return 0, or 1 when it cannot be opened or
  # the read fails at any point, 2 when it holds a NUL byte, 3 when what is
  # opened is not a regular file, or 4 when python3 cannot be run, each of which
  # leaves select_text unset.
  select_read() {
    local rc
    unset -v select_text
    select_text=$(python3 -I -c "$select_py" "$1" "$2" 2>/dev/null)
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
    select_read read "$1"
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
    select_read read "$select_file"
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
  # SCRIPT, found by parameter expansion; create the status file exclusively;
  # open it once, for reading and writing, through the descriptor of the child
  # that the create leaves holding it, never through the status path; and claim
  # the file through that descriptor, which checks that the path and the
  # descriptor name the created file, takes the lock and writes the mode record.
  select_enter() {
    local dir=.
    case $1 in
      */*) dir=${1%/*} ;;
    esac
    if ! cd -- "${dir:-/}/.." 2>/dev/null; then
      select_refuse "it cannot enter the repository root"
      return 1
    fi
    select_made=$(python3 -I -c "$select_py" create "$select_status" "$$" 2>/dev/null)
    case $? in
      0) ;;
      3) select_refuse "RUN_ALL_CHECKS_STATUS names a path that exists already"; return 1 ;;
      4) select_refuse "RUN_ALL_CHECKS_STATUS names something other than a regular file"; return 1 ;;
      *) select_refuse "it cannot create the status file"; return 1 ;;
    esac
    select_holder=/proc/${select_made#* /proc/}
    select_made=${select_made%% *}
    if ! { exec {select_fd}<> "$select_holder"; } 2>/dev/null; then
      python3 -I -c "$select_py" discard "$select_status" "$select_made" 2>/dev/null
      select_refuse "it cannot open the status file"
      return 1
    fi
    python3 -I -c "$select_py" claim "$select_fd" "$select_status" "$select_made" "$select_head" 2>/dev/null
    case $? in
      0) select_written=$select_head ;;
      5) select_refuse "the status path no longer names the file that this run created"; return 1 ;;
      6) select_refuse "another process holds the lock on the status file"; return 1 ;;
      *) select_refuse "it cannot write the status file"; return 1 ;;
    esac
  }

  # select_record FIELD...: write 1 status record, its fields separated by tabs,
  # with SIGXFSZ ignored during the write only, and add it to select_written;
  # note a record that could not be written, after which it writes none, and
  # cut off any part of it that the write left at the end of the file.
  select_record() {
    local IFS=$'\t' record
    [ "$select_broken" -eq 0 ] || return 0
    record="$*"$'\n'
    trap '' XFSZ
    if printf '%s' "$record" >&"$select_fd" 2>/dev/null; then
      select_written+=$record
    else
      select_broken=1
      python3 -I -c "$select_py" cut "$select_fd" "$record" 2>/dev/null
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

  # select_finish: record and count as failed each selected line that never ran,
  # count as failed a status path that no longer names the file of the records,
  # a status file that cannot be read back or holds what this run did not write,
  # after which the exit record goes on a line of its own, and a record that
  # could not be written, name what failed, then write the exit record, after
  # the last line of the summary, and exit 1, or 3 when nothing failed; when the
  # exit record cannot be written, name that in 1 more line and exit 1.
  select_finish() {
    local entry item found code=3 foreign=0 broken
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
    if [ "$select_broken" -eq 0 ]; then
      # A NUL byte, which no record can hold, is a write of another process.
      select_read read-fd "$select_fd"
      case $? in
        0) [ "$select_text" = "$select_written" ] || foreign=1 ;;
        2) foreign=1 ;;
        *) foreign=2 ;;
      esac
      case $foreign in
        1)
          printf '==> the status file holds what this run did not write to it\n'
          failed+=("the status file ${select_status} (written to by another process)")
          ;;
        2)
          printf '==> the status file cannot be read back\n'
          failed+=("the status file ${select_status} (cannot be read back)")
          ;;
      esac
      if [ "$foreign" -ne 0 ] && ! python3 -I -c "$select_py" end "$select_fd" 2>/dev/null; then
        select_broken=1
      fi
    fi
    if [ "$select_broken" -ne 0 ]; then
      printf '==> a record could not be written to the status file\n'
      failed+=("the status file ${select_status} (a record could not be written)")
    fi
    if [ "${#failed[@]}" -gt 0 ]; then
      code=1
      printf '==> %s of the commands failed:\n' "${#failed[@]}"
      printf '  %s\n' "${failed[@]}"
    else
      printf '==> every selected command passed\n'
    fi
    # The exit record goes after the last line of the summary, so that a run
    # killed while it prints the summary, as by a closed standard output, leaves
    # no exit record that it did not live to give as its exit status.
    broken=$select_broken
    select_record exit "$code"
    if [ "$select_broken" -ne "$broken" ]; then
      printf '==> the exit record could not be written to the status file\n'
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
