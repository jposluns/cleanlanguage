# Changelog

This file lists the high-level changes in each release of CleanLanguage from version 1.0.16, newest first. Each section holds the release notes of 1 version.

It is generated from the release notes in [`release-notes/`](release-notes/) by `tools/build-changelog.py`. To change it, change the release notes and run that tool; do not edit it by hand.

The notes of a version, and so its section here, are normally added on the pull request that sets that version, before its release is published, so the newest section can name a version that the releases page does not list yet. The check that asks for them there is not a required check, and the release workflow does not read this file, so a section can also be added after its release is published.

The [releases page](https://github.com/jposluns/cleanlanguage/releases) lists every published release with its date and files, including the releases before 1.0.16, whose notes this repository does not keep.

## 1.0.20

- Set the skill version to 1.0.20 and moved the release date of the skill with it. Apart from the project name, which the next point covers, the text of the full skill and of its reference files is unchanged.
- The project name is now written as 1 word, CleanLanguage, where it stood as 2 words. This holds for the full skill and its anti-patterns reference file, the short skill, the descriptions of both plugin manifests and the display name of the Claude Code manifest, the display name and the default prompt of the agent configuration, NOTICE.md at the repository root and cleanlanguage/NOTICE.md with the suggested attribution, the licence section of README.md, the 4 instruction files of the website, the first paragraph of CHANGELOG.md and the title of the release. The internal names cleanlanguage and clean-language and all file names are unchanged, and so are the icon files, of which the SVG file still holds the 2-word form in its title.
- Added a second skill to the plugin, cleanlanguage-8k, a short form of the standard in 1 file of at most 8,000 bytes with no reference files, for a client that cuts a skill at 8,000 bytes or cannot open reference files; call it by name there. It leaves out some rules of the full skill and much of what the reference files hold. The full skill, cleanlanguage, stays the standard and the default, and the skill zip does not hold the short skill.
- Added a flat zip, cleanlanguage-flat-1.0.20.zip, with its .sha256 checksum, for tools that ask for a zip with the files at its top level; SHA256SUMS still names only the skill zip and the plugin zip.
- The Agent Plugins manifest of the plugin, cleanlanguage/plugin.json, now names the plugin icon under the logo and composerIcon keys of extensions.com.openai.interface; the icon files are unchanged.
- INSTALL.md now says that the plugin install command of Claude Code installs the plugin from the exact commit of the release that the shared marketplace names, where it said a release zip pinned by its SHA-256 checksum, and it describes the short skill.
- INSTALL.md now gives the list of the install page of the website as text, with the AI tools, what each takes and a link to the help page of each, and no longer gives click steps for Claude, ChatGPT, Gemini, Copilot Studio and Microsoft 365 Copilot, the copy command for Claude Code or the commands for Gemini CLI. It writes the project name as 1 word, CleanLanguage, and, for an upgrade from an old version, names the skill to remove by its internal name, clean-language.
- NOTICE.md at the repository root and cleanlanguage/NOTICE.md, which ships in the skill zip, the flat zip and the plugin, now name the newer version of the shared site template in the site template section.

## 1.0.19

- Set the skill version to 1.0.19.
- Restored the question in the Accuracy section of the quality checklist that asks whether the output invented a citation or reattached a claim to a different source; the skill already carries the matching rule unchanged.
- Updated INSTALL.md and the install page of the website so that Claude Code adds the shared jposluns/plugins marketplace and installs the plugin from it, pinned by its SHA-256 checksum to a release zip rather than the repository head.
- Added CHANGELOG.md at the repository root, which gathers the release notes kept in release-notes/ into 1 file, newest first; the repository does not keep the notes of its earliest releases.
- Updated NOTICE.md at the repository root and cleanlanguage/NOTICE.md, which ships in the skill zip and the plugin, so that the skill icon section cites the logo grant of the template notice rather than 1 of its numbered items, and that the note on the locally edited hooks.json names the hooks-update section of .aiqt/pin.toml as the record of that edit.

## 1.0.18

- Set the skill version to 1.0.18. The skill text is otherwise unchanged.
- Repackaged the skill zip so that every file sits in 1 folder named cleanlanguage, the layout that the Claude guide to custom skills describes.
- Replaced the skill and plugin icon with the logo of the website home page.
- NOTICE.md at the repository root and cleanlanguage/NOTICE.md, which ships in the skill zip and the plugin, now carry the logo notice of the site template for the skill icon.
- Changed the brand colour of the skill from hex 145c3b to the brand green of the site palette, hex 59a847.
- The maintainer tested the wrapped skill zip on 10 December 2026, and it loaded in Copilot Studio, Claude, Codex and ChatGPT.

## 1.0.17

- Set the skill version to 1.0.17. The skill is otherwise unchanged.
- Added the packaged plugin as a zip, with a SHA256SUMS file to check it.

## 1.0.16

- Set the skill version to 1.0.16.
- Released under the Apache License 2.0.
