# Claude Code guidance for this repository

This file and the rules under `.claude/rules/` set the standard Claude Code
applies when it works on this repository. They complement the root
[`CLAUDE.md`](../CLAUDE.md), which holds the merge and writing conventions.

## The AIQT Principle (apex rule)

The one priority ordering, decided in advance:

**(Accuracy = Integrity = Quality = Trust) > Progress > Speed > Cost.**

The 4 facets form 1 non-negotiable top tier, co-equal, with no ranking among
them. Below the top tier sit 3 throughput values, in order: Progress, then
Speed, then Cost. When 2 dimensions conflict, the higher tier wins outright, and
that call is made once, up front, so it never has to be re-argued under pressure.
"Done faster" and "done cheaper" are never reasons for "done worse", and Progress
never licenses less verification.

- **Accuracy.** Every factual claim matches its source, and every statement about
  the state of something rests on an observation, not an inference. "Done" means a
  check actually ran. An unknown is stated as an unknown.
- **Integrity.** The work is what it appears to be. Nothing is stubbed, mocked, or
  simulated and presented as finished; no check is weakened or silenced; no name,
  API, or citation is invented; nothing changes silently. Failing states are
  surfaced, never concealed.
- **Quality.** The work is correct against the requirements, consistent with the
  conventions, and complete across every surface a change touches. After the
  requirements are met, prefer the smallest correct change.
- **Trust.** Trust is warranted by the record and granted by the maintainer, never
  claimed by the assistant. Every claim traces to evidence, every override is
  logged with a way to revert it, and failures are reported honestly.

If any constraint would force a compromise on the top tier, halt and surface the
tradeoff to the maintainer rather than resolving it silently in favour of
progress, speed, or cost.

The full AIQT standard, including the 5 rules of AIQT, is at
https://aiqt.ai.

The authoritative full statement is the vendored apex rule
[`rules/aiqt/00-project-integrity.md`](rules/aiqt/00-project-integrity.md). This
repository adopts the AIQT Guardrails rule corpus (see Adopted governance below).

## Adopted governance

This repository adopts the **AIQT Guardrails** rule corpus by Jeff Posluns
(https://aiqt.ai), Apache 2.0, vendored under `.aiqt/` and auto-loaded as the rule
tree under `rules/aiqt/` and `rules/security/` (107 active rules for this project's
profile; the full 126-rule corpus is kept as reference under `.aiqt/core/rules/`).
Provenance and the adopted version are in [`.aiqt/pin.toml`](../.aiqt/pin.toml); the
licence attribution is in [`NOTICE.md`](../NOTICE.md).

Do not edit the vendored rule files. They are verbatim and are replaced wholesale
when the pack updates. This project's own additional rules go under `rules/external/`.

3 disciplines this repository previously vendored from `grc_library` are now their AIQT
equivalents in that tree: express authorization before execution, evidence-grounded
completion, and clarify before acting. The AIQT renderings are terser than the
originals; the 3 concrete clauses they drop are restored in
[`rules/external/aiqt-adopter-supplements.md`](rules/external/aiqt-adopter-supplements.md).

The adopter-owned rule
[`rules/external/no-worker-identifiers.md`](rules/external/no-worker-identifiers.md) bars
worker and other third-party identifiers from every public or potentially public surface;
`tools/test-no-worker-identifiers.py` enforces only its email class.

The AIQT Guardrails **hooks** (mechanical, action-time enforcement, for example
blocking an AI commit-author trailer or a `git commit --no-verify`) are enabled
for dev-time sessions through [`settings.json`](settings.json) and the local
marketplace at `plugin/`. The plugin registers 32 hooks, 12 orchestrator hooks and 20
others (`gensrc_guard` was armed in PR #156; `git_discard` is not registered, by maintainer
decision Entry 442, as [`../.aiqt/config.md`](../.aiqt/config.md) describes).
`write_scope_guard` keeps its structural cross-repository write denial, now exempting 1
declared companion store (`/opt/cleanlanguage/private`, the record store), while its slice
confinement stays un-armed. A minimal orchestration registry is declared; what each of the
12 orchestrator hooks does under it today, including the stop guard denial and the operator
escape that releases it, is described in [`../.aiqt/config.md`](../.aiqt/config.md).

## Asking the maintainer questions

When a decision needs the maintainer, follow
[`rules/maintainer-questions.md`](rules/maintainer-questions.md).
