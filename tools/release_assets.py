#!/usr/bin/env python3
"""The one definition of the release asset names (TODO 398).

Every speller of a release asset name reads it from here: Python tools load this file by its
explicit sibling path (the _load_sibling pattern), never through sys.path; shell and the workflow
run python3 -I tools/release_assets.py and read its output.

Builders: stable_zip(), skill_zip(v), plugin_zip(v), plugin_latest(), plugin_glob() (the dry run's
shell pattern), checksum(name), published(v) (the 7 names in the release workflow's order) and
sums_names(v) (the SHA256SUMS list, in LC_ALL=C order). Every builder taking v raises ValueError
unless v fully matches VERSION. zip_regex(stem, grammar) and zip_regex_bytes(stem, grammar) build a
pattern text for the caller's own version grammar; a caller needing the checksum twin appends
re.escape(SUM_SUFFIX).

CLI, each output line LF-ended:
  published X.Y.Z        the 7 published names
  name KIND [X.Y.Z]      one name; KIND is stable-zip, stable-sum, skill-zip, skill-sum,
                         plugin-zip, plugin-sum or sums (each with a version), or plugin-latest
                         or plugin-glob (no version)
  output-ere             the ERE of the packager's owned outputs, locale-safe
On bad usage, or a version that VERSION refuses, the CLI prints exactly USAGE to stderr and exits 2
with empty stdout. The CLI checks the version itself for every versioned KIND.

Residual (plan section 6, residual 7): the re.ASCII flag on VERSION is inert for its explicit
[0-9] class; it is kept as defence in depth and no test can fail on its undo.
"""

from __future__ import annotations

import re
import sys

SKILL_STEM = "cleanlanguage"
PLUGIN_STEM = "cleanlanguage-plugin"
ZIP_SUFFIX = ".zip"
SUM_SUFFIX = ".sha256"
SUMS_NAME = "SHA256SUMS"
LATEST_NAME = "latest"
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+", re.ASCII)
USAGE = "usage: release_assets.py published X.Y.Z | name KIND [X.Y.Z] | output-ere\n"

# The packager's owned-output ERE, byte for byte the pattern text release-package.sh used before
# the migration; [0123456789] rather than [0-9], so no locale collation widens it.
_DIGITS = "[0123456789]+"
_DOTTED = _DIGITS + "\\." + _DIGITS + "\\." + _DIGITS
_SUM = "(" + re.escape(SUM_SUFFIX) + ")?"
_OUTPUT_ERE = (
    "^(" + SKILL_STEM + "(-" + _DOTTED + ")?" + re.escape(ZIP_SUFFIX) + _SUM
    + "|" + PLUGIN_STEM + "-" + _DOTTED + re.escape(ZIP_SUFFIX) + _SUM
    + "|" + SUMS_NAME + ")$"
)


def _version(v: str) -> str:
    if not isinstance(v, str) or VERSION.fullmatch(v) is None:
        raise ValueError(f"not a release version: {v!r}")
    return v


def stable_zip() -> str:
    return SKILL_STEM + ZIP_SUFFIX


def skill_zip(v: str) -> str:
    return f"{SKILL_STEM}-{_version(v)}{ZIP_SUFFIX}"


def plugin_zip(v: str) -> str:
    return f"{PLUGIN_STEM}-{_version(v)}{ZIP_SUFFIX}"


def plugin_latest() -> str:
    return f"{PLUGIN_STEM}-{LATEST_NAME}{ZIP_SUFFIX}"


def plugin_glob() -> str:
    return f"{PLUGIN_STEM}-*{ZIP_SUFFIX}"


def checksum(name: str) -> str:
    return name + SUM_SUFFIX


def published(v: str) -> tuple[str, ...]:
    _version(v)
    return (
        stable_zip(), checksum(stable_zip()),
        skill_zip(v), checksum(skill_zip(v)),
        plugin_zip(v), checksum(plugin_zip(v)),
        SUMS_NAME,
    )


def sums_names(v: str) -> tuple[str, ...]:
    _version(v)
    return tuple(sorted((skill_zip(v), plugin_zip(v)), key=lambda name: name.encode("utf-8")))


def zip_regex(stem: str, grammar: str) -> str:
    return re.escape(stem) + "-" + grammar + re.escape(ZIP_SUFFIX)


def zip_regex_bytes(stem: str, grammar: str) -> bytes:
    return zip_regex(stem, grammar).encode("ascii")


def output_ere() -> str:
    return _OUTPUT_ERE


_VERSIONED = {
    "stable-zip": lambda v: stable_zip(),
    "stable-sum": lambda v: checksum(stable_zip()),
    "skill-zip": skill_zip,
    "skill-sum": lambda v: checksum(skill_zip(v)),
    "plugin-zip": plugin_zip,
    "plugin-sum": lambda v: checksum(plugin_zip(v)),
    "sums": lambda v: SUMS_NAME,
}
_UNVERSIONED = {
    "plugin-latest": plugin_latest,
    "plugin-glob": plugin_glob,
}


def _cli(argv: list[str]) -> list[str] | None:
    """The output lines for argv, or None on bad usage or a refused version."""
    if argv[:1] == ["published"] and len(argv) == 2:
        return list(published(argv[1])) if VERSION.fullmatch(argv[1]) else None
    if argv[:1] == ["name"] and len(argv) == 3 and argv[1] in _VERSIONED:
        return [_VERSIONED[argv[1]](argv[2])] if VERSION.fullmatch(argv[2]) else None
    if argv[:1] == ["name"] and len(argv) == 2 and argv[1] in _UNVERSIONED:
        return [_UNVERSIONED[argv[1]]()]
    if argv == ["output-ere"]:
        return [output_ere()]
    return None


def main(argv: list[str]) -> int:
    lines = _cli(argv)
    if lines is None:
        sys.stderr.write(USAGE)
        return 2
    sys.stdout.write("".join(line + "\n" for line in lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
