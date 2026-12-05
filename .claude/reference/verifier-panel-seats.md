# Verifier panel: seats, stand-ins, failed legs, re-issues, and owed seats

This file holds text moved unchanged from the rule `.claude/rules/external/verifier-panel.md`,
which requires reading this file in full before you start or continue any task or work item in
this repository, or any step of one; its rules bind as if written in that rule, and the steps it
lists after that trigger are examples only, never a limit on it. Here, "below" points within
this file.

- The panel's families are claude, agy (gemini) as the second family in every panel except
  where gemini is genuinely unreachable and its seat goes to codex as set out below, and codex
  as the third family from the first DISCOVERY round of the QA cycle for a critical change, a
  security-control review included, and from the sixth DISCOVERY round for every other change.
  Every VERIFY round, a light item's dual-family QA run, and the first 5 DISCOVERY rounds of a
  change that is not critical have no seat for that family, so their panel is claude and the
  holder of the gemini seat, which is gemini, or codex as the stand-in set out below
  (maintainer decisions, 2026-11-15). Every VERIFY round of a critical change keeps the
  standard VERIFY panel, claude executing plus gemini static; before the sixth DISCOVERY round,
  a critical change's DISCOVERY panel is claude, codex and gemini, and its convergence needs
  all 3, with equal weight and every finding checked at source (coordinator rulings under the
  maintainer's delegation, 2026-11-15).
- A failed leg, of any family, is a leg that FAILED LEG in `.claude/commands/flow.md` defines as
  failed; that definition is the same for every family (maintainer decision, Entry 125,
  2026-11-15), and each family keeps its own re-issue terms, as set out below and in flow.md.
  Its quote and leg-failure conditions bind review legs only, not seed or drafter output, whose
  cited evidence is checked at source, and a failed claude leg is re-issued as the claude leg
  of the next round, under the same-family rule (coordinator rulings under the maintainer's
  delegation, 2026-11-15).
- When a family is genuinely unreachable, the reduction is recorded. Where that family is gemini
  and the panel has no codex seat, codex takes the gemini seat as the stand-in, through its own
  neutral brief, only while gemini is genuinely unreachable and only where the panel has no codex
  seat of its own: every VERIFY round, a light item's QA runs, and the first 5 DISCOVERY rounds
  of a change that is not critical; in a DISCOVERY round whose panel holds a codex seat, it never
  stands in and sits only in its own seat, and a genuinely unreachable gemini leaves the gemini
  seat owed on the terms below for the seat of a failed gemini leg. The seat of any other
  unreachable family goes to a reachable family that holds no seat (codex, through its own
  neutral brief); where there is none, the seat stays owed, and the step that needs it holds,
  until a leg of that family delivers a verdict, a failed leg not counting, or the item parks. A
  codex seat owed from a light item's QA runs lapses when the item is regraded, and the regraded
  item's DISCOVERY panel governs from its first DISCOVERY round (maintainer decision, Entry 98,
  2026-11-15). A gemini seat owed from those runs lapses at the regrade in the same way, and a
  light item regraded and found critical enters its first DISCOVERY round with all 3 families
  (coordinator rulings under the maintainer's delegation, 2026-11-15). A failed stand-in leg or
  owed leg is re-issued in the next round in the family of the seat it fills: for the gemini
  seat, gemini when it is reachable, with codex standing in again only while gemini is still
  genuinely unreachable and only where the panel of that next round has no seat of codex's own;
  in a DISCOVERY round whose panel holds a codex seat, it never stands in, so a failed stand-in
  leg whose next round is such a round (for a change that is not critical, a failed stand-in leg
  of the fifth DISCOVERY round) leaves the seat it fills owed on the terms below for the seat of
  a failed gemini leg. A codex stand-in leg
  re-issued in this way is the gemini seat's re-issue, not codex's own: the single re-issue of a
  codex leg binds only the codex seat, and the `ORCH_MAX_FAILOVERS=1` bound is unaffected.
- A failed gemini leg is re-issued to gemini with a slim brief that gives the file pointers and
  line ranges to read, with no count of re-issues; it is never waived and never replaced by a
  claude review. Its seat stays owed until a gemini leg delivers a verdict, a failed leg not
  counting, and the obligation ends when the item converges or parks.
