# CleanLanguage.ai link-preview tags

The files card-safe.png, compare.png, platforms.png and sizes.png in this folder are not served: they are review images of the earlier card, with the line "A skill you install once, anywhere." and the small text "Free writing rules, installed as a skill in any AI assistant or development environment."

- og:title: CleanLanguage.ai - Precise, direct, natural AI writing
- og:description: Free writing rules for most AI assistants.
- og:image:alt: CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install in your AI assistant.
- Image URL: https://cleanlanguage.ai/images/cleanlanguage-card.png; the pages name it with ?v= and the first 12 digits of the SHA-256 of the file, which tools/build-site.py reads at each build
- Source: site/images/cleanlanguage-card.png, built in this repository with node .baseline/build_card.js --data .baseline/site-card.toml --out <folder> (baseline 1.20.0, centred layout) in Chromium 153.0.8010.12, 1200 x 630 px
- cleanlanguage-card.png SHA-256: 7784a3b4d228c5fe3181f084ce6cb28da6b2fe05c37330dec8f4e402c932da77 (171893 bytes)

## Tag block for the page head

```html
<link rel="canonical" href="https://cleanlanguage.ai/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="CleanLanguage.ai">
<meta property="og:url" content="https://cleanlanguage.ai/">
<meta property="og:title" content="CleanLanguage.ai - Precise, direct, natural AI writing">
<meta property="og:description" content="Free writing rules for most AI assistants.">
<meta property="og:image" content="https://cleanlanguage.ai/images/cleanlanguage-card.png?v=7784a3b4d228">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install in your AI assistant.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="CleanLanguage.ai - Precise, direct, natural AI writing">
<meta name="twitter:description" content="Free writing rules for most AI assistants.">
<meta name="twitter:image" content="https://cleanlanguage.ai/images/cleanlanguage-card.png?v=7784a3b4d228">
<meta name="twitter:image:alt" content="CleanLanguage.ai: Precise, direct, natural AI writing. A skill you install in your AI assistant.">
```

## Instructions

Instructions for the CleanLanguage.ai agent: the card is site/images/cleanlanguage-card.png in this repository, and it is served at https://cleanlanguage.ai/images/cleanlanguage-card.png. Add the tag block above to the head of every page, with canonical and og:url set to that page's own URL. After deployment, verify that https://cleanlanguage.ai/images/cleanlanguage-card.png returns HTTP 200 with Content-Type image/png, and that its SHA-256 equals the cleanlanguage-card.png SHA-256 recorded above (7784a3b4d228c5fe3181f084ce6cb28da6b2fe05c37330dec8f4e402c932da77) and its size is 171893 bytes. To rebuild the card, run node .baseline/build_card.js --data .baseline/site-card.toml --out <folder> in this repository (baseline 1.20.0, centred layout), then copy <folder>/cleanlanguage-card.png to site/images/cleanlanguage-card.png and check that the builder prints RESULT: pass and Teams crop: cut at the edges: nothing. If the rebuilt card has a different SHA-256 or byte count, record the new values above.
