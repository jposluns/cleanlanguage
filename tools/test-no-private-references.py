#!/usr/bin/env python3
"""Fail when a tracked file holds a reference to the private records of the work.

The backlog, the decision log and the detailed records of the work are private, and this
repository is public. tools/release-notes-text.py records the refused set, a closed list of the
forms in which a private id is written, and its PRIVATE_REFERENCE pattern reads them, 1
alternative per form. This test loads that pattern from the checker, so the 2 always read the
same set, and applies it to the stored content of every tracked file at the repository root and
to the name of every tracked path: each entry that git ls-files --stage lists, at every stage
of the index, read as the blob that the index names for it, through 1 call of git cat-file
--batch with replace objects off, never the working copy. So a file that is not tracked is not
read, and an edit that is not staged is not read either. The stored target of a tracked symbolic
link is read as its content. A submodule has no blob and is not read.

A line is the bytes between 2 line feeds, decoded as UTF-8 with each byte that is not valid UTF-8
kept apart, so a form in a file that is not text is read too. The test reads each line, and each
pair of adjacent lines joined at the line break, so a form split across a line break is read:
the joined text is the first line without the spaces, tabs and carriage return at its end, then
1 space, or nothing when that line ends in a hyphen, then the second line without the spaces and
tabs at its start and without 1 run of a comment marker (#, *, > or ;, or 2 or more slashes or
hyphens) and the spaces and tabs after it. Only a form that starts on the first line and ends
on the second is read there, so a form inside 1 line is reported once.

A failure names the path, the line number, or the 2 line numbers of a form split across a line
break, and the number of each form of the refused set that the line holds, and never the text it
matched, so the report itself carries no private id. A path whose name holds a form is named in
every failure for it only as path sha256 and the first 16 hexadecimal digits of the sha256 of
its name, as tools/test-no-worker-identifiers.py names a path whose name holds a hit, so the
report never copies that name either. An entry at a stage other than 0 of the index, in a merge
that is not resolved, is named with its stage.

The test reports no form that a path EXEMPT names holds; it reads the stored blob of each such
path only to fail on an exemption that is no longer needed. Each exemption is 1 exact path,
never a folder, and states its reason. An exemption is limited to files that hold a form today
and that are 1 of these: a copy kept byte-identical to the file it comes from, whose hash a
check, a published checksum or the pin record .aiqt/pin.toml holds (only the vendored hook
script is exempt through the pin record, and no check compares the hash that the pin record
holds for it); a file of the committed squash history under
.github/squash/, which holds the text of a merged change as it was made; or a binary image whose
compressed data holds a run of bytes that spells a form. So a squash message added from now on
is read. An exempt path keeps the forms it holds, and this test does not show that it holds no
other. An exemption that covers no tracked path, that names a folder, or that covers a file
whose stored content and name hold no form is a failure, so the list holds no stale or unneeded
entry. Such a failure names the entry as any other failure names a path, so an entry whose name
holds a form is named only as path sha256 and the digest of its name.

EXEMPT_LINES is narrower: for 1 exact path it names the lines that may hold a form, each with the
exact words of the line, and states the reason. A named line is not reported only while its text
is those words, each character of it, so the same line with another word of the refused set,
with a further form or with any other change is read as any line is, and so is every other line
of that file. The words are stored with the mask character that the cases use, so that this
file holds no form; a line that holds that character itself cannot be named. It is for a file
that is kept byte for byte, held to its hash by a check, and whose line holds a form as a word
of its own code. A named path that is not tracked, and a named line whose text is not the
recorded words or holds no form, are each a failure, so that an entry does not outlive its
line.

It fails closed: a git ls-files or a git cat-file that fails or cannot be started, a reply of git
that the test cannot read, a listing with no entry that the test reads, a checker that does not
load or holds no PRIVATE_REFERENCE pattern, and a blob that cannot be read are each a failure.
The cases below plant each form in a temporary repository and check the report, the exemptions,
an untracked file, an edit that is not staged, a form split across a line break, a form in a
path name, an unresolved merge, a submodule entry, a blob that a replace ref points at another
blob and a git that cannot be started; the forms that the cases need
are stored with a mask character that is removed at run time, so this file holds no form.

The residual: a form outside the refused set passes, as the docstring of
tools/release-notes-text.py records. That includes, in the tracked files this test reads, a
record word and its number parted by a character other than a space or a hyphen, such as a
no-break space, a non-breaking hyphen, an underscore, a colon or a number sign; a capital D
parted from its number, in a line or in the joined text of 2 lines, by anything other than 1
hyphen, such as a space, an underscore, a colon, a number sign, a full stop, a non-breaking
hyphen, an en dash, 2 or more hyphens, or a hyphen beside a space; a number written in digits
other than ASCII digits, such as full-width digits; the word done in any case other than all
capitals, such as Done, with a number after it; a form split across more than 1 line break,
or across a line break after a comment marker that the list above does not name; and a form
inside the compressed data of a file, such as a member of a zip archive. The 4 tracked zips of
releases 1.0.19 and 1.0.20, a skill zip and a plugin zip of each under site/downloads/, are
exempt: in each, every run of bytes that spells a form lies in the compressed data of a member
that its reason in EXEMPT names. No stored text of the 2 zips of 1.0.19 or of the skill zip of
1.0.20 holds a form. In the plugin zip of 1.0.20 the stored text of 1 member,
cleanlanguage/updates/auto_update.sh, holds a form in 4 lines, the lines that EXEMPT_LINES names
for the same file in this tree, and no other stored text holds one.

Exit 0 when the repository holds no form outside the exempt paths and every case passes;
1 otherwise, with 1 line for each failure.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "release-notes-text.py"
GIT = "git"
# The mode of a submodule in git ls-files --stage, whose object is a commit, not a blob.
UNREAD_MODES = ("160000",)
# The stages of an entry in git ls-files --stage: 0 when resolved, 1 to 3 in a merge that is not.
STAGES = (b"0", b"1", b"2", b"3")
# The number of hexadecimal digits of the sha256 that names a path whose name holds a form.
DIGEST_DIGITS = 16

# The reason of each exemption of a file that the site template package pins.
BASELINE_PIN = "a copied file of the site template package, held to its hash in .baseline/pin.toml by" \
               " tools/check-baseline-pin.py"
BASELINE_SUMS = "a copied document of the site template package, held to the package's SHA256SUMS by" \
                " tools/check-baseline-pin.py"
SQUASH = "a committed squash message of a merged change, the text of that change as it was made"
IMAGE = "a binary image whose compressed data holds a run of bytes that spells a form"

# Each exempt path, 1 exact path that holds a form today, and its reason.
EXEMPT = {
    "plugin/aiqt-guardrails-hooks/hooks/scripts/aiqt_hooks.py": "the vendored hook script, byte-identical to"
                                                                " guardrails commit 9d249b47, its size and"
                                                                " sha256 recorded in .aiqt/pin.toml; no check"
                                                                " in this repository compares them",
    "tools/vendor/html5lib/serializer.py": "a file of the vendored html5lib wheel, kept verbatim and held to its"
                                           " hash in tools/vendor/SHA256SUMS by tools/build-site.py",
    ".baseline/README.md": BASELINE_SUMS,
    ".baseline/SPECIFICATION.md": BASELINE_SUMS,
    ".baseline/build_card.js": BASELINE_PIN,
    ".baseline/card-fonts/Inter-Bold.otf": BASELINE_PIN,
    ".baseline/card-fonts/Inter-ExtraBold.otf": BASELINE_PIN,
    ".baseline/card-fonts/Inter-Regular.otf": BASELINE_PIN,
    "site/assets/baseline/NOTICE.md": BASELINE_PIN,
    "site/assets/baseline/fonts/dancing-script-wght-normal.ttf": BASELINE_PIN,
    "site/assets/baseline/fonts/jetbrains-mono-latin-wght-italic.woff2": BASELINE_PIN,
    "site/assets/baseline/fonts/jetbrains-mono-latin-wght-normal.woff2": BASELINE_PIN,
    "site/assets/baseline/fonts/newsreader-latin-wght-italic.woff2": BASELINE_PIN,
    "site/assets/baseline/fonts/newsreader-latin-wght-normal.woff2": BASELINE_PIN,
    "site/assets/baseline/fonts/public-sans-latin-wght-italic.woff2": BASELINE_PIN,
    "site/assets/baseline/fonts/public-sans-latin-wght-normal.woff2": BASELINE_PIN,
    "site/assets/baseline/logos/vendorreplies.png": BASELINE_PIN,
    "site/downloads/cleanlanguage-1.0.19.zip": "the skill zip of the published release 1.0.19, whose"
                                               " sha256 the .sha256 file beside it holds and the release"
                                               " publishes; the runs of bytes that spell a form lie in"
                                               " the compressed data of its members"
                                               " cleanlanguage/assets/CL_icon.png and"
                                               " cleanlanguage/references/context-modes.md, not in any"
                                               " readable text, so no stored text of the zip holds a form",
    "site/downloads/cleanlanguage-plugin-1.0.19.zip": "the plugin zip of the published release 1.0.19, whose"
                                                      " sha256 the .sha256 file beside it holds and the release"
                                                      " publishes; the runs of bytes that spell a form lie in"
                                                      " the compressed data of its members"
                                                      " cleanlanguage/assets/CL_icon.png and"
                                                      " cleanlanguage/skills/cleanlanguage/references/context-modes.md,"
                                                      " not in any readable text, so no stored text of the zip holds a form",
    "site/downloads/cleanlanguage-1.0.20.zip": "the skill zip of release 1.0.20, whose sha256 the .sha256"
                                               " file beside it holds; the runs of bytes that spell a form"
                                               " lie in the compressed data of its members"
                                               " cleanlanguage/NOTICE.md, cleanlanguage/assets/CL_icon.png"
                                               " and cleanlanguage/references/context-modes.md, not in any"
                                               " readable text, so no stored text of the zip holds a form",
    "site/downloads/cleanlanguage-plugin-1.0.20.zip": "the plugin zip of release 1.0.20, whose sha256 the .sha256"
                                                      " file beside it holds; the runs of bytes that spell a form"
                                                      " lie in the compressed data of its members"
                                                      " cleanlanguage/NOTICE.md, cleanlanguage/assets/CL_icon.png,"
                                                      " cleanlanguage/skills/cleanlanguage-8k/SKILL.md,"
                                                      " cleanlanguage/skills/cleanlanguage/references/context-modes.md,"
                                                      " cleanlanguage/updates/auto_update.ps1 and"
                                                      " cleanlanguage/updates/auto_update.sh; the stored text of"
                                                      " that last member, the same bytes as the file in this tree,"
                                                      " holds a form in the 4 lines that EXEMPT_LINES names and"
                                                      " explains, and no other stored text of the zip holds a form",
    ".github/squash/277.txt": SQUASH,
    ".github/squash/279.txt": SQUASH,
    ".github/squash/282.txt": SQUASH,
    ".github/squash/283.txt": SQUASH,
    ".github/squash/284.txt": SQUASH,
    ".github/squash/285.txt": SQUASH,
    ".github/squash/286.txt": SQUASH,
    ".github/squash/290.txt": SQUASH,
    ".github/squash/301.txt": SQUASH,
    ".github/squash/302.txt": SQUASH,
    ".github/squash/303.txt": SQUASH,
    ".github/squash/305.txt": SQUASH,
    ".github/squash/321.txt": SQUASH,
    ".github/squash/330.txt": SQUASH,
    ".github/squash/331.txt": SQUASH,
    ".github/squash/336.txt": SQUASH,
    ".github/squash/338.txt": SQUASH,
    "cleanlanguage/assets/CL_icon.png": IMAGE,
    "scripts/card/card-safe.png": IMAGE,
    "scripts/card/compare.png": IMAGE,
    "scripts/card/platforms.png": IMAGE,
    "scripts/card/sizes.png": IMAGE,
    "site/favicon.ico": "a binary icon whose image data holds a run of bytes that spells a form",
    "site/images/cleanlanguage-card-2027-01-02.png": IMAGE,
    "site/images/cleanlanguage-card.png": IMAGE,
    "site/images/icons/auditthis-medal-row.png": IMAGE,
    "site/images/icons/cleanlanguage-medal-row.png": IMAGE,
    "site/images/icons/cleanlanguage-medal-touch.png": IMAGE,
    "site/images/icons/cleanlanguage-medal.webp": IMAGE,
    "site/images/icons/grclibrary-medal-row.png": IMAGE,
    "site/images/icons/opfiles-medal-row.png": IMAGE,
    "site/images/icons/secureconfig-medal-row.png": IMAGE,
}

# Each exempt line: 1 exact path, its reason, and for each named line the exact words of the line,
# without the line feed that ends it and with the mask character that unmask removes. The line is
# named as a failure names it. Every other line of the file is read, and so is a named line whose
# text is not those words.
EXEMPT_LINES = {
    "cleanlanguage/updates/auto_update.sh": (
        "a program of the plugin's option on automatic updates, kept byte for byte and held to its sha256 in"
        " tools/plugin-updates.sha256 by tools/check-plugin-updates.py; in each of these 4 lines the word is the"
        " name of a state of the program's reader of JSON, the state in which a whole value has been read, and"
        " no reference to a private list",
        {"130": "    VALUE = 1; FIRST = 2; KEY = 3; FIRSTKEY = 4; COLON = 5; AFTER = 6; D_ONE = 7",
         "176": "        if (state > D_ONE) {",
         "289": "function ended() { state = depth ? AFTER : D_ONE }",
         "294": '    if (bad || state != D_ONE || n > most) { print "no"; return }'}),
}

REFERENCE = "a reference to the private records of the work"
# The start of a line after a line break that the joined read drops: spaces and tabs, and 1 run of
# a comment marker with the spaces and tabs after it.
LEAD = re.compile(r"[ \t]*(?:(?:#+|//+|\*+|>+|;+|--+)[ \t]*)?")


def load_pattern(checker=CHECKER):
    """The PRIVATE_REFERENCE pattern of the checker text at checker, loaded in this process."""
    namespace = {"__name__": "release_notes_text", "__file__": str(checker)}
    exec(compile(Path(checker).read_bytes(), str(checker), "exec"), namespace)
    pattern = namespace.get("PRIVATE_REFERENCE")
    if pattern is None or not hasattr(pattern, "finditer"):
        raise ValueError("no PRIVATE_REFERENCE pattern")
    return pattern


def alternatives(source):
    """The top-level alternatives of the regular expression source, in order.

    A bar splits only outside every group and character class and when no backslash escapes it.
    """
    parts, depth, start, index, in_class = [], 0, 0, 0, False
    while index < len(source):
        char = source[index]
        if char == "\\":
            index += 2
            continue
        if in_class:
            in_class = char != "]"
        elif char == "[":
            in_class = True
            if source[index + 1:index + 2] == "^":
                index += 1
            if source[index + 1:index + 2] == "]":
                index += 1
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "|" and depth == 0:
            parts.append(source[start:index])
            start = index + 1
        index += 1
    parts.append(source[start:])
    return parts


def form_patterns(pattern):
    """1 compiled pattern for each alternative of pattern, so that form k is alternative k."""
    return [re.compile(part, pattern.flags) for part in alternatives(pattern.pattern)]


def forms_in(text, forms):
    """The numbers, from 1, of the forms that text holds."""
    return [number for number, form in enumerate(forms, start=1) if form.search(text)]


def forms_across(first, second, forms):
    """The numbers, from 1, of the forms that start on the line first and end on the line second.

    The 2 lines are joined at the line break as the module docstring says, and only a match that
    holds text of both lines counts, so a form inside 1 of them is not counted here.
    """
    left = first.rstrip(" \t\r")
    right = second[LEAD.match(second).end():]
    if not left or not right:
        return []
    joint = "" if left.endswith("-") else " "
    joined, cut = left + joint + right, len(left)
    return [number for number, form in enumerate(forms, start=1)
            if any(match.start() < cut and match.end() > cut + len(joint) for match in form.finditer(joined))]


def forms_by_line(data, forms):
    """(line label, form numbers) for each line, or pair of lines, of the bytes data that holds a form.

    The label is the line number, or the 2 line numbers joined by a hyphen for a form split across
    a line break.
    """
    lines = data.split(b"\n")
    texts = [line.decode("utf-8", "surrogateescape") for line in lines]
    found = []
    for index, text in enumerate(texts):
        numbers = forms_in(text, forms)
        if numbers:
            found.append((str(index + 1), numbers))
        if index + 1 < len(texts):
            numbers = forms_across(text, texts[index + 1], forms)
            if numbers:
                found.append((f"{index + 1}-{index + 2}", numbers))
    return found


def exemption_of(rel, exempt):
    """The entry of exempt that is the path rel, or None. An entry names 1 exact path."""
    return rel if rel in exempt else None


def printable_path(rel):
    """rel with each character that is not printable, and each backslash, written as an escape."""
    return "".join(char if char.isprintable() and char != "\\" else repr(char)[1:-1] for char in rel)


def digest(data):
    """The first DIGEST_DIGITS hexadecimal digits of the sha256 of the bytes data."""
    return hashlib.sha256(data).hexdigest()[:DIGEST_DIGITS]


def path_label(rel, stage, forms):
    """The name of the entry rel at stage in a failure.

    A path whose name holds a form is path sha256 and the digest of its name, so that no failure
    copies the name; any other path is written by printable_path(). An entry at a stage other
    than 0 has its stage after the name.
    """
    label = "path sha256 " + digest(os.fsencode(rel)) if forms_in(rel, forms) else printable_path(rel)
    return label if stage == "0" else f"{label} (stage {stage})"


def tracked_files(root, git=GIT):
    """(path, stage, mode, object name) for each entry of git ls-files --stage at root, sorted."""
    listed = subprocess.run([git, "-C", str(root), "ls-files", "--stage", "-z"], capture_output=True,
                            check=True, stdin=subprocess.DEVNULL).stdout
    if not listed:
        return []
    if not listed.endswith(b"\0"):
        raise ValueError("unexpected reply")
    entries = set()
    for entry in listed[:-1].split(b"\0"):
        info, tab, path = entry.partition(b"\t")
        fields = info.split(b" ")
        if not tab or not path or len(fields) != 3:
            raise ValueError("unexpected reply")
        mode, name, stage = fields
        if len(mode) != 6 or len(name) not in (40, 64) or not name.isalnum() or stage not in STAGES:
            raise ValueError("unexpected reply")
        entries.add((os.fsdecode(path), stage.decode("ascii"), mode.decode("ascii"), name.decode("ascii")))
    return sorted(entries)


def stored_blobs(root, names, git=GIT):
    """{object name: the raw bytes of its blob} for each of names, from 1 git cat-file --batch."""
    request = b"".join(name.encode("ascii") + b"\n" for name in names)
    reply = subprocess.run([git, "--no-replace-objects", "-C", str(root), "cat-file", "--batch"], input=request,
                           capture_output=True, check=True).stdout
    blobs, position = {}, 0
    for name in names:
        header_end = reply.find(b"\n", position)
        header = reply[position:header_end].split(b" ") if header_end >= 0 else []
        if len(header) != 3 or header[0] != name.encode("ascii") or header[1] != b"blob" \
                or not header[2].isdigit():
            raise ValueError("unexpected reply")
        body_end = header_end + 1 + int(header[2])
        if reply[body_end:body_end + 1] != b"\n":
            raise ValueError("unexpected reply")
        blobs[name] = reply[header_end + 1:body_end]
        position = body_end + 1
    return blobs


def scan(root, exempt, forms, git=GIT, exempt_lines=None):
    """(failures, number of entries read, number of exempt entries) for the tracked entries at root.

    exempt_lines has the shape of EXEMPT_LINES; a file that it names is read and counts as read.
    """
    exempt_lines = exempt_lines or {}
    try:
        entries = tracked_files(root, git)
    except subprocess.CalledProcessError as error:
        return [f"git ls-files failed: exit {error.returncode}"], 0, 0
    except OSError as error:
        return [f"git ls-files failed: git could not be started: {type(error).__name__}"], 0, 0
    except ValueError:
        return ["git ls-files gave an unexpected reply"], 0, 0
    if not entries:
        return ["git ls-files listed no file"], 0, 0
    failures, used, read_entries, exempt_entries = [], set(), [], []
    for rel, stage, mode, name in entries:
        entry = exemption_of(rel, exempt)
        if entry is not None:
            used.add(entry)
            exempt_entries.append((entry, rel, mode, name))
            continue
        label = path_label(rel, stage, forms)
        for number in forms_in(rel, forms):
            failures.append(f"{label}: the path name holds form {number} of the refused set of"
                            f" tools/release-notes-text.py, {REFERENCE}")
        if mode not in UNREAD_MODES:
            read_entries.append((label, name, rel if stage == "0" else None))
    if not read_entries:
        return failures + ["git ls-files listed no file that this test reads"], 0, len(exempt_entries)
    names = {name for _, name, _ in read_entries}
    names.update(name for _, _, mode, name in exempt_entries if mode not in UNREAD_MODES)
    try:
        blobs = stored_blobs(root, sorted(names), git)
    except subprocess.CalledProcessError as error:
        return failures + [f"git cat-file failed: exit {error.returncode}"], 0, len(exempt_entries)
    except OSError as error:
        return failures + [f"git cat-file failed: git could not be started: {type(error).__name__}"], 0, \
            len(exempt_entries)
    except ValueError:
        return failures + ["git cat-file gave an unexpected reply"], 0, len(exempt_entries)
    held_lines = set()
    for label, name, rel in read_entries:
        allowed = exempt_lines[rel][1] if rel in exempt_lines else {}
        for line, found in forms_by_line(blobs[name], forms):
            if line in allowed and line.isdigit() and unmask(allowed[line]) == \
                    blobs[name].split(b"\n")[int(line) - 1].decode("utf-8", "surrogateescape"):
                held_lines.add((rel, line))
                continue
            across = " across a line break" if "-" in line else ""
            failures.append(f"{label}:{line}: holds form {', '.join(str(form) for form in found)}{across} of the"
                            f" refused set of tools/release-notes-text.py, {REFERENCE}")
    read_paths = {rel for _, _, rel in read_entries}
    for entry in sorted(exempt_lines):
        label = path_label(entry, "0", forms)
        if entry not in read_paths:
            failures.append(f"the line exemption {label} covers no tracked path that this test reads")
            continue
        for line in sorted(exempt_lines[entry][1]):
            if (entry, line) not in held_lines:
                failures.append(f"the line exemption {label}:{line} covers a line that does not hold the"
                                " recorded words, or that holds no form")
    holding = {entry for entry, rel, mode, name in exempt_entries
               if forms_in(rel, forms) or (mode not in UNREAD_MODES and forms_by_line(blobs[name], forms))}
    for entry in sorted(exempt):
        label = path_label(entry, "0", forms)
        if entry.endswith("/"):
            failures.append(f"the exemption {label} names a folder, not 1 path")
        elif entry not in used:
            failures.append(f"the exemption {label} covers no tracked path")
        elif entry not in holding:
            failures.append(f"the exemption {label} covers a file that holds no form")
    return failures, len(read_entries), len(exempt_entries)


def git(root, *args):
    subprocess.run([GIT, "-C", str(root), *args], check=True, capture_output=True, stdin=subprocess.DEVNULL)


# The mask character inside each stored form below, removed by unmask, so this file holds no form.
MASK = "_"


def unmask(text):
    return text.replace(MASK, "")


# 1 masked line for each form of the refused set, in the order of the list.
MASKED_FORMS = ("Closes T_ODO.\n", "Closes t_odo 0.\n", "Follows D_-0.\n", "Fixed i_tem 0.\n")


def sha256_prefix(data):
    """The expected digest of the bytes data, from hashlib directly and never from digest()."""
    return hashlib.sha256(data).hexdigest()[:16]


class Cases(unittest.TestCase):
    """The scan on a temporary repository whose index the case sets."""

    def setUp(self):
        self.forms = form_patterns(load_pattern())
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, rel, text, stage=True):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
        if stage:
            git(self.root, "add", "--", rel)

    def scan(self, exempt=None, exempt_lines=None):
        return scan(self.root, exempt or {}, self.forms, exempt_lines=exempt_lines)

    def test_a_form_in_an_exempt_line_is_not_reported_and_the_same_form_in_another_line_is(self):
        masked = MASKED_FORMS[0].rstrip("\n")
        self.put("kept.txt", "Plain text.\n" + unmask(MASKED_FORMS[0]) + "Plain text.\n" + unmask(MASKED_FORMS[0]))
        failures, read, skipped = self.scan(exempt_lines={"kept.txt": ("copied", {"2": masked})})
        self.assertEqual((failures, read, skipped),
                         ([f"kept.txt:4: holds form 1 of the refused set of tools/release-notes-text.py,"
                           f" {REFERENCE}"], 1, 0))
        self.assertEqual(self.scan(exempt_lines={"kept.txt": ("copied", {"2": masked, "4": masked})})[0], [])

    def test_an_exempt_line_is_not_reported_only_while_it_holds_the_recorded_words(self):
        # The recorded words of line 2, a word of the program's own code, then the same line with the
        # other word of form 1 in its place, with a form 4 after it, 1 line lower, and with a space more.
        recorded = "        if (state > D_ONE) {"
        exempt = {"kept.txt": ("copied", {"2": recorded})}
        stale = "the line exemption kept.txt:2 covers a line that does not hold the recorded words, or that holds" \
                " no form"
        for label, text, reported in (
                ("the recorded words", "Plain.\n" + recorded + "\n", []),
                ("the other word of form 1", "Plain.\n" + recorded.replace("D_ONE", "T_ODO") + "\n", ["2: holds form 1"]),
                ("a further form", "Plain.\n" + recorded + " # i_tem 0\n", ["2: holds form 1, 4"]),
                ("1 line lower", "Plain.\n\n" + recorded + "\n", ["3: holds form 1"]),
                ("a space more at its end", "Plain.\n" + recorded + " \n", ["2: holds form 1"])):
            with self.subTest(label):
                self.put("kept.txt", unmask(text))
                expected = [f"kept.txt:{line} of the refused set of tools/release-notes-text.py, {REFERENCE}"
                            for line in reported] + ([stale] if reported else [])
                self.assertEqual(self.scan(exempt_lines=exempt)[0], expected)

    def test_a_stale_line_exemption_fails(self):
        masked = MASKED_FORMS[0].rstrip("\n")
        self.put("read.txt", "Plain text.\n" + unmask(MASKED_FORMS[0]))
        reported = f"read.txt:2: holds form 1 of the refused set of tools/release-notes-text.py, {REFERENCE}"
        stale = "the line exemption read.txt:{} covers a line that does not hold the recorded words, or that holds" \
                " no form"
        for lines, expected in (
                ({"gone.txt": ("copied", {"1": masked})},
                 [reported, "the line exemption gone.txt covers no tracked path that this test reads"]),
                ({"read.txt": ("copied", {"1": "Plain text.", "2": masked})}, [stale.format(1)]),
                ({"read.txt": ("copied", {"2": masked + " more"})}, [reported, stale.format(2)]),
                ({"read.txt": ("copied", {"2": masked, "3": ""})}, [stale.format(3)])):
            with self.subTest(lines=lines):
                self.assertEqual(self.scan(exempt_lines=lines)[0], expected)

    def test_the_line_exemptions_name_only_files_of_the_table_of_the_option_on_automatic_updates(self):
        table = (ROOT / "tools" / "plugin-updates.sha256").read_text(encoding="ascii").splitlines()
        held = {"cleanlanguage/updates/" + line.split("  ")[1] for line in table}
        self.assertEqual(sorted(set(EXEMPT_LINES) - held), [])
        for entry, (reason, lines) in EXEMPT_LINES.items():
            with self.subTest(entry=entry):
                self.assertGreater(len(reason), 40)
                self.assertTrue(lines and all(line.isdigit() and words for line, words in lines.items()))

    def test_the_checker_pattern_has_4_forms(self):
        self.assertEqual(len(self.forms), 4)

    def test_a_bar_after_the_closing_bracket_that_follows_the_caret_of_a_class_does_not_split(self):
        self.assertEqual(alternatives(r"a[^]|]b|c"), [r"a[^]|]b", "c"])

    def test_each_form_is_named_by_path_line_and_number_and_its_text_is_not_shown(self):
        for number, masked in enumerate(MASKED_FORMS, start=1):
            with self.subTest(form=number):
                self.put("notes.md", "First line.\n" + unmask(masked))
                failures, read, _ = self.scan()
                self.assertEqual(read, 1)
                self.assertEqual(failures, [f"notes.md:2: holds form {number} of the refused set of"
                                            f" tools/release-notes-text.py, {REFERENCE}"])
                matched = self.forms[number - 1].search(unmask(masked)).group()
                self.assertNotIn(matched, failures[0])

    def test_prose_without_a_form_passes(self):
        self.put("notes.md", "The rows of the table, the todo list, Done, d-1, arrow 5 and subitem-2.\n"
                             "The rows\nof the table, rows at\n5 places, and the item list.\n")
        self.assertEqual(self.scan()[0], [])

    def test_a_form_in_a_path_name_is_named_by_its_digest_and_its_text_is_not_shown(self):
        rel = unmask("i_tem-0/notes.md")
        self.put(rel, "Plain text.\n" + unmask(MASKED_FORMS[0]))
        failures = self.scan()[0]
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        self.assertEqual(failures, [f"{named}: the path name holds form 4 of the refused set of"
                                    f" tools/release-notes-text.py, {REFERENCE}",
                                    f"{named}:2: holds form 1 of the refused set of"
                                    f" tools/release-notes-text.py, {REFERENCE}"])
        matched = self.forms[3].search(rel).group()
        for failure in failures:
            self.assertNotIn(matched, failure)
            self.assertNotIn(rel, failure)

    def test_a_form_split_across_a_line_break_is_read(self):
        for first, second in (("Fixed i_tem", "0 today."), ("Fixed i_tem-", "0 today."),
                              ("# Fixed i_tem  ", "#   0 today."), ("* Fixed i_tem\r", " * 0 today."),
                              ("Follows D_-", "0 today."), ("Follows D_-", "-- 0 today."),
                              ("Closes t_odo", "---\t0 today."), ("Fixed i_tem", "---\t0 today.")):
            with self.subTest(first=first, second=second):
                self.put("notes.md", "First line.\n" + unmask(first) + "\n" + unmask(second) + "\n")
                failures = self.scan()[0]
                self.assertEqual(len(failures), 1, failures)
                self.assertTrue(failures[0].startswith("notes.md:2-3: holds form "), failures)
                self.assertIn(" across a line break ", failures[0])
                self.assertNotIn(unmask("i_tem"), failures[0])

    def test_a_decision_id_split_before_a_run_of_3_or_more_hyphens_is_read(self):
        for second in ("--- 0 today.", "-----0 today."):
            with self.subTest(second=second):
                self.put("notes.md", "First line.\n" + unmask("Follows D_-") + "\n" + second + "\n")
                self.assertEqual(self.scan()[0], ["notes.md:2-3: holds form 3 across a line break of the refused"
                                                  f" set of tools/release-notes-text.py, {REFERENCE}"])

    def test_a_form_inside_1_line_is_named_once(self):
        self.put("notes.md", unmask("Fixed i_tem 0\n") + "1 more line.\n")
        self.assertEqual(len(self.scan()[0]), 1)

    def test_a_form_in_an_exact_exemption_is_not_reported(self):
        self.put("vendor/a.txt", unmask(MASKED_FORMS[3]))
        self.put("kept.txt", unmask(MASKED_FORMS[0]))
        self.put("read.txt", "Plain text.\n")
        failures, read, skipped = self.scan({"vendor/a.txt": "copied", "kept.txt": "copied"})
        self.assertEqual((failures, read, skipped), ([], 1, 2))

    def test_a_folder_exemption_is_refused_and_covers_nothing(self):
        self.put("vendor/a.txt", unmask(MASKED_FORMS[3]))
        self.put("read.txt", "Plain text.\n")
        failures = self.scan({"vendor/": "copied"})[0]
        self.assertEqual(failures, ["vendor/a.txt:1: holds form 4 of the refused set of"
                                    f" tools/release-notes-text.py, {REFERENCE}",
                                    "the exemption vendor/ names a folder, not 1 path"])

    def test_a_stale_exemption_fails(self):
        self.put("read.txt", "Plain text.\n")
        self.assertEqual(self.scan({"gone.txt": "copied"})[0], ["the exemption gone.txt covers no tracked path"])

    def test_an_exemption_whose_name_holds_a_form_is_named_by_its_digest_and_its_text_is_not_shown(self):
        self.put("read.txt", "Plain text.\n")
        for entry, reason in ((unmask("i_tem-0/"), "names a folder, not 1 path"),
                              (unmask("i_tem-0.txt"), "covers no tracked path")):
            with self.subTest(reason=reason):
                failures = self.scan({entry: "copied"})[0]
                named = "path sha256 " + sha256_prefix(entry.encode("ascii"))
                self.assertEqual(failures, [f"the exemption {named} {reason}"])
                self.assertNotIn(self.forms[3].search(entry).group(), failures[0])
                self.assertNotIn(entry, failures[0])

    def test_an_exemption_of_a_file_that_holds_no_form_fails(self):
        self.put("read.txt", "Plain text.\n")
        self.put("clean.txt", "Plain text.\n")
        self.assertEqual(self.scan({"clean.txt": "copied"})[0],
                         ["the exemption clean.txt covers a file that holds no form"])

    def test_an_exemption_of_a_file_whose_form_is_split_across_a_line_break_is_needed(self):
        self.put("read.txt", "Plain text.\n")
        self.put("kept.txt", unmask("Fixed i_tem\n0 today.\n"))
        self.assertEqual(self.scan({"kept.txt": "copied"})[0], [])

    def test_an_index_whose_every_entry_is_exempt_fails_closed(self):
        self.put("kept.txt", unmask(MASKED_FORMS[0]))
        self.assertEqual(self.scan({"kept.txt": "copied"}),
                         (["git ls-files listed no file that this test reads"], 0, 1))

    def test_an_untracked_file_and_an_edit_that_is_not_staged_are_not_read(self):
        self.put("read.txt", "Plain text.\n")
        self.put("untracked.txt", unmask(MASKED_FORMS[1]), stage=False)
        (self.root / "read.txt").write_text(unmask(MASKED_FORMS[2]))
        self.assertEqual(self.scan()[0], [])

    def test_a_staged_form_fails_where_the_working_copy_is_clean(self):
        self.put("read.txt", unmask(MASKED_FORMS[2]))
        (self.root / "read.txt").write_text("Plain text.\n")
        self.assertEqual(len(self.scan()[0]), 1)

    def blob(self, text):
        """The object name of a new blob of text in the temporary repository."""
        return subprocess.run([GIT, "-C", str(self.root), "hash-object", "-w", "--stdin"], input=text.encode("utf-8"),
                              capture_output=True, check=True).stdout.decode("ascii").strip()

    def test_every_stage_of_an_unresolved_merge_is_read(self):
        # An index of 1 path at stages 1, 2 and 3, as a merge that is not resolved leaves it; the
        # form is only in the blob of stage 3.
        stages = ("Base line.\n", "Ours: plain text.\n", unmask(MASKED_FORMS[2]))
        info = "".join(f"100644 {self.blob(text)} {stage}\tnotes.md\n" for stage, text in enumerate(stages, start=1))
        subprocess.run([GIT, "-C", str(self.root), "update-index", "--index-info"], input=info.encode("ascii"),
                       capture_output=True, check=True)
        failures, read, _ = self.scan()
        self.assertEqual(read, 3)
        self.assertEqual(failures, ["notes.md (stage 3):1: holds form 3 of the refused set of"
                                    f" tools/release-notes-text.py, {REFERENCE}"])

    def test_a_submodule_entry_is_not_read_and_its_path_name_is(self):
        # A submodule entry has the mode 160000 and names a commit, which this repository does not
        # hold, so a scan that asked git cat-file for it would get no blob. The scan must leave both
        # objects unread and still read both path names, 1 of which holds a form.
        self.put("read.txt", "Plain text.\n")
        rel = unmask("i_tem-0")
        for path in ("module", rel):
            git(self.root, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},{path}")
        failures, read, _ = self.scan()
        named = "path sha256 " + sha256_prefix(rel.encode("ascii"))
        self.assertEqual((failures, read), ([f"{named}: the path name holds form 4 of the refused set of"
                                             f" tools/release-notes-text.py, {REFERENCE}"], 1))

    def test_a_blob_that_a_replace_ref_points_elsewhere_is_read_as_the_index_names_it(self):
        # A replace ref makes git answer for 1 object with another. The index names a blob that
        # holds a form, and a replace ref points it at a plain blob: the scan must still report
        # the form, since it reads with replace objects off.
        self.put("notes.md", unmask(MASKED_FORMS[0]))
        git(self.root, "replace", self.blob(unmask(MASKED_FORMS[0])), self.blob("Plain text.\n"))
        self.assertEqual(self.scan()[0], ["notes.md:1: holds form 1 of the refused set of"
                                          f" tools/release-notes-text.py, {REFERENCE}"])

    def test_an_empty_index_and_a_git_that_cannot_start_fail_closed(self):
        self.assertEqual(self.scan()[0], ["git ls-files listed no file"])
        self.put("read.txt", "Plain text.\n")
        failures = scan(self.root, {}, self.forms, git=str(self.root / "no-such-git"))[0]
        self.assertEqual(failures, ["git ls-files failed: git could not be started: FileNotFoundError"])

    def test_a_form_in_bytes_that_are_not_utf8_is_read(self):
        self.put("image.bin", b"\x89\xff\x00" + unmask(MASKED_FORMS[2]).encode("ascii"))
        self.assertEqual(len(self.scan()[0]), 1)


def main():
    try:
        forms = form_patterns(load_pattern())
    except Exception as error:
        print(f"FAIL: tools/release-notes-text.py does not give the PRIVATE_REFERENCE pattern: {type(error).__name__}")
        return 1
    failures, read, skipped = scan(ROOT, EXEMPT, forms, exempt_lines=EXEMPT_LINES)
    for failure in failures:
        print(f"FAIL: {failure}")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(Cases))
    if failures or not result.wasSuccessful():
        return 1
    print(f"OK: {read} tracked files read, {skipped} exempt files, no reference to the private records")
    return 0


if __name__ == "__main__":
    sys.exit(main())
