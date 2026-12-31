#!/usr/bin/env python3
"""check_palette.py: the contrast gate for a site's palette (baseline 1.6.0 and later; matrix tokens from 1.7.0;
heat step distances from 1.8.0; family and component tokens from 1.9.1).

Reads the package's palettes.css and, optionally, the site's own site-palette.css (loaded after it), works out the
value of every palette token on <html class="site-<name>"> in each of the 6 states a page can be in (device light
or dark, with no data-scheme, data-scheme="light" or data-scheme="dark"), and checks every pairing that
contrast-report.txt checks, with the same thresholds: text pairs 4.5:1, the focus ring and the strong rule 3:1,
rainbow ink on its slice 3:1; from 1.7.0 also the matrix tints (text on the row tints and heat steps 4.5:1, the
focus ring on the row tints 3:1) and the column-group accents as text on every surface and tint (4.5:1), so a
palette from before 1.7.0, which lacks these tokens, fails. From 1.17.3 the heading ink --heading-fg, declared in
every site block of palettes.css (one gold for every site), is checked as text (4.5:1) on every surface a heading sits on
(--bg, --band-tint-bg, --box-bg, --surface-raised and --callout-bg; --surface-raised is checked in its own right
because the source view and the banner's narrow panel paint it directly, so a site's --box-bg override cannot stand
in for it) and must be at least 5.0 apart from --text in OKLab (x 100) on those surfaces. On dark bands
--band-dark-heading (from 1.17.3 --banner-ink in light mode and in dark mode the band's own dark gold, #d1b55d,
independent of --heading-fg) is checked as text (4.5:1) on --band-dark-bg and must be at least 15.0 apart from
--band-dark-fg in OKLab (x 100), so the band's heading is obviously not its text. A palette without its own heading
colours (palettes.css before 1.17.3, where --heading-fg falls back to var(--text)) fails: replace palettes.css and
this gate together. Also from 1.17.3 the wide banner's text, in every banner variant (.banner and .banner-fill
alike, but not an approved title area, SPECIFICATION.md section 4, item 4; through 1.17.0 a filled title's gradient sat on the bare picture, a ground this gate cannot check), sits on the
--banner-scrim backing: --banner-ink (the title, declared in every site block of palettes.css, one pale gold for
every site) and --banner-tagline are each checked as text (4.5:1) on --banner-scrim. Each state requires its site's
--banner-ink in palettes.css, and the resolved ink must be at least 5.0 apart from --text in OKLab (x 100). The
title and tagline must be at least 5.0 apart in OKLab (x 100) in both layouts: --banner-ink and --banner-tagline on
the wide banner, --heading-fg and --text on the narrow panel. The 3 gold inks, --heading-fg, --banner-ink and
--band-dark-heading (FIXED_INKS below), are fixed fleet branding, not site-owned: from 1.17.3 the gate fails a
site-palette.css that declares any of them, whatever the value, valid or not, under any spelling of the name,
escaped or in another case (FIXED_INK_RULING below), and goes on checking the rest of the site palette: when the reader
cannot take the file, every gold-ink declaration is left out of the other checks, which the result line says, and
anything else the reader cannot take still fails closed. From 1.8.0 the focus ring inside a heat cell is drawn in
--text (baseline.css), so --focus is not checked on the heat steps; instead neighbouring heat steps must lie at
least 2.5 apart in OKLab (x 100), so the 5 steps stay distinguishable. It also checks that the 3 light states agree
on every token and the 3 dark states agree, so an override written in only 1 of a scheme's 2 forms fails.

From 1.9.1 it also reads the package's baseline.css (by default the one beside palettes.css; --baseline sets it),
in the order a page loads them: palettes.css, site-palette.css, baseline.css. baseline.css declares the family
tokens (gold, silver, the 3 ordering colours) and the component tokens (chips, buttons, navigation, rails, the
install picker, the search input, tags, table headers, from 1.11.2 the warm inline ink --ink-warm and, from 1.11.3
through 1.17.0, the heading ink --heading-fg; from 1.17.3 --heading-fg, the ink of every page title and section
heading, is declared in every site block of palettes.css instead, and baseline.css only reads it) inside :where(),
so a site may override any of them in site-palette.css with no template change, except the 3 gold inks (FIXED_INKS),
which from 1.17.3 no site may override; this gate resolves each component token through the palette token it names
(var(--...)) or the site's override, and checks every pair in COMPONENT_PAIRS and FAMILY_PAIRS below. From 1.18.0
baseline.css also declares the statement's emphasis --statement-em-fg (.statement em), by default var(--accent); a
site may set it to var(--heading-fg), the heading colour, and the gate checks it as text (4.5:1) on --bg.

From 1.21.0 it also looks in the site's own site.css, for a declaration of a gold ink (FIXED_INKS) and for nothing
else: the file that --site-css names, or without that option the site.css beside the site palette, if there is one.
A line says which file was read, or that none was. A site with a site.css and no site palette gives --site-css. An
@property rule with the name of a gold ink fails too, and so do an @import, a comment that does not end and a name with a backslash directly before "(", also in a comment or a string. A gold
ink also fails where it changes nothing, in the condition of an @supports or a @container rule or in a selector: this check does not tell these apart. For a site with an approved
title area of its own (OWN_TITLE_AREA below) the lines on the wide banner are left out, because no visitor sees that
banner; a value of it that misses its threshold still fails and is still printed.

Usage (from the repository root; Python 3 standard library only, no network):
  python3 .baseline/check_palette.py --site grclibrary \
      --palettes assets/baseline/palettes.css --site-palette assets/site-palette.css [--site-css assets/site.css]
--site may be repeated; without it every site in palettes.css is checked. Without --palettes the tool reads
the palettes.css of the package it sits in (../palettes.css).

Exit status: 0 when every check passes; 1 when any pairing misses its threshold, the states of a scheme disagree, a
site palette or a site.css declares a gold ink (FIXED_INKS below), or an input cannot be read or evaluated (the gate fails
closed); 2 for a usage error. site-palette.css may hold only palette tokens (custom properties named in TOKENS,
RAINBOW, FAMILY or COMPONENT below, except FIXED_INKS) in rules whose selector targets the <html> element; anything
else is reported as a failure.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

TOKENS = ["bg", "surface-raised", "surface-sunken", "text", "text-muted", "rule", "rule-strong", "accent",
          "on-accent", "link", "link-hover", "focus", "selection", "code-bg", "callout-bg", "glow", "brand",
          # matrix tables (from 1.7.0)
          "row-tint", "row-hover"] + ["heat-%d" % i for i in range(5)] + ["grp-%d" % i for i in range(1, 7)]
# Family and component tokens (from 1.9.1), declared in baseline.css; a site may override them in site-palette.css,
# except FIXED_INKS below (bands, banner, pair and boxes from 1.11.0; ink-warm from 1.11.2; heading-fg from
# 1.11.3; statement-em-fg from 1.18.0).
FAMILY = ["gold", "gold-rule", "silver", "ord-progress", "ord-speed", "ord-cost"]
COMPONENT = ["chip-fg", "chip-border", "chip-hover-fg", "chip-hover-border", "chip-pressed-fg", "chip-pressed-border",
             "chip-unavailable-fg", "chip-unavailable-bg", "chip-unavailable-border", "button-fg", "button-border", "button-hover-fg",
             "button-hover-border", "nav-fg", "nav-hover-fg", "nav-current-fg", "rail-fg", "rail-hover-fg",
             "rail-current-fg", "picker-fg", "picker-hover-fg", "picker-current-fg", "picker-current-rule", "input-fg",
             "input-bg", "input-border", "input-placeholder", "tag-fg", "tag-border", "tag-accent-fg",
             "tag-accent-border", "th-fg", "th-rule",
             # from 1.11.0: the bands
             "band-tint-bg", "band-dark-bg", "band-dark-fg", "band-dark-heading", "band-dark-link", "band-dark-focus",
             # from 1.11.0: the banner frame, the before-and-after boxes and the card grid
             "banner-from", "banner-to", "pair-before-bg", "pair-before-bg-on-tint", "pair-after-bg", "pair-panel-bg",
             "box-bg", "box-border",
             # from 1.11.2: the warm inline ink (span.warm)
             "ink-warm",
             # from 1.18.0: the statement's emphasis (.statement em), by default var(--accent)
             "statement-em-fg",
             # from 1.11.3 the heading ink of plain and tinted bands; from 1.17.3 the ink of every page title and
             # section heading (h1, h2, h3 and .doc h4), declared in every site block of palettes.css (one gold for
             # every site)
             "heading-fg",
             # from 1.17.3: the wide banner's title ink, tagline ink and the solid backing both sit on
             "banner-ink", "banner-tagline", "banner-scrim"]
# (foreground, [grounds], threshold): text 4.5:1; the boundary of a control 3:1. Tokens not listed are decorative.
COMPONENT_PAIRS = (
    [(t, ["bg"], 4.5) for t in ["chip-fg", "chip-hover-fg", "chip-pressed-fg", "nav-fg",
                                "nav-hover-fg", "nav-current-fg", "rail-fg", "rail-hover-fg", "rail-current-fg",
                                "picker-fg", "picker-hover-fg", "picker-current-fg", "tag-accent-fg", "th-fg"]]
    + [(t, ["bg"], 3.0) for t in ["chip-border", "chip-hover-border", "chip-pressed-border", "input-border"]]
    # An unavailable chip is an inactive control, exempt from the 4.5:1 text rule; its text is held at 3:1 on its fill.
    + [("chip-unavailable-fg", ["chip-unavailable-bg"], 3.0)]
    + [(t, ["bg", "code-bg"], 4.5) for t in ["button-fg", "button-hover-fg"]]
    + [(t, ["bg"], 3.0) for t in ["button-border", "button-hover-border"]]
    + [("input-fg", ["input-bg"], 4.5), ("input-placeholder", ["input-bg"], 4.5), ("tag-fg", ["bg", "surface-sunken"], 4.5)]
    # from 1.11.0: text on a tinted band (the page's text tokens on --band-tint-bg) and on a dark band
    + [(t, ["band-tint-bg"], 4.5) for t in ["chip-fg", "nav-fg", "th-fg", "tag-fg"]]
    + [(t, ["band-dark-bg"], 4.5) for t in ["band-dark-fg", "band-dark-heading", "band-dark-link"]]
    + [("band-dark-focus", ["band-dark-bg"], 3.0)]
    # from 1.11.0: the page's text, muted labels, links and the after box's accent label on each box surface
    + [("text", ["pair-before-bg", "pair-before-bg-on-tint", "pair-after-bg", "pair-panel-bg", "box-bg"], 4.5),
       ("text-muted", ["pair-before-bg", "pair-before-bg-on-tint", "pair-after-bg", "box-bg"], 4.5),
       ("link", ["pair-before-bg", "pair-before-bg-on-tint", "pair-after-bg", "pair-panel-bg", "box-bg"], 4.5),
       ("accent", ["pair-after-bg", "box-bg"], 4.5)]
    # from 1.11.2: the warm inline ink (span.warm) as text on 10 grounds: the 5 surfaces, the 2 row tints,
    # band-tint-bg, pair-after-bg and box-bg
    + [("ink-warm", ["bg", "surface-raised", "surface-sunken", "code-bg", "callout-bg",
                     "row-tint", "row-hover", "band-tint-bg", "pair-after-bg", "box-bg"], 4.5)]
    # from 1.18.0: the statement's emphasis (.statement em) as text on --bg, the ground of the hero
    + [("statement-em-fg", ["bg"], 4.5)]
    # from 1.11.3 the heading ink of plain and tinted bands; from 1.17.3 every page title and section heading
    # reads it, so it is checked as text on every surface a heading sits on: the page and plain band (--bg), the
    # tinted band (--band-tint-bg), the card-grid box and entry card (--box-bg, by default --surface-raised),
    # --surface-raised itself, in its own right, because the source view and the banner's narrow panel paint it
    # directly, so a site that overrides --box-bg still has its headings checked on the raised surface, and the
    # callout (--callout-bg). A dark band's headings keep --band-dark-heading, checked on --band-dark-bg above.
    + [("heading-fg", ["bg", "band-tint-bg", "box-bg", "surface-raised", "callout-bg"], 4.5)]
    # from 1.17.3 the wide banner's title (--banner-ink) and tagline (--banner-tagline) sit on the solid
    # --banner-scrim backing over the picture in every banner variant (.banner and .banner-fill alike; an approved
    # title area, OWN_TITLE_AREA below, has its own colours, which this gate does not judge), so each
    # is checked as text on that actual backing, with any permitted site override resolved. The checks below
    # also enforce title/tagline separation on both layouts and hold --banner-ink apart from --text.
    + [("banner-ink", ["banner-scrim"], 4.5), ("banner-tagline", ["banner-scrim"], 4.5)])
# A linked card that is lit (from 1.21.0): each text on every ground where such a card stands, with LIT_SHARE of the gold over it,
# as baseline.css draws it: (texts, the gold, the grounds).
LIT_SHARE = 0.15
LIT_CARDS = [(["link-hover", "text"], "gold", ["bg", "band-tint-bg", "box-bg", "surface-raised", "surface-sunken", "callout-bg"]),
             (["band-dark-link", "band-dark-fg"], "band-dark-heading", ["band-dark-bg"])]
FAMILY_PAIRS = [(t, ["bg"], 4.5) for t in ["gold", "silver", "ord-progress", "ord-speed", "ord-cost"]]
RAINBOW = (["rainbow-%d" % i for i in range(1, 7)] + ["rainbow-join-%d" % i for i in range(1, 7)]
           + ["rainbow-ink-%d" % i for i in range(1, 7)] + ["band-grey"])
SURFACES = ["bg", "surface-raised", "surface-sunken", "code-bg", "callout-bg"]
TEXT_FG = ["text", "text-muted", "link", "link-hover", "accent"]
EXTRA = [  # (label, foreground, background, threshold), as in contrast-report.txt
    ("on-accent on accent", "on-accent", "accent", 4.5),
    ("text on selection", "text", "selection", 4.5),
    ("text on glow", "text", "glow", 4.5),
    ("focus on bg", "focus", "bg", 3.0),
    ("focus on surface-raised", "focus", "surface-raised", 3.0),
    ("focus on surface-sunken", "focus", "surface-sunken", 3.0),
    ("rule-strong on bg", "rule-strong", "bg", 3.0),
    ("rule-strong on surface-raised", "rule-strong", "surface-raised", 3.0),
]
# Matrix tints (from 1.7.0), as in contrast-report.txt: every text token on the 2 row tints; --text, --link and
# --link-hover on the 5 heat steps (baseline.css draws a heat cell's own text in --text, so muted text and the accent
# never sit on a heat step); the focus ring on the 2 row tints at 3:1 (from 1.8.0 a heat cell's ring is drawn in
# --text); each column-group accent as text on the 5 surfaces and the 2 row tints; and, from 1.8.0, the OKLab
# distance between neighbouring heat steps (HEAT_MIN_STEP, as in gen_palettes.py).
ROW_TINTS = ["row-tint", "row-hover"]
HEATS = ["heat-%d" % i for i in range(5)]
HEAT_FG = ["text", "link", "link-hover"]
GRPS = ["grp-%d" % i for i in range(1, 7)]
HEAT_MIN_STEP = 0.025
INK_MIN_DISTANCE = 0.05  # 5.0 on the reported OKLab x 100 scale
DARK_BAND_MIN_DISTANCE = 0.15  # 15.0: a dark band's heading must be obviously not its text
# Inks whose bundled values must come from the generator's per-site blocks.
SITE_INKS = ("heading-fg", "banner-ink")
# The gold inks (from 1.17.3): fixed fleet branding, not site-owned, so a site-palette.css or a site.css that declares any of
# them fails, whatever the value.
FIXED_INKS = ("heading-fg", "banner-ink", "band-dark-heading")
FIXED_INK_RULING = "every heading ink is gold on every site, and no site may override it"
# The sites whose title area the owner approved by eye (SPECIFICATION.md section 4, item 4): their visitors do not see
# the wide banner of the template, so its lines are printed only when they fail.
OWN_TITLE_AREA = ("vendorreplies",)
# The 6 states: (device prefers dark, data-scheme attribute or None) and the scheme each shows.
STATES = [(False, None, "light"), (False, "light", "light"), (True, "light", "light"),
          (True, None, "dark"), (False, "dark", "dark"), (True, "dark", "dark")]


class CheckError(Exception):
    pass


# ------------------------------------------------------------------ contrast (WCAG 2.x)
def parse_hex(v):
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", v.strip(" \t\n\r\f"))
    if not m:
        return None
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rel_lum(rgb):
    def ch(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def oklab(rgb):
    """OKLab coordinates of an sRGB colour (Ottosson's matrices, as in gen_palettes.py)."""
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


# ------------------------------------------------------------------ a small CSS reader
CSS_SPACE = " \t\n\r\f"
LEXEME = re.compile(r"""
    (?P<comment>/\*.*?\*/) |
    (?P<string>"(?:\\.|[^"\\\n\r\f])*"|'(?:\\.|[^'\\\n\r\f])*') |
    (?P<group>[\[\]()]) |
    (?P<delimiter>[{};]) |
    (?P<unsupported>/\*|["'\\\x00\v]|(?<![\w-])(?i:url)\((?![ \t\n\r\f]*["']))
""", re.S | re.X)


def css_structure(css, path):
    """Replace comments with whitespace and mask delimiters inside strings and groups."""
    # Keep offsets aligned so structure identifies boundaries in the original tokens.
    clean, structure = list(css), list(css)
    groups = []
    for token in LEXEME.finditer(css):
        item = token[0]
        kind = token.lastgroup
        if kind == "comment":
            clean[token.start():token.end()] = structure[token.start():token.end()] = " " * len(item)
        elif kind == "string":
            structure[token.start():token.end()] = "~" * len(item)
        elif kind == "unsupported":
            raise CheckError("%s: cannot tokenize CSS near %r" % (path, css[token.start():token.start() + 24]))
        elif kind == "group":
            if item in "([":
                groups.append(item)
            elif not groups or groups.pop() != {")": "(", "]": "["}[item]:
                raise CheckError("%s: unbalanced CSS group" % path)
        elif groups:
            structure[token.start()] = "~"
    if groups:
        raise CheckError("%s: unbalanced CSS group" % path)
    return "".join(clean), "".join(structure)


def block_spans(css, structure, path):
    """Yield the offsets of each top-level rule prelude, opening brace and closing brace."""
    i, depth = 0, 0
    for token in re.finditer(r"[{};]", structure):
        if depth == 0:
            if token[0] != "{":
                raise CheckError("%s: unsupported CSS statement near %r" % (path, css[i:token.end()].strip()[:80]))
            j = token.start()
        if token[0] == "{":
            depth += 1
        elif token[0] == "}":
            depth -= 1
            if depth == 0:
                k = token.start()
                yield i, j, k
                i = token.end()
    if depth:
        raise CheckError("%s: unbalanced braces" % path)
    if css[i:].strip(CSS_SPACE):
        raise CheckError("%s: text after the last rule: %r" % (path, css[i:].strip(CSS_SPACE)[:40]))


def blocks(css, structure, path):
    """Yield a rule prelude and the original and masked bodies for each top-level block."""
    for start, opening, closing in block_spans(css, structure, path):
        yield css[start:opening].strip(CSS_SPACE), css[opening + 1:closing], structure[opening + 1:closing]


def split_top(s, sep=","):
    out, depth, cur = [], 0, ""
    for c in s:
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if c == sep and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    out.append(cur)
    return [x.strip(CSS_SPACE) for x in out]


CSS_IDENT = r"(?:[a-zA-Z_]|-[a-zA-Z_-])[a-zA-Z0-9_-]*"
SIMPLE = re.compile(rf"""\s*(?:
    (?P<root>:root) |
    (?P<html>html)(?![\w-]) |
    \.(?P<cls>{CSS_IDENT}) |
    \[\s*data-scheme\s*(?:=\s*(?P<q>["']?)(?P<val>[\w-]+)(?P=q))?\s*\] |
    :(?P<fn>not|is|where)\(
)""", re.X | re.ASCII)


def parse_compound(sel):
    """Parse a compound selector that can target <html>. Returns a list of parts, or None when the
    selector has a combinator or any part that cannot match the root element alone."""
    parts, i, s = [], 0, sel.strip(CSS_SPACE)
    if not s:
        return None
    while i < len(s):
        m = SIMPLE.match(s, i)
        if not m or m.end() == i:
            return None
        if m.group("root"):
            parts.append(("root",))
        elif m.group("html"):
            if i:
                return None
            parts.append(("html",))
        elif m.group("cls"):
            parts.append(("cls", m.group("cls")))
        elif m.group("fn"):
            depth, k = 1, m.end()
            while k < len(s) and depth:
                if s[k] == "(":
                    depth += 1
                elif s[k] == ")":
                    depth -= 1
                k += 1
            if depth:
                return None
            inner = [parse_compound(x) for x in split_top(s[m.end():k - 1])]
            if any(x is None for x in inner):
                return None
            parts.append((m.group("fn"), inner))
            i = k
            if i < len(s) and s[i].isspace():
                return None
            continue
        else:
            val = m.group("val")
            if val and not m.group("q") and not re.fullmatch(CSS_IDENT, val):
                return None
            parts.append(("attr", val))
        i = m.end()
        if i < len(s) and s[i].isspace():
            return None  # a combinator: the rule targets a descendant, not <html>
    return parts


def specificity(parts):
    a = b = 0
    for p in parts:
        if p[0] in ("root", "cls", "attr"):
            a += 1
        elif p[0] == "html":
            b += 1
        elif p[0] in ("not", "is"):
            best = max((specificity(x) for x in p[1]), default=(0, 0))
            a, b = a + best[0], b + best[1]
    return (a, b)


def matches(parts, site, attr):
    for p in parts:
        kind = p[0]
        if kind in ("root", "html"):
            continue
        if kind == "cls":
            if p[1] != "site-" + site:
                return False
        elif kind == "attr":
            if attr is None or (p[1] is not None and p[1] != attr):
                return False
        elif kind == "not":
            if any(matches(x, site, attr) for x in p[1]):
                return False
        elif kind in ("is", "where"):
            if not any(matches(x, site, attr) for x in p[1]):
                return False
    return True


SCHEME_MEDIA = {
    "(prefers-color-scheme: " + scheme + ")": scheme
    for scheme in ("light", "dark")
}
SCHEME_MEDIA.update({"screen and " + condition: scheme for condition, scheme in SCHEME_MEDIA.items()})
AT_RULE = re.compile(r"@([a-zA-Z-][\w-]*)", re.ASCII)
IMPORTANT = re.compile(r"![ \t\n\r\f]*important$", re.IGNORECASE | re.ASCII)
TOKEN_REF = re.compile(r"var\([ \t\n\r\f]*--([a-z0-9-]+)[ \t\n\r\f]*\)")
CHECKED = set(TOKENS) | set(RAINBOW) | set(FAMILY) | set(COMPONENT)
CHECKED_NAME = re.compile(r"(?<![\w-])--(?:%s)(?![\w-])" % "|".join(sorted(CHECKED)))
CHECKED_DECL = re.compile(CHECKED_NAME.pattern + r"[ \t\n\r\f]*:")


GENERATED_SITE = re.compile(r"/\* ([a-z0-9-]+): [^\n]+, OKLCH hue [0-9]+ \*/")


def generated_selectors(site):
    """The four rules emitted after each site heading in gen_palettes.py."""
    cls = ".site-" + site
    return (cls, cls + ':not([data-scheme="light"])',
            '[data-scheme="light"]' + cls, '[data-scheme="dark"]' + cls)


def read_text(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except (OSError, UnicodeError) as e:
        raise CheckError("cannot read %s: %s" % (path, e)) from e


def read_rules(path, strict, generated=False, raw=None):
    """Read only declarations whose values, selectors and enclosing rules the gate can resolve. raw, when given, is
    the text to read in place of the file's."""
    if raw is None:
        raw = read_text(path)
    css, structure = css_structure(raw, path)
    rules = []

    def add(prelude, body, structure, media, origin=None):
        if not strict and not CHECKED_DECL.search(structure):
            return
        if "{" in structure or "}" in structure:
            raise CheckError("%s: nested rules in %r cannot be resolved by the palette gate" % (path, prelude))
        decls = []
        start = 0
        for end in [match.start() for match in re.finditer(";", structure)] + [len(body)]:
            declaration = body[start:end].strip(CSS_SPACE)
            masked = structure[start:end]
            start = end + 1
            if not declaration:
                continue
            name, colon, value = (part.strip(CSS_SPACE) for part in declaration.partition(":"))
            if not colon or not name.startswith("--") or name[2:] not in CHECKED:
                if strict or CHECKED_DECL.search(masked) or name.startswith("@"):
                    raise CheckError("%s: cannot resolve declaration %r in %r" % (path, declaration, prelude))
                continue
            priority = IMPORTANT.search(value)
            if priority:
                value = value[:priority.start()].rstrip(CSS_SPACE)
            ref = TOKEN_REF.fullmatch(value)
            if parse_hex(value) is None and not (ref and ref[1] in CHECKED):
                raise CheckError("%s: cannot resolve value %r for %s in %r; expected a hex colour or var() of a checked token"
                                 % (path, value, name, prelude))
            decls.append((name[2:], value, priority is not None))
        if decls:
            sels = []
            for selector in split_top(prelude):
                parts = parse_compound(selector)
                if parts is None:
                    raise CheckError("%s: the palette gate cannot resolve selector %r for a checked declaration"
                                     % (path, selector))
                sels.append((parts, specificity(parts)))
            rules.append((media, sels, decls, origin))

    section = None
    slot = 0
    for start, opening, closing in block_spans(css, structure, path):
        prelude = css[start:opening].strip(CSS_SPACE)
        body, masked = css[opening + 1:closing], structure[opening + 1:closing]
        if generated:
            for token in LEXEME.finditer(raw, start, opening):
                if token.lastgroup == "comment":
                    heading = GENERATED_SITE.fullmatch(token[0])
                    if heading:
                        section, slot = heading[1], 0
        selector = generated_selectors(section)[slot] if section is not None and slot < 4 else None
        origin = (section, slot)
        if not prelude.startswith("@"):
            add(prelude, body, masked, None, origin if slot != 1 and prelude == selector else None)
        else:
            at_rule = AT_RULE.match(prelude)
            if at_rule and at_rule[1].lower() == "media":
                cond = re.sub(r"[ \t\n\r\f]+", " ", prelude[at_rule.end():].strip(CSS_SPACE)).lower()
            else:
                cond = ""
            if cond in SCHEME_MEDIA:
                media = SCHEME_MEDIA[cond]
                children = list(blocks(body, masked, path))
                for child, content, child_mask in children:
                    if not child.startswith("@"):
                        own = (slot == 1 and prelude == "@media (prefers-color-scheme: dark)"
                               and len(children) == 1 and child == selector)
                        add(child, content, child_mask, media, origin if own else None)
                    elif strict or CHECKED_DECL.search(child_mask) or CHECKED_NAME.search(child):
                        raise CheckError("%s: unsupported at-rule %r in palette input" % (path, child))
            else:
                argument = prelude[at_rule.end():].lstrip(CSS_SPACE) if at_rule else ""
                if strict or CHECKED_DECL.search(masked) or CHECKED_NAME.match(argument):
                    raise CheckError("%s: unsupported at-rule %r in palette input" % (path, prelude))
        slot += 1
    return rules


def matching_rules(sheets, site, dark, attr):
    device = "dark" if dark else "light"
    for path, rules in sheets:
        for media, sels, decls, origin in rules:
            if media is not None and media != device:
                continue
            spec = max((sp for parts, sp in sels if matches(parts, site, attr)), default=None)
            if spec is not None:
                yield path, spec, decls, origin


def resolve(sheets, site, dark, attr):
    """The cascaded value of each token on <html class="site-<site>"> in 1 state."""
    best = {}
    order = 0
    for path, spec, decls, _ in matching_rules(sheets, site, dark, attr):
        for name, value, important in decls:
            order += 1
            key = (important, spec, order)
            if name not in best or key > best[name][0]:
                best[name] = (key, value, path)
    return {k: (value, path) for k, (_, value, path) in best.items()}


def sites_in(rules):
    names = set()
    for _, sels, _, origin in rules:
        if origin is not None:
            names.add(origin[0])
        for parts, _ in sels:
            for p in parts:
                if p[0] == "cls" and p[1].startswith("site-"):
                    names.add(p[1][5:])
    return sorted(names)


# ------------------------------------------------------------------ checks
def deref(tok, vals, depth=0):
    """A token's value with any var(--other) reference followed, as the browser computes it."""
    v = vals.get(tok, (None,))[0]
    m = TOKEN_REF.fullmatch(v or "")
    if m and depth < 6:
        return deref(m.group(1), vals, depth + 1)
    return v


def check_site_inks(shipped, winners, site, dark, attr, scheme, out):
    """Compare the shipped cascade to the generated rule designated for this state."""
    device = "dark" if dark else "light"
    context = "%s / %s (%s device, data-scheme=%s)" % (site, scheme, device, attr or "unset")
    slot = {"light": 2, "dark": 3}.get(attr, int(dark))
    expected = {}
    seen = set()
    failures = 0
    for path, _, decls, origin in matching_rules(shipped, site, dark, attr):
        for name, value, important in decls:
            if name not in SITE_INKS:
                continue
            if (origin is None or origin[0] != site or important or parse_hex(value) is None
                    or (origin, name) in seen):
                failures += 1
                out.append("FAIL %s: --%s applies outside its generated site declaration in %s"
                           % (context, name, os.path.basename(path)))
                continue
            seen.add((origin, name))
            if origin[1] == slot:
                expected[name] = value
    for name in SITE_INKS:
        if name not in expected:
            failures += 1
            out.append("FAIL %s: missing site-specific --%s in palettes.css" % (context, name))
        else:
            value = deref(name, winners)
            if parse_hex(value or "") != parse_hex(expected[name]):
                failures += 1
                out.append("FAIL %s: winning --%s in shipped stylesheets is %r; expected %s from palettes.css"
                           % (context, name, value, expected[name]))
    return failures


SPELLING_ESCAPES = {c: "<U+%04X>" % c for c in range(0x20)}


def fixed_ink_failure(path, ink, written=()):
    # Each spelling is printed in single quotes as written, with each tab, line break, form feed and other control
    # character shown as <U+00XX> (a line break is <U+000A>), a notation no spelling of a gold ink can hold, so the
    # whitespace that ends a hex escape shows, the FAIL line stays on one line, the name's own backslashes print
    # once, and a CSS escape such as \n (the letter n) is never mistaken for a line break.
    spelled = " (written %s)" % ", ".join("'%s'" % w.translate(SPELLING_ESCAPES) for w in written) if written else ""
    return ("FAIL %s: declares --%s%s, a fixed fleet branding ink that no site may override (%s); remove the "
            "declaration" % (os.path.basename(path), ink, spelled, FIXED_INK_RULING))


def check_fixed_inks(path, rules, out, reported=()):
    """Fail each gold ink (FIXED_INKS) that the site palette's read rules declare and the scan below has not already
    named, in any rule, scheme or state."""
    declared = {name for _, _, decls, _ in rules for name, _, _ in decls if name in FIXED_INKS}
    missed = [n for n in FIXED_INKS if n in declared and n not in reported]
    out.extend(fixed_ink_failure(path, name) for name in missed)
    return len(missed)


# Every declaration of a gold ink in a site palette, found in the text before the reader runs, so the ruling is named
# whatever the declaration holds: the name as written (--heading-fg), with CSS escapes (--heading\-fg,
# --banner\2d ink) or in another case (--Heading-FG), and any value, one the reader cannot resolve (red, url(x))
# included. The reader fails closed on an escape, another case or an unresolvable value; the gate then reads the
# site palette again without the gold-ink declarations, so the rest of it is still checked.
ESCAPED_IDENT = re.compile(r"""(?<![\w\\-])(?:[a-zA-Z0-9_-]|[^\x00-\x7f]|\\(?:[0-9a-fA-F]{1,6}(?:\r\n|[ \t\n\r\f])?|
                               [^\n\r\f0-9a-fA-F]))+(?=[ \t\n\r\f]*:)""", re.X)
CSS_ESCAPE = re.compile(r"\\(?:([0-9a-fA-F]{1,6})(?:\r\n|[ \t\n\r\f])?|([^\n\r\f0-9a-fA-F]))")
HIDDEN_TEXT = re.compile(r"""/\*.*?\*/|"(?:\\.|[^"\\\n\r\f])*"|'(?:\\.|[^'\\\n\r\f])*'""", re.S)


# What a declaration in site.css cannot stand in: a comment, a string, and an address without quotes, in which "/*" opens no comment.
# A string without its closing quote ends with its line. An escaped character comes first and stays: no string begins at \".
SITE_CSS_HIDDEN = re.compile(r"""\\.|/\*.*?\*/|"(?:\\(?:\r\n|.)|[^"\\\n\r\f])*"?|'(?:\\(?:\r\n|.)|[^'\\\n\r\f])*'?|(?:(?<=<!--)|(?<![\w\x00\x80-\U0010ffff@#-]))(?i:url)\([ \t\n\r\f]*(?!["' \t\n\r\f])(?:\\.|[^)\\])*\)""", re.S)
# A whole name. One with a backslash directly before "(" can hide where an address begins, so it fails. It is looked for in the text as it is
# written, comments and strings included, because the pattern above may take too much for an address.
CSS_NAME = re.compile(r"""(?:[a-zA-Z0-9_-]|[^\x00-\x7f]|\\(?:[0-9a-fA-F]{1,6}(?:\r\n|[ \t\n\r\f])?|[^\n\r\f0-9a-fA-F]))+""")
SITE_CSS_AT = re.compile(r"""@(NAME)[ \t\n\r\f]*(NAME)?""".replace("NAME", r"""(?:[a-zA-Z0-9_-]|[^\x00-\x7f]|\\(?:[0-9a-fA-F]{1,6}(?:\r\n|[ \t\n\r\f])?|[^\n\r\f0-9a-fA-F]))+"""))


def css_unescape(ident):
    def one(m):
        if m.group(1) is None:
            return m.group(2)
        code = int(m.group(1), 16)
        return chr(code) if 0 < code <= 0x10FFFF and not 0xD800 <= code <= 0xDFFF else "\ufffd"
    return CSS_ESCAPE.sub(one, ident)


def declaration_end(masked, i):
    """The end of the declaration that starts at offset i: after its semicolon, or at the closing brace of its rule.
    None when the declaration has no such end at its own level (an unbalanced group, a nested block or the end of
    the file), so its extent is unknown."""
    depth = 0
    while i < len(masked):
        c = masked[i]
        if c == "\\":
            i += 2
            continue
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
            if depth < 0:
                return None
        elif c == "{":
            return None
        elif depth == 0 and c == ";":
            return i + 1
        elif depth == 0 and c == "}":
            return i
        i += 1
    return None


def fixed_ink_declarations(path, raw, out):
    """Fail each gold ink that a site palette or a site.css declares, under any spelling and with any value. Returns the inks
    named and the (start, end) offsets of their declarations, or None for the offsets when the extent of one
    cannot be told."""
    masked = HIDDEN_TEXT.sub(lambda h: " " * len(h[0]), raw)
    found, spans = {}, []
    for m in ESCAPED_IDENT.finditer(masked):
        name = css_unescape(m[0])
        if name.startswith("--") and name[2:].lower() in FIXED_INKS:
            found.setdefault(name[2:].lower(), set()).add(m[0])
            end = declaration_end(masked, m.end())
            spans = None if spans is None or end is None else spans + [(m.start(), end)]
    for ink in (n for n in FIXED_INKS if n in found):
        out.append(fixed_ink_failure(path, ink, sorted(w for w in found[ink] if w != "--" + ink)))
    return set(found), spans


def site_css_faults(path, raw, out):
    """Fail each gold ink that site.css declares or registers with @property. An @import, a comment that does not end
    and a name with a backslash directly before "(" fail too, because what they hold is not read. Returns the number of failures and of gold inks."""
    masked, name = SITE_CSS_HIDDEN.sub(lambda h: h[0] if h[0][0] == "\\" else " " * len(h[0]), raw), os.path.basename(path)
    failures = 0
    if "/*" in masked:
        failures += 1
        masked = masked[:masked.index("/*")]
        out.append("FAIL %s: a comment does not end, so the rest of the file is not read" % name)
    for m in CSS_NAME.finditer(raw):
        if "\\" in m[0] and raw[m.end():m.end() + 1] == "(":
            failures += 1
            out.append("FAIL %s line %d: write the name %s( without a backslash, also in a comment or a string; this check cannot tell what it hides"
                       % (name, raw.count("\n", 0, m.start()) + 1, " ".join(m[0].split())))
    found, _ = fixed_ink_declarations(path, masked, out)
    for m in SITE_CSS_AT.finditer(masked):
        rule, ink = css_unescape(m[1]).lower(), css_unescape(m[2] or "")
        if rule == "import":
            failures += 1
            out.append("FAIL %s: @import: this check does not read the file that it names; put its rules into %s" % (name, name))
        elif rule == "property" and ink.startswith("--") and ink[2:].lower() in FIXED_INKS and ink[2:].lower() not in found:
            found.add(ink[2:].lower())
            out.append(fixed_ink_failure(path, ink[2:].lower(), ["@property " + m[2]]))
    return failures + len(found), len(found)


def without_spans(raw, spans):
    """raw with each span blanked, line breaks kept, so offsets and line numbers stay as they were."""
    text = list(raw)
    for start, end in spans:
        text[start:end] = [c if c in "\r\n" else " " for c in raw[start:end]]
    return "".join(text)


def check_site(sheets, shipped, auxiliary, site, out, site_path=None):
    failures = 0
    own_title = site in OWN_TITLE_AREA
    per_state = {}
    for dark, attr, scheme in STATES:
        bundled_values = resolve(shipped, site, dark, attr)
        failures += check_site_inks(shipped + auxiliary, bundled_values, site, dark, attr, scheme, out)
        per_state[(dark, attr)] = resolve(sheets, site, dark, attr) if site_path else bundled_values
    # 1. The 3 states of each scheme agree on every token.
    for scheme in ("light", "dark"):
        states = [(d, a) for d, a, s in STATES if s == scheme]
        ref = per_state[states[0]]
        for st in states[1:]:
            for tok in TOKENS + RAINBOW + FAMILY + COMPONENT:
                if tok in ref and per_state[st].get(tok, (None,))[0] != ref[tok][0]:
                    failures += 1
                    out.append("FAIL %s / %s: --%s is %s with no data-scheme on a %s device but %s with data-scheme=%s "
                               "on a %s device; set the override in every form of the scheme"
                               % (site, scheme, tok, ref[tok][0], "dark" if states[0][0] else "light",
                                  per_state[st].get(tok, ("unset",))[0], st[1] or "none", "dark" if st[0] else "light"))
    # 2. Contrast, per scheme (the state that follows the device, which step 1 ties to the others).
    for scheme, state in (("light", (False, None)), ("dark", (True, None))):
        vals = per_state[state]
        rgb = {}
        for tok in TOKENS + RAINBOW:
            if tok == "band-grey":
                continue
            if tok not in vals:
                failures += 1
                out.append("FAIL %s / %s: --%s is not set" % (site, scheme, tok))
                continue
            c = parse_hex(vals[tok][0])
            if c is None:
                failures += 1
                out.append("FAIL %s / %s: --%s is %r; the checker evaluates #rgb or #rrggbb values only"
                           % (site, scheme, tok, vals[tok][0]))
                continue
            rgb[tok] = c
        # From 1.9.1 declared in baseline.css (may be overridden by the site); from 1.17.3 the 2 site inks
        # (SITE_INKS, --heading-fg and --banner-ink) are declared per site in palettes.css only.
        for tok in FAMILY + COMPONENT:
            v = deref(tok, vals)
            if v is None:
                failures += 1
                if tok in SITE_INKS:
                    # An unset site ink points at an older palettes.css, not at baseline.css: 1.17.3's
                    # baseline.css declares neither, so the hint names the file that must carry it.
                    out.append("FAIL %s / %s: --%s is not set (is palettes.css 1.17.3 or later beside baseline.css?)"
                               % (site, scheme, tok))
                    continue
                if tok in ("banner-tagline", "banner-scrim"):
                    need = "1.17.3"
                elif tok == "ink-warm":
                    need = "1.11.2"
                elif tok == "statement-em-fg":
                    need = "1.18.0"
                elif tok.startswith(("band-", "banner-", "pair-", "box-")):
                    need = "1.11.0"
                else:
                    need = "1.9.1"
                out.append("FAIL %s / %s: --%s is not set (is baseline.css %s or later beside palettes.css?)" % (site, scheme, tok, need))
                continue
            c = parse_hex(v)
            if c is None:
                failures += 1
                out.append("FAIL %s / %s: --%s is %r; the checker evaluates #rgb or #rrggbb values (or var() of a token) only"
                           % (site, scheme, tok, v))
                continue
            rgb[tok] = c
        changed = sorted({t for t, (v, p) in vals.items() if site_path and p == site_path})
        out.append("== %s / %s%s" % (site, scheme, ("   (from site-palette: %s)" % ", ".join("--" + t for t in changed))
                                     if changed else ""))
        out.append("%-12s %s" % ("fg \\ bg", " ".join("%14s" % s for s in SURFACES)))
        for fg in TEXT_FG:
            row = []
            for s in SURFACES:
                if fg in rgb and s in rgb:
                    r = contrast(rgb[fg], rgb[s])
                    bad = r < 4.5
                    failures += bad
                    row.append("%14s" % ("%.2f:1%s" % (r, " FAIL" if bad else "")))
                else:
                    row.append("%14s" % "n/a")
            out.append("%-12s %s" % (fg, " ".join(row)))
        for label, fg, bg, thr in EXTRA:
            if fg in rgb and bg in rgb:
                r = contrast(rgb[fg], rgb[bg])
                bad = r < thr
                failures += bad
                out.append("  %-34s %6.2f:1  needs %.1f%s" % (label, r, thr, "  FAIL" if bad else ""))
        out.append("  matrix tints (text 4.5:1, focus 3:1 on the row tints)")
        for tint in ROW_TINTS + HEATS:
            for fg in (TEXT_FG + ["focus"] if tint in ROW_TINTS else HEAT_FG):
                thr = 3.0 if fg == "focus" else 4.5
                if fg in rgb and tint in rgb:
                    r = contrast(rgb[fg], rgb[tint])
                    bad = r < thr
                    failures += bad
                    if bad or fg in ("text-muted", "focus") or (fg == "link" and tint in HEATS):
                        out.append("  %-34s %6.2f:1  needs %.1f%s" % ("%s on %s" % (fg, tint), r, thr, "  FAIL" if bad else ""))
        if all(h in rgb for h in HEATS):
            steps = [sum((x - y) ** 2 for x, y in zip(oklab(rgb[HEATS[i]]), oklab(rgb[HEATS[i + 1]]))) ** 0.5
                     for i in range(4)]
            bad = min(steps) < HEAT_MIN_STEP
            failures += bad
            out.append("  %-34s %s  needs %.1f%s" % ("heat step distance (OKLab x 100)",
                                                      ", ".join("%.1f" % (100 * d) for d in steps),
                                                      100 * HEAT_MIN_STEP, "  FAIL" if bad else ""))
        for g in GRPS:
            grounds = [b for b in SURFACES + ROW_TINTS if b in rgb]
            if g in rgb and grounds:
                r, on = min((contrast(rgb[g], rgb[b]), b) for b in grounds)
                bad = r < 4.5
                failures += bad
                out.append("  %-34s %6.2f:1  needs 4.5%s" % ("%s on %s (lowest)" % (g, on), r, "  FAIL" if bad else ""))
        out.append("  family and component tokens (from 1.9.1; text 4.5:1, control boundaries 3:1)")
        for fg, grounds, thr in FAMILY_PAIRS + COMPONENT_PAIRS:
            if fg not in rgb or any(g not in rgb for g in grounds):
                continue
            r, on = min((contrast(rgb[fg], rgb[g]), g) for g in grounds)
            bad = r < thr
            failures += bad
            if bad or ((fg in changed or site_path is None) and not (own_title and on == "banner-scrim")):
                out.append("  %-34s %6.2f:1  needs %.1f%s" % ("%s on %s (lowest)" % (fg, on), r, thr, "  FAIL" if bad else ""))
        for texts, gold, grounds in LIT_CARDS:
            for fg in texts:
                if any(t not in rgb for t in [fg, gold] + grounds):
                    continue
                r, on = min((contrast(rgb[fg], tuple(x + (y - x) * LIT_SHARE for x, y in zip(rgb[g], rgb[gold]))), g) for g in grounds)
                bad = r < 4.5
                failures += bad
                if bad or fg in changed or gold in changed or site_path is None:
                    out.append("  %-34s %6.2f:1  needs 4.5%s" % ("%s, lit card on %s" % (fg, on), r, "  FAIL" if bad else ""))
        # The narrow banner uses the same heading and body inks as the other ordinary surfaces.
        ink_pairs = [
            ("wide banner title vs tagline", "banner-ink", "banner-tagline", INK_MIN_DISTANCE),
            ("wide banner title vs body", "banner-ink", "text", INK_MIN_DISTANCE),
            ("heading vs body, narrow title", "heading-fg", "text", INK_MIN_DISTANCE),
            ("dark-band heading vs body", "band-dark-heading", "band-dark-fg", DARK_BAND_MIN_DISTANCE),
        ]
        if own_title:
            out.append("  wide banner: this site has its own approved title area, so a line stands here only for a failure")
        for label, fg, body, minimum in ink_pairs:
            if fg in rgb and body in rgb:
                distance = sum((a - b) ** 2 for a, b in zip(oklab(rgb[fg]), oklab(rgb[body]))) ** 0.5
                bad = distance < minimum
                failures += bad
                if own_title and not bad and label.startswith("wide banner"):
                    continue
                out.append("  %-47s %5.2f  needs %.1f%s" % (label + " (OKLab x 100)",
                                                            100 * distance, 100 * minimum,
                                                            "  FAIL" if bad else ""))
        for i in range(1, 7):
            ink, own = "rainbow-ink-%d" % i, "rainbow-%d" % i
            joins = ["rainbow-join-%d" % i, "rainbow-join-%d" % (6 if i == 1 else i - 1)]
            if all(t in rgb for t in [ink, own] + joins):
                r = min(contrast(rgb[ink], rgb[t]) for t in [own] + joins)
                bad = r < 3.0
                failures += bad
                out.append("  %-34s %6.2f:1  needs 3.0%s" % ("rainbow ink %d on slice %d" % (i, i), r, "  FAIL" if bad else ""))
        out.append("")
    return failures


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a site's effective palette against the baseline's contrast thresholds.")
    ap.add_argument("--palettes", default=os.path.join(HERE, os.pardir, "palettes.css"),
                    help="the baseline's palettes.css (default: the package's own)")
    ap.add_argument("--site-palette", help="the site's site-palette.css, loaded after palettes.css")
    ap.add_argument("--site-css", help="the site's site.css, read for the gold inks only (default: the site.css beside --site-palette)")
    ap.add_argument("--baseline", help="the package's baseline.css, loaded last (default: the baseline.css beside --palettes)")
    ap.add_argument("--site", action="append", help="site name without the site- prefix, for example grclibrary; repeatable")
    args = ap.parse_args(argv)
    out = []
    try:
        palette = (os.path.normpath(args.palettes), read_rules(args.palettes, strict=False, generated=True))
        base = args.baseline or os.path.join(os.path.dirname(os.path.abspath(args.palettes)), "baseline.css")
        baseline = (os.path.normpath(base), read_rules(base, strict=False))
        package = os.path.dirname(os.path.abspath(base))
        # Only fonts.css joins every page's cascade. The example and the banner reference override
        # ship with the package, so check them for stray ink declarations as well.
        shipped = [palette, baseline]
        auxiliary = []
        for name in ("fonts.css", "site-palette.example.css", "reference/vendorreplies-palette.css"):
            path = os.path.join(package, name)
            if os.path.isfile(path):
                target = shipped if name == "fonts.css" else auxiliary
                target.insert(0, (path, read_rules(path, strict=False)))
        sheets = list(shipped)
        site_path = None
        rejected = 0
        left_out = 0
        if args.site_palette:
            site_path = os.path.normpath(args.site_palette)
            raw = read_text(args.site_palette)
            # Each gold ink the site palette declares fails with the ruling, however it is written and whatever
            # its value; the rest of the palette is still checked.
            inks, spans = fixed_ink_declarations(site_path, raw, out)
            try:
                site_rules = read_rules(args.site_palette, strict=True, raw=raw)
            except CheckError as e:
                # The reader cannot take the file. Without its gold-ink declarations (each already failed above),
                # it is read again; anything else the reader cannot take still fails closed, with the error of
                # that second reading.
                if not spans:
                    raise
                site_rules = read_rules(args.site_palette, strict=True, raw=without_spans(raw, spans))
                out.append("ERROR: %s" % e)
                out.append("%s: read again without its %d gold-ink declaration%s (the error above), which the checks "
                           "below leave out" % (os.path.basename(site_path), len(spans), "" if len(spans) == 1 else "s"))
                left_out = len(spans)
            rejected = len(inks) + check_fixed_inks(site_path, site_rules, out, inks)
            sheets.insert(-1, (site_path, site_rules))
        site_css = args.site_css
        if site_css is None and args.site_palette:
            beside = os.path.join(os.path.dirname(os.path.abspath(args.site_palette)), "site.css")
            site_css = beside if os.path.lexists(beside) else None
        if site_css is not None:
            bad, inks = site_css_faults(site_css, read_text(site_css), out)
            rejected += bad
            out.append("%s: read for the %d gold inks only, %d declared" % (os.path.basename(site_css), len(FIXED_INKS), inks))
        else:
            out.append("site.css: not read; a site that has one names it with --site-css")
        known = sites_in(palette[1])
        if not known:
            raise CheckError("%s: no .site-<name> palette found" % args.palettes)
        sites = args.site or known
        for s in sites:
            if s not in known:
                raise CheckError("unknown site %r; palettes.css defines: %s" % (s, ", ".join(known)))
        # A declared gold ink fails once per ink; the checks below still report what the site would render.
        failures = rejected
        for s in sites:
            failures += check_site(sheets, shipped, auxiliary, s, out, site_path)
    except CheckError as e:
        print("\n".join(out))
        print("ERROR: %s" % e)
        print("RESULT: fail (the input could not be checked)")
        return 1
    print("\n".join(out))
    unread = ("; %s could not be read with its gold-ink declarations, so the other checks leave out %d declaration%s"
              % (os.path.basename(site_path), left_out, "" if left_out == 1 else "s") if left_out else "")
    print("RESULT: %s (%d site%s, %d failing check%s%s)" % ("pass" if not failures else "fail", len(sites),
          "" if len(sites) == 1 else "s", failures, "" if failures == 1 else "s", unread))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
