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
in a file on a line that the reviewed exact-line allowlist holds for that file. So, off such
a line, an address passes only when each shorter domain that it holds, ending after 2 or
more letters that follow a dot, gives an exempt candidate as well: an address at
`example.com`, at `mail.example.org`, or at a name directly under `.test` passes, and 1 at
`mail.corp.example.com` is caught, since `mail.corp` is not reserved. Internal channels use
a role name (for example "a claude worker") where a role will do. A fixture that needs an
address uses a reserved documentation domain, never a real account. Other email-shaped text
that names no account is no third exemption, and the scan passes it only on a reviewed line:
the exact-line allowlist in the suite, `ALLOWLIST`, holds such lines, today 1, the user
details of a URL on this site's own domain in a release-link test, whose host must stay this
site's origin; an entry for 1 file covers no other file, and an entry that no longer matches
a line of its file that holds a hit fails.

Mechanical coverage: `tools/test-no-worker-identifiers.py` scans every tracked file, the
vendored trees included, for email-shaped text outside the exemptions and the allowlisted
lines, and scans the whole name of every tracked path, its folder names included, in the
same way with no allowlist, for a symbolic link and a submodule as for a file. It reads the
content of each tracked entry from the stored blob that the index names, through
`git ls-files --stage` and 1 `git cat-file --batch` call, never from the working copy, so no
attribute, filter, encoding, such as a `working-tree-encoding` of UTF-16LE, or state of the
working copy changes what is scanned; a tracked symbolic link is scanned by its own stored
target text, not by the file that it points to. It fails the Orchestration registry workflow
and `tools/run_all_checks.sh` on a hit. It reads every candidate address around every at
sign, so an exempt candidate cannot hide an overlapping address, and its work grows linearly
with the size of a file. Only a hit in the content of a file, or in the stored target text of
a tracked symbolic link, names a line: that failure names the file or link, the line number,
and a digest of the match. A hit in a path name names the path and
a digest of the match, and no line; a stale allowlist entry names its file, its position, and
a digest of its text, and no line; and the fail-closed failures below name no line and no
digest of a match. No failure holds the matched text or the line. A red run
prints every failure in full, 1 to a line, never through a list comparison that unittest
shortens when it is long. A path whose name holds a hit is never named: every failure for
it, the hit in its name included, names it by a digest of the path name. Any other path name
is printed with each character that is not printable, such as a line feed, a carriage return,
or the escape byte of a terminal escape sequence, and each backslash written as a backslash
escape, so each failure is 1 line and no control character of a path name reaches the CI
log. The suite takes each expected digest from a source apart from the helper that makes the
digest: a known-answer literal, an expected-digest helper that calls `hashlib` directly, or,
in 1 case, `hashlib` called in the case itself. It fails closed: a git ls-files that fails, that
cannot be started, or that lists no path, a git cat-file that fails or that cannot be
started, a reply of either that the scan cannot read, and a tracked entry whose stored blob
cannot be read, are failures, never a skip. Each such failure gives a fixed category with
only the exit code of git, the errno name or type of the error, or a fixed word: unexpected
reply for a reply that the scan cannot read, in the line git ls-files gave an unexpected
reply or git cat-file gave an unexpected reply, which names the step, and missing, not a
blob, or unexpected reply for a blob that cannot be read; never a diagnostic of git, the
message of an exception, the error text of the system, or the path of the repository or of
git. A failure of a git call names no path;
a blob that cannot be read is named as every failure names its file. So no failure
line copies an address that the scan catches, in a file or in a path name, or that such
environment text holds.

The spellings that the scan catches, the examples of spellings that pass, the residual, the
places that are not read, and the accepted false failures are generated from the case tables
of the suite into [`docs/no-worker-identifiers.md`](../../../docs/no-worker-identifiers.md),
which `test_each_mirror_holds_the_generated_section` checks byte for byte.
