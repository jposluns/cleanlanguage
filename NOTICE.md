# Notice

## Scope

Except where otherwise noted, all material in the Clean Language repositories, including the Clean Language skill, the cleanlanguage.ai website content, markup, and styles, and the code, is licensed under the Apache License, Version 2.0 (SPDX: `Apache-2.0`). The skill zip and the plugin are the distributed material; the cleanlanguage.ai site is the hosted material; the development-only material, including `.baseline/card-fonts/`, `tools/vendor/`, `.aiqt/`, `.claude/rules/aiqt/`, `.claude/rules/security/`, and `plugin/aiqt-guardrails-hooks/`, lives in the development repository. The licence text is in [LICENSE](LICENSE). Adopted material is noted below, and any third-party material retains its original licence.

This notice also ships in the skill zip and in the plugin, which hold only part of the material it covers. The public repository, https://github.com/jposluns/cleanlanguage, keeps the skill, the adopter documentation, the plugin and marketplace manifests, and the plugin workflows; the development repository holds those files too, beside the development-only material. Apart from the baseline's own `tools/card-fonts/` and the `logos/` quoted from the baseline's NOTICE.md, which are paths in the baseline package, each path in this notice is a path in the development repository.

## Clean Language

Copyright 2026 Jeff Posluns

The original Clean Language material is licensed under the Apache License, Version 2.0 (SPDX: `Apache-2.0`).

Canonical licence:
https://www.apache.org/licenses/LICENSE-2.0

Suggested attribution:

> Clean Language by Jeff Posluns, https://cleanlanguage.ai, licensed under the Apache License, Version 2.0.

(Add "Changes were made." if you modified it.)

## Related work

Clean Language is developed independently. If you know of another project working toward the same goal, please tell the Clean Language maintainer so the efforts can align and support each other.

## Site template

Site template: the shared site template (baseline 1.17.0, https://posluns.ca/baseline/) is Copyright 2026 Jeff Posluns and is licensed under the Apache License, Version 2.0, with 3 exceptions; its licence text and its NOTICE.md travel with the copied files. The fonts Newsreader, Public Sans, JetBrains Mono and Dancing Script and, where present, the card builder's Inter fonts are licensed by their authors under the SIL Open Font License 1.1; each font's licence file travels with its font files. The GitHub Invertocat, the LinkedIn [in] bug and the ORCID iD icon are trademarks of their owners, used under their owners' published terms as recorded in the NOTICE.md that travels with the marks, and are not covered by the Apache License 2.0 grant. The project names that the logos carry (SecureConfig, OPFiles, AuditThis, CleanLanguage, AIQT, GRC Library, VendorReplies and NodeKeeper) and the projects' domain names are the projects' own names and marks, for which the Apache License 2.0 grants no permission beyond what its section 6 allows.

## Skill icon

The skill and plugin icon `cleanlanguage/assets/CL_icon.svg` is a byte copy of the template logo `site/assets/baseline/logos/cleanlanguage.svg`, and `cleanlanguage/assets/CL_icon.png` is a rendering of it. The template's own NOTICE.md, `site/assets/baseline/NOTICE.md`, travels with the copied site files, as the Site template section says, but not with the icon copy in the skill zip and the plugin. That icon copy is carried with this quoted notice instead. The template's NOTICE.md gives the copyright line and the logo grant as follows, where `logos/` is a path in the baseline package, copied in part to `site/assets/baseline/logos/` in the development repository (7 of the 8 logos, all but NodeKeeper's, with the site's own favicon `site/assets/baseline/logos/cleanlanguage-favicon.svg` and touch icon `site/assets/baseline/logos/cleanlanguage-touch.png`, which the logo grant of the template's NOTICE.md does not name, so they fall under the template's Apache License 2.0 alone, not under the logo grant quoted below):

> Copyright 2026 Jeff Posluns

> The 8 logos in `logos/` (the 7 project logos and NodeKeeper's) are offered under the Apache License 2.0 as artwork, to the extent that any rights exist in them.

## Card builder fonts

The Inter font files in `.baseline/card-fonts/` (Inter 4.000, Copyright 2016 The Inter Project Authors), copied byte for byte from the baseline's `tools/card-fonts/`, are licensed under the SIL Open Font License 1.1. Their licence is `.baseline/card-fonts/inter-LICENSE.txt` and must travel with them. They are used only by `.baseline/build_card.js` to render link-preview images, and are not served.

## Vendored HTML5 parser

Two checks in `tools/build-site.py` read pages with an HTML5 parser vendored under `tools/vendor/`, unpacked unchanged from the PyPI wheels named below: the robots meta check of every draft, preview and noindex page, and the main merge guard. Each page is parsed in a separate Python process that imports the parser from `tools/vendor/`. `tools/vendor/SHA256SUMS` records the SHA256 of every vendored file, `tools/build-site.py` pins the SHA256 of that manifest, and both checks refuse every page when the manifest or a file does not match. They are used only by that tool, and are not served or shipped in the skill zip or the plugin.

- html5lib 1.1 (`html5lib-1.1-py2.py3-none-any.whl`, SHA256 `0d78f8fde1c230e99fe37986a60526d7049ed4bf8a9fadbad5f00e22e58e041d`), Copyright (c) 2006-2013 James Graham and other contributors, licensed under the MIT License (SPDX: `MIT`). Its licence is `tools/vendor/html5lib-1.1.dist-info/LICENSE`.
- six 1.17.0 (`six-1.17.0-py2.py3-none-any.whl`, SHA256 `4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274`), Copyright (c) 2010-2024 Benjamin Peterson, licensed under the MIT License (SPDX: `MIT`). Its licence is `tools/vendor/six-1.17.0.dist-info/LICENSE`.
- webencodings 0.5.1 (`webencodings-0.5.1-py2.py3-none-any.whl`, SHA256 `a0af1213f3c2226497a97e2b3aa01a7e4bee4f403f95be16fc9acd2947514a78`), Copyright (c) 2012 by Simon Sapin, licensed under the BSD 3-Clause License (SPDX: `BSD-3-Clause`). Its wheel carries no licence file, so its licence, from the upstream repository at tag v0.5.1, follows.

The licence of webencodings 0.5.1, as plain text indented by 4 spaces:

    Copyright (c) 2012 by Simon Sapin.

    Some rights reserved.

    Redistribution and use in source and binary forms, with or without
    modification, are permitted provided that the following conditions are
    met:

        * Redistributions of source code must retain the above copyright
          notice, this list of conditions and the following disclaimer.

        * Redistributions in binary form must reproduce the above
          copyright notice, this list of conditions and the following
          disclaimer in the documentation and/or other materials provided
          with the distribution.

        * The names of the contributors may not be used to endorse or
          promote products derived from this software without specific
          prior written permission.

    THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
    "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
    LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
    A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
    OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
    SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
    LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
    DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
    THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
    (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
    OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

## Adopted governance rules

The Claude Code governance of the development repository is the AIQT Guardrails rule corpus and hooks, vendored under `.aiqt/`, `.claude/rules/aiqt/`, `.claude/rules/security/`, and `plugin/aiqt-guardrails-hooks/`, adopted from AIQT Guardrails by Jeff Posluns (https://aiqt.ai), licensed under the Apache License 2.0. See `.aiqt/pin.toml` for the adopted version and provenance. This supersedes the 3 governance rules previously vendored from `grc_library`. The pack ships no licence file of its own; the Apache License 2.0 text in [LICENSE](LICENSE) is the copy that covers it.

`plugin/aiqt-guardrails-hooks/hooks/hooks.json` is modified locally: its `git_discard` registration was removed by a maintainer decision. No other vendored file is changed by that decision. See the 2026-12-10 note in the [hooks-update] section of `.aiqt/pin.toml`, which records the local edit, the installed size and sha256 of hooks.json and how to restore the registration.

## Recommended, not embedded: AIQT

The Clean Language skill recommends AIQT (https://aiqt.ai) and does not embed it: the skill reproduces no AIQT text. Clean Language governs how prose reads; where AIQT is installed, the skill defers to it on conduct: acting, asking, checking work and sourcing claims.
