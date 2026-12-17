# /flow (cleanlanguage, interim local command)

INTERIM. This command's own inlined text below is authoritative for cleanlanguage, under the fleet
standards as this paragraph sets out below (except for the
tiers and the QA cycle, which the machine-local "Working method" section governs, apart from the 2
tier rules that it names as kept here, the escalation rule of cycle step 4 (GRADE) and the AIQT
HOLD; that section and the CODEX ROLE LIMIT below both state the floor that a critical change is
never graded light, and the CODEX ROLE LIMIT grades it sensitive) and is reviewed
through this repository's PR gate. It adapts the fleet /flow standard. The fleet standards
govern this project by default: a departure from one stands only while the fleet register
records it (the local merge battery under Gates and merge below is one), and a later fleet
ruling governs over the installed standard text until that text carries it. Beside the 2 tier
rules, the GEMINI ROLE LIMIT, FAILED LEG, the CODEX ROLE LIMIT and VERIFIER DIVERSITY below
also stay local and bind every tier. The reference copy of the fleet /flow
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

2 interlocking loops. Work runs in parallel by default, and small, related changes are batched
into one pull request (fleet standard 2). The APPLY loop runs in series, 1 backlog item, or
1 batch of small related items, at a time, implement -> QA -> merge, or park, for this
stated reason, as standard 2 asks: 1 branch, 1 plan and 1 writer at a time keep merges and
records conflict-free in a one-maintainer repository. The PLAN-PRODUCTION pipeline runs
ALONGSIDE, in parallel, raising upcoming items to execution-ready; research (seeds,
plan-combines, QA reads) also runs in parallel.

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
Records-first: records are kept current as fleet standard 7 sets; a decision or state change
not written here did not happen. Store git-commits may be externally blocked; when so, records land
on disk and the blocker is tracked, never skipped.

## Each cycle

1. REFRESH: read the board from the backlog file in `/opt/cleanlanguage/private/` (order = selection) and check `/opt/cleanlanguage/private/open-findings.md` (a non-terminal row blocks new work). If a gate is
   red with a confirmed defect, finish the unit in hand then FIX the source first (anything-wrong-first).
2. FEED THE PIPELINE: top the buffer up to at least 3 execution-ready; dispatch seed/combine fan-out
   non-blocking; move on.
3. SELECT the top actionable item.
4. GRADE the tier (light | substantive | sensitive), per the machine-local
   `/opt/cleanlanguage/.claude/CLAUDE.md` "Working method" section, which never grades a critical
   change light; the CODEX ROLE LIMIT below further grades a critical change sensitive, and
   the heavier rule governs. Record the grade.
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
   .claude/rules/maintainer-questions.md and the DECISIONS bullet below, the fleet standard 16
   quorum rule for a code-related question included); list the next items; continue on already-authorized safe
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
    `orch-verify codex <brief> /opt/cleanlanguage/cleanlanguage --model <google-model>
    --openrouter-seats-only`, the same brief to both in parallel; gemini, run only as codex
    --model on OpenRouter, is the second seed family; fleet standard 18,
    as amended by the Google-model ruling of 2026-12-12 that the project verifier-panel rule
    states, sets which Google model it runs as `<google-model>`; and no
    seed or re-issue for it uses the `orch-verify gemini` route. A family genuinely
    unreachable OR at its cost cap is skip-and-note, never a block to seeding: the family that can
    run seeds, the skipped family's seed is OWED, and no second seed from the family that ran takes
    its place. While a seed is owed, the COMBINE step is HELD as (c) holds it. A seed leg of
    either family that runs and delivers no seed is a failed seed leg (the quote and leg-failure
    conditions of FAILED LEG below bind review legs only, not seed output): its seed is OWED in
    the same way. A seed leg that runs and stops at its cost cap is not a failed seed leg, and it
    leaves its seed OWED for a cost cap. A seed owed because its family is at its cost cap, before
    or during its leg, is OWED for a cost cap.
    Every other owed seed, whatever its family and whether the family was unreachable or its
    seed leg failed, goes through the order that fleet standard 18 sets for a failed leg; this
    file does not restate that order. It does so at each later FEED THE PIPELINE step (cycle
    step 2); for that step, the seed's model is reachable when `orch-verify --pick` for claude,
    or for the codex route that gemini uses, succeeds. A backup seeds only where the role limits
    below let it (an OpenAI-family backup never seeds, so the seed stays OWED), and an owed seed
    is never replaced by a second seed from the other seed family.
    A seed owed for a cost cap follows the OP-6 reading under FAILED
    LEG, as a cost-cap stop does, and never goes to the retry or the listed backup that fleet
    standard 18 sets for a failed leg: for a spend-window cap, it waits and is re-sent on the
    same model; for the per-request cap, its brief is trimmed or split and re-sent on the
    same model; if the brief cannot be cut under the per-request cap without dropping
    required content, that step is held and surfaced, with no vendor substitution. The
    COMBINE step stays HELD until the owed seed arrives. When neither combiner in (c) can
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
    seeds + live tree, dispatches the implementation DRAFT to a claude worker (fleet standard
    1), then FINALIZES it serially, re-verifying every line at source, as the SOLE
    writer/merger. Commit BEFORE dispatching QA (QA pins a revision); then run the tier's QA
    and merge only as the machine-local "Working method" section allows.

GEMINI ROLE LIMIT: gemini may SEED and QA but NEVER plan-combines or drafts the implementation.

FAILED LEG (every family, every tier): this is the 1 definition of a failed leg, and every other
place in this file that names a failed leg, except the failed seed leg of step (b), refers to it.
A review leg of any family, whatever its vendor, is a failed leg, NOT an unreachable family, whatever `orch-verify` advises about the
family, when it ends in any of these 3 ways (a maintainer decision):
(1) it delivers no verdict: fleet standard 18 sets which deliveries count and which count as
no verdict, its completion-marker, observed-model, delivery-check, DEGRADED, UNATTESTED,
advisory and refusal-scan clauses included, as amended by the fleet ruling of
2026-12-12 on a DEGRADED re-grade; the project verifier-panel rule states that ruling,
and this file restates neither the counting list nor it. Project readings of dispatch
results, which the fleet standard does not state: a leg that ends `FAILOVER_LIMIT`
(exit 4) at the failover bound of its own dispatch, ends `EXHAUSTED` (exit 5,
rate-limited or out of quota) or fails on dispatch auth delivers no verdict line and
completion marker, so it delivers no verdict; an UNVERIFIABLE result is a delivered
verdict, not a failed leg. Beside these project readings and the project reading of
`orch-verify --pick` below, the 1 addition to fleet standard 18 here, marked interim
and pending Maintainer Prime under OP-6 below: a stop at a cost cap is none of these
ways, whatever its exit status or its delivery, and the OP-6 reading below governs it;
(2) a quote in it is absent from its source;
(3) a quote in it breaches the whole-line rule that the same maintainer decision states, the rule
of 4 earlier maintainer decisions (a coordinator's correction gives the rule's decisions as
these 4): a single-line quote must be a whole line, from the line's first character to its last,
and a range quote must be whole lines; a quote counts as found when its exact text
is the whole of its cited line or of a line within 1 line of it, a range quote when its joined
text is the whole of the cited lines or of the same lines within 1 line of the cited range, and
either of them also when it matches in that way only once either or both of 2 allowances apply,
each line's leading spaces stripped or its Markdown formatting marks (backticks, emphasis
asterisks or underscores) missing, with each offset, range, collapse and mark recorded;
a quote of only part of a line, text more than 1 line off, changed or missing words,
a dropped comment marker, or any other changed character fails it.
These quote and leg-failure conditions bind review legs only, not seed or drafter output, whose
cited evidence is checked at source (coordinator ruling under Maintainer Prime's delegation,
2026-11-15). Every QA brief states this rule in the same words for every family and asks for the
same claims block, and 1 checker applies it to the legs of every family. While a QA STEP waits
for a second family (VERIFIER DIVERSITY below), a failed leg does not end that wait, whatever
the family. Fleet standard 18, as amended by the fleet family ruling of 2026-12-11, its hold
when no claude login seat is available included, and by the fleet ruling of 2026-12-12 on a
refused codex-route leg, each of which the project verifier-panel rule states, is the
governing text for what follows every failed review leg, whatever its vendor, a required
third-family leg included: the retry, the listed backup, the secondary pair and the
second-family hold; this file does not restate them, and this project additionally records
each failed leg and waits between the attempts that fleet standard 18 sets. As a project
reading, not fleet standard text, a failed `orch-verify
--pick` for the leg's route is 1 way that the leg's model is unreachable, unless the family
is at its cost cap, which the OP-6 reading below governs. Unavailable means unreachable, not
unbudgeted (fleet standard 18). Interim fleet reading under open point OP-6,
pending Maintainer Prime, not settled rule text: a cost-cap stop is not a failed leg and never moves
the seat or reduces the families; for a spend-window cap, wait and re-send on the same model;
for the per-request cap, trim or split the brief and re-send on the same model; neither uses
the retry or the backup; if a brief cannot be cut under the per-request cap without dropping
required content, hold that step and surface it, with no vendor substitution. The interim
reading ends here.

CODEX ROLE LIMIT: codex may QA ONLY; it NEVER seeds, plan-combines, drafts the implementation, or fixes.
These role and brief limits bind OpenAI-family legs, the legs whose model is from the vendor
OpenAI, an `openai/…` model on OpenRouter or a native OpenAI model on a codex seat, on any
route: a leg is briefed and dispatched by its requested model and held to them by its observed
`model=`; a leg whose observed `model=` is a `google/` model sits in the gemini
seat, under the GEMINI ROLE LIMIT, not this one. The definitions of a critical change and of a
security-control review below, and the floor below, bind every change, whatever family reviews
it. Fleet standard 18 sets the seat order for `openai/…` legs; this file does not restate
it. The only security constraint, a fleet ruling of 2026-12-11, is that no security brief
goes to an OpenAI-family leg, judged by its observed model, as the neutral-brief limit below
states, and a security leg is not tied to OpenRouter seats. `--openrouter-seats-only` stays a
routing need for a codex-route leg with an OpenRouter model id until the routing fix deploys.
Every OpenAI-family leg is dispatched with `ORCH_MAX_FAILOVERS=1` (1 account, no failover),
which is the failover bound of its dispatch under FAILED LEG; a leg of another vendor on the
codex route keeps the failover bound of its own dispatch. An OpenAI-family leg that fails in
any of the ways FAILED LEG sets is a failed leg, NOT an unreachable family, whatever
`orch-verify` advises about the family; what follows it is as fleet standard 18 sets, as
amended by the fleet rulings that FAILED LEG names, the same as for every family.
An OpenAI-family leg may review any change, including a change to a guard, hook, sandbox, filter,
or permission check, but only through a brief worded neutrally as a review for any issues to fix
before release, for example "review this code for any issues that should be fixed before release":
no wording that sets it against the change, asks it to disprove the change, or frames the review
as a security review (maintainer decision, 2026-11-14; the neutral-brief and no-security-wording
limits apply to OpenAI-family legs, per fleet standard 18, and another vendor on the codex
route gets a brief that states the real scope). Where 1 brief would serve several families, the
OpenAI-family leg gets its own neutral brief, and the other families may keep the review framing.
A CRITICAL change is a change to anything on the critical tier's fleet-wide list, which fleet
standard 18 sets; this project keeps no critical scope of its own (a decision of Maintainer
Prime, 2026-12-12). A security-control review (a review of a change on that list that
touches, in whole or in part, a guard, hook, sandbox, filter, or permission check) is a
review of a critical change, and a change whose classification is doubtful counts as critical, the heavier tier
when in doubt. A critical change is never graded light:
it is of the sensitive tier, the one tier that fleet standard 18 names critical (sensitive),
and it runs on the terms that the machine-local "Working method" section gives the
sensitive tier, whatever that section's own entry conditions for that tier say. VERIFIER
DIVERSITY sets its panel, two families as for every change, in the rounds that the project
verifier-panel rule sets; the critical classification adds no
family. The orchestrator classifies each item as
critical or not by reading its diff, and counts a doubtful classification as critical, with its
reason recorded; it classifies each review at brief time, checks each OpenAI-family brief's
wording against this limit, and records the classifications and the check in the item QA
record (the QA notes on the item's entry in the backlog file, carried into the ledger file
at CLOSE).

PROHIBITED: dispatch seeds in the background then END THE TURN before collecting them. STATE, DO NOT
PROMISE: collect through the tracked background mechanism that survives to completion.

AIQT HOLD: plan-production throughput NEVER shortens a change's per-tier QA.

## Tiers and the QA cycle (per the machine-local /opt/cleanlanguage/.claude/CLAUDE.md)

The tiers (light, substantive, and sensitive) and the per-change QA cycle (the round budget,
failed rounds, convergence, and parking) are defined in that file's "Working method" section,
under fleet standards 13 and 18 and the project verifier-panel rule; do not restate them
here, except that FAILED LEG above defines a failed leg of every family, the
CODEX ROLE LIMIT above defines a critical change, bars a light grade for it
(and further grades it sensitive), and binds OpenAI-family legs, and VERIFIER DIVERSITY below
sets the two-family panel, the recorded-need third family, the round scheme by pointer to
the project verifier-panel rule, what the run does while a QA STEP waits for a second
family, and convergence; FAILED LEG and VERIFIER DIVERSITY both point to fleet standard 18
for the retry, the listed backup, the secondary pair and the second-family hold. Pool workers
cannot read it, so a brief that depends on it EMBEDS the parts a leg needs (see the pipeline
section above). The GEMINI ROLE LIMIT, FAILED LEG, CODEX ROLE LIMIT, and
VERIFIER DIVERSITY stay here and bind every tier; so do the 2 tier rules
kept here, which the "Working method" section names: in cycle step 4 (GRADE),
escalation is immediate and de-escalation needs a maintainer decision and a
recorded basis; and the AIQT HOLD above. The CODEX ROLE LIMIT and that section both state the
floor that a critical change is never graded light.
That section also sets when a light item is regraded and how a regraded item
enters the QA cycle.

VERIFIER DIVERSITY (QA, every tier): every change's QA has two model families, in the rounds
that the project verifier-panel rule sets (fleet standard 18; project rule
`.claude/rules/external/verifier-panel.md`). A family is the model's
vendor: take the vendor from the observed `model=` in the leg's status header; the requested
model, the route, the seat and the header's `family=` field do not decide it. A `google/…`
model run through `codex --model` is the Google family, and an `anthropic/…` model on an
OpenRouter seat is the same family as native Claude. The panel is claude (Anthropic) and
gemini (Google, run only as `codex --model` on OpenRouter), an accepted model-list
exception, in every tier, a critical change and a security-control review included, unless a
seat is replaced as fleet standard 18 sets; the critical classification sets the tier and
adds no family. The rounds run as the fleet family ruling of 2026-12-11 and its gap rulings
of 2026-12-12 set, which the project verifier-panel rule states (round 1 with both families
and any recorded third family, claude-only fix rounds on login seats, the gate on the
cumulative diff with those same families, the exceptions, the HOLD when no claude login
seat is available, and the merge record); this file does not restate them. Fleet standard
18, as amended by the Google-model ruling of 2026-12-12 that the project verifier-panel
rule states, sets which Google model a Google leg runs; fleet standard 18, as amended by
the fleet family ruling of 2026-12-11, its hold when no claude login seat is available
included, and by the refused-codex-route ruling of 2026-12-12, each of which the same rule
states, is the governing text for the retry, the listed backup, the secondary pair and the
second-family hold; a switch to the secondary pair is recorded with its reason and the
reviewed SHA (the fleet coordinator's reading of fleet standard 18, 2026-12-11). A third
family is added only for a named change whose need is recorded in the item QA record
before its leg is sent, as a separate leg from a vendor not already seated, on the fleet
model list's third-family picks (a Google model, which fleet standard 18 as amended sets, or
`x-ai/grok-4.7`, or Sol where that list says so); no standing
class or rule adds one. A second leg from a family that already holds a seat never counts as
another family, however it is primed; a backup fills a seat only when its vendor differs
from the vendors of the other required legs, as fleet standard 18 sets, so Astra may replace
Sol beside Anthropic. A drafting session is not a review leg; a separate review leg from the
drafter's family counts. Both legs must come back properly on the same pinned revision,
except where the patch-id exception of fleet standard 18 applies at landing. A static-only
(UNEXECUTED) leg counts as fleet standard 18 sets, its executable-change, wording-only,
cheap render or link check and counting clauses included, and a static PASS never outweighs
another counted leg's FAIL; this file restates no other of those clauses. A required family
is never dropped, for cost or for any other reason; what follows a failed leg or an
unreachable model, the second-family hold included, is as fleet standard 18 sets, as amended
by the fleet family ruling of 2026-12-11, its hold when no claude login seat is available
included, and by the refused-codex-route ruling of 2026-12-12, and its text governs. The
single-family fallback of fleet standard 18 may keep work moving in an outage and is
recorded, and it never accepts or converges a change; an already authorized
build may proceed during a family outage. While a QA STEP waits for a second family it is a
?HOLD (a proposal, per Blocked-verification) on that STEP, and the run continues other
authorized work as cycle step 9 and the serial-apply rule of the loop section allow. A round
converges only when every required family, any recorded third family included, reports no
MEDIUM or higher finding on the same pinned revision; a partial review never converges; fix
rounds, the gate and a post-convergence LOW-only fix run as the fleet family ruling of
2026-12-11 and its gap rulings of 2026-12-12 set, which the project verifier-panel rule states. QA is
dispatched read-only via `orch-verify`; judge by the result signal, not by grepping worker output.

## Gates and merge (cleanlanguage)

Merge only via a PR merged on GREEN required checks (the GitHub Actions checks `Plugin manifests`,
`Skill discovery` and `Agent Plugins manifest`; `tools/ci-status.sh` also insists on `CI status tests`,
and with `--base main` on `Draft guard`, so on 5 GitHub Actions checks for a PR into `main` and on the
first 4 for a PR into `draft`; it never insists on the Cloudflare Pages build), read through
`tools/ci-status.sh --repo jposluns/cleanlanguage_private --base <base> <sha>`, where `--repo` names
the private development repository, as CLAUDE.md requires of every reading, and `<base>` is the
base the PR shows, `main` or `draft`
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
AND only when every review thread is resolved (fleet standard 15). The battery is a procedural step: the
orchestrator runs it and records its result before the merge, and no check in this tree enforces it, so
neither GitHub nor `tools/ci-status.sh` can tell whether it ran or on which revision. That is a named
residual, kept by Maintainer Prime's decision of 2026-12-07 that the merge condition for the gates is a
local run of them, not their GitHub run
(CLAUDE.md); add no GitHub check for it. Never a bypass flag. Generated artefacts (sitemap, portable
text) are regenerated, never hand-edited. Commit identity is Jeff Posluns's, with no AI
author/co-author/session trailer.

## Blocked-verification (before any "blocked"/"nothing to do")

Enumerate the backlog from the backlog file in `/opt/cleanlanguage/private/` and, per remaining item, show the
observed, terminal blocker from a closed set (maintainer-decision-unreachable,
irreversible-needs-confirmation, failing-check, source-unavailable, maintainer-directed-hold). A blocker
counts only when it is EXTERNALLY GRANTED, proven by provenance: recorded in an artefact Maintainer Prime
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
  work continues, and names the held decisions in its reply. A non-blocking decision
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
- DECISIONS: a code-related question goes through the quorum first, as fleet standard 16 sets,
  its QUORUM-REQ and QUORUM-VOTE forms and its `(QUORUM):` label included, as amended by the
  fleet ruling of 2026-12-12 that widens the core quorum and gives each member a role; until
  the installed standards file carries that ruling, this bullet states the membership and
  the roles: a QUORUM-REQ goes to the core quorum of lab_infra (fleet), guardrails
  (protection), opfiles (operations), grc (standardization), posluns (public image),
  secureconfig (security) and auditthis (alignment), plus any running orchestrator whose
  role is relevant (nodekeeper on AI models, this project on communications and anything
  going public, and vendorreplies on conflict), less the asking orchestrator; each member
  answers from its own role and names it in its QUORUM-VOTE, and a member that is not
  running is skipped and named. Blocking +
  attended-autonomous -> surface immediately, for a code-related question after its quorum
  step, up to 4 per round, in the four-role shape.
  The repo `.claude/rules/maintainer-questions.md` sets that shape in its Format section:
  the 4 roles replace its Option A to D lettering. See that section for the roles, their order, and
  which role carries the recommendation; this file does not restate them.
  Blocking + unattended -> the step that decision gates stays held: record BLOCKED only under
  the provenance test above, route to the next independent item; if all items genuinely
  depend on it, run Blocked-verification above, which closes via /handoff only on genuine
  whole-set exhaustion. Non-blocking ->
  append to `/opt/cleanlanguage/private/pending-decisions.md` with a pre-drafted four-role block.
- REVERSIBILITY GATE (every mode): only a closed allowlist auto-continues unattended/at timeout (observe;
  verify-ephemeral; authorial-local on the authorized branch; read-only worker dispatch; gate/QA runs;
  open a PR; merge a green routine PR under the standing grant). Everything irreversible or outward, and
  every authorial CHOICE, DEFERS. A timeout is NEVER an authorization source.

## Standing disciplines (every mode)

AIQT self-check at cycle start, before each commit, and before each completion claim. Express
authorization before a plan-initiating unit of work. Evidence-grounded completion at close. Lease
acquired at entry, refreshed at merges and on cadence, released by /handoff. Records-first. ALWAYS-ON
PEER-COMMS: running `inbox-read` and helping other orchestrators is a standing duty in EVERY mode, never
held or deferred; a read message is answered as fleet standard 5 sets; a relevant QUORUM-REQ
is answered from this project's quorum role, communications and anything going public, named
in the QUORUM-VOTE (fleet standard 16, as amended by the fleet ruling of 2026-12-12); report
worker/pool and shared-infra issues to lab_infra; only genuinely public, irreversible, or
commitment-creating publishes are ever held. The machine-local `/orch` and `/handoff`
commands bracket the loop: `/orch` enters `/flow`; `/flow` closes via `/handoff`.
