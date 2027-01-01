#!/usr/bin/env python3
"""Validate that the Clean Language plugin's skills are discoverable and consistent.

The Claude plugin manifest (cleanlanguage/.claude-plugin/plugin.json) declares its
skills in a "skills" array of plugin-relative paths, and each declared skill lives at
skills/<name>/SKILL.md with YAML frontmatter carrying at least a name and a
description. This gate cross-checks that declaration against the skills on disk,
without a network fetch and fail-closed: a declared skill that is absent, an
unreadable required file, or frontmatter that is not valid YAML is a failure, never
a silent skip.

What it checks (C0-C12):
  - the Claude manifest loads as a JSON object and carries a non-empty string name;
  - "skills" is a non-empty array of canonical plugin-relative strings, each of the
    form "./skills/<name>" (a single path component under skills/, so a declaration
    cannot reach a skill through a sibling directory or a symlink alias), with no
    duplicate entry;
  - cleanlanguage/skills is a real directory (not a symlink that could redirect every
    entry), each declared skill is a real (non-symlink) directory directly under it,
    resolving inside the plugin root, holding a regular (non-symlink) SKILL.md file;
  - each SKILL.md opens a YAML frontmatter block on line 1, closes it, and parses
    (merge-aware, offline) as a YAML mapping with no duplicate top-level keys, carrying
    a non-empty string name and description;
  - the declaration and the disk agree in both directions: every declared skill
    exists and every skill directory on disk is declared.

Repo-policy checks (grounded in this repository's conventions, not a verified Agent
Plugins spec requirement, so labelled as such):
  - C9  the frontmatter name equals the declared directory component exactly, compared
        verbatim with no surrounding whitespace tolerated (name == dir); the declared
        "./skills/<name>" component is used, not a symlink-resolved basename;
  - C11 the plugin's eponymous skill ./skills/<plugin name> is declared, where the
        plugin name is read from the Claude manifest and never hardcoded;
  - C12 no legacy cleanlanguage/SKILL.md remains, since the skill moved from there to
        skills/<name>/ and a copy left at the old path would be a stale second skill.

File reads use utf-8-sig, so a leading UTF-8 byte-order mark does not falsely reject
an otherwise conforming manifest or SKILL.md. Filesystem inspection uses os.lstat and
os.stat mode bits rather than Path.is_dir/is_file/exists, because those predicates
suppress OSErrors and return False on some Python versions, which would turn an
inspection failure into a silent skip; a stat error here fails closed instead.

Frontmatter parsing: the block is located offline (line 1 opens it, the next exact
`---` closes it) and its body is parsed with PyYAML's safe_load (correct YAML, offline,
no network install); a separate scan of the composed node tree rejects a duplicate
top-level key, which safe_load would otherwise silently keep last-wins. The full
frontmatter schema is still owned by the pinned `claude plugin validate --strict` run.
No step of the Skill discovery job that runs this script in CI
(.github/workflows/skill-discovery.yml) installs PyYAML, so the job relies on the
ubuntu-latest runner image to supply it as an ambient, unpinned install, the same
dependency the sibling release-package and manifest tooling already rely on; leaving it
unpinned is a recorded, sibling-consistent residual. The SKILL.md filename match is
exact, correct on the Linux CI runner; a case-insensitive filesystem is a known edge
case outside CI.

Exit codes:
  0  the skills are discoverable and consistent
  1  an inconsistency, including a declared skill or file that is absent
  2  an argument was given; the check takes none and refuses it before it
     reads any file that it checks
  3  a required input could not be read or decoded
"""
from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path
from typing import NoReturn

try:
    import yaml
except ModuleNotFoundError:  # pragma: no cover
    yaml = None

if yaml is not None:
    _MERGE_TAG = "tag:yaml.org,2002:merge"
    _VALUE_TAG = "tag:yaml.org,2002:value"
    _STR_TAG = "tag:yaml.org,2002:str"

    _MERGE_MARKER = object()
    _UNCONSTRUCTIBLE = object()

    def _canonical_key(key_node):
        """The canonical constructed value of a scalar key, matching what safe_load
        stores, so different spellings of one key collide (an integer 1 and its 0x1
        spelling, or a !!value-tagged key and a plain string) while distinct YAML types
        stay apart (an integer 1 and the string "1"). Returns _UNCONSTRUCTIBLE when the
        key cannot be constructed; the base parse has already accepted or rejected it.
        """
        tag = key_node.tag
        if tag == _VALUE_TAG:
            tag = _STR_TAG
        probe = yaml.ScalarNode(
            tag, key_node.value, key_node.start_mark, key_node.end_mark, key_node.style
        )
        try:
            return yaml.constructor.SafeConstructor().construct_object(probe, deep=True)
        except Exception:
            return _UNCONSTRUCTIBLE
else:  # pragma: no cover
    _MERGE_TAG = _VALUE_TAG = _STR_TAG = None
    _MERGE_MARKER = _UNCONSTRUCTIBLE = object()

    def _canonical_key(key_node):
        return _UNCONSTRUCTIBLE

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = REPO_ROOT / "cleanlanguage"
CLAUDE_MANIFEST = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
LEGACY_SKILL = PLUGIN_ROOT / "SKILL.md"

SKILLS_PREFIX = "./skills/"


def die(message: str, code: int = 1) -> NoReturn:
    print(f"check-skill-discovery: {message}", file=sys.stderr)
    raise SystemExit(code)


def _rel(path: Path) -> str:
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def _reject_constant(token: str) -> NoReturn:
    raise ValueError(f"non-standard JSON constant {token!r}")


def load(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        die(f"{_rel(path)} could not be read: {error}", 3)
    try:
        data = json.loads(text, parse_constant=_reject_constant)
    except RecursionError:
        die(f"{_rel(path)} could not be decoded (too deeply nested)", 3)
    except ValueError as error:
        die(f"{_rel(path)} is not valid JSON: {error}")
    if not isinstance(data, dict):
        die(f"{_rel(path)} is not a JSON object")
    return data


def read_utf8(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        die(f"{_rel(path)} could not be read: {error}", 3)


def parse_frontmatter(text: str, entry: str) -> dict:
    """Return the name/description scalars from a SKILL.md frontmatter block.

    The block is located offline: line 1 must be exactly `---` (a trailing carriage
    return is tolerated), and the block runs to the next exact `---`; an unterminated
    block fails closed. The body is parsed with PyYAML's safe_load, which handles YAML
    merge keys and raises a catchable YAMLError on an unhashable or otherwise invalid
    key; a separate scan of the composed node tree rejects a duplicate top-level key,
    which safe_load would keep last-wins. The name is returned verbatim (not stripped),
    so C9 compares the exact frontmatter value against the directory component. The
    full frontmatter schema is owned by the pinned `claude plugin validate --strict`
    run, not by this gate.
    """
    lines = text.split("\n")
    if not lines or lines[0].rstrip("\r") != "---":
        die(f"SKILL.md at {entry} has no YAML frontmatter block")

    end = None
    for index in range(1, len(lines)):
        if lines[index].rstrip("\r") == "---":
            end = index
            break
    if end is None:
        die(f"SKILL.md at {entry} has an unterminated YAML frontmatter block")

    block_text = "\n".join(lines[1:end])

    if yaml is None:
        die("PyYAML is required to validate SKILL.md frontmatter", 3)
    try:
        data = yaml.safe_load(block_text)
    except RecursionError:
        die(f"SKILL.md frontmatter at {entry} could not be decoded (too deeply nested)", 3)
    except Exception as error:
        # Any failure from parsing or constructing the block means the frontmatter is
        # not usable: a YAML syntax error, or a scalar constructor rejecting its value
        # (an implicit bad date, or an explicit typed scalar whose constructor raises
        # KeyError, IndexError, AttributeError, and the like, none of which is a
        # YAMLError). Classify every such case rather than let it escape as a traceback.
        die(f"SKILL.md frontmatter at {entry} is not valid YAML: {error}")
    if not isinstance(data, dict):
        die(f"SKILL.md frontmatter at {entry} is not a YAML mapping")

    # Reject a frontmatter that declares the same top-level key twice: safe_load keeps
    # the last, which could let a second, matching value mask a mismatched first one.
    # Compare keys by their canonical constructed value, so a duplicate survives an
    # alternate spelling or the !!value tag, while a legitimate merge override (whose
    # keys expand only later) is not mistaken for one; a repeated merge key is itself a
    # duplicate.
    try:
        root = yaml.compose(block_text)
    except RecursionError:
        die(f"SKILL.md frontmatter at {entry} could not be decoded (too deeply nested)", 3)
    except Exception as error:
        die(f"SKILL.md frontmatter at {entry} is not valid YAML: {error}")
    if isinstance(root, yaml.MappingNode):
        seen: set = set()
        for key_node, _ in root.value:
            if not isinstance(key_node, yaml.ScalarNode):
                continue
            if key_node.tag == _MERGE_TAG:
                marker = _MERGE_MARKER
                canonical = None
            else:
                canonical = _canonical_key(key_node)
                if canonical is _UNCONSTRUCTIBLE:
                    continue
                marker = ("key", canonical)
            try:
                if marker in seen:
                    detail = "(repeated merge key)" if marker is _MERGE_MARKER else repr(canonical)
                    die(f"SKILL.md frontmatter at {entry} has a duplicate key {detail}")
                seen.add(marker)
            except TypeError:
                continue

    fields: dict[str, str] = {}
    for key in ("name", "description"):
        value = data.get(key)
        if value is None:
            die(f"SKILL.md frontmatter at {entry} is missing {key!r}")
        if not isinstance(value, str) or not value.strip():
            die(f"SKILL.md frontmatter at {entry} {key!r} must be a non-empty string")
        fields[key] = value
    return fields


def _check_entry_syntax(entry: str) -> None:
    """C2: entry is a canonical './skills/<name>' path, one component under skills/.

    Requiring the literal './skills/' prefix and a single trailing component keeps a
    declaration from reaching a skill directory through a sibling path or a symlink
    alias, so the reverse reconciliation below can trust each entry's name.
    """
    name = entry[len(SKILLS_PREFIX):] if entry.startswith(SKILLS_PREFIX) else ""
    if (
        "\\" in entry
        or not entry.startswith(SKILLS_PREFIX)
        or not name
        or "/" in name
        or name in (".", "..")
    ):
        die(f"skills entry {entry!r} must be a canonical './skills/<name>' path")
    if any(ord(ch) == 0 or 0xD800 <= ord(ch) <= 0xDFFF for ch in entry):
        # A NUL or surrogate code point would raise an uncaught ValueError or
        # UnicodeEncodeError from os.lstat on the path; reject it at the boundary.
        die(f"skills entry {entry!r} contains a NUL or surrogate character")


def _entry_name(entry: str) -> str:
    """The single skill-directory component of a validated './skills/<name>' entry."""
    return entry[len(SKILLS_PREFIX):]


def main() -> int:
    try:
        plugin_root = PLUGIN_ROOT.resolve()
    except (OSError, RuntimeError) as error:
        die(f"the plugin root could not be resolved: {error}", 3)
    skills_dir = PLUGIN_ROOT / "skills"

    manifest = load(CLAUDE_MANIFEST)  # C0
    claude_name = manifest.get("name")
    if not isinstance(claude_name, str) or not claude_name.strip():  # C0
        die("the Claude manifest 'name' is missing or not a non-empty string")

    skills = manifest.get("skills")  # C1
    if not isinstance(skills, list) or not skills:
        die("the Claude manifest has no 'skills' array")
    for i, entry in enumerate(skills):
        if not isinstance(entry, str):
            die(f"skills entry at index {i} is not a string")

    seen_entries: set[str] = set()
    for entry in skills:
        if entry in seen_entries:
            die(f"skills entry {entry!r} is declared more than once")
        seen_entries.add(entry)

    for entry in skills:
        _check_entry_syntax(entry)  # C2

    # cleanlanguage/skills itself must be a real directory: a symlink here could
    # redirect every entry out of the intended tree, and its absence means no declared
    # skill can be discovered.
    try:
        skills_info = os.lstat(skills_dir)
    except FileNotFoundError:
        die("cleanlanguage/skills does not exist but skills are declared")
    except OSError as error:
        die(f"cleanlanguage/skills could not be inspected: {error}", 3)
    if stat.S_ISLNK(skills_info.st_mode):
        die("cleanlanguage/skills must be a real directory, not a symlink")
    if not stat.S_ISDIR(skills_info.st_mode):
        die("cleanlanguage/skills is not a directory")

    for entry in skills:
        name = _entry_name(entry)
        skill_path = skills_dir / name

        # C4/C5: a real (non-symlink) skill directory directly under skills/, holding a
        # regular (non-symlink) SKILL.md. os.lstat is used because Path.is_dir/is_file
        # suppress OSErrors on some Python versions and would turn a failure into a skip.
        try:
            info = os.lstat(skill_path)
        except FileNotFoundError:
            die(f"skills directory for {entry!r} does not exist")
        except OSError as error:
            die(f"skills entry {entry!r} could not be inspected: {error}", 3)
        if stat.S_ISLNK(info.st_mode):
            die(f"skills entry {entry!r} must be a real directory, not a symlink")
        if not stat.S_ISDIR(info.st_mode):
            die(f"skills entry {entry!r} is not a directory under skills/")

        # C3 backstop: confirm the directory resolves inside the plugin root.
        try:
            if not skill_path.resolve().is_relative_to(plugin_root):
                die(f"skills entry {entry!r} resolves outside the plugin root")
        except (OSError, RuntimeError) as error:
            die(f"skills entry {entry!r} could not be resolved: {error}", 3)

        skill_md = skill_path / "SKILL.md"
        try:
            md_info = os.lstat(skill_md)
        except FileNotFoundError:
            die(f"SKILL.md is missing at {entry}/SKILL.md")
        except OSError as error:
            die(f"SKILL.md at {entry} could not be inspected: {error}", 3)
        if stat.S_ISLNK(md_info.st_mode):
            die(f"SKILL.md at {entry} must be a regular file, not a symlink")
        if not stat.S_ISREG(md_info.st_mode):
            die(f"SKILL.md is missing at {entry}/SKILL.md")

        text = read_utf8(skill_md)  # C6
        fields = parse_frontmatter(text, entry)  # C6/C7/C8

        dir_name = name  # C9 (repo policy: name == declared component, exact, no strip)
        if fields["name"] != dir_name:
            die(f"skill name {fields['name']!r} does not match its directory {dir_name!r}")

    # C10: reverse reconciliation, every skill directory on disk is declared. Entries
    # are validated './skills/<name>' forms, so the declared set is exactly those names.
    declared_names = {_entry_name(entry) for entry in skills}
    try:
        child_names = os.listdir(skills_dir)
    except OSError as error:
        die(f"cleanlanguage/skills could not be read: {error}", 3)
    for child_name in sorted(child_names):
        child = skills_dir / child_name
        try:
            child_info = os.stat(child)  # follow symlinks: a symlink-to-dir is a candidate
        except OSError as error:
            die(f"skills/{child_name} could not be inspected: {error}", 3)
        if stat.S_ISDIR(child_info.st_mode) and child_name not in declared_names:
            die(
                f"skill directory skills/{child_name} is not declared in the "
                "Claude manifest skills array"
            )

    # C11: repo policy, the eponymous skill is declared (name from the manifest).
    expected = f"./skills/{claude_name}"
    if expected not in skills:
        die(f"expected skill entry {expected!r} is not declared in the Claude manifest skills array")

    # C12: repo policy, no legacy root SKILL.md survives the relocation.
    try:
        os.lstat(LEGACY_SKILL)
        legacy_present = True
    except FileNotFoundError:
        legacy_present = False
    except OSError as error:
        die(f"legacy cleanlanguage/SKILL.md could not be inspected: {error}", 3)
    if legacy_present:
        die("legacy cleanlanguage/SKILL.md must not exist; the skill lives under skills/<name>/")

    print(
        f"check-skill-discovery: {claude_name!r} skill discovery is conformant "
        f"({len(skills)} skill(s) resolved)."
    )
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"{sys.argv[0]}: unknown argument {sys.argv[1]!r}; this check takes no argument", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
