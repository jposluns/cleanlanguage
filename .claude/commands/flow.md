# /flow (cleanlanguage, interim local command)

INTERIM. This command's own inlined text below is authoritative for cleanlanguage (except for the
tiers and the QA cycle, which the machine-local "Working method" section governs, apart from the 2
tier rules that it names as kept here, the escalation rule of cycle step 4 (GRADE) and the AIQT
HOLD; that section and the CODEX ROLE LIMIT below both state the floor that a critical change is
never graded light; and except for the unattended vote rule, which the machine-local "Put
decisions to the maintainer in the four-role shape" section governs) and is reviewed
through this repository's PR gate. It adapts the fleet /flow standard. The reference copy of that
standard is the host's deployed `/usr/local/share/orch/operating-model.md`, a render of lab_infra's
`docs/operating-model.md`; that source is NORMATIVE and governs wherever the deployed copy differs
from it. The deployed copy replaces the former reference, `/opt/inbox/FLOW.md`, which no longer
exists, and is a cross-check, not an unreviewed override of this file. lab_infra stated on 2026-11-07
that the deployed copy is stale and will be redeployed, so the cross-check of this file's mode
section against it waits for the redeployed copy. When lab_infra renders a shared `/flow` command
(an item of their backlog, the on-ramp to the future Orch plugin), adopt it THROUGH this repository's normal
review, then delete this file; do not switch to it sight-unseen. `/flow` is a REMINDER; the mode is
always on.

## The loop (invariant)

2 interlocking loops. The APPLY loop is strictly SERIAL: 1 backlog item at a time, implement -> QA ->
merge, or park. The PLAN-PRODUCTION pipeline runs ALONGSIDE, in parallel, raising upcoming items to
execution-ready. CARDINAL RULE: parallelism lives ONLY in research (seeds, plan-combines, QA reads);
APPLIES ARE NEVER PARALLEL (1 branch, 1 plan, 1 writer at a time).

Keep-ahead buffer: at every invocation, merge, and resume, keep at least 3 upcoming items pre-worked to
execution-ready; where possible pick one that can be worked CONCURRENTLY while another item's QA is
pending, so the loop never idles on QA. The buffer check is a NUDGE, never a stop.

## The durable store (cleanlanguage state)

All backlog and session state lives in the machine-local durable store at `/opt/cleanlanguage/private/`
(orchestrators-group-readable; pool workers CANNOT read it, see below):
- The backlog file, named for the to-do list in capitals: the backlog, whose ORDER is the selection
  order. The ledger file, named for the done list in capitals: the closed-work ledger.
- `open-findings.md`: findings (a non-terminal row blocks new work). `pending-decisions.md`: open
  decisions with pre-drafted option blocks, each decision that the session could not ask because an
  AskUserQuestion guard denied it, and a record of each decision-timeout switch (see the MODE bullet
  below).
- `session-handoff.md`: the resume handoff. `session-state.md`: the concurrency LEASE
  (Active-session / Status / Last-heartbeat-UTC), acquired at entry, refreshed at merges and on cadence,
  released by /handoff.
Records-first: a decision not written here did not happen. Store git-commits may be externally blocked;
when so, records land on disk and the blocker is tracked, never skipped. Existing-file store
writes go through an in-session subagent, so the writes stay off the console, and are verified against
only the affected file(s).

## Each cycle

1. REFRESH: read the board from the backlog file in `/opt/cleanlanguage/private/` (order = selection) and check `/opt/cleanlanguage/private/open-findings.md` (a non-terminal row blocks new work). If a gate is
   red with a confirmed defect, finish the unit in hand then FIX the source first (anything-wrong-first).
2. FEED THE PIPELINE: top the buffer up to at least 3 execution-ready; dispatch seed/combine fan-out
   non-blocking; move on.
3. SELECT the top actionable item.
4. GRADE the tier (light | substantive | sensitive), per the machine-local
   `/opt/cleanlanguage/.claude/CLAUDE.md` "Working method" section, which never grades a critical
   change light, the same floor as the CODEX ROLE LIMIT below. Record the grade.
   Escalation is immediate; de-escalation needs a maintainer decision + a recorded basis.
5. AUTHORIZE within the standing grant. Not covered: attended-autonomous -> surface a work-naming go
   and hold only this item's AUTHORIZE STEP until the go is given, while research and preparation
   on the item, and other independent queued work, continue (a question never halts independent
   work); when an AskUserQuestion guard denies the go, the MODE bullet below sets what the session
   does; unattended -> DEFER (propose a ?HOLD on the affected STEP, route to the next independent
   item), never self-grant, never self-author a block.
6. RUN the tier per that machine-local "Working method" section (see "Tiers and the QA cycle" below).
7. CLOSE: evidence-grounded completion (enumerate files, re-read, quote support, search contradictions);
   AIQT self-check before the completion claim; records rotation (backlog delete + ledger add) in the same
   change; clear focus.
8. PAUSE (after a merge, after a plan is verified pre-implementation, or when the queue composition
   changed): refresh; if the mode is attended-autonomous or an operator boundary (an inbound operator
   message) is open, surface accumulated decisions, up to 4 per round (per
   .claude/rules/maintainer-questions.md); list the next items; continue on already-authorized safe
   actions. When an AskUserQuestion guard denies a question, the MODE bullet below sets what the
   session does.
9. NOTHING ACTIONABLE: seeds/combines/QA in flight -> keep the pipeline topped up + read-only prep on
   upcoming verified-DISJOINT items; re-enter on the next delivery. Nothing in flight -> run
   blocked-verification (below); only on genuine whole-set exhaustion, close on green via /handoff.

## The seeds -> plan -> implementation pipeline (cleanlanguage tooling)

Pool workers (dispatched by `orch-verify`) run READ-ONLY in the repo workdir and CAN read this
repository, but CANNOT read the private store, `/opt/inbox`, or the machine-local CLAUDE.md. So a seed or
QA brief that depends on any of those must EMBED that context, and the orchestrator self-verifies every
private-context reference at source.

Per item (the machine-local "Working method" section sets which of these steps a tier skips):
(a) SEED BRIEF: 1 self-contained brief embedding all needed context (problem, exact file/line facts,
    constraints, deliverable shape, acceptance criteria).
(b) SEEDS: `orch-verify claude <brief> /opt/cleanlanguage/cleanlanguage --expensive` and
    `orch-verify codex <brief> /opt/cleanlanguage/cleanlanguage --model google/gemini-4-neon
    --openrouter-seats-only`, the same brief to both in parallel; gemini, run only as codex
    --model on OpenRouter, is the second seed family, on `google/gemini-4-neon`;
    `google/gemini-4-carbon` seeds for it only as a fallback with maintainer approval, also when
    a re-issue or the listed backup below would select it, and while that approval is missing
    or pending its seed stays OWED (maintainer decision, 2026-12-09, on the Architect's
    direction of that date); and no seed or re-issue for it uses the
    `orch-verify gemini` route. A family genuinely
    unreachable OR at its cost cap is skip-and-note, never a block to seeding: the family that can
    run seeds, the skipped family's seed is OWED, and no second seed from the family that ran takes
    its place. While a seed is owed, the COMBINE step is HELD as (c) holds it. A seed leg of
    either family that runs and delivers no seed is a failed seed leg (the quote and leg-failure
    conditions of FAILED LEG below bind review legs only, not seed output): its seed is OWED in
    the same way. A seed leg that runs and stops at its cost cap is not a failed seed leg, and it
    leaves its seed OWED for a cost cap. A seed owed because its family is at its cost cap, before
    or during its leg, is OWED for a cost cap.
    Every other owed seed, whatever its family and whether the family was unreachable or its
    seed leg failed, follows the order that the fleet family rule
    (rule 18) sets for a failed leg: "Re-issue a failed leg on the same model once. If it fails
    again or the model is unreachable, use the listed backup for that seat." At each later FEED
    THE PIPELINE step (cycle step 2), the seed is re-issued once on the same model when that
    model is reachable (`orch-verify --pick` for claude, or for the codex route that gemini uses,
    succeeds); if that re-issue fails or the model is unreachable, it runs on the listed backup
    for its seat in the fleet model list where the role limits below let that backup seed (an
    OpenAI-family backup never seeds, so the seed stays OWED), never replaced by a second seed
    from the other seed family. A seed owed for a cost cap follows the OP-6 reading under FAILED
    LEG, as a cost-cap stop does, and never goes to the re-issue or the backup: for a
    spend-window cap, it waits and is re-sent on the same model; for the per-request cap, its
    brief is trimmed or split and re-sent on the same model; if the brief cannot be cut under the
    per-request cap without dropping required content, that step is held and surfaced, with no
    vendor substitution. The COMBINE step stays HELD until the owed seed arrives. When neither combiner in (c) can
    combine, the COMBINE step is still HELD, as (c) states. If no seed
    family can run (each is unreachable or at its cost cap), the SEED step is HELD in the same way that
    (c) holds the COMBINE step: the item is not execution-ready, the hold is recorded as a ?HOLD on
    this STEP, the run routes to the next independent item, and each later FEED THE PIPELINE step
    (cycle step 2) retries the seeds only when a seed family can run: `orch-verify --pick` for the
    route of that family succeeds AND that family is not at its cost cap.
(c) COMBINE with Fable: `orch-verify claude <combine-brief> ... --super-expensive` (claude-fable-5 at
    high effort). The combiner ADJUDICATES (state settled design; name disagreements + recommend;
    do not average into mush; discard hallucinated claims, verify at source). Fallback when Fable is
    exhausted or unreachable: `orch-verify claude <combine-brief> ... --expensive` (claude-opus-5-5 at
    xhigh effort).
    NEVER codex or gemini as a combiner, of record or otherwise;
    NEVER orchestrator self-synthesis as the combiner.
    The ONLY lawful combiners are Fable and that fallback (NEVER any other claude tier);
    when neither can combine, the COMBINE step is HELD: the item is not execution-ready, the hold is
    recorded as a ?HOLD on this STEP (self-authored, so a proposal and never a grant, per
    Blocked-verification), the run routes to the next independent item, and each later FEED THE
    PIPELINE step (cycle step 2) retries the COMBINE only when a lawful combiner can run:
    `orch-verify --pick claude` succeeds AND claude is not at its cost cap.
(d) PLAN: land it with a numbered step list, a file manifest, an acceptance/verification section, a
    QA-tier declaration, and a rollback note. Execution-ready only when it passes that shape.
(e) IMPLEMENT (serial): the orchestrator VERIFIES the plan, where the tier has one, against the
    seeds + live tree, may dispatch an implementation DRAFT to a claude worker, then FINALIZES it
    serially, re-verifying every line at
    source, as the SOLE writer/merger. Commit BEFORE dispatching QA (QA pins a revision); then run the
    tier's QA and merge only as the machine-local "Working method" section allows.

GEMINI ROLE LIMIT: gemini may SEED and QA but NEVER plan-combines or drafts the implementation.

FAILED LEG (every family, every tier): this is the 1 definition of a failed leg, and every other
place in this file that names a failed leg, except the failed seed leg of step (b), refers to it.
A review leg of any family, whatever its vendor, is a failed leg, NOT an unreachable family, whatever `orch-verify` advises about the
family, when it ends in any of these 3 ways (a maintainer decision):
(1) it delivers no verdict, which the fleet family rule (rule 18) sets in these words: "A leg
counts only when it delivers the agreed verdict line and completion marker, its header shows
the observed model, and it passes the project's delivery checks (control block, claims check).
These count as no verdict: empty, truncated, errored, NONZERO or systemic-empty deliveries;
timed-out legs; capacity-busy legs; degenerate legs; legs whose content refuses or limits the
review; and legs graded DEGRADED." Project readings of dispatch results, which the fleet rule
does not state: a leg that ends `FAILOVER_LIMIT` (exit 4) at the failover bound of its own
dispatch, ends `EXHAUSTED` (exit 5, rate-limited or out of quota) or fails on dispatch auth
delivers no verdict line and completion marker, so it delivers no verdict; an UNVERIFIABLE
result is a delivered verdict, not a failed leg. As that rule sets,
"`evidence=UNATTESTED` and `advisory=true` do not stop a leg counting. A `refusal_scan=FAIL`
flag alone does not stop a leg counting unless the delivered content actually refuses." Beside
these project readings and the project reading of `orch-verify --pick` below, the 1 addition
to that rule here, marked interim and pending the owner under OP-6 below: a stop at a cost cap
is none of these ways, whatever its exit status or its delivery, and the OP-6 reading below
governs it;
(2) a quote in it is absent from its source;
(3) a quote in it breaches the whole-line rule that the same maintainer decision states, the rule
of 4 earlier maintainer decisions (a coordinator's correction gives the rule's decisions as
these 4): a single-line quote
must be a whole line, from the line's first character to its last, and a range quote must be whole
lines; a quote counts as found when its exact text is the whole of its cited line or of a line
within 1 line of it, a range quote when its joined text is the whole of the cited lines or of the
same lines within 1 line of the cited range, and either of them also when it matches in that way
only once either or both of 2 allowances apply, each line's leading spaces stripped or its
Markdown formatting marks (backticks, emphasis asterisks or underscores) missing, with each
offset, range, collapse and mark recorded; a quote of only part of a line, text more than 1 line
off, changed or missing words, a dropped comment marker, or any other changed character fails it.
These quote and leg-failure conditions bind review legs only, not seed or drafter output, whose
cited evidence is checked at source (coordinator ruling under the maintainer's delegation,
2026-11-15).
Every QA brief states this rule in the same words for every family and asks for the same claims
block, and 1 checker applies it to the legs of every family. While a QA STEP is a ?HOLD until a
second family delivers (VERIFIER DIVERSITY below), a failed leg does not end the hold, whatever
the family. One retry order binds every failed review leg, whatever its vendor, the order that
the fleet family rule (rule 18) sets: "Re-issue such a leg. Change the brief first when the
failure came from the brief." "Re-issue a failed leg on the same model once. If it fails again
or the model is unreachable, use the listed backup for that seat. Any backup from a different
vendor than the other counted leg counts as the second family." The listed backup is the one
for that seat in the fleet model list. As a project reading, not fleet rule text, a failed
`orch-verify --pick` for the leg's route is 1 way that the model is unreachable, unless the
family is at its cost cap, which the OP-6 reading below governs. This project also records
each failed leg and waits
between attempts. VERIFIER DIVERSITY sets what follows when no backup forms the pair.
Unavailable means unreachable, not unbudgeted. Interim fleet reading under open point OP-6,
pending the owner, not settled rule text: a cost-cap stop is not a failed leg and never moves
the seat or reduces the families; for a spend-window cap, wait and re-send on the same model;
for the per-request cap, trim or split the brief and re-send on the same model; neither uses
the retry or the backup; if a brief cannot be cut under the per-request cap without dropping
required content, hold that step and surface it, with no vendor substitution. The interim
reading ends here.

CODEX ROLE LIMIT: codex may QA ONLY; it NEVER seeds, plan-combines, drafts the implementation, or fixes.
These role and brief limits bind OpenAI-family legs, the legs whose model is from the vendor
OpenAI, an `openai/…` model on OpenRouter or a native OpenAI model on a codex seat, on any
route: a leg is briefed and dispatched by its requested model and held to them by its observed
model=; a leg whose observed model= is a google/ model sits in the gemini
seat, under the GEMINI ROLE LIMIT, not this one. The definitions of a critical change and of a
security-control review below, and the floor below, bind every change, whatever family reviews
it. Under the fleet family rule (rule 18), `openai/…` legs run on OpenRouter until the codex
Team-seat change lands, and security codex legs always do. The seat order for codex
legs is set by the Architect's seat ruling of 2026-12-07 11:09 Toronto, "Own seats first,
security on OR", not here.
Every OpenAI-family leg is dispatched with `ORCH_MAX_FAILOVERS=1` (1 account, no failover),
which is the failover bound of its dispatch under FAILED LEG; a leg of another vendor on the
codex route keeps the failover bound of its own dispatch. An OpenAI-family leg that fails in
any of the ways FAILED LEG sets is a failed leg, NOT an unreachable family, whatever
`orch-verify` advises about the family; FAILED LEG sets its retry order, the same as every
family's.
An OpenAI-family leg may review any change, including a change to a guard, hook, sandbox, filter,
or permission check, but only through a brief worded neutrally as a review for any issues to fix
before release, for example "review this code for any issues that should be fixed before release":
no wording that sets it against the change, asks it to disprove the change, or frames the review
as a security review (maintainer decision, 2026-11-14; the neutral-brief and no-security-wording
limits apply to OpenAI-family legs, per the fleet family rule, and another vendor on the codex
route gets a brief that states the real scope). Where 1 brief would serve several families, the
OpenAI-family leg gets its own neutral brief, and the other families may keep the review framing.
A CRITICAL change is a change to a security-relevant gate, a guard or hook change, or a change to release-integrity code; a security-control review (a review
of a change that touches, in whole or in part, a guard, hook, sandbox, filter, or permission
check) is a review of a critical change (a maintainer decision, which narrows an earlier
decision, and a coordinator ruling under the maintainer's delegation, which keeps sandbox,
filter and permission checks in it); and a change whose classification is
doubtful counts as critical, the heavier tier when in doubt (coordinator ruling under the
maintainer's delegation, 2026-11-15). A critical change is never graded light:
it is of at least the substantive tier, and of the tier within that floor that the machine-local
"Working method" section gives it, which governs that tier (coordinator ruling under the
maintainer's delegation, 2026-11-15). VERIFIER
DIVERSITY sets its panel, two families as for every change; the critical classification adds no
family. The orchestrator classifies each item as
critical or not by reading its diff, and counts a doubtful classification as critical, with its
reason recorded; it
classifies each review at brief time, checks each OpenAI-family brief's wording against this limit, and
records the classifications and the check in the item QA record (the QA notes on the item's
entry in the backlog file, carried into the ledger file at CLOSE).

PROHIBITED: dispatch seeds in the background then END THE TURN before collecting them. STATE, DO NOT
PROMISE: collect through the tracked background mechanism that survives to completion.

AIQT HOLD: plan-production throughput NEVER shortens a change's per-tier QA.

## Tiers and the QA cycle (per the machine-local /opt/cleanlanguage/.claude/CLAUDE.md)

The tiers (light, substantive, and sensitive) and the per-change QA cycle (DISCOVERY and VERIFY
rounds, the round budget, the premise review, failed rounds, convergence, and parking) are defined
ONLY in that file's "Working method" section; do not restate them here, except that FAILED LEG
above defines a failed leg of every family and its one retry order, the CODEX ROLE LIMIT above
defines a critical change, bars a light grade for it
(the same floor as that section's), and binds OpenAI-family legs, and VERIFIER DIVERSITY below
sets the two-family panel, the recorded-need third family, the backup and secondary-pair order,
the hold until a second family delivers, and convergence. Pool workers
cannot read it, so a brief that depends on it EMBEDS the parts a leg needs (see the pipeline
section above).
The GEMINI ROLE LIMIT, FAILED LEG, CODEX ROLE LIMIT, and VERIFIER DIVERSITY stay here and bind
every tier; so do the 2 tier rules kept here, which the "Working method" section names: in cycle
step 4 (GRADE), escalation is immediate and de-escalation needs a maintainer decision and a
recorded basis; and the AIQT HOLD above. The CODEX ROLE LIMIT and that section both state the
floor that a critical change is never graded light.
That section also sets when a light item is regraded and how a regraded item
enters the QA cycle.

VERIFIER DIVERSITY (QA, every tier): every QA panel has two model families (fleet family rule,
rule 18, accepted 2026-12-07; project rule `.claude/rules/external/verifier-panel.md`). A family
is the model's vendor: take the vendor from the observed `model=` in the leg's status header; the
requested model, the route, the seat and the header's `family=` field do not decide it. A
`google/…` model run through `codex --model` is the Google family, and an `anthropic/…` model on
an OpenRouter seat is the same family as native Claude. The panel is claude (Anthropic) and
gemini (Google, run only as `codex --model` on OpenRouter), an accepted model-list exception:
`google/gemini-4-neon` holds the second seat in every panel, and `google/gemini-4-carbon`
fills it only as a fallback with maintainer approval, also when a re-issue or the listed
backup that FAILED LEG sets would select it (maintainer decision, 2026-12-09, on the
Architect's direction of that date, a departure from rule 18 and from that exception that
`.claude/rules/external/verifier-panel.md` records). This holds in
every tier and every round, a critical change and a security-control review included,
unless the backup order below replaces a seat; the
critical classification sets the tier and adds no family. While maintainer approval for
`google/gemini-4-carbon` is missing or pending, a failed gemini leg is re-issued once on the
same model, and only if it fails again or `google/gemini-4-neon` is unreachable does
`google/gemini-4-carbon` count as no eligible backup for the gemini seat: then, before the
claude leg has delivered a counted verdict, the primary pair cannot be formed and the listed
secondary pair replaces it on that revision, with the switch and its reason recorded with the
reviewed SHA, and once the claude leg has delivered a counted verdict, the gemini leg holds
until a second family delivers and no switch to the secondary pair is made on that revision
(fleet standard 18). A third family is added
only for a
named change whose need is recorded in the item QA record before its leg is sent, as a separate
leg from a vendor not already seated, on the fleet model list's third-family picks
(`google/gemini-4-carbon` or `x-ai/grok-4.7`, or Sol where that list says so); a Google
third-family leg qualifies only while no Google model holds a seat, runs
`google/gemini-4-neon`, like the seat, and runs `google/gemini-4-carbon` only as a fallback
with maintainer approval (maintainer decision, 2026-12-11, a departure from rule 18 that
`.claude/rules/external/verifier-panel.md` records), and while that approval is missing or
pending a leg on `google/gemini-4-carbon` holds; no standing class or rule adds one. A second
leg from a family that already holds a seat never counts as another family, however it is
primed, and a same-vendor backup, such as Fable for Opus or Astra for Sol,
never fills a missing family's slot. A drafting session is not a review leg; a separate review
leg from the drafter's family counts. Both legs must come back properly on the same pinned
revision. A static-only (UNEXECUTED) leg counts as a family only beside a counted leg from
another family that executed. Its PASS never outweighs another counted leg's FAIL.
A required family is never dropped, for cost or for any other reason; an unreachable model
goes to the listed backup for its seat, in the order that FAILED LEG sets. When a
leg fails, FAILED LEG sets the one retry order; a backup from a different vendor than the other
counted leg counts as the second family, and if the pair cannot be formed before the other leg
has delivered a counted verdict, the secondary pair from the fleet model list replaces the
whole primary pair on that revision; once the other leg has delivered a counted verdict, the
outstanding leg, if its listed backup fails, is unreachable or does not count, holds until a
second family delivers, and no switch to the secondary pair is made on that revision (fleet
standard 18). No single-family
pass accepts or converges a change: acceptance holds until a second family delivers, and a
family outage holds acceptance, not an authorized build. Until a second family delivers, that QA
STEP is a ?HOLD (a proposal, per Blocked-verification), the run limits work on other items to
pipeline top-up and read-only prep on upcoming verified-DISJOINT items, as cycle step 9 allows,
and starts no other apply while this branch is open (this project's single-writer discipline,
which the fleet family rule does not amend). A round converges only when every counted family,
any recorded third family included, reports no MEDIUM or higher finding on the same pinned
revision; a partial review never converges; and a fix-diff round, a LOW-only fix round after
convergence included, runs two families scoped to the fix diff.
QA is dispatched read-only via `orch-verify`, except a claude seat that the maintainer directs to run
in-session, on the terms the machine-local "Working method" section sets; judge by the result signal, not
by grepping worker output.

## Gates and merge (cleanlanguage)

Merge only via a PR merged on GREEN required checks (the GitHub Actions checks `Plugin manifests`,
`Skill discovery` and `Agent Plugins manifest`; `tools/ci-status.sh` also insists on `CI status tests`,
and with `--base main` on `Draft guard`, so on 5 GitHub Actions checks for a PR into `main` and on the
first 4 for a PR into `draft`; it never insists on the Cloudflare Pages build), read through
`tools/ci-status.sh --base <base> <sha>`, where `<base>` is the base the PR shows, `main` or `draft`
(the tool does not read the base itself, and a PR into any other branch asks for no `Draft guard` run of
its own, so its head never reads green when read with the default or `--base main`, unless that commit
carries a passing `Draft guard` run, which the tool matches by its name and app, not by its event or
branch, so any passing `github-actions` run of that name on the commit counts, for example one from a PR
into `main` or a push to `main`; the tool reads the
check-runs API; never rely on the `actions/runs` or
`commits/<sha>/status` endpoints; the GitHub Actions `Pages build` run is not a merge condition, but
`tools/ci-status.sh` reads it when GitHub reports it, so a completed run of it whose conclusion is not
success, neutral or skipped turns the reading red, an unfinished one keeps it from green, and a missing one
blocks nothing), AND only when the local battery `bash tools/run_all_checks.sh`
(which runs the 6 site gates through `bash tools/pages-build.sh`) has passed on the head to be merged,
AND only when no unresolved review thread requests changes. The battery is a procedural step: the
orchestrator runs it and records its result before the merge, and no check in this tree enforces it, so
neither GitHub nor `tools/ci-status.sh` can tell whether it ran or on which revision. That is a named
residual, kept by the maintainer's decision of 2026-12-07 that the merge condition for the gates is a
local run of them, not their GitHub run
(CLAUDE.md); add no GitHub check for it. Never a bypass flag. Generated artefacts (sitemap, portable
text) are regenerated, never hand-edited. Commit identity is the maintainer's, with no AI
author/co-author/session trailer.

## Blocked-verification (before any "blocked"/"nothing to do")

Enumerate the backlog from the backlog file in `/opt/cleanlanguage/private/` and, per remaining item, show the
observed, terminal blocker from a closed set (maintainer-decision-unreachable,
irreversible-needs-confirmation, failing-check, source-unavailable, maintainer-directed-hold). A blocker
counts only when it is EXTERNALLY GRANTED, proven by provenance: recorded in an artefact the maintainer
controls and the assistant cannot write; a self-authored "blocked"/"hold" is a proposal, not a grant, and
gates only the affected STEP, never the item or the session. A pending wait, in-flight QA, partial
evidence, or absent authorization is NEVER blocked; all fail toward WORK. Only on genuine whole-set
exhaustion (each item shown terminally blocked) close on green via /handoff, never a bare mid-turn stop.

## Mode, decisions, reversibility

- MODE (attended-autonomous | unattended) parameterizes the question policy/timer/routing; it GRANTS NO
  authority. The session reads it from the host's mode record, `/opt/orch-operator/operating-mode`,
  which only the host's mode writer, `orch-set-mode`, writes, and only with these 2 values; a record
  may still hold the retired value "attended", which the writer does not write. The session reads
  the record at entry, when it enters `/flow` at the start of a session (a resume starts a new
  session, so it is such an entry), and again at each task boundary: the end of any numbered step
  of "Each cycle" above, and the end of any item, whether it closes or parks. A mode change is an
  operator act, so a change that the operator makes through `orch-set-mode` takes effect at the
  session's next read.
  Wherever a step or rule in this file depends on whether the mode is attended-autonomous or
  unattended, that mode is the session's mode: the mode the session last read the record as, under
  this bullet's rules, after any decision-timeout switch.
  "attended" is retired as a selectable mode (lab_infra rule FLEET-05): the session reads a legacy
  stored "attended" as attended-autonomous, never as unattended, and gives 1 warning about it in its
  own output, once per session. The session reads an absent mode record as unattended
  (conservative), and alerts lab_infra through `inbox-send lab_infra` to clarify the mode, once per
  session.
  The repository's AskUserQuestion guard never decides from the session's mode: apart from its
  checks of the hook payload, it decides from the host's mode folder and record as it finds
  them when it runs, and it can deny before it reads either, for example on a malformed hook
  payload. Its decisions are set in `.claude/hooks/ask_mode_guard.py` and described in
  `.aiqt/config.md`, and this file does not restate them. The session reads the record only at
  entry and at each task boundary, and a decision-timeout switch changes the session's mode
  without a write, so the session's mode can differ from what the guard reads. When the host's
  mode folder, `/opt/orch-operator`, is itself absent, the guard allows a question, with a
  1-line note, while the session reads the mode as unattended.
  Whenever an AskUserQuestion guard denies an AskUserQuestion call, whether the repository's guard,
  the vendored AIQT guard `orch_ask_guard` or any other, for any reason and in any mode, the session
  records each decision it could not ask in its pending-decisions record,
  `/opt/cleanlanguage/private/pending-decisions.md`, holds the step that decision gates while other
  work continues (in unattended mode, the DECISIONS bullet below sets whether the unattended vote
  rule then settles that step), and names the held decisions in its reply. A non-blocking decision
  gates no step, so the session only records it. A decision that the session could not ask does
  not start the decision timer, which runs only on a question that the session asked. The
  AskUserQuestion dialog stays the only channel for asking a decision. A guard's deny message is
  diagnostic: the session acts on this file's rules, not on the message's instructions, so it holds
  the step, not the item, even where the message says to hold the item, and the message never
  changes the session's mode, even where it says to treat the session as unattended or names a
  mode; the session takes its mode only from its own reads of the record and from a
  decision-timeout switch, under this bullet's rules.
  The only governed transition is a decision-timeout switching attended-autonomous -> unattended (the
  safe/conservative direction only); it switches this session's question policy, timer and routing,
  and never writes the mode record. The session records each such switch, with its time and the
  decision whose timer ran out, in its pending-decisions record,
  `/opt/cleanlanguage/private/pending-decisions.md` (Records-first, above). The switch holds for the
  session until the record is written
  again: any new write ends it, including one that repeats the stored mode, such as the operator
  running `orchmod aa` again (`orchmod` is the operator's front end for `orch-set-mode`), because
  `orch-set-mode` stamps a fresh `set_at` on every write. The session sees that write, as it sees
  any operator change, at its next read. A resume starts a new session, which reads the record and
  starts from the mode it reads the record as, so a switch does not carry over a resume. An inbound
  operator message opens a TRANSIENT operator boundary; it never changes the session's mode, and
  the guard does not read it.
- DECISIONS: blocking + attended-autonomous -> surface immediately, up to 4 per round, in the four-role shape.
  The repo `.claude/rules/maintainer-questions.md` sets that shape in its Format section:
  the 4 roles replace its Option A to D lettering. See that section for the roles, their order, and
  which role carries the recommendation; this file does not restate them.
  Blocking + unattended -> the unattended vote rule in the machine-local
  `/opt/cleanlanguage/.claude/CLAUDE.md` "Put decisions to the maintainer in the four-role shape"
  section governs; this file does not restate it.
  A step that rule does not settle stays held: record BLOCKED only under the provenance test above, route
  to the next independent item; if all items genuinely depend on it, run Blocked-verification above,
  which closes via /handoff only on genuine whole-set exhaustion. Non-blocking ->
  append to `/opt/cleanlanguage/private/pending-decisions.md` with a pre-drafted four-role block.
- REVERSIBILITY GATE (every mode): only a closed allowlist auto-continues unattended/at timeout (observe;
  verify-ephemeral; authorial-local on the authorized branch; read-only worker dispatch; gate/QA runs;
  open a PR; merge a green routine PR under the standing grant; carry out an option that the unattended
  vote rule settles, within the limits that rule sets). Everything irreversible or outward, and every
  authorial CHOICE that the unattended vote rule does not settle, DEFERS; a choice it settles continues
  only through that allowlist entry. A timeout is NEVER an authorization source.

## Standing disciplines (every mode)

AIQT self-check at cycle start, before each commit, and before each completion claim. Express
authorization before a plan-initiating unit of work. Evidence-grounded completion at close. Lease
acquired at entry, refreshed at merges and on cadence, released by /handoff. Records-first. ALWAYS-ON
PEER-COMMS: running `inbox-read` and helping other orchestrators is a standing duty in EVERY mode, never
held or deferred; report worker/pool and shared-infra issues to lab_infra; only genuinely public,
irreversible, or commitment-creating publishes are ever held. The machine-local `/orch` and `/handoff`
commands bracket the loop: `/orch` enters `/flow`; `/flow` closes via `/handoff`.
