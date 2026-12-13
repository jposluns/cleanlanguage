# Asking Maintainer Prime questions

When work reaches a point that needs a decision only Maintainer Prime can make, put
a code-related question through the orchestrator quorum first, as fleet standard 16
and the `/flow` DECISIONS bullet set, with the `(QUORUM):` label on the recommended
option as that standard sets, then ask for it; a question that is not code-related
is asked directly. Follow this format so Maintainer Prime can decide quickly and in
order. A fleet-wide decision SOP owned by lab_infra, the infrastructure
orchestrator for the fleet, will later replace this rule.

## Format

On 2026-10-29 Maintainer Prime decided that these questions are asked in the
AskUser dialog (the AskUserQuestion tool) in the four-role shape. Maintainer Prime
wrote "the SOP is askuser." The four roles replace the earlier Option A to D
lettering.

- Ask one round at a time, in priority order: give brief prose context, then the
  dialog. Ask the next round only after the current one is answered, and continue
  until every open decision is resolved.
- Keep one decision per question. One round may carry up to 4 questions,
  whatever their weight.
- Give each question a clear recommendation and viable alternatives, in the four
  roles, in this order:
  - **Predicted**: the choice the asker predicts Maintainer Prime will make, drawn
    from the record of past maintainer decisions and naming the pattern it rests
    on.
  - **Best on the merits**: what the asker judges best for the project, marked as
    recommended whatever its position. When the predicted option is the same as
    the best-on-the-merits option, one option carries both roles, the asker says
    so and why, and there is no separate predicted option.
  - **Maximal**: the go-wild optimum, the most thorough or over-engineered
    option, shown to teach what is possible and never the default.
  - **Free-form**: Maintainer Prime answers in their own words in the dialog's own
    free-text field, not a listed option, and so can give a different direction.
- State briefly why the best-on-the-merits option is recommended and what each
  option changes.
- If Maintainer Prime chooses against the best-on-the-merits option, ask once,
  explain plainly why it is better, and let Maintainer Prime confirm or change
  their mind; after that, the choice stands.
- A timeout never authorizes an irreversible or outward action; a decision left
  unanswered is recorded, and the step it gates is held while other work
  continues, as `/flow` states.

## When to ask

Ask only about genuine decisions: choices where more than one answer is
reasonable and Maintainer Prime's preference, taste, or authority settles it. Apply
clear defect fixes and well-established defaults without asking, and report them.

This rule composes with the express-authorization and clarify-before-acting
disciplines: it is the standard shape for the clarifying question those rules call
for.
