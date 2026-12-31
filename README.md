# CleanLanguage

CleanLanguage is a cross-platform editorial standard for AI writing. It supports drafting, rewriting, proofreading, adapting, and reviewing precise, direct, natural prose.

It removes common AI-writing patterns such as robotic tone, filler, contrast framing, em dashes and en dashes, fake enthusiasm, repeated conclusions, business jargon, and vague claims while preserving factual, technical, legal, policy, contractual, and standards meaning.

<p align="center">
  <a href="https://cleanlanguage.ai/install/#chat"><img alt="Set up in Claude" src="https://img.shields.io/badge/Set_up_in_Claude-C15F3C?style=for-the-badge&logo=anthropic&logoColor=white"></a>
  <a href="https://cleanlanguage.ai/install/#chat"><img alt="Set up in ChatGPT" src="https://img.shields.io/badge/Set_up_in_ChatGPT-111111?style=for-the-badge&logo=openai&logoColor=white"></a>
  <a href="https://cleanlanguage.ai/install/#chat"><img alt="Set up in Gemini" src="https://img.shields.io/badge/Set_up_in_Gemini-3154D9?style=for-the-badge&logo=googlegemini&logoColor=white"></a>
  <a href="https://cleanlanguage.ai/install/#chat"><img alt="Set up in Copilot" src="https://img.shields.io/badge/Set_up_in_Copilot-0A6ED1?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://cleanlanguage.ai/install/">Install CleanLanguage</a> ·
  <a href="https://cleanlanguage.ai">Project website</a> ·
  <a href="INSTALL.md">Repository installation guide</a>
</p>

## What it does

- Leads with the answer, decision, request, finding, or required action.
- Produces concise, information-dense Oxford English.
- Removes generic AI language without imposing arbitrary grammatical bans.
- Preserves names, dates, figures, commitments, qualifications, quotations, and domain terminology.
- Protects legal, technical, contractual, policy, and standards meaning.
- Supports executive communication, email, Teams, Slack, LinkedIn, reports, policies, incident updates, technical documentation, governance material, and general prose.
- Distinguishes verified facts, reasonable inferences, estimates, and speculation.
- Avoids fake enthusiasm, unrequested reassurance, ceremonial praise, and generic engagement prompts.

## Supported platforms

CleanLanguage works in most AI assistants, such as Claude, ChatGPT, and Gemini. It uses 1 canonical skill definition for all of them. The core skill lives in [`cleanlanguage/`](cleanlanguage/).

- **Claude:** download the packaged Skill, upload it through Claude's Skills interface, and turn it on if there is a switch.
- **ChatGPT:** create or upload a Skill using the CleanLanguage instructions.
- **Gemini:** create a skill manually and paste the portable instructions into it, or install the Agent Skill through Gemini CLI.
- **Copilot Studio:** create an agent and upload the full skill zip (recommended). **Microsoft 365 Copilot agent:** create the agent, paste `cleanlanguage-instructions-8k.md` as the instructions, and add the full standard as reference.
- **Other AI systems:** use the portable instructions as custom instructions, project knowledge, or a system prompt.

See [INSTALL.md](INSTALL.md) for complete setup instructions.

## Usage examples

- "Rewrite this email using CleanLanguage."
- "Audit this report for generic AI language without changing the technical meaning."
- "Draft a CIO-level Teams message from these notes."
- "Proofread this policy clause with minimal intervention."
- "Adapt this email into a LinkedIn-compatible response."

## Distribution and assurance

Latest release: [![Latest release](https://img.shields.io/github/v/release/jposluns/cleanlanguage?label=release)](https://github.com/jposluns/cleanlanguage/releases/latest). The [releases page](https://github.com/jposluns/cleanlanguage/releases) is the release history. From version 1.0.16, the notes of each release are a short, high-level summary kept in `release-notes/` in this repository. [CHANGELOG.md](CHANGELOG.md) gathers those notes in 1 file. It normally gains the notes of a version on the pull request that sets that version, before the release is published, so its newest section can name a version that the releases page does not list yet. The check that asks for this is not a required check, and the release workflow does not read CHANGELOG.md, so a section can also be added after its release is published.

A release of the current version provides the assets below. Earlier releases differ: the plugin zip, its `.sha256` checksum and `SHA256SUMS` start with version 1.0.17, and the `cleanlanguage.zip` of versions 1.0.14 to 1.0.17 holds its files at the archive root, not inside a `cleanlanguage/` folder, as [INSTALL.md](INSTALL.md) states for builds at those versions. The releases page lists the assets of each release.

- `cleanlanguage.zip`, containing the upload-ready Skill under a stable name, with every file inside 1 `cleanlanguage/` folder;
- `cleanlanguage-<version>.zip`, the same bytes under a version-named copy, which the site's download buttons serve;
- `cleanlanguage-plugin-<version>.zip`, the plugin, which holds the same skill files in the plugin layout with its manifests and, in releases after version 1.0.19, the short skill `cleanlanguage-8k`;
- from version 1.0.20 on, `cleanlanguage-flat-<version>.zip`, the flat zip, for the tools that ask for a zip with the files at its top level: it holds the files of `cleanlanguage-<version>.zip` with no `cleanlanguage/` folder around them;
- a `.sha256` checksum for each of those zips;
- `SHA256SUMS`, which holds the checksums of `cleanlanguage-<version>.zip` and `cleanlanguage-plugin-<version>.zip` in 1 file, and does not name the flat zip.

Upgrading from a version before 1.0.11? The skill's internal name changed from `clean-language` to `cleanlanguage`, so uploading the new file adds a second skill beside the old one. Remove the old skill, the one whose internal name is `clean-language`, first, then install the new file.

The package contains prose instructions, metadata, reference material, PNG and SVG icons, and the licence and notice files. It contains no executable scripts, software dependencies, or instructions that require external network access.

Releases after version 1.0.19 hold 1 more reference file, `auto-update.md`, which the skill zip and the plugin zip both carry. It is for the Claude Code plugin installed from jposluns/plugins; anywhere else it tells the assistant to stop at its first paragraph. In Claude Code's auto and bypass modes, this plugin may ask whether all plugins from jposluns/plugins should update themselves, and saves a yes or a no in your Claude Code settings. After an answer it does not ask again; without one, it can ask in a later session. You can choose it yourself at any time: type /plugin, open Marketplaces, then jposluns, and turn auto-update on or off. It does not ask where it finds a managed settings file. It cannot see rules that an organization sets by a device profile, the registry or a server; if such a rule sets updates, it wins over your answer.

## Licence

Except where otherwise noted, all material in this repository, including the Clean Language skill, the cleanlanguage.ai website content, markup, and styles, and the code, is licensed under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0) (SPDX: `Apache-2.0`). The licence text is in [LICENSE](LICENSE).

Suggested attribution:

> Clean Language by Jeff Posluns, https://cleanlanguage.ai, licensed under the Apache License, Version 2.0.

(Add "Changes were made." if you modified it.)

Third-party material retains its original licence. See [NOTICE.md](NOTICE.md).
