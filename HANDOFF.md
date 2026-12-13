# Session hand-off

This file used to carry the working state of a maintenance session. It no longer
does.

**Operational session state is machine-local and unpublished.** The backlog,
findings, decisions, and resume point live in Maintainer Prime's local store, which
is not part of this repository and is not published.

**Public release history is on the
[releases page](https://github.com/jposluns/cleanlanguage/releases).** Every
tagged release is produced by `.github/workflows/release-skill.yml`, so the
releases page records what actually shipped. From version 1.0.16 its notes are
high level, taken from `release-notes/<version>.md`, and `README.md` names it
as the release history. [`CHANGELOG.md`](CHANGELOG.md) gathers those notes in
1 file and is generated from them by `tools/build-changelog.py`, whose
`--check` mode CI runs. It normally gains the notes of a version on the pull
request that sets that version, before the release is published. That check
is not a required check, and the release workflow does not read
`CHANGELOG.md`, so a section can also be added after its release is published.

**Contributor rules live in repository guidance.** [`CLAUDE.md`](CLAUDE.md) holds
the merge and writing conventions, [`.claude/`](.claude/CLAUDE.md) holds the
session rules and adopted governance disciplines, and
[`.claude/rules/clean-language-authoring.md`](.claude/rules/clean-language-authoring.md)
holds the writing standard and its standing exceptions.

The earlier full text remains in git history at commit `647569e`.
