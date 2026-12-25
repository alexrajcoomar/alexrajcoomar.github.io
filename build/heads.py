# -*- coding: utf-8 -*-
"""The head of a piece: the drawing the reader came from.

A piece chosen for Selected is shown there by one drawing of what it found.
The same drawing stands in the head of the piece, beside its opening words
where the window is wide enough and under them where it is not, so that
opening a piece goes further into what was pressed.

build/selected_plates.py makes both, from the same record, and the style of a
plate is taken from site.css between its two marks, so neither the figures nor
the hand can come apart. The block stands between its own marks and is chrome:
the counts of the piece leave it out, and not one word of the piece is
touched. It is still, it needs no script, and it is left off paper.

Where the drawing goes is one line for each piece, because each was made with
a masthead of its own. Two of the nine that lead the site keep the drawing
their first screen already holds: the valuation opens on the same scale from
one value to the other, and the journal on its own two halves.
"""
import os
import re

import selected_plates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "<!--__plate-->", "<!--/__plate-->"
BLOCK = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)

# slug: the plate's class, what it stands after, how wide the window has to be
# for it to stand on the right, and the masthead's columns there
HEADS = {
    "flagged-in-hindsight": ("p1", r'<header class="mast">.*?<p class="standfirst">.*?</p>', "68.75em", """
header.mast{display:grid;grid-template-columns:minmax(0,37.5rem) minmax(0,1fr);grid-template-rows:auto auto auto 1fr auto;column-gap:clamp(2rem,4.5vw,5rem)}
header.mast>*{grid-column:1;min-width:0}
header.mast>:is(.kicker,.mast-result){grid-column:1/-1;max-width:none}
header.mast>.mast-result{grid-row:5}
header.mast>.pl-head{grid-column:2;grid-row:2/span 3}"""),
    "crucible-cockpit": ("p6", r'<header class="cm-mast cockpit">.*?</details>', "68.75em", """
header.cm-mast{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(0,1fr);grid-template-rows:auto auto auto 1fr;column-gap:clamp(1.5rem,3.2vw,4.5rem)}
header.cm-mast>*{grid-column:1;min-width:0}
header.cm-mast>.cm-kicker{grid-column:1/-1}
header.cm-mast>.pl-head{grid-column:2;grid-row:2/span 3}"""),
    "ifrs15-judgment-trainer": ("p3", r'<header class="masthead">.*?<p class="sub">.*?</p>', "68.75em", """
header.masthead{display:grid;grid-template-columns:minmax(0,1.46fr) minmax(0,1fr);grid-template-rows:auto auto 1fr;gap:.5rem clamp(2rem,4.2vw,5rem)}
header.masthead>*{grid-column:1;min-width:0}
header.masthead>.guide{order:2}
header.masthead>.guide:not([open])>summary{text-align:left}
header.masthead>.pl-head{grid-column:2;grid-row:1/span 3}"""),
    "the-trillion-dollar-vintage": ("p7", r'<header class="mast" id="top">.*?<p class="lede">.*?</p>', "82em", """
header.mast{display:grid;grid-template-columns:minmax(0,36rem) minmax(0,1fr);grid-template-rows:auto auto auto 1fr auto;column-gap:clamp(1.5rem,3vw,4rem)}
header.mast>*{grid-column:1;min-width:0}
header.mast>:is(.kicker,.verdict-strip){grid-column:1/-1}
header.mast>.verdict-strip{grid-row:5}
header.mast>.pl-head{grid-column:2;grid-row:2/span 3}"""),
    # the marks come before the drawing in the page, so a phone still shows them
    # first; on a wide window it stands under the two totals it is made of
    "would-you-sign": ("p4", r'<section class="marking" id="mark".*?</section>', "64em", """
.first>.marking{grid-row:2/span 2}
.first>.pl-head{grid-column:2;grid-row:3}"""),
    "disappearing-exception": ("p5", r'<header class="cm-mast">.*?<p class="cm-standfirst">.*?</p>', "68.75em", """
header.cm-mast{display:grid;grid-template-columns:minmax(0,44rem) minmax(0,1fr);grid-template-rows:auto auto auto auto 1fr;column-gap:clamp(2rem,4.5vw,5rem)}
header.cm-mast>*{grid-column:1;min-width:0}
header.cm-mast>:is(.cm-kicker,h1){grid-column:1/-1}
header.cm-mast>.pl-head{grid-column:2;grid-row:3/span 3}"""),
}
# pieces whose own first screen already holds the drawing, and which it is
OWN = {"canadian-dcf-cca": ".v-plate"}
# the reader has not chosen yet, so the drawing shows what the preparer saw
SEALED = {"would-you-sign"}

MOVE = """
@media (prefers-reduced-motion:no-preference){%s{view-transition-name:piece-plate}}
::view-transition-group(piece-plate){animation-duration:.28s;animation-timing-function:cubic-bezier(.3,0,.1,1)}"""

# it is one drawing, so it moves and is not faded into itself; the valuation's
# own drawing is another, and takes over from the plate on the way
ONE = """
::view-transition-old(piece-plate){display:none}
::view-transition-new(piece-plate){animation:none}"""

# the site's inks on a screen, by the names pieces.css gives them there
BASE = """
.pl-head.pl{--ink:var(--pc-ink,#16150f);--ink-2:var(--pc-ink-2,#55524a);--ink-3:var(--pc-ink-3,#66635a);--accent:var(--pc-accent,#14509b);--paper:var(--pc-paper,#faf9f6);--doubt:#8a6200;--serif:"SourceSerif4","Iowan Old Style",Georgia,serif;
box-sizing:border-box;width:100%;max-width:36rem;margin:1.3rem 0 .4rem;font:400 1rem/1.5 InterVar,system-ui,sans-serif;letter-spacing:0;text-align:left;color:var(--ink-2)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .pl-head{--doubt:#e6c067}}
:root[data-theme="dark"] .pl-head{--doubt:#e6c067}
.pl-head.pl .pl-art{margin-top:.4rem}
.pl-head.pl .pl-key{text-wrap:balance}
.pl-head .pl-art :is(p,li,span){max-width:none;text-indent:0}
.pl-head .pl-art li::before{display:none}
.pl-head .pl-art .p1-none::before{display:block}"""

# a scrolled-past drawing is not carried anywhere when the reader leaves
SCRIPT = ("<script>addEventListener('pageswap',function(e){if(!e.viewTransition)return;var a=document.querySelector('%s'),"
          "b=a&&a.getBoundingClientRect();if(b)a.style.viewTransitionName=b.bottom>0&&b.top<innerHeight?'':'none'})</script>")


def _need(ok, why):
    if not ok:
        raise SystemExit("heads: " + why)


def strip(text):
    return BLOCK.sub("", text)


def _rules(css):
    """The rules of a sheet, each as (selector or at-rule, body)."""
    out, i = [], 0
    while True:
        j = css.find("{", i)
        if j < 0:
            return out
        depth, k = 1, j + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        out.append((re.sub(r"\s+", " ", css[i:j]).strip(), css[j + 1:k - 1].strip()))
        i = k


def plate_css(kind):
    """What site.css says of one plate, held inside the head's own block."""
    with open(os.path.join(ROOT, "site.css"), encoding="utf-8") as f:
        m = re.search(r"/\* plates:start \*/(.*?)/\* plates:end \*/", f.read(), re.S)
    _need(m, "site.css has lost the marks around the plates")

    def keep(sel):
        names = re.findall(r"\.([a-zA-Z][\w-]*)", sel)
        return (all(n in ("pl", "pl-art", "pl-key", "pl-faint", "o") or n == kind or n.startswith(kind + "-") for n in names)
                and names != ["pl-f"])

    def scoped(rules):
        out = []
        for sel, body in rules:
            if sel.startswith("@"):
                inner = scoped(_rules(body))
                if inner:
                    out.append("%s{%s}" % (sel, "".join(inner)))
                continue
            mine = [s.strip() for s in _split(sel) if keep(s)]
            if mine:
                out.append("%s{%s}" % (",".join(".pl-head" if s == ".pl" else ".pl-head " + s for s in mine),
                                       re.sub(r"\s*\n\s*", "", body).rstrip(";")))
        return out

    return "\n".join(scoped(_rules(re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S))))


def _split(sel):
    """A selector list cut at its commas, not at those inside :is()."""
    out, depth, at = [], 0, 0
    for i, c in enumerate(sel):
        depth += {"(": 1, ")": -1}.get(c, 0)
        if c == "," and not depth:
            out.append(sel[at:i])
            at = i + 1
    return out + [sel[at:]]


def put(text, slug, runs=None):
    """The piece with its drawing in its head. A piece with none is returned
    as it came."""
    text = strip(text)
    if slug in OWN:
        sel = OWN[slug]
        block = "<style>%s</style>%s" % (MOVE % sel, SCRIPT % sel)
        m = list(re.finditer(r'<figure class="%s">' % sel.lstrip("."), text))
        _need(len(m) == 1, "%s no longer opens on its own drawing" % slug)
        return text[:m[0].start()] + START + block + END + text[m[0].start():]
    if slug not in HEADS:
        return text
    kind, after, wide, layout = HEADS[slug]
    m = re.search(after, text, re.S)
    _need(m and m.end() - m.start() < 6000, "%s has lost the words its drawing stands after" % slug)
    art = selected_plates.plate(slug, runs, sealed=slug in SEALED)
    # the page's own grid is told only where the drawing stands on the right
    css = (BASE + "\n" + plate_css(kind) + MOVE % ".pl-head .pl-art" + ONE + EXTRA.get(slug, "")
           + "\n@media screen and (min-width:%s){.pl-head.pl{align-self:start;max-width:none;margin:0}%s}" % (wide, layout.replace("\n", ""))
           + "\n@media print{.pl-head{display:none!important}}\n")
    block = ('<style>%s</style><div class="pl pl-head" data-plate="%s">%s</div>%s'
             % (css, slug, re.sub(r"\n\s*", "", art), SCRIPT % ".pl-head .pl-art"))
    return text[:m.end()] + START + block + END + text[m.end():]


# what one head needs of its drawing that a whole page of them does not
EXTRA = {
    "flagged-in-hindsight": """
@container (max-width:36rem){.pl-head .p1.p1{--n:6.7rem}}""",
    "crucible-cockpit": """
.pl-head .p6 .p6-row{gap:.5rem}
@container (max-width:36rem){.pl-head .p6 .p6-n{font-size:.78rem}}""",
    "ifrs15-judgment-trainer": """
@container (max-width:36rem){.pl-head .p3 .p3-comb{margin-top:.7rem}.pl-head .p3 .p3-g i{height:3rem}.pl-head .p3 .p3-comb::after{height:.7rem}}
.pl-head .pl-key{margin-top:.5rem}""",
    "disappearing-exception": """
@container (max-width:36rem){.pl-head .p5 .p5-rows li{height:3.6rem}.pl-head .p5 .p5-field{height:14.4rem}}""",
    "would-you-sign": """
.pl-head .p4.p4-sealed{grid-template-columns:auto minmax(4rem,1fr) auto}
.pl-head .p4-sealed .p4-side li{display:block;height:1.9rem;line-height:1.9rem}
.pl-head .p4-sealed .p4-side .p4-c{display:block;text-align:right}
.pl-head .p4-sealed .p4-r .p4-c{text-align:left}
.pl-head .p4-sealed .p4-mid{height:7.6rem}""",
}
