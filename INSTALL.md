# Install CleanLanguage

The install page of the site is [cleanlanguage.ai/install](https://cleanlanguage.ai/install/). This file gives its list as text: the AI tools, what each takes, and a link to the help page of each.

## Claude Code

In Claude Code, add the shared jposluns plugin marketplace, then install the plugin from it:

```text
/plugin marketplace add jposluns/plugins
/plugin install cleanlanguage@jposluns
```

The install command installs the plugin from the exact commit of release 1.0.20 that the shared marketplace names, so the installed copy matches that release.

## How and where to add it

Take what the Use column names, and add it as the help page in the How column says. Skill zip and Skill link the same download, the skill zip.

### Chat assistants

| Assistant | Use | How |
| --- | --- | --- |
| Claude | [Skill zip](https://cleanlanguage.ai/download) | [Claude help](https://support.claude.com/en/articles/12512180-use-skills-in-claude) |
| ChatGPT | [Skill zip](https://cleanlanguage.ai/download) | [ChatGPT help](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) |
| Gemini | [Instruction file](#instruction-files) | [Gemini help](https://support.google.com/gemini/answer/17094296) |
| Grok | [Skill zip](https://cleanlanguage.ai/download) | [Grok help](https://grok.com/help/customization/skills) |
| Microsoft 365 Copilot | [Instruction file](#instruction-files) | [Microsoft 365 Copilot help](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder-build-agents) |
| Perplexity | [Instruction file](#instruction-files) | [Perplexity help](https://www.perplexity.ai/help-center/en/articles/10352961-what-are-projects) |
| Manus | [Skill zip](https://cleanlanguage.ai/download) | [Manus help](https://manus.im/docs/features/skills) |

### Development tools

| Assistant | Use | How |
| --- | --- | --- |
| Claude Code | [Plugin](#claude-code) | [Claude Code help](https://code.claude.com/docs/en/plugins/install) |
| Codex | [Skill](https://cleanlanguage.ai/download) | [Codex help](https://learn.chatgpt.com/docs/build-skills) |
| Cursor / now Grok Build | [Skill](https://cleanlanguage.ai/download) | [Grok Build help](https://docs.grok.com/build/agents-window/help/customization/skills) |
| GitHub Copilot | [Skill](https://cleanlanguage.ai/download) | [GitHub Copilot help](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) |
| VS Code | [Skill](https://cleanlanguage.ai/download) | [VS Code help](https://code.visualstudio.com/docs/agent-customization/agent-skills) |
| Microsoft Copilot Studio | [Skill zip](https://cleanlanguage.ai/download) | [Microsoft Copilot Studio help](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agents-experience/skills-add-existing) |
| Antigravity | [Skill](https://cleanlanguage.ai/download) | [Antigravity help](https://antigravity.google/docs/skills/) |
| Gemini CLI | [Skill](https://cleanlanguage.ai/download) | [Gemini CLI help](https://geminicli.com/docs/cli/using-agent-skills/) |
| Windsurf / now Devin Desktop | [Skill](https://cleanlanguage.ai/download) | [Devin Desktop help](https://docs.devin.ai/desktop/devin-local/customizations) |
| JetBrains Junie | [Skill](https://cleanlanguage.ai/download) | [JetBrains Junie help](https://junie.jetbrains.com/docs/agent-skills.html) |
| Kiro | [Skill](https://cleanlanguage.ai/download) | [Kiro help](https://kiro.dev/docs/skills/) |
| Cline | [Skill](https://cleanlanguage.ai/download) | [Cline help](https://docs.cline.bot/customization/skills) |
| OpenCode | [Skill](https://cleanlanguage.ai/download) | [OpenCode help](https://opencode.ai/docs/skills/) |
| Replit | [Skill](https://cleanlanguage.ai/download) | [Replit help](https://docs.replit.com/features/agent/skills) |
| Another tool | [Skill](https://cleanlanguage.ai/download) | [Tools that take skills](https://agentskills.io/clients) |

## Short skill for Codex CLI

Plugin releases after version 1.0.19 also hold a short skill, `cleanlanguage-8k`: a short form of the standard in 1 file of at most 8,000 bytes, with no reference files, which leaves out some rules of the full skill and much of what the reference files hold. Call it by name in Codex CLI 0.172.0 and 0.180.0, which pass only the first 8,000 bytes of a skill of this plugin that is called by name. The skill zip that the Codex row of the table links does not hold the short skill: it is in the plugin, at `cleanlanguage/skills/cleanlanguage-8k/SKILL.md` in the plugin zip of such a release and in the repository. The full skill, `cleanlanguage`, stays the standard and the default.

## Downloads and how to check them

| File | Download | Checksum |
| --- | --- | --- |
| Skill zip under its version-named file, `cleanlanguage-<version>.zip` | [cleanlanguage.ai/download](https://cleanlanguage.ai/download) | [cleanlanguage.ai/download/checksum](https://cleanlanguage.ai/download/checksum), the `.sha256` of that zip |
| Skill zip under the stable name, `cleanlanguage.zip` | [latest release on GitHub](https://github.com/jposluns/cleanlanguage/releases/latest/download/cleanlanguage.zip) | [`cleanlanguage.zip.sha256`](https://github.com/jposluns/cleanlanguage/releases/latest/download/cleanlanguage.zip.sha256) |
| Flat zip, `cleanlanguage-flat-<version>.zip`, from version 1.0.20 on: the same skill with its files at the top level of the zip, for a tool that asks for that | [releases page](https://github.com/jposluns/cleanlanguage/releases) | `cleanlanguage-flat-<version>.zip.sha256`, in the same release; `SHA256SUMS` has no line for the flat zip |
| Plugin zip, `cleanlanguage-plugin-<version>.zip` | [releases page](https://github.com/jposluns/cleanlanguage/releases) | `SHA256SUMS`, in the same release |

The version-named file keeps repeat downloads distinguishable. A release holds the same bytes under both names of the skill zip, and either file installs identically. Take a zip and its checksum from the same row, so that both come from the same release.

To check a zip:

1. Open a terminal in the folder that holds the zip and calculate its SHA-256, with the name of your file in the command: on Linux, `sha256sum cleanlanguage.zip`; on a Mac, `shasum -a 256 cleanlanguage.zip`; on Windows, in PowerShell, `Get-FileHash cleanlanguage.zip -Algorithm SHA256`.
2. Compare the result with the hash in the checksum file of that zip, which is a text file that opens in a text editor, such as Notepad on Windows; in `SHA256SUMS`, compare it with the line for that file. Letter case does not matter: PowerShell prints the hash in upper case, while the checksum files are in lower case. If the 2 differ, delete the zip and download it again.

For a plain-language walkthrough, see [cleanlanguage.ai/verify](https://cleanlanguage.ai/verify/).

The plugin zip is the copy of a release that you can verify, read and keep: it holds the `cleanlanguage/` plugin folder of that release, with both plugin manifests. The releases page shows which releases carry it and `SHA256SUMS`. This file gives no step to install the plugin from the zip; install it with the 2 lines under [Claude Code](#claude-code).

### Instruction files

For an assistant that takes no skill, open an instruction file, copy the text, and paste it into the standing instructions of your assistant: in Gemini, into a new skill (not tried yet, taken from Google's help pages); in Microsoft 365 Copilot, into an agent; in Perplexity, into a Project. The help page of your assistant says how. Use an instruction file too on a phone, or where a zip cannot be downloaded or uploaded. Take the largest one that fits:

- [`cleanlanguage-instructions.md`](https://cleanlanguage.ai/downloads/cleanlanguage-instructions.md): the full rule set.
- [`cleanlanguage-instructions-11k.md`](https://cleanlanguage.ai/downloads/cleanlanguage-instructions-11k.md): at most 11,000 characters.
- [`cleanlanguage-instructions-8k.md`](https://cleanlanguage.ai/downloads/cleanlanguage-instructions-8k.md): at most 8,000 characters, the one that fits a Microsoft 365 Copilot agent, which caps its instructions at 8,000 characters (last verified 1 September 2026).

## Upgrading from a version before 1.0.11

The skill's internal name changed from `clean-language` to `cleanlanguage`, so uploading the new file adds a second skill beside the old one. Remove the old skill, the one whose internal name is `clean-language`, first, then install the new file.

## Build the zip yourself

```bash
/path/to/cleanlanguage/tools/release-package.sh
```

This builds `dist/cleanlanguage.zip` in the clone, whatever your working directory, from the files committed at HEAD, with every entry under 1 `cleanlanguage/` folder. Builds at v1.0.14 to v1.0.17 put the entries at the archive root instead, builds at v1.0.12 and v1.0.13 also put every entry under a `cleanlanguage/` folder, and v1.0.11 and earlier have no `tools/release-package.sh`. The build also writes to `dist/` the version-named copy of that zip, the plugin zip, a `.sha256` for each zip, and `SHA256SUMS`; for version 1.0.20 and later it writes the flat zip and its `.sha256` as well. Of these files, only the flat zip and its `.sha256` start with version 1.0.20; [README.md](README.md) names the version with which the plugin zip, its `.sha256` and `SHA256SUMS` start.

To check a release, build at the commit that release was built from, with the same zip binary, and compare the checksum of your build with the checksum the release publishes; 2 successful builds from unmodified checkouts of the same commit, with the same zip binary, give the same bytes. Before it publishes a release, the release workflow tags the commit it built or confirms that the release's tag on origin already names that commit, so build at that tag: `git -C /path/to/cleanlanguage fetch --tags origin` fetches the tags, and `git -C /path/to/cleanlanguage checkout v<version>` checks one out. A build at another commit can give different bytes: the packaged files and the packager can change from one commit to another, and every entry carries the commit time, rounded to an even second.

## What the package holds

`cleanlanguage.zip` holds `SKILL.md` beside its `references/`, the agent configuration, the icons, and the licence and notice files, all inside 1 `cleanlanguage/` folder, the layout that the Claude article [Creating custom skills](https://support.claude.com/en/articles/12512198-creating-custom-skills) describes. It contains no executable code and makes no network calls.
