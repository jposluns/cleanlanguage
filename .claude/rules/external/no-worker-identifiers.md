---
name: no-worker-identifiers
description: Adopter-owned rule that no worker email address, account identifier, seat label, or other third-party identifier appears on any public or potentially public surface of this repository.
---

# No worker identifiers on public surfaces

Adopter-owned, under the reserved `.claude/rules/external/` namespace (maintainer decision,
2026-11-26, fleet rule Entry 244). The vendored rules under `rules/aiqt/` and
`rules/security/` stay unedited.

No worker email address, account identifier, seat label, or other third-party identifier
may appear on any public or potentially public surface of this repository: commit messages
and trailers; pull request titles, descriptions, and comments; code, tests, fixtures, docs,
the site, release notes, and package metadata; and the names of tracked files and folders.
The maintainer's own name is no third-party identifier. 2 exemptions, each tested on a
candidate folded to lower case, so each holds in any letter case: (1) the candidate is
exactly the maintainer's own email address, which is also the security contact in
`site/.well-known/security.txt`; (2) the domain of the candidate is reserved for
documentation: its last label is `invalid`, `test`, or `example`, or it is, or ends with a
dot and then, `example.com`, `example.org`, or `example.net`. An at sign passes only when
every candidate that the scan reads at it is exempt, under either exemption, or when it lies
in a file on a line that the reviewed exact-line allowlist holds for that file. How that
applies to a shorter domain inside an address is in
`.claude/reference/no-worker-identifiers-coverage.md`. Internal channels use
a role name (for example "a claude worker") where a role will do. A fixture that needs an
address uses a reserved documentation domain, never a real account. Other email-shaped text
that names no account is no third exemption, and the scan passes it only on a reviewed line:
the exact-line allowlist in the suite, `ALLOWLIST`, holds such lines, today 1, the user
details of a URL on this site's own domain in a release-link test, whose host must stay this
site's origin; an entry for 1 file covers no other file, and an entry that no longer matches
a line of its file that holds a hit fails.

Mechanical coverage, in short (in full in `.claude/reference/no-worker-identifiers-coverage.md`):
`tools/test-no-worker-identifiers.py` scans every tracked file, the
vendored trees included, for email-shaped text outside the exemptions and the allowlisted lines,
and the whole name of every tracked path, its folder names included, with no allowlist, and it
fails the Orchestration registry workflow and `tools/run_all_checks.sh` on a hit.

Residual, in short (in full in `.claude/reference/no-worker-identifiers-coverage.md`): the scan
catches the email class only, and within it only a closed set of spellings; a seat label, a
bare account handle, or a numeric account identifier passes it, and surfaces that are not files
in this tree, such as a pull request title, description, or comment, are not reached by the
scan.

On a red run or a hit, in short (in full in `.claude/reference/no-worker-identifiers-coverage.md`):
a legitimate new third-party address that the scan catches
needs a maintainer decision; email-shaped text that is no address is reworded to a reserved
documentation domain or is added to `ALLOWLIST` after review, and a caught fixture address is
reworded to a reserved domain, as the accepted false failures in
`.claude/reference/no-worker-identifiers-coverage.md` set out.

Before you start or continue any task or work item in this repository, or any step of one, read
`.claude/reference/no-worker-identifiers-coverage.md` in full; its rules bind as if written here.
That sentence is the trigger and holds no condition; the steps that follow are examples only,
never a limit on it: for example adding, changing, or reviewing any tracked file, path, commit
message, or pull request text; adding, changing, running, reviewing, or relying on the scan, its
suite, `ALLOWLIST`, or `tools/check-pr-text.py`; handling or judging any hit, red run, or failure
of the scan, whether by rewording, allowlisting, removing, or keeping the text; choosing a fixture
address; judging whether a spelling passes; pinning an action to a version tag (the scan reads
some version tags as addresses); and acting on an identifier found in the history of a pull
request. `.claude/reference/no-worker-identifiers-coverage.md` holds the rest of this rule's
text, unchanged, and governs wherever a summary here could be read differently.
