# CleanLanguage.ai link-preview tags

- og:title: CleanLanguage.ai - Precise, direct, natural AI writing
- og:description: Free writing rules, installed as a skill in any AI assistant or development environment.
- og:image:alt: CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install once, anywhere.
- Image URL: https://cleanlanguage.ai/images/cleanlanguage-card.png
- Source: site/images/cleanlanguage-card.png, built in this repository with node .baseline/build_card.js --data .baseline/site-card.toml --out <folder> (baseline 1.17.0, centred layout) in Chromium 153.0.8010.12, 1200 x 630 px
- cleanlanguage-card.png SHA-256: 1bd029da1c742e1731edf2e33add49f203aaa186ae782e7c3747d30885deef29 (170109 bytes)

## Tag block for the page head

```html
<link rel="canonical" href="https://cleanlanguage.ai/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="CleanLanguage.ai">
<meta property="og:url" content="https://cleanlanguage.ai/">
<meta property="og:title" content="CleanLanguage.ai - Precise, direct, natural AI writing">
<meta property="og:description" content="Free writing rules, installed as a skill in any AI assistant or development environment.">
<meta property="og:image" content="https://cleanlanguage.ai/images/cleanlanguage-card.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install once, anywhere.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="CleanLanguage.ai - Precise, direct, natural AI writing">
<meta name="twitter:description" content="Free writing rules, installed as a skill in any AI assistant or development environment.">
<meta name="twitter:image" content="https://cleanlanguage.ai/images/cleanlanguage-card.png">
<meta name="twitter:image:alt" content="CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install once, anywhere.">
```

## Instructions

Instructions for the CleanLanguage.ai agent: the card is site/images/cleanlanguage-card.png in this repository, and it is served at https://cleanlanguage.ai/images/cleanlanguage-card.png. Add the tag block above to the head of every page, with canonical and og:url set to that page's own URL. After deployment, verify that https://cleanlanguage.ai/images/cleanlanguage-card.png returns HTTP 200 with Content-Type image/png, and that its SHA-256 equals the cleanlanguage-card.png SHA-256 recorded above (1bd029da1c742e1731edf2e33add49f203aaa186ae782e7c3747d30885deef29) and its size is 170109 bytes. To rebuild the card, run node .baseline/build_card.js --data .baseline/site-card.toml --out <folder> in this repository (baseline 1.17.0, centred layout), then copy <folder>/cleanlanguage-card.png to site/images/cleanlanguage-card.png and check that the builder prints RESULT: pass and Teams crop: cut at the edges: nothing. If the rebuilt card has a different SHA-256 or byte count, record the new values above.
