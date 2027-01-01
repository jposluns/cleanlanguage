#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Automatic updates of the plugins from jposluns/plugins: may the question be asked, and saving the answer.
# For Linux and macOS computers without a fitting Python. SPEC.md says what it does; auto_update.py is the model.
#
#     sh "FOLDER/auto_update.sh" check    prints ASK, SILENT or MENU, changes nothing (also without a word)
#     sh "FOLDER/auto_update.sh" yes      saves "autoUpdate": true
#     sh "FOLDER/auto_update.sh" no       saves "autoUpdate": false
#
# yes and no make the same checks again. They print one line that starts with SAVED, NOT SAVED or CANNOT TELL.
# Nothing from a settings file is ever printed. No network. In doubt the answer is SILENT. MENU: a tool that is needed
# is not in /usr/bin or /bin, and there is no sign of an organization.
#
# How: od gives the bytes of a file as numbers, and one reader in awk follows the grammar of JSON through all of them.
# It prints numbers and fixed words only. dd puts the new file together, and cmp shows that it is the old one again when
# the addition is left out: that does not lean on the place that the reader gave.
#
# Stricter than the model (then SILENT or NOT SAVED):
# - a key written with a backslash, and a value of the source written with a backslash
# - very deep nesting: more than 200 objects and lists in each other
# - a number of more than 4,300 digits
# - an access list that cannot be kept, for want of a tool: any access list of settings.json, and one that the new file
#   gets from the folder and cp does not take away. The ls of BusyBox and Toybox shows none, so with it it is MENU.
# - special rights: set-user, set-group or sticky
# - HOME is not set, and there is a .claude/settings.json in the current folder, above it or in the project
# - the settings.json of the home folder is a link to that of CONFIG, and home is the current folder or the project
# - the current folder is /, and CLAUDE_PROJECT_DIR names nothing
#
# Limits:
# - A change that another program makes between the last comparison and the swap, or later through a file that it had
#   already opened, is lost. That moment is longer than in the model: a new process (mv) has to start in it. In two
#   tests with a program that put a new file there about four times in a second, 3 and 6 of 200 runs lost a change.
# - In the same moment settings.json can become a folder: then mv puts the new file into it. The line is CANNOT TELL.
# - Nothing is written through to the disk. After a power cut soon behind the swap, the old file can be back, and on
#   some file systems settings.json can be empty.
# - If the process is killed outright, a copy of the settings, .settings-*, can stay in the settings folder unnamed.
# - If mv fails and leaves no whole settings.json behind, the new file is not taken away, since nothing else is left of
#   the settings then. The line names it and says how to take it back; in it the answer stands already.
# - If the line cannot be printed, the answer can be saved all the same. The exit code is then 1; on macOS it is 0 if
#   the reader of a pipe is gone.
# - "The same file" means: number, rights, owner, size, the time as ls shows it, and every byte.
# - A file that can only be added to (chattr +a) is noticed at the swap: ASK, and then NOT SAVED.
# - The project is looked for in the current folder, in all above it (there without the settings.json of the home
#   folder) and in CLAUDE_PROJECT_DIR. Run elsewhere without that variable, the program does not see the project's
#   settings.
# - Linux: labels other than access lists (user.*, SELinux) and marks set with chattr are not kept. An ls that was built
#   without access lists does not show them: then a list is lost.
# - macOS: what cp -p does not take along of the extended attributes and flags is lost.
# - WSL: managed settings of Windows are seen only if drive C lies at "c" under /mnt. The Windows registry is not seen.
# - Tried on Linux, and in automatic tests with made-up settings on macOS with bash, zsh and dash. With the ksh of
#   macOS the tests say too little: something is made in the temporary folder and taken away again there.

exec </dev/null 2>/dev/null  # an error message of a tool can hold a name or more
out=open
(: 3>&1) || out=closed  # not >&1: some shells do nothing for that, and it seems to be open
if [ "$out" = closed ]; then exec >/dev/null; fi  # else a file that is opened later could take the place of the output
trap '' HUP INT TERM QUIT USR1  # it runs for a moment only, and is not to stop halfway
unalias -a
for name in awk busybox cd chmod cmp command cp dd df echo find id ls mktemp mv od printf pwd rm test uname '['; do
    unset -f "$name"
done
PATH=/usr/bin:/bin
LC_ALL=C
export PATH LC_ALL
umask 077
set -f
IFS=' '
unset CDPATH BLOCK_SIZE BLOCKSIZE LS_BLOCK_SIZE DF_BLOCK_SIZE TIME_STYLE QUOTING_STYLE  # they change what ls and df say

nl='
'
AWK=awk  # THE AWK
wsl=/mnt  # Windows, seen from WSL; in two parts, since a check takes such a path for that of a real computer
wsl="$wsl/c/Program Files/ClaudeCode"
mac='/Library/Application Support/ClaudeCode'
PLACES="/etc/claude-code$nl$wsl$nl$mac"  # PLACES OF AN ORGANIZATION
PROFILES='/Library/Managed Preferences'
PROFILE=com.anthropic.claudecode.plist
# By their path: the shell of BusyBox would take its own, which show no access lists and find no mount point.
ls=/bin/ls
df=/bin/df
[ -x "$ls" ] || ls=/usr/bin/ls
[ -x "$df" ] || df=/usr/bin/df
LARGEST=1000000  # bytes of settings.json; any other file may have twice that

BY_HAND='type /plugin, open Marketplaces, then jposluns, and turn auto-update on or off.'
BY_HAND="$BY_HAND If no such switch is shown there, automatic updates may be switched off or managed on this computer."
NOT_SAVED="NOT SAVED: this answer was not saved. To choose: $BY_HAND"
CANNOT_TELL="CANNOT TELL: it is not certain that the answer is saved. To see it or to choose: $BY_HAND"
SAVED='SAVED: the setting for automatic updates of all plugins from jposluns/plugins is now'

# ---- the reader

# It reads the lines of od and, behind them, the line "end", which comes only if od could read the whole file. Then it
# prints one line: "no" if the file is not understood, else
#     BYTES EMPTY RECORD PROJECT OWN ANSWER SPOT FROM GAP SPACE
# EMPTY: the whole value is {}. RECORD: good as known_marketplaces.json. PROJECT: good as a project's settings.
# OWN: yes if it is good as the own settings and the answer can be added; saved if the same holds with the answer behind
# the source and nothing else. ANSWER: true, false, other or none, as it stands in the entry.
# SPOT: so many bytes stand before the addition. FROM and GAP: behind how many bytes the white space before "source"
# starts, and how many bytes it has. SPACE: 1 if a space belongs behind the new colon.
# A key is kept as the numbers of its bytes, each with a space before it, so no sign can be mistaken. Of a long one,
# each 100 bytes get a short name, together with what stands before them: equal names, equal bytes.
READER='
function code(text,   i, out) {
    for (i = 1; i <= length(text); i++) out = out " " (45 + index(signs, substr(text, i, 1)))
    return out
}
BEGIN {
    signs = "./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz"
    # which part of the file a key leads to: the part it stands in, and the key
    leads["top" code("extraKnownMarketplaces")] = "lists"
    leads["top" code("env")] = "env"
    leads["top" code("jposluns")] = "record"
    leads["lists" code("jposluns")] = "entry"
    leads["entry" code("source")] = "source"
    leads["entry" code("autoUpdate")] = "answer"
    leads["record" code("autoUpdate")] = "recorded"
    leads["source" code("source")] = "kind"
    leads["source" code("repo")] = "repo"
    leads["source" code("url")] = "url"
    leads["env" code("DISABLE_UPDATES")] = "switch"
    leads["env" code("DISABLE_AUTOUPDATER")] = "switch"
    leads["env" code("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC")] = "switch"
    GITHUB = code("github"); REPO = code("jposluns/plugins")
    GIT = code("git"); URL = code("https://github.com/jposluns/plugins.git")
    tail[116] = code("rue"); tail[102] = code("alse"); tail[110] = code("ull")
    named[116] = "true"; named[102] = "false"; named[110] = "null"
    whole[2] = whole[3] = whole[5] = whole[8] = 1  # the parts of a number in which it can end
    VALUE = 1; FIRST = 2; KEY = 3; FIRSTKEY = 4; COLON = 5; AFTER = 6; DONE = 7
    ESCAPE = 8; HEX = 9; NUMBER = 10; WORD = 11; TEXT = 12
    start()
}
function start() {
    n = bad = depth = objects = more = switched = spot = from = gap = space = 0
    state = VALUE
    part = "top"
    answer = "none"
    split("", seen); split("", type); split("", value); split("", keys); split("", short)
}

$1 == "end" { finish(); start(); next }
n > most { exit }
bad { next }
{
    for (i = 1; i <= NF; i++) {
        c = $i + 0
        n++
        if (state == TEXT) {
            if (more) {  # inside a sign of several bytes
                if (c < low || c > high) { bad = 1; next }
                more--; low = 128; high = 191
            } else if (c == 34) {
                endtext()
                if (bad) next
                continue
            } else if (c == 92) {
                if (iskey) { bad = 1; next }
                keep = 0; text = "?"; state = ESCAPE
                continue
            } else if (c < 32) {
                bad = 1; next
            } else if (c > 127) {
                several(c)
                if (bad) next
            }
            if (keep) {
                text = text " " c
                if (++held == 100) {
                    if (!(text in short)) short[text] = "#" (++shorts)
                    text = short[text]; held = 0
                }
            }
            continue
        }
        if (state > DONE) {
            if (state == NUMBER) {
                if (step = digit(place, c)) {
                    place = step
                    if (c >= 48 && c <= 57 && ++figures > 4300) { bad = 1; next }
                    continue
                }
                if (!(place in whole)) { bad = 1; next }
                ended()  # and c is what stands behind the number
            } else if (state == WORD) {
                text = text " " c
                if (text == want) ended()
                else if (index(want, text) != 1) { bad = 1; next }
                continue
            } else if (state == ESCAPE) {
                if (c == 117) { state = HEX; hex = 4 }
                else if (c == 34 || c == 92 || c == 47 || c == 98 || c == 102 || c == 110 || c == 114 || c == 116)
                    state = TEXT
                else { bad = 1; next }
                continue
            } else {
                if (!(c >= 48 && c <= 57 || c >= 65 && c <= 70 || c >= 97 && c <= 102)) { bad = 1; next }
                if (--hex == 0) state = TEXT
                continue
            }
        }
        if (c == 32 || c == 10 || c == 13 || c == 9) continue
        if (state == AFTER) {
            if (c == 44) { state = isobject[depth] ? KEY : VALUE; part = "" }
            else if (c == (isobject[depth] ? 125 : 93)) leave()
            else bad = 1
        } else if (state == COLON) {
            if (c == 58) { state = VALUE; colon = n }
            else bad = 1
        } else if (state == KEY || state == FIRSTKEY) {
            if (c == 34) { state = TEXT; iskey = keep = 1; text = ""; held = 0; begin = n }
            else if (c == 125 && state == FIRSTKEY) leave()
            else bad = 1
        } else if (c == 93 && state == FIRST) leave()
        else if (state == VALUE || state == FIRST) value_starts(c)
        else bad = 1
        if (bad) next
    }
}

function several(c) {  # the first byte of a sign of several bytes: how many follow, and the bounds of the next one
    low = 128; high = 191
    if (c >= 194 && c <= 223) more = 1
    else if (c >= 224 && c <= 239) { more = 2; if (c == 224) low = 160; if (c == 237) high = 159 }
    else if (c >= 240 && c <= 244) { more = 3; if (c == 240) low = 144; if (c == 244) high = 143 }
    else bad = 1
}
# 1 behind the minus, 2 a zero in front, 3 digits, 4 the point, 5 digits behind it, 6 the e, 7 its sign, 8 its digits
function digit(place, c) {
    if (c >= 48 && c <= 57) {
        if (place == 1) return c == 48 ? 2 : 3
        if (place == 2) return 0
        if (place == 3) return 3
        return place <= 5 ? 5 : 8
    }
    if (c == 46 && (place == 2 || place == 3)) return 4
    if ((c == 101 || c == 69) && (place == 2 || place == 3 || place == 5)) return 6
    if ((c == 43 || c == 45) && place == 6) return 7
    return 0
}
function value_starts(c,   kind) {
    begin = n
    if (c == 123 || c == 91) {
        kind = c == 123 ? "object" : "list"
        if (++depth > 200) { bad = 1; return }
        isobject[depth] = c == 123
        inside[depth] = part
        if (part == "entry") from = n
        id[depth] = ++objects
        state = c == 123 ? FIRSTKEY : FIRST
    } else if (c == 34) {
        kind = "text"; state = TEXT; iskey = held = 0; text = ""
        keep = part == "kind" || part == "repo" || part == "url"
    } else if (c == 45 || c >= 48 && c <= 57) {
        kind = "number"; state = NUMBER; place = c == 45 ? 1 : c == 48 ? 2 : 3
        figures = c != 45
    } else if (c in tail) {
        kind = named[c]; state = WORD; want = tail[c]; text = ""
    } else { bad = 1; return }
    if (part != "") {
        type[part] = kind
        if (part == "source") space = n > colon + 1
        if (part == "answer") answer = kind == "true" || kind == "false" ? kind : "other"
        if (part == "switch" && kind != "text" && kind != "null") switched = 1
    }
    if (c == 91) part = ""
}
function endtext(   where) {
    if (!iskey) {
        if (part != "") value[part] = text
        if (part == "switch" && n > begin + 1) switched = 1  # not the empty text
        ended()
        return
    }
    if ((id[depth] text) in seen) { bad = 1; return }
    seen[id[depth] text] = 1
    where = inside[depth]
    if (where != "") keys[where]++
    part = where != "" && ((where text) in leads) ? leads[where text] : ""
    if (where == "entry" && keys[where] == 1) first = part
    if (part == "source") gap = begin - 1 - from
    state = COLON
}
function leave() {
    if (inside[depth] == "source") spot = n
    depth--
    ended()
}
function ended() { state = depth ? AFTER : DONE }
function fits(part) { return !(part in type) || type[part] == "object" }  # it is not there, or it is an object
function yes(is) { return is ? "yes" : "no" }
function finish(   top, calm, own) {
    if (state == NUMBER && (place in whole)) ended()
    if (bad || state != DONE || n > most) { print "no"; return }
    top = type["top"] == "object"
    calm = top && fits("lists") && fits("env") && !switched
    own = calm && ("entry" in type) && type["entry"] == "object"
    own = own && ("source" in type) && type["source"] == "object" && keys["source"] == 2
    own = own && ("kind" in value) && ((value["kind"] == GITHUB && ("repo" in value) && value["repo"] == REPO) || \
                                       (value["kind"] == GIT && ("url" in value) && value["url"] == URL))
    own = !own ? "no" : keys["entry"] == 1 ? "yes" : \
        keys["entry"] == 2 && (answer == "true" || answer == "false") && first == "source" ? "saved" : "no"
    if (own == "no") spot = from = gap = space = 0
    print n, yes(top && !("top" in keys)), yes(top && fits("record") && !("recorded" in type)), \
        yes(calm && !("entry" in type)), own, answer, spot, from, gap, space
}
'

# Takes the first word of $rest away and gives it as $word.
take() {
    while :; do
        case "$rest" in
            ' '*) rest=${rest# } ;;
            *) break ;;
        esac
    done
    word=${rest%% *}
    rest=${rest#"$word"}
}

# ask FILE MOST: has the reader read an ordinary file with at most so many bytes, and sets what it says.
ask() {
    [ -f "$1" ] || return 1
    rest=$( { od -An -v -tu1 < "$1" && printf 'end\n'; } | $AWK -v most="$2" "$READER")
    case "$rest" in
        [1-9]*) ;;
        *) return 1 ;;
    esac
    take; bytes=$word
    take; empty=$word
    take; record=$word
    take; harmless=$word
    take; own=$word
    take; answer=$word
    take; spot=$word
    take; from=$word
    take; gap=$word
    take; space=$word
}

# ---- looking at files and folders

# A check does not hold, or its answer is not known. Only for functions that run inside $(...) or (...).
refuse() {
    exit 1
}

# there PATH: true or false; any trouble other than "not there" is a doubt, and so is a folder that links to nothing.
there() {
    if [ -e "$1" ] || [ -L "$1" ]; then return 0; fi
    if [ -L "${1%/*}" ] && ! [ -e "${1%/*}" ]; then refuse; fi
    if [ "$tools" = all ]; then
        case "$("$ls" -d "$1" 2>&1)" in
            *': No such file or directory' | *': Not a directory') return 1 ;;
        esac
        refuse
    fi
    up=$1
    while up=${up%/*}; [ -n "$up" ] && ! [ -e "$up" ]; do
        if [ -L "$up" ]; then refuse; fi
    done
    if [ -d "${up:-/}" ] && ! [ -x "${up:-/}" ]; then refuse; fi
    return 1
}

# real FOLDER: its path without links, a line end and an x, so that no line end of the name is lost.
real() {
    [ -n "$1" ] && cd -P "$1" >/dev/null && pwd -P && echo x
}

# without_x TEXT: what real gave, as $path; the topmost folder is the empty text.
without_x() {
    path=${1%x}
    path=${path%"$nl"}
    if [ "$path" = / ]; then path=; fi
}

same_folder() {
    one=$(real "$1") && two=$(real "$2") && [ "$one" = "$two" ]
}

# facts_of FILE: what ls says of a file in the settings folder. Not true if it is no ordinary file, cannot be read and
# written by its owner, or has an access list or rights that are not known here.
facts_of() {
    facts=$("$ls" -ldin "$1") || return 1
    rest=$facts
    take; number=$word
    take; rights=$word
    take; links=$word
    take; owner=$word
    take; group=$word
    take; size=$word
    case "$rights" in
        *@)  # macOS: there are extended attributes, and an access list would not show here, but in lines of its own
            lines=$("$ls" -lde "$1") || return 1
            case "$lines" in
                *"$nl"*) return 1 ;;
            esac
            rights=${rights%@}
            ;;
        *.) rights=${rights%.} ;;  # a label of SELinux
    esac
    case "$rights" in
        -rw[-x][-r][-w][-x][-r][-w][-x]) ;;
        *) return 1 ;;
    esac
}

# mount_of PATH: where the file system is mounted in which it lies.
mount_of() {
    mounted=$("$df" -P "$1") && printf '%s\n' "${mounted##*% }"
}

# ---- the checks

no_switch() {
    if [ -n "${DISABLE_UPDATES-}${DISABLE_AUTOUPDATER-}${CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC-}" ]; then refuse; fi
}

# No sign that an organization manages Claude Code. If a tool is missing for it, it is a doubt.
organization() {
    case "$tools:$system" in
        *:Linux | *:Darwin | some:) ;;
        *) refuse ;;  # the places are not known here, for example with Git Bash or Cygwin
    esac
    left=$PLACES$nl
    while [ -n "$left" ]; do
        folder=${left%%"$nl"*}
        left=${left#*"$nl"}
        for name in managed-settings.json managed-settings.d managed-mcp.json; do
            if there "$folder/$name"; then refuse; fi
        done
    done
    if there "$config/remote-settings.json"; then  # what an organization's server sent, kept by Claude Code
        ask "$config/remote-settings.json" "$((2 * LARGEST))" && [ "$empty" = yes ] || refuse
    fi
    if [ "$system" != Linux ] && there "$PROFILES"; then
        found=$(find "$PROFILES/" -name "$PROFILE") && [ -z "$found" ] || refuse
    fi
}

# project FOLDER HOW: no project may name the list or switch updates off. HOW is "above" for a folder above the current
# one. In the home folder, settings.json is the person's own file and not a project's.
project() {
    there "$1/.claude" || return 0  # then none of the two files is there
    for name in settings.json settings.local.json; do
        if ! there "$1/.claude/$name"; then continue; fi
        if [ "$name" = settings.json ]; then
            (real "$home" >/dev/null) || refuse  # the home folder is not known
            if same_folder "${1:-/}" "$home"; then
                if [ "$2" = above ] || same_folder "$1/.claude" "$config"; then continue; fi
            fi
        fi
        ask "$1/.claude/$name" "$((2 * LARGEST))" && [ "$harmless" = yes ] || refuse
    done
}

projects() {
    place=$here
    how=here
    while :; do
        project "$place" "$how"
        [ -n "$place" ] || break
        place=${place%/*}
        how=above
    done
    if [ -n "$project" ]; then
        if [ -e "$project" ] && ! [ -d "$project" ]; then return; fi  # a file: there are no settings in it
        place=$(real "$project") || refuse
        without_x "$place"
        project "$path" named
    fi
}

own_settings() {
    facts_of ./settings.json || refuse
    user=$(id -u) && [ "$owner" = "$user" ] && [ "$links" = 1 ] || refuse
    if [ "$user" != 0 ]; then
        case " $(id -G) " in
            *" $group "*) ;;
            *) refuse ;;  # the new file could perhaps not be given this group
        esac
    fi
    [ -w ./settings.json ] && [ -w . ] && [ -x . ] || refuse
    one=$(mount_of .) && two=$(mount_of ./settings.json) && [ "$one" = "$two" ] || refuse
    ask ./settings.json "$LARGEST" && [ "$own" = yes ] && [ "$bytes" = "$size" ] || refuse
}

# All checks; the current folder is CONFIG. Prints where the addition goes, and what ls says of the file.
look() {
    if [ -L "$config" ] || ! same_folder "$config" .; then refuse; fi
    if [ -n "$named" ] && ! same_folder "$named" .; then refuse; fi
    organization
    no_switch
    if there ./plugins/known_marketplaces.json; then  # Claude Code's own record: a choice can stand only there
        ask ./plugins/known_marketplaces.json "$((2 * LARGEST))" && [ "$record" = yes ] || refuse
    fi
    projects
    own_settings
    printf '%s\n' "$spot $from $gap $space $facts"
}

# A tool is missing: is that all, as far as the shell alone can see?
only_a_tool() {
    if [ -L "$config" ]; then refuse; fi
    if [ -n "$named" ] && ! same_folder "$named" "$config"; then refuse; fi
    no_switch
    organization
}

# absolute PATH: a path that starts in the folder in which the program was started, as $path; an empty one stays empty.
absolute() {
    case "$1" in
        '' | /*) path=$1 ;;
        *) path=$here/$1 ;;
    esac
}

# Finds CONFIG from the place of this program, enters it, and looks which tools there are.
prepare() {
    path=$(real .) || return 1
    without_x "$path"
    here=$path
    absolute "${CLAUDE_CONFIG_DIR-}"; named=$path
    absolute "${CLAUDE_PROJECT_DIR-}"; project=$path
    home=
    if [ -n "${HOME+set}" ]; then absolute "${HOME:-/}"; home=$path; fi
    case "$1" in
        */*) ;;
        *) [ -f "./$1" ] || return 1 ;;  # the shell has found it somewhere else
    esac
    absolute "$1"
    left=$path/
    path=
    while [ -n "$left" ]; do  # as the model does it: without empty parts, "." and "..", and links stay
        part=${left%%/*}
        left=${left#*/}
        case "$part" in
            '' | .) ;;
            ..) path=${path%/*} ;;
            *) path=$path/$part ;;
        esac
    done
    case "$path" in
        */plugins/cache/jposluns/*) ;;
        *) return 1 ;;
    esac
    config=${path%%/plugins/cache/jposluns/*}
    case "/${path#*/plugins/cache/jposluns/}" in
        */plugins/cache/jposluns/*) return 1 ;;  # twice
    esac
    [ -n "$config" ] && ! [ -L "$config" ] && cd -P "$config" >/dev/null || return 1
    tools=all
    for name in chmod cmp cp dd find id mktemp mv od printf rm uname "${AWK%% *}" "$ls" "$df"; do
        command -v "$name" >/dev/null || tools=some
    done
    system=$(uname -s)
    if [ "$system" = Linux ]; then
        case "$("$ls" --help 2>&1)" in
            *BusyBox* | *[Tt]oybox*) tools=some ;;
        esac
    fi
}

# ---- the change

# dd with one block of the wanted size is quick and belongs to POSIX, which head -c does not. If it reads too little,
# the comparison finds it.
first_bytes() {
    dd if="$1" bs="$2" count=1
}

bytes_behind() {
    dd if="$1" bs="$2" skip=1
}

# The old file with the addition, in which the white space comes from the old file.
with_answer() {
    first_bytes ./settings.json "$spot" && printf ',' || return 1
    if [ "$gap" != 0 ]; then
        dd if=./settings.json bs=1 skip="$from" count="$gap" || return 1
    fi
    printf '%s' "$added" && bytes_behind ./settings.json "$spot"
}

# The new file without the addition is the old file, byte for byte.
nothing_else_changed() {
    { first_bytes "$new" "$spot" && bytes_behind "$new" "$((spot + longer))"; } | cmp -s - ./settings.json
}

# digit_of RWX: three of the letters of ls as a number for chmod.
digit_of() {
    digit=0
    case "$1" in r??) digit=4 ;; esac
    case "$1" in ?w?) digit=$((digit + 2)) ;; esac
    case "$1" in ??x) digit=$((digit + 1)) ;; esac
}

# Fills the new file, gives it the rights of the old one, and looks at everything again.
ready() {
    cp -p ./settings.json "$new" && chmod 600 "$new" && with_answer > "$new" || return 1  # cp: for group and labels
    facts_of ./settings.json || return 1
    want="$rights $links $owner $group"
    longer=$((1 + gap + ${#added}))
    size_then=$((size + longer))
    others=${rights#???????}
    rights=${rights%"$others"}
    digit_of "${rights#????}"; mode=$digit
    rights=${rights%???}
    digit_of "${rights#?}"; mode=$digit$mode
    digit_of "$others"; mode=$mode$digit
    chmod "$mode" "$new" && facts_of "$new" || return 1
    new_number=$number
    [ "$rights $links $owner $group" = "$want" ] && [ "$size" = "$size_then" ] || return 1
    # The new file as JSON: the answer stands in the entry, behind the source, and nothing else is new there. Together
    # with the same bytes before and behind it: what the old file held, and exactly this one key.
    ask "$new" "$((2 * LARGEST))" && [ "$bytes" = "$size" ] && [ "$own" = saved ] || return 1
    [ "$answer" = "$value" ] && [ "$spot" = "$old_spot" ] && nothing_else_changed || return 1
    :  # JUST BEFORE THE LAST LOOK
    now=$(look) && [ "$now" = "$before" ] && nothing_else_changed
}

# save VALUE: sets the line to print. It names no cause.
save() {
    value=$1
    line=$NOT_SAVED
    before=$(look) || return
    rest=$before
    take; spot=$word; old_spot=$word
    take; from=$word
    take; gap=$word
    take; space=$word
    if [ "$space" = 1 ]; then added="\"autoUpdate\": $value"; else added="\"autoUpdate\":$value"; fi
    made=yes
    new=$(mktemp ./.settings-XXXXXXXXXX) || made=no  # for the owner only; not every mktemp takes an ending behind the X
    case "$new" in
        ./.settings-*[!0-9A-Za-z_]* | ./.settings-) return ;;
        ./.settings-*) ;;
        *) return ;;
    esac
    keep=no
    if [ "$made" = yes ] && ready; then
        if mv -f "$new" ./settings.json && ! [ -e "$new" ] && ! [ -L "$new" ]; then
            line=$CANNOT_TELL
            if ask ./settings.json "$((2 * LARGEST))" && [ "$answer" = "$value" ] &&
                facts_of ./settings.json && [ "$number" = "$new_number" ]; then
                if [ "$value" = true ]; then line="$SAVED on."; else line="$SAVED off."; fi
            fi
            return
        elif ! nothing_else_changed; then
            line=$CANNOT_TELL
            ask ./settings.json "$((2 * LARGEST))" || keep=yes  # the new file is all that is left of the settings
        fi
    fi
    if [ "$keep" = no ]; then rm -f "$new"; fi
    if [ -x . ] && ! [ -e "$new" ] && ! [ -L "$new" ]; then return; fi  # in a closed folder it could not be seen
    if [ "$keep" = yes ]; then
        line="$line Your settings, with this answer added, are in your Claude Code settings folder,"
        line="$line in the file ${new#./}."
        if [ -x . ] && ! [ -e ./settings.json ] && ! [ -L ./settings.json ]; then
            line="$line Rename it to settings.json."
        else  # it is there, or the folder is closed and nobody can see it
            line="$line Rename it to settings.json only if that file is damaged."
        fi
    else
        line="$line A copy of the settings, ${new#./}, was left in the settings folder. It can be deleted."
    fi
}

# ---- the call

line=SILENT
case "$#:${1-}" in
    0: | 1:check)
        if prepare "$0"; then
            if [ "$tools" = all ]; then
                if (look >/dev/null); then line=ASK; fi
            elif (only_a_tool); then
                line=MENU
            fi
        fi
        ;;
    1:yes | 1:no)
        line=$NOT_SAVED
        if prepare "$0" && [ "$tools" = all ]; then
            if [ "$1" = yes ]; then save true; else save false; fi
        fi
        ;;
esac
trap '' PIPE  # so that a closed pipe is an error here and does not end the shell
if [ -x /usr/bin/printf ]; then
    /usr/bin/printf '%s\n' "$line" || exit 1  # the printf inside some shells does not say that it could not write
else
    printf '%s\n' "$line" || echo "$line" || exit 1  # echo: a shell without printf of its own
fi
[ "$out" = open ] || exit 1
exit 0
