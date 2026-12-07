# Clean Language website

The `site/` directory contains the static website published at [cleanlanguage.ai](https://cleanlanguage.ai).

## Cloudflare Pages deployment

Connect the GitHub repository to Cloudflare Pages using these settings:

- Production branch: `main`
- Framework preset: `None`
- Build command: `bash tools/pages-build.sh`
- Build output directory: `site`
- Root directory: leave blank
- Environment variable `PYTHON_VERSION`: leave unset; the `.python-version` file at the repository root names the Python version (see below)

Add `cleanlanguage.ai` as the custom domain after the first deployment.

Cloudflare Pages publishes `site/` exactly as it is committed; the build changes no file. The template specification asks the build command to run the site's offline integrity gates (section 4, step 3). On the checked-out tree, [`tools/pages-build.sh`](../tools/pages-build.sh) runs 6 offline gates and no others: the owner's 5, `check-baseline-pin`, `check-security-txt`, `check-headers`, `check-inline-code` and `build-site --check`, and `check-palette`, which baseline 1.6.0 requires.
Each of these gates reads only the repository, with no network and no git history, except that `check-security-txt` also reads the clock: it fails once the `Expires` date in `site/.well-known/security.txt` has passed, so before then the owner chooses a new date and changes it in every file that holds it: that file, `tools/check-security-txt.py` and `tools/test-security-txt.py`. They need Python 3.11 or later; `check-inline-code` needs 3.14.

If any gate fails, or a gate file is missing, the build fails, that commit is not deployed, and the build log names the gate and the problem. Once the build command is set, a branch that does not yet contain `tools/pages-build.sh` also fails its build (bash exits 127 and no gate runs); merging `main` into that branch fixes it. Fix the cause in a pull request; never remove a gate to make a deploy pass. The same 6 gates also run in GitHub Actions on pull requests and on pushes to `main`. The site's other checks run in GitHub Actions, not in the build, on the triggers that each workflow sets: these are the other offline gates, such as `generate-sitemap.py` and `check-release-links.py`, and the checks that need git history or the network. [`tools/test-pages-build.py`](../tools/test-pages-build.py) fails if the build script stops running a listed gate or stops failing when a gate exits 1 or 3.

Cloudflare's [build image page](https://developers.cloudflare.com/pages/configuration/build-image/) (read on 3 November 2026) gives 3.13.3 as the default Python of its v3 build image, and the first Pages build of this site ran Python 3.13.3. The same page says that a project chooses another version with the `PYTHON_VERSION` environment variable or with a `.python-version` or `runtime.txt` file at its root directory, so the `.python-version` file at the repository root names a 3.14 release, 3.14.4. [`tools/test-pages-build.py`](../tools/test-pages-build.py) fails if `.python-version` is missing or names a version outside the versions that `check-inline-code` supports.

In GitHub Actions, each workflow that runs `check-inline-code`, directly or through a page check, first runs [`tools/check-python-version.py`](../tools/check-python-version.py), which, on Python 3.7 or later, exits 3 unless the runner's `python3` is exactly the release that `.python-version` names, so a runner image that moves to another release fails those workflows until `.python-version` is updated in a pull request. `tools/test-pages-build.py` reads the workflows in `.github/workflows` whose name ends in `.yml` and fails if a job whose steps name the gate, a page check, `tools/pages-build.sh` or `tools/release-dry-run.sh` has an `if:` or `continue-on-error`, or does not run that check exactly, with no other key, as its first step after checkout, or if no job names one. The check confirms only that the runner's interpreter matches the file; it says nothing about the Pages build image.

The same file names the Python of the Pages build, so an edit to `.python-version` also moves the Pages build to that release: merge it only once the pull request's Cloudflare Pages preview build passes.

Nothing in this repository verifies that Pages honours the file: the first line that the build script writes to the build log names the Python version, and so does the pass or fail line of `check-inline-code`; those lines show the version a build ran. If that version is older than 3.11, the script stops before any gate; if it is any version other than 3.14, `check-inline-code` exits 3 and fails the build. In either case, correct `.python-version` in a pull request; if the log shows that Pages ignores the file, set the `PYTHON_VERSION` environment variable in the Cloudflare Pages settings to the release that the file names.

To roll back, clear the build command in the Cloudflare Pages settings; Pages then publishes `site/` without running the gates.

## How the pages are made

The pages are generated on the shared site template (baseline) by [`tools/build-site.py`](../tools/build-site.py), from the sources in [`site-src/`](../site-src/) and the skill's own files. The generated pages are committed, so never edit one by hand: change its source, run `python3 -I tools/build-site.py`, and commit the source and the regenerated page together. `python3 -I tools/build-site.py --check` verifies that the committed `site/` is exactly what the sources produce, beside the hand-maintained files that `site-src/site.json` lists as `static_files`, and CI fails if it drifts. Its walk of `site/` skips `site/assets/baseline/`, the copied template, so it neither compares nor refuses an entry there; under every other path it refuses (exit 3, naming the path) an entry that is neither a regular file nor a folder, a symbolic link included.

## Site contents

Generated by `tools/build-site.py`:

- `index.html`: the home page
- `standard/index.html`: overview of the standard
- `examples/index.html`: before-and-after examples, generated from the skill's examples
- `patterns/index.html`: common AI-writing patterns and anti-patterns
- `install/index.html`: the downloads and the setup information for every AI system, with a button to each AI system's own setup page
- `install/claude/index.html`, `install/chatgpt/index.html`, `install/gemini/index.html`, `install/copilot/index.html`, `install/other-ai/index.html`: click-by-click setup for each AI system
- `verify/index.html`: plain-language download verification guide
- `instructions/index.html`: the full instructions as copyable plain text, embedding `downloads/cleanlanguage-instructions.md` exactly
- `channels/index.html`: context rules by channel and document type
- `checklist/index.html`: the quality checklist
- `demo/index.html`: a before-and-after example and a prompt to try
- `disclosure/index.html`: what the project claims, the limit of each claim, and the evidence, with the privacy policy and vulnerability disclosure links
- `license/index.html`: the licence page, assembled to the owner's licence page standard
- `404.html`: not-found page

The live site carries no `/draft/` (template 1.11.0): a new version for review is built under `/draft/` on the `draft` branch and reviewed at that branch's Cloudflare Pages deployment.

Copied and pinned:

- `assets/baseline/`: the template's stylesheets, scripts, fonts, logos and marks, copied byte for byte by [`tools/copy-baseline.py`](../tools/copy-baseline.py), pinned in [`.baseline/pin.toml`](../.baseline/pin.toml) and checked by [`tools/check-baseline-pin.py`](../tools/check-baseline-pin.py)

Hand-maintained or generated by other tools:

- `images/cleanlanguage-card.png`: social sharing preview image, committed byte
  for byte; its sources and provenance notes live in [`scripts/card/`](../scripts/card/)
- `downloads/`: the size-labelled portable Clean Language files. `cleanlanguage-instructions.md` is the canonical file and mirrors the largest rendering byte-for-byte; `cleanlanguage-instructions-29k.md` is that largest rendering, generated by `tools/build-portable-text.py`; `cleanlanguage-instructions-11k.md` and `cleanlanguage-instructions-8k.md` are hand-maintained condensations (at most 11000 and 8000 characters). Once a release with a plugin zip is published, `downloads/` also hosts that release's `cleanlanguage-plugin-<version>.zip` and `SHA256SUMS` (the sha256 lines of the 2 versioned zips, the skill zip first). The post-release pull request commits them: it commits the published plugin zip, removes the previous version's zip, and runs [`tools/set-release-links.py`](../tools/set-release-links.py) with `--checksum` and `--plugin-checksum` in 1 pass. The writer refuses a plugin zip that does not hash to `--plugin-checksum`, then writes `SHA256SUMS`, lists both files in `static_files` of `site-src/site.json`, and writes their 2 `_headers` rules. It does not remove the previous version's zip; the pull request removes it, as the site keeps only the current version. With or without `--plugin-checksum`, the writer refuses (exit 2, before any write, naming each file and saying to remove it in the same pull request) a run while `downloads/` holds any entry whose name starts with `cleanlanguage-plugin` other than the zip of the version the run leaves hosted, which `tools/check-release-links.py` would fail. `SHA256SUMS` is the record of the hosted version: without `--plugin-checksum`, the writer keeps the plugin side at the version it names, and with a published `--checksum` it refuses (exit 2, naming `--plugin-checksum`) a run whose kept skill line would not name that release and checksum, which `tools/check-release-links.py` would fail; so once a plugin zip is hosted, the post-release flip is the 1 pass with both flags, the published plugin zip committed and the previous version's zip removed. The writer also refuses (exit 2, before any write) a `SHA256SUMS` that is not 2 lines in sha256sum form, the skill zip line and then the plugin zip line, naming 1 version; and, while `--checksum` is the zero placeholder, it refuses `--plugin-checksum` and a run whose kept `SHA256SUMS` names `--version` or a later version, since until the release is published the hosted version must be below the release version. `downloads/` must be a real folder: the writer and the gates refuse a symbolic link there, also a broken one. While `SHA256SUMS` is absent, no plugin zip and no plugin line in `_redirects` may be committed. [`tools/check-release-links.py`](../tools/check-release-links.py) and [`tools/check-release-checksum-live.py`](../tools/check-release-checksum-live.py) check the hosted files
- `robots.txt`: crawler directives
- `.well-known/security.txt`: the security contact file (RFC 9116), checked by
  [`tools/check-security-txt.py`](../tools/check-security-txt.py)
- `sitemap.xml`: search-engine sitemap, generated from the pages by [`tools/generate-sitemap.py`](../tools/generate-sitemap.py) and verified byte for byte by a gate
- `_headers`: Cloudflare Pages security and caching headers, checked by
  [`tools/check-headers.py`](../tools/check-headers.py). The writer owns 2 exact-path rules, present only while their files are hosted: `/downloads/cleanlanguage-plugin-<version>.zip` (`application/zip`, an attachment named for the file, `noindex`, `public, max-age=31536000, immutable`) and `/downloads/SHA256SUMS` (`text/plain; charset=utf-8`, `noindex`, `public, max-age=300`). The writer refuses (exit 2, before any write) a `_headers` that does not exist, cannot be read, holds a carriage return (it must have LF line ends only, so the writer reads its lines as check 7 of `tools/check-headers.py` reads them), is not in blocks separated by 1 blank line and ending with 1 LF, or holds a block that a header line opens (an indented line that is not a comment, before any URL pattern of its block, such as a header line of a rule after a blank line inside it); each of these refusals gives the writer's own message, naming the line where it has one, before check 7 runs. Before any write it also runs check 7's own `parse()`, `hosted_files()` and `check()` on the `_headers` the run leaves, with the files the run leaves hosted (those check 7 finds under `downloads/`, since the run removes none, and `SHA256SUMS` when the run writes it), and refuses (exit 2) a run that check 7 would fail, relaying each problem check 7 reports, such as a hosted zip that is missing or is not a regular file, or whose `tools/check-headers.py` cannot be read, loaded or run
- `_redirects`: download shortcuts to the latest release assets, the old download names, and the retired paths: `/privacy/` to [posluns.ca/privacy](https://posluns.ca/privacy/), and the old icon paths to the pinned logos. While a plugin zip is hosted, it also holds the plugin latest line, `/downloads/cleanlanguage-plugin-latest.zip /downloads/cleanlanguage-plugin-<version>.zip 302`, for the version `downloads/SHA256SUMS` names; there is no unversioned plugin zip. [`tools/set-release-links.py`](../tools/set-release-links.py) rewrites it on each release.

When you add, remove, or restamp a page, regenerate the sitemap and commit it alongside the page: run `python3 tools/generate-sitemap.py --write`, then review the resulting change to `site/sitemap.xml`. The bare `python3 tools/generate-sitemap.py` verifies the committed file matches the pages, and CI fails if it drifts.
