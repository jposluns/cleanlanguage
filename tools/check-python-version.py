#!/usr/bin/env python3
"""Check that python3 is the Python release that .python-version names.

The root ``.python-version`` names the Python release for the site's gates. It
was first chosen for the Pages build while this repository was the Pages
source; no Pages build reads it here now (site-src/README.md). Every workflow
that runs ``tools/check-inline-code.py``,
directly or through a page check, runs this check first, as
``python3 -I tools/check-python-version.py``. A runner image that moves to
another release then fails here, naming both versions, until
``.python-version`` is updated in a pull request. On Python 3.6 and older it
fails with exit 1 and names no version: this file imports ``annotations``
from ``__future__``, which those versions cannot compile.

What it verifies
----------------

The file reads as UTF-8 and holds exactly one line, one ``X.Y.Z`` version with
ASCII digits and an optional line feed after it, and that version equals
``platform.python_version()`` of the interpreter running this check.

What it does not verify
-----------------------

It confirms only that the interpreter running it matches the pin. It says
nothing about any other interpreter, such as that of a Pages build image.

Exit codes, on Python 3.7 or later:
  0  the interpreter is the release that .python-version names
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  .python-version is missing, unreadable or malformed, or names another release
"""

from __future__ import annotations

import platform
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PYTHON_VERSION_FILE = REPO_ROOT / ".python-version"
VERSION_LINE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+\n?")


def die(message: str) -> None:
    print(f"check-python-version: {message}", file=sys.stderr)
    raise SystemExit(3)


def main() -> int:
    try:
        text = PYTHON_VERSION_FILE.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        die(f".python-version could not be read: {error}")
    if not VERSION_LINE.fullmatch(text):
        die(f".python-version holds {text!r}, not one X.Y.Z line such as 3.14.4")
    pinned = text.strip()
    running = platform.python_version()
    if running != pinned:
        die(f"python3 is Python {running}, but .python-version names {pinned}; "
            "update .python-version in a pull request")
    print(f"check-python-version: python3 is Python {running}, the release that .python-version names.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
