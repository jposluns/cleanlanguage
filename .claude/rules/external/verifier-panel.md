---
name: verifier-panel
description: Adopter-owned practice for this project's verifier panel under fleet standards 13 and 18, with the local clause on the pinned AIQT rules that say otherwise about review families.
---

# Verifier panel

Adopter-owned, under the reserved `.claude/rules/external/` namespace. **Local clause.** This
project pins AIQT pack 1.0.0 (`.aiqt/pin.toml`). Fleet standards 13 and 18, in the installed
fleet standards file, govern this project's reviews, and this file copies neither. Where the
vendored rule `.claude/rules/aiqt/10-QUALI-verifier-diversity.md` or its core copy
`.aiqt/core/rules/quali-verifier-diversity.md` says otherwise about review families, fleet
standard 18 governs, as that standard states: a second family from any vendor does not fill
the seat of Qwen, and no further pass takes the place of a required third family. Neither
copy is edited. That vendored rule also allows a fallback, where no second model family is
available, to 2 independent, differently primed passes in separate clean contexts; this
project reads it as the single-family fallback of fleet standard 18, which may keep work
moving in an outage and is recorded, and never accepts or converges a change. Review this
clause whenever the pin changes.

A critical change is a change to anything on the critical tier's fleet-wide list, which
fleet standard 18 sets; this project keeps no critical scope of its own, and the vendored
rule does not define the word. A security-control review (a review of a change on that list
that touches, in whole or in part, a guard, hook, sandbox, filter, or permission check) is a
review of a critical change, and a doubtful classification counts as critical, the heavier
tier when in doubt. The critical classification grades the change sensitive and selects its
row in the table of fleet standard 18, the stricter row where 2 fit; as a project reading,
a sandbox, filter or permission check is a security boundary of that table. The orchestrator
classifies each item as critical or not by reading its diff, and counts a doubtful
classification as critical, with its reason recorded.

- The panel is the pair of fleet standard 18, Claude and Qwen on the Sparks, in every review
  and every repair round, with the third family that the table of that standard sets for the
  kind of change and without the family that it bars. As a project rule, stricter than that
  table, its row for pure bookkeeping is not used: every change has the pair. A change whose
  row has no third family gets one only for a need recorded before its leg is sent; no
  standing project class or rule adds one.
- Fleet standard 13 sets the rounds and convergence. A repair round reviews only the fix, and
  a LOW-only correction after convergence gets one too, as fleet standard 18 sets. The fixer
  and the reviewers of its fix are separate fresh legs, and each carried finding is graded
  RESOLVED or NOT RESOLVED. A full review, the wide QA review round of fleet standard 13
  included, carries every duty that applies to the change, the blind refute lens on a
  sensitive change and the release-integrity re-derivation included.
- Fleet standard 18 is the governing text for which family a model is, which legs count and
  which deliver no verdict, a static-only leg, the re-grade of a DEGRADED leg, a refused
  codex-route leg, what follows a failed leg of the pair or of a required third family, the
  patch-id exception at landing, and the seat order of a leg of an OpenAI model; this file
  restates none of them. This project records each re-grade with the delivery id, the
  reason, the checks and the counted verdict.
- The Qwen leg runs, counts and is recorded as fleet standard 18 sets, its check of every
  graded Qwen finding at source and its report of Qwen errors included, and it reads an
  export of the pinned revision.
- Gemini runs only through the Codex client, in the `orch-verify codex` form that fleet
  standard 18 gives; that standard sets its 2 models and the check after every run of the
  starting model. This project's reported default is `google/gemini-4-carbon`.
- A leg of an OpenAI model, where the table of fleet standard 18 or a recorded need gives it
  one, has the neutral brief that the OPENAI ROLE LIMIT in `.claude/commands/flow.md` sets.
- Claude review and fixer legs run with `--exclude-api-seats`; when no claude login seat is
  available, the item HOLDS. Every brief quotes external facts from a live source. Until the
  fleet merge-record check ships, the merge record holds each counted verdict of the
  converged round and the head SHA, written by hand.
- A failed leg, of any family, is a leg that FAILED LEG in `.claude/commands/flow.md` defines
  as failed; that definition is the same for every family (a decision of Maintainer Prime),
  and it states the project's cost-cap rule once, there. Its quote and
  leg-failure conditions bind review legs only, not seed or drafter output, whose cited
  evidence is checked at source (coordinator rulings under Maintainer Prime's delegation,
  2026-11-15). This project also records each failed leg and waits between attempts.
- A required family is never dropped, for cost or for any other reason. The wording on
  dropping a family in the vendored rule
  `.claude/rules/aiqt/10-QUALI-verifier-delivery-completeness.md` and in its core copy
  `.aiqt/core/rules/quali-verifier-delivery-completeness.md` is read this way: the item waits
  for the missing leg, as fleet standard 18 sets.

`.claude/commands/flow.md` (FAILED LEG, the OPENAI ROLE LIMIT and VERIFIER DIVERSITY) sets how
this applies in the `/flow` loop.
