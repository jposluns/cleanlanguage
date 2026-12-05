#!/usr/bin/env python3
"""Test that the served portable text and the instructions page name no licence.

Under owner ruling D-2622 the site must not show a wrong licence, and it may
omit one, so the portable renderings name none: tools/build-portable-text.py
omits the skill's 1 "Licence:" metadata line, and the hand-maintained 11k and
8k renderings carry no such line. This test fails if any of TERMS appears, in
any ASCII letter case and on word boundaries, in a served file of FILES or in
the text the generator renders in memory. The terms are split in this source,
as the licence-names gate needs, so this file names no licence term itself.

It also holds the generator to failing closed: in a scratch copy of the
generator and the skill, each of FAULTS changes the skill's Licence line, and
the generator's --check must exit 1 with its refusal, never emit the line.
Each term is first matched against 1 line that holds it, so a term that can
match nothing fails here. Exit 0 when every case passes; 1 otherwise.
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
REFUSAL = "build-portable-text: SKILL.md metadata must hold exactly 1 'Licence: ' line to omit"
LICENCE_LINE = re.compile(r"^Licence: [^\n]*\n", re.MULTILINE)
# Each fault rewrites the skill's Licence line; the generator must refuse every one.
FAULTS = (
    ("the Licence line removed", ""),
    ("the key spelt License", "License: x\n"),
    ("the key in lower case", "licence: x\n"),
    ("the value empty", "Licence: \n"),
    ("the line twice", "Licence: x  \nLicence: x\n"),
)


def pattern(term: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def hits(text: str) -> list[str]:
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        for term, _sample in TERMS:
            if pattern(term).search(line):
                found.append(f"line {number} names {term!r}: {line[:120]!r}")
    return found


def rendered() -> str:
    spec = importlib.util.spec_from_file_location("build_portable_text", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.generate()


def fault_problem(name: str, replacement: str) -> str | None:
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
        if result.returncode != 1 or REFUSAL not in result.stderr:
            return f"fault '{name}': exit {result.returncode}, expected 1 with the refusal; stderr {result.stderr[:200]!r}"
    return None


def main() -> int:
    failures: list[str] = []
    ran = 0
    for term, sample in TERMS:
        ran += 1
        if not pattern(term).search(sample):
            failures.append(f"the term {term!r} does not match its sample line {sample!r}")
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
    for name, replacement in FAULTS:
        ran += 1
        problem = fault_problem(name, replacement)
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
