#!/usr/bin/env python3
"""Test that the served portable text and the instructions page name no licence.

Under owner ruling D-2622 the site must not show a wrong licence, and it may
omit it, so the portable renderings name none: tools/build-portable-text.py
omits the skill's 1 "Licence:" metadata line, and the hand-maintained 11k and
8k renderings carry no such line. This test fails if any of TERMS appears, in
any ASCII letter case and on word boundaries, in a served file of FILES or in
the text the generator renders in memory, or if a line of those starts with a
licence-like key and its colon (KEY): a key whose first word starts with licen
followed by c or s, in any letter case and with any suffix, after optional
spaces, tabs, the Markdown marks > # * + - _ | ` ~, a list number such as "1."
and, for the HTML page, tags and &gt;. The terms are split in this source, as
the licence-names gate needs, so this file names no licence term itself.

It also holds the generator to failing closed: in a scratch copy of the
generator and the skill, each of the 10 FAULTS changes the skill's Licence line
or adds a line after it, and the generator's --check must exit 1 with the
refusal the fault names, never emit the line. Each of the 9 terms is first
matched against 1 line that holds it, and KEY against each of its 10 samples,
so a term or a pattern that can match nothing fails here. 35 cases in all: 9
terms, 10 key samples, 5 files, the rendering and 10 faults. Exit 0 when every
case passes; 1 otherwise.
"""
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERATOR = ROOT / "tools" / "build-portable-text.py"
SKILL_DIR = Path("cleanlanguage") / "skills" / "cleanlanguage"
FILES = (
    "site/downloads/cleanlanguage-instructions.md",
    "site/downloads/cleanlanguage-instructions-29k.md",
    "site/downloads/cleanlanguage-instructions-11k.md",
    "site/downloads/cleanlanguage-instructions-8k.md",
    "site/instructions/index.html",
)
# Each term, with 1 line that holds it.
TERMS = (
    ("CC BY", "under cc by 4.0"),
    ("CC-BY", "license = cc-by-4.0"),
    ("Creative " "Commons", "a creative " "commons licence"),
    ("creativecommons" ".org", "https://creativecommons" ".org/licenses/"),
    ("Share" "Alike", "share" "alike terms"),
    ("Attribution-Share" "Alike", "attribution-share" "alike 4.0"),
    ("Apache", "the apache licence"),
    ("MIT License", "the mit license"),
    ("GPL", "under the gpl"),
)
# A line that starts with a licence-like key and its colon, as the docstring says.
KEY = re.compile(r"^(?:[ \t>#*+_|`~-]|\d+[.)]|&gt;|<[^>\n]*>)*licen[cs][A-Za-z0-9_-]*(?:[ \t]+[A-Za-z0-9_-]+)*"
                 r"[ \t]*[*_`]*[ \t]*:", re.IGNORECASE)
# Each sample line, and whether KEY must match it.
KEY_SAMPLES = (
    ("Licences: x", True),
    ("Licensing: x", True),
    ("Licensed under: x", True),
    ("LICENSE: x", True),
    ("License-Id: x", True),
    ("  > **Licence:** x", True),
    ("<li>1. licence : x", True),
    ("The licence terms are in LICENSE: see NOTICE.md.", False),
    ("Licence is shown as the noun; the verb is spelled license.", False),
    ("Version: 1.0.15", False),
)
REFUSAL = "build-portable-text: SKILL.md metadata must hold exactly 1 'Licence: ' line to omit"
KEYED = "build-portable-text: the rendering must hold no line that starts with a licence-like key"
LICENCE_LINE = re.compile(r"^Licence: [^\n]*\n", re.MULTILINE)
# Each fault rewrites the skill's Licence line, or keeps it and adds a line; the generator must refuse every one
# with the refusal named.
FAULTS = (
    ("the Licence line removed", "", REFUSAL),
    ("the key spelt License", "License: x\n", REFUSAL),
    ("the key in lower case", "licence: x\n", REFUSAL),
    ("the value empty", "Licence: \n", REFUSAL),
    ("2 Licence lines", "Licence: x  \nLicence: x\n", REFUSAL),
    ("a Licences line added", "Licence: x  \nLicences: x\n", REFUSAL),
    ("a Licensing line added", "Licence: x  \nLicensing: x\n", REFUSAL),
    ("a Licensed under line added", "Licence: x  \nLicensed under: x\n", REFUSAL),
    ("a LICENSE line added after the metadata block", "Licence: x\n\nLICENSE: x\n", KEYED),
    ("a hyphenated License-Id line added", "Licence: x  \nLicense-Id: x\n", KEYED),
)


def pattern(term: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def hits(text: str) -> list[str]:
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        for term, _sample in TERMS:
            if pattern(term).search(line):
                found.append(f"line {number} names {term!r}: {line[:120]!r}")
        if KEY.match(line):
            found.append(f"line {number} starts with a licence-like key: {line[:120]!r}")
    return found


def rendered() -> str:
    spec = importlib.util.spec_from_file_location("build_portable_text", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.generate()


def fault_problem(name: str, replacement: str, refusal: str) -> str | None:
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "tools").mkdir()
        shutil.copy2(GENERATOR, root / "tools" / GENERATOR.name)
        shutil.copytree(ROOT / SKILL_DIR, root / SKILL_DIR)
        skill = root / SKILL_DIR / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        if len(LICENCE_LINE.findall(text)) != 1:
            return f"fault '{name}': the skill does not hold exactly 1 Licence line to change"
        skill.write_text(LICENCE_LINE.sub(lambda _m: replacement, text, count=1), encoding="utf-8", newline="\n")
        result = subprocess.run([sys.executable, "-I", str(root / "tools" / GENERATOR.name), "--check"],
                                capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        if result.returncode != 1 or refusal not in result.stderr:
            return (f"fault '{name}': exit {result.returncode}, expected 1 with the refusal {refusal!r}; "
                    f"stderr {result.stderr[:200]!r}")
    return None


def main() -> int:
    failures: list[str] = []
    ran = 0
    for term, sample in TERMS:
        ran += 1
        if not pattern(term).search(sample):
            failures.append(f"the term {term!r} does not match its sample line {sample!r}")
    for sample, expected in KEY_SAMPLES:
        ran += 1
        if bool(KEY.match(sample)) != expected:
            failures.append(f"the key pattern {'does not match' if expected else 'matches'} its sample line {sample!r}")
    for relative in FILES:
        ran += 1
        try:
            text = (ROOT / relative).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            failures.append(f"{relative}: cannot be read: {error}")
            continue
        failures += [f"{relative}: {hit}" for hit in hits(text)]
    ran += 1
    failures += [f"the generator's rendering: {hit}" for hit in hits(rendered())]
    for name, replacement, refusal in FAULTS:
        ran += 1
        problem = fault_problem(name, replacement, refusal)
        if problem:
            failures.append(problem)
    if failures:
        print("test-portable-text-licence: failures:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"test-portable-text-licence: all {ran} cases passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
