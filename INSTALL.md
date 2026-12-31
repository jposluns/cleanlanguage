# Install CleanLanguage

These instructions cover ChatGPT, Claude, Gemini, Copilot, and other AI systems. The install page of the site, [cleanlanguage.ai/install](https://cleanlanguage.ai/install/), holds the plugin lines for Claude Code, the skill download, a table of what each assistant uses with a link to its help page, 2 blocks that keep CleanLanguage on, the instruction files, and the hash check of the download.

Upgrading from a version before 1.0.11? The skill's internal name changed from `clean-language` to `cleanlanguage`, so uploading the new file adds a second skill beside the old one. Remove the old skill, the one whose internal name is `clean-language`, first, then install the new file.

The site's [download link](https://cleanlanguage.ai/download) saves a version-named file, `cleanlanguage-<version>.zip`, so repeat downloads stay distinguishable. The links below fetch the same current release under the stable name `cleanlanguage.zip`; either file installs identically.

Where your assistant can install a skill, upload the zip file, and turn the skill on if there is a switch for it.

## Claude

The preferred Claude method installs the complete Skill package.

1. Download [`cleanlanguage.zip`](https://github.com/jposluns/cleanlanguage/releases/latest/download/cleanlanguage.zip).
2. Open Claude in a desktop browser and sign in.
3. Open **Customize**, then **Skills**.
4. Click **+**.
5. Click **Create skill**, then **Upload a skill**.
6. Select `cleanlanguage.zip`.
7. Turn the skill on if there is a switch for it.

Test it in a new chat:

```text
Apply the CleanLanguage skill to this text: [paste your text]
```

Team and Enterprise administrators may need to enable Skills. An organization owner can upload the Skill once for everyone.

The matching checksum is available as [`cleanlanguage.zip.sha256`](https://github.com/jposluns/cleanlanguage/releases/latest/download/cleanlanguage.zip.sha256). For a plain-language walkthrough of checking it, see [cleanlanguage.ai/verify](https://cleanlanguage.ai/verify/).

### Claude Project fallback

Use this when Skills are unavailable.

1. Download the [portable CleanLanguage instructions](https://cleanlanguage.ai/downloads/cleanlanguage-instructions.md).
2. In Claude, click **Projects**, then **New Project**.
3. Name the project **CleanLanguage**.
4. Under **Project knowledge**, click **+** and upload the saved file.
5. Set the project instructions to:

```text
Use the CleanLanguage instructions in project knowledge for every response unless I explicitly tell you not to.
```

## Install the plugin in your AI development tool

In Claude Code, add the shared jposluns plugin marketplace, then install the plugin from it:

```text
/plugin marketplace add jposluns/plugins
/plugin install cleanlanguage@jposluns
```

The install command installs the plugin from the exact commit of release 1.0.19 that the shared marketplace names, so the installed copy matches that release.

Plugin releases after version 1.0.19 also hold a short skill, `cleanlanguage-8k`: a short form of the standard in 1 file of at most 8,000 bytes, with no reference files. It leaves out some rules of the full skill and, of what the reference files hold, all but 1 rule of the quality checklist. Codex CLI 0.172.0 and 0.180.0 pass only the first 8,000 bytes of a skill of this plugin that is called by name, so call the short skill by name there. The full skill, `cleanlanguage`, stays the standard and the default.

Plugin releases after version 1.0.19 also hold a reference file on automatic updates, `auto-update.md`, to which the full skill points. In Claude Code's auto and bypass modes, this plugin may ask whether all plugins from jposluns/plugins should update themselves, and saves a yes or a no in your Claude Code settings. After an answer it does not ask again; without one, it can ask in a later session. You can choose it yourself at any time: type /plugin, open Marketplaces, then jposluns, and turn auto-update on or off. A session that has loaded only the short skill is not asked. Your answer stays in your Claude Code settings when you uninstall the plugin. It goes when you remove the marketplace.

Releases from the one that added the plugin zip on also publish it with a checksum list; the releases page shows which releases carry it. The zip is the copy of a release that you can verify:

1. Download the plugin zip, `cleanlanguage-plugin-<version>.zip`, and the checksum list, `SHA256SUMS`, from the [releases page](https://github.com/jposluns/cleanlanguage/releases) into the same folder.
2. Check the zip against the list: run `sha256sum cleanlanguage-plugin-<version>.zip` (on a Mac, `shasum -a 256 cleanlanguage-plugin-<version>.zip`; on Windows, in PowerShell, `Get-FileHash cleanlanguage-plugin-<version>.zip`) and compare the result with the line for that file in `SHA256SUMS`. Letter case does not matter: PowerShell prints the hash in upper case, while `SHA256SUMS` is in lower case, so compare the letters and digits and ignore the case. If they differ, delete the zip and download it again.
3. Extract the zip. It holds the `cleanlanguage/` plugin folder of that release, with both plugin manifests, so you can read and keep the exact files of that version. These instructions give no step to install the plugin from the zip; install it with the marketplace commands above.

## ChatGPT

ChatGPT can use the same packaged Skill as Claude. Upload it once, and ChatGPT applies CleanLanguage when your request matches.

1. Download [`cleanlanguage.zip`](https://github.com/jposluns/cleanlanguage/releases/latest/download/cleanlanguage.zip).
2. Open ChatGPT.
3. In the left menu, click **Plugins**, then open **Skills**.
4. Click **Create**, then **Upload from your computer**.
5. Select `cleanlanguage.zip`.
6. Review the Skill, then install it.

Test it in a new chat:

```text
Apply the CleanLanguage skill to this text: [paste your text]
```

Workspace administrators may need to allow members to use and upload Skills.

### ChatGPT fallback: build the skill from the instructions file

Use this when your account cannot upload a skill.

1. Download the [portable CleanLanguage instructions](https://cleanlanguage.ai/downloads/cleanlanguage-instructions.md). It saves as `cleanlanguage-instructions.md`.
2. Open ChatGPT, click **Plugins**, then open **Skills**.
3. Click **Create**, then **Create with chat**.
4. Enter:

```text
Create a skill named CleanLanguage using the instructions in the file I am about to upload.
```

5. Attach `cleanlanguage-instructions.md` and send the message.
6. When ChatGPT shows the completed Skill, click **Install**.

When Plugins or Skills are unavailable, attach the instructions file to a normal chat and enter:

```text
Follow these writing rules for this conversation.
```

## Gemini

The steps follow Google's help pages.

On a computer, open gemini.google.com, then click **Customize**, then **Skills**, then **Create**, then **Create manually**, and paste the text of the [instructions file](https://cleanlanguage.ai/downloads/cleanlanguage-instructions.md) into the new skill, for example named `cleanlanguage`; Google is still changing this page, so see [Google's help on skills in Gemini](https://support.google.com/gemini/answer/17094296).

## Copilot

Last verified 1 September 2026. There are 2 ways to set up CleanLanguage in Copilot. Copilot Studio loads the full skill, the same zip Claude and ChatGPT use, so it is the better choice where you have it. A Microsoft 365 Copilot agent cannot load a skill, so it takes the standard as pasted instructions.

### Copilot Studio (recommended)

Copilot Studio loads the complete skill, so the full standard is available to the agent rather than a shortened copy.

1. Download the CleanLanguage skill from https://cleanlanguage.ai/download. It saves as a zip file.
2. On a computer, open copilotstudio.microsoft.com.
3. Open your list of agents and click **New agent**.
4. Click **Skills**, then upload the CleanLanguage zip file.
5. Finish creating the agent as you normally would.
6. Link the agent to any of your business processes, following the standard Copilot Studio steps.

Whole company: an administrator can create the agent once in Copilot Studio, then publish and deploy it to the organization through the standard Copilot Studio process, so everyone writes with CleanLanguage without building their own agent. Availability is a deliberate step, not automatic on publish.

### Microsoft 365 Copilot agent

Use this if you do not have Copilot Studio. A Microsoft 365 Copilot agent caps its instructions at 8000 characters, so paste `cleanlanguage-instructions-8k.md` as the instructions and add the full standard as reference.

1. Download the [8k instructions](https://cleanlanguage.ai/downloads/cleanlanguage-instructions-8k.md). It saves as `cleanlanguage-instructions-8k.md`.
2. Open Microsoft 365 Copilot on a computer.
3. Open the agents panel and click **New agent**. Copilot offers to build the agent for you or to let you set it up yourself; click **Skip** to customize it yourself.
4. Name it CleanLanguage, and add a short description.
5. Open `cleanlanguage-instructions-8k.md`, copy all of it, and paste it into the **Instructions** box.
6. Find the option to add specific websites, and add `https://cleanlanguage.ai/downloads/cleanlanguage-instructions.md` as reference the agent can consult; the pasted instructions are what it follows.
7. Click **Create**, then select the CleanLanguage agent whenever you write.

No agent access? Attach `cleanlanguage-instructions.md` to a normal Copilot chat and say: `Follow these writing rules for this conversation.`

## Other AI systems

CleanLanguage works with local models, API-based assistants, and other systems that accept custom instructions, project knowledge, system prompts, or uploaded reference files.

1. Download the [portable CleanLanguage instructions](https://cleanlanguage.ai/downloads/cleanlanguage-instructions.md).
2. Save the file or copy its contents.
3. Add it to the AI tool as custom instructions, project knowledge, a system prompt, or an attached reference file.
4. Enter:

```text
Use the CleanLanguage instructions for every response unless I explicitly tell you not to.
```

## Technical installation

### Claude Code

```bash
mkdir -p .claude/skills
cp -R /path/to/cleanlanguage/cleanlanguage/skills/cleanlanguage .claude/skills/cleanlanguage
```

### Gemini CLI

```bash
gemini skills install https://github.com/jposluns/cleanlanguage.git \
  --path cleanlanguage/skills/cleanlanguage
```

Add `--scope workspace` for a project-specific installation. Verify discovery with:

```bash
gemini skills list
```

### ChatGPT package creation

```bash
/path/to/cleanlanguage/tools/release-package.sh
```

This builds `dist/cleanlanguage.zip` in the clone, whatever your working directory, from the files committed at HEAD, with every entry under 1 `cleanlanguage/` folder, as the Claude article [Creating custom skills](https://support.claude.com/en/articles/12512198-creating-custom-skills) describes: `cleanlanguage/SKILL.md` beside its `references/`, the agent configuration, the icons, and the licence and notice files. To check a release, build at the commit that release was built from, with the same zip binary, and compare the checksum of your build with the checksum the release publishes; 2 successful builds from unmodified checkouts of the same commit, with the same zip binary, give the same bytes. Before it publishes a release, the release workflow tags the commit it built or confirms that the release's tag on origin already names that commit, so build at that tag: `git -C /path/to/cleanlanguage fetch --tags origin` fetches the tags, and `git -C /path/to/cleanlanguage checkout v<version>` checks one out. Builds at v1.0.14 to v1.0.17 put the entries at the archive root instead, builds at v1.0.12 and v1.0.13 also put every entry under a `cleanlanguage/` folder, and v1.0.11 and earlier have no `tools/release-package.sh`. A build at another commit can give different bytes: the packaged files and the packager can change from one commit to another, and every entry carries the commit time, rounded to an even second.

## Package contents and assurance

`cleanlanguage.zip` contains `SKILL.md`, the reference material, the agent configuration, the icons, and the licence and notice files, all inside 1 `cleanlanguage/` folder. It contains no executable code and makes no network calls. In releases after version 1.0.19, the reference material includes `auto-update.md`, which is for the Claude Code plugin alone; anywhere else that file tells the assistant to stop at its first paragraph.
