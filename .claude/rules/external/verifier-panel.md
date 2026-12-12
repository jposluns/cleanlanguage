---
name: verifier-panel
description: Adopter-owned practice for this project's verifier panel under the fleet family rule, with the local clause that records this project's departures on the gemini models from rule 18 and from the accepted model-list exception and replaces the pinned AIQT sentence 'A critical change adds a third family'.
---

# Verifier panel

Adopter-owned, under the reserved `.claude/rules/external/` namespace. **Local clause.** This
project pins AIQT pack 1.0.0 (`.aiqt/pin.toml`). Until it pins AIQT 1.1.1, the fleet family
rule (rule 18, accepted 2026-12-07) replaces the sentence "A critical change adds a third
family" of the vendored rule `.claude/rules/aiqt/10-QUALI-verifier-diversity.md` and of its
core copy `.aiqt/core/rules/quali-verifier-diversity.md`, the whole sentence, its third-family
fallback included. Neither copy is edited. A critical change has two families, as every tier
has. A third family is added only for a named change whose need is recorded before its leg is
sent. Retire this clause when the project pins AIQT 1.1.1, except the sentences below that
name `google/gemini-4-neon` or `google/gemini-4-carbon`, which record this project's
departures on the gemini models and stay as the local clause. That vendored rule also allows a
fallback to an extra pass by a family already on the panel where no further family is
available; this project never uses that fallback (maintainer decision, 2026-11-14), and under
the fleet rule no such pass accepts or converges a change. This project departs from the
sentence of rule 18 that names the gemini route, "Gemini runs only as `orch-verify codex
<prompt-file> <workdir> --model google/gemini-4-carbon --openrouter-seats-only` on
OpenRouter.": its gemini seat runs `google/gemini-4-neon`, and `google/gemini-4-carbon` fills
that seat only as a fallback with maintainer approval (maintainer decision, 2026-12-09, on
the Architect's direction of that date). Rule 18 takes the pair from the fleet model list,
including its project exceptions, and this project's pair rests on an accepted model-list
exception, accepted with `google/gemini-4-carbon` in the gemini seat, so
`google/gemini-4-neon` in that seat departs from that exception too, on the same decision.
A third-family Google leg runs `google/gemini-4-neon`, like the seat, and
`google/gemini-4-carbon` only as a fallback with maintainer approval (maintainer decision,
2026-12-11, which clarifies the decision of 2026-12-09), a departure from rule 18, which lists
`google/gemini-4-carbon`, not `google/gemini-4-neon`, as a third-family pick, without that
condition.

A critical change is a change to a security-relevant gate, a guard or hook change, or a change
to release-integrity code; a security-control review (sandbox, filter and permission checks
included) is a review of a critical change, and a doubtful classification counts as critical,
the heavier tier when in doubt (coordinator rulings under the maintainer's delegation,
2026-11-15); the vendored rule does not define the word. This is the project's own
critical-tier scope, and it adds no family. The orchestrator classifies each item as critical
or not by reading its diff, and counts a doubtful classification as critical, with its reason
recorded.

- A family is the model's vendor, taken from the observed `model=` in the leg's status header,
  never from the requested model, the route, the seat or the header's `family=` field. A
  `google/…` model run through `codex --model` is the Google family, and an `anthropic/…` model
  on an OpenRouter seat is the same family as native Claude.
- The panel is claude (Anthropic) and gemini (Google, run only as `codex --model` on
  OpenRouter), an accepted model-list exception, in every tier and every round, a critical
  change and a security-control review included, unless the backup order below replaces a
  seat. The gemini seat runs `google/gemini-4-neon`; `google/gemini-4-carbon` fills it only as
  a fallback with maintainer approval, also when a re-issue or the listed backup in the retry
  order below would select it (maintainer decision, 2026-12-09, on the Architect's direction of
  that date, a departure from rule 18 and from that exception that the local clause records).
  While that approval is missing or pending, a failed gemini leg is re-issued once on the same
  model, and only if it fails again or `google/gemini-4-neon` is unreachable does
  `google/gemini-4-carbon` count as no eligible backup for the seat: then, before the claude
  leg has delivered a counted verdict, the primary pair cannot be formed and the listed
  secondary pair replaces it on that revision, with the switch and its reason recorded with
  the reviewed SHA, and once the claude leg has delivered a counted verdict, the gemini leg
  holds until a second family delivers and no switch to the secondary pair is made on that
  revision (fleet standard 18).
- A third family is added only for a named change with its need recorded first, as a separate
  leg from a vendor not already seated, on the fleet model list's third-family picks
  (`google/gemini-4-carbon` or `x-ai/grok-4.7`, or Sol where that list says so). A Google
  third-family leg qualifies only while no Google model holds a seat; it runs
  `google/gemini-4-neon`, like the seat, and `google/gemini-4-carbon` only as a fallback with
  maintainer approval (maintainer decision, 2026-12-11, a departure from rule 18 that the local
  clause records); while that approval is missing or pending, a leg on
  `google/gemini-4-carbon` holds. No
  standing project class or rule adds a third family.
- Both legs come back properly on the same pinned revision.
- A second claude review never fills a family's seat, nor does any other second review by a
  family that already holds a seat, however it is primed. A same-vendor backup, such as Fable
  for Opus or Astra for Sol, never fills a missing family's slot. A drafting session is not a
  review leg, and a separate review leg from the drafter's family counts.
- An OpenAI-family leg (a model from the vendor OpenAI, an `openai/…` model on OpenRouter or a
  native OpenAI model on a codex seat, whatever the route; briefed and dispatched by its
  requested model and held to this by its observed `model=`) reviews only through a brief
  worded neutrally as a review for any issues to fix before release: no wording that sets it
  against the change, asks it to disprove the change, or frames the review as a security
  review. Where 1 brief would serve several families, the OpenAI-family leg gets its own
  neutral brief, and the other families may keep the review framing. A leg from another vendor
  on the codex route gets a brief that states the real scope. `openai/…` legs run on OpenRouter
  until the codex Team-seat change lands, and security codex legs always do.
- A leg counts, or delivers no verdict, as the fleet family rule sets: "A leg counts only when
  it delivers the agreed verdict line and completion marker, its header shows the observed
  model, and it passes the project's delivery checks (control block, claims check). These count
  as no verdict: empty, truncated, errored, NONZERO or systemic-empty deliveries; timed-out
  legs; capacity-busy legs; degenerate legs; legs whose content refuses or limits the review;
  and legs graded DEGRADED." "`evidence=UNATTESTED` and `advisory=true` do not stop a leg
  counting. A `refusal_scan=FAIL` flag alone does not stop a leg counting unless the delivered
  content actually refuses." The 1 addition here is the interim OP-6 reading below, under which
  a cost-cap stop is not a failed leg.
- A failed leg, of any family, is a leg that FAILED LEG in `.claude/commands/flow.md` defines as
  failed; that definition is the same for every family (a maintainer decision). Its quote and leg-failure conditions bind review legs only, not seed or drafter
  output, whose cited evidence is checked at source (coordinator rulings under the maintainer's
  delegation, 2026-11-15). One retry order binds every failed review leg, the order that the
  fleet family rule sets: "Re-issue such a leg. Change the brief first when the failure came
  from the brief." "Re-issue a failed leg on the same model once. If it fails again or the model
  is unreachable, use the listed backup for that seat. Any backup from a different vendor than
  the other counted leg counts as the second family. If the pair cannot be formed, the secondary
  pair replaces the whole primary pair on that revision." The listed backup and the secondary
  pair are those of the fleet model list. Once the other leg has delivered a counted verdict,
  the outstanding leg, if its listed backup fails, is unreachable or does not count, holds until
  a second family delivers, and no switch to the secondary pair is made on that revision (fleet
  standard 18). This project also records each failed leg and waits
  between attempts.
- A required family is never dropped, for cost or for any other reason; an unreachable model
  goes to the backup order in the bullet above. The wording on dropping a family in the
  vendored rule `.claude/rules/aiqt/10-QUALI-verifier-delivery-completeness.md` and in its core
  copy `.aiqt/core/rules/quali-verifier-delivery-completeness.md` is read this way.
- Unavailable means unreachable, not unbudgeted. Interim fleet reading under open point OP-6,
  pending the owner, not settled rule text: a cost-cap stop is not a failed leg and never moves
  the seat or reduces the families; for a spend-window cap, wait and re-send on the same model;
  for the per-request cap, trim or split the brief and re-send on the same model; neither uses
  the retry or the backup; if a brief cannot be cut under the per-request cap without dropping
  required content, hold that step and surface it, with no vendor substitution.
- Acceptance holds until a second family delivers. A family outage holds acceptance, not an
  authorized build.
- A static-only (UNEXECUTED) leg counts as a family only beside a counted leg from another
  family that executed. Its PASS never outweighs another counted leg's FAIL.
- A round converges only when every counted family, any recorded third family included, reports
  no MEDIUM or higher finding on the same pinned revision. A partial review never converges.
  Fix-diff rounds, a LOW-only fix round after convergence included, run two families scoped to
  the fix diff.

`.claude/commands/flow.md` (FAILED LEG, the CODEX ROLE LIMIT and VERIFIER DIVERSITY) sets how
this applies in the `/flow` loop.
