---
name: verifier-panel
description: Adopter-owned practice for this project's verifier panel, narrower than the fallback the vendored verifier-diversity rule allows, and meeting that rule's third-family clause for a critical change.
---

# Verifier panel

Adopter-owned, under the reserved `.claude/rules/external/` namespace. The vendored rule
`.claude/rules/aiqt/10-QUALI-verifier-diversity.md` stays unedited. That rule allows, and does
not require, a fallback to an extra pass by a family already on the panel where no further model
family is available; this project never uses that fallback (maintainer decision, 2026-11-14).
This rule meets that rule's clause "A critical change adds a third family": a critical change
has its third family from its first DISCOVERY round (maintainer decision, Entry 124,
2026-11-15). A critical change is a change to a security-relevant gate, a guard or hook change,
or a change to release-integrity code; a security-control review (sandbox, filter and permission
checks included) is a review of a critical change, and a doubtful classification counts as
critical, the heavier tier when in doubt (coordinator rulings under the maintainer's delegation,
2026-11-15); the vendored rule does not define the word. The clause
binds only a critical change, so nothing in this rule departs from it: a change that is not
critical has its third family from its sixth DISCOVERY round (maintainer decision, Entry 90,
2026-11-15), which the clause does not require at all. The orchestrator classifies each item as
critical or not by reading its diff, and counts a doubtful classification as critical, with its
reason recorded.

- Panel, in short (in full in `.claude/reference/verifier-panel-seats.md`): claude; agy (gemini),
  the second family in every panel, with codex as the stand-in for a genuinely unreachable
  gemini only where `.claude/reference/verifier-panel-seats.md` allows it; and codex, the
  third family, from the DISCOVERY round set above, with no seat in any VERIFY round or in a
  light item's dual-family QA run.
- A second claude review never fills a family's seat, nor does any other second review by a
  family that already holds a seat, however it is primed.
- codex reviews only through a brief worded neutrally as a review for any issues to fix before
  release: no wording that sets it against the change, asks it to disprove the change, or frames
  the review as a security review. Where 1 brief would serve several families, codex gets its own
  neutral brief, and the other families may keep the review framing.
- Failed legs, unreachable families, and owed seats, in short (in full in
  `.claude/reference/verifier-panel-seats.md`): a failed leg, of any family, is a
  leg that FAILED LEG in `.claude/commands/flow.md` defines as failed (maintainer decision, Entry
  125); the reduction for an unreachable family is recorded;
  a failed gemini leg is never waived and never replaced by a claude review; and a seat that no
  reachable family can fill stays owed, and the step that needs it holds.

Before you start or continue any task or work item in this repository, or any step of one, read
`.claude/reference/verifier-panel-seats.md` in full; its rules bind as if written here. That
sentence is the trigger and holds no condition; the steps that follow are examples only, never a
limit on it: for example grading or regrading an item, a light item included; seating,
dispatching, re-issuing, counting, judging, or recording any leg or round, whether a review,
seed, or drafter leg or a DISCOVERY, VERIFY, or dual-family QA round; seating a family or a
stand-in; recording a reduction; filling or ending a seat; checking seed or drafter output at
source; deciding a round's convergence; and holding or going ahead with a step that needs an
owed seat. `.claude/reference/verifier-panel-seats.md` holds the rest of this rule's text,
unchanged, and governs wherever a summary here could be read differently.

`.claude/commands/flow.md` (FAILED LEG, the CODEX ROLE LIMIT and VERIFIER DIVERSITY) sets how
this applies in the `/flow` loop, including where the codex leg of a security-control review is
dispatched.
