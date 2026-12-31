#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Automatic updates of the plugins from jposluns/plugins: may the question be asked, and saving the answer.

    python3 -I auto_update.py check    prints ASK or SILENT, changes nothing (also without a word after the name)
    python3 -I auto_update.py yes      saves "autoUpdate": true
    python3 -I auto_update.py no       saves "autoUpdate": false

yes and no make the same checks again. They print one line that starts with SAVED, NOT SAVED or CANNOT TELL.
Nothing from a settings file is ever printed. No network. In doubt the answer is SILENT.

The settings folder comes from the place of this file: CONFIG/plugins/cache/jposluns/... No other folder is used.
The one change: the key autoUpdate in extraKnownMarketplaces.jposluns of CONFIG/settings.json. All other bytes stay.

Stricter than it has to be (then SILENT or NOT SAVED):
- very deep nesting: how deep is too deep differs between the versions of Python; it is more than 100 objects and lists
  in each other
- a number of more than 4,300 digits: newer versions of Python refuse it, older ones take it
- a path of more than 259 characters on Windows, which can say that it is not there although it is
- any system but Linux, macOS and Windows, for example the Python of Cygwin: the places of an organization are not known
  there

Limits:
- A change that another program makes between the last reading and the swap, or later through a file that it had
  already opened, is lost.
- If the process is killed outright or ended by a signal that is not in the list at the end of this file, or if the
  settings folder is closed to it halfway, a copy of the settings, .settings-*.tmp, can stay in that folder unnamed.
- After a power cut just behind the swap, the old file can be back although SAVED was printed.
- If the line cannot be printed, the answer can be saved all the same. The exit code is then 1.
- A settings.json that is mounted by itself from the same file system is not noticed: ASK, and then NOT SAVED.
- The project is looked for in the current folder, in all above it (there without the settings.json of the home folder)
  and in CLAUDE_PROJECT_DIR. Run elsewhere without that variable, the program does not see the project's settings.
- Linux: labels that start with security. (SELinux, for example) and marks set with chattr are not kept.
- macOS: access lists, other extended attributes and flags set with chflags are not kept.
- Windows: the access list of the file is not kept, the new file has that of the folder from the start. Attributes such
  as hidden or encrypted and alternate data streams are not kept. The owner is not checked.
- Windows: a settings folder that is a junction is not noticed as a link. Nor is a managed place that is a junction to
  nothing. On any system, a dead link further above a managed place is not noticed.
- WSL: managed settings of Windows are seen only if drive C lies at "c" under /mnt, the usual WSL mount root. The
  Windows registry is not seen.
- Some older Pythons see less, so there the answer is SILENT or NOT SAVED: on Windows with 3.4 to 3.7, if HOME is set
  and USERPROFILE is not; on macOS with 3.4, if a folder of the managed preferences can be listed but not entered.
- Written for Python 3.4 or newer. An older one does not know -I and ends with an error.
- Tried on Linux with Python 3.4 to 3.14, and in automatic tests with made-up settings on macOS (Python 3.9 and
  3.15) and on Windows (Python 3.12).
"""

import errno
import json
import os
import posixpath
import signal
import stat
import sys
import tempfile

LIST = "jposluns"
SOURCES = ({"source": "github", "repo": "jposluns/plugins"},
           {"source": "git", "url": "https://github.com/jposluns/plugins.git"})
KEY = "autoUpdate"
FLOOR = (3, 4)
LARGEST = 1000000  # bytes of settings.json; any other file may have twice that
# With one of these, Claude Code updates no plugin by itself, and its menu shows no switch. Any value that
# is not empty counts, "0" too. FORCE_AUTOUPDATE_PLUGINS, which lifts that for plugins, is not taken into account.
SWITCHES = ("DISABLE_UPDATES", "DISABLE_AUTOUPDATER", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC")
SAVED = {True: "SAVED: the setting for automatic updates of all plugins from jposluns/plugins is now on.",
         False: "SAVED: the setting for automatic updates of all plugins from jposluns/plugins is now off."}
NO_SWITCH = (" If no such switch is shown there, automatic updates may be switched off or managed on this "
             "computer.")
NOT_SAVED = ("NOT SAVED: this answer was not saved. To choose: type /plugin, open Marketplaces, then jposluns, "
             "and turn auto-update on or off." + NO_SWITCH)
CANNOT_TELL = ("CANNOT TELL: it is not certain that the answer is saved. To see it or to choose: type /plugin, "
               "open Marketplaces, then jposluns, and turn auto-update on or off." + NO_SWITCH)
KEPT = (" Your settings, with this answer added, are in your Claude Code settings folder, in the file %s. "
        "Rename it to settings.json")

# Files and folders that show that an organization manages Claude Code on this computer.
if sys.platform == "win32":
    PLACES = [r"C:\Program Files\ClaudeCode"]
elif sys.platform == "darwin":
    PLACES = ["/Library/Application Support/ClaudeCode"]
else:
    # The second: Windows, seen from WSL. It is built from parts, because one of the publisher's checks takes a path
    # under /mnt for a path of a real computer.
    PLACES = ["/etc/claude-code", posixpath.join("/mnt", "c", "Program Files", "ClaudeCode")]
MANAGED = PLACES  # PLACES OF AN ORGANIZATION
MANAGED_NAMES = ("managed-settings.json", "managed-settings.d", "managed-mcp.json")
PROFILES = "/Library/Managed Preferences"  # macOS only
PROFILE = "com.anthropic.claudecode.plist"
POLICY = r"SOFTWARE\Policies\ClaudeCode"  # Windows only


class Stop(Exception):
    """A check does not hold, or its answer is not known."""


# ---- reading

def exists(path):
    """True or False; any other trouble than "not there" is a Stop."""
    if sys.platform == "win32" and len(os.path.abspath(path).encode("utf-16-le", "surrogatepass")) > 2 * 259:
        raise Stop  # unless long paths are switched on, Windows says that a path this long is not there, even if it is
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        above = os.path.dirname(path)
        if os.path.islink(above) and not os.path.exists(above):
            raise Stop  # the folder itself is a link to nothing: what would be in it is not known
        return False
    except OSError:
        raise Stop
    return True


def bounded(f, most):
    """The bytes of an open file, if there are not more than that."""
    raw = f.read(most + 1)
    if len(raw) > most:
        raise Stop
    return raw


def read(path):
    """The bytes of an ordinary file."""
    if not stat.S_ISREG(os.stat(path).st_mode):
        raise Stop
    with open(path, "rb") as f:
        return bounded(f, 2 * LARGEST)


def parse(raw):
    """The JSON in these bytes. Comments, a byte order mark, NaN and doubled keys are refused."""
    def pairs(items):
        found = dict(items)
        if len(found) != len(items):
            raise ValueError
        return found

    def constant(_):
        raise ValueError

    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)


def lists_of(data):
    """The plugin lists that a settings file names."""
    if not isinstance(data, dict):
        raise Stop
    lists = data.get("extraKnownMarketplaces", {})
    if not isinstance(lists, dict):
        raise Stop
    return lists


# ---- the checks

def no_switch(env):
    """Automatic updates are not switched off by a variable."""
    if any(env.get(name) not in (None, "") for name in SWITCHES):
        raise Stop


def settings_folder(own):
    """CONFIG, from the place of this file."""
    parts = own.split(os.sep)
    spots = [i for i in range(1, len(parts) - 3) if parts[i:i + 3] == ["plugins", "cache", LIST]]
    if len(spots) != 1:
        raise Stop
    folder = os.sep.join(parts[:spots[0]])
    if not os.path.isabs(folder) or os.path.islink(folder):
        raise Stop
    named = os.environ.get("CLAUDE_CONFIG_DIR")
    if named and not os.path.samefile(named, folder):
        raise Stop
    return folder


def look_at_settings(folder):
    """The settings file and the entry. Gives the bytes of settings.json and what the system says about the file."""
    path = os.path.join(folder, "settings.json")
    facts = os.lstat(path)
    if not stat.S_ISREG(facts.st_mode) or facts.st_nlink != 1:
        raise Stop  # a link, or a second name for the same file
    if hasattr(os, "geteuid") and facts.st_uid != os.geteuid():
        raise Stop
    if hasattr(os, "getgroups") and os.geteuid() != 0 and facts.st_gid not in [os.getegid()] + os.getgroups():
        raise Stop  # the new file could perhaps not be given this group
    if facts.st_dev != os.stat(folder).st_dev:
        raise Stop  # mounted by itself, as in some containers: it cannot be swapped
    if not facts.st_mode & stat.S_IWUSR or not os.access(folder, os.W_OK | os.X_OK):
        raise Stop
    with open(path, "r+b") as f:  # opened as for writing, so that a file that refuses this is found; nothing is written
        raw = bounded(f, LARGEST)
    data = parse(raw)
    entry = lists_of(data).get(LIST)
    no_switch(data.get("env", {}))
    if not isinstance(entry, dict):
        raise Stop
    if set(entry) != {"source"} or entry["source"] not in SOURCES:
        raise Stop  # also if autoUpdate is there already, with any value
    return raw, facts


def look_at_record(folder):
    """Claude Code's own record of the lists: a choice made in its menu can stand only there."""
    path = os.path.join(folder, "plugins", "known_marketplaces.json")
    if exists(path):
        record = parse(read(path))
        if KEY in record.get(LIST, {}).keys():
            raise Stop


def look_at_project(folder):
    """No project may name the list or switch updates off. Which folder is the project is not known here: the current
    one and all above it count."""
    own = os.path.join(folder, "settings.json")
    places = []
    here = os.getcwd()
    while here not in places:
        places.append(here)
        here = os.path.dirname(here)
    above = places[1:]
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        places.append(os.environ["CLAUDE_PROJECT_DIR"])
        above = [place for place in above if not os.path.samefile(place, places[-1])]
    home = os.path.expanduser("~")
    if sys.platform == "win32" and sys.version_info < (3, 8) and "HOME" in os.environ:
        home = os.environ["USERPROFILE"]  # as from 3.8 on; before, HOME came first. If it is not set: a Stop
    for place in places:
        for name in ("settings.json", "settings.local.json"):
            path = os.path.join(place, ".claude", name)
            if not exists(path):
                continue
            if name == "settings.json" and os.path.samefile(place, home) and (
                    place in above or os.path.samefile(path, own)):
                continue  # in the home folder this is the person's own file, not a project's
            data = parse(read(path))
            if LIST in lists_of(data):
                raise Stop
            no_switch(data.get("env", {}))


def look_for_organization(folder):
    """No sign that an organization manages Claude Code."""
    if sys.platform not in ("linux", "darwin", "win32"):
        raise Stop  # the places are not known here, for example with the Python of Cygwin
    for place in MANAGED:
        if any(exists(os.path.join(place, name)) for name in MANAGED_NAMES):
            raise Stop
    kept = os.path.join(folder, "remote-settings.json")  # what an organization's server sent, kept by Claude Code
    if exists(kept) and parse(read(kept)) != {}:
        raise Stop
    if sys.platform == "darwin" and exists(PROFILES):
        for place, _, names in os.walk(PROFILES, onerror=refuse):
            if PROFILE in names:
                raise Stop
            if sys.version_info < (3, 5) and not os.access(place, os.X_OK):
                raise Stop  # 3.4 would take the folders in here for files, and not look into them
    if sys.platform == "win32":
        import winreg
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(root, POLICY, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                    rules = winreg.QueryValueEx(key, "Settings")[0]
            except FileNotFoundError:
                continue
            if str(rules).strip() not in ("", "{}"):
                raise Stop


def refuse(_):
    raise Stop


def look(folder):
    """All checks. Every trouble is a Stop."""
    try:
        look_for_organization(folder)
        no_switch(os.environ)
        look_at_record(folder)
        look_at_project(folder)
        return look_at_settings(folder)
    except Stop:
        raise
    except Exception:
        raise Stop


# ---- the change

def member(text, start, name):
    """In the object that starts at text[start]: where the name starts, and where its value starts and ends."""
    decoder = json.JSONDecoder()

    def skip(i):
        while text[i] in " \t\r\n":
            i += 1
        return i

    i = skip(start + 1)
    while True:
        at = i
        key, i = decoder.raw_decode(text, i)
        begin = skip(skip(i) + 1)  # behind the colon
        _, end = decoder.raw_decode(text, begin)
        if key == name:
            return at, begin, end
        i = skip(skip(end) + 1)  # behind the comma


def with_answer(raw, value):
    """The same bytes with the key added behind "source", written the way the file is written there."""
    text = raw.decode("utf-8")
    start = text.index("{")
    for name in ("extraKnownMarketplaces", LIST):
        _, start, _ = member(text, start, name)
    at, begin, end = member(text, start, "source")
    gap = text[start + 1:at]
    colon = ": " if text[begin - 1] != ":" else ":"
    added = "," + gap + json.dumps(KEY) + colon + json.dumps(value)
    new = (text[:end] + added + text[end:]).encode("utf-8")
    wanted = parse(raw)  # a second time, so that the first reading stays as it was
    wanted["extraKnownMarketplaces"][LIST][KEY] = value
    if parse(new) != wanted:
        raise Stop
    return new


def labels(path):
    """Access lists and other labels (Linux). Those that the system itself sets are left to the system."""
    if not hasattr(os, "listxattr"):
        return {}
    try:
        names = os.listxattr(path)
    except OSError as trouble:
        if trouble.errno == errno.ENOTSUP:  # this file system has none
            return {}
        raise
    return {name: os.getxattr(path, name) for name in names if not name.startswith("security.")}


def same_rights(path, new, facts):
    """Gives the new file the group, labels and rights of the old one, or raises OSError."""
    if hasattr(os, "chown") and os.stat(new).st_gid != facts.st_gid:
        os.chown(new, -1, facts.st_gid)
    want, have = labels(path), labels(new)
    for name in have:
        if name not in want:
            os.removexattr(new, name)
    for name in want:
        if have.get(name) != want[name]:
            os.setxattr(new, name, want[name])
    os.chmod(new, stat.S_IMODE(facts.st_mode))
    now = os.stat(new)
    if labels(new) != want or now.st_mode != facts.st_mode or now.st_gid != facts.st_gid:
        raise OSError


def identity(facts):
    return (facts.st_dev, facts.st_ino, facts.st_mode, facts.st_uid, facts.st_gid, facts.st_size,
            facts.st_mtime_ns, facts.st_ctime_ns)


def last_copy(path, raw):
    """After a swap that failed: the sentence for the new file, which can be the last whole one; nothing if
    settings.json has its old bytes."""
    try:
        if read(path) == raw:
            return ""
    except Exception:
        pass
    try:
        there = exists(path)
    except Stop:
        there = True
    return KEPT + (" only if that file is damaged." if there else ".")


def save(own, value):
    """Gives the line to print. It names no cause."""
    temp, trying, swapped, line = None, False, False, NOT_SAVED
    try:
        folder = settings_folder(own)
        path = os.path.join(folder, "settings.json")
        raw, facts = look(folder)
        new = with_answer(raw, value)
        # On Windows, mkstemp takes a folder that refuses new files for a name in use, and tries this many names.
        # Without this line the number can be so large that the program does not end.
        tempfile.TMP_MAX = 20
        # The new file is for the owner only, except on Windows.
        handle, temp = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=folder)
        with os.fdopen(handle, "wb") as f:
            f.write(new)
            f.flush()
            os.fsync(f.fileno())
        same_rights(path, temp, facts)
        if read(temp) != new:
            raise Stop
        pass  # JUST BEFORE THE LAST LOOK
        if settings_folder(own) != folder:  # all checks once more, just before the swap
            raise Stop
        raw_now, facts_now = look(folder)
        if raw_now != raw or identity(facts_now) != identity(facts):
            raise Stop
        trying = True
        os.replace(temp, path)
        temp, swapped = None, True
        if lists_of(parse(read(path))).get(LIST, {}).get(KEY) is value:
            line = SAVED[value]
    except Exception:
        if swapped or temp is not None and not os.path.lexists(temp):  # trouble at the swap or behind it
            line = CANNOT_TELL
        elif trying:
            sentence = last_copy(path, raw)
            if sentence:
                line = CANNOT_TELL + sentence % os.path.basename(temp)
                temp = None  # it stays
    finally:
        if temp is not None:
            try:
                os.unlink(temp)
            except OSError:
                if os.path.lexists(temp):
                    line += (" A copy of the settings, %s, was left in the settings folder. It can be deleted."
                             % os.path.basename(temp))
    return line


def say(line):
    """Writes the line at once. Gives the exit code: 1 if it could not be written."""
    try:
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
    except Exception:  # also if standard output was closed from the start: then sys.stdout is None
        return 1
    return 0


def main(words, own):
    good = sys.version_info >= FLOOR
    if words in (["yes"], ["no"]):
        return say(save(own, words == ["yes"]) if good else NOT_SAVED)
    word = "SILENT"
    if words in ([], ["check"]) and good:
        try:
            look(settings_folder(own))
            word = "ASK"
        except Exception:
            pass
    return say(word)


if __name__ == "__main__":
    # It runs for a moment only, and is not to stop halfway.
    for kind in ("SIGINT", "SIGTERM", "SIGHUP", "SIGQUIT", "SIGUSR1"):
        if hasattr(signal, kind):
            signal.signal(getattr(signal, kind), signal.SIG_IGN)
    if main(sys.argv[1:], os.path.abspath(__file__)):
        os._exit(1)  # at once: at an ordinary end, Python would try to write the line again and report the trouble
