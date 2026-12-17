---
name: no-worker-identifiers
description: Adopter-owned rule that no worker email address, account identifier, seat label, or other third-party identifier appears on any public or potentially public surface of this repository.
---

# No worker identifiers on public surfaces

Adopter-owned, under the reserved `.claude/rules/external/` namespace (a maintainer decision
that adopts a fleet rule). The vendored rules under `rules/aiqt/` and
`rules/security/` stay unedited.

No worker email address, account identifier, seat label, or other third-party identifier
may appear on any public or potentially public surface of this repository: commit messages
and trailers; pull request titles, descriptions, and comments; code, tests, fixtures, docs,
the site, release notes, and package metadata; the names of tracked files and folders;
and the mirror and projection commits that carry the development repository's work to the
public repository, their messages and trailers, and the actor name of the identity that pushes
them.
Jeff Posluns's own name is no third-party identifier. 2 exemptions, each tested on a
candidate folded to lower case, so each holds in any letter case: (1) the candidate is
exactly Jeff Posluns's own email address, which is also the security contact in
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
the exact-line allowlist in the suite, `ALLOWLIST`, holds such lines, today 6: 1, the user
details of a URL on this site's own domain in a release-link test, whose host must stay this
site's origin; and 5 upstream authorship lines in verbatim vendored files under
`tools/vendor`, allowed by an owner decision, each bound to its own file: the author or
maintainer address line in `tools/vendor/html5lib-1.1.dist-info/METADATA`,
`tools/vendor/six-1.17.0.dist-info/METADATA`, and
`tools/vendor/webencodings-0.5.1.dist-info/METADATA`, the author line in
`tools/vendor/six.py`, and the author contact line in
`tools/vendor/webencodings-0.5.1.dist-info/metadata.json`, kept as the wheels ship them so
that each vendored file keeps the SHA256 that `tools/vendor/SHA256SUMS` records. An entry for
1 file covers no other file, and an entry that no longer matches a line of its file that
holds a hit fails. Any other third-party address, a vendored one included, needs a maintainer
decision before it may appear. Read `ALLOWLIST` and the comments on it in
`tools/test-no-worker-identifiers.py` before you add, change, or remove an entry.

Mechanical coverage: `tools/test-no-worker-identifiers.py` enforces the email class of this
rule on the stored blob of every tracked file, the vendored trees included, and on the whole
name of every tracked path, its folder names included, with no allowlist for path names. It
fails the Orchestration registry workflow and `tools/run_all_checks.sh` on a hit, and fails
closed, never with a skip. No failure holds the matched text or the line. For the
repository split, each message surface gets its own check: the mirror job, which runs
outside this tree from its own clone, is to read each mirrored commit message for the
email class under this rule's exemptions and for a barred attribution trailer, and the
projection tooling, which is to run beside this suite once its own reviewed change lands
it in this tree, is to read projection messages the same way, require the closed
template, which names no private commit, and keep the mapping from a projection commit to
its private source in a private audit record. The module
docstring of the suite holds the detail of the scan: what it reads, the closed set of
spellings that it catches and examples of spellings that pass, what each failure names, the
fail-closed failures, the full residual, and the accepted false failures with their examples.
Read that docstring in full before you change the scan, its tests, `ALLOWLIST`, or this rule;
before you judge whether the scan reads some content or catches a spelling of an address;
before you rely on a green run; and before you act on a failure of the scan.

Residual: the scan catches the email class only, and within it only the closed set of
spellings that the module docstring of the suite lists. A seat label, a bare account handle,
or a numeric account identifier passes it, because a committed pattern that names a real
label would itself publish the label; those forms rest on this rule, on the standing line
that every QA and drafting brief carries, and on any scan Maintainer Prime keeps outside the
repository. Surfaces that are not files in this tree, such as a pull request title,
description, or comment, are not reached by the scan, and `tools/check-pr-text.py` carries no
identifier pattern today. Commit messages, trailers, and push actors are also outside the
scan; the mirror and projection message checks are to read, of the identifier classes,
only the email class, and only in mirror and projection messages, and no check reads
the actor name that a public push event shows. The scan leaves some content in this tree unread, such as an edit
that is not staged; such an edit passes a local run, though CI is not affected. The scan also
passes some content that it reads, such as compressed or encoded content, and every spelling
of an address outside the closed set. A green run therefore does not show that such content
is clean: this rule still binds there. The residual in the module docstring names the places
that the scan does not read and the forms of content that it reads and passes, and the
docstring gives spellings that pass as examples only, not as a complete list. On a red run, a
checkout path that holds an address reaches the CI log, and so can a temporary folder path
that holds one. A label that leaked into the history of an older pull request and was removed
later is held for Maintainer Prime and is out of scope for this rule's enforcement.

Accepted false failures, with examples in the module docstring: a legitimate new third-party
address is caught and needs a maintainer decision; email-shaped text that is no address is
caught and is reworded to a reserved documentation domain, or is added to `ALLOWLIST` after
review; a fixture address at a reserved domain that also holds a shorter domain that is not
reserved is caught and is reworded to a reserved documentation domain with no such shorter
domain; and an action pinned to a version tag in which a dot is followed directly by 2 or
more letters, such as `v1.2.3-alpha.beta.1`, is caught unless every domain that the tag ends
is exempt.
