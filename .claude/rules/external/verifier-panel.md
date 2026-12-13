---
name: verifier-panel
description: Adopter-owned practice for this project's verifier panel under fleet standard 18, with the local clause that replaces the pinned AIQT sentence 'A critical change adds a third family'.
---

# Verifier panel

Adopter-owned, under the reserved `.claude/rules/external/` namespace. **Local clause.** This
project pins AIQT pack 1.0.0 (`.aiqt/pin.toml`). Until it pins AIQT 1.1.1, fleet standard 18
(accepted 2026-12-07) replaces the sentence "A critical change adds a third
family" of the vendored rule `.claude/rules/aiqt/10-QUALI-verifier-diversity.md` and of its
core copy `.aiqt/core/rules/quali-verifier-diversity.md`, the whole sentence, its third-family
fallback included. Neither copy is edited. A critical change has two families, as every tier
has. A third family is added only for a named change whose need is recorded before its leg is
sent. Retire this clause when the project pins AIQT 1.1.1. That vendored rule also allows a
fallback, where no second model family is available, to two independent, differently primed
passes in separate clean contexts; this project reads it as the single-family fallback of
fleet standard 18: it may keep work moving in an outage and is recorded, and it never
accepts or converges a change (a decision of Maintainer Prime, 2026-12-12).

A critical change is a change to anything on the critical tier's fleet-wide list, which
fleet standard 18 sets; this project keeps no critical scope of its own (a decision of
Maintainer Prime, 2026-12-12); the vendored rule does not define the word. A
security-control review (a review of a change on that list that touches, in whole or in
part, a guard, hook, sandbox, filter, or permission check) is a review of a critical
change, and a doubtful classification counts as critical, the heavier tier when in
doubt. The critical classification adds no family and grades the change sensitive, the one
tier that fleet standard 18 names critical (sensitive). The orchestrator classifies each
item as critical or not by reading its diff, and counts a doubtful classification as
critical, with its reason recorded.

- A family is the model's vendor, taken from the observed `model=` in the leg's status header,
  never from the requested model, the route, the seat or the header's `family=` field. A
  `google/…` model run through `codex --model` is the Google family, and an `anthropic/…` model
  on an OpenRouter seat is the same family as native Claude.
- The panel is claude (Anthropic) and gemini (Google, run only as `codex --model` on
  OpenRouter), in every tier, a critical change and a security-control review included,
  unless a seat is replaced as fleet standard 18 sets. A Google-model ruling of 2026-12-12
  amends fleet standard 18: a Google leg runs `google/gemini-4-neon` or
  `google/gemini-4-carbon`; every project starts on neon; after every neon run the
  orchestrator checks it, and where it underperformed (no counted verdict, or a missed
  MEDIUM or higher within scope that another family or a later round found), the project
  default switches to carbon, reported in one line to lab_infra, which keeps the per-project
  default list; this project's reported default is `google/gemini-4-carbon`. Fleet standard
  18 is the governing text for the retry, the listed backup, the secondary pair and the
  second-family hold, as amended by the fleet family ruling of 2026-12-11, its hold when no
  claude login seat is available included (the rounds bullet below), and by the
  refused-codex-route ruling of 2026-12-12 below; this file does not restate them. A switch
  to the secondary pair is recorded with its reason and the reviewed SHA (the fleet
  coordinator's reading of fleet standard 18, 2026-12-11).
- The rounds run as the fleet family ruling of 2026-12-11, which amends fleet standard 18,
  and its gap rulings of 2026-12-12 set; until the installed fleet standards file carries
  them, this bullet states them. Round 1 runs both families, with any third family whose
  need is recorded for the change, on the pinned revision. A fix round runs claude only, on
  login seats, with the fixer and the verifier as separate fresh legs, and each carried
  finding is graded RESOLVED or NOT RESOLVED. The gate comes at the first claude round with
  no HIGH or MEDIUM finding: both families, with any third family whose need is recorded
  for the change, review the cumulative diff on that pinned head. A gate finding of MEDIUM
  or higher returns the change to fix rounds; at a second gate MEDIUM, which means MEDIUM
  or higher at the change's second gate round, the change splits under the gap rulings of
  2026-12-12 into a landable part, which lands on its own clean gate, and new items for the
  rest; a landable part whose own gate finds MEDIUM or higher splits again, follow-up fix
  rounds cover only the new items, and the 15-round cap of fleet standard 13 binds every
  part. A clean two-family round 1 is itself the gate round only when it carried every gate
  duty that applies to the change (a third family where a need for one is recorded, the blind
  refute lens on a sensitive change, the release-integrity re-derivation); otherwise a gate
  round follows; for any other change a clean round 1 is the gate. A post-convergence LOW-only
  fix runs claude only, unless it changes normative, published or false text, in which case
  both families review the delta of that fix. The ruling names the exceptions
  security-route legs, release integrity, host network work and guard decision logic
  without a round shape; as a project reading, they keep two families in every round; the
  exception normative rule text takes two families at round 1, at the gate, and on the
  delta of any post-convergence fix, with claude-only fix rounds between them. Claude
  review and fixer legs run with `--exclude-api-seats`; the second family takes team seats
  first; when no claude login seat is available, the item HOLDS. Every brief quotes
  external facts from a live source. Until the fleet merge-record check ships, the merge
  record holds both clean gate verdicts and the head SHA, written by hand.
- A third family is added only for a named change with its need recorded first, as a separate
  leg from a vendor not already seated, on the fleet model list's third-family picks (a Google
  model, which fleet standard 18 as amended above sets, or `x-ai/grok-4.7`, or Sol where that
  list says so). No standing project class or rule adds a third family.
- Both legs come back properly on the same pinned revision, except where the patch-id
  exception of fleet standard 18 applies at landing.
- A second claude review never fills a family's seat, nor does any other second review by a
  family that already holds a seat, however it is primed. A backup fills a seat only when its
  vendor differs from the vendors of the other required legs, as fleet standard 18 sets, so
  Astra may replace Sol beside Anthropic, while a same-vendor backup, such as Fable for
  Opus, adds no family. A drafting session is not a review leg, and a separate review leg
  from the drafter's family counts.
- An OpenAI-family leg (a model from the vendor OpenAI, an `openai/…` model on OpenRouter or a
  native OpenAI model on a codex seat, whatever the route; briefed and dispatched by its
  requested model and held to this by its observed `model=`) reviews only through a brief
  worded neutrally as a review for any issues to fix before release: no wording that sets it
  against the change, asks it to disprove the change, or frames the review as a security
  review. Where 1 brief would serve several families, the OpenAI-family leg gets its own
  neutral brief, and the other families may keep the review framing. A leg from another vendor
  on the codex route gets a brief that states the real scope. Fleet standard 18 sets the
  seat order for `openai/…` legs; this file does not restate it. The only security
  constraint is that no security brief goes to an OpenAI-family leg, judged by its observed
  model (a fleet ruling of 2026-12-11); a security leg is not tied to OpenRouter seats, and
  `--openrouter-seats-only` stays a routing need for a codex-route leg with an OpenRouter
  model id until the routing fix deploys.
- A leg counts, or delivers no verdict, as fleet standard 18 sets, its completion-marker,
  observed-model, delivery-check, DEGRADED, UNATTESTED, advisory and refusal-scan clauses
  included; this file does not restate that list. A fleet ruling of 2026-12-12 adds one
  exception to the DEGRADED clause: a leg degraded only with the evidence reason
  CONTROL_RECORD_IN_BODY, caused by a brief-required trailer word not declared with
  `--brief-trailer`, may be re-graded and counted after confirming
  that the body ends with the brief verdict line in a declared token followed only by that
  trailer and harness blocks, and spot-checking its cited file and line support at source,
  with the delivery id, the reason, the checks and the counted verdict recorded; every other
  DEGRADED reason needs a re-run, and `--brief-trailer` is declared on every dispatch whose
  brief asks for a closing word. A second fleet ruling of 2026-12-12 re-sends a refused
  codex-route leg, whether the router wording filter or the model refused, with the same
  brief, unchanged, to another vendor model on the codex route per fleet standard 18 (for
  example a Google model or `x-ai/grok-4.7`), within the family and security rules and the
  neutral-brief limit above, which an unchanged brief must meet before it goes to an
  OpenAI-family leg, with the refusal and the switch recorded and no rewording. The 1 addition
  here is the interim OP-6 reading below, under which a cost-cap stop is not a failed leg.
- A failed leg, of any family, is a leg that FAILED LEG in `.claude/commands/flow.md` defines as
  failed; that definition is the same for every family (a decision of Maintainer Prime). Its
  quote and leg-failure conditions bind review legs only, not seed or drafter output, whose
  cited evidence is checked at source (coordinator rulings under Maintainer Prime's
  delegation, 2026-11-15). Fleet standard 18, as amended by the fleet family ruling of
  2026-12-11, its hold when no claude login seat is available included, and by the
  refused-codex-route ruling of 2026-12-12 above, is the governing text for what follows
  every failed review leg, a required third-family leg included: the retry, the listed
  backup, the secondary pair and the second-family hold; this file does not restate them.
  This project also records each failed leg and waits between attempts.
- A required family is never dropped, for cost or for any other reason; what follows an
  unreachable model is as fleet standard 18 sets, as amended by the rulings that the
  bullets above state. The wording on dropping a family in the
  vendored rule `.claude/rules/aiqt/10-QUALI-verifier-delivery-completeness.md` and in its core
  copy `.aiqt/core/rules/quali-verifier-delivery-completeness.md` is read this way.
- Unavailable means unreachable, not unbudgeted. Interim fleet reading under open point OP-6,
  pending Maintainer Prime, not settled rule text: a cost-cap stop is not a failed leg and never moves
  the seat or reduces the families; for a spend-window cap, wait and re-send on the same model;
  for the per-request cap, trim or split the brief and re-send on the same model; neither uses
  the retry or the backup; if a brief cannot be cut under the per-request cap without dropping
  required content, hold that step and surface it, with no vendor substitution.
- A static-only (UNEXECUTED) leg counts as fleet standard 18 sets, its executable-change,
  wording-only, cheap render or link check and counting clauses included, and a static PASS
  never outweighs another counted leg's FAIL; this file restates no other of those clauses.
- A round converges only when every required family, any recorded third family included,
  reports no MEDIUM or higher finding on the same pinned revision. A partial review never
  converges. Fix rounds, the gate and a post-convergence LOW-only fix run as the rounds
  bullet above sets; a third family whose need is recorded for the change joins round 1 and
  the gate, as that bullet sets, and a third family whose recorded requirement applies to a
  fix joins every round of that fix's review that runs two families, the two-family fix
  rounds of the exceptions above and any two-family post-convergence delta included (fleet
  standard 18, read with the rounds bullet above).

`.claude/commands/flow.md` (FAILED LEG, the CODEX ROLE LIMIT and VERIFIER DIVERSITY) sets how
this applies in the `/flow` loop.
