# -*- coding: utf-8 -*-
"""Rebuild the index pages from content/pieces.json.

Content lives in content/pieces.json. Design lives here and in site.css.
This script never touches a piece's own HTML except to give it a way back
into the site, and it never touches the stylesheet. Run by the GitHub
Action on every push, so the site relists itself.
"""
from html.parser import HTMLParser

import base64, collections, datetime, hashlib, html, json, math, os, re, shutil, struct, subprocess, sys, tempfile, urllib.parse

ROOT    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = json.load(open(os.path.join(ROOT, "content", "pieces.json"), encoding="utf-8"))
METRICS = json.load(open(os.path.join(ROOT, "content", "metrics.json"), encoding="utf-8"))
# the case map: for each featured piece, where in the record each of the eight
# slots is answered. A reading of the pieces, kept out of this file so that
# disagreeing with a placement is an edit to content rather than to the build.
CASES   = json.load(open(os.path.join(ROOT, "content", "cases.json"), encoding="utf-8"))
# the capability map: which pieces evidence each of the four things the about
# page says the portfolio demonstrates. Membership is a reading; every number
# printed beside it is recomputed from the measurements on each build.
CAPS    = json.load(open(os.path.join(ROOT, "content", "capabilities.json"), encoding="utf-8"))
# the review map: which three featured pieces the selected page leads with,
# which four stand behind them, and what capability each is read as evidence
# of. A reading like the case map, kept out of this file for the same reason;
# every title, link, figure and count printed beside it is recomputed here.
REVIEW  = json.load(open(os.path.join(ROOT, "content", "review.json"), encoding="utf-8"))
# the parts of a resume nothing here can measure: education, employment and
# named skills. Everything else on resume.html is generated from the same
# measurements the rest of the site uses, and a section with no entries is
# not rendered at all.
RESUME_D = json.load(open(os.path.join(ROOT, "content", "resume.json"), encoding="utf-8"))
# the change ledger of the last content pass; written by build/ledger.py,
# read here for one computed sentence on the colophon and for check 16
try:
    LEDGER = json.load(open(os.path.join(ROOT, "content", "ledger.json"), encoding="utf-8"))
except Exception:
    LEDGER = {}
HERE    = os.path.dirname(os.path.abspath(__file__))
STRIP   = json.load(open(os.path.join(HERE, "figures.json"), encoding="utf-8"))
OUT     = ROOT

S        = CONTENT["site"]
NAME     = S["name"]
SHORT    = S["short"]
EMAIL    = S["email"]
SITE_URL = S["url"]
SITE_HOST = urllib.parse.urlparse(SITE_URL).netloc
# Recruiter fields. All optional: an empty value renders nothing, so the
# owner fills them in pieces.json (or the editor) when Alex has them, and no
# placeholder can ever look production-ready.
RESUME    = (S.get("resume") or "").strip()
LINKEDIN  = (S.get("linkedin") or "").strip()
GITHUB    = (S.get("github") or "").strip()
# Shown on About, the resume and its PDF only: a caller has read one of them.
PHONE     = (S.get("phone") or "").strip()
COOP_TERM = (S.get("coop_term") or "").strip()
GRAD_YEAR = (S.get("grad_year") or "").strip()
# Term standing, e.g. 2B: the fact a co-op recruiter screens on. Owner input,
# like the name; an empty value renders nothing.
STANDING  = (S.get("standing") or "").strip()
WPM      = 230
DOC_MIN  = 1200
TODAY    = datetime.date.today()
# The address is written once, in content/pieces.json, and everything that shows
# it derives from that. A label typed by hand is a label that survives a move:
# the footer of every page used to print the old address while linking to the
# new one, which is the single contradiction this site cannot afford.
HOST     = SITE_URL.split("//", 1)[-1].rstrip("/")
# The site's own former addresses. GitHub still answers on the first one and
# redirects it here, so a page that prints it is not broken, only stale, and
# the build corrects it. Only these are corrected: another person's site that
# happens to live on github.io is a citation, and rewriting it to this host
# sent a reader of five-shall-paragraphs to a book that is not here.
FORMER_HOSTS = ("alexrajcoomar.github.io",)
# Other people's github.io sites that a piece cites by name, each with the
# work it hosts. Anything on github.io that is neither this host, a former
# one, nor named here fails check 2.
CITED_HOSTS = {
    "koenderks.github.io": "Derks, Statistical Audit Sampling with R",
}

# The colophon describes the font subset in numbers, so those numbers are
# measured from the shipped file and the cmap the subset was cut to, the same
# way every other figure on the site is measured rather than typed.
FONT_BYTES = os.path.getsize(os.path.join(ROOT, "InterVariable-sub.woff2"))
FONT_CODEPOINTS = len([c for c in open(
    os.path.join(HERE, "font-subset-cmap.txt"), encoding="utf-8"
).read().strip().split(",") if c != ""])
# The chrome faces site.css sets the shell in, as build/chrome_fonts.py cut
# them: file, codepoints and glyphs from fonts/manifest.json (held to each
# file's sha256 by check 18), bytes from the file itself.
try:
    _FONT_MAN = json.load(open(os.path.join(ROOT, "fonts", "manifest.json"), encoding="utf-8"))
except (OSError, ValueError):
    _FONT_MAN = {}
CHROME_FACES = [dict(rec, file=f, size=os.path.getsize(os.path.join(ROOT, f)))
                for f, rec in sorted((_FONT_MAN.get("files") or {}).items())
                if rec.get("piece") == "chrome" and os.path.exists(os.path.join(ROOT, f))]

# The definitions behind the counted numbers, stated once. The colophon
# prints them as a list, and every counted number on a generated page carries
# the id of the definition it was counted under, so a reader can open the
# definition from the number rather than hunt for it.
# Each definition is a rule and its edge cases, kept apart rather than run
# together. The rule is the sentence that decides the ordinary case and is
# always visible; the edges are the exclusions and thresholds that decide the
# awkward ones, and the colophon folds them into a disclosure so the list can
# be read at a glance without losing a word of what it excludes. A number's
# own dialog still shows both, because a definition a reader opened from a
# figure has to be the whole definition.
DEFS = [
    ("pieces", "Pieces",
     "An entry in content/pieces.json with a file behind it.",
     "The three run transcripts are measured and held to the same record but are not entries, "
     "so they are not pieces and not in the corpus line."),
    ("words", "Words",
     "The text of the rendered document after its own scripts have run, with script, style and "
     "noscript removed and collapsed answers included, whether or not a reader has opened them.",
     "The site's own chrome around a piece is not counted: the header, the return bar, the footer, "
     "the contents rail, the search dialog and the line that says what the piece was built from. "
     "A word is a whitespace-separated token containing at least one letter or digit. Question banks "
     "inside the interactive tools are held in code, so they are not counted anywhere."),
    ("mins", "Reading time",
     f"Derived, not counted: words divided by {WPM} words per minute, rounded, minimum one minute.",
     f"A page that renders under {DOC_MIN:,} words is treated as an instrument rather than a document "
     "and carries no reading time."),
    ("figures", "Figures",
     "A top-level svg element in the rendered page, not nested inside another one, covering at least "
     "6,000 square units, which excludes inline glyphs and icons.",
     "Counted after render, so it includes charts a script draws on load; charts built purely from "
     "HTML and CSS are not counted, so the number is a floor rather than a ceiling."),
    ("tables", "Tables",
     "A table element in the rendered document after its scripts have run, wherever it stands.",
     ""),
    ("checkpoints", "Checkpoint questions",
     "A details element in the rendered document: a question or a worked answer folded away for the "
     "reader to try first.",
     ""),
]
DEF_BY_ID = {d[0]: d for d in DEFS}

def def_full(d):
    """A definition as one string: the rule, then its edge cases. What the
    dialog behind a counted number shows, and what the definition was before
    the rule and the edges were separated."""
    return (d[2] + " " + d[3]).strip() if d[3] else d[2]

def md(value, kind, of=None, text=None):
    """A counted number as a data element: the raw value, the id of the
    definition it was counted under, and the piece it belongs to when it
    belongs to one. With scripts on, the number opens its definition and its
    measurement; with scripts off it stands as text, and the definition is on
    the colophon."""
    of_attr = f' data-of="{esc(of)}"' if of else ""
    return f'<data class="m" value="{value}" data-m="{kind}"{of_attr}>{text if text is not None else n(value)}</data>'

def reading_minutes(w): return max(1, round(w / WPM))

def density_label(words, apparatus):
    if words < 400: return None
    per = apparatus / words * 1000
    if per < 1.0: return "Prose"
    if per < 3.0: return "Mixed"
    return "Dense"

P = []
for i, row in enumerate(CONTENT["pieces"]):
    p = dict(row)
    m = METRICS.get(p["slug"], {"words": 0, "figures": 0, "tables": 0})
    p["words"], p["figures"], p["tables"] = m["words"], m["figures"], m["tables"]
    p["apparatus"] = m["figures"] + m["tables"]
    p["order"] = i
    p["url"] = p.get("url") or (p["slug"] + ".html")
    p["tags"] = p.get("tags") or []
    p["demo"] = p.get("demo") or ""
    for flag in ("featured", "pwa"):
        p[flag] = bool(p.get(flag))
    if p["words"] < DOC_MIN:
        p["mins"] = None; p["density"] = None
    else:
        p["mins"] = reading_minutes(p["words"])
        p["density"] = density_label(p["words"], p["apparatus"])
    p["is_doc"] = p["words"] >= DOC_MIN
    P.append(p)

TOTAL_WORDS = sum(p["words"] for p in P)
TOTAL_FIGS  = sum(p["figures"] for p in P)
TOTAL_TBLS  = sum(p["tables"] for p in P)
CHECKPOINTS = sum(METRICS.get(p["slug"], {}).get("details", 0) for p in P)
COURSES     = sorted({p["c"] for p in P if p["c"]})
N_TOOLS     = sum(1 for p in P if p["k"] == "Tool")
N_PWA       = sum(1 for p in P if p["pwa"])
N_INDEP     = sum(1 for p in P if p["surface"] == "independent")
N_COURSE    = sum(1 for p in P if p["surface"] == "course")
N_PERSONAL  = sum(1 for p in P if p["surface"] == "personal")

def esc(s): return html.escape(str(s), quote=True)

def kwords(n):
    return f"{n/1000:.0f}k" if n >= 1000 else str(n)

# ------------------------------------------------------------ shell ----
import atlas as atlas_mod
import invariance
from remember import remember
import claims
import marks as marks_mod
import fingerprint
# the last content pass's own account of what it got wrong and left undone,
# written by hand during the pass; printed on the colophon, not filed away
try:
    LEDGER_NOTES = json.load(open(os.path.join(HERE, "ledger-notes.json"), encoding="utf-8"))
except Exception:
    LEDGER_NOTES = {}

# The exceptions the site declares by name, so the claims they qualify can
# fail: the records the em dash rule leaves as written, and the pages the
# fit row allows past 320px. A page not named here that breaks the rule
# fails the build; a page named here that no longer needs it does too.
try:
    DECLARED = json.load(open(os.path.join(ROOT, "content", "declared.json"), encoding="utf-8"))
except (OSError, ValueError):
    DECLARED = {}
import emdash
import flowcharts
import desk as desk_mod
import scenes
import home_scenes
import selected_plates
import isles
import heads
import opened
import opened as opened_papers
import spelling
import titleprint
import weave

# American spellings the build's own words must not use. Whole words, any
# case; -ize forms are Canadian and are not listed, and "dialog" is the HTML
# element's name as well as a word, so it is not listed either.
US_SPELLINGS = {
    "color", "colors", "colored", "coloring", "colorful", "center", "centers", "centered", "centering",
    "meter", "meters", "liter", "liters", "fiber", "fibers", "theater", "theaters", "gray", "grays",
    "favor", "favors", "favored", "favorite", "favorites", "flavor", "flavors", "flavored", "honor",
    "honors", "honored", "humor", "labor", "labors", "neighbor", "neighbors", "neighboring", "harbor",
    "rumor", "rumors", "vigor", "behavior", "behaviors", "defense", "defenses", "offense", "pretense",
    "catalog", "catalogs", "traveled", "traveling", "traveler", "modeled", "modeling", "canceled",
    "canceling", "labeled", "labeling", "signaled", "totaling", "totaled", "jewelry", "fulfill",
    "fulfills", "fulfilled", "enrollment", "installment", "skillful", "mold", "molds", "plow", "sulfur",
    "maneuver", "counselor", "marvelous", "armor", "clamor", "endeavor", "odor", "parlor", "savior",
    "splendor", "valor", "somber", "specter", "caliber", "saber", "chili", "draft-", "pajamas", "ax",
    "esthetic", "leukemia", "anemia", "paralyzed-", "dependent-", "checkered", "encyclopedia-",
}

# Five entries. The four shelves are one statement filtered four ways and are
# reached from the statement's own subtotal rows and from Work, which is the
# whole of it; Notes is the colophon, where every column is defined.
NAV = [("library.html","Work"),("atlas.html","Atlas"),("about.html","About")]

# Research, Coursework and Tools are one sequence and each said so on its
# own -- "Section 01", "Section 02", "Section 03" -- without ever showing
# the other two. The Atlas had the same problem with its six wall labels
# and answered it with a guide that is progress, contents and skip control
# at once. The same guide is reused here rather than restated.
SECTIONS = [("research.html",   "Research and writing"),
            ("coursework.html", "Coursework"),
            ("tools.html",      "Interactive tools")]

def section_guide(page):
    """The Atlas sequence guide, carried to the three section pages.

    aria-current is "page" rather than "step": the Atlas marks a position
    in a tour, this marks a position in a site, and a screen reader should
    hear the difference."""
    items = "\n".join(
        '        <li><a href="%s"%s><b>%02d</b> %s</a></li>'
        % (u, ' aria-current="page"' if u == page else '', i, esc(t))
        for i, (u, t) in enumerate(SECTIONS, 1))
    return (f'  <nav class="guide sections" aria-label="The three sections">\n'
            f'    <p class="guide-h">The sections '
            f'<span class="guide-c">{len(SECTIONS)} in the sequence</span></p>\n'
            f'    <ol>\n{items}\n    </ol>\n'
            f'  </nav>')

def section_eyebrow(page):
    """The eyebrow keeps its class, which the Atlas page also uses, and
    gains the total the plate index carries: 01 / 03 rather than 01."""
    n = [u for u, _ in SECTIONS].index(page) + 1
    return (f'<p class="eyebrow accent">Section '
            f'<span class="tnum">{n:02d} / {len(SECTIONS):02d}</span></p>')


def kick(label, right):
    """The ruled heading the core five open on: the page's name at the left
    and what the first screen shows at the right, over a rule in the ink. It
    keeps the eyebrow's classes, so every reader of an eyebrow still finds it."""
    return (f'<p class="eyebrow accent kick"><span class="kick-l">{label}</span> '
            f'<span class="kick-r">{right}</span></p>')


# --------------------------------------------------------------- assets ----
# A stylesheet and a script are cached by URL, and a reader who has been here
# before keeps the copy they already have until it expires. That is fine while
# the two agree, and it is not fine the moment one of them changes: the live
# page ran yesterday's globe against today's markup for a good ten minutes
# after a deploy. Each asset therefore carries a short digest of its own
# contents in the query string, so a changed file is a different URL and can
# never be served from a copy of the old one.
ASSET_V = {}

def asset(name):
    v = ASSET_V.get(name)
    return name + ("?v=" + v if v else "")

def _digest(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]

def stamp_assets(generated):
    """generated: name -> the text this build is about to write. Anything not
    generated is read from disk, because it is hand-written and already there."""
    for name in ("site.css", "figures.css", "site.js", "home.css", "home.js", "undersky.js", "atlas.js", "atlas-sample.js", "long.css", "long.js", "pieces.css", "voice.css"):
        if name in generated:
            ASSET_V[name] = _digest(generated[name])
            continue
        path = os.path.join(OUT, name)
        if os.path.exists(path):
            ASSET_V[name] = _digest(open(path, encoding="utf-8",
                                         errors="ignore").read())

# The undersky, the ground behind the pages (build/undersky/), and how much ink it may have on
# each: the far side of the globe laid flat round it, alive at rest. It belongs to the four pages
# a reader meets first. The resume is for printing, and the Atlas has the contours themselves.
UNDERSKY_INK = {"index.html": 0.05, "selected.html": 0.035, "library.html": 0.035, "about.html": 0.03}
# The most ink of a single line in the open (the margins, round the globe and the print, and
# between sections: wherever nothing is read), in the dark theme; the light theme takes nine tenths of it. Behind what is read a line never
# passes the page's own ink above. UNDERSKY_OPEN = 0.05 brings back the strict reading, no
# line over five parts in a hundred anywhere.
UNDERSKY_OPEN = 0.2
# where the ground stands on each page: round the globe; round the column, turned so that the
# seven pieces are in the margins; the same, turned to the group being read and giving way to
# the links; round the print, seen from the north pole
UNDERSKY_LOOK = {"index.html": "globe", "selected.html": "far", "library.html": "weave", "about.html": "print"}
UNDERSKY_WAIT = (15, 40)        # seconds from one shooting star to the next: the least, and the average; read there too
UNDERSKY_TIDE = 40              # seconds to a step of the level its lines are cut at; check 77 reads it in the script


def parts_words(share):
    """A share of ink as the colophon says it, in parts of a hundred, in words."""
    words = {3: "three", 4: "four", 5: "five", 8: "eight", 10: "ten", 12: "twelve", 16: "sixteen", 20: "twenty"}
    return words.get(int(round(share * 100)), "%g" % (share * 100))


def undersky_sets():
    """The sets of pieces the ground can be turned to and drawn for: the
    roles, the pieces on Selected, and the three groups of the list on Work."""
    return ([{"id": r["id"], "pieces": r["pieces"]} for r in LENSES] + [{"id": "selected", "pieces": [p["slug"] for p in featured_pieces()]}]
            + [{"id": g, "pieces": [p["slug"] for p in P if p["surface"] == g]} for g in ("independent", "course", "personal")])


def undersky_js():
    """undersky.js: the script in build/undersky/ with the marks, the pieces and
    the links it draws from. A mark is open where the globe draws it open: coursework, but not a tool."""
    sys.path.insert(0, os.path.join(HERE, "undersky"))
    import undersky as undersky_mod
    src = open(os.path.join(HERE, "undersky", "undersky.js"), encoding="utf-8").read()
    open_ = {r["s"] for r in ATLAS["regions"] if r["surface"] == "course" and r["k"] != "Tool"}
    pieces = [{"slug": r["s"], "place": r["p"], "words": _by_slug_all[r["s"]]["words"], "url": r["u"], "name": globe_words(r).get("n", r["t"])}
              for r in ATLAS["regions"] if r["surface"] != "author"]
    pack = undersky_mod.pack(ATLAS["points"], undersky_sets(), open_, pieces, ATLAS["edges"])
    return src.replace("{{PACK}}", json.dumps(pack, separators=(",", ":"), ensure_ascii=False))


def home_parts(kind):
    """home.js or home.css: the home page's drawings, one file each in
    build/home/, joined in the order of their names. Only that page loads
    them, so the other pages do not carry them."""
    folder = os.path.join(HERE, "home")
    names = sorted(f for f in os.listdir(folder) if f.endswith("." + kind))
    return "\n".join(open(os.path.join(folder, f), encoding="utf-8").read().strip("\n") + "\n" for f in names)


# Line icons, one weight, drawn on a 24 unit square. Each stands beside a word
# or carries a label on its control, so none is announced.
ICONS = {
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
    "moon": '<path d="M20 14.2A8 8 0 0 1 9.8 4 8 8 0 1 0 20 14.2Z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
    "go": '<path d="M4 12h16M14 6l6 6-6 6"/>',
    "fall": '<path d="M12 4v16M6 14l6 6 6-6"/>',
    "down": '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>',
}


SERIF_PRELOAD = '<link rel="preload" href="fonts/sourceserif4-chrome.woff2" as="font" type="font/woff2" crossorigin>\n'


def icon(name):
    return f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


def icon_named(name, cls):
    """The same drawing for a page that does not load the site's stylesheet."""
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


def hire_control(page=""):
    # On the resume itself the control names where the reader already is,
    # the way the main navigation marks its current page.
    cur = ' aria-current="page"' if page == "resume.html" else ""
    return f'<a class="hire" href="resume.html"{cur}>Resume</a>'


def hire_email(named=False):
    if not EMAIL:
        return ""
    label = "Email " + SHORT.split()[0] if named else "Email"
    return f'<a href="mailto:{esc(EMAIL)}">{esc(label)}</a>'


def hire_footer():
    available = f'<strong>Available for co-op {esc(COOP_TERM)}</strong>' if COOP_TERM else ""
    roles = "".join(f'<a href="index.html?lens={esc(r["id"])}">{esc(r["label"])}</a>' for r in LENSES)
    # Without declared lenses there is nothing to route to, so no label either.
    if roles:
        roles = f'<nav aria-labelledby="hire-roles"><span class="hire-label" id="hire-roles">Work by role</span>{roles}</nav>'
    return f"""<div class="hire-row">
    {available}
    <a href="resume.html">Resume</a>{hire_email()}
    {roles}
  </div>"""


def top_bar(page=""):
    """The bar at the head of every page. The pages this build writes and the
    converted documents it only maintains print the same one."""
    cur = ' aria-current="page"'
    nav = "\n      ".join(f'<a href="{u}"{cur if u == page else ""}>{t}</a>' for u, t in NAV)
    return f"""<header class="top">
  <div class="bar">
    <a class="brand" href="index.html"><span>{esc(SHORT)}</span></a>
    <nav class="main" aria-label="Sections">
      {nav}
    </nav>
    <div class="hbtns">
      <button class="iconbtn searchbtn" type="button" id="searchbtn" aria-label="Search all work" title="Search (/)">{icon("search")}</button>
      <div class="themesel" id="themesel" role="group" aria-label="Theme">
        <button type="button" class="tsel" data-pick="dark" aria-pressed="false" aria-label="Dark theme" title="Dark theme">{icon("moon")}</button>
        <button type="button" class="tsel" data-pick="light" aria-pressed="false" aria-label="Light theme" title="Light theme">{icon("sun")}</button>
      </div>
      {hire_control(page)}
    </div>
  </div>
</header>"""


def undersky_tag(page):
    return f'\n<script src="{asset("undersky.js")}" defer></script>' if page in UNDERSKY_INK else ""


def undersky_attr(page):
    if page not in UNDERSKY_INK:
        return ""
    return (f' data-undersky="{UNDERSKY_INK[page]:g}" data-undersky-open="{max(UNDERSKY_OPEN, UNDERSKY_INK[page]):g}"'
            f' data-undersky-look="{UNDERSKY_LOOK.get(page, "far")}"')


def head(title, desc, page, extra="", cls=""):
    # a page class on the root element, for the one page whose layout is its
    # own. The theme script appends " js" to className rather than setting it,
    # so a class written here is still there after first paint.
    root = f' class="{esc(cls)}"' if cls else ""
    return f"""<!DOCTYPE html>
<html lang="en-CA"{root}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="color-scheme" content="light dark">
<meta name="author" content="{esc(NAME)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SHORT)} · portfolio">
<meta property="og:url" content="{SITE_URL}/{'' if page=='index.html' else page}">
<meta property="og:image" content="{SITE_URL}/og-card.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(". ".join(x.rstrip(".") for x in preview_says()))}. The words stand beside the globe the home page opens on.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE_URL}/og-card.png">
<link rel="canonical" href="{SITE_URL}/{'' if page=='index.html' else page}">
<link rel="manifest" href="site.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="preload" href="InterVariable-sub.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{asset("site.css")}">
<link rel="stylesheet" href="{asset("figures.css")}">
<link rel="icon" href="{FAVICON}">
<script>
/* Theme before first paint, so there is no flash. Obsidian is the site's
   default: a browser that holds no choice lands dark, and only the stored
   word "light" lands light. Wrapped because some embedded contexts throw
   on storage access, and a browser that throws still lands dark. */
(function(){{var t=null;try{{t=localStorage.getItem('theme');}}catch(e){{}}
document.documentElement.setAttribute('data-theme',t==='light'?'light':'dark');
document.documentElement.className+=' js';}})();
</script>
<!-- A control that can do nothing is worse than no control: with scripts
     off, the script-driven surfaces hide rather than sit dead. Everything
     they reach remains reachable as plain links and server-rendered lists. -->
<noscript><style>.hbtns .searchbtn,.hbtns .themesel,#keysbtn,.tools-bar,#corpusread,#atlasmini,.jsonly,.offline-controls{{display:none !important}}</style></noscript>{extra}{undersky_tag(page)}
</head>
<body{undersky_attr(page)}>
<a class="skip" href="#main">Skip to content</a>
{top_bar(page)}
<main id="main">
{role_context(page)}"""

# The manifest is embedded inside a <script>, and the editor now writes the
# titles, so a title is untrusted text as far as this file is concerned. The
# only sequence that can end a script block early is "</", so it is escaped;
# "\u003c/" is the same string to a JSON parser and inert to an HTML parser.
WORKJSON = json.dumps([{"t":p["t"],"s":p["s"],"u":p["url"],"k":p["k"],"c":p["c"],"d":p["d"]} for p in P],
                      separators=(",",":")).replace("</", "<\\/")

def _defs_json():
    """What a counted number can show: the definitions, the record's identity
    and each listed piece's measured figures. The record is named by the
    digest of content/metrics.json, so the dialog can say exactly which
    record a number came from without a date that would go stale."""
    mpath = os.path.join(ROOT, "content", "metrics.json")
    digest = hashlib.sha1(open(mpath, "rb").read()).hexdigest()[:12] if os.path.exists(mpath) else ""
    return json.dumps({
        "defs": {d[0]: {"t": d[1], "d": def_full(d)} for d in DEFS},
        "meas": {"tool": "build/measure.js", "record": "content/metrics.json", "digest": digest,
                 "pieces": len(P), "transcripts": len([k for k in METRICS if k not in {p["slug"] for p in P}])},
        "pieces": {p["slug"]: {"u": p["url"], "t": p["t"], "w": p["words"], "f": p["figures"], "b": p["tables"]} for p in P},
    }, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")

def foot(hire=True):
    return f"""</main>
<footer class="site">
  {hire_footer() if hire else ""}
  <div class="cols">
    <div>
      <h2>{esc(SHORT)}</h2>
      <p class="small fnote">Accounting and Financial Management, Analytics stream, University of Waterloo. {len(P)} published pieces: research, interactive tools and references, all of them running rather than described.</p>
      <p class="small"><a class="inlink" href="mailto:{EMAIL}">{EMAIL}</a></p>
    </div>
    <nav aria-label="Sections, from the footer">
      <h2>Sections</h2>
      <a href="research.html">Research and writing</a>
      <a href="coursework.html">Coursework</a>
      <a href="tools.html">Interactive tools</a>
      <a href="library.html">Full library</a>
    </nav>
    <nav aria-label="About this site">
      <h2>This site</h2>
      <a href="about.html">About and contact</a>
      <a href="colophon.html">Colophon and method</a>
      <a href="controls.html">Controls: what is tested</a>
      <a href="{isles.PAGE}">What each claim stands on, drawn</a>
      <a href="{SITE_URL}">{HOST}</a>
    </nav>
  </div>
  <div class="fine">
    <span>&copy; {TODAY.year} {esc(NAME)}</span>
    <span><b>{md(len(P), "pieces")}</b> pieces &middot; <button id="keysbtn" type="button" class="linkbtn">keyboard</button></span>
  </div>
</footer>

<!-- Search across every piece. Progressive: every link on the site works
     without it, and the button is the same route as the keyboard. -->
<dialog class="cmdk" id="cmdk" aria-label="Search all work">
  <div class="cmdk-panel">
    <input id="cmdk-input" type="text" placeholder="Search {len(P)} pieces by title, course or topic" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="cmdk-list">
    <ul class="cmdk-list" id="cmdk-list" role="listbox" aria-label="Results"></ul>
    <div class="cmdk-foot">
      <span><kbd>&#8593;</kbd><kbd>&#8595;</kbd> move</span><span><kbd>Enter</kbd> open</span><span><kbd>Esc</kbd> close</span>
    </div>
  </div>
</dialog>

<!-- The keyboard routes, written down. A shortcut nobody can find is the
     same as one that does not exist. Opened with ? or from the footer. -->
<dialog class="keys" id="keysheet" aria-labelledby="keystitle">
  <form method="dialog" class="keys-panel">
    <h2 id="keystitle">Keyboard</h2>
    <dl>
      <dt><kbd>/</kbd></dt><dd>Search every piece</dd>
      <dt><kbd>&#8984;</kbd><kbd>K</kbd></dt><dd>The same search</dd>
      <dt><kbd>g</kbd> <kbd>h</kbd></dt><dd>Home</dd>
      <dt><kbd>g</kbd> <kbd>r</kbd></dt><dd>Research</dd>
      <dt><kbd>g</kbd> <kbd>c</kbd></dt><dd>Coursework</dd>
      <dt><kbd>g</kbd> <kbd>t</kbd></dt><dd>Tools</dd>
      <dt><kbd>g</kbd> <kbd>l</kbd></dt><dd>Library</dd>
      <dt><kbd>g</kbd> <kbd>a</kbd></dt><dd>About</dd>
      <dt><kbd>?</kbd></dt><dd>This list</dd>
      <dt><kbd>P</kbd></dt><dd>Atlas: Planisphere, when single-key shortcuts are on</dd>
      <dt><kbd>+</kbd> <kbd>&#8722;</kbd> <kbd>0</kbd></dt><dd>Atlas: zoom in, zoom out, reset, when single-key shortcuts are on</dd>
    </dl>
    <p class="keys-pref"><label><input type="checkbox" id="keysingles" checked>
      Single-key shortcuts. Turn these off if a key press where you did not
      mean one keeps opening things; search stays on <kbd>&#8984;</kbd><kbd>K</kbd>.</label></p>
    <button class="close">Close</button>
  </form>
</dialog>
<!-- A counted number opens here: its definition, the file it was measured
     from, the script and the record. The data is the build's, the text is the
     colophon's, and the dialog is the browser's. -->
<dialog class="prov" id="prov" aria-labelledby="prov-h">
  <form method="dialog" class="prov-panel">
    <p class="prov-k" id="prov-k"></p>
    <h2 id="prov-h"></h2>
    <p class="prov-def" id="prov-def"></p>
    <p class="prov-src" id="prov-src"></p>
    <p class="prov-links" id="prov-links"></p>
    <p class="prov-re" id="prov-re" aria-live="polite"></p>
    <p class="prov-ticks">Tick: an addend counted into the footing. Footed: the printed total agrees.</p>
    <button type="button" class="reperform" id="prov-reperform" hidden>Re-perform</button>
    <button class="close">Close</button>
  </form>
</dialog>
<script type="application/json" id="defs">{_defs_json()}</script>
<script>
window.WORK = {WORKJSON};
</script>
<script src="{asset("site.js")}" defer></script>
</body>
</html>
"""

# ------------------------------------------------------ components ----
# The statement: one grammar for the home page, the four shelves and the
# chrome inside a piece. A row is a title and three measured figures; a
# subtotal is an origin; the total is the corpus line. Every number is
# metrics.json or a sum of it, and checks 12 and 13 hold them.

def n(x):
    return f"{x:,}"

def cn(x, noun):
    """A count and its noun, singular when the count is one: "1 table",
    "2 tables", "1,082 words"."""
    return f"{x:,} {noun}" + ("" if x == 1 else "s")

def stmt_cells(w, f, t, mins=None, of=None):
    # Minutes sit under the word count rather than in a column of their own:
    # a fifth column does not fit a 390px phone, and the two belong together
    # anyway, one counted and one derived from it. A page under DOC_MIN words
    # carries none, which is the colophon's rule, not a missing value.
    mm = f'<span class="mins">{md(mins, "mins", of, str(mins))} min</span>' if mins else ""
    return (f'<td class="n">{md(w, "words", of)}{mm}</td><td class="n fig">{md(f, "figures", of, str(f))}<span class="tb"> &middot; {md(t, "tables", of, str(t))}</span></td>'
            f'<td class="n tab">{md(t, "tables", of, str(t))}</td>')

def flagged_lift(p):
    """The one graft from the Specimen thesis: the result line of Flagged in
    Hindsight, read from the piece's own result element at build time and
    registered with the caption check. If the element is not there, there is
    no line; nothing is typed in its place."""
    try:
        raw = open(os.path.join(OUT, p["url"]), encoding="utf-8", errors="ignore").read()
    except OSError:
        return None
    m = re.search(r'<div class="big-stat">(.*?)</div>', raw, re.S)
    if not m:
        return None
    inner = re.sub(r"<br\s*/?>", " ", m.group(1))
    num = re.sub(r"<small>.*", "", inner, flags=re.S).strip()
    sm = re.search(r"<small>(.*?)</small>", inner, re.S)
    txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", sm.group(1)))).strip() if sm else ""
    if not num:
        return None
    CAPTIONS.append((num + " " + txt, p["url"]))
    return num, txt

def stmt_row(p, lift=None, featured=True):
    sub = f'<span class="s">{esc(p["s"])}</span>' if p.get("s") else ""
    row_class = "item" if featured else "lens-item"
    out = (f'<tr class="{row_class}{" haslift" if lift else ""}" data-o="{p["surface"]}" data-piece="{esc(p["slug"])}" data-featured="{str(featured).lower()}"{"" if featured else " hidden"}><th scope="row"><a href="{p["url"]}">{esc(p["t"])}</a>{sub}</th>'
           + stmt_cells(p["words"], p["figures"], p["tables"], piece_mins(p), of=p["slug"]) + "</tr>")
    if lift:
        out += (f'\n<tr class="liftrow" data-piece="{esc(p["slug"])}"{"" if featured else " hidden"}><td colspan="4"><span class="lift">{esc(lift[1])}: <b>{esc(lift[0])}</b></span></td></tr>')
    return out

def stmt_subrow(label, d, href, note=None, cls="sub", sub2="", n=None):
    nr = f'<a class="nref" href="#n{note}" aria-label="Note {note}">{note}</a>' if note else ""
    s2 = f'<span class="sub2">{esc(sub2)}</span>' if sub2 else ""
    # The origin counts sit in the same counted-number channel as the words,
    # so a reader can re-perform the footing from the printed addends.
    shown = esc(label) if n is None else f'{esc(label)}, {md(n, "pieces", None, str(n))}'
    if n is not None and cls == "total":
        shown = f'{esc(label)}, {md(n, "pieces", None, str(n))} pieces'
    return (f'<tr class="{cls}"><th scope="row"><a href="{href}">{shown}</a>{nr}{s2}</th>'
            + stmt_cells(d["words"], d["figures"], d["tables"]) + "</tr>")

def stmt_head_cells():
    return ('<thead><tr><th scope="col">Piece</th>'
            '<th scope="col" class="n"><a href="colophon.html#def-words">Words<span class="nref">1</span></a></th>'
            '<th scope="col" class="n fig"><a href="colophon.html#def-figures">Figures<span class="tb tbh"><span class="dot">&middot; </span>tables</span><span class="nref">1</span></a></th>'
            '<th scope="col" class="n tab"><a href="colophon.html#def-tables">Tables<span class="nref">1</span></a></th></tr></thead>')

def link_degree(slug):
    """How many documents this one is joined to by a link its prose makes, or
    that another document's prose makes to it. The same edges the sphere draws
    as chords, counted per document."""
    n = 0
    for a, b in ATLAS.get("edges") or ():
        if a == slug or b == slug:
            n += 1
    return n


def linked_pieces(slug):
    """How many different pieces this one is joined to. Two pieces that link
    to each other are two links and one piece, so this is what a row may call
    linked pieces."""
    return len(weave.joined(ATLAS.get("edges") or (), slug))


def fingerprint_coverage():
    """How much of the figure the statement actually draws. Each layer is only
    there when its value is, and one of them is rarely there: a chord joins two
    of the ring's nodes, so a document with fewer than two figures has nowhere
    to put one however many links it records."""
    out = {"pieces": len(P), "links": 0, "chords": 0, "rays": 0, "nodes": 0, "elements": 0}
    for q in P:
        d = fingerprint.derive(q["words"], q["figures"], q["tables"], link_degree(q["slug"]))
        out["links"] += 1 if d["C"] else 0
        out["chords"] += 1 if (d["C"] and d["F"] >= 2) else 0
        out["rays"] += 1 if d["T"] else 0
        out["nodes"] += 1 if d["F"] else 0
        # boundary, the ray path, the ring, the chord path, a node each, and
        # the observer and the author's datum
        out["elements"] += (1 + (1 if d["T"] else 0) + (1 if d["F"] else 0)
                            + (1 if (d["C"] and d["F"] >= 2) else 0) + d["F"] + 2)
    return out


# The boxes that hold a drawn instrument and nothing else. A rule may place
# one of these and colour it; it may not set a size on what is inside it,
# because the figure's stroke rule was computed for the one size the build
# draws it at. Named here so check 35 can refuse a descendant rule that
# reaches the instrument without naming its class.
INSTRUMENT_FRAMES = ("cfig", "priority-fingerprint", "support-fingerprint")


def piece_fingerprint(p):
    """The row's own four measured values as one figure. Nothing here is
    chosen: the radius is the word count, the rays are the tables, the nodes
    are the figures and the chords are the recorded links."""
    return fingerprint.svg(p["words"], p["figures"], p["tables"], link_degree(p["slug"]))


# ------------------------------------------------------- selected work ----
# Eight slots, in the order a reader needs them. The vocabulary is fixed here;
# what fills a slot never is. A slot is answered by a heading the piece already
# carries, by another document the corpus records a link to, or by a value this
# build holds. A slot nothing answers prints as not carried, because a shape
# with a hole in it tells a reader more than a hole that has been filled in.
CASE_SLOTS = [
    ("question",   "Question",   "What the piece set out to settle."),
    ("context",    "Context",    "What was already on the table when it started."),
    ("approach",   "Approach",   "The method, fixed before the result."),
    ("evidence",   "Evidence",   "What the argument rests on, and how it is labelled."),
    ("build",      "Build",      "What was made in order to answer it."),
    ("finding",    "Finding",    "The result, in its narrow form."),
    ("limitation", "Limitation", "What the piece will not carry."),
    ("artifact",   "Artifact",   "The thing you can open."),
]
CASE_BY_SLUG = {p["slug"]: p for p in P}


# The home page's statement band is a shelf of fixed depth. The number is
# not decoration: the sphere swings to face each row as it reaches the
# reading line, and the register holds that the spring settles within 700ms
# of the last scroll and then asks for no frame. The band carries the whole
# featured set, seven rows, so the home page states the same count as the
# selected page, the resume and the hiring page. A seventh row was once
# measured at one frame past that bound on the return to the top; the audit
# measures the return on every run, so the band's depth is held by that
# measurement rather than by this number.
HOME_ROWS = 7


def featured_pieces():
    """The pieces recorded as featured. The count is not fixed here: it is whatever the file
    declares, so the selected page and the resume cannot print different
    numbers of the same set. The home band takes the first HOME_ROWS of
    them and says so. They stand in the order the review map gives them, so
    the resume and the home page lead with the same work the selected page does."""
    order = [d["slug"] for side in ("primary", "supporting") for d in REVIEW.get(side) or ()]
    return sorted((q for q in P if q["featured"]),
                  key=lambda q: order.index(q["slug"]) if q["slug"] in order else len(order))
_CASE_H = re.compile(r"<(h[1-6])\b([^>]*)>(.*?)</\1>", re.S | re.I)


def case_headings(url):
    """Every heading in a piece that carries an id, as id to text. Read from
    the file on every build rather than stored here, so a heading cannot go on
    being quoted after the piece stopped saying it. Tags inside a heading
    become a space, which is how build/invariance.py records the same text."""
    path = os.path.join(OUT, url)
    if not os.path.exists(path):
        return {}
    raw = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1>", " ",
                 open(path, encoding="utf-8", errors="ignore").read(), flags=re.S | re.I)
    out = {}
    for m in _CASE_H.finditer(raw):
        i = re.search(r'\bid="([^"]+)"', m.group(2))
        if not i:
            continue
        txt = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(3)))).strip()
        if txt and i.group(1) not in out:
            out[i.group(1)] = txt
    return out


def case_rows(slug):
    """The eight slots for one featured piece, each resolved to where it is
    answered. Nothing is invented for a slot the map leaves empty."""
    p = CASE_BY_SLUG[slug]
    spec = (CASES.get("cases") or {}).get(slug) or {}
    heads = case_headings(p["url"])
    rows = []
    for key, label, meaning in CASE_SLOTS:
        s = spec.get(key) or {}
        r = {"key": key, "label": label, "meaning": meaning, "kind": None}
        if "sec" in s and s["sec"] in heads:
            r.update(kind="sec", id=s["sec"], text=heads[s["sec"]],
                     href="%s#%s" % (p["url"], s["sec"]))
        elif "doc" in s:
            docs = [CASE_BY_SLUG[d] for d in s["doc"] if d in CASE_BY_SLUG]
            if docs:
                r.update(kind="doc", docs=docs)
        elif s.get("rec") == "built_from" and p.get("built_from", "").strip() not in ("", NOT_DECLARED):
            r.update(kind="rec", text=p["built_from"].strip(), label_as="built_from")
        elif s.get("rec") == "piece":
            r.update(kind="rec", text=p["demo"] or p["s"], href=p["url"])
        rows.append(r)
    return rows


def case_coverage():
    """How much of the shape the featured pieces actually carry, by where each slot
    is answered. The gap is the point of the number, so it is counted."""
    out = {"pieces": 0, "slots": 0, "sec": 0, "doc": 0, "rec": 0, "gap": 0}
    for slug in (CASES.get("cases") or {}):
        if slug not in CASE_BY_SLUG:
            continue
        out["pieces"] += 1
        for r in case_rows(slug):
            out["slots"] += 1
            out[r["kind"] or "gap"] += 1
    return out


def case_cell(r):
    """One slot, rendered. A section quotes the piece's own heading and opens
    it; a document names the documents the corpus records; a record prints the
    value the build holds; a slot with nothing behind it says so."""
    if r["kind"] == "sec":
        return ('<a class="cslot" href="%s">%s</a>' % (esc(r["href"]), esc(r["text"]))
                + ' <span class="cwhere">section</span>')
    if r["kind"] == "doc":
        links = ", ".join('<a class="cslot" href="%s">%s</a>' % (esc(d["url"]), esc(d["t"]))
                          for d in r["docs"])
        return links + ' <span class="cwhere">%s</span>' % (
            "linked document" if len(r["docs"]) == 1 else "linked documents")
    if r["kind"] == "rec":
        if r.get("href"):
            return ('<a class="cslot" href="%s">Open it</a> <span class="cnote">%s</span>'
                    % (esc(r["href"]), esc(r["text"])))
        # the same label the piece's own line carries, so the sentence a reader
        # meets here is the sentence they meet on the document
        if r.get("label_as") == "built_from":
            # Two of the recorded lines open with a "Built on" clause of their
            # own, and the label would double it. The label is dropped there
            # rather than the sentence rewritten, because the sentence is the
            # owner's and lives in content/pieces.json.
            v = r["text"]
            if v[:6].lower() == "built ":
                return '<span class="cnote">%s</span>' % esc(v)
            return '<span class="cnote"><b>Built from</b> %s</span>' % esc(v)
        return '<span class="cnote">%s</span>' % esc(r["text"])
    return '<span class="cgap">Not carried</span>'


def case_entry(k, p):
    """One case: the measured line, the piece's own blurb, and the eight
    slots as a table whose row headers are the slot names."""
    rows = case_rows(p["slug"])
    held = sum(1 for r in rows if r["kind"])
    trs = "\n".join(
        '        <tr%s><th scope="row"><span class="cslotname">%s</span>'
        '<span class="cmeaning">%s</span></th><td>%s</td></tr>'
        % ("" if r["kind"] else ' class="cempty"', esc(r["label"]), esc(r["meaning"]), case_cell(r))
        for r in rows)
    mins = f'{p["mins"]} min' if p["mins"] else "instrument"
    return f"""  <article class="case" id="case-{esc(p["slug"])}">
    <div class="casehead">
      <p class="ceyebrow"><span class="num tnum">{k:02d}</span> {kind_chip(p)} <span class="csurf">{esc(SURF_LABEL[p["surface"]])}</span> <span class="cdate">{esc(p["d"])}</span></p>
      <h2 class="ctitle"><a href="{esc(p["url"])}">{esc(p["t"])}</a></h2>
      <p class="csub">{esc(p["s"])}</p>
      <div class="cfig" aria-hidden="true">{piece_fingerprint(p)}</div>
    </div>
    <p class="cmeasure"><span>{cn(p["words"], "word")}</span><span>{cn(p["figures"], "figure")}</span><span>{cn(p["tables"], "table")}</span><span>{cn(link_degree(p["slug"]), "recorded link")}</span><span>{esc(mins)}</span></p>
    <p class="cblurb">{esc(p["blurb"])}</p>
    <table class="ctable">
      <caption class="csr">The eight slots for {esc(p["t"])}, {held} of {len(CASE_SLOTS)} carried</caption>
      <tbody>
{trs}
      </tbody>
    </table>
    <p class="cread"><a class="cgo" href="{esc(p["url"])}">Read {esc(p["t"])} <span class="arrow" aria-hidden="true">&#8594;</span></a> <span class="cheld">{held} of {len(CASE_SLOTS)} slots carried</span></p>
  </article>"""


def capability_evidence(cap_id):
    """The pieces declared as evidence for one capability, and their totals.
    Which pieces evidence what is a reading and is declared in
    content/capabilities.json; every number here is recomputed from the
    measurements on this build. A piece may evidence more than one capability,
    so these sets are not a partition and their subtotals do not add to the
    corpus."""
    spec = (CAPS.get("capabilities") or {}).get(cap_id) or {}
    items = [CASE_BY_SLUG[x] for x in (spec.get("pieces") or []) if x in CASE_BY_SLUG]
    return {"id": cap_id, "items": items, "n": len(items),
            "gap": (spec.get("gap") or "").strip(),
            "words": sum(q["words"] for q in items),
            "figures": sum(q["figures"] for q in items),
            "tables": sum(q["tables"] for q in items),
            "tools": sum(1 for q in items if q["k"] == "Tool")}


def capability_overlap():
    """The four capability sets read as sets. The page already says in prose
    that a piece can evidence more than one and that the subtotals therefore
    do not add to the corpus line; this is that sentence counted. Every value
    is computed from content/capabilities.json on this build, the remainder
    included: a set diagram that hides what it does not cover would be the
    thing this site exists to argue against."""
    sets = {}
    for cid, _t, _p in CAP_BLOCKS:
        spec = (CAPS.get("capabilities") or {}).get(cid) or {}
        sets[cid] = {s for s in (spec.get("pieces") or []) if s in CASE_BY_SLUG}
    everything = set().union(*sets.values()) if sets else set()
    mult = {}
    for slug in everything:
        mult[slug] = sum(1 for s in sets.values() if slug in s)
    pairs = []
    ids = [c for c, _t, _p in CAP_BLOCKS]
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            shared = sets[ids[a]] & sets[ids[b]]
            if shared:
                pairs.append({"a": ids[a], "b": ids[b], "n": len(shared),
                              "pieces": sorted(shared)})
    return {"sets": sets, "ids": ids,
            "citations": sum(len(s) for s in sets.values()),
            "distinct": len(everything),
            "shared": sum(1 for v in mult.values() if v > 1),
            "most": max(mult.values()) if mult else 0,
            "uncited": len(P) - len(everything),
            "pairs": pairs}


def cap_block(i, cap_id, title, prose):
    """One capability: the owner's own paragraph, then what evidences it. The
    list is folded away, so the page a reader meets is the page that was here
    before and the evidence is one disclosure below it."""
    e = capability_evidence(cap_id)
    lst = ", ".join('<a href="%s">%s</a>' % (esc(q["url"]), esc(q["t"])) for q in e["items"])
    gap = '<p class="capgap">%s</p>' % esc(e["gap"]) if e["gap"] else ""
    return ('    <div class="about-capability"><h3>%s</h3>%s\n'
            '      <details class="tv capdet"><summary>The work behind it, %s</summary>\n'
            '      <p class="caplist">%s</p>%s</details></div>'
            % (esc(title), prose, cn(e["n"], "piece"), lst, gap))


def _res_dates(e):
    f, t = (e.get("from") or "").strip(), (e.get("to") or "").strip()
    if f and t:
        start, end = _res_month(f), _res_month(t)
        if e.get("employer") and start and end and start.year == end.year:
            return f"{start:%B} to {end:%B %Y}"
        return "%s to %s" % (f, t)
    if f:
        return "%s to present" % f
    return t


def _res_line(label, items):
    """One labelled list under an entry: the label, then the names, as one
    line. Nothing at all when the list is empty, so an entry never carries a
    heading with no content under it."""
    items = [str(x).strip() for x in (items or []) if str(x).strip()]
    if not items:
        return ""
    # a semicolon when the entries carry commas of their own: joined by comma,
    # "UWNRG Nanorobotics Group, Business Associate (Winter 2025)" and the
    # entry after it read as four things rather than two
    sep = "; " if any("," in x for x in items) else ", "
    return ('<p class="rsub"><b>%s</b> %s</p>' % (esc(label), esc(sep.join(items))))


def resume_gaps():
    """Which declared sections carry nothing. Printed by the build on every
    run, so an unfilled resume is visible in the log rather than on the page."""
    return [k for k in ("education", "experience", "projects", "skills", "service")
            if not (RESUME_D.get(k) or [])]


def resume_evidence():
    """The four capabilities, largest first by the words behind them, with the
    same totals the about page prints. Nothing new is measured here."""
    rows = []
    for cid, title, _pr in CAP_BLOCKS:
        e = capability_evidence(cid)
        if e["n"]:
            rows.append((title, e))
    rows.sort(key=lambda r: -r[1]["words"])
    return rows


def practice_entry(ref):
    if ref["from"] == "experience":
        index = ref["index"]
        if type(index) is int and index >= 0:
            return RESUME_D["experience"][index]
    elif ref["from"] == "projects":
        entry, = [p for p in RESUME_D["projects"] if p["title"] == ref["title"]]
        return entry
    raise ValueError("unknown resume reference")


def resolve_practice(ref):
    """Resolve the recorded practice line and any separately recorded proof."""
    if ref["from"] == "valuation-output":
        # Dotted paths use list indices, e.g. anchors.0.value_per_share.
        with open(os.path.join(ROOT, "content", "valuation-output.json"), encoding="utf-8") as f:
            value = json.load(f)
        key = ref["key"]
        if not isinstance(key, str) or not key:
            raise ValueError("expected a valuation key")
        parts = key.split(".")
        for part in parts:
            parent = value
            if isinstance(parent, list):
                if not part.isdecimal():
                    raise ValueError("expected a list index")
                value = parent[int(part)]
            else:
                value = parent[part]
        if type(value) not in (int, float):
            raise ValueError("expected a computed number")
        anchor = parent.get("anchor") if isinstance(parent, dict) else None
        # whole numbers take thousands separators, as every count on the site does
        shown = format(value, ",") if type(value) is int else str(value)
        return dict(value=shown, unit=parts[-1].replace("_", " "), when="",
                    role=anchor or "Valuation", employer="", line=parent.get("note", "") if anchor else "")

    entry = practice_entry(ref)
    pr = entry.get("proof") or {}
    year = entry.get("when", "")
    value = pr.get("value") or ""
    return dict(value=value, unit=pr.get("unit", ""),
                when=pr.get("when", year) if pr.get("value") else "",
                role=entry["title"], employer=entry.get("employer", ""), note=entry.get("note", ""),
                line=entry["lines"][ref["line"]] if "line" in ref else pr.get("line") or entry["lines"][0])


def practice_callout(proof, cell="", said=""):
    """One paid-work or project proof. With `said`, the line that names the
    role is printed word for word in place of the role and employer, and the
    figure beside it is drawn for the eye only, as on the home page, so the
    count is heard once."""
    attr = f' data-practice="{esc(cell)}"' if cell else ""
    detail = ", ".join(filter(None, (proof["unit"], proof["when"])))
    label = ", ".join(filter(None, (proof["role"], proof["employer"], proof.get("note"))))
    caption = f'<span>{esc(detail)}</span>' if detail else ""
    line = f'<p>{esc(proof["line"])}</p>' if proof["line"] else ""
    figure = f'<p class="rproof-fig"><b>{esc(proof["value"])}</b>{caption}</p>' if proof["value"] else ""
    if said:
        season = (proof["when"][:1].upper() + proof["when"][1:] + ". ") if proof["when"] else ""
        return (f'<aside class="rproof"{attr} aria-label="Paid experience">'
                f'<p class="rproof-fig" aria-hidden="true"><b>{esc(proof["value"])}</b></p>'
                f'<div class="rproof-what"><p class="rproof-role">{esc(said)}</p>'
                f'<p>{esc(season + proof["line"])}</p></div></aside>')
    return (f'<aside class="rproof"{attr}>{figure}'
            f'<div class="rproof-what"><p class="rproof-role">{esc(label)}</p>{line}</div></aside>')


def proof_callout():
    """Use the same paid-work proof for the resume and each hire brief."""
    for index, entry in enumerate(RESUME_D.get("experience") or []):
        pr = entry.get("proof") or {}
        if pr.get("value") and pr.get("unit"):
            return practice_callout(resolve_practice({"from": "experience", "index": index}),
                                    said=CO_LINE if "Taxwide" in (entry.get("employer") or "") else "")
    return ""


# The link preview. A link to this site pasted into a message, a post or a
# search result is read before anyone clicks it, and it is the only part of
# the site that reader sees. The picture carries two lines, the name and the
# headline, beside the home page's own globe; the description under it
# carries the co-op term and the first paid-work proof. All four come from
# content/pieces.json and content/resume.json and nothing is typed here.
# build/cards.js draws its lines onto og-card.png from the same file, and
# check 48 holds the card's record and every shell page's description to what
# is derived here.
def preview_says():
    """The lines the site card draws, as plain text: the name, the
    availability while a term is open, and the headline the home page opens on."""
    return [x for x in (SHORT, "Accounting and finance co-op, %s" % COOP_TERM if COOP_TERM else "",
                        html.unescape(re.sub(r"<[^>]+>", "", S.get("headline") or "")).strip()) if x]


def preview_hire():
    """The availability and the first paid-work proof the resume declares, as
    one sentence pair for a page's description, or nothing when the site
    records neither."""
    proof = ""
    for entry in (RESUME_D.get("experience") or []):
        pr = entry.get("proof") or {}
        if pr.get("value") and pr.get("unit"):
            role = ", ".join(x for x in ((entry.get("title") or "").strip(), (entry.get("employer") or "").strip()) if x)
            fig = " ".join((pr["value"].strip(), pr["unit"].strip()))
            if (pr.get("when") or "").strip():
                fig += ", " + pr["when"].strip()
            proof = " \u00b7 ".join(x for x in (role, fig) if x)
            break
    return " ".join(x + "." for x in (("Available for co-op, %s" % COOP_TERM) if COOP_TERM else "", proof) if x)


RESUME_PDF = "Alex-Rajcoomar-Resume.pdf"


def resume_download():
    return (f'<a class="resume-download" href="{RESUME_PDF}" download>'
            '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" '
            'stroke-width="1.6" aria-hidden="true"><path d="M9 1v11m-5-5 5 5 5-5M2 12v4h14v-4"/></svg>'
            'Download resume (PDF)</a>')


def resume_links(e):
    """Show the declared Canadian evidence first, and otherwise the four
    longest. Each role promotes its own pieces in declaration order."""
    items = (e["items"] if e["id"] == "canadian" else
             sorted(e["items"], key=lambda p: -p["words"]))

    def links(order, role=None):
        def href(piece):
            if role and piece["slug"] in role["pieces"]:
                return piece["url"] + "?" + urllib.parse.urlencode({"lens": role["id"]})
            return piece["url"]
        return ", ".join('<a href="%s">%s</a>' % (esc(href(p)), esc(p["t"])) for p in order[:4])

    default = links(items)
    variants = []
    for role in LENSES:
        rank = {slug: i for i, slug in enumerate(role["pieces"])}
        variant = links(sorted(items, key=lambda p: rank.get(p["slug"], len(rank))), role)
        if variant != default:
            variants.append(f'<template data-role="{esc(role["id"])}">{variant}</template>')
    return '<span class="resume-links" data-capability="%s">' % esc(e["id"]) + default + "".join(variants) + '</span>'


def resume_pdf_source():
    """Only the shared resume entries go on paper. The register and other
    page furniture cannot invalidate a PDF whose contents did not change."""
    import base64
    font = open(os.path.join(ROOT, "InterVariable-sub.woff2"), "rb").read()
    css = open(os.path.join(ROOT, "site.css"), encoding="utf-8").read()
    style = css.split("/* Resume PDF */", 1)[1].split("/* End resume PDF */", 1)[0]
    sections = "".join(f'<section><h2>{title}</h2>{rows}</section>'
                       for title, rows in zip(("Education", "Experience", "Projects", "Skills", "Service"),
                                              resume_entries()) if rows)
    contact = [phone_link(), f'<a href="mailto:{esc(EMAIL)}">{esc(EMAIL)}</a>',
               f'<a href="{esc(SITE_URL)}">{esc(HOST)}</a>',
               f'<a href="{esc(LINKEDIN)}">{esc(re.sub(r"^https?://(www[.])?", "", LINKEDIN))}</a>' if LINKEDIN else ""]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>{esc(SHORT)} | Resume</title>
<style>@font-face{{font-family:InterVar;font-weight:100 900;src:url(data:font/woff2;base64,{base64.b64encode(font).decode()})}}
{style}</style>
<body class="resume-pdf"><h1>{esc(SHORT)}</h1>
<p>{esc(NAME)}</p>
<p>{" · ".join(x for x in contact if x)}</p>
<p>Available for co-op, {esc(COOP_TERM)}</p>{sections}</body></html>"""


def resume_stamp(source):
    return b"% resume-inputs-sha256 " + hashlib.sha256(source.encode()).hexdigest().encode()


def write_resume_pdf():
    """CI before the site checks. Preserve the original bytes (including
    Chromium's timestamp) across runs with identical print inputs."""
    source = resume_pdf_source()
    path = os.path.join(OUT, RESUME_PDF)
    stamp = resume_stamp(source)
    if os.path.exists(path) and stamp in open(path, "rb").read():
        return
    script = """
    const {chromium} = require(process.env.PW_MODULE || 'playwright');
    (async () => {
      const browser = await chromium.launch({executablePath:process.env.PW_CHROMIUM});
      try {
        const page = await browser.newPage();
        await page.route('**/*', route => route.abort());
        await page.setContent(require('fs').readFileSync(0, 'utf8'));
        await page.evaluate(async () => {
          await document.fonts.ready;
          if (!(await document.fonts.load('10pt InterVar')).length) throw Error('Missing resume font');
        });
        process.stdout.write(await page.pdf({format:'Letter', tagged:true}));
      } finally { await browser.close(); }
    })().catch(error => { console.error(error); process.exitCode = 1; });
    """
    pdf = subprocess.check_output(["node", "-e", script], input=source.encode(), cwd=ROOT)
    # Insert a PDF comment after the trailer, preserving all object offsets
    # and the required final startxref / offset / EOF sequence.
    body, marker, tail = pdf.rpartition(b"startxref")
    if not marker:
        raise ValueError("Chromium produced an incomplete PDF")
    with open(path, "wb") as out:
        out.write(body + stamp + b"\n" + marker + tail)


def check_resume_pdf():
    """Check the actual text as well as provenance. A digest alone cannot
    catch a broken print rule that hides a job or clips a date."""
    path = os.path.join(OUT, RESUME_PDF)
    if not os.path.isfile(path):
        return "missing " + RESUME_PDF
    if resume_stamp(resume_pdf_source()) not in open(path, "rb").read():
        return "stale resume PDF inputs"
    page = open(os.path.join(OUT, "resume.html"), encoding="utf-8").read()
    if re.search(r"\bdays? from this build\b", page):
        return "the resume carries a countdown"
    if resume_download() not in page:
        return "missing PDF download"
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", path, "-"], capture_output=True)
    text = result.stdout.decode()
    if result.returncode or not 1 <= text.count("\f") <= 2:
        return "expected a readable one or two page resume PDF"
    fields = [NAME, EMAIL, HOST, COOP_TERM]
    for entry in RESUME_D.get("experience", []):
        fields.extend([entry["employer"], _res_dates(entry)])
    for entry in RESUME_D.get("education", []):
        fields.extend([entry["credential"], _res_dates(entry)])
    for copy, raw in (("PDF", text), ("page", _readable_text(page))):
        flat = " ".join(raw.split())
        for field in fields:
            if field not in flat:
                return f"{copy} omits {field}"
    return ""


def resume_entries():
    """The same education, work, project, skills and service rows in both formats."""
    ed = "".join(
        '<div class="rrow"><p class="rwhen">%s</p><div class="rwhat"><h3>%s</h3>'
        '<p class="rwhere">%s</p>%s%s%s%s</div></div>'
        % (esc(_res_dates(e)), esc(e.get("credential") or ""), esc(e.get("institution") or ""),
           ('<p class="rnote">%s</p>' % esc(e["note"])) if (e.get("note") or "").strip() else "",
           _res_line("Awards", e.get("awards")),
           "".join(_res_line(c.get("label") or "", c.get("items"))
                   for c in (e.get("coursework") or [])),
           _res_line("Activities", e.get("activities")))
        for e in (RESUME_D.get("education") or []))
    ex = "".join(
        '<div class="rrow"><p class="rwhen">%s</p><div class="rwhat"><h3>%s</h3>'
        '<p class="rwhere">%s</p>%s</div></div>'
        % (esc(_res_dates(e)), esc(e.get("title") or ""),
           ", ".join(x for x in (esc(e.get("employer") or ""), esc(e.get("place") or "")) if x),
           ("<ul class=\"rlines\">%s</ul>" % "".join("<li>%s</li>" % esc(l) for l in (e.get("lines") or [])))
           if (e.get("lines") or []) else "")
        for e in (RESUME_D.get("experience") or []))
    pj = "".join(
        '<div class="rrow"><p class="rwhen">%s</p><div class="rwhat"><h3>%s</h3>%s%s</div></div>'
        % (esc(e.get("when") or ""), esc(e.get("title") or ""),
           ('<p class="rwhere">%s</p>' % esc(e["note"])) if (e.get("note") or "").strip() else "",
           ("<ul class=\"rlines\">%s</ul>" % "".join("<li>%s</li>" % esc(l) for l in (e.get("lines") or [])))
           if (e.get("lines") or []) else "")
        for e in (RESUME_D.get("projects") or []))
    sv = "".join(
        '<div class="rrow"><p class="rwhen">%s</p><div class="rwhat"><p class="rlist">%s</p></div></div>'
        % (esc(g.get("group") or ""), esc(", ".join(g.get("items") or [])))
        for g in (RESUME_D.get("service") or []) if (g.get("items") or []))
    sk = "".join(
        '<div class="rrow"><p class="rwhen">%s</p><div class="rwhat"><p class="rlist">%s</p></div></div>'
        % (esc(g.get("group") or ""), esc(", ".join(g.get("items") or [])))
        for g in (RESUME_D.get("skills") or []) if (g.get("items") or []))
    return ed, ex, pj, sk, sv


def page_resume(summary=None):
    aff = S.get("affiliation") or []
    reg = summary or {}
    ed, ex, pj, sk, sv = resume_entries()
    evid = "".join(
        '<div class="rrow"><p class="rwhen">%s</p><div class="rwhat">'
        '<p class="rlist">%s</p></div></div>'
        % (esc(title),
           resume_links(e)
           + (", and %d more on <a href=\"about.html\">about</a>" % (e["n"] - 4) if e["n"] > 4 else ""))
        for title, e in resume_evidence())
    feats = featured_pieces()
    sel = "".join(
        '<div class="rrow"><p class="rwhen">%s</p><div class="rwhat"><h3><a href="%s">%s</a></h3>'
        '<p class="rwhere">%s</p></div></div>'
        % (esc(p["d"]), esc(p["url"]), esc(p["t"]), esc(p["s"]))
        for p in feats)
    proof = proof_callout()
    def sect(title, body, count=""):
        return ('<section class="band shell rsec">\n'
                '  <div class="sechead"><h2>%s</h2>%s</div>\n%s\n</section>'
                % (esc(title), ('<span class="count">%s</span>' % esc(count)) if count else "", body))

    blocks = []
    if ed:
        blocks.append(sect("Education", ed))
    if ex:
        blocks.append(sect("Experience", ex))
    if pj:
        _np = len(RESUME_D.get("projects") or [])
        blocks.append(sect("Class projects and competitions", pj,
                           "%d %s" % (_np, "entry" if _np == 1 else "entries")))
    blocks.append(sect("Selected work", sel, "%d of %d" % (len(feats), len(P))))
    if sk:
        blocks.append(sect("Tools and methods", sk))
    if sv:
        blocks.append(sect("Volunteering", sv))
    # the index of evidence comes last: a reader hiring wants the work, the
    # tools and the person before a list of which piece backs which claim
    blocks.append(sect("Capability, and what evidences it", evid,
                       "%d %s" % (len(resume_evidence()),
                                  "claim" if len(resume_evidence()) == 1 else "claims")))
    body = f"""<div class="hero tight shell">
  <div class="herowrap">
  <div class="herolead">
  {kick("Resume", "Co-op, " + COOP_TERM if COOP_TERM else "Curriculum vitae")}
  <h1 class="h1">{esc(SHORT)}</h1>
  <p class="rfull">{esc(NAME)}</p>
  <p class="lede">{esc(", ".join(x for x in ("Accounting and Financial Management, Analytics stream", aff[0] if aff else "") if x))}.
  Standing {esc(STANDING)}. Available for co-op, {esc(COOP_TERM)}.</p>
  {resume_download()}
  <p class="rcontact"><a href="mailto:{esc(EMAIL)}">{esc(EMAIL)}</a> <a href="{SITE_URL}">{esc(HOST)}</a>
  {" ".join(x for x in [phone_link()] + profile_links(resume=False) if x)}</p>
{proof}
  </div>
  </div>
</div>
{chr(10).join(blocks)}
<script>
(function () {{
  const rows = Array.from(document.querySelectorAll(".resume-links")).map(row => ({{
    row, tpl: Array.from(row.querySelectorAll("template")),
    def: Array.from(row.childNodes).filter(n => n.nodeName !== "TEMPLATE").map(n => n.cloneNode(true))
  }}));
  function apply(lens) {{
    for (const r of rows) {{
      const match = r.tpl.find(t => t.dataset.role === lens);
      const nodes = match ? Array.from(match.content.cloneNode(true).childNodes) : r.def.map(n => n.cloneNode(true));
      r.row.replaceChildren(...nodes, ...r.tpl);
    }}
  }}
  let lens = null;
  try {{
    lens = new URLSearchParams(location.search).get("lens") || sessionStorage.getItem("lens");
    var roles = {{}};
    try {{ roles = JSON.parse((document.getElementById("ctx-roles") || {{}}).textContent || "{{}}"); }} catch (e2) {{}}
    if (lens && lens !== "all" && !Object.prototype.hasOwnProperty.call(roles, lens) && !document.querySelector('input[name="lens"][value="' + lens.replace(/"/g, "") + '"]')) lens = "all";
  }} catch (e) {{}}
  if (lens && lens !== "all") apply(lens);
  document.addEventListener("lenschange", e => apply(e.detail));
}})();
</script>
"""
    return head(f"Resume · {SHORT}",
                f"Resume of {NAME}: Accounting and Financial Management, Analytics stream at Waterloo, with the "
                f"portfolio evidence counted by the build rather than claimed.",
                "resume.html", cls="quiet quiet-resume") + body + foot()


# What each kind of fill is called where a reader meets it, and the mark that
# says so without spending colour on the meaning. The shapes differ from one
# another, so the grid reads the same to anyone.
SLOT_KINDS = (("sec", "section", "sk-sec"),
              ("doc", "linked document", "sk-doc"),
              ("rec", "record", "sk-rec"),
              ("gap", "not carried", "sk-gap"))
SLOT_KIND_LABEL = {k: lab for k, lab, _c in SLOT_KINDS}
SLOT_KIND_CLASS = {k: c for k, _l, c in SLOT_KINDS}


def slot_grid(feats):
    """The shape as a field: one column per featured piece, one row per slot,
    one cell per slot. The eight that are not carried are left open, because
    the gaps are what the grid is for. It is a table rather than a drawing, so
    the figure and its restatement are the same object and a screen reader
    walks it by piece and by slot."""
    cov = case_coverage()
    rows = {p["slug"]: {r["key"]: (r["kind"] or "gap") for r in case_rows(p["slug"])}
            for p in feats}
    # one list for the column heads and the key printed under the matrix, so
    # the number a reader sees over a column and the name the key gives it
    # cannot disagree; check 44 reads both back off the page
    names = [(i, p["t"]) for i, p in enumerate(feats, 1)]
    heads = "".join(
        f'<th scope="col"><abbr title="{esc(t)}">{i:02d}</abbr></th>'
        for i, t in names)
    name_key = "".join(
        f'<li><span class="num tnum">{i:02d}</span> {esc(t)}</li>' for i, t in names)
    body = []
    for key, label, _meaning in CASE_SLOTS:
        cells = []
        for p in feats:
            kind = rows.get(p["slug"], {}).get(key, "gap")
            cells.append(
                f'<td class="{SLOT_KIND_CLASS[kind]}">'
                f'<span class="sk" aria-hidden="true"></span>'
                f'<span class="sr">{esc(p["t"])}, {esc(label)}: {SLOT_KIND_LABEL[kind]}</span></td>')
        body.append(f'<tr><th scope="row">{esc(label)}</th>{"".join(cells)}</tr>')
    key_items = "".join(
        f'<li class="{c}"><span class="sk" aria-hidden="true"></span>{esc(lab)}'
        f' <b>{cov[k]}</b></li>' for k, lab, c in SLOT_KINDS)
    return f"""  <aside class="slotwrap" aria-labelledby="slots-h">
    <h2 id="slots-h" class="slots-h">The shape, filled</h2>
    <p class="slotcount">{len(feats)} files, {len(CASE_SLOTS)} tests</p>
    <div class="slotscroll">
    <table class="slots">
      <caption class="sr">{len(feats)} featured pieces by eight slots: {cov["slots"]} slots,
      {cov["sec"]} answered by a section, {cov["doc"]} by a linked document,
      {cov["rec"]} by a record, {cov["gap"]} not carried.</caption>
      <thead><tr><td></td>{heads}</tr></thead>
      <tbody>
{chr(10).join("        " + r for r in body)}
      </tbody>
    </table>
    </div>
    <ol class="slotnames" aria-label="The files, by column">{name_key}</ol>
    <ul class="slotkey">{key_items}</ul>
  </aside>"""


def review_cards(key):
    """One side of the review map, resolved against the pieces. The record
    supplies the reading, which is the archetype, the domain, the proof
    callout and the note; everything else on the card comes back from the
    piece's own entry. A slug the file names but the corpus does not list
    resolves to nothing and is dropped here, so the page cannot print a card
    with no document behind it; check 38 refuses the build that did it."""
    out = []
    for i, d in enumerate(REVIEW.get(key) or (), 1):
        p = CASE_BY_SLUG.get(d.get("slug"))
        if p and p.get("featured"):
            out.append((i, d, p))
    return out


def review_seq(n, first=1):
    """A card's place in its console. A position, not a quantity: it is
    written in the same wrapper the statement's row numbers use, and is cut
    out of the typed-numeral scan with them."""
    return '<span class="num tnum">%02d</span>' % (n + first - 1)


def piece_card(i, d, p, side, first=1):
    """One piece: its place and what kind of work it is, its title, the note
    and the way in on the left; on the right what it found, in a sentence,
    and the drawing that shows it, made by build/selected_plates.py from the
    piece's own record. The line that says what the piece is stands in the
    list at the head of the page and is not said again here."""
    # A card whose action opened the front door asked a reader to scroll twenty
    # thousand pixels for the thing the card had just promised. The route is a
    # section the piece's own invariance record holds, declared beside the
    # reading it belongs to; without one the card falls back to the document.
    route, label = p["url"], d.get("route_label") or "Read %s" % p["t"]
    if d.get("route") and d["route"] in case_headings(p["url"]):
        route = "%s#%s" % (p["url"], d["route"])
    note = (d.get("note") or "").strip()
    drawn = selected_plates.plate(p["slug"], claim_runs() if p["slug"] == "crucible-cockpit" else None)
    return f"""      <article class="sp" data-side="{side}" data-piece="{esc(p["slug"])}">
        <div class="sp-l">
          <p class="sp-k"><b>{review_seq(i, first)}</b> {esc(d["archetype"])}</p>
          <h3 class="sp-t priority-title"><a href="{esc(p["url"])}">{esc(p["t"])}</a></h3>
          {f'<p class="sp-n">{esc(note)}</p>' if note else ""}
          <p class="sp-go"><a href="{esc(route)}">{esc(label)} {icon("go")}</a></p>
        </div>
        <figure class="pl" data-plate="{esc(p["slug"])}">
          <figcaption class="pl-f">{esc(d["callout"])}</figcaption>
          {drawn}
        </figure>
      </article>"""


def handoff():
    """What a reader who has read enough does next. Nothing here is typed: the
    standing and the co-op term are the owner's fields in content/pieces.json,
    the address is the one address the site holds, and the resume is a page
    this build wrote. A field the owner has not filled renders nothing."""
    c = (REVIEW.get("consoles") or {}).get("handoff") or {}
    who = ", ".join(x for x in (STANDING and "Standing %s" % STANDING,
                                "AFM Analytics at Waterloo") if x)
    term = ("Available for co-op %s" % COOP_TERM) if COOP_TERM else ""
    note = (c.get("note") or "").strip()
    acts = []
    if os.path.exists(os.path.join(OUT, "resume.html")):
        acts.append('<a class="handoff-go" href="resume.html">%s <span aria-hidden="true">&#8599;</span></a>'
                    % esc(c.get("resume") or "Read the resume"))
    if EMAIL:
        acts.append('<a class="handoff-go" href="mailto:%s">%s <span aria-hidden="true">&#8599;</span></a>'
                    % (esc(EMAIL), esc(c.get("email") or "Email")))
    if not acts:
        return ""
    return f"""  <aside class="review-handoff">
    <div>
      <p class="handoff-line"><b>{esc(term)}.</b>{" " + esc(note) if note else ""}</p>
      <p class="handoff-who">{esc(who)}</p>
    </div>
    <p class="handoff-acts">{"".join(acts)}</p>
  </aside>"""


# The brief's two actions. The labels are the words a hiring reader is
# looking for and carry no figure.
HIRE_ACTS = ("Read the resume", "Email Alex")
BRIEF_NAME = "About Alex"
# The one fact a hiring reader needs before the seven pieces, in the exact
# words the whole site uses for it. Check 44 holds every brief to it.
CO_LINE = "Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files."


def hire_brief():
    """Two lines under the heading of selected.html: the co-op Alex has done,
    then the co-op term from content/pieces.json and the two ways onward. It repeats nothing else that
    Home and the resume already say, so the work comes next. One line is
    written per lens, the Everything line first and the only one not hidden,
    so with scripts off a reader gets that one; with scripts, site.js shows
    the one whose lens the address names. A role's line also names the first
    piece that lens lists. A field that is empty renders nothing."""
    acts = []
    if os.path.exists(os.path.join(OUT, "resume.html")):
        acts.append('<a class="hb-go" href="resume.html">%s <span aria-hidden="true">&#8599;</span></a>'
                    % esc(HIRE_ACTS[0]))
    if EMAIL:
        acts.append('<a class="hb-go" href="mailto:%s">%s <span aria-hidden="true">&#8599;</span></a>'
                    % (esc(EMAIL), esc(HIRE_ACTS[1])))
    avail = ('<p class="hb-avail"><b>Available for co-op</b> %s</p>' % esc(COOP_TERM)) if COOP_TERM else ""
    briefs = [("all", None, None)]
    for r in LENSES:
        ps = lens_pieces(r)
        briefs.append((r["id"], ps[0] if ps else None, r))
    out = []
    for rid, first, lens in briefs:
        hidden = "" if rid == "all" else " hidden"
        out.append(
            f'  <section class="hirebrief" data-lens="{esc(rid)}" aria-label="{esc(BRIEF_NAME)}"{hidden}>\n'
            + f'    <p class="hb-co">{esc(CO_LINE)}</p>\n'
            + (f'    {avail}\n' if avail else "")
            + ('    <p class="hb-first"><b>Open first</b> <a href="%s">%s</a></p>\n'
               % (esc(evidence_href(lens, first)), esc(first["t"])) if first else "")
            + (f'    <p class="hb-acts">{"".join(acts)}</p>\n' if acts else "")
            + '  </section>')
    return "\n".join(out)


def lens_review_order():
    """The optional order a lens gives the review cards: content/pieces.json
    lenses.roles[].review_order, empty by default. Only slugs the review map
    places are kept, and only roles that name one; check 44 reports a slug
    the map does not place. Empty everywhere, it renders nothing."""
    placed = {p["slug"] for side in ("primary", "supporting") for _i, _d, p in review_cards(side)}
    out = {}
    for r in LENSES:
        seen, order = set(), []
        for s in (r.get("review_order") or []):
            if s in placed and s not in seen:
                seen.add(s)
                order.append(s)
        if order:
            out[r["id"]] = order
    return out


def review_order_data():
    order = lens_review_order()
    if not order:
        return ""
    return ('<script type="application/json" id="review-order">%s</script>'
            % json.dumps(order, separators=(",", ":"), ensure_ascii=False, sort_keys=True))


def review_console():
    """The seven pieces, one after another, each with the drawing of what it
    found. content/review.json still says which three lead and which four
    follow; the page keeps that order and does not argue it."""
    c = (REVIEW.get("consoles") or {}).get("primary") or {}
    lead, rest = review_cards("primary"), review_cards("supporting")
    cards = [piece_card(i, d, p, "primary") for i, d, p in lead]
    cards += [piece_card(i, d, p, "supporting", len(lead) + 1) for i, d, p in rest]
    return f"""  <section class="review-console" aria-labelledby="primary-review-title">
    <header class="review-console-head">
      <h2 class="review-title" id="primary-review-title">{esc(c.get("title") or "")}</h2>
      <p class="review-intent">{esc(c.get("intent") or "")}</p>
    </header>
    <div class="primary-grid">
{chr(10).join(cards)}
    </div>
  </section>"""


def work_by_role(page):
    """The role choice on Work and Selected: the roles as a row of links to
    this page with ?lens=, under the words the footer and the home page use
    for them. A press is handed to the role strip site.js already runs, so
    the stored role, the address and the marks are decided in one place; the
    two pages hide that strip and say its sentence here instead. On Work the
    chosen role also lists its own pieces, in its own order. Hidden with
    scripts off, as the strip is."""
    if not LENSES:
        return ""
    tabs = "".join(f'<a data-ctx="{esc(r["id"])}" href="{page}?lens={esc(r["id"])}">{esc(r["label"])}</a>'
                   for r in LENSES)
    panels = []
    for r in LENSES:
        ps = lens_pieces(r)
        if not ps:
            continue
        rows = ""
        if page == "library.html":
            rows = "\n".join(
                '        <li><a href="%s"><span class="rp-t">%s</span> <span class="rp-s">%s</span>%s'
                '<span class="rp-i" aria-hidden="true">&#8594;</span></a></li>'
                % (esc(evidence_href(r, p)), esc(p["t"]), esc(p["s"]),
                   ' <span class="rp-first">Open first</span>' if k == 0 else "")
                for k, p in enumerate(ps))
            rows = f'\n      <ol class="rp-list">\n{rows}\n      </ol>'
        panels.append(
            f'    <div class="rp-panel" data-role="{esc(r["id"])}" hidden>\n'
            f'      <p class="rp-note"><span>{esc(CTX_FOCUS[page].format(n=len(ps), total=len(P)))}</span> '
            f'<span class="rp-nav"><a href="index.html">&#8592; Home</a> <a href="atlas.html">Atlas &#8594;</a> '
            f'<a data-ctx="all" href="{page}">Clear role</a></span></p>{rows}\n'
            f'    </div>')
    script = """  <script>
  (function () {
    var box = document.querySelector(".rp");
    if (!box) return;
    function now() { return document.documentElement.getAttribute("data-lens") || "all"; }
    function sync() {
      var v = now(), known = false;
      box.querySelectorAll(".rp-tabs a").forEach(function (a) {
        if (a.getAttribute("data-ctx") === v) { known = true; a.setAttribute("aria-current", "true"); }
        else a.removeAttribute("aria-current");
      });
      box.querySelectorAll(".rp-panel").forEach(function (p) { p.hidden = p.getAttribute("data-role") !== v; });
      /* the role's own pieces first, in the order they were written, then
         the rest; no role, and the list is as written */
      var list = document.querySelector(".sel-index");
      if (!list) return;
      rows = rows || [].slice.call(list.children);
      var mine = [], rest = [];
      rows.forEach(function (li) {
        var has = (" " + li.getAttribute("data-roles") + " ").indexOf(" " + v + " ") > -1;
        li.classList.toggle("rp-on", known && has);
        li.classList.toggle("rp-off", known && !has);
        (known && has ? mine : rest).push(li);
      });
      mine.concat(rest).forEach(function (li) { list.appendChild(li); });
    }
    var rows = null;
    box.addEventListener("click", function (e) {
      var a = e.target.closest("a[data-ctx]");
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      var pick = a.getAttribute("data-ctx"), was = now();
      var sw = document.querySelector('#ctx [data-ctx="' + pick + '"]');
      if (!sw) return;
      e.preventDefault();
      sw.click();
      sync();
      /* Clear takes its own link away, so focus goes back to the role */
      var back = pick === "all" && box.querySelector('.rp-tabs a[data-ctx="' + was + '"]');
      if (back) back.focus();
    });
    document.addEventListener("lenschange", sync);
    document.addEventListener("DOMContentLoaded", sync);
    addEventListener("pageshow", function () { setTimeout(sync, 0); });
  })();
  </script>"""
    return ('  <section class="rp jsonly" aria-labelledby="rp-k">\n'
            '    <div class="rp-bar"><h2 class="rp-k" id="rp-k">Work by role</h2>\n'
            f'      <div class="rp-tabs" role="group" aria-labelledby="rp-k">{tabs}</div></div>\n'
            + "\n".join(panels) + "\n  </section>\n" + script)


def page_selected():
    """The pieces recorded as featured. The first screen is the set as plain
    ruled rows, one a file: the roles that list it, its title, its own
    subtitle and the way in, numbered as the cards under it are. The hire
    brief follows, then the two review sets, then the same eight slots as a
    field and, under the disclosure, the complete reading. Every slot that is
    filled still points at something that already exists: a heading the piece
    carries, a document the corpus records a link to, or a value this build
    computed. Nothing here is a new sentence about the work except the
    archetypes and callouts declared in content/review.json, and every numeral
    in one of those is held to the piece it describes."""
    primary = review_cards("primary")
    placed = [(review_seq(i), d, p) for i, d, p in primary]
    placed += [(review_seq(i, len(primary) + 1), d, p) for i, d, p in review_cards("supporting")]
    # one order on the whole page: the order of the list a reader meets first
    feats = [p for _n, _d, p in placed] or featured_pieces()
    cov = case_coverage()
    entries = "\n".join(case_entry(i, p) for i, p in enumerate(feats, 1))
    audit = (REVIEW.get("consoles") or {}).get("audit") or {}
    slots = ", ".join(label for _k, label, _m in CASE_SLOTS)
    order = review_order_data()
    index = []
    for seq, d, p in placed:
        roles = [r for r in LENSES if p["slug"] in r.get("pieces", [])]
        index.append(
            '    <li data-roles="%s"><a href="%s">%s <span class="sx-r">%s</span> <span class="sx-t">%s</span> '
            '<span class="sx-s">%s</span><span class="sx-i" aria-hidden="true">&#8594;</span></a></li>'
            % (esc(" ".join(r["id"] for r in roles)), esc(p["url"]), seq,
               esc(", ".join(r["label"] for r in roles)), esc(p["t"]), esc(d.get("plain") or p["s"])))
    index = "\n".join(index)
    body = f"""<div class="hero tight shell sel-hero">
  {kick("Selected work", "%d of %d pieces" % (len(feats), len(P)))}
  <h1 class="h1">{("No One Two Three Four Five Six Seven Eight Nine Ten".split() + [str(len(feats))])[min(len(feats), 11)]} pieces to read first.</h1>
  <div class="hirebriefs">
{hire_brief()}
  </div>
</div>
<div class="shell">
{work_by_role("selected.html")}
  <ol class="sel-index" aria-label="Selected work">
{index}
  </ol>
</div>
<section class="shell stack-end">
{order + chr(10) if order else ""}{review_console()}
{handoff()}
  <details class="full-audit">
    <summary>
      <span class="audit-label"><b>{esc(audit.get("label") or "The same questions")}, asked of all {len(feats)} pieces</b><br>{esc(slots)}</span>
      <span class="audit-open">{esc(audit.get("open") or "See the answers")} <span aria-hidden="true">+</span></span>
    </summary>
    <div class="full-audit-inner">
  <div class="sel-shape">
  <p class="lede">The {len(feats)} pieces recorded as featured, each put through one shape: question, context, approach, evidence, build, finding, limitation, artifact.
  A slot is filled only by something already on the site, and {cov["gap"]} of {cov["slots"]} are not filled at all.
  The whole corpus is on <a href="library.html">Work</a>.</p>
{slot_grid(feats)}
  </div>
  <p class="caselead">{cov["slots"]} slots over {cov["pieces"]} pieces: {cov["sec"]} answered by a section,
  {cov["doc"]} by a linked document, {cov["rec"]} by a record, {cov["gap"]} not carried.
  <a href="#casenotes">How a slot is filled &#8595;</a></p>
{entries}
  <div class="casenote" id="casenotes">
    <h2>Notes on the reading</h2>
    <p><b>How to read a row.</b> A slot marked <i>section</i> quotes a heading the piece itself carries and opens
    the piece at it. A slot marked <i>linked document</i> names another piece the corpus records a link to.
    The rest print a value this build already holds: the line the piece declares it was built from, or
    the artifact itself. A slot nothing answers says <i>not carried</i>, and is counted.</p>
    <p><b>What is measured and what is not.</b> The counts, the links and the figure on each entry are measured.
    Which heading answers which slot is a reading, and which pieces come
    first on this page is a second reading. The build checks
    that every anchor exists, that every heading is quoted as the invariance record holds it, that every
    named document is a recorded link, and that the pieces drawn above are exactly the featured
    pieces with nothing counted twice; it does not check that either reading is the right one. Disagree with a
    placement and the <a href="mailto:{esc(EMAIL)}">email address</a> is the place to say so.</p>
  </div>
    </div>
  </details>
</section>
"""
    return head(f"Selected work · {SHORT}",
                f"{preview_hire()} {len(feats)} featured pieces by Alex Rajcoomar read against one shape: question, "
                f"context, approach, evidence, build, finding, limitation, artifact, every slot pointing at the "
                f"piece's own record.".strip(),
                "selected.html", cls="selected-review") + body + foot()


def shelf_row(k, p, extra="", fp=False, top=0, to=()):
    """A full statement row for a shelf or the library: the title, the
    owner's one-line subtitle, the declared rule from the demo field verbatim
    or the computed absence, the three figures, and whatever the shelf lifts
    beside the piece. The data attributes are the library's filter and sort
    contract in site.js, and on Work the pieces this one links to."""
    tags = "".join(f'<span class="tag">{esc(t)}</span>' for t in p["tags"])
    hay = " ".join([p["t"], p["s"], p["blurb"], " ".join(p["tags"]), p["k"], p["c"],
                    SURF_LABEL[p["surface"]]]).lower()
    rule = (f'<p class="rule">{esc(p["demo"])}</p>' if p.get("demo")
            else "")
    mins = f'<span class="s-min">{piece_mins(p)} min</span>' if piece_mins(p) else ""
    fig = f'<div class="sr-f" data-fp="{p["slug"]}">{piece_fingerprint(p)}</div>' if fp else ""
    # the line under the row: the piece's measured words against the longest
    # on the same page, for site.css to draw
    long_ = f' style="--wl:{max(p["words"] / top, .0005):.4f}"' if top else ""
    return f"""      <li data-kind="{p['k'].lower()}" data-course="{esc(p['c'])}" data-surface="{p['surface']}" data-search="{esc(hay)}" data-words="{p['words']}" data-figs="{p['figures']}" data-tabs="{p['tables']}" data-title="{esc(p['t'].lower())}"{weave.row_attr(to)}{long_}>
        <div class="srow">
          <div class="sr-t">
            <span class="num tnum">{k:02d}</span>
            <h3><a href="{p['url']}">{esc(p['t'])}</a></h3>
            <p class="s">{esc(p['s'])}</p>
            {rule}
            <p class="meta dossier" data-dossier="{esc(p['slug'])}">{kind_chip(p)}{surf(p, dossier=True)}{mins}<span class="metadate">{esc(p['d'])}</span>{tags}{cites_span(p)}</p>
            {extra}
          </div>
          <div class="sr-n"><span class="tnum">{md(p['words'], 'words', p['slug'])}</span><span class="tnum">{md(p['figures'], 'figures', p['slug'], str(p['figures']))}</span><span class="tnum">{md(p['tables'], 'tables', p['slug'], str(p['tables']))}</span></div>
          {fig}
        </div>
      </li>"""

# The four columns of the statement and the glyph that says what each one is.
# The piece is the source, the words are the observation, the figures are the
# transformations the argument declares, and the tables are where it was put
# under load. The glyphs are the package's own, drawn at the size their
# authored stroke still holds an edge.
STMT_COLS = (("Piece", "source"), ("Words", "evidence"),
             ("Figures", "method"), ("Tables", "tested"))


def _col(label, glyph):
    return ('<span class="stcol">%s<span class="stlab">%s</span></span>'
            % (marks_mod.glyph_svg(glyph, "head"), label))


def shelf_list_head(fp=False):
    cells = "".join(f"<span>{_col(l, g)}</span>" for l, g in STMT_COLS[1:])
    # the small drawing at the end of each row needs no heading, and one called
    # "Figure" beside a column of figures counted was read as that count again
    tail = '<div class="sr-f"></div>' if fp else ""
    return ('      <li class="sr-head" aria-hidden="true"><div class="srow"><div class="sr-t">'
            + _col(*STMT_COLS[0]) + '</div>'
            f'<div class="sr-n">{cells}</div>{tail}</div></li>')

def shelf_subtotal(label, items, href=None, fp=False):
    w = sum(p["words"] for p in items); f = sum(p["figures"] for p in items); t = sum(p["tables"] for p in items)
    lab = f'<a href="{href}">{esc(label)}</a>' if href else esc(label)
    # the verified glyph on the subtotal: two scales at different pitch, and
    # the reading is where they coincide. These three figures have to coincide
    # with the corpus line, and check 12 fails the build when they do not.
    tail = (f'<div class="sr-f">{marks_mod.glyph_svg("verified", "head")}</div>') if fp else ""
    return (f'      <li class="sr-sub"><div class="srow"><div class="sr-t">{lab}</div>'
            f'<div class="sr-n"><span class="tnum">{n(w)}</span><span class="tnum">{f}</span>'
            f'<span class="tnum">{t}</span></div>{tail}</div></li>')

# figures lifted out of pieces, shown beside the piece they belong to
# Which of the six verification glyphs each lifted figure carries. The
# boundary drawing states a rule and applies it, so it is a method; the
# vintage drawing carries two measured valuations side by side without
# reconciling them, so it is evidence.
LIFT_GLYPH = {"whose-losses-count": "method", "the-trillion-dollar-vintage": "evidence"}
LIFTS = {
    "whose-losses-count": ("fs-wlc", "Blue is inside the number, red is outside",
        "Seven literatures making the same boundary decision, drawn on one vertical rule. Whatever falls to the right of it is real and appears on no ledger. Open outlines are results not distinguishable from zero, drawn at full size rather than shrunk away."),
    "not-significant": ("fs-ns1", "Solid reaches a ledger, open does not",
        "Deceive an investor and the market takes 7.53 times what the law does. Injure a stranger who does not trade with you and the share price moves 0.24 per cent, which is not significant. The essay is built on that gap."),
    "the-trillion-dollar-vintage": ("fs-tv1", "The fork is never closed",
        "Two ways of pricing the same vintage, 2.3 times apart, carried side by side to the end rather than averaged. The refused marker between them is the point: no instrument measured that value, so nothing is drawn there."),
    "predictive-history": ("fs-ph1", "An interval that overlaps is not a difference",
        "The obvious reading is that writing a verdict rubric lifted agreement from 53 per cent to 96. It did not. Only the second and third rows hold the record constant, and between those two the rubric is worth four points with the intervals overlapping. The other forty-three points are the record and the number of raters, which is a different claim entirely."),
}

def identity_block():
    aff = S.get("affiliation") or []
    uni = esc(aff[0]) if aff else ""
    school = esc(aff[1]) if len(aff) > 1 else ""
    st = f'<b>{esc(STANDING)}</b>, ' if STANDING else ""
    standing = (f'<p class="standing">{st}<span class="ph">Accounting and Financial Management (Analytics)'
                + (f', {uni}' if uni else '') + '</span><span class="dt">Accounting and Financial Management, Analytics stream'
                + (f'<br>{school}, {uni}' if (school or uni) else '') + '</span></p>')
    facts = []
    if COOP_TERM:
        facts.append(f'<p class="term">Co-op term: {esc(COOP_TERM)}</p>')
    if GRAD_YEAR:
        facts.append(f'<p class="term">Graduating {esc(GRAD_YEAR)}</p>')
    links = profile_links("") + [f'<a href="mailto:{esc(EMAIL)}">{esc(EMAIL)}</a>']
    return (f'<h1 class="name">{esc(SHORT)}</h1>\n    {standing}\n    '
            + "\n    ".join(facts) + (chr(10) + "    " if facts else "")
            + f'<p class="links">{"".join(links)}</p>\n'
            f'    <p class="thesis">{S["headline"]}</p>\n'
            f'    <p class="method">Every figure below is counted from the published files by the build, never typed. '
            f'The notes define each column and state every exception.</p>\n'
            # The same four totals the statement's last row carries, printed
            # where a reader on a phone reaches them: the table's own total
            # is a screen and a half down once every row keeps its
            # description, and this is the one line a thirty-second reader
            # gets. Same variables as the total row, so the two cannot drift.
            f'    <p class="tot"><b>{len(P)} pieces</b> &middot; {n(TOTAL_WORDS)} words '
            f'&middot; {TOTAL_FIGS} figures &middot; {TOTAL_TBLS} tables</p>')

def google_font_families():
    """Which family each of the pieces that load Google Fonts asks for, read
    from the link in the piece itself."""
    fams = {}
    for p in P:
        try:
            t = open(os.path.join(OUT, p["url"]), encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if "fonts.googleapis" not in t:
            continue
        found = []
        for href in re.findall(r'href="([^"]*fonts\.googleapis[^"]*)"', t):
            for fam in re.findall(r"family=([^&:\"]+)", html.unescape(href)):
                found.append(fam.replace("+", " ").strip())
        fams[p["slug"]] = sorted(set(found)) or ["a family the link does not name"]
    return fams

SURF_LABEL = {"independent":"Independent","course":"Coursework","personal":"Personal"}

def surf(p, dossier=False):
    cls = " dossier-origin" if dossier else ""
    return f'<span class="surf surf-{p["surface"]}{cls}">{SURF_LABEL[p["surface"]]}</span>'

def piece_mins(p):
    """The derived reading time, or None. A Tool carries none whatever its
    length: sig() has always printed "Interactive ... runs in the browser"
    for one, because a drill has no length, only a session. The word
    threshold is the colophon's."""
    return None if p["k"] == "Tool" else p["mins"]

def sig(p, with_surface=True):
    """The signature line: length, apparatus, density. Defined in the colophon."""
    bits = []
    if p["k"] == "Tool":
        bits.append('<span class="s-min">Interactive</span>')
        bits.append("installs to a phone" if p["pwa"] else "runs in the browser")
    else:
        # A page under DOC_MIN words carries no reading time: the colophon says
        # so, and printing the missing value was putting "None min" on fourteen
        # cards across the site.
        if p["mins"]:
            bits.append(f'<span class="s-min">{p["mins"]} min</span>')
        ap = []
        if p["figures"]: ap.append(f'{p["figures"]} figure' + ("s" if p["figures"] != 1 else ""))
        if p["tables"]:  ap.append(f'{p["tables"]} table' + ("s" if p["tables"] != 1 else ""))
        bits.append(", ".join(ap) if ap else "no figures")
        if p["density"]:
            bits.append(f'<span class="dens dens-{p["density"]}">{p["density"]}</span>')
    # The Atlas joins a metadata line with a middot and the .tag list on
    # this page already did too. The slash was the only third separator
    # on the site, so it goes.
    line = '<i aria-hidden="true">&middot;</i>'.join(f'<span>{b}</span>' for b in bits)
    return f'<p class="sig">{line}{surf(p) if with_surface else ""}</p>'

def kind_chip(p):
    return f'<span class="kind kind-{p["k"].lower()}">{p["k"]}</span>'

def row(n, p):
    tags = "".join(f'<span class="tag">{esc(t)}</span>' for t in p["tags"])
    hay = " ".join([p["t"], p["s"], p["blurb"], " ".join(p["tags"]), p["k"], p["c"],
                    SURF_LABEL[p["surface"]]]).lower()
    # words, figures and title travel with the row so the library can be
    # reordered client-side without a second copy of the manifest
    return f"""      <li data-kind="{p['k'].lower()}" data-course="{esc(p['c'])}" data-surface="{p['surface']}" data-search="{esc(hay)}" data-words="{p['words']}" data-figs="{p['figures']}" data-tabs="{p['tables']}" data-title="{esc(p['t'].lower())}">
        <a class="row" href="{p['url']}">
          <span class="num tnum">{n:02d}</span>
          <span>
            <span class="title">{esc(p['t'])} <span class="sub">{esc(p['s'])}</span></span>
            <p class="blurb">{esc(p['blurb'])}</p>
            <span class="meta">{kind_chip(p)}{tags}</span>
            {sig(p)}
          </span>
          <span class="side"><span>{esc(p['d'])}</span><span class="arrow" aria-hidden="true">&#8594;</span></span>
        </a>
      </li>"""

def feature(p, delay=0, h=3):
    # The whole card stays clickable through the stretched title link, but the
    # link itself is the title, so a screen reader's link list announces a
    # name rather than the card's entire text: the old whole-card anchor made
    # the ~90-word blurb part of every link's accessible name.
    # The heading level is a parameter because the same card sits under an h2
    # band head on most pages and under an h3 course head on coursework.html,
    # where an h3 card would read as the course's sibling rather than its
    # member.
    return f"""      <article class="feature" style="transition-delay:{delay}ms">
        <span class="kindrow">{kind_chip(p)}{surf(p)}</span>
        <h{h}><a class="cardlink" href="{p['url']}">{esc(p['t'])}</a></h{h}>
        <p>{esc(p['blurb'])}</p>
        {sig(p, with_surface=False)}
        <span class="go">Open <span class="arrow" aria-hidden="true">&#8594;</span></span>
      </article>"""


def feature_compact(p, delay=0):
    # The home page is the skim surface, so its cards carry the standfirst
    # rather than the full blurb; the blurbs stay on the section pages and in
    # the library, one click away, where the reader has chosen depth.
    return f"""      <article class="feature feature-c" style="transition-delay:{delay}ms">
        <span class="kindrow">{kind_chip(p)}{surf(p)}</span>
        <h3><a class="cardlink" href="{p['url']}">{esc(p['t'])}</a></h3>
        <p>{esc(p['s'])}</p>
        {sig(p, with_surface=False)}
        <span class="go">Open <span class="arrow" aria-hidden="true">&#8594;</span></span>
      </article>"""


def _smallest_label(d):
    """The smallest type in a figure, in the figure's own coordinates. Read from
    whatever the figure declares; a figure that declares nothing inherits the
    browser default, which is what the specimens do."""
    txt = d.get("svg", "") + d.get("css", "")
    sizes = [float(x) for x in re.findall(r'font-size:\s*([\d.]+)px', txt)]
    sizes += [float(x) for x in re.findall(r'font-size="([\d.]+)"', txt)]
    sizes += [float(x) for x in re.findall(r'font-size:\s*([\d.]+)(?![\d.px])', txt)]
    return min(sizes) if sizes else 16.0


def strip_dims(fid):
    """The two widths strip_svg() writes on a lifted figure, in CSS pixels:
    the artboard it was drawn on (its ceiling) and the floor at which its
    smallest label still lands at 10.5px. Read here once so the layout can
    ask how wide a figure insists on being without re-deriving it."""
    d = STRIP[fid]
    w = d["vb"][2]
    art = w * 1.10
    return art, min(art, art * (10.5 / _smallest_label(d)))


def _shell_px():
    """The outer width the stylesheet declares (--shell, in rem), in CSS pixels
    at the default root size, so a figure can be measured against the column
    it will actually be laid out in rather than against a typed width."""
    css = re.sub(r"/\*.*?\*/", "", open(os.path.join(OUT, "site.css"), encoding="utf-8").read(), flags=re.S)
    m = re.search(r"(?m)^:root\{[^{}]*?--shell:\s*([\d.]+)rem", css)
    return float(m.group(1)) * 16 if m else None


# Every page fits a viewport this narrow with no horizontal scroll (acceptance
# criterion 8). A lifted figure whose floor is wider than that scrolls inside
# its frame on a phone, and only such a frame is made a focusable region.
NARROWEST_VIEWPORT = 320


def strip_svg(fid):
    """Keep the artboard the figure was drawn on, widen it a little so any text
    that spills past the edge still lands inside the box, and cap the display
    width at that artboard so the type never inflates."""
    d = STRIP[fid]
    svg = d["svg"]
    x, y, w, h = d["vb"]
    px, py = w * 0.05, h * 0.05
    svg = re.sub(r'viewBox="[^"]*"',
                 f'viewBox="{x - px:.0f} {y - py:.0f} {w + px * 2:.0f} {h + py * 2:.0f}"',
                 svg, count=1)
    svg = re.sub(r'\s(width|height)="[\d.]+"', "", svg, count=2)
    # Floor as well as ceiling. Capped alone, the figure still shrank to fit a
    # phone and its labels went with it: 10.5 units of type at 0.59 scale is
    # 6.2px on screen. The floor is the smallest width at which the smallest
    # label in this particular figure still lands at 10.5px, so the frame
    # scrolls sideways rather than shrinking the type below legibility.
    art, floor = strip_dims(fid)
    svg = svg.replace("<svg ", f'<svg style="max-width:{art:.0f}px;min-width:{floor:.0f}px" ', 1)
    # The source page wires its .hit groups to a tooltip script that the
    # shell does not carry, so the lifted copy must not promise interaction
    # it cannot deliver: no tab stop, no nested img role inside the figure's
    # own img role, and no aria-label either, which is prohibited on a plain
    # group. The figure's own label and caption carry the description.
    svg = re.sub(r'<g class="hit" tabindex="0" role="img" aria-label="[^"]*"',
                 '<g class="hit"', svg)
    return svg

FIG_NEUTRAL = re.compile(r"^--(gridline|baseline|rule(-\w+)?|text-\w+|surface-\d|ink(-\d)?|sans|paper|axis)$")


def figure_colour_vars(fid):
    """The colour variables a lifted figure's marks use, less the neutral ones
    (grid, rules, text, surfaces): the colours that carry a meaning."""
    d = STRIP[fid]
    used = set(re.findall(r"var\((--[\w-]+)\)", (d.get("css") or "") + d.get("svg", "")))
    return {v for v in used if not FIG_NEUTRAL.match(v)}


@remember
def figure_numbers(svg):
    """Every line of visible text in a figure that carries a numeral: the
    text elements, with styles, titles and descriptions left out."""
    body = re.sub(r"<(style|title|desc|script)\b[^>]*>.*?</\1>", " ", svg, flags=re.S | re.I)
    out = []
    for t in re.findall(r"<text\b[^>]*>(.*?)</text>", body, re.S):
        line = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))).strip()
        if line and re.search(r"\d", line) and line not in out:
            out.append(line)
    return out


def figure_key(fid):
    """The colours that carry a meaning, each named in words beside a swatch,
    from the meanings figures.json declares; check 30 holds the declaration
    to the variables the marks use and this key to the declaration."""
    means = STRIP[fid].get("meanings") or {}
    if not means:
        return ""
    items = "".join(f'<span class="fk-item" data-var="{esc(v)}"><i class="sw" style="background:var({esc(v)})" aria-hidden="true"></i>{esc(w)}</span>'
                    for v, w in means.items())
    return f'<p class="fkey">{items}</p>'


def restated_block(svg, href):
    """The numbers a drawing carries, restated as text under it so that no
    number is carried by the drawing alone; check 31 holds every numeral in
    the figure's text to the page's text outside it, and check 13 holds the
    restatement to the piece the figure was lifted from."""
    lines = figure_numbers(svg)
    if not lines:
        return ""
    for line in lines:
        CAPTIONS.append((line, href))
    return ('<details class="fignums"><summary>The numbers this figure draws</summary><p>'
            + " &middot; ".join(esc(x) for x in lines) + "</p></details>")


def figure_restated(fid, href):
    return restated_block(STRIP[fid].get("svg", ""), href)


def lifted(fid, rule, title, note, href, glyph=None):
    CAPTIONS.append((rule + " " + note, href))
    """A figure lifted out of its own document together with the CSS rules its
    classes depend on, shown at the size it was drawn for. The glyph on the
    rule line says what kind of claim the drawing is making, which is the one
    thing the drawing itself cannot say."""
    d = STRIP[fid]
    gl = (f'<span class="glrule">{marks_mod.glyph_svg(glyph)}'
          f'<span class="gllab">{esc(marks_mod.GLYPHS[glyph][1])}</span></span>') if glyph else ""
    art, floor = strip_dims(fid)
    # A figure whose floor is wider than half the shell cannot sit two-up
    # without scrolling, so it takes the band's full width and sets its
    # caption beside it as a rail; --art caps the frame's column at the
    # artboard the figure was drawn on, so the figure is never blown up.
    shell = _shell_px()
    wide = bool(shell) and floor > shell / 2
    cls = "spec wide" if wide else "spec"
    style = f' style="--art:{art:.0f}px"' if wide else ""
    # Where the floor is wider than the narrowest viewport the site fits, the
    # frame scrolls sideways on a phone: it becomes a named, focusable region
    # so a keyboard can scroll it, with a one-line cue under it that site.js
    # shows only while the frame actually overflows.
    scrolls = floor > NARROWEST_VIEWPORT
    region = (f' tabindex="0" role="region" aria-label="Figure: {esc(title)}, scrolls sideways"'
              if scrolls else "")
    cue = '\n      <p class="swipecue">Swipe the figure for the rest</p>' if scrolls else ""
    return f"""    <figure class="{cls}" id="{fid}"{style}>
      <div class="frame"{region}>{strip_svg(fid)}</div>{cue}
      <figcaption>
        <div class="who">
          {gl}
          <p class="rule">{esc(rule)}</p>
          <h3>{esc(title)}</h3>
        </div>
        <div class="what">
          <p>{esc(note)}</p>
          {figure_key(fid)}
          {figure_restated(fid, href)}
          <a class="open" href="{href}">Open the piece <span aria-hidden="true">&#8594;</span></a>
        </div>
      </figcaption>
    </figure>"""

def strip_css():
    """Each lifted figure carries its own colour variables and the class rules
    its marks depend on. Both are scoped to the figure's id so nothing leaks."""
    out = []
    for fid, d in STRIP.items():
        if d.get("css"):
            out.append(d["css"])
    for fid, d in STRIP.items():
        if d["light"]:
            out.append("#" + fid + "{" + ";".join(f"{k}:{v}" for k, v in d["light"].items()) + "}")
    for fid, d in STRIP.items():
        if d["dark"]:
            body = ";".join(f"{k}:{v}" for k, v in d["dark"].items())
            out.append("@media (prefers-color-scheme:dark){:root:where(:not([data-theme=\"light\"])) #"
                       + fid + "{" + body + "}}")
            out.append(":root[data-theme=\"dark\"] #" + fid + "{" + body + "}")
    return "\n".join(out)


def valuation_lineage_css():
    """A declared figure scope, using the site's already measured palettes."""
    css = open(os.path.join(OUT, "site.css"), encoding="utf-8").read()
    clean = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    names = ("paper", "panel", "ink", "ink-2", "ink-3", "rule", "rule-strong", "edge",
             "accent", "alt-paper", "alt-ink", "radius")
    palettes = []
    for pattern, selector, media in (
            (r"(?m)^:root\{([^{}]*)\}", "#fs-vroot", ""),
            (r':root:where\(:not\(\[data-theme="light"\]\)\)\{([^{}]*)\}',
             ':root:where(:not([data-theme="light"])) #fs-vroot', "@media (prefers-color-scheme:dark)"),
            (r':root\[data-theme="dark"\]\{([^{}]*)\}', ':root[data-theme="dark"] #fs-vroot', "")):
        match = re.search(pattern, clean)
        values = dict(re.findall(r"--([a-z0-9-]+)\s*:\s*([^;{}]+);", match.group(1))) if match else {}
        roles = (("--vr-surface:var(--alt-paper);--vr-label:var(--alt-ink);"
                  "--vr-value-ink:var(--alt-ink);") if selector == "#fs-vroot" else
                 ("--vr-surface:var(--panel);--vr-label:var(--ink-2);"
                  "--vr-value-ink:var(--ink);"))
        rule = selector + "{" + "".join("--%s:%s;" % (name, values[name].strip()) for name in names if name in values) + roles + "}"
        palettes.append(media + "{" + rule + "}" if media else rule)
    return "\n".join(palettes) + """
#fs-vroot{margin:2rem 0;padding:1rem;border:1px solid var(--rule);border-radius:var(--radius);background:var(--paper);color:var(--ink)}
#fs-vroot figcaption{margin:0 0 1rem;max-width:40rem;color:var(--ink-2)}
#fs-vroot .vr-title{display:block;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;font-weight:600;color:var(--ink)}
#fs-vroot .vr-scope{margin:.6rem 0 0;font-size:.9rem;line-height:1.5}
#fs-vroot svg{display:block;width:100%;max-width:25rem;height:auto;margin:auto;overflow:visible}
#fs-vroot .vr-edge{fill:none;stroke:var(--edge);stroke-width:1;vector-effect:non-scaling-stroke}
#fs-vroot .vr-node rect{fill:var(--vr-surface);stroke:var(--rule-strong);stroke-width:1;vector-effect:non-scaling-stroke}
#fs-vroot .vr-node[data-node$="-reading"] rect{stroke:var(--accent);stroke-width:2}
#fs-vroot text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:14px;fill:var(--vr-label);text-anchor:middle;font-variant-numeric:tabular-nums}
#fs-vroot .vr-node text:not(.vr-value){font-size:12px;letter-spacing:.055em;text-transform:uppercase}
#fs-vroot .vr-value{font-size:15px;font-weight:650;letter-spacing:0;fill:var(--vr-value-ink)}
@media print{#fs-vroot{break-inside:avoid;page-break-inside:avoid}}
@media print{#fs-vroot svg{max-width:18rem}}
"""


def valuation_lineage():
    """The tax-base reconciliation only, not the full valuation dependency graph.
    Records supply every value. The declared edges are the two reconciliation
    identities in valuation.py, with no inferred links to the pricing anchors.
    Missing records are left missing so Check 41 can name the absent ancestor.
    """
    records = {}
    for name in ("inputs", "output"):
        try:
            records[name] = json.load(open(os.path.join(OUT, "content/valuation-" + name + ".json"), encoding="utf-8"))
        except (OSError, ValueError):
            records[name] = {}
    specs = (
        ("filing", "inputs", "filing/period_end", ("Audited filing",), 60, 610, 180, 80),
        ("owned", "inputs", "ppe_note/total_net_book_value_closing", ("Owned property", "book value"), 8, 310, 138, 88),
        ("rou", "inputs", "leases_note/right_of_use_assets_net_book_value/current", ("Right of use", "book value"), 154, 310, 138, 88),
        ("dtl", "inputs", "tax_note/deferred_tax_liability_ppe/current", ("Deferred tax", "liability"), 8, 450, 138, 88),
        ("rate", "inputs", "tax_note/statutory_rate_combined/current", ("Statutory", "tax rate"), 154, 450, 138, 88),
        ("difference", "output", "tax_base/current/temporary_difference", ("Reconciliation", "temporary difference"), 48, 174, 204, 88),
        ("owned-reading", "output", "tax_base/current/reading_owned_only_ucc", ("Owned only", "negative balance"), 8, 18, 138, 88),
        ("rou-reading", "output", "tax_base/current/reading_with_right_of_use_ucc", ("With right", "of use assets"), 154, 18, 138, 88))
    edges = (("filing", "owned"), ("filing", "rou"), ("filing", "dtl"), ("filing", "rate"),
             ("dtl", "difference"), ("rate", "difference"), ("owned", "owned-reading"),
             ("difference", "owned-reading"), ("owned", "rou-reading"), ("rou", "rou-reading"),
             ("difference", "rou-reading"))
    # The perimeter lanes keep direct book balances separate from the
    # division at the centre. Geometry is declared, never random or animated.
    routes = {
        ("filing", "owned"): "M 120 610 L 120 566 L 2 566 L 2 412 L 77 412 L 77 398",
        ("filing", "rou"): "M 180 610 L 180 566 L 298 566 L 298 412 L 223 412 L 223 398",
        ("filing", "dtl"): "M 135 610 C 135 566 77 580 77 538",
        ("filing", "rate"): "M 165 610 C 165 566 223 580 223 538",
        ("dtl", "difference"): "M 77 450 C 77 424 148 430 148 404 L 148 284 C 148 272 130 274 130 262",
        ("rate", "difference"): "M 223 450 C 223 424 152 430 152 404 L 152 284 C 152 272 170 274 170 262",
        ("owned", "owned-reading"): "M 45 310 C 4 266 4 148 45 106",
        ("difference", "owned-reading"): "M 120 174 C 120 142 106 138 106 106",
        ("owned", "rou-reading"): "M 108 310 L 108 298 L 296 298 L 296 120 L 260 106",
        ("rou", "rou-reading"): "M 262 310 C 292 276 292 140 245 106",
        ("difference", "rou-reading"): "M 180 174 C 180 142 194 138 194 106"}
    out = ['<figure id="fs-vroot" class="valuation-lineage">',
           '<figcaption><strong class="vr-title">The recorded roots of the tax base</strong>',
           '<p class="vr-scope">Read upward from the audited filing through four transcribed inputs, the tax-base reconciliation and both recorded readings. Amounts are CAD thousands; the rate is a percentage. This is the ancestry of the tax-base figure, not the complete valuation model. The original evidence tables and source disclosure follow.</p></figcaption>',
           '<svg viewBox="0 0 300 710" role="img" aria-labelledby="vroot-title vroot-desc">',
           '<title id="vroot-title">Filing, inputs, reconciliation and two tax-base readings</title>',
           '<desc id="vroot-desc">The filed statements supply owned property, right of use assets, the deferred tax liability and the statutory rate. Liability divided by rate gives the temporary difference. Owned property less that difference gives the negative reading. Adding right of use assets gives the other reading. All eight nodes name their source record.</desc>']
    for source, target in edges:
        out.append('<path class="vr-edge" data-from="%s" data-to="%s" d="%s"/>' % (source, target, routes.get((source, target), "M 0 0 L 1 1")))
    for key, source, pointer, labels, x, y, width, height in specs:
        value = records[source]
        try:
            for part in pointer.split("/"):
                value = value[part]
        except (KeyError, TypeError):
            continue
        shown = str(value) if key == "filing" else ("%g%%" % value if key == "rate" else format(value, ","))
        out.append('<g class="vr-node" data-node="%s" data-record="content/valuation-%s.json#/%s" data-value="%s">'
                   % (key, source, pointer, esc(json.dumps(value))))
        out.append('<rect x="%d" y="%d" width="%d" height="%d"/>' % (x, y, width, height))
        for line, label in enumerate(labels):
            out.append('<text x="%g" y="%d">%s</text>' % (x + width / 2, y + 23 + 18 * line, esc(label)))
        out.append('<text class="vr-value" x="%g" y="%d">%s</text></g>' % (x + width / 2, y + 68, esc(shown)))
    out.append('</svg></figure>')
    return "\n".join(out)


def own_valuation_lineage(path):
    """Insert substantive recorded content before the existing source tables.
    The marker owns replacement only; it is deliberately not excluded from
    the piece's measurements or invariance ledger.
    """
    text = open(path, encoding="utf-8").read()
    text = re.sub(r'<!--__roots-->.*?<!--/__roots-->\n?', '', text, flags=re.S)
    anchor = '<h2 id="s-02-what-the-filing-does-say">'
    if text.count(anchor) != 1:
        return False
    block = '<!--__roots-->\n' + valuation_lineage() + '\n<!--/__roots-->\n'
    new = text.replace(anchor, block + anchor, 1)
    old = open(path, encoding="utf-8").read()
    if new != old:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(new)
    return True
REFIT = json.load(open(os.path.join(HERE, "refit.json"), encoding="utf-8"))
SPECS = json.load(open(os.path.join(HERE, "specimens.json"), encoding="utf-8"))

def fit(sid):
    """The source pages let figure text spill past its artboard, and a
    substituted font spills further than the measured box. The viewBox is
    refitted to the measured ink with slack on both sides, and the figure is
    capped at its own natural size so it is never blown up past the type size
    it was drawn for."""
    svg = SPECS[sid]["svg"]
    r = REFIT[sid]
    w0, h0 = r["x1"] - r["x0"], r["y1"] - r["y0"]
    x0 = r["x0"] - w0 * 0.08
    y0 = r["y0"] - h0 * 0.03
    w  = w0 * 1.20
    h  = h0 * 1.08
    svg = re.sub(r'viewBox="[^"]*"', f'viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}"', svg, count=1)
    svg = re.sub(r'\s(width|height)="[\d.]+"', "", svg, count=2)
    floor = min(w, w * (10.5 / _smallest_label(SPECS[sid])))
    svg = svg.replace("<svg ",
                      f'<svg style="max-width:{w:.0f}px;min-width:{floor:.0f}px" ', 1)
    return svg


"""The corpus figure. Static SVG, generated at build time, so it renders
with JavaScript disabled and prints. Geometry is computed here rather than
hand-written, which is what keeps labels from colliding."""


UNIT   = 500      # words per square. Declared once, never rescaled.
CELL   = 8.0
PITCH  = 10.0     # 8px cell + 2px surface gap, per the mark spec
ROW    = 17.0
LABW   = 196.0
GAPW   = 8.0
NUMW   = 62.0

GROUPS = [
    ("independent", "Independent", "Chosen, scoped and finished without a course asking for it."),
    ("personal",    "Personal interest", "Read for its own sake."),
    ("course",      "Coursework", "Built while taking the course, for the exam that was coming."),
]



def corpus_svg():
    docs = [p for p in P if p["is_doc"]]
    widest = max(p["words"] for p in docs) / UNIT
    plotw  = widest * PITCH
    x0     = LABW + GAPW
    rows, y = [], 0.0
    for key, title, note in GROUPS:
        items = sorted([p for p in docs if p["surface"] == key],
                       key=lambda p: -p["words"])
        if not items: continue
        rows.append(("head", title, note, y)); y += 24.0
        for p in items:
            rows.append(("row", p, key, y)); y += ROW
        y += 10.0
    h = y + 4.0
    w = x0 + plotw + GAPW + NUMW

    # role="group", not "img": an img role marks its descendants
    # presentational, and every row in this drawing is a real link. A group
    # keeps the label and leaves the links to be what they are.
    out = [f'<svg viewBox="0 0 {w:.0f} {h:.0f}" width="100%" role="group" '
           f'aria-label="Every published document drawn at one square per {UNIT} words. '
           f'Independent work is drawn solid, coursework as open outlines. '
           f'The independent block and the coursework block are close to the same size." '
           f'class="corpusfig">']
    out.append('<style>'
      '.cf-h{font:600 12.5px/1 InterVar,Helvetica,Arial,sans-serif;fill:var(--ink)}'
      '.cf-n{font:400 11.5px/1 InterVar,Helvetica,Arial,sans-serif;fill:var(--ink-2)}'
      '.cf-t{font:500 11.5px/1 InterVar,Helvetica,Arial,sans-serif;fill:var(--ink)}'
      '.cf-v{font:400 11px/1 InterVar,Helvetica,Arial,sans-serif;fill:var(--ink-3);'
      'font-variant-numeric:tabular-nums}'
      '</style>')

    for kind, a, b, yy in rows:
        if kind == "head":
            out.append(f'<text class="cf-h" x="0" y="{yy+11:.1f}">{esc(a)}</text>')
            out.append(f'<line x1="0" y1="{yy+17:.1f}" x2="{w:.0f}" y2="{yy+17:.1f}" '
                       f'stroke="var(--rule)" stroke-width="1"/>')
            continue
        p, key = a, b
        ty = yy + ROW / 2
        label = p["t"] if len(p["t"]) <= 34 else p["t"][:32].rstrip(" ,:") + "…"
        # Each document is a link with its own name, so the figure is
        # keyboard-navigable and a screen reader reads it as a list of
        # documents rather than as one long alt text.
        roles = " ".join(r["id"] for r in LENSES if any(q["url"] == p["url"] for q in lens_pieces(r)))
        role_attr = (' data-roles="%s"' % esc(roles)) if roles else ""
        out.append(
            f'<a class="cf-row" href="{p["url"]}" '
            f'data-t="{esc(p["t"])}" data-w="{p["words"]}" data-k="{esc(p["k"])}" '
            f'data-c="{esc(p["c"] or SURF_LABEL[p["surface"]])}" data-m="{p["mins"] or 0}" '
            f'data-f="{p["figures"]}" data-b="{p["tables"]}" data-s="{key}"{role_attr}>'
            f'<title>{esc(p["t"])} &#183; {p["words"]:,} words</title>'
            f'<rect class="cf-hit" x="0" y="{yy:.1f}" width="{w:.0f}" height="{ROW:.1f}" fill="transparent"/>'
            f'<text class="cf-t" x="0" y="{ty+4:.1f}">{esc(label)}</text>')
        n_full = int(p["words"] // UNIT)
        frac   = (p["words"] % UNIT) / UNIT
        cy     = yy + (ROW - CELL) / 2
        solid  = key != "course"
        fill   = "var(--cf-2)" if key == "personal" else "var(--cf-1)"
        for i in range(n_full):
            cx = x0 + i * PITCH
            if solid:
                out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{CELL}" height="{CELL}" fill="{fill}"/>')
            else:
                out.append(f'<rect x="{cx+0.5:.1f}" y="{cy+0.5:.1f}" width="{CELL-1}" height="{CELL-1}" '
                           f'fill="none" stroke="var(--cf-1)" stroke-width="1"/>')
        if frac > 0.06:
            cx = x0 + n_full * PITCH
            fw = CELL * frac
            if solid:
                out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{fw:.1f}" height="{CELL}" fill="{fill}"/>')
            else:
                out.append(f'<rect x="{cx+0.5:.1f}" y="{cy+0.5:.1f}" width="{max(fw-1,1):.1f}" height="{CELL-1}" '
                           f'fill="none" stroke="var(--cf-1)" stroke-width="1"/>')
        out.append(f'<text class="cf-v" x="{w:.0f}" y="{ty+4:.1f}" text-anchor="end">'
                   f'{p["words"]:,}</text>')
        out.append('</a>')
    out.append('</svg>')
    return "\n".join(out)

def tools_drawn():
    """Which interactive tools reach the drawing floor. Three render a full
    document on load and are drawn like one; the caption used to say none
    were, which the drawing itself contradicted."""
    drawn = [p for p in P if p["k"] == "Tool" and p["is_doc"]]
    undrawn = [p for p in P if p["k"] == "Tool" and not p["is_doc"]]
    return drawn, undrawn

def corpus_table():
    docs = [p for p in P if p["is_doc"]]
    t_drawn, t_undrawn = tools_drawn()
    rows = []
    for key, title, _ in GROUPS:
        items = sorted([p for p in docs if p["surface"] == key], key=lambda p: -p["words"])
        if not items: continue
        sub = sum(p["words"] for p in items)
        rows.append(f'<tr class="grp"><th scope="rowgroup" colspan="2">{esc(title)}</th>'
                    f'<td class="tnum">{sub:,}</td></tr>')
        for p in items:
            rows.append(f'<tr><td><a href="{p["url"]}">{esc(p["t"])}</a></td>'
                        f'<td>{esc(p["k"])}{" &middot; " + esc(p["c"]) if p["c"] else ""}</td>'
                        f'<td class="tnum">{md(p["words"], "words", p["slug"])}</td></tr>')
    return (f'<table class="ctab"><caption>Every document at or above {DOC_MIN:,} rendered words, with the word count each square is drawn from. '
            f'{len(t_drawn)} of the {N_TOOLS} interactive tools reach that floor and are drawn; the other {len(t_undrawn)} hold their content in code rather than prose and are not.</caption>'
            '<thead><tr><th scope="col">Piece</th><th scope="col">Kind</th>'
            '<th scope="col" class="tnum">Words</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table>')

def group_totals():
    """Words per origin over the documents the corpus figure draws, which is
    every piece at or above DOC_MIN words. This is the drawing's own total and
    it excludes the undrawn pieces by construction; the statement's subtotals
    come from surface_totals() below, which excludes nothing."""
    docs = [p for p in P if p["is_doc"]]
    return {k: sum(p["words"] for p in docs if p["surface"] == k) for k, _, _ in GROUPS}


def surface_totals():
    """Pieces, words, figures and tables per origin over all listed pieces. The
    three rows add to the corpus line exactly, and a check refuses the build
    if they ever stop doing so; this is what every page that names an origin
    total prints, so the same quantity cannot carry two values."""
    out = {}
    for k, _, _ in GROUPS:
        xs = [p for p in P if p["surface"] == k]
        out[k] = {"n": len(xs), "words": sum(p["words"] for p in xs),
                  "figures": sum(p["figures"] for p in xs),
                  "tables": sum(p["tables"] for p in xs)}
    return out


class _FigsShim:
    UNIT = UNIT
    corpus_svg = staticmethod(corpus_svg)
    corpus_table = staticmethod(corpus_table)
    group_totals = staticmethod(group_totals)
    surface_totals = staticmethod(surface_totals)
figs = _FigsShim()
ST = surface_totals()

TRANSCRIPT_WORDS = sum(METRICS[k].get("words", 0) for k in METRICS if k not in {p["slug"] for p in P})

def exceptions():
    """Every way the site's own rules are not the whole story, counted from
    the files rather than remembered: pieces that load a typeface from Google
    Fonts, pieces under the drawing floor, transcripts measured but not
    listed, and the tools that stand on two shelves."""
    fonts, kinds = [], {"md": 0, "doc": 0}
    for p in P:
        path = os.path.join(OUT, p["url"])
        try:
            t = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if "fonts.googleapis" in t:
            fonts.append(p)
        m = re.search(r"<!--__docend (md|doc)-->", t)
        if m:
            kinds[m.group(1)] += 1
        elif "Converted from my own Word document" in t:
            kinds["doc"] += 1
        elif "Converted from my own markdown note" in t:
            kinds["md"] += 1
    undrawn = [p for p in P if not p["is_doc"]]
    listed = {p["slug"] for p in P}
    # a page this build writes is never a transcript, whatever content/
    # metrics.json holds for it. build/measure.js measured two generated pages
    # into that file once, and every rule downstream then treated them as
    # unlisted content and asked for an invariance record for a page the build
    # rewrites on every run.
    generated = {f[:-5] for f in SHELL_PAGES if f.endswith(".html")}
    transcripts = sorted(k for k in METRICS if k not in listed and k not in generated)
    return {"fonts": fonts, "undrawn": undrawn,
            "undrawn_words": sum(p["words"] for p in undrawn),
            "transcripts": transcripts, "kinds": kinds,
            "tools": [p for p in P if p["k"] == "Tool"]}

# Every caption the shell lifts out of a piece is registered here with the
# piece it cites, so the numeral check can hold the caption to the piece's
# own text rather than trusting the template.
CAPTIONS = []

# ------------------------------------------------------------ pages ----
def hero_intro():
    """Who this is and when, in reading order: the term, the headline, one
    sentence naming the author, the links, then the paid work. Every optional
    part renders nothing when its value is empty, so no placeholder can look
    production-ready."""
    uni = esc((S.get("affiliation") or [""])[0])
    term = (f'<p class="term"><b>Available for an accounting or finance co-op</b> <span>{esc(COOP_TERM)}<span class="term-at">. Waterloo AFM student.</span></span></p>\n    ' if COOP_TERM else "")
    grad = f' Graduating {esc(GRAD_YEAR)}.' if GRAD_YEAR else ""
    links = [
        f'<a class="id-pdf" href="{RESUME_PDF}" download>{icon("down")}Resume PDF</a>',
        f'<a class="id-mail" href="mailto:{esc(EMAIL)}">{esc(EMAIL)}</a>',
    ] + profile_links("id-more", resume=False)
    from fractions import Fraction as Fr
    facts = exception_facts()
    found = facts["res"][("units", 0)]
    fig = "${:,.2f}".format(math.floor(sum(v["cents"] for v in found.values()) + Fr(1, 2)) / 100)
    wrong = fig[0] + str(int(fig[1]) % 9 + 1) + fig[2:]
    trail = home_scenes.audit_word(fig, wrong, len(found), len(facts["P"]), facts["lines"],
                                   "check 65: index.html: " + SAYS_65 % (fig, len(found)))
    return (f'{term}<h1 class="display">{S["headline"]}</h1>\n'
            f'    <div class="aw-room">\n'
            f'    <p class="who">I&#8217;m <b>{esc(SHORT)}</b>, an Accounting and Financial Management (Analytics) '
            f'student' + (f' at the {uni}' if uni else "") + f'.{grad}</p>\n'
            f'    <p class="links">{"".join(links)}</p>\n'
            f'    {hero_practice()}\n'
            f'    </div>\n'
            f'    {trail}')


def hero_practice():
    """The paid work: the exact employment line, its count drawn large beside
    it, and what the work was in the resume's own sentence. The large figure
    repeats the line, so it is hidden from a reader who hears the line."""
    e = next((e for e in (RESUME_D.get("experience") or []) if "Taxwide" in (e.get("employer") or "")), {})
    pr = e.get("proof") or {}
    fig, what, when = pr.get("value") or "", pr.get("line") or "", pr.get("when") or ""
    big = f'<p class="paid-n" aria-hidden="true">{esc(fig)}</p>' if fig else ""
    return (f'<aside class="paid" data-practice="all.practice[0]" aria-label="Paid experience">{big}'
            '<div><p class="paid-role">Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.</p>'
            f'<p class="paid-what">{esc(when) + ". " if when else ""}{esc(what)}</p></div></aside>')


def now_line():
    """Where the author is, from values the site already records: the standing
    in content/pieces.json. The optional sentence renders only
    when it has been written, so nothing here can read as a placeholder."""
    bits = []
    if STANDING:
        bits.append("<div><dt>Standing</dt><dd>%s, %s</dd></div>"
                    % (esc(STANDING), esc(TODAY.strftime("%B %Y"))))
    nw = (S.get("now") or "").strip()
    if nw:
        bits.append("<div><dt>Now</dt><dd>%s</dd></div>" % esc(nw).replace("co-op", '<span class="nb">co-op</span>'))
    return "".join(bits)


def sect_head(num, title, note="", count="", hid=None):
    """A section head in the home grammar: the index of the section in the
    sequence, the title, an optional note, and an optional count at the
    right. The index is a position, not a quantity, and is cut out before
    the numeral scan like the statement's row numbers."""
    idattr = f' id="{hid}"' if hid else ""
    return (f'<div class="sechead hm">\n'
            f'    <span class="num tnum">{num:02d}</span>\n'
            f'    <h2{idattr}>{title}</h2>\n'
            + (f'    <p class="note">{note}</p>\n' if note else "")
            + (f'    <span class="count">{count}</span>\n' if count else "")
            + '  </div>')

# The lens: who is reading, and what to show them. The roles are content,
# written in content/pieces.json under "lenses"; the build only lays them out.
# A role's first three pieces are its flagships, and every piece it names is
# lit on the home sphere when it is chosen. The choice is a set of radio
# buttons, so it works with no script at all: CSS shows the chosen panel. With
# scripts, the address carries the choice (/?lens=audit), so an application
# can link straight to the version of the site made for its reader, and the
# sphere lights that role's documents. Nothing moves until the reader chooses.
LENSES = [r for r in (CONTENT.get("lenses") or {}).get("roles", []) if r.get("id")]
LENS_ALL = (CONTENT.get("lenses") or {}).get("all") or {}
LENS_FLAGSHIPS = 3


def practice_cells():
    if LENSES:
        for rid, lens in [("all", LENS_ALL)] + [(r["id"], r) for r in LENSES]:
            for i, ref in enumerate(lens.get("practice") or []):
                yield rid, f"{rid}.practice[{i}]", ref


def lens_proofs():
    cells = {}
    for rid, cell, ref in practice_cells():
        try:
            proof = resolve_practice(ref)
        except (KeyError, IndexError, TypeError, ValueError, OSError):
            continue  # Check 13 reports the bad reference by lens and cell.
        cells[rid] = cells.get(rid, "") + practice_callout(proof, cell)
    return cells


def _read_json(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def sino_forest_row():
    """Sino-Forest FY2010 Beneish row, from the recorded results file."""
    path = os.path.join(ROOT, "mscore-results.csv")
    with open(path, encoding="utf-8") as f:
        header = f.readline().strip().split(",")
        for line in f:
            cols = line.strip().split(",")
            if len(cols) < len(header):
                continue
            row = dict(zip(header, cols))
            if row.get("case") == "Sino-Forest" and row.get("test_year") == "FY2010":
                return row
    raise ValueError("mscore-results.csv has no Sino-Forest FY2010 row")


def sino_forest_mscore():
    """Sino-Forest FY2010 Beneish M-score, from the recorded results file."""
    return float(sino_forest_row()["M_score"])


def dollarama_bridge_gap():
    """The recorded gap between the two Dollarama valuation anchors."""
    gap = _read_json("content/valuation-output.json")["bridge"]["gap"]
    if type(gap) not in (int, float):
        raise ValueError("valuation-output.json bridge.gap is not a number")
    return float(gap)


def sign_case_total():
    """Envelope total of the fictional T1 case, in dollars."""
    rows = _read_json("content/sign-case.json")["envelope"]
    cents = sum(int(r["cents"]) for r in rows)
    return cents / 100.0


def sino_forest_inputs():
    """Sino-Forest FY2010 filing lines and exact unrounded Beneish M-scores."""
    path = os.path.join(ROOT, "inputs-as-filed.csv")
    raw = {}
    with open(path, encoding="utf-8") as f:
        header = f.readline().strip().split(",")
        for line in f:
            cols = line.strip().split(",")
            if len(cols) < len(header):
                continue
            row = dict(zip(header, cols))
            if row.get("case") == "Sino-Forest" and row.get("period") == "FY2010 vs FY2009":
                p1 = float(row["test_year"])
                p0 = float(row["prior_year"]) if row["prior_year"] != "not used" else None
                raw[row["line_item"]] = (p1, p0)
    rev1, rev0 = raw["Revenue"]
    cos1, cos0 = raw["Cost of sales"]
    sga1, sga0 = raw["SG&A"]
    dep1, dep0 = raw["Depreciation and amortization"]
    ar1, ar0 = raw["Accounts receivable"]
    ca1, ca0 = raw["Total current assets"]
    ppe1, ppe0 = raw["Capital assets net"]
    ta1, ta0 = raw["Total assets"]
    cl1, cl0 = raw["Total current liabilities"]
    ltd1, ltd0 = raw["Long-term debt"]
    cfo1 = raw["Cash from operating activities"][0]
    cont1 = raw["Income from continuing operations"][0]
    net1 = raw["Net income"][0]
    dsri = (ar1 / rev1) / (ar0 / rev0)
    gmi = ((rev0 - cos0) / rev0) / ((rev1 - cos1) / rev1)
    aqi = (1.0 - (ca1 + ppe1) / ta1) / (1.0 - (ca0 + ppe0) / ta0)
    sgi = rev1 / rev0
    depi = (dep0 / (dep0 + ppe0)) / (dep1 / (dep1 + ppe1))
    sgai = (sga1 / rev1) / (sga0 / rev0)
    lvgi = ((cl1 + ltd1) / ta1) / ((cl0 + ltd0) / ta0)
    base = (-4.84 + 0.92 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi
            + 0.115 * depi - 0.172 * sgai - 0.327 * lvgi)
    tata_cont = (cont1 - cfo1) / ta1
    tata_net = (net1 - cfo1) / ta1
    m_cont = base + 4.679 * tata_cont
    m_net = base + 4.679 * tata_net
    delta_ni = int(net1 - cont1)
    delta_m = delta_ni * 4.679 / ta1
    return {
        "cont": int(cont1),
        "net": int(net1),
        "cfo": int(cfo1),
        "ta": int(ta1),
        "tata_cont": tata_cont,
        "tata_net": tata_net,
        "m_cont": m_cont,
        "m_net": m_net,
        "delta_ni": delta_ni,
        "delta_m": delta_m,
    }


def sign_case_details():
    """Recorded line totals for the fictional T1 reconciliation."""
    sc = _read_json("content/sign-case.json")
    env, key = {}, {}
    for r in sc["envelope"]:
        env[r["line"]] = env.get(r["line"], 0) + int(r["cents"])
    for r in sc["keyed"]:
        key[r["line"]] = key.get(r["line"], 0) + int(r["cents"])
    return {
        "total": sum(env.values()) / 100.0,
        "l12100_env": env.get("12100", 0) / 100.0,
        "l12100_key": key.get("12100", 0) / 100.0,
        "l13000_env": env.get("13000", 0) / 100.0,
        "l13000_key": key.get("13000", 0) / 100.0,
    }


def dollarama_bridge_details():
    """Recorded valuation bridge: its anchors, the four corners, each lever
    measured in both orders, and the adjustment for the published share."""
    vo = _read_json("content/valuation-output.json")
    b = vo["bridge"]
    g_lo = float(b["growth_share_first"]["growth_share"])
    g_hi = float(b["terminal_growth_first"]["growth_share"])
    # a corner's key is g<growth-capex share>_tg<terminal growth>, both per cent
    corners = {}
    for k, v in b["corners"].items():
        m = re.fullmatch(r"g(\d+)_tg(\d+)", k)
        corners[(int(m.group(1)), int(m.group(2)))] = float(v)
    return {
        "from_val": float(b["from_value"]),
        "to_val": float(b["to_value"]),
        "gap": float(b["gap"]),
        "g_lo": g_lo,
        "g_hi": g_hi,
        "t_lo": float(b["terminal_growth_first"]["terminal_growth"]),
        "t_hi": float(b["growth_share_first"]["terminal_growth"]),
        "interaction": round(g_hi - g_lo, 2),
        "avg": float(b["growth_share_average"]),
        "adj": float(b["adjustment"]),
        "published": round(float(vo["expansion_growth_capex_share"]), 2),
        "corners": corners,
        "shares": sorted({s for s, _t in corners}),
        "tgs": sorted({t for _s, t in corners}),
    }


def sign_case_slips():
    """The slips the keyed return repeats and the slips it leaves out, as
    (form, line, cents), from content/sign-case.json."""
    from collections import Counter
    sc = _read_json("content/sign-case.json")
    env = Counter((r["form"], r["line"], int(r["cents"])) for r in sc["envelope"])
    key = Counter((r["form"], r["line"], int(r["cents"])) for r in sc["keyed"])
    return sorted((key - env).elements()), sorted((env - key).elements())


def _money(x):
    return ("\u2212" if x < 0 else "") + "$" + format(abs(x), ",.2f")


def _signed_money(x):
    return ("+" if x > 0 else "\u2212" if x < 0 else "") + "$" + format(abs(x), ",.2f")


def _minus(n, places=2):
    """A signed figure with the same minus the forensic piece prints."""
    shown = ("%." + str(places) + "f") % abs(n)
    return ("\u2212" if n < 0 else "") + shown


def _u(x):
    """An SVG coordinate, to a tenth."""
    return ("%.1f" % x).rstrip("0").rstrip(".")


def _fx_t(x, y, s, cls="", anchor="middle"):
    c = f' class="{cls}"' if cls else ""
    a = "" if anchor == "middle" else f' text-anchor="{anchor}"'
    return f'<text x="{_u(x)}" y="{_u(y)}"{c}{a}>{esc(s)}</text>'


def _fx(label, w, h, body, cls=""):
    """A micro-figure: inline SVG drawn from the record, coloured by the
    stylesheet's tokens so both themes hold their contrast."""
    return (f'<svg class="fx{" " + cls if cls else ""}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            + "".join(body) + "</svg>")


def _fx_ruler(readings, cuts, fig):
    """The Audit threshold ruler: the recorded readings of the model as
    points on one number line, with both cutoffs."""
    ms = [m for _n, _d, m in readings]
    lo = math.floor(round((min(ms + list(cuts)) - 0.2) / 0.2, 6)) * 0.2
    hi = math.ceil(round((max(ms + list(cuts)) + 0.15) / 0.2, 6)) * 0.2
    W, L, Y = 320, 16, 25
    X = lambda m: L + (m - lo) / (hi - lo) * (W - 2 * L)
    g = [f'<line class="fx-ax" x1="{L}" x2="{W - L}" y1="{Y}" y2="{Y}"/>']
    for e in (lo, hi):
        g.append(f'<line class="fx-ax" x1="{_u(X(e))}" x2="{_u(X(e))}" y1="{Y - 3}" y2="{Y + 3}"/>')
    for c in cuts:
        g.append(f'<line class="fx-cut" x1="{_u(X(c))}" x2="{_u(X(c))}" y1="{Y - 8}" y2="{Y + 6}"/>')
        g.append(_fx_t(X(c), 44, _minus(c), "fx-c"))
    # Reading labels sit above the axis. Inter's lining figures at 12.5px are
    # about 7 SVG units a character, so two nearby readings can collide when
    # both are centred on their dots. When a pair would touch, the left
    # label ends at its dot and the right label starts at its dot.
    labs = []
    for i, (_n, _d, m) in enumerate(readings):
        s = _minus(m)
        labs.append({"x": X(m), "s": s, "cls": "fx-b" if i == 0 else "",
                     "w": 6.9 * len(s), "anchor": "middle", "tx": X(m)})
    labs.sort(key=lambda d: d["x"])
    def _span(lab):
        if lab["anchor"] == "end":
            return lab["tx"] - lab["w"], lab["tx"]
        if lab["anchor"] == "start":
            return lab["tx"], lab["tx"] + lab["w"]
        return lab["tx"] - lab["w"] / 2, lab["tx"] + lab["w"] / 2
    for i in range(len(labs) - 1):
        a, b = labs[i], labs[i + 1]
        _al, ar = _span(a)
        bl, _br = _span(b)
        if ar + 3.2 > bl:
            a["anchor"], a["tx"] = "end", a["x"]
            b["anchor"], b["tx"] = "start", b["x"]
    for lab in labs:
        left, right = _span(lab)
        if left < 2:
            lab["anchor"], lab["tx"] = "start", 2
        elif right > W - 2:
            lab["anchor"], lab["tx"] = "end", W - 2
        g.append(f'<circle class="fx-dot{" fx-on" if lab["cls"] else ""}" cx="{_u(lab["x"])}" cy="{Y}" r="{3.6 if lab["cls"] else 3}"/>')
        g.append(_fx_t(lab["tx"], 12, lab["s"], lab["cls"], lab["anchor"]))
    flags = "; ".join("%s %s" % ("flags at" if fig > c else "clear at", _minus(c)) for c in cuts)
    label = ("Number line with the cutoffs at %s. The %s recorded readings of the model: %s. "
             "The recorded figure, %s, %s."
             % (" and ".join(_minus(c) for c in cuts), len(readings),
                "; ".join("%s, %s, %s" % (n, d, _minus(m)) for n, d, m in readings), _minus(fig), flags))
    return _fx(label, W, 48, g, "fx-ruler")


def _fx_tax(rows, total):
    """Slips against keyed lines: one variance bar per line, netting to zero."""
    W, Z = 320, 205
    big = max(abs(v) for _l, v in rows) or 1
    g = [f'<line class="fx-ax" x1="{Z}" x2="{Z}" y1="2" y2="{8 + 18 * len(rows)}"/>']
    for i, (line, v) in enumerate(rows):
        y = 6 + 18 * i
        w = abs(v) / big * 90
        g.append(_fx_t(0, y + 9, f"Line {line}", "", "start"))
        g.append(f'<rect class="fx-bar{" fx-neg" if v < 0 else ""}" x="{_u(Z if v > 0 else Z - w)}" '
                 f'y="{y}" width="{_u(w)}" height="11"/>')
        g.append(_fx_t(Z - 6 if v > 0 else Z + 6, y + 9, _signed_money(v), "fx-b", "end" if v > 0 else "start"))
    net = sum(v for _l, v in rows)
    y = 14 + 18 * len(rows)
    g.append(_fx_t(Z, y, f"net {_money(net)}, both sides {_money(total)}", "fx-s"))
    label = ("Keyed return against the slips, line by line: %s. They net to %s, so both sides total %s."
             % ("; ".join("line %s %s" % (l, _signed_money(v)) for l, v in rows), _money(net), _money(total)))
    return _fx(label, W, y + 4, g)


def _fx_fpa(db):
    """The bridge's four corners with both orders drawn between them."""
    (s0, s1), (t0, t1) = db["shares"], db["tgs"]
    c = db["corners"]
    x0, x1, y0, y1 = 104, 222, 20, 66
    P = {(s0, t0): (x0, y1), (s1, t0): (x0, y0), (s0, t1): (x1, y1), (s1, t1): (x1, y0)}
    g = [f'<path class="fx-p1" d="M{x0} {y1}V{y0}H{x1}"/>',
         f'<path class="fx-p2" d="M{x0} {y1}H{x1}V{y0}"/>']
    for k, (x, y) in P.items():
        g.append(f'<circle class="fx-dot fx-on" cx="{x}" cy="{y}" r="2.6"/>')
        g.append(_fx_t(x - 6 if x == x0 else x + 6, y + 3, _money(c[k]), "fx-b", "end" if x == x0 else "start"))
    g.append(_fx_t(0, y0 + 3, f"{s1}% share", "fx-s", "start"))
    g.append(_fx_t(0, y1 + 3, f"{s0}% share", "fx-s", "start"))
    g.append(_fx_t(x0, 84, f"{t0}% growth", "fx-s"))
    g.append(_fx_t(x1, 84, f"{t1}% growth", "fx-s"))
    g.append(_fx_t(x0 + 5, (y0 + y1) / 2 + 3, _signed_money(db["g_lo"]), "fx-c1", "start"))
    g.append(_fx_t((x0 + x1) / 2, y0 - 5, _signed_money(db["t_hi"]), "fx-c1"))
    g.append(_fx_t((x0 + x1) / 2, y1 + 11, _signed_money(db["t_lo"]), "fx-c2"))
    g.append(_fx_t(x1 - 5, (y0 + y1) / 2 + 3, _signed_money(db["g_hi"]), "fx-c2", "end"))
    label = ("The four corners of the bridge: %s at %s%% share and %s%% terminal growth, %s at %s%% and %s%%, "
             "%s at %s%% and %s%%, %s at %s%% and %s%%. Share first, solid: %s then %s. Terminal growth first, "
             "dashed: %s then %s. Either way the corners differ by %s before the %s adjustment."
             % (_money(c[(s0, t0)]), s0, t0, _money(c[(s1, t0)]), s1, t0, _money(c[(s0, t1)]), s0, t1,
                _money(c[(s1, t1)]), s1, t1, _signed_money(db["g_lo"]), _signed_money(db["t_hi"]),
                _signed_money(db["t_lo"]), _signed_money(db["g_hi"]),
                _money(c[(s1, t1)] - c[(s0, t0)]), _money(db["adj"])))
    return _fx(label, 320, 88, g)


def _fx_data(cells, weigh, rnd, first):
    """The four exception totals: how to average by when to round."""
    hows, whens = list(weigh), list(rnd)
    cx = {w: 176 + 92 * i for i, w in enumerate(whens)}
    g = [_fx_t(cx[w], 9, rnd[w], "fx-s") for w in whens]
    for i, h in enumerate(hows):
        y = 26 + 19 * i
        g.append(f'<line class="fx-ax" x1="0" x2="320" y1="{y - 12}" y2="{y - 12}"/>')
        g.append(_fx_t(0, y, weigh[h], "", "start"))
        for w in whens:
            n, tot = cells[(h, w)]
            if (h, w) == first:
                g.append(f'<rect class="fx-cell" x="{cx[w] - 44}" y="{y - 11}" width="88" height="15"/>')
            g.append(_fx_t(cx[w], y, f"{_money(tot)} ({n})", "fx-b"))
    label = ("Exception totals on the same price lines, by how the averages are taken and when they are rounded: "
             + "; ".join("%s, rounded %s: %s products, %s" % (weigh[h].lower(), rnd[w].lower(),
                                                             cells[(h, w)][0], _money(cells[(h, w)][1]))
                         for h in hows for w in whens) + ".")
    return _fx(label, 320, 26 + 19 * len(hows) - 8, g)


def exception_facts():
    """The Disappearing Exception's file and four runs, from build/exception_case.py."""
    import exception_case as xc
    return xc.runs()


def exception_moment():
    """What the four runs list and add up to, for the page's moments."""
    import exception_case as xc
    f, cells = exception_facts(), {}
    for how, early in xc.METHODS:
        cells[(how, early)] = (len(f["res"][(how, early)]), float(f["tot"][(how, early)]) / 100.0)
    return {"cells": cells, "weigh": xc.WEIGH, "round": xc.ROUND, "lines": f["lines"],
            "products": len(f["P"]), "first": ("units", 0)}


def lens_finding_facts():
    """Every figure a role's finding, its accounting moment and the lead sheet
    print, each read from the record the finding cites. The verdict a pick
    reveals is written here too, so the page carries it and the script only
    shows it; check 53a holds every figure in all of it to the records."""
    global _LFF
    if _LFF is None:
        _LFF = _lens_finding_facts()
    return _LFF


_LFF = None


def _lens_finding_facts():
    import flagged_figures as ff
    sf = sino_forest_inputs()
    flags = sino_forest_row()
    t_in, p_in, _pos = ff.load()
    reads = [(n, d, v["M"]) for n, d, v in ff.readings(t_in, p_in)]
    cuts = tuple(float(k[len("flag_at_"):]) for k in flags if k.startswith("flag_at_"))
    cut_hi, cut_lo = max(cuts), min(cuts)
    sc = sign_case_details()
    dup, miss = sign_case_slips()
    db = dollarama_bridge_details()
    dx = exception_moment()
    title = {p["slug"]: p["t"] for p in P}
    k = lambda n: format(n, ",") + " thousand"
    m_c, m_n = sf["m_cont"], sf["m_net"]
    same = all((m_c > c) == (m_n > c) for c in cuts)
    fig_a = _minus(round(m_c, 2))
    audit = {
        "fig": fig_a, "lead_fig": fig_a,
        "unit": "Sino-Forest FY2010 M-score", "lead_note": "Retest a fraud that passed",
        "slug": "flagged-in-hindsight", "href": "flagged-in-hindsight.html",
        "fx": _fx_ruler(reads, (cut_lo, cut_hi), m_c), "fx_pre": True,
        "line": "Dots: %d readings of the model; dashed: the cutoffs." % len(reads),
        "kind": "sino",
        "attrs": f' data-mc="{m_c:.6f}" data-mn="{m_n:.6f}"',
        "q": "Which FY2010 income line belongs in Sino-Forest\u2019s cash-flow Beneish M-score?",
        "group": "Choose the FY2010 income line",
        "opts": [
            ("cont", "Income from continuing operations: $%s" % k(sf["cont"]),
             "Correct line. Beneish (1999) specifies income from continuing operations before extraordinary "
             "items ($%s), not bottom-line net income ($%s)." % (k(sf["cont"]), k(sf["net"]))),
            ("net", "Net income: $%s" % k(sf["net"]),
             "Common trap. Net income ($%s) moves TATA from %s to %s and M by %s, yet %s"
             % (k(sf["net"]), _minus(sf["tata_cont"], 6), _minus(sf["tata_net"], 6), "+%.6f" % sf["delta_m"],
                ("both standard cutoffs (%s and %s) give the two lines the same flag, so they hide the mistake."
                 % (_minus(cut_hi), _minus(cut_lo))) if same else
                ("the cutoffs at %s and %s do not flag the two lines alike." % (_minus(cut_hi), _minus(cut_lo))))),
        ],
        "tags": [("mscore-results.csv", "mscore-results.csv"), ("inputs-as-filed.csv", "inputs-as-filed.csv")],
        "rec": (f'Continuing operations <b>${k(sf["cont"])}</b>: TATA = {_minus(sf["tata_cont"], 6)}, M = <b>{_minus(m_c, 6)}</b>. '
                f'Net income <b>${k(sf["net"])}</b>: TATA = {_minus(sf["tata_net"], 6)}, M = <b>{_minus(m_n, 6)}</b>. '
                f'Operating cash flow ${k(sf["cfo"])}, total assets ${k(sf["ta"])}; '
                f'pre-rounding shift <b>+{sf["delta_m"]:.6f}</b> ({format(sf["delta_ni"], ",")} &#215; '
                f'{ff.WEIGHT["TATA"]} / {format(sf["ta"], ",")}).'),
        "prov": [
            "mscore-results.csv records the Sino-Forest FY2010 score (%s)." % _minus(m_c, 6),
            "inputs-as-filed.csv records continuing operations ($%s) vs net income ($%s)." % (k(sf["cont"]), k(sf["net"])),
            "The Sino-Forest FY2010 row of mscore-results.csv records the Beneish flags at %s and %s." % (_minus(cut_hi), _minus(cut_lo)),
            "flagged-in-hindsight.html scores the same filing under %d readings of the model: %s."
            % (len(reads), ", ".join(_minus(m) for _n, _d, m in reads)),
        ],
    }
    everything = dict(audit, prov=[
        "mscore-results.csv records the Sino-Forest FY2010 score (%s)." % _minus(m_c, 6),
        "inputs-as-filed.csv records continuing operations ($%s), net income ($%s), CFO ($%s) and total assets ($%s)."
        % (k(sf["cont"]), k(sf["net"]), k(sf["cfo"]), k(sf["ta"])),
        "The Sino-Forest FY2010 row of mscore-results.csv records the Beneish flags at %s and %s." % (_minus(cut_hi), _minus(cut_lo)),
        "flagged-in-hindsight.html scores the same filing under %d readings of the model: %s."
        % (len(reads), ", ".join(_minus(m) for _n, _d, m in reads)),
    ])
    var = [("12100", sc["l12100_key"] - sc["l12100_env"]), ("13000", sc["l13000_key"] - sc["l13000_env"])]
    tax = {
        "fig": _money(sc["total"]), "lead_fig": _money(sc["total"]),
        "unit": "fictional T1 reconciliation", "lead_note": "Reconcile a fictional T1 return",
        "slug": "would-you-sign", "href": "would-you-sign.html#mark",
        "fx": _fx_tax(var, sc["total"]), "fx_pre": False,
        "line": "Four fictional slips against one keyed return.",
        "kind": "tax", "attrs": "",
        "q": "Envelope slips and keyed return both total %s. Which single check catches what is wrong?" % _money(sc["total"]),
        "group": "Choose the tax review check",
        "opts": [
            ("sum", "Sum check",
             "Misses the errors. Both sides foot to %s, so a sum check passes a misfiled return." % _money(sc["total"])),
            ("amt", "Amounts check",
             "Misses the errors. Every keyed amount matches a real slip: %s, while %s."
             % ("; ".join("one %s %s was keyed twice" % (_money(c / 100.0), f) for f, _l, c in dup),
                "; ".join("the %s %s was left out" % (_money(c / 100.0), f) for f, _l, c in miss))),
            ("slips", "Slip-to-line check",
             "Right check. Reconciling each slip to its line catches Line 12100 %s by %s (%s keyed, %s supported) "
             "and Line 13000 %s by %s (%s keyed, %s supported)."
             % ("over" if var[0][1] > 0 else "under", _money(abs(var[0][1])), _money(sc["l12100_key"]), _money(sc["l12100_env"]),
                "over" if var[1][1] > 0 else "under", _money(abs(var[1][1])), _money(sc["l13000_key"]), _money(sc["l13000_env"]))),
        ],
        "tags": [("content/sign-case.json", "sign-case.json")],
        "rec": (f'Sum ({_money(sc["total"])} = {_money(sc["total"])}) and Amounts both pass. '
                f'<b>Slips</b> fails: Line 12100 is keyed at <b>{_money(sc["l12100_key"])}</b> vs '
                f'<b>{_money(sc["l12100_env"])}</b> supported, and Line 13000 is '
                f'<b>{_money(sc["l13000_key"])}</b> vs <b>{_money(sc["l13000_env"])}</b> supported: '
                f'{_signed_money(var[0][1])} and {_signed_money(var[1][1])}, netting to {_money(var[0][1] + var[1][1])}. '
                'Names and amounts are fictional; no client file is used.'),
        "prov": [
            "content/sign-case.json records four fictional slips and the keyed return, amounts in cents.",
            "build/sign_case.py computes every total and test on the piece from those rows.",
            "The names and amounts are fictional. No client file is used.",
        ],
    }
    (s0, s1), (t0, t1) = db["shares"], db["tgs"]
    fpa = {
        "fig": _money(db["gap"]), "lead_fig": _money(db["gap"]),
        "unit": "Dollarama bridge gap (%s to %s)" % (_money(db["from_val"]), _money(db["to_val"])),
        "lead_note": "Explain a Dollarama value gap",
        "slug": "dollarama-desk", "href": "dollarama-desk.html#which-assumption-moves-the-value",
        "fx": _fx_fpa(db), "fx_pre": False,
        "line": "Two readings of the model, two levers between them.",
        "kind": "fpa", "attrs": "",
        "q": "Bridging %s to %s: does lever order change what the growth-capex share explains?"
             % (_money(db["from_val"]), _money(db["to_val"])),
        "group": "Choose whether lever order changes the growth-capex share",
        "opts": [
            ("no", "No: the bridge foots either way",
             "Footing hides the interaction. Both orders foot to %s, yet the growth-capex share explains %s "
             "at %s%% terminal growth and %s at %s%%, because the levers compound."
             % (_money(db["gap"]), _money(db["g_lo"]), t0, _money(db["g_hi"]), t1)),
            ("yes", "Yes: the levers interact",
             "Right call. The growth-capex share is worth %s at %s%% terminal growth and %s at %s%%, a %s "
             "interaction; the printed %s is the average of the two orders."
             % (_money(db["g_lo"]), t0, _money(db["g_hi"]), t1, _money(db["interaction"]), _money(db["avg"]))),
        ],
        "tags": [("content/valuation-output.json", "valuation-output.json")],
        "rec": (f'From {_money(db["corners"][(s0, t0)])}, the share first reaches {_money(db["corners"][(s1, t0)])} '
                f'(<b>{_signed_money(db["g_lo"])}</b>), then terminal growth reaches {_money(db["corners"][(s1, t1)])} '
                f'({_signed_money(db["t_hi"])}); terminal growth first reaches {_money(db["corners"][(s0, t1)])} '
                f'({_signed_money(db["t_lo"])}), then the share adds <b>{_signed_money(db["g_hi"])}</b>. '
                f'Both then add the recorded <b>{_signed_money(db["adj"])}</b> adjustment '
                f'(<code>bridge.adjustment</code>, the published {db["published"]:.2f}% share rather than {s1}%), '
                f'so both foot to <b>{_money(db["gap"])}</b>; the average share is {_money(db["avg"])}.'),
        "prov": [
            "content/valuation-output.json records the bridge from %s to %s and each lever measured in both orders."
            % (_money(db["from_val"]), _money(db["to_val"])),
            "Every figure in that file is computed by build/valuation.py.",
        ],
    }
    c, w, r = dx["cells"], dx["weigh"], dx["round"]
    h0, h1 = list(w)
    e0, e1 = list(r)
    fn, ft = c[dx["first"]]
    data = {
        "fig": _money(ft), "lead_fig": _money(ft),
        "unit": "exception total, %d synthetic price lines" % dx["lines"],
        "lead_note": "Find stock priced below cost",
        "slug": "disappearing-exception", "href": "disappearing-exception.html",
        "fx": _fx_data(c, w, r, dx["first"]), "fx_pre": False,
        "line": "One inventory test on %d synthetic products." % dx["products"],
        "kind": "data", "attrs": "",
        "q": "Same %d price lines. Two choices are open: how to average and when to round. Can the total change?"
             % dx["lines"],
        "group": "Choose whether the two choices can change the total",
        "opts": [
            ("no", "No: same lines, same total",
             "The choices move it. Counting %s, the test lists %d products for %s rounded %s and %d for %s with "
             "each average rounded first; %s, it lists %d for %s or %d for %s."
             % (w[h0].lower(), c[(h0, e0)][0], _money(c[(h0, e0)][1]), r[e0].lower(), c[(h0, e1)][0],
                _money(c[(h0, e1)][1]), w[h1].lower(), c[(h1, e0)][0], _money(c[(h1, e0)][1]),
                c[(h1, e1)][0], _money(c[(h1, e1)][1]))),
            ("yes", "Yes: the choices move it",
             "Right call. On the same %d price lines, counting %s gives %s (%d products) rounded %s and %s (%d) when each "
             "average is rounded first; %s gives %s (%d) or %s (%d)."
             % (dx["lines"], w[h0].lower(), _money(c[(h0, e0)][1]), c[(h0, e0)][0], r[e0].lower(),
                _money(c[(h0, e1)][1]), c[(h0, e1)][0], w[h1].lower(), _money(c[(h1, e0)][1]), c[(h1, e0)][0],
                _money(c[(h1, e1)][1]), c[(h1, e1)][0])),
        ],
        "tags": [("disappearing-exception.html", "disappearing-exception.html"),
                 ("disappearing-exception.csv", "disappearing-exception.csv")],
        "rec": (f'{esc(w[h0])}: <b>{c[(h0, e0)][0]}</b> products at <b>{_money(c[(h0, e0)][1])}</b> rounded '
                f'{esc(r[e0].lower())}, <b>{c[(h0, e1)][0]}</b> at <b>{_money(c[(h0, e1)][1])}</b> with each average '
                f'rounded first. {esc(w[h1])}: <b>{c[(h1, e0)][0]}</b> at <b>{_money(c[(h1, e0)][1])}</b> and '
                f'<b>{c[(h1, e1)][0]}</b> at <b>{_money(c[(h1, e1)][1])}</b>. '
                'This data is synthetic. There is no real company behind it.'),
        "prov": [
            "disappearing-exception.csv holds the %d price lines; build/exception_case.py generates them from a fixed "
            "seed and runs the test." % dx["lines"],
            "The piece leaves two choices open: how to average the lines and when to round to the cent.",
            "This data is synthetic. There is no real company behind it.",
        ],
    }
    out = {"all": everything, "tax": tax, "audit": audit, "fpa": fpa, "data": data}
    for f in out.values():
        f["piece"] = title.get(f["slug"], f["slug"])
    return out


def lens_finding_numbers():
    """Every numeral a lens finding may print: the numerals of the strings
    lens_finding_facts() builds from the records."""
    vals = []
    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)
        elif isinstance(x, str):
            for m in re.findall(r"\d[\d,]*(?:\.\d+)?", html.unescape(re.sub(r"<[^>]+>", " ", x))):
                vals.append(float(m.replace(",", "")))
    walk(lens_finding_facts())
    return vals


def _am_box(f):
    """The accounting moment: the question, the options each carrying the
    verdict its pick reveals, and the record, hidden until a pick."""
    opts = "".join(f'<button type="button" class="am-opt" data-pick="{esc(p)}" data-verdict="{esc(v)}">{esc(lab)}</button>'
                   for p, lab, v in f["opts"])
    tags = " · ".join(f'<a href="{esc(h)}">{esc(t)}</a>' for h, t in f["tags"])
    whatif = ""
    if f["kind"] == "sino":
        whatif = (
            '<div class="am-whatif">'
            '<p class="am-tag">Your what-if (ephemeral, never saved)</p>'
            '<p class="am-wnote">Checking &#8722;1.78 (both No) or &#8722;2.22 (both Yes) misses the wrong-line error. '
            'Try &#8722;1.95 to see the rounding trap (strict unrounded M &gt; cutoff):</p>'
            '<div class="am-cuts" role="group" aria-label="What-if cutoff presets">'
            '<button type="button" class="am-cut" data-cut="-1.78">&#8722;1.78</button>'
            '<button type="button" class="am-cut" data-cut="-2.22">&#8722;2.22</button>'
            '<button type="button" class="am-cut" data-cut="-1.95">&#8722;1.95 (rounding trap)</button>'
            '</div>'
            '<p class="am-wout" aria-live="polite"></p>'
            '<p class="am-caveat">A screening flag alone cannot establish fraud. '
            f'<a href="{esc(f["href"])}#thr">Move the live threshold slider in {esc(f["piece"])} &#8594;</a></p>'
            '</div>')
    return (
        f'<div class="am-box" data-am="{esc(f["kind"])}"{f["attrs"]}>'
        f'<p class="am-q"><b>Commit before reveal:</b> {esc(f["q"])}</p>'
        f'<div class="am-opts" data-n="{len(f["opts"])}" role="group" aria-label="{esc(f["group"])}">{opts}</div>'
        '<p class="am-first" hidden></p>'
        '<div class="am-rev" hidden>'
        '<p class="am-verdict" aria-live="polite"></p>'
        + ("" if f["fx_pre"] else f["fx"]) +
        f'<div class="am-rec"><p class="am-tag">Recorded ({tags})</p><p>{f["rec"]}</p></div>'
        f'{whatif}'
        '<button type="button" class="am-reset">Reset</button>'
        '</div></div>')


def lens_finding(role_id, fold=False, ask=True):
    """One recorded finding beside a role's professional proof, with a
    commit-before-reveal accounting judgment and provenance a reader can open.
    Before a pick the finding shows its figure and unit, and only what does
    not answer the question; numbers come from lens_finding_facts(). The hire
    brief leaves the question out: someone reading it is deciding about a
    person, and the piece asks the question where it belongs."""
    f = lens_finding_facts().get(role_id)
    if not f:
        return ""
    steps = "".join("<li>%s</li>" % esc(s) for s in f["prov"])
    # Folded, the figure and its line stand alone and the question waits under
    # one summary; the Atlas shows the same finding open.
    a, b = ('<details class="lens-find-try"><summary>Try the question behind it</summary>', '</details>') if fold else ("", "")
    return (
        f'<aside class="lens-find" data-find="{esc(role_id)}" data-slug="{esc(f["slug"])}">'
        f'<p class="lens-find-k"><span>Recorded finding</span><span class="lens-find-pa" data-pa-for="{esc(role_id)}"></span></p>'
        f'<p class="lens-find-fig"><b>{esc(f["fig"])}</b><span>{esc(f["unit"])}</span></p>'
        + (f["fx"] if f["fx_pre"] else "") +
        f'<p class="lens-find-line">{esc(f["line"])} <a href="{esc(f["href"])}">{esc(f["piece"])}</a></p>'
        f'{a}'
        f'{_am_box(f) if ask else ""}'
        f'<details class="lens-find-prov"><summary>Trace the claim</summary>'
        f'<ol>{steps}</ol></details>{b}</aside>'
    )


def lens_pieces(role):
    """The listed pieces a role names, in its order; a name that is not a
    listed piece is dropped here and reported by check 9."""
    by = {p["slug"]: p for p in P}
    return [by[s] for s in role.get("pieces", []) if s in by]


def evidence_href(role, p):
    """Where a role's link to one of its pieces opens. A role may name one
    piece as its evidence, in content/pieces.json as evidence {slug, anchor};
    that piece's link opens at the anchor, and every other piece's link at
    its top. Check 9 holds that the piece is listed and carries the anchor."""
    ev = (role or {}).get("evidence") or {}
    if p["slug"] == ev.get("slug") and ev.get("anchor"):
        return p["url"] + "#" + ev["anchor"]
    return p["url"]


def lens_block():
    """The roles as the page's table of contents: each row is a link to
    its exhibit further down, with the task and the figure it ends on. Plain
    links, so it works with no script; the script adds the address and the
    sphere."""
    if not LENSES:
        return ""
    facts = lens_finding_facts()
    rows = []
    for r in LENSES:
        rid = esc(r["id"])
        f = facts.get(r["id"]) or {}
        rows.append(f'<li><a class="pick" href="#{rid}" data-role="{rid}">'
                    f'<span class="ls-role">{esc(r["label"])}</span>'
                    f'<span class="ls-note">{esc(f.get("lead_note", ""))}</span>'
                    f'<span class="ls-fig">{esc(f.get("lead_fig", ""))}</span>{icon("fall")}</a></li>')
    data = json.dumps({r["id"]: [p["url"] for p in lens_pieces(r)] for r in LENSES},
                      separators=(",", ":"), ensure_ascii=False)
    return (f'<nav class="lens" id="lens" aria-labelledby="lens-h">\n'
            f'      <div class="lens-head"><h2 id="lens-h">Work by role</h2>'
            f'<button type="button" class="lens-back jsonly" id="lens-all" hidden>Show every role</button></div>\n'
            f'      <ol class="picks">{"".join(rows)}</ol>\n'
            f'      <script type="application/json" id="lens-roles">{data}</script>\n'
            f'    </nav>')


# ---------------------------------------------------------- exhibits ----
# The findings, one to a role, open on the page, each composed for what it has
# to show: a nought engraved from the two errors it hides, a forest whose four
# marked trees stand at the four scores, a contour map of value, and every
# price line as one stroke. build/scenes.py draws them; every figure comes
# from the record lens_finding_facts() cites.

def _pct(x):
    return ("%.2f" % x).rstrip("0").rstrip(".") + "%"


WOOD_SCALE = (-1.30, -3.02)   # the score at the top and at the foot of the figure


def wood_facts():
    """The audit figure's 256 versions: Sino-Forest's FY2010 score with each of
    its eight ratios as filed or set to neutral (an index at 1, accruals at
    zero), from the record. What the page says about them is held to it here."""
    import flagged_figures as ff
    row = sino_forest_row()
    cuts = sorted(float(k[len("flag_at_"):]) for k in row if k.startswith("flag_at_"))
    ratios = [[k, ff.WEIGHT[k], float(row[k]), 0 if k == "TATA" else 1, ff.SHORT[k]] for k in ff.ORDER]
    bit = {k: 1 << i for i, k in enumerate(ff.ORDER)}

    def score(h, accruals=0.0):
        return ff.CONST + sum(w * ((accruals if k == "TATA" else n) if h >> i & 1 else x)
                              for i, (k, w, x, n, _name) in enumerate(ratios))
    over = [h for h in range(256) if score(h) > cuts[-1]]
    # the verdict turns on three ratios: a version crosses exactly when sales
    # growth and receivables are as filed and there are no accruals
    three = bit["TATA"] | bit["SGI"] | bit["DSRI"]
    if over != [h for h in range(256) if h & three == bit["TATA"]] or abs(score(0) - float(row["M_score"])) > 1e-4:
        raise SystemExit("audit wood: the versions that cross no longer share the three ratios the page names")
    with open(os.path.join(ROOT, "mscore-results.csv"), encoding="utf-8") as f:
        head = f.readline().strip().split(",")
        prior = next(float(r["TATA"]) for r in (dict(zip(head, x.strip().split(","))) for x in f)
                     if r.get("case") == "Sino-Forest" and r.get("test_year") == "FY2009")
    if any(score(h, prior) > cuts[-1] for h in range(256)):
        raise SystemExit("audit wood: at the year before's accruals a version now crosses; the trace says none does")
    data = {"const": ff.CONST, "cuts": cuts, "ratios": ratios, "scale": list(WOOD_SCALE),
            "all": "Every version flagged at %s keeps sales growth and receivables as filed, and has no accruals." % _minus(cuts[-1]),
            "label": "Behind them stand the other 255 versions of this filing, some ratios set to neutral. Of all 256, %d are flagged at %s and %d at %s."
                     % (len(over), _minus(cuts[-1]), sum(1 for h in range(256) if score(h) > cuts[0]), _minus(cuts[0]))}
    return data, len(over), prior


def wood_trace(crossing, prior):
    return ("The wood behind the four readings is this filing 256 ways, each of the eight ratios in mscore-results.csv as filed or set to "
            "neutral (an index at 1, or no accruals), with the weights in mscore.py. With accruals at the year before's %s instead, none crosses %s."
            % (_minus(round(prior, 3), 3), _minus(max(float(k[len("flag_at_"):]) for k in sino_forest_row() if k.startswith("flag_at_")))))


def fig_readings():
    """Audit: one filing under each recorded reading of the model, against
    both cut-offs."""
    import flagged_figures as ff
    t_in, p_in, _pos = ff.load()
    reads = [(n_, d, v["M"]) for n_, d, v in ff.readings(t_in, p_in)]
    cuts = sorted(float(k[len("flag_at_"):]) for k in sino_forest_row() if k.startswith("flag_at_"))
    # height is the score, so a crown over a cut-off line is a flag at it
    hi, lo = WOOD_SCALE
    Y = lambda m: _pct((hi - m) / (hi - lo) * 100)
    def verdict(m):
        std, loose = m > cuts[-1], m > cuts[0]
        return ("Flagged at both cut-offs." if std and loose else "Passes both cut-offs." if not (std or loose)
                else "Not flagged at the standard cut-off, flagged at the lower one.")
    trees = "".join(
        f'<li class="wd-t{" on" if i == 0 else ""}{" up" if m > cuts[-1] else ""}" data-say="{verdict(m)}" style="--x:{_pct((i + .5) / len(reads) * 100)};--y:{Y(m)}">'
        f'<b>{_minus(m)}</b><span><em>{esc(n_)}</em> {esc(d)}</span></li>'
        for i, (n_, d, m) in enumerate(reads))
    label = ("Sino-Forest's FY2010 filing under %d readings of the model, against the cut-offs at %s: %s."
             % (len(reads), " and ".join(_minus(c) for c in cuts),
                "; ".join("%s, %s, %s" % (n_, d, _minus(m)) for n_, d, m in reads)))
    over = sum(1 for _n, _d, m in reads if m > cuts[-1])
    wood, crossing, _prior = wood_facts()
    blob = json.dumps(wood, separators=(",", ":")).replace("<", "\\u003c")
    std = _minus(cuts[-1])
    return (f'<figure class="fig fig-wood"><div class="wd-box" role="img" aria-label="{esc(label)}">'
            f'<div class="wd-line" style="--y:{Y(cuts[-1])}"></div>'
            f'<p class="wd-say" style="--y:{Y(cuts[-1])}"><b>{std}</b> <span>{crossing} of 256 flagged</span><i></i></p>'
            f'<p class="wd-cut" style="--y:{Y(cuts[-1])}"><b>{_minus(cuts[-1])}</b> standard<span class="wd-co"> cut-off</span></p>'
            f'<p class="wd-cut loose" style="--y:{Y(cuts[0])}"><b>{_minus(cuts[0])}</b> lower<span class="wd-co"> cut-off</span></p>'
            f'<ol class="wd">{trees}</ol></div>'
            f'<script type="application/json" id="wd-data">{blob}</script>'
            f'<figcaption><p class="invite jsonly"><b>Move the cut-off.</b> Drag the line, or choose one of the four readings.</p>'
            f'<span class="wd-flat">Height is the score: above a line, that cut-off flags the filing. '
            f'<span class="wd-rest">Of 256 versions of this filing, each ratio as filed or set to neutral (an index at 1, or no accruals), '
            f'{crossing} cross {std}, all with sales growth and receivables as filed and no accruals.</span></span>'
            f'<span class="wd-wood">Height is the score, so a tree over the line is flagged. <span class="wd-rest">The mountain is the other 255 versions '
            f'of this filing, each ratio as filed or set to neutral<span class="wd-more"> (an index at 1, or no accruals)</span>.</span></span>'
            f'</figcaption></figure>', reads, cuts, over, verdict(reads[0][2]))


def fig_slips():
    """Tax: the keyed return against its slips, slip by slip. The totals agree
    and two rows do not."""
    sc = _read_json("content/sign-case.json")
    count = lambda rows, r: sum(int(x["cents"]) for x in rows if (x["form"], x["issuer"], x["line"]) == (r["form"], r["issuer"], r["line"]))
    cash = lambda c: format(c / 100.0, ",.2f")
    body = ""
    for r in sc["envelope"]:
        e, k = count(sc["envelope"], r), count(sc["keyed"], r)
        d = (k - e) / 100.0
        body += (f'<tr{(" class=off" if d > 0 else " class=\"off neg\"") if d else ""}><th scope="row"><i>{esc(r["form"])}</i> {esc(r["issuer"])}</th>'
                 f'<td>{cash(e)}</td><td>{cash(k)}</td><td>{_signed_money(d).replace("$", "") if d else "0.00"}</td></tr>')
    te, tk = (sum(int(r["cents"]) for r in sc[x]) for x in ("envelope", "keyed"))
    return (f'<table class="fig fig-rec"><caption class="vh">The keyed return against its slips, in dollars</caption>'
            f'<thead><tr><th scope="col">Slip</th><th scope="col">On slip</th><th scope="col">Keyed</th>'
            f'<th scope="col">Difference</th></tr></thead><tbody>{body}</tbody>'
            f'<tfoot><tr><th scope="row">{esc(sc["total_line"]["name"])}</th><td>{cash(te)}</td><td>{cash(tk)}</td>'
            f'<td>{cash(tk - te)}</td></tr></tfoot></table>')


def fig_zero():
    """Tax: the nought the totals print, engraved from the two errors that
    make it, one stroke to the dollar."""
    dup, miss = sign_case_slips()
    over, under = sum(c for _f, _l, c in dup) // 100, sum(c for _f, _l, c in miss) // 100
    label = f"A nought in two halves: {over} strokes for the {dup[0][0]} keyed twice, {under} for the {miss[0][0]} never keyed."
    cap = (f"{over} strokes in each half, one for every dollar." if over == under
           else f"{over} strokes above and {under} below, one for every dollar.")
    return (scenes.zero(over, under, (_signed_money(over).replace(".00", ""), f"{dup[0][0]} keyed twice"),
                        (_signed_money(-under).replace(".00", ""), f"{miss[0][0]} never keyed"), esc(label),
                        (_money(over - under), "difference"))
            + f'<figcaption class="invite"><button type="button" class="z-go jsonly">Pull the zero apart.</button> {cap}</figcaption></figure>')


def value_map_facts():
    """What the map is drawn from: the recorded grid, the close, the four
    corners of the bridge, the two published readings, and the values the
    model gave a tenth of a point at a time with the growth share held."""
    vo = _read_json("content/valuation-output.json")
    return vo["grid"], desk_mod.model()["price"] / 100.0, dollarama_bridge_details(), vo["path"]


def fig_map():
    """FP&A: value over the two assumptions, as contours. The two ways from
    the low corner to the high one are the two orders the bridge averages."""
    grid, close, db, path = value_map_facts()
    (s0, s1), (t0, t1) = db["shares"], db["tgs"]
    svg, labels, cl, at, lines = scenes.value_map(
        grid, close, [("a", [(t0, s0), (t0, s1), (t1, s1)]), ("b", [(t0, s0), (t1, s0), (t1, s1)])])
    pin = lambda t, g, cls, txt: '<span class="vm-p %s" style="left:%s;top:%s"><b>%s</b></span>' % (cls, _pct(at(t, g)[0]), _pct(at(t, g)[1]), txt)
    c = db["corners"]
    pins = (pin(t0, s0, "ne", _money(c[(s0, t0)])) + pin(t0, s1, "ne", _money(c[(s1, t0)]))
            + pin(t1, s0, "nw", _money(c[(s0, t1)])) + pin(t1, s1, "nw", _money(c[(s1, t1)])))
    # the step a reader can hold in one glance: one point of growth, at the
    # share the published reading uses
    mx, my = at((t0 + t1) / 2.0, s1)
    ways = '<span class="vm-l vm-step" style="left:%s;top:%s">+%s for one point</span>' % (_pct(mx * .82), _pct(my), _money(db["t_hi"]))
    marks = "".join('<span class="vm-l%s" style="left:%s;top:%s">$%d</span>' % ("" if v in (130, 150) else " vm-more", _pct(x), _pct(y), v) for v, x, y in labels)
    cx, cy = min(cl, key=lambda q: abs(q[1] - 460 * .16))
    marks += '<span class="vm-l vm-lc" style="left:%s;top:%s">%s, the close</span>' % (_pct(cx / 10), _pct(cy / 4.6), _money(close))
    label = ("Value of one Dollarama share over terminal growth, %d%% to %d%%, and the growth share of capital spending, 0%% to 100%%: "
             "%s at the low corner, %s and %s at the two corners between, %s at the high one."
             % (t0, t1, _money(c[(s0, t0)]), _money(c[(s1, t0)]), _money(c[(s0, t1)]), _money(c[(s1, t1)])))
    # the same map, standing up: a canvas the script draws from the recorded
    # grid. The words it places are printed here too, so that the page holds
    # every figure the reader is shown and the checks can read them. Without
    # a script, and on paper, the flat map above is the whole drawing.
    steps = path["value_per_share"]
    if (path["growth_capex_share_percent"], path["terminal_growth_tenths_of_a_percent"]) != (s1, grid["terminal_growth_tenths_of_a_percent"]) \
            or (steps[0], steps[-1]) != (c[(s1, t0)], c[(s1, t1)]):
        raise ValueError("valuation-output.json: the path does not run between the bridge's own corners at %d%%" % s1)
    rise = _money(steps[-1] - steps[0])
    say = ["%.1f%% terminal growth, %s a share" % (t / 10.0, _money(v))
           for t, v in zip(path["terminal_growth_tenths_of_a_percent"], steps)]
    data = {"tg": grid["terminal_growth_tenths_of_a_percent"], "gs": grid["growth_capex_share_percent"], "v": grid["rows"],
            "close": close, "share": s1, "path": steps, "paid": [_money(v) for v in steps], "say": say,
            "marks": [[v, round(x / 100.0, 4), round(1 - y / 100.0, 4)] for v, x, y in labels],
            "shut": [round(cx / 1000.0, 4), round(1 - cy / 460.0, 4)],
            "base": [_money(c[(s0, t0)]), _money(c[(s0, t1)])], "closed": "%s, the close" % _money(close),
            "step": "+%s for one point" % rise}
    stands = ("The same map raised into a relief, height for value per share. A drawn path holds the growth share at %d%% "
              "and climbs from %s at %.1f%% terminal growth to %s at %.1f%%." % (s1, _money(steps[0]), t0, _money(steps[-1]), t1))
    live = (f'<div class="rl"><div class="rl-stage">'
            f'<canvas role="img" aria-label="{esc(label + " " + stands)}"></canvas>'
            f'<p class="rl-big" aria-hidden="true"><b>+{rise}</b> <span>for one more point of terminal growth</span></p>'
            f'<div class="rl-words" aria-hidden="true"></div>'
            f'<div class="rl-grip grip" role="slider" tabindex="0" aria-label="Terminal growth, along the path" aria-valuemin="{t0}" '
            f'aria-valuemax="{t1}" aria-valuenow="{t1}" aria-valuetext="{esc(say[-1])}"></div></div>'
            f'<p class="invite jsonly"><button type="button" class="rl-go"><b>Walk the path.</b></button> '
            f'Drag the ring along the path, or use the arrow keys.</p></div>')
    return (f'<figure class="fig fig-vm"><div class="vm-box" role="img" aria-label="{esc(label)}">'
            f'<div class="vm-plot">{svg}{marks}{pins}{ways}</div>'
            f'<p class="vm-y"><span>100%</span><span>{s1}%</span><span>0%</span></p>'
            f'<p class="vm-x"><span>{t0}%</span><b>Terminal growth</b><span>{t1}%</span></p>'
            f'<p class="vm-yt"><b>Growth share of capital spending</b></p></div>{live}'
            f'<figcaption>One point of terminal growth is worth {rise} a share, with the growth share held at {s1}%. '
            f'Each line joins equal values, a dollar apart. In the shaded corner the model reaches the close of {_money(close)}.</figcaption>'
            f'<script type="application/json" id="rl-data">{json.dumps(data, separators=(",", ":"))}</script></figure>')


def fig_exceptions():
    """Data: one product's purchases and sales as steps, a stroke for each
    unit, with the four ways to average as one row of choices, each with its
    total, and a row to choose any of the forty synthetic products. Drawn
    with both sides weighted, so it reads without a script; the choices and
    the row come alive with one."""
    f = inventory_facts()
    i0, star = next((i, r) for i, r in enumerate(f["rows"]) if r[0] == f["star"])
    q = f["prods"][i0]
    scale = scenes.step_scale(q["cost"], q["sell"])
    at = lambda v: "%.4f" % ((scale[1] - v) / (scale[1] - scale[0]))

    def side(k, name):
        lines = q["cost" if k == "c" else "sell"]
        units, tops = scenes.price_steps(lines, scale)
        return (f'<div class="ps-half ps-{k}"><p class="ps-h"><b>{name}</b></p>'
                f'<svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path class="ps-u" d="{units}"/><path class="ps-t" d="{tops}"/></svg>'
                f'<p class="ps-n">{inventory_side_note(lines)}</p></div>')
    # the four ways, in the order of f["sums"]: neither side weighted by
    # units, purchases only, sales only, both. The build writes the answer, Both.
    ways = "".join(
        f'<button type="button" class="pw-o" role="radio" data-at="{i}" aria-checked="{"true" if i == 3 else "false"}" tabindex="{0 if i == 3 else -1}">'
        f'<span>{name}</span><b>{f["sums"][i]}</b></button>'
        for i, name in enumerate(("Neither", "Purchases", "Sales", "Both")))
    c, sl = (float(x) * 100 for x in star[2][1])
    pick = "".join(
        f'<button type="button" data-i="{i}" class="iv-p{" on" if r[3][1] else ""}" '
        f'aria-pressed="{"true" if i == i0 else "false"}" tabindex="{0 if i == i0 else -1}" '
        f'aria-label="{r[0]}, {"flagged" if r[3][1] else "no exception"}">{r[0][1:]}</button>'
        for i, r in enumerate(f["rows"]))
    data = json.dumps({"sums": f["sums"], "rows": f["pay"]}, separators=(",", ":"))
    label = "%s: average cost %s against average price %s, both weighted by units." % (f["star"], _money(c / 100), _money(sl / 100))
    return f"""<div class="fig iv" id="iv">
    <div class="pw jsonly"><p class="pw-k"><span id="pw-k">Which side is weighted by units.</span> Rounded once at the end; the working paper also rounds first.</p><div class="pw-row" role="radiogroup" aria-labelledby="pw-k">{ways}</div></div>
    <div class="ps" role="group" aria-label="{esc(label)}" style="--c:{at(c)};--s:{at(sl)}">{side("c", "Purchases")}
      <div class="ps-mid{" over" if c > sl else ""}" aria-hidden="true"><p class="ps-ca"><span>Average cost</span><b>{_money(c / 100)}</b></p><i class="ps-gap"></i><p class="ps-sa"><span>Average price</span><b>{_money(sl / 100)}</b></p></div>
      {side("s", "Sales")}<i class="ps-l ps-cl"></i><i class="ps-l ps-sl"></i></div>
    <p class="iv-read" aria-live="polite">{inventory_readout(star, 1)}</p>
    <div class="iv-pick jsonly"><p id="iv-k">Forty products. The ones flagged are in blue.</p>
    <div class="iv-grid" role="group" aria-labelledby="iv-k">{pick}</div></div>
    <script type="application/json" id="iv-data">{data}</script>
  </div>"""


CLAIM_RUNS = ("crucible-run-0.html", "crucible-run-b.html", "crucible-run-c.html")


def claim_runs():
    """The audit runs Crucible Cockpit is drawn from, on Selected and at the
    head of its own page, each read from its own page: its
    name, its claims and their fates, and the verdict with its probability."""
    import crucible_figures as cf
    out = []
    for url in CLAIM_RUNS:
        raw = open(os.path.join(ROOT, url), encoding="utf-8").read()
        claims = cf.records(raw, add_up=False)[0]          # check 55 holds the totals
        stat = re.search(r'class="cm-bigstat num">([A-Z]+)<small>direction · probability ([\d.]+)</small>', raw)
        name = html.unescape(re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", raw, re.S).group(1))).strip()
        out.append({"url": url, "name": name, "claims": {k: v[0] for k, v in claims.items()},
                    "verdict": stat.group(1), "p": stat.group(2)})
    return out


def exhibit_copy():
    """Each exhibit's heading, figure caption, sentence and links. Every
    numeral is read from the record the exhibit draws."""
    db = dollarama_bridge_details()
    tg = float(_read_json("content/valuation-output.json")["bridge"]["terminal_growth_average"])
    iv = inventory_facts()
    rd, reads, cuts, over, said = fig_readings()
    dup, miss = sign_case_slips()
    words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
    return {
        "audit": {
            "h": f"One filing, {words[len(reads)].lower()} readings of the same fraud screen.", "em": f"{words[len(reads)].lower()} readings",
            "unit": "Sino-Forest\u2019s FY2010 M-score",
            "fig": rd,
            "say": said,
            "p": (f"The filing and the model stay the same, and a higher score points harder at misstatement. All {words[len(reads)].lower()} are flagged at the lower cut-off, "
                  f"{words[over].lower()} at the standard one too. The verdict is the reading you can defend."),
            "links": [("flagged-in-hindsight.html", "Read Flagged in Hindsight", "go")],
        },
        "tax": {
            "h": "The totals agree. Would you sign it?", "em": "Would you sign it?",
            "unit": "on both sides of a fictional T1",
            "fig": fig_slips(), "art": fig_zero(),
            "p": (f"One {dup[0][0]} was keyed twice and a {miss[0][0]} never was, so the two errors cancel. A sum check signs this return; "
                  "matching each slip to its line sends it back."),
            # what stands in the sentence's place while the nought is whole, so
            # that the reader meets the question before the answer
            "ask": "Both sides come to the same total, so the difference is nil. A sum check would sign this return.",
            "links": [("would-you-sign.html#mark", "Mark this return yourself", "go")],
        },
        "fpa": {
            "h": "One share of Dollarama, two values, and what separates them.", "em": "two values,",
            "unit": f"between {_money(db['from_val'])} and {_money(db['to_val'])} a share",
            "fig": fig_map(),
            "p": (f"Both values are read from Dollarama's audited statements. "
                  f"Terminal growth does most of the work: {_money(tg)} of the gap, averaged over both orders of change. "
                  f"The growth share of capital spending, which the filings do not disclose, explains {_money(db['avg'])}. "
                  f"The last {_money(db['adj'])} is the published share, {db['published']:.2f}%, which the map rounds to {db['shares'][1]}%."),
            "links": [("dollarama-desk.html#which-assumption-moves-the-value", "Open the Dollarama desk", "go"),
                      ("dollarama-model.xlsx", "The model, Excel", "down")],
        },
        "data": {
            "h": "Which products cost more than they sell for?", "em": "cost more",
            "unit": f"to investigate, {iv['n']['units']} of {len(iv['rows'])} products flagged",
            "live": True,
            "fig": fig_exceptions(),
            "p": (f"The same {iv['lines']} price lines give {iv['total']['plain']} or {iv['total']['units']}, depending on how the prices are "
                  f"averaged. It takes both sides to see why: one purchase holds {iv['star_big']} of {iv['star']}\u2019s {iv['star_units']} units bought, and one sale "
                  f"{iv['star_out']} of its {iv['star_sold']} sold. Weight either side alone and its {iv['star_cents']} exception never appears. The data is synthetic, and so is each stock count: it is not purchases less sales, and the file states no opening stock."),
            "links": [(exception_page() + "#weighting-changes-who-is-on-the-list", "Read the working paper", "go"),
                      ("disappearing-exception.csv", f"The {iv['lines']} lines, CSV", "down")],
        },
    }


_COURSE_NAME = re.compile(r"^[A-Z]{3,4} \d{3}\b.*Assignment")


def plain_name(p):
    """A piece's name and its second line for a reader who does not know the
    course: a title that is only a course code gives way to the subtitle."""
    return (p["s"], p["t"]) if _COURSE_NAME.match(p["t"]) and p.get("s") else (p["t"], p["s"])


def exhibit_more(r, slug):
    """The two pieces an exhibit names after its own, and the ones its globe
    labels: the role's first pieces, less the exhibit's own."""
    return [p for p in lens_pieces(r)[:LENS_FLAGSHIPS + 1] if p["slug"] != slug][:LENS_FLAGSHIPS - 1]


def exhibits():
    """One open section per role, in the order content/pieces.json gives."""
    facts, copy = lens_finding_facts(), exhibit_copy()
    out = []
    for r in LENSES:
        f, c = facts.get(r["id"]), copy.get(r["id"])
        if not f or not c:
            continue
        rid = esc(r["id"])
        acts = "".join(f'<a href="{esc(h)}"{" download" if ic == "down" else ""}>{icon("down") if ic == "down" else ""}{esc(t)}'
                       f'{icon("go") if ic == "go" else ""}</a>' for h, t, ic in c["links"])
        # the same claim as an island, one press away; nothing of that page is
        # loaded here (check 81)
        if isles.stands(r["id"], f["slug"]):
            acts += f'<a class="to-isle" href="{isles.PAGE}#isle-{rid}">See what this claim stands on{icon("go")}</a>'
        also = "".join(f'<li><a href="{esc(evidence_href(r, p))}">{esc(plain_name(p)[0])}</a><span>{esc(plain_name(p)[1])}</span></li>'
                       for p in exhibit_more(r, f["slug"]))
        # a file this list names is one press away, when the tree holds it
        steps = "".join("<li>%s</li>" % re.sub(
            r"[A-Za-z0-9][\w/-]*(?:\.[\w-]+)*\.(?:csv|json|html|py)\b",
            lambda m: '<a href="%s">%s</a>' % (m[0], m[0]) if os.path.isfile(os.path.join(ROOT, m[0])) else m[0],
            esc(x)) for x in f["prov"] + ([wood_trace(*wood_facts()[1:])] if r["id"] == "audit" else []))
        head = "".join("<span>%s</span> " % esc(x) for x in re.split(r"(?<=[.]) ", c["h"])).strip()
        head = head.replace(esc(c["em"]), "<em>%s</em>" % esc(c["em"]), 1)
        out.append(f"""<section class="exhibit" id="{rid}" data-role="{rid}" data-url="{esc(f['href'].split('#')[0])}" aria-labelledby="{rid}-h">
    <div class="scene">
      <div class="ex-head"><p class="ex-role">{esc(r["label"])}</p>
      <h2 id="{rid}-h">{head}</h2></div>
      <div class="ex-say"><p class="ex-fig"{' aria-live="polite"' if c.get("live") else ""}><b>{esc(f["fig"])}</b> <span>{esc(c["unit"])}</span></p>{('<p class="ex-v" aria-live="polite">%s</p>' % esc(c["say"])) if c.get("say") else ""}
      {('<div class="ex-two"><p class="ex-p ex-ask jsonly" aria-hidden="true">%s</p>' % esc(c["ask"])) if c.get("ask") else ""}<p class="ex-p">{esc(c["p"])}</p>{"</div>" if c.get("ask") else ""}
      <p class="links">{acts}</p></div>
      <div class="ex-draw">{c["fig"]}</div>{('<div class="ex-art">%s</div>' % c["art"]) if c.get("art") else ""}
    </div>
    <div class="ex-more"><h3>Also for {esc(r["label"])}</h3><ul>{also}</ul></div>
    <details class="trace"><summary>Trace this figure</summary><ol>{steps}</ol></details>
  </section>""" + (home_scenes.dial() if r["id"] == "audit" else ""))
    return "\n  ".join(out)


def team_projects():
    """The work done in a team, each project once, with both of its lines when
    it is cited twice. The paid job is on the first screen already. Returns
    the markup, and for each project its key, its name, and who cites it."""
    base, teams = LENS_ALL.get("practice") or [], []
    for r in LENSES:
        for i, ref in enumerate(r.get("practice") or []):
            if ref in base:
                continue
            pr = resolve_practice(ref)
            t = next((t for t in teams if t["name"] == pr["role"]), None)
            if not t:
                t = {"key": "team-%d" % len(teams), "name": pr["role"], "with": ", ".join(filter(None, (pr["employer"], pr.get("note")))),
                     "value": "", "fig": "", "lines": [], "roles": []}
                teams.append(t)
            if pr["value"] and not t["fig"]:
                t["value"] = pr["value"]
                # a sum in a case is not money anybody spent, so the line says it was one
                said = ("%s in a %s case" if t["name"].endswith(" Case") else "%s, %s") % (pr["unit"], pr["when"])
                t["fig"] = f'<p class="tm-fig"><b>{esc(pr["value"])}</b> <span>{esc(said)}</span></p>'
            t["lines"].append((f"{r['id']}.practice[{i}]", pr["line"]))
            t["roles"].append(r["id"])
    li = "".join(
        f'<li id="{t["key"]}">' + "".join(
            f'<div class="tm-1" data-practice="{esc(c)}">'
            + ((f'<h4>{esc(t["name"])}{(" <span>%s</span>" % esc(t["with"])) if t["with"] else ""}</h4>' + t["fig"]) if i == 0 else "")
            + f"<p>{esc(x)}</p>"
            + (home_scenes.returns(*home_scenes.returns_of(x)) if home_scenes.returns_of(x) else "")
            + "</div>" for i, (c, x) in enumerate(t["lines"])) + "</li>" for t in teams)
    return li, teams


def scene_findings():
    """The scenes' own figures, for the drawing beside the skills: each
    role's figure and what it is, in the scene's own words, with its count as
    home_scenes.tally() draws one."""
    facts, copy, out = lens_finding_facts(), exhibit_copy(), []
    _rd, reads, cuts, _over, _said = fig_readings()
    sc, db, iv = sign_case_details(), dollarama_bridge_details(), inventory_facts()
    flagged = [i for i, (_n, _d, m) in enumerate(reads) if m > cuts[-1]]
    on = [i for i, r in enumerate(iv["rows"]) if r[3][1]]
    drawn = {
        "audit": ([("t", len(reads), flagged)], "One stroke is one reading of the filing. The %d in blue are flagged at the standard cut-off." % len(flagged)),
        "tax": ([("q", sc["total"], sc["total"])] * 2, "The slips above, the return below."),
        "fpa": ([("q", v, v) for v in (db["from_val"], db["to_val"])], "%s a share above, %s below." % (_money(db["from_val"]), _money(db["to_val"]))),
        "data": ([("t", len(iv["rows"]), on)], "One stroke is one product. The %d in blue are flagged." % len(on)),
    }
    for r in LENSES:
        f, c = facts[r["id"]], copy[r["id"]]
        lines, cap = drawn[r["id"]]
        out.append({"key": f["slug"], "role": r["id"], "label": r["label"], "fig": f["fig"], "what": c["unit"], "lines": lines, "cap": cap,
                    "said": " ".join((c["h"], c["p"]))})
    return out


def skill_joins():
    """Which finding shows which skill, from the records alone: a role names
    its skills and its pieces, and home_scenes.shows() reads the piece's own
    record. For each role: its skills, each with the keys of what shows it,
    and the findings the role names that no skill of its own leads to."""
    by = {p["slug"]: p for p in P}
    scenes_ = {x["key"]: x for x in scene_findings()}
    further = [r["slug"] for r in _read_json("content/results.json")["rows"]]
    teams, out = team_projects()[1], []
    for r in LENSES:
        named = [s for s in r["pieces"] if s in by]
        lead = lens_finding_facts()[r["id"]]["slug"]
        # the role's own scene first, then the pieces in the role's order
        keys = [s for s in [lead] + [s for s in named if s != lead] if s in scenes_ or s in further]
        skills, used = [], set()
        for x in r.get("skills") or []:
            how = {s: home_scenes.shows(x, by[s].get("tags") or [], " ".join((by[s]["t"], by[s].get("s") or "", scenes_[s]["said"] if s in scenes_ else "")))
                   for s in keys}
            how.update((t["key"], home_scenes.shows(x, [], " ".join(l for _c, l in t["lines"]))) for t in teams if r["id"] in t["roles"])
            on = sorted((s for s in how if how[s]), key=lambda s: -how[s])      # the one that shows it best stands first
            used.update(on)
            skills.append((x, on))
        more = [s for s in keys if s not in used and s in further] + [t["key"] for t in teams if r["id"] in t["roles"] and t["key"] not in used]
        out.append((r["id"], r["label"], skills, more))
    return out


def vouch_section():
    """The skills and what shows each, on one ledger: the further pieces'
    findings, the scenes above, and the two projects done in a team."""
    rows = results_statement()
    li, teams = team_projects()
    found = {r["slug"]: (esc(r["fig"]), "#found-" + r["slug"]) for r in _read_json("content/results.json")["rows"]}
    for x in scene_findings():
        found[x["key"]] = (esc(x["fig"]), "#" + x["role"])
        rows += (f'<tr class="above jsonly" data-piece="{esc(x["key"])}"><td class="res">{home_scenes.tally(x["lines"])}<b>{esc(x["fig"])}</b></td>'
                 f'<th scope="row"><span>{esc(x["what"])}</span><a href="#{esc(x["role"])}">Back up to {esc(x["label"])}, where it is drawn</a><small>{esc(x["cap"])}</small></th></tr>')
    roles = [(esc(i), esc(lab), [(esc(x), ks) for x, ks in sk], more) for i, lab, sk, more in skill_joins()]
    return home_scenes.vouch(roles, found, {t["key"]: (esc(t["value"]), "#" + t["key"]) for t in teams}, rows, li)


RESULTS_PROBLEMS = []


def results_statement():
    """What each further piece found, a row to a piece. A result is content
    (content/results.json) and each carries the words its piece must print;
    one that no longer does is reported by the build."""
    del RESULTS_PROBLEMS[:]
    by = {p["slug"]: p for p in P}
    rows = []
    for r in _read_json("content/results.json")["rows"]:
        p = by.get(r["slug"])
        if not p:
            RESULTS_PROBLEMS.append(f"content/results.json names {r['slug']}, which is not a listed piece")
            continue
        raw = open(os.path.join(ROOT, p["url"]), encoding="utf-8", errors="ignore").read()
        flat = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.S))))
        if r["proof"] not in flat and re.sub(r"\s+", "", r["proof"]) not in re.sub(r"\s+", "", flat):
            RESULTS_PROBLEMS.append(f"content/results.json: {r['slug']} no longer prints \u201c{r['proof']}\u201d")
        # the drawing of the finding is ruled with the finding's own count
        cap = ""
        try:
            lines = home_scenes.tally_of(p["slug"], raw, flat, ROOT)
            rule = home_scenes.tally(lines) if lines else ""
            cap = home_scenes.caption(p["slug"], lines, r["fig"]) if lines else ""
        except (AttributeError, KeyError, ValueError, OSError) as e:
            rule = ""
            RESULTS_PROBLEMS.append(f"content/results.json: {r['slug']}'s count can no longer be read ({e})")
        rows.append(f'<tr class="item" data-piece="{esc(p["slug"])}" id="found-{esc(p["slug"])}"><td class="res">{rule}<b>{esc(r["fig"])}</b></td>'
                    f'<th scope="row"><span>{esc(r["what"])}</span><a href="{esc(p["url"])}">{esc(p["t"])}</a><small>{esc(cap)}</small></th></tr>')
    return "".join(rows)


def flat_bands():
    """The flat map's three names, north to south as the globe holds them:
    each origin, how many pieces it has and the page that lists them."""
    return [(lab, md(ST[k]["n"], "pieces", None, str(ST[k]["n"])), href)
            for lab, k, href in (("Independent", "independent", "research.html"), ("Coursework", "course", "coursework.html"),
                                 ("Personal", "personal", "library.html#personal"))]


def inventory_facts():
    """The inventory test under its two weightings, with every average rounded
    only when printed: what the home page's demonstration shows, computed by
    build/exception_case.py's own generator and test. Each product is
    [id, stock, [[cost, price] plain, [cost, price] by units], [cents plain,
    cents by units]]; averages are dollars and the last pair is what the test
    lists, already rounded to the cent."""
    import exception_case as xc
    prods = xc.generate(xc.load())
    runs = {h: xc.run(prods, h, 0) for h in xc.WEIGH}
    rows, pay = [], []
    for q in prods:
        av = [[round(float(xc._avg(q[k], h)) / 100, 4) for k in ("cost", "sell")] for h in xc.WEIGH]
        ct = [int(xc._cent(runs[h][q["id"]]["cents"])) if q["id"] in runs[h] else 0 for h in xc.WEIGH]
        rows.append([q["id"], q["stock"], av, ct])
        # what the page's script is handed: the lines themselves, and the
        # cents at stake with neither side weighted, cost only, price only, both
        four = []
        for wc, ws in (("plain", "plain"), ("units", "plain"), ("plain", "units"), ("units", "units")):
            gap = xc._avg(q["cost"], wc) - xc._avg(q["sell"], ws)
            four.append(int(xc._cent(gap * q["stock"])) if gap > 0 else 0)
        pay.append([q["id"], q["stock"], [[u, int(p)] for u, p in q["cost"]], [[u, int(p)] for u, p in q["sell"]], four])
    tot = {h: xc.dollars(sum((x["cents"] for x in runs[h].values()), xc.Fraction(0))) for h in xc.WEIGH}
    only = [k for k in runs["units"] if k not in runs["plain"]]
    star = max(only, key=lambda k: (runs["units"][k]["cents"], k)) if only else prods[0]["id"]
    sq = next(q for q in prods if q["id"] == star)
    sums = []
    for wc, ws in (("plain", "plain"), ("units", "plain"), ("plain", "units"), ("units", "units")):
        sums.append(xc.dollars(sum((max(xc.Fraction(0), (xc._avg(q["cost"], wc) - xc._avg(q["sell"], ws)) * q["stock"]) for q in prods), xc.Fraction(0))))
    return {"rows": rows, "pay": pay, "sums": sums, "prods": prods, "total": tot, "n": {h: len(runs[h]) for h in xc.WEIGH},
            "lines": sum(len(q["cost"]) + len(q["sell"]) for q in prods), "star": star,
            "star_cents": xc.dollars(runs["units"][star]["cents"]) if star in runs["units"] else xc.dollars(0),
            "star_big": max(u for u, _ in sq["cost"]), "star_units": sum(u for u, _ in sq["cost"]),
            "star_out": max(u for u, _ in sq["sell"]), "star_sold": sum(u for u, _ in sq["sell"])}


def inventory_numbers():
    """Every numeral the demonstration prints, for the figure check."""
    f = inventory_facts()
    out = [f["lines"], f["star_big"], f["star_units"], f["star_out"], f["star_sold"], len(f["rows"])] + list(f["n"].values())
    out += [float(x.strip("$").replace(",", "")) for x in list(f["total"].values()) + [f["star_cents"]]]
    # the four ways to average, each with its total in the row of choices
    out += [float(x.strip("$").replace(",", "")) for x in f["sums"]]
    for (_id, stock, av, ct), q in zip(f["rows"], f["prods"]):
        out += [int(_id[1:]), stock] + [v for pair in av for v in pair] + [round(v, 2) for pair in av for v in pair] + [c / 100 for c in ct]
        for k in ("cost", "sell"):
            big = max(q[k])
            out += [len(q[k]), sum(u for u, _p in q[k]), big[0], round(big[1] / 100.0, 2)]
    return out


def inventory_side_note(lines):
    """What one side holds, the sentence site.js also writes."""
    u, p = max(lines)
    return f"{len(lines)} lines, {sum(x for x, _p in lines)} units. The largest is {u} units at ${p / 100:,.2f}."


def inventory_readout(row, how):
    """One product's line under the drawing, the sentence site.js also writes."""
    pid, stock, av, ct = row
    c, s = av[how]
    state = f"${ct[how] / 100:,.2f} to investigate" if ct[how] else "No exception"
    say = (f"Cost is above price, across a synthetic stock count of {stock}, on unrounded averages." if c > s
           else "Price stays above cost.")
    return f'<b>Product {pid}</b><strong>{state}</strong><span>{say}</span>'


# what check 65 says of a wrong total, printed in the headline's trail too
SAYS_65 = "the inventory test's total is not %s over %d products"


def _inventory_demo():
    """What the home page's inventory test gets wrong, worked out again from
    the price lines the reader can download."""
    import csv
    from fractions import Fraction as Fr
    out, prods = [], {}
    with open(os.path.join(OUT, "disappearing-exception.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            q = prods.setdefault(r["product"], {"stock": int(r["stock_units"]), "cost": [], "sell": []})
            q["cost" if r["line_type"] == "cost" else "sell"].append((int(r["units"]), Fr(r["price_dollars"])))
    raw = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()
    m = re.search(r'<script type="application/json" id="iv-data">(.*?)</script>', raw, re.S)
    if not m:
        return ["the inventory test carries no data"]
    data = json.loads(m.group(1))
    rows = data["rows"]
    if [(r[0], r[1]) for r in rows] != [(k, q["stock"]) for k, q in sorted(prods.items())]:
        return ["the inventory test's products are not the file's"]
    totals = []
    for at, (wc, ws) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        total, listed = Fr(0), []
        for r in rows:
            av = []
            for k, w1, held in (("cost", wc, r[2]), ("sell", ws, r[3])):
                if [(u, Fr(p, 100)) for u, p in held] != prods[r[0]][k]:
                    out.append("the inventory test holds other %s lines than the file for %s" % (k, r[0]))
                w = [(u if w1 else 1, p) for u, p in prods[r[0]][k]]
                av.append(sum(u * p for u, p in w) / sum(u for u, _ in w))
            gap = max(Fr(0), av[0] - av[1]) * r[1]
            total += gap
            if gap:
                listed.append(r[0])
            if abs(float(gap) * 100 - r[4][at]) > .51 or (gap == 0) != (r[4][at] == 0):
                out.append("the inventory test prints %s cents wrongly for %s" % (r[4][at], r[0]))
        shown = "${:,.2f}".format(math.floor(total * 100 + Fr(1, 2)) / 100)
        if wc == ws:
            totals.append(shown)
        if data["sums"][at] != shown or abs(sum(r[4][at] for r in rows) - float(total) * 100) > .5 * len(listed):
            out.append("the inventory test's amounts do not add to %s" % shown)
        if wc and ws:
            on = ["P" + x for x in re.findall(r'class="iv-p on"[^>]*>(\d+)<', raw)]
            if on != listed:
                out.append("the inventory test marks %d products; the file lists %d" % (len(on), len(listed)))
            if "<b>%s</b> <span>to investigate, %d of %d products flagged</span>" % (shown, len(listed), len(rows)) not in raw:
                out.append(SAYS_65 % (shown, len(listed)))
            # and the word "audit" in the headline follows the same figure back
            if '<b class="aw-fig">%s</b> to investigate, on %d of %d products' % (shown, len(listed), len(rows)) not in raw:
                out.append("the headline's trail does not follow %s over %d products" % (shown, len(listed)))
            if "From %d price lines in <a" % sum(len(q["cost"]) + len(q["sell"]) for q in prods.values()) not in raw:
                out.append("the headline's trail counts other price lines than the file holds")
            if ("says: check 65: index.html: " + SAYS_65 % (shown, len(listed))) not in raw:
                out.append("the headline's trail does not say what this check says")
    if "price lines give %s or %s, depending" % tuple(totals) not in raw:
        out.append("the sentence beside the inventory test does not state %s and %s" % tuple(totals))
    # and the four ways to average, each choice with the total worked out above
    four = []
    for wc, ws in ((0, 0), (1, 0), (0, 1), (1, 1)):
        t = Fr(0)
        for k in sorted(prods):
            av = []
            for side, on in (("cost", wc), ("sell", ws)):
                w = [(u if on else 1, pr) for u, pr in prods[k][side]]
                av.append(sum(u * pr for u, pr in w) / sum(u for u, _ in w))
            t += max(Fr(0), av[0] - av[1]) * prods[k]["stock"]
        four.append("${:,.2f}".format(math.floor(t * 100 + Fr(1, 2)) / 100))
    row = re.search(r'<div class="pw-row" role="radiogroup"[^>]*>(.*?)</div>', raw, re.S)
    got = re.findall(r'<span>(Neither|Purchases|Sales|Both)</span><b>(\$[\d,.]+)</b>', row.group(1)) if row else []
    if got != list(zip(("Neither", "Purchases", "Sales", "Both"), four)):
        out.append("the inventory test's four ways to average read %s; the file gives %s" % (got, four))
    return out


def exception_page():
    import exception_case as xc
    return xc.PAGE


def plate_field_numbers():
    """The figures plate_field_note() prints, as it rounds them."""
    return [round(math.degrees(1 / math.sqrt(atlas_mod.FIELD_K1)), 1),
            round(math.degrees(1 / math.sqrt(atlas_mod.FIELD_K2)), 1),
            round(math.degrees(math.acos(1 - atlas_mod.FIELD_CUT)), 1),
            atlas_mod.FIELD_W2, atlas_mod.FIELD_GAIN]


def plate_field_note():
    """The plate specification's account of the contours, the ring and the glass, with
    the kernel's widths and cutoff read from the constants the field is
    computed with, so the prose cannot describe a different field."""
    s1 = math.degrees(1 / math.sqrt(atlas_mod.FIELD_K1))
    s2 = math.degrees(1 / math.sqrt(atlas_mod.FIELD_K2))
    cut = math.degrees(math.acos(1 - atlas_mod.FIELD_CUT))
    return (f"The contours are lines of equal mark density: the further in a line is, the closer together the marks inside it stand. "
            f"Each mark adds a kernel of two bells in angle, "
            f"about {s1:.1f}&deg; and {s2:.1f}&deg; wide (the narrow one weighted {atlas_mod.FIELD_W2:g}), "
            f"cut off at {cut:.1f}&deg;; the field drawn is {atlas_mod.FIELD_GAIN:g} times the square root of the sum, "
            f"and every fourth level is drawn heavier. The field counts headings, not words, so it shows mark density and not length. "
            f"The ring turns with the globe. Each line on it stands at its piece's own longitude, longer where the piece has more words, and the line at the foot belongs to the piece that faces you. "
            f"That piece is drawn larger, as under a glass, so it and the marks close around it stand a little out of their places until it turns away.")


def globe_plate():
    """What stands under the globe: the name of the piece that faces the
    reader, the sentence it is known by, the way in, and one press that turns
    the globe for a reader who cannot or would not drag it. It is written with
    the piece the globe opens on, so nothing jumps when the script starts. The
    roles stand here as buttons below 64rem, where the list of roles is
    not beside the globe: one press lights a role's pieces, and from then on
    the globe comes to rest on those alone."""
    p = next(q for q in P if q["slug"] == "flagged-in-hindsight")
    say = globe_says().get(p["slug"]) or p["s"]
    roles = "".join(f'<button type="button" data-role="{esc(r["id"])}" aria-pressed="false">{esc(r["label"])}</button>' for r in LENSES)
    return (f'<div class="globe-plate jsonly" id="globe-plate">\n'
            f'        <p class="gp-name">{esc(plain_name(p)[0])}</p>\n'
            f'        <p class="gp-say">{esc(say if say[-1] in ".?!" else say + ".")}</p>\n'
            f'        <p class="gp-go"><a class="gp-open" href="{esc(p["url"])}">Open the piece {icon("go")}</a>'
            f'<button type="button" class="gp-next">Turn the globe</button><span class="gp-how"><span class="by-hand">or drag it</span><span class="by-finger">or swipe it</span></span></p>\n'
            + (f'        <div class="globe-roles" role="group" aria-label="Show the pieces for one role">{roles}</div>\n' if roles else "")
            + '        <p class="vh" id="globe-said" role="status"></p>\n'
              '        <p id="globe-keys" hidden>The arrow keys turn the globe to the next piece that way. Enter opens the piece.</p>\n'
              '      </div>')


def lens_beacons():
    """The labels: for each role, the pieces its exhibit names after its own,
    as links laid over the home sphere and joined by the script to their
    documents. They are the links the exhibit already carries, in the same
    order, hidden until the script has a sphere to lay them on, so a reader
    without scripts loses nothing. The exhibit's own piece needs no label:
    the globe turns to it."""
    facts, sets = lens_finding_facts(), []
    for r in LENSES:
        ps = exhibit_more(r, (facts.get(r["id"]) or {}).get("slug"))
        if not ps:
            continue
        links = "".join(f'<a class="bcn" href="{esc(p["url"])}">{esc(plain_name(p)[0])}</a>' for p in ps)
        sets.append(f'<div class="bcn-set" data-lens="{esc(r["id"])}" hidden>{links}</div>')
    if not sets:
        return ""
    return f'<div class="bcn-layer" id="atlasmini-bcn" hidden>{"".join(sets)}</div>'


def lens_labels_json():
    """Each role's declared label by id, so a script never prints an id."""
    return json.dumps({r["id"]: r.get("label") or r["id"] for r in LENSES},
                      separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")


# What the carried role means on each page that carries it, in the page's
# own terms. The count is the role's listed pieces; the first piece is the
# one the role names first, opened where the role says it opens.
CTX_FOCUS = {
    "library.html": "{n} of {total} pieces carry this role; each is marked in the list.",
    "selected.html": "{n} pieces carry this role across the archive. The ones on this page are listed first.",
    "resume.html": "Capability rows lead with this role\u2019s pieces. {n} in all on Work.",
    "about.html": "{n} pieces carry this role across the archive.",
}


def role_context(page):
    """A quiet strip under the header naming the role the reader carried in:
    the role, what it means on this page, a way to switch or clear it, and the
    way back to the sphere and the Atlas with the same role and face. One
    focus line per role is written; the script shows the carried one and the
    strip stays hidden without a script, because without one no role is
    carried. The switch links are real addresses for the same page."""
    if not LENSES or page not in CTX_FOCUS:
        return ""
    focus = []
    for r in LENSES:
        ps = lens_pieces(r)
        if not ps:
            continue
        line = CTX_FOCUS[page].format(n=len(ps), total=len(P))
        first = ps[0]
        # the hire brief on Selected already names the piece to open first
        lead = "" if page == "selected.html" else (
            f' <span class="ctx-first">Open first <a href="{esc(evidence_href(r, first))}">{esc(first["t"])}</a></span>')
        focus.append(f'<span class="ctx-fo" data-lens="{esc(r["id"])}" hidden>{esc(line)}{lead}</span>')
    switch = "".join(
        f'<a data-ctx="{esc(r["id"])}" href="{page}?lens={esc(r["id"])}">{esc(r["label"])}</a>'
        for r in LENSES)
    roles = json.dumps({r["id"]: {"label": r.get("label") or r["id"],
                                  "urls": [p["url"] for p in lens_pieces(r)]} for r in LENSES},
                       separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    return (f'<aside class="ctx jsonly" id="ctx" aria-labelledby="ctx-k" hidden>\n'
            f'  <div class="ctx-in">\n'
            f'    <p class="ctx-now"><span class="ctx-k" id="ctx-k">Reading as</span> '
            f'<b class="ctx-role" id="ctx-role"></b> {"".join(focus)}</p>\n'
            f'    <nav class="ctx-sw" aria-label="Switch role">{switch}</nav>\n'
            f'    <p class="ctx-go"><a href="index.html">&#8592; Home</a>'
            f'<a href="atlas.html">Atlas &#8594;</a>'
            f'<a class="ctx-x" data-ctx="all" href="{page}">Clear role</a></p>\n'
            f'  </div>\n'
            f'  <script type="application/json" id="ctx-roles">{roles}</script>\n'
            f'</aside>\n')


def page_index():
    ATLAS_N, ATLAS_PTS, ATLAS_SHARED = atlas_teaser_bits()
    ATLAS_FIELD = json.dumps(atlas_mod.scalar_field(ATLAS["points"], 130, 65), separators=(",", ":"))
    # the two parallels that bound the zones, as y, for the sphere to draw
    ATLAS_ZONES = ",".join("%.3f" % ATLAS["zones"][z][1] for z in ("independent", "course") if z in ATLAS["zones"])
    N_EDGES = len(ATLAS.get("edges", []))
    close_term = f"Available {esc(COOP_TERM)}." if COOP_TERM else "Get in touch."
    body = f"""<div class="shell home">
  <section class="intro" aria-label="Who this is">
    {hero_intro()}
    {lens_block()}
  </section>
  <div class="descent-globe" id="sphere-stage-wrap">
    <div class="stage-globe">
      <div class="mono-plate">
        <div class="sphere-exp-head jsonly" id="sphere-exp-head" hidden>
          <span class="sphere-exp-title">The atlas of the work</span>
          <button type="button" class="sphere-close-btn" id="sphere-close-btn" aria-label="Close expanded sphere">Done</button>
        </div>
        <div class="tease-globe hero-globe" id="atlasmini" data-pts="{ATLAS_PTS}" data-zones="{ATLAS_ZONES}" data-fill="0.4" data-horizon="0" aria-hidden="true"></div>
        <p class="sphere-exp-hint jsonly" id="sphere-exp-hint" hidden>Drag to turn it. It comes to rest on a piece.</p>
        <script type="application/json" id="atlasmini-docs">{atlas_home_links()}</script>
        <script type="application/json" id="atlasmini-field">{ATLAS_FIELD}</script>
        {lens_beacons()}
        <div class="globe-card" id="atlasmini-card" hidden><a class="gc-t" href="atlas.html"></a><span class="gc-d"></span></div>
      </div>
      {globe_plate()}
      <div class="globe-cap">
        <p class="facing" aria-live="off"></p>
        <p class="globe-t"><span class="ring-say jsonly">Each line on the ring is a piece.</span> <span class="far-say jsonly">Behind the page: the side of the globe you cannot see, laid flat around it. <span class="star-say">Each star there is a piece you can press, and a shooting star is one piece linking to another.</span></span></p>
        <nav class="rail-nav jsonly" aria-label="Role sections">{"".join(f'<a href="#{esc(r["id"])}" data-rail="{esc(r["id"])}">{esc(r["label"])}</a>' for r in LENSES)}</nav>
        <p class="globe-go"><button type="button" class="sphere-expand-btn jsonly" id="sphere-expand-btn" aria-expanded="false" aria-controls="sphere-stage-wrap">Enlarge</button><a id="horizon-atlas-link" href="atlas.html">Open the Atlas {icon("go")}</a><a class="isles-go" href="{isles.PAGE}">See what each claim stands on</a><a class="rail-cv" href="resume.html">Resume</a></p>
      </div>
      <details class="plate-spec">
        <summary>How this globe is drawn</summary>
        <p class="globe-key">{ATLAS_N} marks, every one a link to a section of a piece. Chords join the piece that faces you, or the one you point at, to the pieces its prose links and to those that link it. <span class="gc-l">{N_EDGES}</span> such links are recorded. <a class="inlink" href="atlas.html?sample=1">Sample 20 by words</a>.</p>
        <p class="globe-key">{plate_field_note()}</p>
        <p class="globe-key">Where a mark sits is a rule the build checks: each origin's zone of latitude has the area of its share of the sections, each document is a disc of two thirds of its share's area, settled clear of every other inside its zone, and its sections lie on a spiral inside the disc, the first at the centre and the last at the rim. As an exhibit is read the sphere turns to the document that records its figure and lights the pieces its role names.</p>
      </details>
      <noscript><p class="note">The sphere needs a browser that runs scripts.
      The <a class="inlink" href="atlas.html">full index</a> does not.</p></noscript>
    </div>
  </div>
  <div class="exhibits">
  {exhibits()}
  </div>
</div>

{vouch_section()}

{home_scenes.atlas(flat_bands(), len(ATLAS["points"]), md(len(P), "pieces", None, str(len(P))), atlas_facts()["eqMeridian"], icon("go"))}
<section class="band close" aria-labelledby="close-h">
  <div class="shell">
    <h2 id="close-h">{close_term}</h2>
    <p class="close-act"><a class="btn" href="resume.html">Read the resume</a><a href="mailto:{esc(EMAIL)}">{esc(EMAIL)}</a>{"".join(profile_links("", resume=False))}</p>
  </div>
</section>
"""
    return head(f"{SHORT} \u00b7 portfolio",
                f"Alex Rajcoomar, Accounting and Financial Management at Waterloo. "
                f"{preview_hire()} Research, study tools and references: {len(P)} pieces, "
                f"{TOTAL_WORDS:,} words, all of them running.".replace("  ", " "),
                "index.html", extra="\n" + SERIF_PRELOAD + f'<link rel="stylesheet" href="{asset("home.css")}">\n' + opened_ready() + jsonld_site()) + body + foot(hire=False).replace(
                    '</body>', f'<script src="{asset("home.js")}" defer></script>\n</body>')

# The specimen figure shown beside the lead belongs to one particular piece,
# so it is registered against that piece rather than against the slot. Adding
# a new piece at the top of the list used to move the slot without moving the
# figure, which left a caption describing a chart from a different document.
SPECIMEN_OF = {"the-trillion-dollar-vintage": (
    "spec-vintage",
    "Figure lifted from the piece. One vintage on two bases: 1,082 billion dollars as "
    "first reported, 990 billion after an attribution correction the page makes in "
    "public. The fork stays open.")}

def page_research():
    items = [p for p in P if p["surface"] == "independent"]
    iw = sum(p["words"] for p in items)
    n_essay = sum(1 for p in items if p["k"] == "Essay")
    n_ref   = sum(1 for p in items if p["k"] == "Reference")
    n_tool  = sum(1 for p in items if p["k"] == "Tool")
    rows = [shelf_list_head()]
    for k, p in enumerate(items, 1):
        extra = ""
        if p["slug"] in LIFTS:
            fid, rule, note = LIFTS[p["slug"]]
            extra = lifted(fid, rule, p["t"], note, p["url"])
        spec = SPECIMEN_OF.get(p["slug"])
        if spec:
            CAPTIONS.append((spec[1], p["url"]))
            extra += (f'<div class="specimen" id="{spec[0]}"><div class="fig">{fit(spec[0])}</div>'
                      f'<p class="figcap">{esc(spec[1])}</p>{restated_block(SPECS[spec[0]]["svg"], p["url"])}</div>')
        rows.append(shelf_row(k, p, extra, top=max(q["words"] for q in items)))
    rows.append(shelf_subtotal(f"Independent, {len(items)} pieces", items))
    body = f"""<div class="hero tight shell">
  {section_eyebrow("research.html")}
  <h1 class="h1">Research and writing</h1>
  <p class="lede">{len(items)} pieces where the argument is the point. Every one of them started because
  I did not believe a claim, or could not find two jurisdictions held apart properly, and the fastest
  way to find out was to build the thing. None of them was assigned.</p>
{section_guide("research.html")}
</div>
<section class="band shell">
  <div class="sechead">
    <h2>The independent shelf</h2>
    <p class="note">The statement, filtered to the work nobody assigned. Each row carries the piece's own
    declared rule, verbatim from the record, and the figures lifted from four of them. The line under each row is drawn to its word count.</p>
    <span class="count">{len(items)} of {len(P)}</span>
  </div>
  <ol class="index stmt-list">
{chr(10).join(rows)}
  </ol>
</section>
"""
    return head(f"Research and writing \u00b7 {SHORT}",
                f"{len(items)} independent research pieces by Alex Rajcoomar: {n_essay} essays, "
                f"{n_ref} references and {n_tool} tool{'s' if n_tool != 1 else ''}, "
                f"{iw:,} words, every figure carrying its source.",
                "research.html", cls="quiet quiet-research") + body + foot()

def page_tools():
    items = [p for p in P if p["k"] == "Tool"]
    rows = [shelf_list_head()] + [shelf_row(k, p, top=max(q["words"] for q in items)) for k, p in enumerate(items, 1)]
    rows.append(shelf_subtotal(f"Tools, {len(items)} pieces, counted once on their own shelves", items))
    body = f"""<div class="hero tight shell">
  {section_eyebrow("tools.html")}
  <h1 class="h1">Interactive tools</h1>
  <p class="lede">{len(items)} things you use rather than read: drills in accounting, law and economics, cases you mark before
  any test runs, and a laboratory of pattern. {N_PWA} of them install to a phone home screen.</p>
{section_guide("tools.html")}
</div>
<section class="band shell">
  <div class="sechead"><h2>The tools</h2><p class="note">Each opens and runs in the browser. Every tool also stands on the shelf of the course or research that produced it, and every total counts it once. The line under each row is drawn to its word count.</p><span class="count">{len(items)} tools</span></div>
  <ol class="index stmt-list">
{chr(10).join(rows)}
  </ol>
</section>
<section class="band ground">
  <div class="shell">
  <div class="sechead"><h2>Installing one</h2><span class="count">How to</span></div>
  <div class="prose measure">
    <p>On a phone, open the tool and choose <em>Add to Home Screen</em> from the share menu. It gets an
    icon and opens without browser chrome. Progress is stored in that browser only: nothing is
    uploaded, and clearing site data clears the progress with it.</p>
  </div>
  </div>
</section>
"""
    return head(f"Interactive tools \u00b7 {SHORT}",
                f"{len(items)} interactive study tools built by Alex Rajcoomar, {N_PWA} of them installable to a phone home screen.",
                "tools.html", cls="quiet quiet-tools") + body + foot()

# The sentinel admin.html tells the owner to write when a piece has no
# recorded provenance. It is already a whole sentence, so the label would
# read "Built from Not declared on file."; it stands alone instead. This is
# the one branch, not a general strip: everywhere else the field is the
# complement of the label and check 17 holds it to that.
NOT_DECLARED = "Not declared on file."

def built_from_counts(items):
    """From the built_from lines: how many name AI assistance, how many
    declare no source on file. Counted from the field, never typed."""
    n_ai = sum(1 for p in items if "AI assistance" in (p.get("built_from") or ""))
    n_nd = sum(1 for p in items if (p.get("built_from") or "").strip() == NOT_DECLARED)
    return n_ai, n_nd

def page_coursework():
    items = [p for p in P if p["surface"] == "course"]
    n_ai, n_nd = built_from_counts(items)
    rows_c = []
    for c in COURSES:
        cs = [p for p in items if p["c"] == c]
        it = sum(1 for p in cs if p["k"] == "Tool")
        rf = len(cs) - it
        w  = sum(p["words"] for p in cs)
        rows_c.append(f'<tr><th scope="row">{esc(c)}</th><td class="tnum">{it or "&middot;"}</td>'
                      f'<td class="tnum">{rf or "&middot;"}</td><td class="tnum">{len(cs)}</td>'
                      f'<td class="tnum">{w:,}</td></tr>')
    tot_w = sum(p["words"] for p in items)
    tot_i = sum(1 for p in items if p["k"] == "Tool")
    rows_c.append(f'<tr class="grp"><th scope="row">All courses</th><td class="tnum">{tot_i}</td>'
                  f'<td class="tnum">{len(items)-tot_i}</td><td class="tnum">{len(items)}</td>'
                  f'<td class="tnum">{tot_w:,}</td></tr>')
    groups = []
    k = 0
    for c in COURSES:
        cs = [p for p in items if p["c"] == c]
        rows = [shelf_list_head()]
        for p in cs:
            k += 1
            rows.append(shelf_row(k, p, top=max(q["words"] for q in items)))
        rows.append(shelf_subtotal(f"{c}, {len(cs)} piece{'s' if len(cs) != 1 else ''}", cs))
        groups.append(f"""  <details class="cgroup" open>
    <summary class="grouphead"><h3>{esc(c)}</h3>
    <p class="gnote">{len(cs)} piece{'s' if len(cs)!=1 else ''}, {sum(p['words'] for p in cs):,} words.</p>
    <span class="gcount">{len(cs)}</span></summary>
  <ol class="index stmt-list">
{chr(10).join(rows)}
  </ol>
  </details>""")
    body = f"""<div class="hero tight shell">
  {section_eyebrow("coursework.html")}
  <h1 class="h1">Coursework</h1>
  <p class="lede">{len(items)} pieces across {len(COURSES)} courses, each one built while taking the course
  rather than afterwards. Built from my course materials, {n_ai} of the {len(items)} with AI assistance,
  then verified against the course materials; each piece states on its own bar what it was built from,
  and {n_nd} of them declare no source on file. References are organized for retrieval under time pressure,
  not for reading front to back, which is why several of them are deliberately compressed to what fits on a page.</p>
{section_guide("coursework.html")}
</div>
<section class="band ground">
  <div class="shell">
  <div class="sechead"><h2>Coverage</h2><p class="note">What exists per course, counted from the files themselves.</p><span class="count">{len(items)} of {len(P)}</span></div>
  <p class="note measure prose">Word counts exclude the question banks inside the interactive
  tools, because those live in code rather than prose, so the tool-heavy courses read lower than they are.
  The remaining {len(P)-len(items)} pieces are not tied to one course: {N_INDEP} under
  <a href="research.html">research</a> and the {N_PERSONAL} read for
  their own sake in the <a href="library.html#personal">library</a>.</p>
  <div class="pane"><div class="tw"><table class="ctab">
    <thead><tr><th scope="col">Course</th><th scope="col" class="tnum">Interactive</th>
    <th scope="col" class="tnum">References</th><th scope="col" class="tnum">Total</th>
    <th scope="col" class="tnum">Words</th></tr></thead>
    <tbody>{''.join(rows_c)}</tbody>
  </table></div></div>
  </div>
</section>
<section class="band shell">
  <div class="sechead"><h2>By course</h2><p class="note">The statement, filtered to each course, in the order the pieces were published. The line under each row is drawn to its word count.</p><span class="count">{len(COURSES)} courses</span></div>
{chr(10).join(groups)}
</section>
"""
    return head(f"Coursework \u00b7 {SHORT}",
                f"{len(items)} references and trainers across {len(COURSES)} courses, with a coverage table counted from the files.",
                "coursework.html", cls="quiet quiet-coursework") + body + foot()

PROFILE_ORDER = ["independent", "course", "personal"]
PROFILE_H = 40          # the drawing's height in its own units: the tallest piece's bar
PROFILE_PITCH = 10      # one slot per piece, the same on every row
PROFILE_BAR = 8         # the bar inside its slot; the rest is the gap


def profile_marks():
    """The Work page's profile, as numbers: for each origin, its pieces in
    shelf order, and for each piece the height its bar is drawn at. One
    scale for every row, the corpus's longest piece at the full height, so
    a long piece and a busy shelf read differently. Check 52 recomputes
    this from content/pieces.json and the measured counts and reads the
    drawing back against it."""
    top = max((p["words"] for p in P), default=0) or 1
    rows = []
    for key in PROFILE_ORDER:
        items = [p for p in P if p["surface"] == key]
        if items:
            rows.append((key, [(p, round(PROFILE_H * p["words"] / top, 2)) for p in items]))
    return rows, top


def origin_profile():
    """Each origin as a row of bars, one per piece in shelf order, the bar's
    height its measured words on the common scale. Under every bar a tick
    stands for the piece whatever its length, so a tool with few words is
    still counted. Each bar carries the piece's name and words as its title;
    the count at the right is the row's own."""
    rows, top = profile_marks()
    if not rows:
        return ""
    slots = max(len(ms) for _, ms in rows)
    w = slots * PROFILE_PITCH
    out = []
    for key, ms in rows:
        bars = []
        for i, (p, h) in enumerate(ms):
            x = i * PROFILE_PITCH
            bars.append(f'<g data-slug="{esc(p["slug"])}" data-w="{p["words"]}"><title>{esc(p["t"])}, '
                        f'{p["words"]:,} words</title>'
                        f'<rect class="op-tick" x="{x}" y="{PROFILE_H + 2}" width="{PROFILE_BAR}" height="2"/>'
                        f'<rect class="op-bar" x="{x}" y="{PROFILE_H - h:g}" width="{PROFILE_BAR}" height="{h:g}"/></g>')
        label = SURF_LABEL[key]
        out.append(f'    <div class="op-row op-{key}">\n'
                   f'      <a class="op-n" href="#{key}">{label}</a>\n'
                   f'      <svg class="op-bars" viewBox="0 0 {w} {PROFILE_H + 4}" preserveAspectRatio="none" role="img" '
                   f'aria-label="{label}: {len(ms)} pieces in shelf order, each bar its measured words on one scale">'
                   f'<rect class="op-base" x="0" y="{PROFILE_H + 1}" width="{w}" height="0.5"/>{"".join(bars)}</svg>\n'
                   f'      <span class="op-c">{len(ms)}</span>\n'
                   f'    </div>')
    return ('  <figure class="oprof" id="profile">\n'
            '    <figcaption class="op-cap"><span>Pieces</span> <span>Height by word count</span></figcaption>\n'
            + "\n".join(out) + "\n  </figure>")


def page_library():
    order = PROFILE_ORDER
    notes = {
      "independent": "Chosen, scoped and finished without a course asking for it.",
      "course": "Built while taking the course, for the assessment that was coming.",
      "personal": "Read and written for its own sake.",
    }
    k = 0; blocks = []
    edges = ATLAS.get("edges") or ()
    leads = weave.leads(edges, P)
    for key in order:
        items = [p for p in P if p["surface"] == key]
        if not items: continue
        rows = [shelf_list_head(fp=True)]
        for p in items:
            k += 1
            rows.append(shelf_row(k, p, fp=True, top=max(q["words"] for q in P), to=leads.get(p["slug"], ())))
        rows.append(shelf_subtotal(f"{SURF_LABEL[key]}, {len(items)} pieces", items, fp=True))
        blocks.append(f"""  <section class="lgroup shelf" data-group="{key}" id="{key}">
    <div class="grouphead"><h2>{SURF_LABEL[key]}</h2>
      <p class="gnote">{esc(notes[key])}</p>
      <span class="gcount">{len(items)} pieces{weave.group_count(weave.within(edges, items), cn)}</span></div>
    <ol class="index stmt-list stmt-fig">
{chr(10).join(rows)}
    </ol>
  </section>""")

    # The standing readout, one line under the filters. At rest it is the whole statement, which is
    # what a reader with scripts off keeps; the filters recompute it from the
    # rows they are already walking, so a narrowed shelf always shows its own
    # share of the corpus rather than leaving the reader to guess it.
    denom = f"""  <aside class="denom" aria-labelledby="denom-h">
    <h2 id="denom-h" class="denom-h">Showing</h2>
    <dl class="denom-l">
      <div><dt>pieces</dt><dd><b data-d="n">{len(P)}</b><span data-of="n"></span></dd></div>
    </dl>
{weave.key(len(edges), cn)}
  </aside>"""
    body = f"""<div class="hero tight shell work-hero">
  {kick("Work", "")}
  <div class="work-head">
  <div>
  <h1 class="h1">Every piece, <em>in one list.</em></h1>
  <p class="lede">{ST["independent"]["n"]} I set myself, {ST["course"]["n"]} made for courses and {ST["personal"]["n"]} for their own sake.
  Search or filter the list, or start with the <a href="selected.html">{len(featured_pieces())} selected pieces</a>.
  The <a href="colophon.html">notes</a> say how each column is counted, and the line under each row is drawn to its word count.</p>
  </div>
{origin_profile()}
  </div>
</div>
<section class="shell stack-end">
{work_by_role("library.html")}
  <div class="tools-bar">
    <label class="sr" for="q">Search the library</label>
    <input id="q" type="search" placeholder="Search {len(P)} pieces" autocomplete="off" spellcheck="false">
    <div class="chipset" id="chips" role="group" aria-label="Filter by kind">
      <button class="chip" type="button" data-f="all" aria-pressed="true">All</button>
      <button class="chip" type="button" data-f="essay" aria-pressed="false">Essays</button>
      <button class="chip" type="button" data-f="tool" aria-pressed="false">Tools</button>
      <button class="chip" type="button" data-f="reference" aria-pressed="false">References</button>
    </div>
    <div class="chipset" id="chips-surface" role="group" aria-label="Filter by what asked for the work">
      <button class="chip" type="button" data-f="all" aria-pressed="true">Any origin</button>
      <button class="chip" type="button" data-f="independent" aria-pressed="false">Independent</button>
      <button class="chip" type="button" data-f="course" aria-pressed="false">Coursework</button>
      <button class="chip" type="button" data-f="personal" aria-pressed="false">Personal</button>
    </div>
    <div class="sortset">
      <label class="sr" for="sort">Order</label>
      <select id="sort">
        <option value="default">Grouped, as published</option>
        <option value="long">Longest first</option>
        <option value="short">Shortest first</option>
        <option value="figs">Most figures</option>
        <option value="az">A to Z</option>
      </select>
    </div>
  </div>
{denom}
  <p class="resultnote" id="resultnote" role="status">Showing all {len(P)} pieces.</p>
{chr(10).join(blocks)}
  <p class="resultnote" id="noresults" hidden>Nothing matches that. Try a shorter word, or a course code.</p>
</section>
"""
    return head(f"Work \u00b7 {SHORT}",
                f"All {len(P)} pieces by Alex Rajcoomar as one statement of work: measured words, figures and tables on every row, split by origin.",
                "library.html", cls="shelf-page") + body + foot()

def phone_link(css=""):
    """The number as a link a phone can dial, or nothing when none is recorded."""
    if not PHONE:
        return ""
    digits = re.sub(r"\D", "", PHONE)
    dial = "+" + (digits if len(digits) == 11 else "1" + digits)
    return f'<a{f" class={chr(34)}{css}{chr(34)}" if css else ""} href="tel:{dial}">{esc(PHONE)}</a>'


def profile_links(css="inlink", resume=True):
    """The optional recruiter links, each rendered only where a value
    exists in pieces.json's site block."""
    out = []
    if LINKEDIN:
        out.append(f'<a class="{css}" href="{esc(LINKEDIN)}">LinkedIn</a>')
    if GITHUB:
        out.append(f'<a class="{css}" href="{esc(GITHUB)}">GitHub</a>')
    # an external resume when one is recorded, and otherwise the page this
    # build writes, which is always current because it is generated. The
    # resume's own contact line asks for it off: a link to the page you are
    # reading is furniture, not a link.
    if resume:
        out.append(f'<a class="{css}" href="{esc(RESUME) if RESUME else "resume.html"}">Resume</a>')
    return out


# The four things the portfolio demonstrates. The paragraphs are the owner's,
# moved here unchanged so the blocks can be generated with their evidence
# attached; content/capabilities.json says which pieces evidence which.
CAP_BLOCKS = [
    ("evidence", "Evidence discipline",
     "<p>Every figure carries the provenance tag it was published under. "
     "Derived numbers are labelled as derived. Two sources that disagree are reported separately instead of "
     "averaged. One essay reaches a negative result and reports it as one, and the largest piece corrects its "
     "own arithmetic in public where a later attribution changed the base.</p>"),
    ("reporting", "Financial reporting",
     "<p>Intermediate financial accounting under IFRS, worked to the entry "
     "rather than the summary: revenue recognition through the five-step model, a journal entry reference "
     "built for retrieval under time pressure, and a coverage audit that records what is still missing.</p>"),
    ("canadian", "Canadian tax and law, kept Canadian",
     "<p>Co-op work preparing Canadian tax "
     "returns, and a primer that holds the Canadian and American legal positions apart at every point they "
     "diverge instead of blending them. The valuation takes the same discipline to a public issuer: capital "
     "cost allowance computed from the Income Tax Regulations in force rather than proxied by book "
     "depreciation, on statements obtained from SEDAR+ and checked figure by figure against the pages "
     "cited, with the non-Canadian segment carved out because the deduction is Canadian.</p>"),
    ("building", "Building the thing", None),
]


def atlas_stage_order():
    """The Atlas's labels in the order atlas.labels() writes them, read from
    that function's own source so the about page can link a label by its
    place without building the Atlas's facts a second time. Check 52 holds
    the link to the plate atlas.html carries under that number."""
    import inspect
    return re.findall(r'"stage":\s*"(\w+)"', inspect.getsource(atlas_mod.labels))


def print_groups():
    """The titles of every piece in the order the print sets them: independent
    work, then personal, then coursework."""
    return [[(p["t"], p["url"], kind) for p in P if p["surface"] == surface]
            for surface, kind in (("independent", "ind"), ("personal", "per"), ("course", "cou"))]


def print_view():
    """The about page's mark: a fingerprint whose ridges are the titles of
    every piece, each set once, independent work nearest the core. The drawing
    is for a pointer; the same pieces stand as a list on the Work page, which
    the note beside it links, so nothing is reached only by reading a curve."""
    drawn, _n, _d = titleprint.svg(print_groups(), esc)
    # on a phone the letters would be seven pixels high, so there the same
    # print is drawn without them, one stroke to a piece, and says so
    kind = {url: k for group in print_groups() for _t, url, k in group}
    bare = titleprint.blind(print_groups(), lambda url: "fpk-" + kind[url])
    return f'  <div class="print" id="print">{drawn}{bare}</div>'


def print_answers():
    """Which pieces stand behind a row of the short version, from what the
    records already hold and nothing else: the course a piece was made for,
    and the pieces the Tax role names. A row with no such record lights
    nothing. Returns, row by row, (the row's label, a key, the urls, the
    caption's own words after its two figures)."""
    tax = next((r for r in LENSES if r["id"] == "tax"), None)
    tax_urls = {p["url"] for p in lens_pieces(tax)} if tax else set()
    afm = {p["url"] for p in P if (p.get("c") or "").startswith("AFM ")}
    afm291 = {p["url"] for p in P if p.get("c") == "AFM 291"}
    return [("Program", "p", afm, "were made for AFM courses."),
            ("Co-op", "c", tax_urls, "carry the Tax role."),
            ("Focus", "f", afm291 | tax_urls, "come from the financial reporting course, AFM 291, or carry the Tax role.")]


def print_beside():
    """The print again beside the short version, without its letters, one
    stroke to a piece. As the reader comes down the rows, the strokes for the
    row being read take the accent (site.js). The page as written shows the
    last of them, which is what a reader without scripts, or who asked for
    less motion, keeps; a screen reader is given all three at once."""
    rows = print_answers()
    svg = titleprint.blind(print_groups(),
                           lambda url: " ".join("fpb-" + k for _l, k, urls, _w in rows if url in urls))
    said = " ".join("%s: %d of %d %s" % (label, len(urls), len(P), words) for label, _k, urls, words in rows)
    _label, key, urls, words = rows[-1]
    data = "".join(' data-%s="%d|%s|%s"' % (k, len(u), esc(w), esc(l)) for l, k, u, w in rows)
    return (f'  <figure class="fpbeside" data-show="{key}" data-all="{len(P)}"{data}>\n'
            f'    {svg}\n'
            f'    <figcaption aria-hidden="true"><b>{len(urls)}</b> <span>of {len(P)} pieces {esc(words)}</span></figcaption>\n'
            f'    <p class="sr">The print above, one stroke to a piece. {esc(said)}</p>\n'
            f'  </figure>')


def page_about():
    # the fourth paragraph counts this build's own pages, tools and figures, so
    # it is written here rather than in the constant beside the other three
    built = ("<p>HTML, CSS and JavaScript across %d pages and %d interactive tools, "
             "%d of them installable. %d figures, drawn as SVG in the page, so they show with "
             "JavaScript off. No framework, no build step on the reader's side, accessible in light and "
             "dark, and it prints.</p>" % (len(P), N_TOOLS, N_PWA, TOTAL_FIGS))
    caps_html = "\n".join(
        cap_block(i, cid, title, prose if prose is not None else built)
        for i, (cid, title, prose) in enumerate(CAP_BLOCKS, 1))
    gt = figs.group_totals()
    afm = [p for p in P if p["c"] == "AFM 291"]
    # Optional recruiter rows: absent values render nothing at all, so the
    # section carries no empty shelves while the owner has not filled them.
    seek_bits = []
    if COOP_TERM:
        seek_bits.append(f'<div><dt>Seeking</dt><dd>{esc(COOP_TERM)}</dd></div>')
    if GRAD_YEAR:
        seek_bits.append(f'<div><dt>Graduation</dt><dd class="tnum">{esc(GRAD_YEAR)}</dd></div>')
    if profile_links(resume=False):
        seek_bits.append('<div><dt>Profiles</dt><dd>'
                         + ' &middot; '.join(profile_links(resume=False)) + '</dd></div>')
    recruit_rows = ("\n    " + "\n    ".join(seek_bits)) if seek_bits else ""
    body = f"""<div class="hero tight shell about-dossier">
  {kick("About", "")}
  <div class="about-top">
  <div class="about-lead">
  <div class="namerow about-identity">
    <h1 class="h1" id="author">{esc(SHORT)}</h1>
    <div class="affil about-affiliation">
      <img class="affil-logo about-logo" src="uw-logo.png" alt="University of Waterloo"
        width="280" height="67" decoding="async">
      <span class="affil-school">School of Accounting and Finance</span>
    </div>
  </div>
  <p class="lede about-bio">Alex, {(esc(STANDING) + ", ") if STANDING else ""}an Accounting and Financial Management
  student in the Analytics stream at the University of Waterloo. I build the thing I need, then leave it
  running here.</p>
  <p class="print-note"><span class="pn-set">The print is set in the titles of all {len(P)} pieces, each used once</span><span class="pn-bare">Each line of the print is one of the {len(P)} pieces, about as long as its title</span>: independent work at the core,
  coursework toward the edge. <a href="library.html">Read them as a list</a></p>
  </div>
{print_view()}
  </div>
</div>

<section class="band about-facts">
  <div class="shell">
  <h2>The short version</h2>
  <dl class="facts-l">
    <div><dt>Full name</dt><dd>{esc(NAME)}</dd></div>
    <div><dt>Program</dt><dd>Accounting and Financial Management, Analytics stream, University of Waterloo.</dd></div>
    <div><dt>Co-op</dt><dd>Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files. Prepared T1 personal returns in the 2026 filing season. Interested in T2 corporate returns next.</dd></div>
    <div><dt>Focus</dt><dd>Financial reporting under IFRS and ASPE, Canadian tax, and the analytics side of accounting.</dd></div>
    <div><dt>Standing interests</dt><dd>The science of learning, judgment under uncertainty, and capital cycles. Outside coursework, AI in medicine and commercial spaceflight.</dd></div>{recruit_rows}
    {now_line()}
    <div><dt>Contact</dt><dd><a class="inlink" href="mailto:{EMAIL}">{EMAIL}</a>{(" &middot; " + phone_link("inlink")) if PHONE else ""}</dd></div>
  </dl>
{print_beside()}
  </div>
</section>

<section class="band shell">
  <div class="sechead">
    <h2>What this portfolio demonstrates</h2>
  </div>
  <div class="caps about-capabilities">
{caps_html}
  </div>
  <p class="capnote">The paragraphs are the claim, and under each one is the work that evidences it.
  There are no levels here and no self-ratings, because neither could be checked.</p>
</section>

<section class="band about-why">
  <div class="shell">
  <div class="sechead"><h2>Why the site exists</h2></div>
  <div class="prose measure">
    <p>Most of what I build starts as a problem I have: a course that will not stay in my head, a claim
    I do not believe, a process I keep repeating by hand. The output is usually an interactive
    document, because a diagram you can interrogate beats a paragraph you can skim. Rather than let
    those sit in a downloads folder, they live here, running, where anyone can use them.</p>

    <p>Two things are worth separating. One course, AFM 291, has been rebuilt here end to end:
    {len(afm)} pieces, every chapter running the same structure so a topic can be found the same way
    twice. Alongside it sit {ST['independent']['n']} pieces of research nobody assigned.</p>

    <h3>How the work is organized</h3>
    <ul>
      <li><strong>Research and writing</strong> holds the pieces where the argument is the point, plus
      the method work on how the rest gets built and audited.</li>
      <li><strong>Coursework</strong> groups every reference and trainer by the course it was built
      for, with a coverage table showing what exists and what does not.</li>
      <li><strong>Interactive tools</strong> are the things you use rather than read. {N_PWA} install to a
      phone home screen.</li>
    </ul>

    <h3>A note on the material</h3>
    <p>These are my own artifacts, made for my own use. They are not course materials,
    not official solutions, and not a substitute for the standards themselves. Where a figure or a
    rule matters, check the primary source: the CPA Canada Handbook, the Income Tax Act, or the CRA.</p>

    <p class="plate-nav"><a class="pbtn pbtn-go" href="colophon.html">How this site is built, and how it counts <span aria-hidden="true">&#8594;</span></a>
    <a class="pbtn" href="library.html">The full library <span aria-hidden="true">&#8594;</span></a></p>
  </div>
  </div>
</section>
"""
    return head(f"About · {SHORT}",
                ("Alex Rajcoomar, Accounting and Financial Management student in the Analytics stream at the "
                 "University of Waterloo. " + preview_hire()).strip(),
                "about.html", extra="\n" + jsonld_person(), cls="about-page") + body + foot()

# One selection rule for the full-offline copy, stated once: the colophon's
# "about N MB" and the manifest the service worker reads were two copies of
# this logic evaluated at different points in the build, which is how they
# could drift. The skip set also keeps repo documentation out of a reader's
# phone: the handoff notes and the README serve the repository, not an
# offline reader (mscore.py stays: a piece ships it on purpose).
OFFLINE_EXT  = (".html", ".css", ".js", ".woff2", ".webmanifest",
                ".pdf", ".md", ".csv", ".py", ".png")
OFFLINE_SKIP = {"og-card.png", "sw.js", "admin.html", "404.html",
                "HANDOFF.md", "README.md"}

# The editor is hand-maintained and the build never writes it: not a
# generated page, not a piece, not a file any pass rewrites. Every pass that
# walks the tree skips the names here; check 33 holds each file
# byte-identical to the bytes the build started from, and main() puts those
# bytes back should anything still have written it. The snapshot is taken
# at import, before any pass runs.
PROTECTED = ("admin.html",)
_PROTECTED_BYTES = {}
for _f in PROTECTED:
    _pp = os.path.join(OUT, _f)
    _PROTECTED_BYTES[_f] = open(_pp, "rb").read() if os.path.exists(_pp) else None

# Search Console's verification file. The bytes are the token and nothing
# else, so this is not a page: a pass that injects navigation would destroy
# the token, and a check that expects a document would refuse the build.
# The site root is the repository root, which is where the fetch looks.
VERIFICATION = frozenset({"googlec5e9495193e427b6.html"})
_VERIFICATION_BYTES = {}
for _f in VERIFICATION:
    _vp = os.path.join(OUT, _f)
    _VERIFICATION_BYTES[_f] = open(_vp, "rb").read() if os.path.exists(_vp) else None

def offline_files():
    root = [f for f in os.listdir(OUT)
            if f.endswith(OFFLINE_EXT) and f not in OFFLINE_SKIP
            and f not in VERIFICATION
            and os.path.isfile(os.path.join(OUT, f))]
    # the self-hosted typefaces the pieces load, so an offline copy renders them
    fdir = os.path.join(OUT, "fonts")
    fonts = ["fonts/" + f for f in os.listdir(fdir)] if os.path.isdir(fdir) else []
    return sorted(root + [f for f in fonts if f.endswith((".woff2", ".json", ".txt"))])

def pass_sentence():
    """One passage about the edit of the pieces, from content/ledger.json: how
    many pieces read differently from their record, how many differ in styling
    only, how many match it. The classes are recomputed from the files on every
    build (check 16), so this cannot be typed or go stale. A piece whose changed
    content was accepted matches its renewed record, which is why the sentence
    speaks of the record and not of what was edited."""
    sm = (LEDGER.get("summary") or {})
    ps = (LEDGER.get("pass") or {})
    if not sm or not ps.get("started"):
        return ""
    try:
        d = datetime.date.fromisoformat(ps["started"])
        started = f"{d.day} {d.strftime('%B')} {d.year}"
    except ValueError:
        started = ps["started"]
    return (f'<p id="pass">The editing of the pieces that began on {esc(started)} was carried out by an AI '
            f'assistant under a check that holds every numeral, citation, provenance label, anchor and '
            f'result sentence of every piece to a record. When a change to what a piece says is accepted, '
            f'its record is renewed. Of the {sm["pieces"]} pieces, {sm["copy"]} now read differently from '
            f'their record, {sm["styling"]} differ from it in styling only, {sm["untouched"]} match it, and '
            f'{sm["new"]} were added since the editing began. The ledger of the changes '
            f'is <code>content/ledger.json</code>.</p>')

def _register_sentence(summary):
    if not summary:
        return "This build's register is not yet settled."
    return (f"This build: {summary['rows']} claims, {summary['held']} held, {summary['untested']} untested, "
            f"{summary['open']} not yet measured, {summary['asserted']} asserted with no check, {summary['failed']} failed.")


def limits_block():
    """What the edit of the pieces got wrong and what it did not do, from its
    own notes. Absent when there are no notes."""
    flaws = [x for x in (LEDGER_NOTES.get("flaws") or []) if isinstance(x, str)]
    undone = [x for x in (LEDGER_NOTES.get("not_done") or []) if isinstance(x, str)]
    if not flaws and not undone:
        return ""
    ps = LEDGER_NOTES.get("pass") or {}
    when = ps.get("started", "")
    try:
        d = datetime.date.fromisoformat(when)
        when = f"{d.day} {d.strftime('%B')} {d.year}"
    except ValueError:
        pass
    li = lambda xs: "".join(f"<li>{esc(x)}</li>" for x in xs)
    return f"""<section class="band colo ground limits" id="limits">
  <div class="shell">
  <div class="sechead"><h2>What the editing got wrong, and what it left undone</h2><span class="count">{len(flaws) + len(undone)} notes</span></div>
  <div class="prose measure">
    <p>The AI-assisted editing of the pieces that began on {esc(when)} kept its own account of its
    mistakes and omissions in <code>build/ledger-notes.json</code>. A site that scores its own claims
    should also print what it knows is wrong with itself, so the notes are here, reworded for a reader,
    rather than in a file you would have to know to open. The numbers in them were counted when each
    note was made; this build prints them and does not recompute them.</p>
    <h3>Got wrong</h3>
    <ol>{li(flaws)}</ol>
    <h3>Left undone</h3>
    <ol>{li(undone)}</ol>
  </div>
  </div>
</section>
"""

def _extra_defs():
    """The three terms the colophon defines that no counted number carries:
    the density band, the limits of the counting, and the origin split. Held
    in the same rule-then-edges shape as DEFS so the whole list renders one
    way, and carried here rather than in DEFS because a number cannot be
    counted under them. The text is HTML rather than escaped, because two of
    the three name their values in bold."""
    tool_words = [p["words"] for p in P if p["k"] == "Tool"]
    return [
        (None, "Density",
         "Figures plus tables per thousand words. Under 1.0 is <b>Prose</b>, 1.0 to 3.0 is "
         "<b>Mixed</b>, 3.0 and above is <b>Dense</b>.",
         "Documents under 400 words carry no label, because the ratio is unstable at that length. "
         "It is a rough signal of what the page will feel like, not a quality measure: a dense page "
         "is not a better page."),
        (None, "Where the counts stop",
         f"The interactive tools read as {min(tool_words)} to {max(tool_words)} words and are "
         "genuinely much larger than that: their question banks are held in code.",
         f"The {WPM} words per minute behind the reading time is a middle estimate for careful "
         "reading of technical prose; a skim is faster and a first pass through a figure-heavy "
         "section is slower. The instrument threshold is applied to what a page renders, not to "
         f"what I would like it to be, and it is why the {N_TOOLS} interactive tools carry no "
         "reading time at any length."),
        (None, "Independent, coursework, personal",
         "<b>Independent</b> means I chose the question, scoped it and finished it without a course "
         "asking for it. <b>Coursework</b> means it was built while taking the course, for the "
         "assessment that was coming. <b>Personal</b> means read and written for its own sake, with "
         "no claim on either.",
         "The split is mine. Anything built as study material for a course is filed as coursework even "
         "where the question was my own. The Chip Ledger and The Potter Ledger were begun during a course "
         "but are my own research, so they are filed as independent, and each page says so."),
    ]


def colo_defs():
    """Every term the colophon defines, in one list: the six a counted number
    can be measured under, then the three it cannot."""
    return [(d[0], d[1], esc(d[2]), esc(d[3])) for d in DEFS] + _extra_defs()


def defs_html():
    """The definitions list: one visible rule per term, with the edge cases
    folded into a native disclosure under it. The fold is markup, not script,
    so the whole definition is in the page with scripts off, in print and to a
    reader who never opens it, and the site's own word count already includes
    collapsed text for exactly that reason."""
    out = []
    for did, term, rule, edges in colo_defs():
        anchor = f' id="def-{did}"' if did else ""
        fold = ("" if not edges else
                f'\n        <details class="defx"><summary>Edge cases</summary>'
                f'<div class="defxb">{edges}</div></details>')
        out.append(f'      <dt{anchor}>{esc(term)}</dt>\n      <dd>{rule}{fold}</dd>')
    return "\n".join(out)

# What build/measure.js writes for every document it opens. Read from the
# record rather than listed here, so a fifth measurement would show up in the
# chain the first time it was recorded instead of the first time someone
# remembered to add it.
def measured_keys():
    for rec in METRICS.values():
        if isinstance(rec, dict) and rec:
            return sorted(rec.keys())
    return []

# The two figures the build works out from the counted ones. Named here
# because they are arithmetic in this file, not entries in the record.
DERIVED_KEYS = ("reading time", "density")


def measure_chain():
    """The pipeline behind every counted number, drawn: the declared entry,
    the published file, the browser that opens it, the split between what is
    counted and what is worked out from the counts, the record, and the pages.
    Every node names a real file or a real script, and the two counts on the
    branch are read from the record on this build. Static: the drawing holds
    no state and carries no listener."""
    n_pieces, n_docs = len(P), len(METRICS)
    n_counted, n_derived = len(measured_keys()), len(DERIVED_KEYS)

    def box(y, h, title, sub, cls="mc-b"):
        return (f'<rect class="{cls}" x="14" y="{y}" width="244" height="{h}"/>'
                f'<text class="mc-t" x="26" y="{y + 16}">{title}</text>'
                f'<text class="mc-s" x="26" y="{y + 30}">{sub}</text>')

    def arrow(y1, y2, x=136):
        return (f'<line class="mc-l" x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 6}"/>'
                f'<path class="mc-h" d="M{x - 3.5} {y2 - 6} L{x} {y2} L{x + 3.5} {y2 - 6} Z"/>')

    parts = [
        box(4, 38, "content/pieces.json", f"{n_pieces} declared entries"),
        arrow(42, 56),
        box(56, 38, "the file as published", f"{n_docs} documents measured"),
        arrow(94, 108),
        box(108, 38, "build/measure.js", "opened in headless Chromium"),
        arrow(146, 160),
        # the one branch: what the browser counts, and what this file works out
        f'<line class="mc-l" x1="136" y1="160" x2="136" y2="168"/>'
        f'<line class="mc-l" x1="72" y1="168" x2="200" y2="168"/>'
        f'<line class="mc-l" x1="72" y1="168" x2="72" y2="174"/>'
        f'<path class="mc-h" d="M68.5 174 L72 180 L75.5 174 Z"/>'
        f'<line class="mc-l" x1="200" y1="168" x2="200" y2="174"/>'
        f'<path class="mc-h" d="M196.5 174 L200 180 L203.5 174 Z"/>',
        f'<rect class="mc-b" x="14" y="180" width="116" height="40"/>'
        f'<text class="mc-t" x="24" y="196">counted</text>'
        f'<text class="mc-s" x="24" y="210">{n_counted} per document</text>',
        f'<rect class="mc-b mc-d" x="142" y="180" width="116" height="40"/>'
        f'<text class="mc-t" x="152" y="196">derived</text>'
        f'<text class="mc-s" x="152" y="210">{n_derived} from those</text>',
        f'<line class="mc-l" x1="72" y1="220" x2="72" y2="230"/>'
        f'<line class="mc-l" x1="200" y1="220" x2="200" y2="230"/>'
        f'<line class="mc-l" x1="72" y1="230" x2="200" y2="230"/>',
        arrow(230, 246),
        box(246, 38, "content/metrics.json", "the record every total reads"),
        arrow(284, 298),
        box(298, 38, "every counted number", "on every page of this site"),
    ]
    label = (f"The measurement chain: {n_pieces} declared entries in content/pieces.json, "
             f"{n_docs} documents measured as published, opened by build/measure.js in headless "
             f"Chromium, which counts {n_counted} quantities per document and derives "
             f"{n_derived} more from them, written to content/metrics.json, which every counted "
             "number on the site is read from.")
    return (f'<svg class="mchain" viewBox="0 0 272 340" role="img" aria-label="{esc(label)}">'
            + "".join(parts) + "</svg>")


def marks_block():
    """The colophon's account of the marks: the three brand marks and what each
    stands for, the six verification glyphs and what each one asserts, the seal,
    the rule that decides what a surface may draw, the dimensions the drawings
    are read at, and what the sheet that came with them claims against what the
    files carry. Every number here is read from content/marks on this build."""
    F = marks_mod.facts()
    A = marks_mod.audit()
    G = marks_mod.glyph_facts()
    SL = marks_mod.seal_facts()
    FP = fingerprint.facts()
    FC = fingerprint_coverage()
    CO = marks_mod.callouts()
    V = F["variants"]
    # a mark whose file is missing has no reading; check 34 refuses the build
    # over that, and this page says so rather than falling over first
    thin = min([v["thinnest_px"] for v in V.values() if v["thinnest_px"]] or [0])

    def srow(lbl, mark, cell, scale, px, tpx):
        return ('<tr><th scope="row">{}</th><td>{}</td><td class="tnum">{}</td>'
                '<td class="tnum">{:g}</td><td class="tnum">{:g}</td>'
                '<td class="tnum">{}</td></tr>').format(
                    esc(lbl), esc(mark), esc(cell), scale, px,
                    ("%.2f" % tpx) if tpx else "not drawn")

    def share(drawn, of):
        return "%d of %d" % (drawn, of)

    rows = "".join(
        srow(lbl, V[k]["mark"], share(V[k]["drawn"], V[k]["of"]), V[k]["scale"], V[k]["px"],
             V[k]["thinnest_px"])
        for k, lbl in (("favicon", "The tab icon"),
                       ("controls", "The tests of controls"),
                       ("card", "The link-preview card")))
    # the figure is generated rather than reduced from a file, so its cell
    # counts what the statement's figures draw between them
    rows += srow("The figure on every statement row", "fingerprint",
                 "%s across %d figures" % (format(FC["elements"], ","), FC["pieces"]),
                 FP["places"]["row"]["scale"], FP["places"]["row"]["px"],
                 FP["places"]["row"]["thinnest_px"])

    grows = "".join(
        '<tr><th scope="row"><span class="glcell">{}{}</span></th><td>{}</td>'
        '<td class="tnum">{}</td><td class="tnum">{:g}</td><td class="tnum">{}</td></tr>'.format(
            marks_mod.glyph_svg(k, "head"), esc(g["label"]), esc(g["means"]),
            g["elements"], g["stroke"],
            " and ".join("%.2f" % v for v in sorted(G["rendered"].values())))
        for k, g in G["glyphs"].items())

    crows = "".join(
        '<tr><th scope="row" class="tnum">{}</th><td>{}</td><td class="tnum">{}</td>'
        '<td>{}</td><td>{}</td></tr>'.format(
            esc(c["label"]), esc(c["mark"]), esc(c["coords"]), esc(c["from"]), esc(c["check"]))
        for c in CO)

    frows = "".join('<tr><th scope="row">{}</th><td>{}</td></tr>'.format(esc(a), esc(b))
                    for a, b in fingerprint.RULES)
    seal_p = ("" if SL.get("missing") else
              f"""<p>The seal is the same discipline closed into a medallion: the monogram at its centre, a type
    band on a real arc, and a calibration band of {SL['stations']} stations exactly {SL['step']:g} degrees apart,
    {SL['ticks']} of them fine ticks, {SL['cardinals']} cardinal rules, and the north station left to the observer
    rather than drawn as a tick. The sheet intends divisions every {SL['step']:g} degrees for the polar datum and that
    file carries them every 45; this one carries them every {SL['step']:g}. Its innermost ring is
    {marks_mod.SEAL_DROP:g} units and could not hold an edge at the size it was drawn for, so a drawing of it keeps
    {SL['drawn']} of its {SL['elements']} elements. The build still checks the file, and no page shows it.</p>""")

    return f"""
<section class="band colo ground" id="marks">
  <div class="shell">
  <div class="sechead"><h2>The marks, the glyphs and the seal</h2>
    <span class="count">{F['elements'] + G['elements'] + SL.get('elements', 0)} elements in {len(F['marks']) + G['n'] + (0 if SL.get('missing') else 1)} files</span></div>
  <div class="prose measure">
    <p>The identity is drawn rather than typed: a monogram whose A and R stand on one vertical datum, in the
    tab icon of every page and on the link-preview card a pasted link shows. The header carries the name in
    type and no mark. The delta heads the
    tests of controls because its own sequence is that page's: evidence, a change, a verified datum, a ledger
    record. The polar datum is this site's own sphere abstracted, and the filled node at its north pole is the
    author's mark among the {format(len(ATLAS['points']), ',')} on that sphere. The Atlas draws the sphere itself,
    so the datum is kept in the files and no page shows it.</p>
    <p>A stroke renders at its width times the size it is drawn, over the {F['grid']} unit grid the marks are
    authored on, so a line thinner than one device pixel cannot hold an edge. Each surface therefore draws
    only what it can hold and multiplies every stroke it keeps by one factor. The thinnest line any surface
    draws measures {thin:.2f} device pixels. The link-preview card holds a floor of its own,
    {V['card']['floor_px']:g} device pixels, because whatever shows a card shows it at well under the size it
    is drawn. Nothing is resized by the stylesheet, because a mark scaled after
    the fact would be a mark whose arithmetic was done for another size.</p>
    {seal_p}
  </div>
  <div class="tw"><table class="ctab">
    <caption>What each surface draws, from which mark, how much of it, and how thin its finest line ends up.
    The figure on a row has no file to draw a share of, so its count is what the whole statement's figures draw between them.</caption>
    <thead><tr><th scope="col">Surface</th><th scope="col">Mark</th><th scope="col">Elements</th>
    <th scope="col">Stroke factor</th><th scope="col">Drawn at</th><th scope="col">Thinnest line</th></tr></thead>
    <tbody>{rows}</tbody>
  </table></div>
  <div class="prose measure">
    <p>Six further glyphs carry the state of a claim rather than the identity of the site. They are authored on
    a {G['grid']} unit grid at stroke {G['stroke']:g}, which renders at
    {" and ".join("%.2f" % v for v in sorted(G['rendered'].values()))} device pixels at the two sizes this site
    draws them, so unlike the brand marks they need no factor at all. They head the columns of the whole
    statement, and they say what a column is before a reader has read a single number in it.</p>
  </div>
  <div class="tw"><table class="ctab">
    <caption>The six verification glyphs, what each one asserts, and what its authored stroke renders as.</caption>
    <thead><tr><th scope="col">Glyph</th><th scope="col">What it asserts</th><th scope="col">Elements</th>
    <th scope="col">Stroke</th><th scope="col">Renders at</th></tr></thead>
    <tbody>{grows}</tbody>
  </table></div>
  <div class="prose measure">
    <p>Every row of the whole statement also carries a figure of its own document, built from four values this
    build measured: the outer radius from the word count, one calibration ray per table, one node per figure,
    and one chord per recorded link between that document and another on this site. There is no random source
    anywhere in it, so the same document draws the same figure on every build, and a figure that changes means
    one of those four values changed.</p>
    <p>A layer is drawn only where its value is, and one of them is thin on the ground: of the {FC['pieces']} figures,
    {FC['rays']} carry rays and {FC['nodes']} carry nodes, {FC['links']} belong to a document with a recorded link, and
    {FC['chords']} draw a chord. A chord joins two of the ring\'s nodes, so a document with fewer than two figures has
    nowhere to put one however many links it records. That is the arithmetic the figure was specified with, kept as
    specified rather than widened to make the layer show up more often.</p>
  </div>
  <div class="tw"><table class="ctab">
    <caption>How a document becomes a figure. W is its words, F its figures, T its tables and C its recorded links.</caption>
    <thead><tr><th scope="col">Feature</th><th scope="col">Rule</th></tr></thead>
    <tbody>{frows}</tbody>
  </table></div>
  <div class="prose measure">
    <p>The marks arrived with a sheet of stated geometry. {A['n']} of its values are readings this build takes
    from the files themselves, and {A['carried']} of those readings bear the sheet out. The rest do not, so the site
    draws the files: the sheet gives the monogram's bowl a radius the path does not describe, sets the delta's
    two ledger rules closer together than they sit, and asks the polar datum for finer angular divisions than
    it carries. Below, {len(CO)} dimensions of the monogram and the polar datum, each one read off a vertex or
    an arc boundary of the shipped path data rather than copied from the sheet. Check 34 recomputes what the pages
    draw on every build without asking the module that drew it, and check 35 walks these {len(CO)} readings a second
    time, with its own reader, and refuses the build if the two walks disagree.</p>
  </div>
  <div class="tw"><table class="ctab">
    <caption>Fifteen dimensions, the coordinates each is read from, and what kind of feature carries it.</caption>
    <thead><tr><th scope="col">Callout</th><th scope="col">Mark</th><th scope="col">Coordinates</th>
    <th scope="col">Read from</th><th scope="col">Check</th></tr></thead>
    <tbody>{crows}</tbody>
  </table></div>
  </div>
</section>
"""


def colo_beacons():
    """The colophon's line for the lit lens and its beacons: what each new
    mark is and where it comes from. No roles, no line."""
    if not LENSES:
        return ""
    return f"""
      <dt>The globe beside the exhibits</dt>
      <dd>With a role chosen, or its exhibit in view, that role&#8217;s documents are lit and every other
      mark is dimmed. On a screen at least 64rem wide the globe is large on the first screen and shrinks,
      with the scroll and only with it, to a locator beside the exhibits, turning to the document that records
      the figure being read. While it is large and a role is chosen, up to {LENS_FLAGSHIPS - 1} further pieces are named on
      it, each name a link joined to its own disc by a hairline. For a reader who asked for less motion it is one
      size or the other, and takes its new position at once.</dd>"""


def register_counts(summary):
    """The register as three results over their denominators: the claims
    held of the claims on the register, and the build and browser
    falsifications caught, a case counting only while it is current for
    this code. Read from the summary the register prints and from the
    record claims.negatives_state() keeps, so the three cannot disagree
    with the controls page."""
    neg = claims.negatives_state(OUT)
    build = [c for cs in neg["build"].values() for c in cs]
    browser = [c for cs in neg["runtime"].values() for c in cs]
    rows = []
    if summary:
        rows.append(("Claims", "Held", "controls.html#register", summary["held"], summary["rows"]))
    rows.append(("Build cases", "Caught", "controls.html#falsifications",
                 sum(1 for c in build if c.get("current") and c.get("caught")), len(build)))
    rows.append(("Browser cases", "Caught", "controls.html#falsifications",
                 sum(1 for c in browser if c.get("current") and c.get("caught")), len(browser)))
    return rows


def register_block(summary):
    """The colophon's opening register: each result beside its denominator,
    a link to the records behind it, and one stroke per claim or case,
    filled where it holds and open where it does not."""
    out = []
    for name, word, href, got, of in register_counts(summary):
        strokes = '<i></i>' * got + '<i class="o"></i>' * (of - got)
        out.append(f'    <div class="rg-row">\n'
                   f'      <p class="rg-n">{name}</p>\n'
                   f'      <p class="rg-v"><b>{got}</b> <span>/ {of}</span></p>\n'
                   f'      <a class="rg-a" href="{href}">{word}<span class="sr"> on the controls page</span> '
                   f'<span aria-hidden="true">&#8599;</span></a>\n'
                   f'      <span class="rg-s" aria-hidden="true">{strokes}</span>\n'
                   f'    </div>')
    return ('  <aside class="register-top" aria-labelledby="regtop-h">\n'
            '    <p class="rg-cap"><span id="regtop-h">The register</span> <span>Last recorded run</span></p>\n'
            + "\n".join(out) + "\n"
            '    <p class="rg-k">Each stroke records a claim or a deliberate break. An outline means the result is unresolved.</p>\n'
            '  </aside>')


def _chrome_weights(c):
    return [int(w) for w in str(c["weight"]).split()]


def typography_entry():
    """The colophon's account of the type, from the files that ship: Inter's
    subset as before, and each chrome face as fonts/manifest.json records it."""
    inter = (f'<b>Inter Variable</b> sets the running text and the controls: subset to the '
             f'{FONT_CODEPOINTS} characters the corpus uses, {FONT_BYTES:,} bytes, with a metric-matched '
             f'fallback face so the page does not reflow when it lands.')
    mono = [c for c in CHROME_FACES if c["family_dir"] == "ibmplexmono"]
    if not mono:
        return inter + (' If the file fails to load, the site keeps working on the system stack. The build '
                        'fails on any character a page shows that the subset lacks.')
    roman = next((c for c in CHROME_FACES if c["family_dir"] == "sourceserif4" and not c.get("italic")), None)
    serif = (f' <b>Source Serif 4</b> sets the headlines and the large figures, in one variable file with its '
             f'optical sizes: {len(roman["codepoints"])} characters, {roman["size"]:,} bytes, and an italic cut to '
             'the phrases that use it.') if roman else ""
    weights = [str(_chrome_weights(c)[0]) for c in mono]
    sizes = [f'{c["size"]:,}' for c in mono]
    def series(xs):
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    counts = sorted({len(c["codepoints"]) for c in mono})
    return (
        ('Three typefaces, all self-hosted, so a page asks no other server for its type. ' if serif else
         'Two typefaces, both self-hosted, so a page asks no other server for its type. ')
        + inter + serif +
        f' '
        f'<b>IBM Plex Mono</b> sets file names, readouts and the Atlas&#8217;s labels in {len(mono)} weights, '
        f'{series(weights)}, each carrying {series([str(n) for n in counts])} characters, at '
        f'{series(sizes)} bytes. The mono is cut by <code>build/chrome_fonts.py</code> to the '
        'characters the shell can show, and every subset is recorded with its source and its digest in '
        '<code>fonts/manifest.json</code>. If a file fails to load, the site keeps working on the system '
        'stack. The build fails on any character a page shows that its subset lacks, so every number above '
        'is checked rather than believed.')


def corpus_section():
    """The whole corpus at one square per figs.UNIT words, with its reading
    rail and the table of its numbers."""
    gt, n_undrawn = figs.group_totals(), len(exceptions()["undrawn"])
    return f"""<section class="band shell" id="corpus" aria-labelledby="corpus-h">
  <div class="sechead"><h2 id="corpus-h">The whole file, drawn to scale</h2><span class="count">{TOTAL_WORDS:,} words</span></div>
  <div class="corpus">
    <a class="skip" href="#corpus-table">Skip the drawing to the table of its numbers</a>
    <p class="plot-cue" aria-hidden="true">Scroll sideways {icon("go")}</p>
    <div class="plot">
      {figs.corpus_svg()}
    </div>
    <aside class="rail-app" aria-label="How to read the figure">
      <h3>How to read it</h3>
      <p class="scaleread">{marks_mod.glyph_svg("tested")}<span><b>One square is {figs.UNIT} words.</b>
      The square never rescales, so a long piece is long on the page.</span></p>
      <div class="cf-read" id="corpusread" aria-live="polite">
        <div class="cf-rest">Point at a row, or tab into the drawing, to read the document it belongs to.</div>
        <div class="cf-out" hidden>
          <b class="cf-name"></b>
          <span class="cf-meta"></span>
          <span class="cf-bar" aria-hidden="true"><i></i></span>
          <span class="cf-share"></span>
        </div>
      </div>
      <div class="key">
        <span><i aria-hidden="true"></i>Solid: independent work</span>
        <span><i class="open" aria-hidden="true"></i>Open outline: coursework</span>
        <span><i class="half" aria-hidden="true"></i>Solid, lighter: personal interest</span>
      </div>
      <p>Of the words drawn here, counting only the pieces of {DOC_MIN:,} words or more, {gt['course']:,}
      were written for a course, most of it one course rebuilt end to end, and {gt['independent']:,} because
      I wanted the answer and nobody asked for them. The totals on the home page count every piece, so they
      run higher: the {n_undrawn} pieces under the floor are in them and not drawn.</p>
    </aside>
  </div>
  <details class="tv spaced" id="corpus-table">
    <summary>The numbers behind the figure</summary>
    {figs.corpus_table()}
  </details>
</section>"""


def page_colophon(summary=None):
    gt = figs.group_totals()
    ex = exceptions()
    fams = google_font_families()
    font_list = ", ".join('<a href="%s">%s</a> (%s)' % (p["url"], esc(p["t"]), esc(", ".join(fams.get(p["slug"], []))))
                          for p in ex["fonts"])
    tr_list = ", ".join('<a href="%s.html">%s</a>' % (k, esc(k)) for k in ex["transcripts"])
    # counted from the files: the item is absent, not reworded, when the count is zero
    x1 = (f'<li id="x1">{len(ex["fonts"])} pieces load a typeface from Google Fonts, the family in brackets: {font_list}.\n'
          f'      Everything else on the site makes no external request.</li>' if ex["fonts"] else
          '<li id="x1">No piece loads a typeface from another origin: every face the site uses is self-hosted, '
          'subset to the characters each piece shows, and the build fails on any character a subset lacks.</li>')
    OFF_MB = round(sum(
        os.path.getsize(os.path.join(OUT, f)) for f in offline_files()) / 1048576)
    LREC = atlas_light_recession()
    body = f"""<div class="hero tight shell colo-hero">
  {kick("Colophon", "Build record")}
  <div class="colo-top">
  <div class="colo-lead">
  <h1 class="h1">How this site is built, and how it counts.</h1>
  <p class="lede">Every number on this site is measured from the published files rather than estimated.
  This page states each definition, so a reader can disagree with one.</p>
  </div>
{register_block(summary)}
  </div>
</div>

<section class="band shell colo">
  <div class="sechead"><h2>The measurements</h2><span class="count">{len(colo_defs())} definitions</span></div>
  <div class="defwrap">
  <div class="prose measure">
    <dl id="definitions">
{defs_html()}
    </dl>
  </div>
  <aside class="defrail" aria-labelledby="chain-h">
    <h3 id="chain-h">Where the numbers come from</h3>
    {measure_chain()}
    <p class="railnote">Nothing on this page is typed. {len(P)} entries are declared in
    <code>content/pieces.json</code>; {len(METRICS)} documents are opened as published by
    <code>build/measure.js</code> in headless Chromium, which counts
    {len(measured_keys())} quantities in each and writes them to <code>content/metrics.json</code>.
    The other {len(DERIVED_KEYS)} are worked out from those counts by the build. A number that
    disagrees with the record is a build that fails.</p>
  </aside>
  </div>
</section>

<section class="band colo ground">
  <div class="shell">
  <div class="sechead"><h2>The design rules</h2><span class="count">Conventions</span></div>
  <div class="prose measure">
    <dl>
      <dt>One declared rule per piece</dt>
      <dd>Each research page states once, near the top, what its marks mean, then holds that rule to the
      end. The rule is derived from the subject, so no two pieces share one. The
      <a href="#corpus">corpus figure</a> obeys the same convention: one square is
      {figs.UNIT} words, solid is independent, an open outline is coursework.</dd>

      <dt>Colour</dt>
      <dd>Chart colours come from a validated categorical palette, checked for lightness band, chroma
      floor, colour-vision separation and contrast against both the light and the dark surface before
      use. Colour never carries meaning on its own: every figure's numbers are restated in a table or in
      the running text, and every mark that means something also differs in fill or shape.</dd>

      <dt>Typography</dt>
      <dd>{typography_entry()}</dd>

      <dt>The link-preview cards</dt>
      <dd>The picture a pasted link shows is drawn by <code>build/cards.js</code> from
      <code>content/pieces.json</code>, one for each listed piece and one for the site. The site's card is
      the globe the home page opens on, taken from that page as it is drawn there, beside the name and the
      headline; it is drawn again when a piece is added or taken away, or when the drawing itself changes.
      A piece's card prints its title, its line, its kind and date, and the host of the site's own URL,
      {esc(SITE_HOST)}. Beside them stands the monogram's card reduction from the ledger of marks below or, where
      a piece has a drawing made from its own record, that drawing as the site shows it. The type is this
      repository's own subsets, embedded in the card as data URIs, so drawing a card asks the network for
      nothing. The tool records that host and the digest of each face in <code>content/cards.json</code>,
      and the build fails on a card drawn for another host, from another font file, or with a drawing its page
      no longer carries.</dd>

      <dt>A number you can open</dt>
      <dd>A counted number on these pages is set with a dotted underline. Pointing at it or pressing it
      shows the definition it was counted under, the file it was measured from, the script that measured
      it and the record that holds it. The totals sit in the Tab order; a number inside a row opens
      with a pointer only, so a keyboard reader is not made to stop at every figure of every row, and
      what its dialog would say is the row's own link and the definition above. With scripts off the
      number stands as text and the definitions are the list above; nothing about the number itself
      depends on the script.</dd>

      <dt>Evidence by role</dt>
      <dd>Each hiring lens selects a resume callout from the employment or project record.
      A team project keeps its team credit beside the title.</dd>

      <dt>Surfaces</dt>
      <dd>Warm paper in light, a near-black ground in dark, hairline rules, no rounded corners. The
      shell pages paint no drop shadow; the search panel sits on the browser's own backdrop. On a
      piece a shadow sits only under what floats over its text: the contents drawer on a phone, the
      reading-position pill, the section menu and the tips; a piece's own sheet keeps whatever it
      declared. One accent, blue: the independent work on the sphere, the links on a page, and on both
      spheres the chords, a chord being a link one document's prose makes to another. A chord is told from
      a mark by being a line. A panel sits one step above the ground behind a one-pixel edge. Dark mode is a selected set of tokens rather than an inversion, and the
      manual toggle wins over the system setting in both directions.</dd>

      <dt>An exhibit for each role</dt>
      <dd>Each role on the home page opens on one figure, and each figure is drawn in line. A nought is
      engraved from the two errors that make it, one stroke for each dollar. A tree stands at each
      reading of a score, its crown at the height of that score. Behind them stand the same filing's 255 other
      versions, each of its eight ratios as filed or set to neutral, gathered into a mountain, and a tree breaks
      the cut-off's line only when its score is over it. A journal is wound onto a dial, each ring one sampling
      interval of payments. Two assumptions about one company
      become a map whose lines join equal values, and it stands up so that height is the value. A price test is
      drawn as steps, one stroke for each unit, a
      step as high as its price and as long as the weight its line is given. Scrolling works these
      drawings from the question to the answer, and scrolling back takes them back; a touch on one holds it, and
      it moves for nothing else. Without scripts, on paper, or for a reader who asked for less motion, each stands
      on its answer. Each drawing is written from the record that its
      <b>Trace this figure</b> names, and the build reads each one back against that record. Lines keep the sense
      they have in a statement: a hairline parts two items, a single rule closes a list, and the double
      rule stands under a total and nowhere else.</dd>

      <dt>The globe laid flat</dt>
      <dd>The home page opens on the sphere and ends on the same marks as a flat map. Between the two the sphere
      is unrolled: its curvature falls to zero with the scroll while every mark keeps its place in degrees, and the
      sphere's edge becomes the edge of the map. The flat map is an Equal Earth projection, which keeps areas
      true.</dd>

      <dt>The ground behind the pages</dt>
      <dd>The lines behind the page are the side of the globe you cannot see, laid flat around it. {len(UNDERSKY_INK)} of the
      {len(SHELL_PAGES)} pages that share the site&rsquo;s stylesheet have them. The globe on the home page shows the half of the Atlas that faces you. A place on
      the other half is drawn outside the globe&rsquo;s edge, further out the further round it is, by the stereographic projection, which
      keeps every shape. The lines join the places where the {len(ATLAS["points"]):,} marks stand equally close together, as on the globe, with every
      fourth one heavier, and each time the scale doubles a finer line comes in between. Turn the globe and the ground turns with it.
      On the about page it stands round the print, seen from the north pole, where the independent work is. The selected-work page and the
      list of all the work have no globe, so the column you read stands where its face would be, and the ground turns until the pieces
      the page is showing, or those of the role you choose, stand in the margins.</dd>
      <dd>Behind anything that is read no line has more than {parts_words(max(UNDERSKY_INK.values()))} parts of ink
      in a hundred. Away from the words a single line may take {parts_words(max(UNDERSKY_OPEN, max(UNDERSKY_INK.values())))},
      and over a whole window the ink never averages more than {parts_words(max(UNDERSKY_INK.values()))}. The level its
      lines are cut at sinks by one step in {UNDERSKY_TIDE} seconds, so they widen slowly, as a tide goes out round a hill. The scroll
      carries that along, the ground lifts under a moving pointer, a press sends out one ring, and a role draws the lines through its own
      pieces in blue. Each of these ends within two seconds. Beside the cloud on
      the page that draws <a href="{isles.PAGE}">what each claim stands on</a>, it is the one
      thing on the site that goes on moving with nobody touching it. It is drawn away from the page&rsquo;s own work, stops in a hidden tab, stands still for a reader who asked
      for less motion, and is never printed. It says nothing the Atlas does not say better.</dd>
      <dd>Beside the globe the ground opens. The lines are drawn round the opening as they are round a pit on a map, closest where it is
      steepest, and what was there before is seen bent round it as through a lens. Nearest the rim they are gold and stronger than anywhere
      else in the ground. Point at it and it grows to the size of the globe and goes behind it, with
      <a href="{isles.PAGE}">the four islands</a> in it under their roles. It is no picture of them: the same program that draws their page is
      fetched when you first come near, and draws them here. So when you press the opening, or one island in it, it grows until it is the
      window, and the last picture on this page is the first one on theirs. None of it is ever drawn over the globe.</dd>
      <dd>On the home page, the selected-work page and the about page each star in the open ground is one of the {len(P)} pieces, at its own
      place, with longer arms the more words it has, and its ring is filled once this browser has opened the piece. Put the pointer on one and
      it says its name and draws its links to other pieces; press it and the globe turns to it, or, where there is no globe, the piece opens.
      A shooting star is one of the {len(ATLAS["edges"])} links the pieces make to one another, from the piece whose words make it to the one it
      leads to. One goes by at waits of random length, {UNDERSKY_WAIT[1]} seconds on average and never under {UNDERSKY_WAIT[0]}, never two together, and only in open
      ground. Pressing a role or a star sends one to the globe, to the piece the globe is turning to.</dd>

      <dt>The light on the globe</dt>
      <dd>Turn the globe on the home page and, as it comes to rest, light wells up from the piece it came to: from the piece&rsquo;s own
      point, out along its strokes to the rim of its circle and down the line to its name. It is out again within a second, and the
      drawing is what it was. It comes only after a turn the reader made, never for a scroll, and a reader who asked for less motion is
      not shown it. The theme button has a light too, once on a first visit and then only for a pointer, the keyboard or a press.</dd>

      <dt>The key under the matrix</dt>
      <dd>On the selected-work page a key spells each column of the matrix out as the title of its piece,
      written from the same list the column heads' titles are, so the number over a column and the name
      the key gives it cannot disagree. On a touch screen the marks are drawn larger, and a slot that is
      not carried also takes a diagonal stroke, derived from the open mark it sits in, so its meaning does
      not rest on a dash pattern alone.</dd>

      <dt>The light on the Atlas</dt>
      <dd>A reader can carry a light across the Atlas sphere with the pointer, a tap or the arrow keys, and
      both of its sizes come from the corpus. Its one hard rim is the disc of the document it lights. Its
      pool is full across one median document's disc and falls away to nothing by the width of the largest.
      Outside it the marks recede, to {LREC['dark']:g} of their strength in Obsidian and {LREC['light']:g} in Archival light; in
      Obsidian the pool spills past the rim, and in Archival light it stops at the rim. It draws only the
      chords of the document it lights, and it names their far ends only when that document has three
      links or fewer and the screen is wider than 40rem. At rest it draws nothing that moves.</dd>
{colo_beacons()}
    </dl>
  </div>
  </div>
</section>

{corpus_section()}

<section class="band shell colo">
  <div class="sechead"><h2>How it is built</h2><span class="count">Technical</span></div>
  <div class="prose measure">
    <p>No framework, no runtime dependency, and nothing loaded from another origin except where
    the exceptions below say so. No tracking, no cookies, no analytics. {len(P)} pieces served as
    static files by GitHub Pages.
    {len(SHELL_PAGES)} of the pages the build generates, this one included, share one stylesheet and one
    script; the home page adds one of each for its drawings, and the disc behind some pages has a script of its own. One more, which draws
    <a href="{isles.PAGE}">what each claim stands on</a>, has a style and a script that nothing else loads. Each piece carries its own styling inside itself, so a change to the site's look cannot
    reach into a piece and a broken piece cannot reach the site.</p>
    <p>The listing pages are generated. Content lives in one file, <code>content/pieces.json</code>:
    every piece's title, description, tags, section and position. A script reads it and rewrites the
    listing pages, and a GitHub Action runs that script after every change. Any piece whose file
    changed is opened in a headless browser first and counted, which is where every number on this
    page comes from. Nothing here is typed in by hand, which is the only way the counts stay true.</p>
    <p>Figures are static SVG generated at build time, so every chart renders with JavaScript disabled.
    JavaScript adds only enhancements: the theme toggle, the search palette, the library filters, the
    drawings a reader can work on the home page, and the count of passages this browser has opened on the Atlas.</p>
    <p>Accessibility: skip link, visible focus, headings in order, every figure labelled, colour never
    load-bearing on its own, and reduced motion respected. The generated pages print: sticky elements
    release, nothing stays hidden, and figures avoid breaking across pages. Each of those sentences is a
    row in the <a href="controls.html#register">register</a>, with the check that tests it and the last result,
    or the word asserted where nothing tests it yet.</p>
    <p>{ex['kinds']['doc']} of these pages began as Word documents and {ex['kinds']['md']} as markdown
    notes. Each was converted once, by a script that lives outside this repository, and the HTML it
    produced is the record: it is what the build counts, what the Atlas harvests and what a reader
    saves. Nothing is converted at build time. The build does own the sentence at the foot of each
    converted piece that says so, and the footer under it, and it proves on every run that the text
    outside those two blocks is byte for byte what it was.</p>
    {pass_sentence()}
    <p>The corpus as of this build: {md(len(P), "pieces")} pieces, {md(TOTAL_WORDS, "words")} words, {md(TOTAL_FIGS, "figures")} figures,
    {md(TOTAL_TBLS, "tables")} tables and {md(CHECKPOINTS, "checkpoints")} checkpoint questions. {md(ST['independent']['words'], "words")} of those words
    were not assigned by anyone.</p>
  </div>
</section>

<section class="band shell colo" id="claims">
  <div class="sechead"><h2>What this site claims about itself, and what checks it</h2><span class="count">The register</span></div>
  <div class="prose measure">
    <p>Every sentence the generated pages say about this site is a row in a register, beside the check
    that tests it, the last result with its denominator, and what happened when the claim was
    deliberately made false. {_register_sentence(summary)} The register, and the same records drawn one
    glyph each, are on the <a href="controls.html#register">controls page</a>.</p>
  </div>
</section>

{limits_block()}

<section class="band colo ground" id="exceptions">
  <div class="shell">
  <div class="sechead"><h2>The exceptions</h2><span class="count">Counted, not remembered</span></div>
  <div class="prose measure">
    <ol class="excs">
      {x1}
      <li>{len(ex['undrawn'])} pieces render under {DOC_MIN:,} words. They are counted in every total and
      not drawn in the corpus figure; together they hold {ex['undrawn_words']:,} words.</li>
      <li>{len(ex['transcripts'])} run transcripts are measured, held to the same record as every piece, and kept
      in the offline copy, but not listed and not counted in the corpus line: {tr_list}. Together they
      hold {TRANSCRIPT_WORDS:,} words, so the site as a whole carries {TOTAL_WORDS + TRANSCRIPT_WORDS:,} measured
      words over {len(P) + len(ex['transcripts'])} documents; the corpus line counts the {len(P)} pieces.</li>
      <li>The {len(ex['tools'])} interactive tools stand on the shelf of the course or research that
      produced them and on the tools shelf. Every total counts each of them once.</li>
    </ol>
  </div>
  </div>
</section>

{marks_block()}

<section class="band shell colo" id="offline">
  <div class="sechead"><h2>On your phone</h2><span class="count">Offline</span></div>
  <div class="prose measure">
    <p>This site installs. In Safari on a phone, open the share sheet and choose
    <b>Add to Home Screen</b>: the site becomes an app icon, and every page you
    have visited already works with no connection. To hold all of it, every
    piece, the atlas, the tools and the data files, press the button below
    once while online. A saved copy survives a publish: the new worker carries
    every saved file across, then fetches only the files whose digest changed.
    The line under the buttons is read from the cache each time this page
    opens, not remembered.</p>
    <p class="offline-controls">
      <button type="button" id="offline-save" class="linkbtn">Keep the whole site on this phone</button>
      <button type="button" id="offline-drop" class="linkbtn">Remove the offline copy</button>
      <span id="offline-status" role="status" aria-live="polite"></span>
    </p>
    <p>The full copy is about {OFF_MB} MB. One honest caveat: a phone can
    reclaim the space if the icon goes unused for many weeks; opening it once
    while online brings everything back.</p>
  </div>
</section>
"""
    return head(f"Colophon · {SHORT}",
                "How this site is built, and the exact definition behind every number on it.",
                "colophon.html") + body + foot()

# ------------------------------------------------------------- run ----

MOBILE_FIT_FULL = """
<style id="__mobile_fit">
/* Injected by the site build. These pages were laid out for letter paper and
   hold their column widths in inches, which is right for the printed sheet and
   wrong for a 390px screen: the page itself overflowed sideways, so the whole
   document rubber-banded and the header slid off. The sheet keeps its width
   and scrolls inside its own frame instead, which leaves the type at the size
   it was set and the page still. */
@media (max-width:48rem){
  html,body{max-width:100%}
  body{overflow-wrap:break-word}
  svg,img{max-width:100%;height:auto}
  /* The sheet keeps the width it was set at and scrolls inside its own frame.
     Clipping it instead would stop the page sliding, at the price of putting
     part of the document out of reach, which is the worse trade on a page
     whose content is the point. */
  body > *,.sheet,.page,.wrap,main,article{
    max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch
  }
  /* the injected return bar is the build's own furniture and already fits */
  body > #__rb,body > #__rb-pill,body > style,body > script{overflow:visible}
  table{display:block;max-width:100%;overflow-x:auto}
  /* a segmented control that clips its own buttons puts two of them out of
     reach on a phone; let the control scroll instead of hiding them */
  .seg{overflow-x:auto;max-width:100%}
}
</style>
"""

MOBILE_FIT_ART = """
<style id="__mobile_fit">
/* Injected by the site build. A long unbreakable token or a wide figure was
   pushing the page sideways on a phone; nothing else about the layout is
   touched. */
@media (max-width:48rem){
  html,body{max-width:100%}
  body{overflow-wrap:break-word}
  svg,img{max-width:100%;height:auto}
  table{display:block;max-width:100%;overflow-x:auto}
}
</style>
"""

def narrow_fit(rules):
    return f'\n<style id="__mobile_fit">@media screen and (max-width:48rem){{{rules}}}</style>'


OVERFLOWING = {
    "afm241-cheat-sheet.html": narrow_fit(".numbers,.stages{grid-template-columns:repeat(2,minmax(0,1fr));overflow-wrap:anywhere}"),
    "brittle-network.html": narrow_fit(".gantt{max-width:100%;overflow-x:auto}"),
    "ifrs15-judgment-trainer.html": narrow_fit(".tabs{flex-wrap:wrap}"),
    "predictive-history.html": narrow_fit(".paths{flex-wrap:wrap}"),
    "afm274-capital-structure.html": MOBILE_FIT_FULL,
    "afm291-field-manual.html": MOBILE_FIT_FULL,
    "afm291-journal-entries.html": MOBILE_FIT_FULL,
    "afm291-study-system.html": MOBILE_FIT_FULL,
    "econ102-visual-reference.html": MOBILE_FIT_FULL,
    "revenue-recognition.html": MOBILE_FIT_FULL,
    "global-spending-and-wealth.html": MOBILE_FIT_ART,
}

def fit_mobile(path, css):
    """Only touches pages that actually overflow; leaves the rest alone. An
    older block is replaced rather than left in place, so improving these rules
    reaches pages that already carry a previous version of them."""
    text = open(path, encoding="utf-8", errors="ignore").read()
    before = text
    text = re.sub(r'\s*<style id="__mobile_fit">.*?</style>', "", text, flags=re.S)
    # normalise_head replaces metadata up to the next newline. Keep the
    # stylesheet before that block, including on its first insertion.
    i = text.find(_HEAD_START)
    if i < 0:
        i = text.lower().rfind("</head>")
    if i == -1:
        return
    # Match the leading whitespace consumed when replacing the block.
    text = text[:i].rstrip() + css + text[i:]
    if text != before:
        open(path, "w", encoding="utf-8").write(text)


RETURN_BAR = """
<!--__rb-->
<!-- injected by the site build: a way back into the site from a standalone
     piece. A static bar at the top, so it is visible on arrival, and a pill
     that appears once you have scrolled past it, so there is always a way out.
     Self-contained, because these pages do not load the site stylesheet. -->
<style id="__rb-style">
/* the piece's title in the shell's serif, so the page a reader lands on speaks
   in the voice of the page they left; everything under the title is its own */
@font-face{font-family:"SourceSerif4";font-style:normal;font-weight:400 640;font-display:swap;src:url("fonts/sourceserif4-chrome.woff2") format("woff2")}
@font-face{font-family:"SourceSerif4";font-style:italic;font-weight:400;font-display:swap;src:url("fonts/sourceserif4-chrome-italic.woff2") format("woff2")}
h1{font-family:"SourceSerif4","Iowan Old Style",Georgia,serif !important;font-weight:400 !important;letter-spacing:-.024em !important;line-height:1.04 !important;font-optical-sizing:auto}
h1 :is(em,i){font-style:italic !important;font-weight:400 !important;letter-spacing:-.016em}
/* The main header, line for line: the same column, the same height, the name
   in the same serif at the same size, so the bar holds still when a reader
   comes in from the site. --u is the site's rem, for a page that sets its own,
   and it grows on a wide screen by the rule the site's own does. */
@media (min-width:100rem){#__rb#__rb{--u:clamp(16px,min(8px + .5vw,1.76svh),20px)}}
#__rb{
  --u:max(16px,1rem);--g:clamp(20px,4vw,48px);
  box-sizing:border-box;display:flex;flex-wrap:wrap;align-items:center;gap:0 calc(var(--u)*2);
  width:auto;max-width:none;margin:0;padding:0 calc(var(--g) + max(0px,50% - var(--u)*41));border:0;border-bottom:1px solid #ddd9cf;border-radius:0;background:#faf9f6;
  font:520 calc(var(--u)*.95)/1.6 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  letter-spacing:-.005em;color:#55524a;text-align:left;
}
#__rb a{color:#55524a;border:0;text-decoration:none;display:inline-flex;align-items:center;gap:.5rem;min-height:44px}
#__rb a:hover{color:#14509b}
#__rb .__rb-home{min-height:calc(var(--u)*4.25);margin-right:auto;font-family:"SourceSerif4","Iowan Old Style",Georgia,serif;font-optical-sizing:auto;font-weight:400;font-size:calc(var(--u)*1.5);line-height:1.6;letter-spacing:-.022em;white-space:nowrap;color:#16150f}
#__rb .__rb-go{display:flex;align-items:center;gap:0 calc(var(--u)*1.9);margin-right:44px}
#__rb .__rb-right{display:flex;align-items:center;gap:0 calc(var(--u)*.75)}
#__rb .__rb-right .__rb-cv{padding:0 calc(var(--u)*1.15);min-height:44px;box-sizing:border-box;background:#16150f;color:#faf9f6;font-size:calc(var(--u)*.92);font-weight:600;letter-spacing:normal}
#__rb .__rb-right .__rb-cv:hover{background:#14509b;color:#faf9f6}
/* the other theme, as the main pages offer it; without scripts it is absent */
#__rb #__rb-theme{all:unset;box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;color:#55524a;cursor:pointer}
#__rb #__rb-theme[hidden]{display:none}
#__rb #__rb-theme:hover{color:#14509b}
#__rb #__rb-theme:focus-visible{outline:2px solid currentColor;outline-offset:-3px}
#__rb #__rb-theme svg{display:block;width:18px;height:18px;min-width:0;max-width:none;margin:0;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
#__rb #__rb-theme .__rb-sun{display:none}
:root[data-theme="dark"] #__rb #__rb-theme .__rb-sun{display:block}
:root[data-theme="dark"] #__rb #__rb-theme .__rb-moon{display:none}
/* a piece's own theme button gives way to the bar's, which presses it */
:root #themeBtn,:root #themebtn{display:none !important}
/* the piece's own facts, from the measurement that counts every page, and
   how it was made, in the owner's words from pieces.json. They stand under
   the bar's one line, on the page's own ground. */
#__rb:has(.__rb-row){border-bottom-width:0}
#__rb:has(.__rb-row)::after{content:"";order:2;flex:0 0 100%;height:1px;background:#ddd9cf;box-shadow:-50vw 0 #ddd9cf,50vw 0 #ddd9cf}
#__rb.__rb-under:has(.__rb-row)::after{display:none}
#__rb#__rb .__rb-row,#__rb#__rb .__rb-from{font-size:calc(var(--u)*.875);line-height:1.5;letter-spacing:0;margin:0;padding:calc(var(--u)*.85) 0 0;border:0;background:none;box-shadow:none}
#__rb .__rb-row{order:3;flex:1 1 auto;color:#55524a}
#__rb .__rb-from{order:4;flex:0 1 auto;font-weight:400;color:#55524a}
#__rb .__rb-from[open]{flex-basis:100%}
#__rb .__rb-from summary{cursor:pointer;gap:0;min-height:0;padding:0;border:0;font:inherit;font-weight:500;list-style:none;background:none;color:inherit}
#__rb .__rb-from summary::-webkit-details-marker{display:none}
#__rb .__rb-from summary::before{content:"+";display:inline-block;width:.9em}
#__rb .__rb-from[open] summary::before{content:"\\2212"}
#__rb .__rb-from summary:hover{color:#14509b}
#__rb .__rb-from summary:focus-visible{outline:2px solid currentColor;outline-offset:3px}
#__rb .__rb-from p{margin:.35rem 0 .3rem;max-width:72ch;font:inherit;color:inherit}
#__rb .__rb-from b{font-weight:600}
@media (max-width:60rem){#__rb{column-gap:calc(var(--u)*1.2)}#__rb .__rb-go{gap:0 calc(var(--u)*1.35)}}
@media (max-width:44rem){
  /* two rows, as on the main pages: the name and the controls, then the places */
  #__rb{column-gap:0}
  #__rb .__rb-home{min-height:calc(var(--u)*3.45);font-size:calc(var(--u)*1.32)}
  #__rb .__rb-right{gap:0 calc(var(--u)*.3)}
  #__rb .__rb-right .__rb-cv{padding:0 calc(var(--u)*.85);min-height:38px;font-size:calc(var(--u)*.88)}
  #__rb .__rb-go{order:1;flex:1 0 100%;gap:0 calc(var(--u)*1.75);margin:0;border-top:1px solid #ddd9cf}
  /* the facts take two short lines, the second shared with how it was made */
  #__rb#__rb .__rb-row{display:contents}
  #__rb#__rb .__rb-row,#__rb#__rb .__rb-from{font-size:calc(var(--u)*.8125)}
  #__rb .__rb-row>*{order:3;padding-top:calc(var(--u)*.7);margin-right:calc(var(--u)*.45)}
  #__rb .__rb-row>.dossier-counts{flex:1 1 60%;margin-right:0}
  #__rb .__rb-row>.dossier-cites{padding-top:0}
  #__rb#__rb .__rb-from{padding-top:0}
  #__rb .__rb-from[open]{order:5}
  #__rb .__rb-from summary{display:flex;align-items:center;min-height:44px}
  #__rb-pill a,#__rb-hire .hire-links a{
    min-height:44px;min-width:44px;align-items:center;padding-block:.35rem
  }
}
@media (max-width:22.5rem){#__rb .__rb-home{font-size:calc(var(--u)*1.2)}#__rb .__rb-right .__rb-cv{padding:0 calc(var(--u)*.65)}#__rb #__rb-theme{width:38px}}
/* The script in the head puts the reader's choice on <html>, or dark where
   there is none, before anything is painted. The media query is for a browser
   that runs no scripts, which gets the theme its system asks for. Keyed to the
   media query alone, the bar stayed paper-white across the top of an essay
   the reader had just switched to dark, and read as a rendering fault. */
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]) #__rb{background:#0d0e11;border-bottom-color:#26282d;color:#b9bbc1}
  :root:not([data-theme="light"]) #__rb a{color:#b9bbc1}
  :root:not([data-theme="light"]) #__rb a:hover{color:#8fb6ee}
  :root:not([data-theme="light"]) #__rb .__rb-home{color:#f3f3f0}
  :root:not([data-theme="light"]) #__rb .__rb-right .__rb-cv{background:#f3f3f0;color:#0d0e11}
  :root:not([data-theme="light"]) #__rb .__rb-right .__rb-cv:hover{background:#8fb6ee;color:#0d0e11}
  :root:not([data-theme="light"]) #__rb .__rb-row{color:#b9bbc1}
  :root:not([data-theme="light"]) #__rb .__rb-from{color:#b9bbc1}
  :root:not([data-theme="light"]) #__rb .__rb-from summary:hover{color:#8fb6ee}
  :root:not([data-theme="light"]) #__rb::after{background:#26282d;box-shadow:-50vw 0 #26282d,50vw 0 #26282d}
  :root:not([data-theme="light"]) #__rb .__rb-go{border-color:#26282d}
  :root:not([data-theme="light"]) #__rb #__rb-theme{color:#b9bbc1}
  :root:not([data-theme="light"]) #__rb #__rb-theme:hover{color:#8fb6ee}
}
:root[data-theme="dark"] #__rb{background:#0d0e11;border-bottom-color:#26282d;color:#b9bbc1}
:root[data-theme="dark"] #__rb a{color:#b9bbc1}
:root[data-theme="dark"] #__rb a:hover{color:#8fb6ee}
:root[data-theme="dark"] #__rb .__rb-home{color:#f3f3f0}
:root[data-theme="dark"] #__rb .__rb-right .__rb-cv{background:#f3f3f0;color:#0d0e11}
:root[data-theme="dark"] #__rb .__rb-right .__rb-cv:hover{background:#8fb6ee;color:#0d0e11}
:root[data-theme="dark"] #__rb .__rb-row{color:#b9bbc1}
:root[data-theme="dark"] #__rb .__rb-from{color:#b9bbc1}
:root[data-theme="dark"] #__rb .__rb-from summary:hover{color:#8fb6ee}
:root[data-theme="dark"] #__rb::after{background:#26282d;box-shadow:-50vw 0 #26282d,50vw 0 #26282d}
:root[data-theme="dark"] #__rb .__rb-go{border-color:#26282d}
:root[data-theme="dark"] #__rb #__rb-theme{color:#b9bbc1}
:root[data-theme="dark"] #__rb #__rb-theme:hover{color:#8fb6ee}
/* The browser's own scrollbars and form controls follow the face in force,
   not the operating system: the lines the site stylesheet carries, wrapped
   in :where() so they weigh nothing. This block sits after the piece's own
   styles, and a piece that declares its own color-scheme keeps it; a page
   whose head declares itself light only stays light. */
:where(:root){color-scheme:light}
@media (prefers-color-scheme:dark){:where(:root:where(:not([data-theme="light"]))){color-scheme:dark}}
:where(:root[data-theme="dark"]){color-scheme:dark}
:where(:root:has(meta[name="color-scheme"][content="light"])){color-scheme:light}
__DOSSIER_CSS__
@media print{#__rb{display:none !important}}
</style>
<nav id="__rb" aria-label="Portfolio">
  <a class="__rb-home" href="index.html">__NAME__</a>
  <span class="__rb-go">__NAV__</span>
  <span class="__rb-right"><button type="button" id="__rb-theme" aria-label="Light theme" title="Light theme" hidden>__SUN____MOON__</button><a class="__rb-cv" href="resume.html">Resume</a></span>
  <span class="__rb-row dossier" data-dossier="__DOSSIER__">__ROW__</span>
  __FROM__
</nav>
<script>
/* the bar's theme button: one press, the other theme, kept for every page */
(function(){
  var b=document.getElementById('__rb-theme'),d=document.documentElement;
  if(!b||!window.__theme) return;
  function other(){ return d.getAttribute('data-theme')==='light'?'dark':'light'; }
  function say(){ var t=other()==='light'?'Light theme':'Dark theme'; b.setAttribute('aria-label',t); b.title=t; }
  b.addEventListener('click',function(){ window.__theme(other()); });
  new MutationObserver(say).observe(d,{attributes:true,attributeFilter:['data-theme']});
  say(); b.hidden=false;
})();
/* the trail: which passages this browser has opened. The atlas reads it and
   rings them; the record lives in localStorage and never leaves the machine. */
(function(){
  if(window.__trailed) return; window.__trailed=1;
  if('serviceWorker' in navigator && location.protocol.indexOf('http')===0){
    addEventListener('load',function(){setTimeout(function(){
      navigator.serviceWorker.register('sw.js').catch(function(){});},6000);});
  }
  try{
    var k='atlas.trail';
    var u=location.pathname.split('/').pop()||'index.html';
    var t2=JSON.parse(localStorage.getItem(k)||'{}');
    function put(key){
      if(t2[key]||Object.keys(t2).length<500){
        t2[key]=(t2[key]||0)+1;
        try{localStorage.setItem(k,JSON.stringify(t2));}catch(e){}
      }
    }
    put(u+location.hash);
    addEventListener('hashchange',function(){ put(u+location.hash); });
  }catch(e){}
})();
</script>
<!--/__rb-->
"""

# A tool that fills the screen carries no bar, so its two ways out stand in one
# quiet row at the very top, in the page's own markup: there on arrival at every
# width and with scripts off, over nothing, on the column the bar keeps. It used
# to float over the tool on a laptop, or fall to the foot of the page where the
# tool's own sheet stopped it floating.
TOOL_ROW = """
<!--__rbp-->
<style id="__rbt-style">
:root #__rb-pill.__rb-pair{
  --u:max(16px,1rem);position:static;inset:auto;z-index:auto;box-sizing:border-box;display:flex;align-items:center;justify-content:space-between;gap:1rem;
  width:auto;min-width:0;max-width:none;min-height:0;margin:0;padding:0 calc(clamp(16px,4vw,48px) + max(0px,50% - var(--u)*41));
  background:#faf9f6;border:0;border-bottom:1px solid #ddd9cf;border-radius:0;box-shadow:none;opacity:1;transform:none;pointer-events:auto;
  font:520 14px/1.25 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:0;text-align:left;text-transform:none
}
:root #__rb-pill.__rb-pair a{
  display:inline-flex;align-items:center;min-width:0;min-height:44px;margin:0;padding:0;
  background:none;border:0;border-radius:0;box-shadow:none;color:#55524a;font:inherit;letter-spacing:0;text-decoration:none
}
:root #__rb-pill.__rb-pair a:hover{color:#14509b}
:root #__rb-pill.__rb-pair a:active{color:#16150f}
:root #__rb-pill.__rb-pair a:focus-visible{outline:2px solid #14509b;outline-offset:-3px}
:root[data-theme="dark"] #__rb-pill.__rb-pair{background:#0d0e11;border-bottom-color:#26282d}
:root[data-theme="dark"] #__rb-pill.__rb-pair a{color:#b9bbc1}
:root[data-theme="dark"] #__rb-pill.__rb-pair a:hover{color:#8fb6ee}
:root[data-theme="dark"] #__rb-pill.__rb-pair a:active{color:#f3f3f0}
:root[data-theme="dark"] #__rb-pill.__rb-pair a:focus-visible{outline-color:#8fb6ee}
@media (prefers-color-scheme:dark){
  :root:not([data-theme]) #__rb-pill.__rb-pair{background:#0d0e11;border-bottom-color:#26282d}
  :root:not([data-theme]) #__rb-pill.__rb-pair a{color:#b9bbc1}
  :root:not([data-theme]) #__rb-pill.__rb-pair a:hover{color:#8fb6ee}
}
@media print{:root #__rb-pill.__rb-pair{display:none !important}}
</style>
<nav id="__rb-pill" class="__rb-pair" aria-label="Portfolio">
<a href="__UP__">&#8592; __UPNAME__</a><a href="resume.html">__NAME__ · Resume</a>
</nav>
<!--/__rbp-->
"""

RETURN_PILL = """
<!--__rbp-->
<!-- The way back that follows a reader down a long page, and what every
     standalone piece shares at its foot. A tool's own two links stand in a
     row at its top. -->
<style id="__rbp-style">
#__rb-pill{
  position:fixed;left:14px;bottom:14px;z-index:2147483000;box-sizing:border-box;
  display:inline-flex;align-items:center;gap:.45rem;min-height:44px;padding:0 .9rem;
  background:#faf9f6;color:#55524a;text-decoration:none;border:1px solid #bfb9aa;border-radius:0;
  font:560 14.7px/1 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:0;
  opacity:0;transform:translateY(6px);pointer-events:none;
  transition:opacity .2s ease,transform .2s ease;
}
#__rb-pill.__on,#__rb-pill:focus-visible{opacity:1;transform:none;pointer-events:auto}
#__rb-pill:hover{background:#16150f;border-color:#16150f;color:#faf9f6}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]) #__rb-pill{background:#0d0e11;color:#b9bbc1;border-color:#3c3e45}
  :root:not([data-theme="light"]) #__rb-pill:hover{background:#f3f3f0;border-color:#f3f3f0;color:#0d0e11}
}
:root[data-theme="dark"] #__rb-pill{background:#0d0e11;color:#b9bbc1;border-color:#3c3e45}
:root[data-theme="dark"] #__rb-pill:hover{background:#f3f3f0;border-color:#f3f3f0;color:#0d0e11}
@media (prefers-reduced-motion:reduce){#__rb-pill{transition:none}}
@media print{#__rb-pill{display:none !important}}
/* It floats only where the margin holds it. Anywhere narrower it would lie on
   the first words of every line, so it stands at the foot of the page. */
@media (max-width:95.99rem){
  #__rb-pill{position:static;display:flex;width:auto;margin:0;padding:.75rem calc(clamp(20px,4vw,48px) + max(0px,50% - 656px)) 1.25rem;opacity:1;transform:none;pointer-events:auto;transition:none;
    background:none;border:0;color:#14509b;font-size:15px;font-weight:560}
  :root[data-theme="dark"] #__rb-pill{background:none;color:#8fb6ee}
  #__rb-pill:hover,:root[data-theme="dark"] #__rb-pill:hover{background:none;text-decoration:underline;text-underline-offset:.25em}
  #__rb-pill:hover{color:#14509b}
  :root[data-theme="dark"] #__rb-pill:hover{color:#8fb6ee}
}
/* A tool keeps its original provenance line in the end card. */
#__rb-from{margin:0;font:400 13px/1.45 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;color:#66635a;max-width:70ch}
#__rb-from b{font-weight:600;color:#55524a}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]) #__rb-from{color:#8f929a}
  :root:not([data-theme="light"]) #__rb-from b{color:#b9bbc1}
}
:root[data-theme="dark"] #__rb-from{color:#8f929a}
:root[data-theme="dark"] #__rb-from b{color:#b9bbc1}
#passage-return{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.45rem .85rem;padding:.55rem clamp(1rem,4vw,2rem);background:#faf9f6;border-bottom:1px solid #ddd9cf;border-left:3px solid #14509b;font:500 13px/1.4 system-ui,-apple-system,sans-serif;color:#16150f}
#passage-return .passage-ret-info{color:#55524a}
#passage-return .passage-ret-acts{display:inline-flex;align-items:center;gap:.5rem}
#passage-return .passage-ret-link{display:inline-flex;align-items:center;min-height:44px;padding:0 .65rem;background:#faf9f6;border:1px solid #bfb9aa;color:#14509b;text-decoration:none}
#passage-return .passage-ret-x{min-width:44px;min-height:44px;padding:0;background:transparent;border:1px solid #bfb9aa;color:#55524a;cursor:pointer;font:inherit}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]) #passage-return{background:#0d0e11;border-color:#26282d;border-left-color:#8fb6ee;color:#f3f3f0}
  :root:not([data-theme="light"]) #passage-return .passage-ret-info{color:#b9bbc1}
  :root:not([data-theme="light"]) #passage-return .passage-ret-link{background:#0d0e11;border-color:#3c3e45;color:#8fb6ee}
  :root:not([data-theme="light"]) #passage-return .passage-ret-x{border-color:#3c3e45;color:#b9bbc1}
}
:root[data-theme="dark"] #passage-return{background:#0d0e11;border-color:#26282d;border-left-color:#8fb6ee;color:#f3f3f0}
:root[data-theme="dark"] #passage-return .passage-ret-info{color:#b9bbc1}
:root[data-theme="dark"] #passage-return .passage-ret-link{background:#0d0e11;border-color:#3c3e45;color:#8fb6ee}
:root[data-theme="dark"] #passage-return .passage-ret-x{border-color:#3c3e45;color:#b9bbc1}
@media print{#passage-return{display:none !important}}
/* A drawing too wide to read on a phone keeps a readable size in a frame of
   its own that scrolls: a line over it says so, its far edge fades while there
   is more to see, and the arrow keys scroll it. The page never does. */
.__fs-cue{display:none}
@media screen and (max-width:44rem){
  .__fs-cue{display:block;box-sizing:border-box;width:100%;max-width:none;margin:0 0 .35rem;text-align:right;color:#14509b;
    font:500 13px/1.4 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:0;text-transform:none}
  :root[data-theme="dark"] .__fs-cue{color:#8fb6ee}
  .__fso{width:100%;min-width:0;max-width:100%}
  .__fs{display:block;box-sizing:border-box;width:100%;min-width:0;max-width:100%;overflow-x:auto;overflow-y:hidden;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch;scrollbar-width:thin;padding-bottom:.35rem;
    -webkit-mask-image:linear-gradient(to right,#000 calc(100% - 2.25rem),transparent);mask-image:linear-gradient(to right,#000 calc(100% - 2.25rem),transparent)}
  .__fs.__end{-webkit-mask-image:none;mask-image:none}
  .__fs:focus-visible{outline:2px solid #14509b;outline-offset:2px}
  :root[data-theme="dark"] .__fs:focus-visible{outline-color:#8fb6ee}
  :is(svg,canvas).__fsd{display:block;width:var(--fsw) !important;min-width:var(--fsw) !important;max-width:none !important;height:auto !important}
}
</style>
<!-- With scripts off nothing ever adds the __on class, and the only way
     back from a tool page vanished. The pill needs its script for the
     scroll threshold, not for existing. -->
<noscript><style>#__rb-pill{opacity:1 !important;transform:none !important;pointer-events:auto !important}</style></noscript>
__PILLS__
<script>
(function(){
  var p=document.getElementById('__rb-pill'); if(!p) return;
  /* the pill waits until the bar at the top has scrolled out of reach */
  var TH=160;
  var t=false, last=0;
  function run(){ t=false;
    var y=window.scrollY||document.documentElement.scrollTop;
    if(y<=TH||y>last+4) p.classList.remove('__on');
    else if(y<last-4) p.classList.add('__on');
    last=y; }
  function q(){ if(!t){ t=true; requestAnimationFrame(run); } }
  addEventListener('scroll',q,{passive:true}); run();
})();
/* a drawing on a phone: where its smallest label would be drawn well under 9px
   (under 8.5, so that no frame scrolls for a hair), the drawing is set wide
   enough for 9 and scrolls in a frame of its own */
(function(){
  if(!window.matchMedia) return;
  var phone=matchMedia('(max-width:44rem)'),FLOOR=9;
  function smallest(s){
    var m=0;
    [].forEach.call(s.querySelectorAll('text'),function(t){
      if(!t.textContent.trim()) return;
      var c=t.getScreenCTM(); if(!c) return;
      var v=parseFloat(getComputedStyle(t).fontSize)*Math.hypot(c.a,c.b);
      if(v>0&&(!m||v<m)) m=v;
    });
    return m;
  }
  function frame(s){
    var o=document.createElement('div'),f=document.createElement('div'),cue=document.createElement('p'),name=s.getAttribute('aria-label')||'';
    if(!name){ var t=s.querySelector('title'); name=t?t.textContent.trim():''; }
    f.className='__fs'; f.tabIndex=0; f.setAttribute('role','region');
    f.setAttribute('aria-label',(name?(name.length>110?name.slice(0,110).replace(/[\\s,;:]+\\S*$/,''):name.replace(/\\.$/,''))+', ':'')+'scrolls sideways');
    cue.className='__fs-cue'; cue.setAttribute('aria-hidden','true'); cue.textContent='Scroll sideways \u2192';
    o.className='__fso'; s.parentNode.insertBefore(o,s); o.appendChild(cue); o.appendChild(f); f.appendChild(s);
    s.classList.add('__fsd');
    /* a grid or flex cell would otherwise grow to the drawing's width */
    for(var a=o;a&&a!==document.body;a=a.parentElement)
      if(/grid|flex/.test(getComputedStyle(a.parentElement).display)) a.style.minWidth='0';
    f.addEventListener('scroll',function(){ f.classList.toggle('__end',f.scrollLeft+f.clientWidth>=f.scrollWidth-4); },{passive:true});
    /* a drawing whose left edge is mostly ground opens at its middle */
    if(s.getAttribute('data-open')==='middle') f.scrollLeft=(f.scrollWidth-f.clientWidth)/2;
  }
  function fit(){
    if(!phone.matches) return;
    [].forEach.call(document.querySelectorAll('svg[viewBox]'),function(s){
      if(s.classList.contains('__fsd')||s.closest('.flow,#__rb,#__rb-pill,#__long-idx,button,a')||s.parentElement.closest('svg')) return;
      var w=s.getBoundingClientRect().width; if(w<30) return;
      var m=smallest(s); if(!m||m>=FLOOR-.5) return;
      s.style.setProperty('--fsw',Math.ceil(w*FLOOR/m)+'px'); frame(s);
    });
    /* a canvas has no text to measure: it states the size it sets its words at,
       and its own script redraws it at the new width */
    [].forEach.call(document.querySelectorAll('canvas[data-words]:not(.__fsd)'),function(c){
      var r=c.getBoundingClientRect(),d=c.__wide||(c.__wide=+c.getAttribute('data-wide')||1100),m=c.getAttribute('data-words')*r.width/d;
      if(r.width<30||m>=FLOOR-.5) return;
      c.style.setProperty('--fsw',Math.ceil(d*FLOOR/c.getAttribute('data-words'))+'px'); frame(c); dispatchEvent(new Event('resize'));
    });
  }
  var due=null;
  function soon(){ clearTimeout(due); due=setTimeout(fit,120); }
  addEventListener('load',soon); addEventListener('resize',soon,{passive:true});
  document.addEventListener('toggle',soon,true); document.addEventListener('click',soon);
  if(document.fonts&&document.fonts.ready) document.fonts.ready.then(soon);
})();
/* the trail, for the pages without the bar (the tools) */
(function(){
  if(window.__trailed) return; window.__trailed=1;
  if('serviceWorker' in navigator && location.protocol.indexOf('http')===0){
    addEventListener('load',function(){setTimeout(function(){
      navigator.serviceWorker.register('sw.js').catch(function(){});},6000);});
  }
  try{
    var k='atlas.trail';
    var u=location.pathname.split('/').pop()||'index.html';
    var t2=JSON.parse(localStorage.getItem(k)||'{}');
    function put(key){
      if(t2[key]||Object.keys(t2).length<500){
        t2[key]=(t2[key]||0)+1;
        try{localStorage.setItem(k,JSON.stringify(t2));}catch(e){}
      }
    }
    put(u+location.hash);
    addEventListener('hashchange',function(){ put(u+location.hash); });
  }catch(e){}
})();
/* Passage return strip for standalone pieces. The address schema below is
   site.js's own atlas-url block, copied in by the build; check 10b fails
   when the two differ. */
__ATLAS_URL__
(function(){
  if(document.getElementById('passage-return')) return;
  try{
    if(location.hash && location.hash.length>1){
      var fid=decodeURIComponent(location.hash.slice(1));
      var tel=document.getElementById(fid);
      if(tel){
        var anc=tel.parentElement;
        while(anc){ if(anc.tagName==='DETAILS'&&!anc.open) anc.open=true; anc=anc.parentElement; }
      }
    }
  }catch(e){}
  try{
    var U=window.__atlasUrl;
    var raw=sessionStorage.getItem('atlas.return');
    if(!raw||!U) return;
    var ret=JSON.parse(raw);
    if(!ret||!ret.docUrl) return;
    var pageFile=location.pathname.split('/').pop()||'index.html';
    var destFile=String(ret.docUrl).split('#')[0].split('?')[0].split('/').pop();
    if(destFile && destFile!==pageFile) return;
    var role=new URLSearchParams(location.search).get('lens')||sessionStorage.getItem('lens')||ret.lens||'all';
    if(role!=='all'&&!Object.prototype.hasOwnProperty.call(U.ROLES,role)) role='all';
    var nav=document.createElement('nav');
    nav.id='passage-return';
    nav.className='passage-ret';
    nav.setAttribute('aria-label','Return to Atlas mark');
    var info=document.createElement('span');
    info.className='passage-ret-info';
    info.textContent=U.label(ret,role);
    var acts=document.createElement('span');
    acts.className='passage-ret-acts';
    var a=document.createElement('a');
    a.className='passage-ret-link';
    a.href=U.returnHref(ret,role);
    a.textContent='\\u2190 Return to exact Atlas mark';
    var x=document.createElement('button');
    x.type='button';
    x.className='passage-ret-x';
    x.setAttribute('aria-label','Dismiss Atlas return bar');
    x.textContent='\\u00d7';
    x.addEventListener('click',function(){ try{sessionStorage.removeItem('atlas.return');}catch(e){} nav.remove(); });
    acts.appendChild(a); acts.appendChild(x);
    nav.appendChild(info); nav.appendChild(acts);
    var rb=document.getElementById('__rb');
    if(rb&&rb.parentNode) rb.parentNode.insertBefore(nav,rb.nextSibling);
    else document.body.insertBefore(nav,document.body.firstChild);
  }catch(e){}
})();
</script>
<!--/__rbp-->
"""


def atlas_url_block():
    """The atlas-url block of site.js, verbatim: the one spelling of the
    Atlas address, shared by site.js, atlas.html and the standalone return
    script."""
    src = open(os.path.join(ROOT, "site.js"), encoding="utf-8").read()
    m = re.search(r"/\* atlas-url:begin.*?/\* atlas-url:end \*/", src, flags=re.S)
    if not m:
        raise SystemExit("site.js: the atlas-url:begin/end block is missing")
    return m.group(0)


RETURN_PILL = RETURN_PILL.replace("__ATLAS_URL__", atlas_url_block())

# Every fragment the build has ever injected into a piece page. A page is
# cleaned against all of them before a fresh bar goes in, so running the
# build twice leaves the page exactly as running it once did. Without this
# the injections stacked: the second run left a stray half-bar behind.
_HIRE_BLOCK = r"<!--__hire-->.*?<!--/__hire-->"
_SENTINEL = [
    _HIRE_BLOCK,
    r"\n?<!--__rb-->.*?<!--/__rb-->\n?",
    r"\n?<!--__rbp-->.*?<!--/__rbp-->\n?",
    r"<!--__plate-->.*?<!--/__plate-->",
    r"<!--__opened-->.*?<!--/__opened-->",
]
_INJECTED = [
    r"<!-- injected by the site build.*?-->",
    r'<style id="__rb-style">.*?</style>',
    r'<div id="__rb">.*?</div>',
    r'<nav id="__rb".*?</nav>',
    r'<span class="__rb-right">.*?</span>\s*</div>',
    r'<a id="__rb-pill"[^>]*>.*?</a>',
    r"<script>\s*\(function\(\)\{\s*var p=document\.getElementById\('__rb-pill'\).*?</script>",
]

def strip_injected(text):
    # The sentinel form is removed exactly as it was inserted, so a page that
    # has been through the build once is a fixed point: build it again and the
    # file does not change. The legacy shapes below clean pages injected by an
    # earlier version of this script, which had no sentinels.
    for pat in _SENTINEL:
        text = re.sub(pat, "", text, flags=re.S)
    for pat in _INJECTED:
        text = re.sub(pat + r"\s*", "", text, flags=re.S)
    return text


_BODY_TAG = re.compile(r"<body\b[^>]*>", re.I)

def _body_tag(text):
    """The opening body tag, ignoring anything a comment has already claimed.
    One piece explains in a head comment that "the one script sits at the end
    of <body>", and a plain search for the tag matched that sentence. The
    return bar was injected into the middle of the comment, which split it in
    two: the head ended at the injected div, the canonical and the Open Graph
    tags fell into the body, and the rest of the comment printed on the page
    as text. Comment spans are skipped, so only a real tag can match."""
    pos = 0
    while True:
        c = text.find("<!--", pos)
        m = _BODY_TAG.search(text, pos, c if c != -1 else len(text))
        if m:
            return m
        if c == -1:
            return None
        end = text.find("-->", c + 4)
        if end == -1:
            return None                      # unterminated: nothing to inject into
        pos = end + 3


def piece_row(p):
    if not p:
        return ""
    return (f'<span class="dossier-origin">{SURF_LABEL[p["surface"]]}</span>'
            f'<span class="dossier-counts">{", ".join(cn(p[k], k[:-1]) for k in ("words", "figures", "tables") if p[k])}</span>'
            + cites_span(p))


def cites_span(p):
    """The count of linked pieces, printed only where there is one."""
    if not linked_pieces(p["slug"]):
        return ""
    return f'<span class="dossier-cites">Linked pieces: {linked_pieces(p["slug"])}</span>'


def dossier_chrome_css():
    """Copy the shared register grammar into the existing standalone bar.
    Its selectors and tokens are scoped to the bar, so legacy piece styles
    keep their own layout. An incomplete source returns no fragment; Check
    40 then refuses the missing contract with the rest of its readback."""
    try:
        css = open(os.path.join(OUT, "site.css"), encoding="utf-8").read()
    except OSError:
        return ""
    marked = re.search(r"/\* dossier-type:start \*/(.*?)/\* dossier-type:end \*/", css, re.S)
    if not marked:
        return ""
    clean = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    block = re.sub(r"/\*.*?\*/", "", marked.group(1), flags=re.S).strip()
    rules = list(re.finditer(r"([^{}]+)\{([^{}]*)\}", block))
    if not rules or re.sub(r"[^{}]+\{[^{}]*\}", "", block).strip():
        return ""
    scoped = []
    for rule in rules:
        selectors = [s.strip() for s in rule.group(1).split(",")]
        if any(not s.startswith(".") or "@" in s for s in selectors):
            return ""
        scoped.append(",".join("#__rb " + s for s in selectors) + "{" + rule.group(2) + "}")
    names = ("meta-size", "meta-track", "meta-weight", "thead-weight", "radius",
             "ink-2", "ink-3", "rule", "rule-strong")
    palette_patterns = (
        (r":root\s*\{([^{}]*)\}", "#__rb", ""),
        (r':root:where\(:not\(\[data-theme="light"\]\)\)\s*\{([^{}]*)\}',
         ':root:where(:not([data-theme="light"])) #__rb', "@media (prefers-color-scheme:dark)"),
        (r':root\[data-theme="dark"\]\s*\{([^{}]*)\}', ':root[data-theme="dark"] #__rb', ""))
    palettes = []
    base = {}
    for pattern, selector, media in palette_patterns:
        match = re.search(pattern, clean, re.S)
        if not match:
            return ""
        declared = dict(re.findall(r"--([a-z0-9-]+)\s*:\s*([^;{}]+);", match.group(1)))
        values = dict(base)
        values.update({name: declared[name].strip() for name in names if name in declared})
        if any(name not in values for name in names):
            return ""
        if not base:
            base = values
        rendered = selector + "{" + "".join("--%s:%s;" % (name, values[name]) for name in names) + "}"
        palettes.append(media + "{" + rendered + "}" if media else rendered)
    return "\n".join(["/* dossier-chrome:start */"] + palettes + scoped + ["/* dossier-chrome:end */"])

def from_line(p):
    """The built_from line's own markup: label plus complement, or the
    sentinel on its own."""
    bf = p["built_from"].strip()
    if bf == NOT_DECLARED:
        return esc(bf)
    # a recorded line that opens "Built on" or "Built by" says it already
    if bf[:6].lower() == "built ":
        return esc(bf)
    return f'<b>Built from</b> {esc(bf)}'

def piece_from(p):
    """The built_from line, one per piece, in the owner's words. Rendered by
    the build so it can never drift from content/pieces.json; check 17 refuses
    a piece without one, or one with an em dash."""
    if not p or not (p.get("built_from") or "").strip():
        return ""
    line = from_line(p)
    how = "How it was made, with AI assistance" if re.search(r"\bAI\b", html.unescape(line)) else "How it was made"
    return f'<details class="__rb-from"><summary>{how}</summary><p>{line}</p></details>'

_FROM_BLOCK = re.compile(r"\s*<!--__from-->.*?<!--/__from-->", re.S)

def own_from(path, p):
    """A converted note carries the site's own header and no bar, so its
    built_from line stands in the masthead, in a block the build owns. The
    block is refilled on every run and written only when it changes."""
    if not p or not (p.get("built_from") or "").strip():
        return False
    text = open(path, encoding="utf-8", errors="ignore").read()
    # Reuse the existing measurement exclusion: metadata is chrome, not prose.
    block = ('<!--__from--><p class="dossier" id="__rb-from" data-dossier="%s">%s</p>'
             '<p class="docfrom">%s</p><!--/__from-->'
             % (esc(p["slug"]), piece_row(p), from_line(p)))
    new = _FROM_BLOCK.sub("", text)
    m = re.search(r'(<div class="docmeta">.*?</div>)(\s*</header>)', new, re.S)
    if not m:
        m = re.search(r'(<p class="dek">.*?</p>)(\s*</header>)', new, re.S)
    if not m:
        return False
    new = new[:m.end(1)] + "\n        " + block + new[m.end(1):]
    if new != text:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(new)
    return True


LONG_WORDS = 5000
_LONG_BLOCK = re.compile(r"\s*<!--__long-->.*?<!--/__long-->", re.S)

def own_long(path, p):
    """The reading kit for a piece over LONG_WORDS measured words: a section
    index built from the same anchors the Atlas harvests, a reading position
    kept in localStorage, a 66ch measure for running text, tabular figures in
    tables only, and print rules that keep figures whole. One owned block
    before </body>, refilled on every run; removed if the piece falls under
    the threshold."""
    text = open(path, encoding="utf-8", errors="ignore").read()
    long_ = bool(p) and int(p.get("words") or 0) > LONG_WORDS
    block = ('<!--__long--><link rel="stylesheet" href="%s"><script src="%s" defer></script><!--/__long-->'
             % (asset("long.css"), asset("long.js"))) if long_ else ""
    new = _LONG_BLOCK.sub("", text)
    if block:
        i = new.lower().rfind("</body>")
        new = (new[:i] + "\n" + block + "\n" + new[i:]) if i != -1 else new + block
    if new != text:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(new)
    return long_


# Standalone documents do not necessarily load site.css. Keep their contact
# panel self-contained, using the same paper, text and link pairs as the bar.
HIRE_STYLE = """
<style>
#__rb-hire{
  display:block;box-sizing:border-box;width:100%;min-width:0;max-width:100%;
  --u:max(16px,1rem);--g:clamp(20px,4vw,48px);
  padding:1.6rem var(--g);margin:1.5rem auto 0;
  border-block:1px solid #ddd9cf;background:#faf9f6;color:#16150f;
  font:500 15px/1.5 InterVar,system-ui,sans-serif;letter-spacing:normal;
  text-align:left;text-transform:none;white-space:normal;overflow-wrap:anywhere
}
@media (min-width:100rem){#__rb-hire{--u:clamp(16px,min(8px + .5vw,1.76svh),20px)}}
#__rb-hire > div{max-width:none;margin:0;padding-inline:max(0px,50% - var(--u)*41 + var(--g))}
/* inside a piece's own column the column is the edge, so it adds none */
:not(body) > #__rb-hire,:not(body) > #__rb-hire > div{padding-inline:0}
#__rb-hire > div > *{max-width:70ch}
#__rb-hire .hire-links{display:flex;flex-wrap:wrap;gap:.5rem 1.25rem;margin-block:.65rem}
#__rb-hire a{color:#14509b;font:inherit;text-decoration:underline;text-underline-offset:.2em}
#__rb-hire a:focus-visible{outline:2px solid currentColor;outline-offset:3px}
#__rb-hire .hire-source{font-size:13px;font-weight:400}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]) #__rb-hire{background:#0d0e11;color:#f3f3f0;border-color:#26282d}
  :root:not([data-theme="light"]) #__rb-hire a{color:#8fb6ee}
}
:root[data-theme="dark"] #__rb-hire{background:#0d0e11;color:#f3f3f0;border-color:#26282d}
:root[data-theme="dark"] #__rb-hire a{color:#8fb6ee}
</style>
"""


def hire_end(p):
    if not p:
        return ""
    eligible = p["surface"] == "independent" or p["k"] == "Tool"
    role = next((r for r in LENSES if p["slug"] in r.get("pieces", [])), None)
    # A lens leaves the remaining featured rows at the end of the statement.
    routed = role is not None or p in featured_pieces()[:HOME_ROWS]
    if not eligible and not routed:
        return ""
    degree = next((e["credential"] for e in RESUME_D.get("education", []) if e.get("credential")), "")
    intro = esc(SHORT) + (", " + esc(degree) if degree else "") + "."
    if COOP_TERM:
        intro += f" Available for co-op {esc(COOP_TERM)}."
    more = f'<a class="hire-more" href="index.html?lens={esc(role["id"])}#{esc(role["id"])}">More {esc(role["label"])} work</a>' if role else ""
    source = ""
    if (p.get("built_from") or "").strip():
        source_id = ' id="__rb-from"' if p["k"] == "Tool" else ""
        source = f'<div class="hire-source"{source_id}>{from_line(p)}</div>'
    attrs = extra = ""
    if routed:
        # Some pieces run entirely without site.js or site.css. Keep the
        # enhancement in the build-owned block and the original links intact.
        roles = esc(json.dumps({r["id"]: r["label"] for r in LENSES}, ensure_ascii=True))
        hidden = " hidden" if not eligible else ""
        attrs = f' data-hire-roles="{roles}"{hidden}'
        extra = r"""<style>
#__rb-hire[hidden]{display:none}
.hire-back-standalone{display:block;padding:.6rem clamp(1rem,4vw,2rem);background:#faf9f6;color:#14509b;font:500 13px/1.35 system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .hire-back-standalone{background:#0d0e11;color:#8fb6ee}}
:root[data-theme="dark"] .hire-back-standalone{background:#0d0e11;color:#8fb6ee}
</style><script>
document.addEventListener('DOMContentLoaded', function hire() {
  if (document.prerendering) { document.addEventListener('prerenderingchange', hire, {once: true}); return; }
  var nav = document.getElementById('__rb-hire');
  var roles;
  try { roles = JSON.parse(nav.dataset.hireRoles); } catch (e) { return; }
  // A piece may replace its address during startup (Predictive History
  // keeps only the fragment). The navigation entry retains the arrival URL.
  var search = location.search;
  if (!search && window.performance && performance.getEntriesByType) {
    var entry = performance.getEntriesByType('navigation')[0];
    if (entry) search = new URL(entry.name).search;
  }
  var role = new URLSearchParams(search).get('lens'), at = '', has = Object.prototype.hasOwnProperty;
  if (!role) { try { role = sessionStorage.getItem('lens'); } catch (e) {} }
  if (role && has.call(roles, role)) { at = role; try { sessionStorage.setItem('lens', role); } catch (e) {} }
  // opened from a scene on the home page: the way back is that scene, whether
  // or not the reader has chosen a role (build/home/06-back.js leaves the note)
  try {
    var from = JSON.parse(sessionStorage.getItem('from') || 'null');
    if (from && from.to === location.pathname.split('/').pop() && has.call(roles, from.role)) { role = from.role; at = from.at; }
  } catch (e) {}
  if (!at) return;
  var label = roles[role];
  var hrefFor = window.__hrefFor || function (dest, st) {
    var h = dest.indexOf('#') >= 0 ? dest.slice(dest.indexOf('#')) : '';
    var base = h ? dest.slice(0, dest.indexOf('#')) : dest;
    var u = new URL(base, location.href);
    if (st && st.lens && st.lens !== 'all') u.searchParams.set('lens', st.lens);
    else u.searchParams.delete('lens');
    var file = u.pathname.split('/').pop() || 'index.html';
    return file + u.search + h;
  };
  var target = hrefFor('index.html#' + at, { lens: role });
  document.querySelectorAll('a[href*="resume.html"]').forEach(function (link) {
    var url = new URL(link.getAttribute('href'), location.href);
    if (url.origin === location.origin && /(^|\/)resume\.html$/.test(url.pathname)) {
      link.setAttribute('href', hrefFor('resume.html' + url.search + url.hash, { lens: role }));
    }
  });
  var more = nav.querySelector('.hire-more');
  if (!more) {
    more = document.createElement('a');
    more.className = 'hire-more';
    nav.querySelector('.hire-links').appendChild(more);
  }
  more.href = target;
  more.textContent = 'More ' + label + ' work';
  nav.hidden = false;
  var back = document.createElement('a');
  back.className = 'hire-back';
  back.href = target;
  back.textContent = 'Back to ' + label;
  var places = document.querySelector('#__rb .__rb-go, header.top nav.main');
  if (places) places.insertBefore(back, places.firstChild);
  else {
    back.classList.add('hire-back-standalone');
    document.body.insertBefore(back, document.body.firstChild);
  }
});
</script>"""
    return f"""{HIRE_STYLE}<nav id="__rb-hire" aria-label="Contact {esc(SHORT)}"{attrs}>
  <div>{intro}
    <div class="hire-links"><a href="resume.html">Resume</a>{hire_email()}{more}</div>
    {source}
  </div>
</nav>{extra}"""


def inject_hire(text, p):
    # Converted documents keep their original header. Insert only the
    # control, with no whitespace outside the markers in the authored bytes.
    buttons = '<div class="hbtns">'
    if buttons in text and 'class="hire"' not in text:
        text = text.replace(buttons, buttons + "<!--__hire-->" + hire_control() + "<!--/__hire-->", 1)
    # Some tools carry the shared footer without a conversion note, so
    # own_tail() does not rebuild it. Preserve the rest of that footer.
    footer = '<footer class="site">'
    if footer in text and 'class="hire-row"' not in text:
        text = text.replace(footer, footer + "<!--__hire-->" + hire_footer() + "<!--/__hire-->", 1)
    card = hire_end(p)
    if card:
        # Stay outside the converted footer's owned block.
        foot = re.search(r'<!--__foot-->|<footer\b', text, re.I)
        i = foot.start() if foot else text.lower().rfind("</body>")
        if i < 0:
            i = len(text)
        text = text[:i] + "<!--__hire-->" + card + "<!--/__hire-->" + text[i:]
    return text


# Tools written as a page to read down, not as an application that fills the
# screen: a menu above them covers nothing, and the floating pair did.
BARRED_TOOLS = ("would-you-sign.html", "would-you-pass.html", "disappearing-exception.html")


# the drawing of each of Home's scenes that stands in its own paper as well:
# slug, and what writes it (build/opened.py says where it stands there)
OPENED = {
    "flagged-in-hindsight": lambda: opened_wood(),
    "dollarama-desk": lambda: {"fig": exhibit_copy()["fpa"]["fig"]},
    "disappearing-exception": lambda: opened_steps(),
    "would-you-sign": lambda: {"fig": exhibit_copy()["tax"]["art"], "slips": exhibit_copy()["tax"]["fig"],
                               "css": open(os.path.join(ROOT, "site.css"), encoding="utf-8").read()},
}


def opened_wood():
    """The wood and the words beside it, as fig_readings() writes them for Home."""
    c = exhibit_copy()["audit"]
    f = lens_finding_facts()["audit"]
    return {"fig": c["fig"], "say": f'<p class="ex-fig"><b>{esc(f["fig"])}</b> <span>{esc(c["unit"])}</span></p>'
                                    f'<p class="ex-v" aria-live="polite">{esc(c["say"])}</p>'}


def opened_ready():
    """A browser that can makes a scene's paper ready while the reader still
    points at its link, so that it opens with its drawing drawn."""
    to = ["/%s.html" % s for s in OPENED] + ["/would-you-pass.html"]
    return ('<script type="speculationrules">%s</script>\n'
            % json.dumps({"prerender": [{"where": {"href_matches": to}, "eagerness": "moderate"}]}, separators=(",", ":")))


def opened_steps():
    """The price steps, and the total over them, as Home has them."""
    c, f = exhibit_copy()["data"], lens_finding_facts()["data"]
    return {"fig": c["fig"], "say": f'<p class="ex-fig" aria-live="polite"><b>{esc(f["fig"])}</b> <span>{esc(c["unit"])}</span></p>'}


def add_return(path, up="index.html", upname="Home", bar=True, p=None):
    """Give a standalone piece a way back into the site. Any earlier injection
    is stripped first, so a page never ends up carrying two."""
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return
    before = text
    text = inject_hire(strip_injected(text), p)
    # the drawing the reader came from, in the head of the pieces on Selected
    if p:
        text = heads.put(text, p["slug"], claim_runs() if p["slug"] == "crucible-cockpit" else None)
        # and the drawing Home has of its claim, opened into it
        text = opened.put(text, p["slug"], OPENED)
    # Transcript appendices get the return bar but have no piece metadata
    # pass. Give them the shared icon so Chromium never asks for favicon.ico,
    # and the theme script, so a transcript opens in the theme its run did.
    if p is None and not re.search(r'<link\b[^>]*\brel=["\']icon["\']', text, re.I):
        icon = (f'<!--__hire--><link rel="icon" href="{FAVICON}">{THEME_JS}'
                f'<link rel="stylesheet" href="{asset("pieces.css")}">{title_style("h1")}<!--/__hire-->')
        text = text.replace("</head>", icon + "</head>", 1)

    # A page under the site's own header needs no second name and menu: it
    # takes the facts alone, below that header. A case is a tool with no page
    # furniture of its own, so it takes the name and menu alone; what it was
    # made from stands in its end card.
    under = bar and '<header class="top">' in text
    case = bar and p is not None and p["k"] == "Tool"
    links = '<a id="__rb-pill" href="__UP__">&#8592; __UPNAME__</a>' if bar else ""
    pill = RETURN_PILL.replace("__PILLS__", links).replace("__UPNAME__", upname).replace("__UP__", up)
    if not bar and '<header class="top">' not in text:
        # under the site's own header the row would only say it twice
        row = TOOL_ROW.replace("__NAME__", esc(SHORT)).replace("__UPNAME__", upname).replace("__UP__", up)
        m = _body_tag(text)
        text = (text[:m.end()] + row + text[m.end():]) if m else (row + text)
    if bar:
        places = "".join(f'<a href="{u}">{t}</a>' for u, t in NAV)
        top = (RETURN_BAR.replace("__NAME__", esc(SHORT)).replace("__NAV__", places)
               .replace("__SUN__", icon_named("sun", "__rb-sun")).replace("__MOON__", icon_named("moon", "__rb-moon"))
               .replace("__DOSSIER__", esc(p["slug"]) if p else "")
               .replace("__DOSSIER_CSS__", dossier_chrome_css())
               .replace("__ROW__", piece_row(p)).replace("__FROM__", piece_from(p)))
        if not p:
            top = top.replace('  <span class="__rb-row dossier" data-dossier=""></span>\n', "")
        if case:
            top = re.sub(r'  <span class="__rb-row dossier".*?(?=</nav>)', "", top, flags=re.S)
        if under:
            top = re.sub(r'  <a class="__rb-home".*?(?=  <span class="__rb-row)', "", top, flags=re.S)
            top = top.replace('<nav id="__rb" aria-label="Portfolio">', '<div id="__rb" class="__rb-under">').replace("</nav>\n<script>", "</div>\n<script>")
        m = re.search(r'<header class="top">.*?</header>', text, re.S) if under else _body_tag(text)
        text = (text[:m.end()] + top + text[m.end():]) if m else (top + text)
    i = text.lower().rfind("</body>")
    text = (text[:i] + pill + text[i:]) if i != -1 else (text + pill)
    if text != before:
        open(path, "w", encoding="utf-8").write(text)


# ------------------------------------------- converted pieces' own chrome ----
# Twenty-two pieces were converted from notes and carried a copy of the site
# footer made on the day of conversion, so each one told a reader the site
# held 48 pieces long after it held 61, and each said it was converted at
# build time, which no build step does. The sentence and the footer are chrome
# and the build owns them now, inside two marked blocks. Nothing outside the
# blocks is touched, and the pass proves it: the readable text of the piece
# with the blocks cut out is compared before and after, byte for byte.
DOCEND = {
    "md": ("Converted once from my own markdown note by a script outside this "
           "repository. The HTML is the record, and this page is the published "
           "form of it. <a href=\"colophon.html\">How the site counts it</a>."),
    "doc": ("Converted once from my own Word document by a script outside this "
            "repository. The HTML is the record, and this page is the published "
            "form of it. <a href=\"colophon.html\">How the site counts it</a>."),
}
TAIL_PROBLEMS = []
TAIL_KINDS = {}

def _piece_footer():
    """The generated pages' footer, with the three heading ids the hand-copied
    footers carried, so an anchor that resolved yesterday resolves today."""
    m = re.search(r'<footer class="site">.*?</footer>', foot(), re.S)
    f = m.group(0)
    # No keyboard button and, below, no keyboard sheet: the measurement counts
    # hidden text, so a sheet of shortcut prose in 22 pieces would add some
    # forty invisible "words" to each of them. A piece keeps the dialog and
    # the manifest it always carried and nothing that is not read.
    f = re.sub(r'\s*&middot;\s*<button id="keysbtn"[^>]*>keyboard</button>', "", f)
    f = f.replace('<h2>%s</h2>' % esc(SHORT), '<h2 id="alex-rajcoomar">%s</h2>' % esc(SHORT), 1)
    f = f.replace('<h2>Sections</h2>', '<h2 id="sections">Sections</h2>', 1)
    f = f.replace('<h2>This site</h2>', '<h2 id="this-site">This site</h2>', 1)
    return f

_DOCEND_OLD = re.compile(r'<p class="docend">.*?</p>', re.S)
_DOCEND_NEW = re.compile(r'<!--__docend (md|doc)-->.*?<!--/__docend-->', re.S)
_FOOT_OLD = re.compile(r'<footer class="site">.*?</footer>', re.S)
_FOOT_NEW = re.compile(r'<!--__foot-->.*?<!--/__foot-->', re.S)
# the search dialog and its manifest, hand-copied on the day of conversion:
# the manifest listed 48 pieces and the box said so in its placeholder
_TAIL_OLD = re.compile(r'<!-- Search across every piece\..*?<script>\s*window\.WORK\s*=.*?</script>', re.S)
_TAIL_NEW = re.compile(r'<!--__tail-->.*?<!--/__tail-->', re.S)

def _piece_tail():
    """The generated pages' search dialog, keyboard sheet and manifest, which
    is everything foot() emits between the footer and the script tag."""
    m = re.search(r'</footer>\s*(.*?)\s*<script src="site\.js', foot(), re.S)
    tail = m.group(1)
    tail = re.sub(r'<!-- The keyboard routes.*?<dialog class="keys" id="keysheet".*?</dialog>\s*', "", tail, flags=re.S)
    # the provenance dialog and its data serve the generated pages' counted
    # numbers; a piece carries neither the script that opens it nor numbers
    # that open, and its one word would be counted as the piece's
    tail = re.sub(r'<!-- A counted number opens here.*?<dialog class="prov" id="prov".*?</dialog>\s*', "", tail, flags=re.S)
    tail = re.sub(r'<script type="application/json" id="defs">.*?</script>\s*', "", tail, flags=re.S)
    return tail

def _outside_tail(text):
    """The file with the two owned regions cut out: raw bytes, and the readable
    text of what remains."""
    t = _DOCEND_NEW.sub("", text)
    t = _DOCEND_OLD.sub("", t)
    t = _FOOT_NEW.sub("", t)
    t = _FOOT_OLD.sub("", t)
    t = _TAIL_NEW.sub("", t)
    t = _TAIL_OLD.sub("", t)
    r = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", t, flags=re.S | re.I)
    r = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", r))).strip()
    return t, r

def own_tail(path):
    """Rewrite the conversion sentence and the footer of a converted piece.
    Returns True if the file carries the blocks. Idempotent: the markers are
    found and refilled, so a second run writes nothing."""
    text = open(path, encoding="utf-8", errors="ignore").read()
    m = _DOCEND_NEW.search(text)
    if m:
        kind = m.group(1)
    else:
        m = _DOCEND_OLD.search(text)
        if not m:
            return False
        kind = "doc" if "Word document" in m.group(0) else "md"
    mf = _FOOT_NEW.search(text) or _FOOT_OLD.search(text)
    if not mf:
        return False
    raw_before, read_before = _outside_tail(text)
    new_docend = '<!--__docend %s--><p class="docend">%s</p><!--/__docend-->' % (kind, DOCEND[kind])
    text = text[:m.start()] + new_docend + text[m.end():]
    mf = _FOOT_NEW.search(text) or _FOOT_OLD.search(text)
    text = text[:mf.start()] + "<!--__foot-->" + _piece_footer() + "<!--/__foot-->" + text[mf.end():]
    mt = _TAIL_NEW.search(text) or _TAIL_OLD.search(text)
    if mt:
        text = text[:mt.start()] + "<!--__tail-->" + _piece_tail() + "<!--/__tail-->" + text[mt.end():]
    raw_after, read_after = _outside_tail(text)
    f = os.path.basename(path)
    if raw_before != raw_after:
        TAIL_PROBLEMS.append("%s: bytes outside the owned blocks changed" % f)
    if read_before != read_after:
        TAIL_PROBLEMS.append("%s: readable text outside the owned blocks changed" % f)
    TAIL_KINDS[f] = kind
    old = open(path, encoding="utf-8", errors="ignore").read()
    if text != old:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(text)
    return True


# ------------------------------------------------------- piece titles ----
# The <title> of a piece was hand-written on the day the piece was made and
# carried its own separator and suffix. The build owns it now the way it
# owns the meta block, but only where the tag read as the piece's title plus
# a separator plus a suffix; a tag that says something else is content and
# is listed for the owner instead.
#
# The suffix is the piece's own subtitle, not the site's name. A search
# result already prints the site on its own line and the name is in the
# host, so spending the tag on it bought nothing and cost the descriptor
# the tag used to carry: "Not Significant - An essay on the accounting of
# harm" had become "Not Significant - Alex Rajcoomar". The subtitle is the
# same string the statement and every shelf row print under the title, so
# editing it in admin.html corrects the tab, the search result and the link
# preview at once.
_TITLE = re.compile(r"<title>(.*?)</title>", re.S | re.I)

def piece_title(p):
    """The tag, the tab and the link preview all say the same thing: the
    piece, then what it is."""
    s = (p.get("s") or "").strip()
    return "%s \u00b7 %s" % (p["t"], s) if s else p["t"]

TITLE_SKIPPED = []
TITLE_ALONE = []
TITLE_PROBLEMS = []

def own_title(path, p):
    text = open(path, encoding="utf-8", errors="ignore").read()
    m = _TITLE.search(text)
    if not m:
        return False
    cur = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()
    want = piece_title(p)
    if cur == want:
        return True
    t = p["t"].strip()
    if cur == t:
        # the title alone, no separator and no suffix: nothing to own
        TITLE_ALONE.append(p["slug"])
        return False
    rest = cur[len(t):] if cur.startswith(t) else None
    if rest is None or not re.match(r"^\s*[\u2014\u2013\u00b7|:-]\s+.+$", rest):
        TITLE_SKIPPED.append((p["slug"], cur))
        return False
    new = text[:m.start()] + "<title>%s</title>" % esc(want) + text[m.end():]
    if text[:m.start()] + text[m.end():] != new[:m.start()] + new[m.start() + len("<title>%s</title>" % esc(want)):]:
        TITLE_PROBLEMS.append("%s: bytes outside <title> changed" % os.path.basename(path))
    os.chmod(path, 0o644)
    open(path, "w", encoding="utf-8").write(new)
    return True


# --------------------------------------------------- piece page heads ----
# Every piece is a standalone file with its own <head>, written at different
# times by different converters. That is how twenty-two of them ended up
# claiming their canonical URL was /none: the converter was handed the string
# "none" to switch off the nav highlight and it reached the canonical too.
# Hand-maintained head tags drift, so the build owns them now. The values come
# from content/pieces.json, which means editing a title in the editor also
# corrects the search-engine and link-preview copy for that piece.

def _card_for(p):
    """The link-preview image. A piece keeps its own card if one has been
    rendered; otherwise it falls back to the site card, which is always
    present, so a page never advertises an image that 404s."""
    own = "cards/" + p["slug"] + ".png"
    return own if os.path.exists(os.path.join(OUT, own)) else "og-card.png"

# One theme on every page. A piece styles itself off data-theme on <html>, so
# this puts the reader's stored choice there before first paint, and dark where
# there is none, as the main pages do. A toggle inside a piece is mirrored back
# to the same place; __theme() presses a piece's own toggle where it has one,
# because some redraw their charts on it. A choice made in another tab, or on
# the page a reader comes back from, is taken up as well. Paper is white: a
# page prints in its light theme and goes back to the reader's afterwards.
THEME_JS = """<script>
(function(){
  var d=document.documentElement,t='dark',paper=false;
  function kept(){ try{ return localStorage.getItem('theme')==='light'?'light':'dark'; }catch(e){ return t; } }
  function set(v){
    if(v===d.getAttribute('data-theme')) return;
    var own=document.getElementById('themeBtn')||document.getElementById('themebtn');
    if(own) own.click();
    if(d.getAttribute('data-theme')!==v) d.setAttribute('data-theme',v);
  }
  t=kept(); d.setAttribute('data-theme',t); window.__theme=set;
  new MutationObserver(function(){
    var v=d.getAttribute('data-theme');
    if(v!=='light'&&v!=='dark'){ d.setAttribute('data-theme','dark'); return; }
    if(paper||v===t) return;
    t=v; try{ localStorage.setItem('theme',v); }catch(e){}
  }).observe(d,{attributes:true,attributeFilter:['data-theme']});
  addEventListener('storage',function(e){ if(e.key==='theme') set(kept()); });
  addEventListener('pageshow',function(e){ if(e.persisted) set(kept()); });
  addEventListener('beforeprint',function(){ paper=true; set('light'); });
  addEventListener('afterprint',function(){ set(t); setTimeout(function(){ paper=false; },0); });
})();
</script>"""

_HEAD_START, _HEAD_END = "<!--__meta-->", "<!--/__meta-->"

# The pieces were written before the site had a mark, so twenty-six of them
# showed a blank tab icon and asked the server for a favicon.ico that is not
# there. One definition, used by the shell pages and injected into the pieces.
# The tab icon is the monogram reduced to what a 16px square can hold: the
# A and the R's leg, at 3.3 times the authored stroke, which puts the thinnest
# line over one device pixel. The bowl is dropped because its counter falls to
# about a pixel and a quarter at that size and fills in.
FAVICON = marks_mod.favicon_uri("#16150f", "#faf9f6")

# Which element is a piece's title, for the piece whose page holds more than
# one top heading, or none. Everywhere else it is the page's one h1; a note
# that was converted shows its title in the masthead, and there it is that.
TITLE_AT = {
    "revenue-recognition.html": ".hero-title",
    "price-of-divergence.html": "h1.title",
    "afm291-field-manual.html": "#afm-291-midterm-01-field-manual",
    "law-arena.html": "#scr-home h1",
    "skill-forge.html": "#scr-home h1",
    "practice-arena.html": "#scr-home h1",
    "daily-learning-cockpit.html": "header .brand",
}

# The pieces drawn before the site had one voice: a system sans or a book serif,
# bold titles, tinted cards, an accent of their own. voice.css gives them the
# site's. Left out on purpose: the pieces made in the shared frame, the notes
# that site.css already dresses, and the sheets laid out for letter paper
# (a wider face there would push a line onto the next page).
OLD_VOICE = {u + ".html" for u in """
brittle-network price-of-divergence ifrs15-judgment-trainer ifrs15-verification-memo zakaria-putin-audited
predictive-history predictive-history-archive the-trillion-dollar-vintage whose-losses-count not-significant
global-spending-and-wealth heartbeat-budget exam-day-final-load daily-learning-cockpit afm321-baby-us-investing
afm321-retirement-plan afm291-revenue-atlas business-law-primer law-arena skill-forge afm291-study-system
practice-arena econ102-exam-trainer revenue-recognition afm291-inventory-gap-map econ102-visual-reference
positive-vs-normative kennedy-dossier monroe-case-file transformers-study-guide spanish-a1-cafe""".split()}

def title_at(url, text):
    if url in TITLE_AT:
        return TITLE_AT[url]
    return ".docmast-h1" if 'class="docmast-h1"' in text or '<header class="docmast">' in text else "h1"

def title_style(sel):
    """The title is named, so the browser can move the title that was pressed
    into it, and its box is its words, so the move keeps their proportions. The
    page opts in here and not in a linked sheet: a sheet that arrives after the
    first frame is too late, and the browser then drops the move with an error."""
    return ('<style id="__title">@view-transition{navigation:auto}'
            '@media (prefers-reduced-motion:reduce){@view-transition{navigation:none}}'
            '%s{view-transition-name:piece-title;width:fit-content}</style>' % sel)

def head_block(p):
    url  = SITE_URL + "/" + p["url"]
    desc = (p.get("blurb") or p.get("s") or "").strip()
    # 160, not 300: a search result shows about that much and the rest is cut
    # mid-word by the engine rather than mid-sentence by us.
    if len(desc) > 160:
        desc = desc[:157].rsplit(" ", 1)[0].rstrip(",;:") + "\u2026"
    title = piece_title(p)
    return f"""{_HEAD_START}
<meta name="color-scheme" content="{p.get('_scheme', 'light dark')}">
<meta name="description" content="{esc(desc)}">
{'<link rel="stylesheet" href="' + asset('figures.css') + '">' if p['slug'] == 'canadian-dcf-cca' else ''}
<link rel="icon" href="{FAVICON}">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
{'' if p.get("pwa") else '<link rel="manifest" href="site.webmanifest">'}
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{esc(SHORT)} \u00b7 portfolio">
<meta property="og:image" content="{SITE_URL}/{_card_for(p)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(p["t"])} \u00b7 {esc(SHORT)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE_URL}/{_card_for(p)}">
{THEME_JS}
<link rel="stylesheet" href="{asset('pieces.css')}">
{'<link rel="stylesheet" href="' + asset('voice.css') + '">' if p['url'] in OLD_VOICE else ''}
{title_style(p.get('_title') or 'h1')}
{_HEAD_END}"""

# One tag, matched properly: [^>]* is wrong for any tag whose attribute value
# can itself contain ">". The icon link is exactly that tag, because an SVG data
# URL carries "<svg ...>" inside href, and a pattern that stopped at the first
# ">" cut the tag in half and left the rest of the URL in the document as live
# markup. _ATTRS swallows a quoted value whole, so the match ends at the ">"
# that actually closes the tag.
_ATTRS = r'(?:[^>"\']|"[^"]*"|\'[^\']*\')*'

# the tags the build now owns, wherever an earlier converter left them
_OWNED = re.compile(
    r'\s*<link rel="canonical"' + _ATTRS + r'>'
    r'|\s*<meta property="og:(?:title|description|type|url|site_name|image(?::\w+)?)"' + _ATTRS + r'>'
    r'|\s*<meta name="twitter:(?:card|image)"' + _ATTRS + r'>'
    r'|\s*<link rel="icon"' + _ATTRS + r'>'
    r'|\s*<meta name="color-scheme"' + _ATTRS + r'>'
    r'|\s*<meta name="description"' + _ATTRS + r'>')

# What the old pattern left behind on twenty-two pages, still sitting in their
# <head>: the tail of the icon URL, reading as a real <rect> element. An
# element that cannot appear in <head> ends the head there, so the canonical,
# every Open Graph tag and the theme script landed in <body>, where a scraper
# does not look and a link preview does not resolve. Removed only after _OWNED
# has taken the intact icon links out, so this can never bite a good one: after
# that pass, anything ending in </svg>"> is an orphan by construction.
_ICON_DEBRIS = re.compile(
    r"\s*<rect\b" + _ATTRS + r"/?>\s*<text\b" + _ATTRS + r">[^<]*</text>\s*</svg>\">")

def normalise_head(path, p):
    """Replace whatever head metadata a piece carries with the generated block.
    Idempotent: the block is delimited, so a second run reproduces the file."""
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return False
    before = text
    # Declare what the document can actually do rather than what the site
    # wishes it did. Six pieces carry a fixed light palette and no dark rules:
    # a reader in dark mode was landing on a white page from a dark one, with
    # the browser's own scrollbars and form controls painted for the wrong
    # side. Saying "light" makes the browser agree with the page.
    # Test the document's own CSS, not the blocks this build injects into it:
    # the return bar carries its own dark rules, and the theme script mentions
    # data-theme, so both would make every piece look dark-capable.
    own = re.sub(r"<!--__rb-->.*?<!--/__rb-->", "", text, flags=re.S)
    own = re.sub(r"<!--__(meta|rbp|hire|long|plate)-->.*?<!--/__\1-->", "", own, flags=re.S)
    # A piece is dark-capable if it links the site stylesheet, which carries
    # the dark palette, or if its own CSS answers the media query. Six do
    # neither, and those are the ones that were flashing white at a reader who
    # had asked the whole site for dark.
    p["_scheme"] = ("light dark"
                    if re.search(r'href="site\.css', own)
                    or re.search(r"prefers-color-scheme\s*:\s*dark", own)
                    else "light")
    p["_title"] = title_at(p["url"], own)
    text = re.sub(re.escape(_HEAD_START) + r".*?" + re.escape(_HEAD_END) + r"\n?",
                  "", text, flags=re.S)
    text = _OWNED.sub("", text)
    i = text.lower().find("</head>")
    if i == -1:
        return False
    # scoped to the head: that is where the orphan does its damage, and it is
    # the only region where "</svg>\">" cannot be something a document meant
    head_txt = _ICON_DEBRIS.sub("", text[:i])
    text = head_txt + head_block(p) + "\n" + text[i:]
    if text != before:
        open(path, "w", encoding="utf-8").write(text)
    return True

_STALE_HOST = re.compile(r"\b([A-Za-z0-9][A-Za-z0-9-]*\.github\.io)\b")

def fix_stale_host(path):
    """Twenty-two pieces carry a footer that was generated before the site
    moved, and it printed the old address as the label on a link that already
    pointed at the new one. The address is not head metadata, so it survived
    the head rewrite; it is corrected here, wherever it appears, including in
    plain text where no URL parser would have found it."""
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return False
    fixed = _STALE_HOST.sub(lambda m: HOST if m.group(1) in FORMER_HOSTS else m.group(1), text)
    if fixed != text:
        open(path, "w", encoding="utf-8").write(fixed)
        return True
    return False


# The shared assets carry a content digest in their URL on every generated
# page, so a deploy can never serve yesterday's stylesheet against today's
# markup. The pieces that link those same assets referenced them bare, which
# is exactly that failure, made one visit longer by the service worker's
# cache-first strategy. Rewritten to the current digest on every build;
# idempotent because the digest is a function of the asset's content.
_ASSET_LINK = re.compile(
    r'\b(href|src)="(site\.css|figures\.css|site\.js|atlas\.js)(\?v=[0-9a-f]{8})?"')

def version_assets(path):
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return False
    fixed = _ASSET_LINK.sub(lambda m: f'{m.group(1)}="{asset(m.group(2))}"', text)
    if fixed != text:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(fixed)
        return True
    return False


# The converted notes carry two h1s: the site masthead's, copied in when the
# note was converted, and the document's own inside .docbody. Two h1s make
# the document read as two documents to heading navigation. The masthead is
# site furniture, so its h1 is demoted to a styled paragraph; the document's
# own h1, which is content, stays the page's one h1.
_DOCMAST_H1 = re.compile(
    r'(<header class="docmast">.*?)<h1>(.*?)</h1>', re.S)

def demote_docmast_h1(path):
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return False
    fixed = _DOCMAST_H1.sub(r'\1<p class="docmast-h1">\2</p>', text, count=1)
    if not re.search(r"<h1\b", fixed):
        # nothing else on the page is its title, so a screen reader has none
        fixed = re.sub(r'<p class="docmast-h1">(.*?)</p>', r'<h1 class="docmast-h1">\1</h1>', fixed, count=1, flags=re.S)
    if fixed != text:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(fixed)
        return True
    return False


# An image with no declared size claims no space until it loads, and the
# prose below it jumps down when it does. The size is measured from the
# file's own PNG header rather than typed, the same way every other number
# here is, and the declared height stays honest because site.css keeps
# img{height:auto}. Idempotent: a tag that already carries a width is left
# exactly as it is.
_IMG_TAG = re.compile(r"<img\b[^>]*>")

def _png_size(fp):
    try:
        with open(fp, "rb") as fh:
            head = fh.read(24)
    except OSError:
        return None
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", head[16:24])
    return (w, h) if w and h else None

def size_images(path):
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return 0
    count = [0]
    def fix(m):
        tag = m.group(0)
        if "width=" in tag or "height=" in tag:
            return tag
        src = re.search(r'src="([^"/]+\.png)"', tag)
        if not src:
            return tag
        wh = _png_size(os.path.join(OUT, src.group(1)))
        if not wh:
            return tag
        count[0] += 1
        end = "/>" if tag.endswith("/>") else ">"
        return tag[:-len(end)].rstrip() + f' width="{wh[0]}" height="{wh[1]}"' + end
    fixed = _IMG_TAG.sub(fix, text)
    if count[0] and fixed != text:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(fixed)
    return count[0]



# The nav on a converted piece was copied by hand when the piece was written,
# so it is frozen at whatever the site looked like that day. Thirty-one of them
# still list six sections and cannot reach the Atlas at all, which means the
# longest documents on the site have no route to the page built to index them.
# Rewritten from NAV on every build, the same way the head metadata is.
_NAV_BLOCK = re.compile(r'<header class="top">.*?</header>', re.S)

def normalise_nav(path):
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return False
    want = top_bar()
    fixed = _NAV_BLOCK.sub(lambda m: want, text)
    if fixed != text:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(fixed)
        return True
    return False



# A diagram a screen reader cannot see is a diagram that is not there. Twenty
# three figures across six documents carried no role and no label, so they were
# announced as nothing at all. The name comes from the heading the figure sits
# under, which is the only description the document actually contains, and it
# is numbered when a heading governs more than one figure so the reader can
# tell which of them they have reached.
_SVG_OPEN = re.compile(r"<svg\b([^>]*)>", re.I)
_HEADING = re.compile(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", re.S | re.I)

def label_figures(path):
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except Exception:
        return 0
    # the favicon is an SVG inside an attribute, not an element on the page
    # Blanked, not removed: every offset below indexes into `text`, so the
    # masked copy has to stay the same length or the insertions land in the
    # wrong place. Losing that is how the first version rewrote the same
    # twenty-three figures on every run without ever inserting anything.
    scan = re.sub(r'href="data:image/svg\+xml,[^"]*"',
                  lambda m: " " * len(m.group(0)), text)
    scan = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", lambda m: " " * len(m.group(0)),
                  scan, flags=re.S | re.I)

    hits = [m for m in _SVG_OPEN.finditer(scan)
            if "role=" not in m.group(1) and "aria-hidden" not in m.group(1)]
    if not hits:
        return 0

    names = []
    for m in hits:
        heads = _HEADING.findall(scan[:m.start()])
        raw = heads[-1] if heads else ""
        # a space per tag boundary, or a numeral in a span glues to the word
        # after it and the label reads "1The seven graphs"
        txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()
        # a section number lives in its own span, so it arrives glued to the
        # front of the name: "1 The seven graphs" is the numeral, not the title
        txt = re.sub(r"^[0-9]{1,2}[.\u00b7)]?\s+(?=[A-Za-z])", "", txt)
        names.append(txt or "Figure")

    counts = {}
    for n in names:
        counts[n] = counts.get(n, 0) + 1
    seen, out, n_done = {}, [], 0
    for m, base in zip(hits, names):
        if counts[base] > 1:
            seen[base] = seen.get(base, 0) + 1
            label = f"{base}, figure {seen[base]} of {counts[base]}"
        else:
            label = base
        out.append((m, label))

    for m, label in reversed(out):
        ins = ' role="img" aria-label="%s"' % esc(label)
        text = text[:m.start() + 4] + ins + text[m.start() + 4:]
        n_done += 1
    if n_done:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(text)
    return n_done


def own_flowcharts(path):
    """A flowchart a piece carries as source, drawn beside it; the source is
    hidden and stays the record. Refilled on every run, written on a change."""
    text = open(path, encoding="utf-8", errors="ignore").read()
    if "language-mermaid" not in text:
        return 0
    new, n = flowcharts.redraw(text)
    if new != text:
        os.chmod(path, 0o644)
        open(path, "w", encoding="utf-8").write(new)
    return n


def add_returns_everywhere():
    """Two things per standalone piece: the head metadata the build owns, and a
    way back into the site. The bar is skipped where a page already carries full
    navigation, and the tools get one quiet row of two links at the top, because
    a full bar over a full-screen application sits in the wrong place. The head is normalised on
    every piece regardless, including the converted notes."""
    # the generated pages carry full navigation; the editor and the islands
    # are the other pages that are not pieces
    shell = set(SHELL_PAGES) | set(claims.AUX)
    where, by_url = {}, {}
    for p in P:
        by_url[p["url"]] = p
        if p["surface"] == "independent":
            where[p["url"]] = ("research.html", "Research")
        elif p["c"] == "AFM 291":
            where[p["url"]] = ("afm291.html", "The vault")
        elif p["surface"] == "personal":
            where[p["url"]] = ("library.html", "Library")
        else:
            where[p["url"]] = ("coursework.html", "Coursework")
    tools = {p["url"] for p in P if p["k"] == "Tool"}
    n = heads = navs = figs_named = tails = titles = longs = 0
    # The nav runs over every hand-maintained page but the protected editor.
    # A page the reader can land on and cannot leave for the Atlas is the
    # defect being fixed.
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".html") and f not in SHELL_PAGES and f not in claims.AUX and f not in VERIFICATION:
            if normalise_nav(os.path.join(OUT, f)):
                navs += 1
            if own_tail(os.path.join(OUT, f)):
                tails += 1
            if f in by_url and own_title(os.path.join(OUT, f), by_url[f]):
                titles += 1
            # The typeface is self-hosted: any page still preloading it from
            # the CDN is rewritten to the local subset, so no request leaves
            # the origin. Runs on every hand-maintained page, because the CDN
            # preload was hand-copied the same way the nav was.
            fp = os.path.join(OUT, f)
            try:
                _t = open(fp, encoding="utf-8", errors="ignore").read()
            except Exception:
                _t = ""
            _t2 = re.sub(
                r"https://cdnjs\.cloudflare\.com/ajax/libs/inter-ui/[0-9.]+/"
                r"variable/InterVariable\.woff2",
                "InterVariable-sub.woff2", _t)
            if _t2 != _t:
                os.chmod(fp, 0o644)
                open(fp, "w", encoding="utf-8").write(_t2)

    for f in sorted(os.listdir(OUT)):
        if not f.endswith(".html") or f in shell or f in VERIFICATION:
            continue
        path = os.path.join(OUT, f)
        if f == "canadian-dcf-cca.html":
            own_valuation_lineage(path)
        if f in by_url and normalise_head(path, by_url[f]):
            heads += 1
        fix_stale_host(path)
        version_assets(path)
        own_flowcharts(path)
        figs_named += label_figures(path)
        size_images(path)
        demote_docmast_h1(path)
        longs += own_long(path, by_url.get(f))
        if 'class="docbar"' in open(path, encoding="utf-8", errors="ignore").read():
            own_from(path, by_url.get(f))
            original = open(path, encoding="utf-8").read()
            updated = inject_hire(re.sub(_HIRE_BLOCK, "", original, flags=re.S), by_url.get(f))
            if updated != original:
                open(path, "w", encoding="utf-8").write(updated)
            continue                      # converted notes already carry full navigation
        up, upname = where.get(f, ("index.html", "Home"))
        add_return(path, up, upname, bar=f not in tools or f in BARRED_TOOLS, p=by_url.get(f))
        n += 1
    add_returns_everywhere.longs = longs
    return n, heads, navs, figs_named, tails, titles


# --------------------------------------------------------------- write ----
ATLAS_BODY = r"""<section class="band atlas-band" id="atlas" data-sample-src="{sample_src}">
  <div class="shell atlas-grid">
    <div class="atlas-side">
      <div class="atlas-head">
      <div class="atlas-mark">{mark_atlas}</div>
      <p class="eyebrow accent kick"><span class="kick-l">Atlas</span> <span class="kick-r">Section index</span></p>
      </div>
      <h1 class="atlas-h1">Every section of everything, on one sphere.</h1>
      <p class="atlas-lede">{lede}</p>
      <p class="atlas-go"><a class="go" href="atlas.html?view=list#atlaslist">Browse as a list</a> <button type="button" id="preplay" class="go jsonly">Take the guided tour</button></p>
      <ul class="atlas-tally" aria-label="Documents by origin">{tally}</ul>
      <details class="atlas-enc"><summary>How to read the marks</summary><p>The {nsec} marks come from {ndocs} documents and one anchor for the author, at the north pole.</p><p>Area encodes section share, mark density contours count nearby headings rather than text volume, and word weight apportions each document&#8217;s measured words across its kept headings (pooled across owners when a heading is shared).</p>
      <div class="atlas-key">
          <ul class="akey-list dossier-key">
            <li><i class="ak ak-ind"></i><span class="dossier-term">Origin / independent</span><span class="dossier-detail">Independent work</span></li>
            <li><i class="ak ak-per"></i><span class="dossier-term">Origin / personal</span><span class="dossier-detail">Personal interest</span></li>
            <li><i class="ak ak-cou"></i><span class="dossier-term">Origin / coursework</span><span class="dossier-detail">Coursework, drawn as an outline</span></li>
            <li><i class="ak ak-too"></i><span class="dossier-term">Tool marks</span><span class="dossier-detail">Tools, one mark each, standing off the sphere: not headings</span></li>
            <li class="akey-wide"><i class="ak ak-shr"></i><span class="dossier-term">Shared headings</span><span class="dossier-detail">Headings carried by more than one document, standing off the surface by how many carry them; point at one and the fan to its documents is drawn</span></li>
            <li class="akey-wide"><i class="ak ak-vis"></i><span class="dossier-term">Reading record</span><span class="dossier-detail"><span id="aseen">Passages</span> this browser has opened, ringed. The record stays in this browser</span></li>
            <li class="akey-wide"><i class="ak ak-lnk"></i><span class="dossier-term">Citation chords</span><span class="dossier-detail">Point at any mark and chords join its document to the documents its text links, or that link it; each chord's tick sits nearer the linked one</span></li>
            <li class="akey-wide"><i class="ak ak-dsc"></i><span class="dossier-term">Document discs</span><span class="dossier-detail">A document's disc, a hairline: two thirds of its share of the sphere, settled clear of every other disc; the document under the pointer, or faced by the home sphere, has its disc drawn in the chord colour</span></li>
            <li class="akey-wide"><i class="ak ak-zon"></i><span class="dossier-term">Origin zones</span><span class="dossier-detail">The two parallels that bound the origins' zones: independent work north of the first, coursework between them, personal interest south of the second</span></li>
            <li class="akey-wide"><i class="ak ak-aut"></i><span class="dossier-term">Author datum</span><span class="dossier-detail">The author, one anchor at the north pole, above Alex&#8217;s own independent work: an origin of its own, its zone, disc and position by the rule every document follows; its card is the recorded standing, the recorded co-op term, and the featured pieces' subtotal</span></li>
            <li class="akey-wide"><i class="ak ak-lns"></i><span class="dossier-term">Lens</span><span class="dossier-detail">When the reader chooses a role, that role&#8217;s documents are lit and every other mark dims; Everything lights them all. The home sphere turns to the role&#8217;s territory. The Atlas keeps the same role when the reader carries it there, and the free view can change the role without leaving the sphere. Planisphere, shortcut P, unfolds the same sphere into a Lambert azimuthal equal-area disc so every document of the lit role is in view at once</span></li>
            <li class="akey-wide"><i class="ak ak-lgt"></i><span class="dossier-term">The light</span><span class="dossier-detail">The reader's own: point, tap or use the arrow keys and a light falls on the sphere. Its hard rim is the lit document's disc; its full pool is one median document's disc and it fades out by the largest's; the marks outside it recede. It draws the chords of the lit document and names their far ends when it has three links or fewer, on a screen wider than a phone's</span></li>
            <li class="akey-wide"><i class="ak ak-bcn"></i><span class="dossier-term">Beacons</span><span class="dossier-detail">On the home sphere with a role chosen: that role&#8217;s pieces to open first, numbered in its own order, each a link carrying the whole title, the document&#8217;s length and its position angle, set in the plate&#8217;s open margin and joined to its document&#8217;s disc by an elbow leader that leaves the bezel between numerals; a document on the far side is named at the limb, where a short tick crosses the rim and the label&#8217;s border is dashed</span></li>
            <li class="akey-wide"><i class="ak ak-cnt"></i><span class="dossier-term">Density contours</span><span class="dossier-detail">On the home sphere: iso-lines marched from a build-time scalar field over mark positions on the unit sphere. Contours show mark density (nearby headings), not word count</span></li>
          </ul>
          <p class="akey-note">A mark's area is apportioned from its document's measured word count by
          the share of the document's static text under that heading; it is not a per-section
          measurement. Heading level is no longer drawn on the sphere and is kept in the index
          beside it. A heading several documents carry is placed once, between them. Where a
          document sits is a rule: each origin owns a zone of latitude whose area is its share
          of the sections (independent work in the north, coursework across the middle, personal
          interest in the south); within its zone each document starts at the height its
          cumulative section count gives it, largest first, on a longitude that steps by the
          golden angle from one document to the next, and is drawn as a disc of two thirds of its
          share of the sphere; the discs are settled apart, a fixed number of steps with no
          randomness, until no two touch, each held inside its zone. A document's own sections lie
          on an equal-area spiral inside its disc, the first at the centre, each next one a golden
          angle round and a ring further out, so a document reads as one cluster and its reading
          order runs from the centre to the rim. A wide disc is a document of many sections, and
          the third of the sphere that no disc holds is the space between documents. The build
          recomputes every centre, every radius and every mark from the section counts on every
          run and refuses a sphere that disagrees (check 28). The two flat views keep area true:
          Planisphere is a Lambert azimuthal equal-area disc centred on the face the sphere was
          turned to, true in bearing from its centre, its rings labelled in degrees from that
          centre; Equal Earth is centred on the meridian the build chooses because it cuts the
          fewest documents and is cut at the opposite one, its parallels and meridians labelled,
          and beside it each thirty-degree band of latitude carries a bar for its share of the
          marks&#8217; apportioned words, set between the two parallels that bound it, with a tick
          at the band&#8217;s share of the surface. A footer under the stage names the projection in
          force, its centre and what it keeps true.</p>
        </div>
      </details>

      <script type="application/json" id="afacts">{facts}</script>

      <noscript><style>#aplates article[hidden]{{display:block !important}}#astage{{display:none}}</style></noscript>
      <div class="plates" id="aplates">
{plates}
      </div>

      <nav class="guide" id="aguide" aria-label="The six labels">
        <p class="guide-h">The sequence <span class="guide-c">6 labels</span></p>
        <ol>
{guide}
        </ol>
      </nav>

      <p class="plate-nav" id="anav">
        <a class="pbtn" id="pprev" href="#label-1">&#8592; Back</a>
        <a class="pbtn pbtn-go" id="pnext" href="#label-2">Next label &#8594;</a>
        <a class="pskip" id="pskip" href="#atlaslist">Skip to the index</a>
      </p>

      <div class="freebar" id="afree" hidden>
        <div class="atlas-controls">
          <label class="sr" for="aq">Search {nsec} sections</label>
          <input id="aq" type="search" placeholder="Search {nsec} sections" autocomplete="off" spellcheck="false">
        </div>
        <div class="atlas-roles" id="atlas-roles" role="radiogroup" aria-label="Role lens"></div>
        <div class="apanels" id="apanels">
          <section class="aown-panel" id="aown-panel" hidden aria-live="polite" aria-label="Owner ledger" tabindex="-1"></section>
          <section class="acmp" id="acompare" hidden aria-label="Dual-owner passage comparison" tabindex="-1"></section>
          <section class="acmp" id="aresonance" hidden aria-label="Paired word occurrence comparison" tabindex="-1"></section>
          <section class="asamp-panel" id="asamp-panel" hidden aria-live="polite" aria-label="Sample of 20 word units" tabindex="-1"></section>
        </div>
        <p class="atlas-count" id="acount" role="status">Showing all {nsec} sections.</p>
        <p class="atoday" id="atoday" hidden></p>
        <div class="atlas-results" id="ares" hidden></div>
      </div>

      <div class="atlas-doc" id="adoc" hidden></div>
    </div>

    <div class="atlas-stagewrap" id="astagewrap">
    <div class="ainstr" id="ainstr" role="group" aria-label="Atlas instruments" hidden>
      <p class="ainstr-k" aria-hidden="true"><span class="ainstr-pl">Plate</span> <span id="aplatek">Globe</span></p>
      <div class="atlas-modes" id="amodes" role="group" aria-label="View">
        <button type="button" id="aglobe" class="chip" aria-pressed="true">Globe</button>
        <button type="button" id="aplan" class="chip" aria-pressed="false">Planisphere</button>
        <button type="button" id="aeqearth" class="chip" aria-pressed="false">Equal Earth</button>
        <button type="button" id="alist" class="chip" aria-pressed="false">List</button>
      </div>
      <div class="atlas-zoom" id="azoom" role="group" aria-label="Zoom">
        <button type="button" id="azout" class="chip" aria-label="Zoom out">&#8722;</button>
        <button type="button" id="az1" class="chip" aria-label="Reset zoom">1&#215;</button>
        <button type="button" id="azin" class="chip" aria-label="Zoom in">+</button>
      </div>
    </div>
    <div class="atourbar" id="atourbar">
      <p class="atourbar-k">Guided tour &#183; six labels</p>
      <button type="button" id="askipi" class="chip">Skip to instruments</button>
    </div>
    <div class="atlas-stage" id="astage">
      <canvas id="acanvas" aria-hidden="true"></canvas>
      <div class="atlas-labels" id="alabels" aria-hidden="true"></div>
      <div class="atlas-card" id="acard" hidden aria-hidden="true"><p class="ac-t"></p><p class="ac-d"></p></div>
      <div class="atlas-crumb" id="acrumb" hidden>
        <button type="button" id="acrumbout" class="crumb-out">&#8592; All {ndoc} documents</button>
        <span class="crumb-now" id="acrumbnow"></span>
      </div>
    </div>
    <!-- The hint, the caption and the stage key sit under the sphere, not
         in its box: on a phone the box is the sphere's whole height, and
         anything placed inside it lands on the marks. At desktop widths they
         are positioned against the wrap, which is the stage's own box. -->
    <div class="atlas-under" id="aunder">
      <p class="atlas-hint" id="ahint">Drag to turn it, or press <kbd>&#8594;</kbd> for the next label.</p>
      <p class="atlas-cap" id="acap"></p>
      <button type="button" class="arestore" id="arestore" hidden>Restore the framing</button>
      <div class="stagekey" id="astagekey" hidden></div>
    </div>
    <div class="afoot" id="afoot" hidden>
      <p class="aproj" id="aproj"></p>
      <div class="ainstr-tools" role="group" aria-label="Study tools">
        <button type="button" id="asample" class="chip" aria-expanded="false" aria-controls="asamp-panel">Sample 20</button>
        <button type="button" id="acompare-sample" class="chip" aria-expanded="false" aria-controls="acompare">Compare owners</button>
        <button type="button" id="aresonance-btn" class="chip" aria-expanded="false" aria-controls="aresonance">Lexical check &#183; 7 works</button>
      </div>
    </div>
    </div>
  </div>

  <div class="shell">
    <div class="atlas-list" id="atlaslist" data-zones="{ATLAS_ZONES_A}">
{blocks}
    </div>
  </div>
  <aside class="amob-sheet" id="amob-sheet" hidden role="dialog" aria-modal="false" aria-label="Selected section details" tabindex="-1"></aside>
  <nav class="amob-bar" id="amob-bar" hidden aria-label="Mobile Atlas controls">
    <button type="button" class="amob-tab" data-mob-view="globe" aria-pressed="true">Globe</button>
    <button type="button" class="amob-tab" data-mob-view="plan" aria-pressed="false">Plan</button>
    <button type="button" class="amob-tab" data-mob-view="equal" aria-pressed="false">Equal Earth</button>
    <button type="button" class="amob-tab" data-mob-view="list" aria-pressed="false">List</button>
    <button type="button" class="amob-tab" data-mob-action="sample" aria-pressed="false">Sample</button>
  </nav>
</section>
"""

# ------------------------------------------------------------------ atlas --
# The globe is a view of this page, not a second copy of it. Every section is
# written out as a real link inside a real list with its coordinates on the
# element; the script reads those elements and draws them. Turn the script off
# and the page is still the complete table of contents for the whole corpus,
# which is also what a screen reader and a crawler get.
ATLAS = {"points": [], "regions": [], "zones": {}}

SURF_NAME = {"independent": "Independent", "course": "Coursework",
             "personal": "Personal interest", "author": "The author"}


def coop_window():
    """Return the recorded co-op term's dates for the resume timeline."""
    m = re.match(r"^\s*([A-Z][a-z]+)\s+to\s+([A-Z][a-z]+)\s+(\d{4})\s*$", COOP_TERM or "")
    if not m:
        return None
    months = ["January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December"]
    if m.group(1) not in months or m.group(2) not in months:
        return None
    y = int(m.group(3)); a = months.index(m.group(1)) + 1; b = months.index(m.group(2)) + 1
    start = datetime.date(y, a, 1)
    end = (datetime.date(y + (b // 12), (b % 12) + 1, 1) - datetime.timedelta(days=1))
    return {"start": start, "end": end}


_RES_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _res_month(s):
    """A resume date like "Sep 2024" or "Apr 2029 (expected)" as the first of
    that month. None when the field is not written that way, and then nothing
    that depends on it is drawn."""
    m = re.match(r"^\s*([A-Z][a-z]{2})[a-z]*\s+(\d{4})", str(s or ""))
    if not m or m.group(1) not in _RES_MONTHS:
        return None
    return datetime.date(int(m.group(2)), _RES_MONTHS.index(m.group(1)) + 1, 1)


def _month_end(d):
    return datetime.date(d.year + (d.month // 12), (d.month % 12) + 1, 1) - datetime.timedelta(days=1)


def resume_timeline():
    """Draw declared terms on the degree axis. Filled blocks are worked
    terms and the outlined block is the advertised term."""
    eds = [e for e in (RESUME_D.get("education") or []) if _res_month(e.get("from"))]
    if not eds:
        return ""
    start = min(_res_month(e["from"]) for e in eds)
    ends = [_res_month(e.get("to")) for e in eds if _res_month(e.get("to"))]
    if not ends:
        return ""
    end = _month_end(max(ends))
    win = coop_window()
    span = (end - start).days
    if span <= 0:
        return ""
    x0, x1 = 10.0, 262.0
    def at(d):
        return x0 + (x1 - x0) * max(0.0, min(1.0, (d - start).days / span))

    parts = [f'<line class="rt-base" x1="{x0}" y1="46" x2="{x1}" y2="46"/>']
    # one tick per academic year for the scale, but only the two ends are
    # labelled: a numeral a figure draws has to be restated in the page's
    # text (check 31), and the span's ends are the two the page states.
    for y in range(start.year, end.year + 1):
        d = datetime.date(y, 9, 1)
        if not (start <= d <= end):
            continue
        x = at(d)
        parts.append(f'<line class="rt-tick" x1="{x:.1f}" y1="46" x2="{x:.1f}" y2="51"/>')
    parts.append(f'<text class="rt-y" x="{x0:.1f}" y="62" text-anchor="start">{start.year}</text>'
                 f'<text class="rt-y" x="{x1:.1f}" y="62" text-anchor="end">{end.year}</text>')
    # terms already worked, from the declared employment
    worked = 0
    for e in (RESUME_D.get("experience") or []):
        a, b = _res_month(e.get("from")), _res_month(e.get("to"))
        if not a or not b:
            continue
        worked += 1
        xa, xb = at(a), at(_month_end(b))
        parts.append(f'<rect class="rt-done" x="{xa:.1f}" y="34" width="{max(3.0, xb - xa):.1f}" height="12"/>')
    # the window that is open
    if win and start <= win["start"] <= end:
        xa, xb = at(win["start"]), at(win["end"])
        parts.append(f'<rect class="rt-open" x="{xa:.1f}" y="34" width="{max(3.0, xb - xa):.1f}" height="12"/>')
    label = (f"Degree from {start.strftime('%B %Y')} to {end.strftime('%B %Y')}. "
             f"{worked} co-op term{'' if worked == 1 else 's'} already worked. "
             + (f"Available for co-op, {COOP_TERM}." if win else ""))
    return (f'<svg class="rtl" viewBox="0 0 272 70" role="img" aria-label="{esc(label)}">'
            + "".join(parts) + "</svg>")


def resume_timeline_block():
    win = coop_window()
    svg = resume_timeline()
    if not svg:
        return ""
    worked = sum(1 for e in (RESUME_D.get("experience") or [])
                 if _res_month(e.get("from")) and _res_month(e.get("to")))
    open_line = (f'<li class="rt-k-open"><span class="rt-s" aria-hidden="true"></span>'
                 f'{esc(COOP_TERM)}</li>' if win else "")
    eds = [e for e in (RESUME_D.get("education") or []) if _res_month(e.get("from"))]
    a = min(_res_month(e["from"]) for e in eds)
    b = _month_end(max(_res_month(e["to"]) for e in eds if _res_month(e.get("to"))))
    return f"""  <aside class="rtwrap" aria-labelledby="rt-h">
    <h2 id="rt-h" class="rt-h">Availability</h2>
    {svg}
    <p class="rtspan">The degree, {a.strftime("%b %Y")} to {b.strftime("%b %Y")}.</p>
    <ul class="rtkey">
      <li class="rt-k-done"><span class="rt-s" aria-hidden="true"></span>Worked
      <b>{worked} term{"" if worked == 1 else "s"}</b></li>
{open_line}
    </ul>
  </aside>"""


def featured_subtotal():
    """Words, figures and tables over the pieces recorded as featured."""
    fp = [p for p in P if p.get("featured")]
    return {"n": len(fp), "words": sum(p["words"] for p in fp),
            "figures": sum(p["figures"] for p in fp), "tables": sum(p["tables"] for p in fp)}


def author_card():
    """The author's card, one line, from the recorded standing, the recorded
    co-op term, and the featured subtotal.
    check 32 recomputes each figure on its own and holds both pages to it."""
    bits = []
    if STANDING:
        bits.append(f"{STANDING}, Accounting and Financial Management, Analytics stream")
    else:
        bits.append("Accounting and Financial Management, Analytics stream")
    if COOP_TERM:
        bits.append(f"co-op term {COOP_TERM}")
    f = featured_subtotal()
    bits.append(f"{f['n']} featured pieces: {f['words']:,} words, {f['figures']} figures, {f['tables']} tables")
    return " \u00b7 ".join(bits)

def p3(v):
    """A unit-sphere position at three decimals, trailing zeros dropped, the
    same function the check uses to read it back."""
    return ",".join(("%.3f" % x).rstrip("0").rstrip(".") or "0" for x in v)


_by_slug_all = {p["slug"]: p for p in P}

def atlas_facts():
    """The Atlas's facts, computed once from the placement and cached: the
    home page prints from the same dict the six wall labels are written
    from, so the two cannot disagree about what a mark is."""
    if not ATLAS.get("facts"):
        ATLAS["facts"] = atlas_mod.facts(ATLAS["points"], ATLAS["regions"])
    return ATLAS["facts"]

def atlas_light_recession():
    """The two factors the Atlas's light multiplies the marks outside it by,
    Obsidian's and Archival light's, read from atlas.js itself, so the
    colophon can only print what the sphere draws with."""
    src = open(os.path.join(OUT, "atlas.js"), encoding="utf-8").read()
    m = re.search(r"rec: \(focus \|\| \(staged && staged\.lit\)\) \? 1 : \(dk \? ([0-9.]+) : ([0-9.]+)\)", src)
    if not m:
        raise SystemExit("atlas.js: the light's recession factors are not where the colophon reads them")
    return {"dark": float(m.group(1)), "light": float(m.group(2))}


def plate_progress(i, total):
    """The place in the sequence as a row of strokes: one per label, the
    labels already read and this one filled. The numeral before it says the
    same thing in words, so the strokes are hidden from assistive
    technology; check 52 holds each plate's strokes to its position."""
    return ('<span class="plate-prog" aria-hidden="true">'
            + "".join('<i class="on"></i>' if k <= i else "<i></i>" for k in range(1, total + 1))
            + "</span>")


def page_atlas():
    pts, regs = ATLAS["points"], ATLAS["regions"]
    F = atlas_facts()
    LABELS = atlas_mod.labels(F)

    by = {}
    for q in pts:
        by.setdefault(q["s"], []).append(q)

    # Independent work first, then personal, then coursework, and by size
    # inside each. The old order was section count alone, which opened the
    # index on a course document and buried the writing the page exists for.
    RANK = {"independent": 0, "personal": 1, "course": 2, "author": 3}
    ordered = sorted((r for r in regs if by.get(r["s"])),
                     key=lambda r: (RANK.get(r["surface"], 3),
                                    -len(by[r["s"]]), r["t"]))

    # The links each document's prose records, both ways, so the readout's
    # "Cites" and "Cited by" lists can be reached with JavaScript off. Check
    # 50 holds these lines to the same harvest the chords are drawn from.
    reg_of = {r["s"]: r for r in regs}
    cites, cited = {}, {}
    for a, b in ATLAS.get("edges", []):
        cites.setdefault(a, []).append(b)
        cited.setdefault(b, []).append(a)

    def _lk_line(slug):
        def names(slugs):
            return ", ".join('<a href="%s">%s</a>' % (reg_of[x]["u"], esc(reg_of[x]["t"]))
                             for x in sorted(slugs, key=lambda x: reg_of[x]["t"].lower()) if x in reg_of)
        parts = []
        if cites.get(slug):
            parts.append('<span class="areg-xc">Cites: %s</span>' % names(cites[slug]))
        if cited.get(slug):
            parts.append('<span class="areg-xb">Cited by: %s</span>' % names(cited[slug]))
        return ('        <p class="areg-x">%s</p>\n' % " &#183; ".join(parts)) if parts else ""

    def _own_list(q):
        owners = q.get("owners")
        if not owners or len(owners) < 2:
            return ""
        items_html = "".join(
            '<li data-s="%s" data-w="%d" data-k="%d"><a href="%s">%s</a> <span class="aown-w">%s</span></li>'
            % (esc(o["s"]), o["w"], o["k"], esc(o["u"]),
               esc(reg_of[o["s"]]["t"]) if o["s"] in reg_of else esc(o["s"]),
               format(o["w"], ","))
            for o in owners)
        return '<ol class="aown">%s</ol>' % items_html

    blocks = []
    for r in ordered:
        items = by[r["s"]]
        # The list implies the class, a missing level means the ordinary
        # third level, and three decimals place a mark within a fifth of a
        # pixel at the largest radius the page draws. Nothing about the data
        # changes; check 11a reads every mark back against the placement.
        lis = "\n".join(
            '<li data-p="%s" data-w="%d" data-k="%d"%s%s%s><a href="%s">%s</a>%s</li>'
            % (p3(q["p"]), q.get("w", 0), q.get("k", 1),
               (' data-l="%d"' % q["l"]) if q["l"] != 3 else "",
               (' data-n="%d"' % q["n"]) if q["n"] > 1 else "",
               (' data-o="%s"' % ",".join(q["o"])) if q.get("o") else "",
               esc(q["u"]), esc(q["t"]), _own_list(q))
            for q in items)
        word = "section" if len(items) == 1 else "sections"
        pc = _by_slug_all.get(r["s"])
        row = ("%s &#183; %s &#183; %s"
               % (cn(pc["words"], "word"), cn(pc["figures"], "figure"), cn(pc["tables"], "table"))) if pc else ""
        meta = " &#183; ".join(x for x in (
            esc(r["k"]), esc(r["c"] or SURF_NAME[r["surface"]]), esc(r["d"]), row) if x)
        # the author's entry carries the author's card as a native disclosure, reachable
        # from the keyboard like everything else in the list
        extra = ("        <details class=\"acard\"><summary>The author's card</summary>\n"
                 "          <p class=\"acard-p\" id=\"author-card\">%s</p>\n"
                 "        </details>\n" % esc(author_card()).replace("&#183;", "&#183;")) if r["s"] == "author" else ""
        blocks.append(
            '      <section class="areg" data-s="%s" data-k="%s" data-surface="%s"\n'
            '        data-c="%s,%s,%s" data-r="%s" data-t="%s" data-u="%s">\n'
            '        <h2 class="areg-h"><a href="%s">%s</a>\n'
            '          <span class="areg-n">%d %s</span></h2>\n'
            '        <p class="areg-m">%s</p>\n'
            '%s'
            '        <ol class="areg-l">\n%s\n        </ol>\n%s'
            '      </section>'
            % (r["s"], r["k"], r["surface"], r["p"][0], r["p"][1], r["p"][2], r["r"],
               esc(r["t"]), r["u"], r["u"], esc(r["t"]), len(items), word,
               meta, _lk_line(r["s"]), lis, extra))

    plates, guide = [], []
    for i, L in enumerate(LABELS, 1):
        paras = "\n          ".join("<p>%s</p>" % b for b in L["body"])
        plates.append(
            '        <article class="plate" id="label-%d" data-stage="%s"%s>\n'
            '          <p class="plate-n"><b>%02d</b> <span>/ %02d</span>%s</p>\n'
            '          <h2 class="plate-h">%s</h2>\n'
            '          %s\n'
            '        </article>' % (i, L["stage"], "" if i == 1 else " hidden",
                                    i, len(LABELS), plate_progress(i, len(LABELS)), L["title"], paras))
        guide.append(
            '          <li><a href="#label-%d" data-step="%d">'
            '<b>%02d</b> %s</a></li>' % (i, i, i, L["title"].rstrip(".")))

    # Every chord endpoint must be a placed document, or the sphere would be
    # asked to draw a relationship to nowhere. A miss here is a build defect,
    # not a datum to drop quietly.
    regslugs = {r["s"] for r in ordered}
    for a, b in ATLAS.get("edges", []):
        if a not in regslugs or b not in regslugs:
            raise SystemExit("atlas edge names an unplaced document: %s -> %s"
                             % (a, b))
    F["js"]["lk"] = [list(e) for e in ATLAS.get("edges", [])]

    nsec, ndoc = len(pts), len(ordered)
    zones_a = ",".join("%.3f" % ATLAS["zones"][z][1] for z in ("independent", "course") if z in ATLAS["zones"])
    body = ATLAS_BODY.format(nsec=format(nsec, ","), ndoc=ndoc, ATLAS_ZONES_A=zones_a,
                             sample_src=asset("atlas-sample.js"),
                             mark_atlas=marks_mod.svg("atlas"),
                             plates="\n".join(plates), guide="\n".join(guide),
                             facts=json.dumps(F["js"], separators=(",", ":")).replace("</", "<\\/"),
                             lede=("Each of the %s marks is a link into a passage. Point at one to read "
                                   "its name; choose it to open it." % format(F["total"], ",")),
                             ndocs=F["docs"],
                             tally="".join('<li><i class="ak ak-%s"></i><b>%d</b> <span>%s</span></li>' % t for t in (
                                 ("ind", F["indD"], "Independent"), ("cou", F["couD"], "Coursework"),
                                 ("per", F["perD"], "Personal"))),
                             blocks="\n".join(blocks))
    lens_roles = json.dumps({r["id"]: [p["url"] for p in lens_pieces(r)] for r in LENSES},
                            separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    body = body.replace(
        '      <script type="application/json" id="afacts">',
        '      <p class="atlas-lens" id="atlas-lens" hidden aria-live="polite"></p>\n'
        '      <div class="lens-findings" id="lens-findings" hidden>\n'
        + "".join(lens_finding(rid) for rid in (["all"] + [r["id"] for r in LENSES]))
        + '      </div>\n'
        '      <script type="application/json" id="lens-roles">' + lens_roles + '</script>\n'
        '      <script type="application/json" id="lens-labels">' + lens_labels_json() + '</script>\n'
        '      <script type="application/json" id="afacts">',
        1)
    return head("Atlas · " + SHORT,
                "All %s sections of all %d documents on this site, and the author, placed on a "
                "sphere by the document they belong to and linked to the passage "
                "itself." % (format(nsec, ","), ndoc - 1),
                "atlas.html",
                extra='<script>' + atlas_url_block() + '</script>'
                      '<script src="' + asset("atlas.js") + '" defer></script>') + body + foot()


# The teaser's size band: the Atlas draws radius 0.55 + 0.028 * sqrt(words),
# and at teaser scale that rule is quantised to ten bands on sqrt(words) so
# a missing digit, the smallest band, is the common case and costs nothing.
def teaser_band(w):
    import math
    return min(9, int(math.sqrt(max(0, w)) / 13))

def atlas_teaser_bits():
    """The home page draws the same sphere small, so the payload is the same
    positions and nothing else: no headings, no links, no second copy of the
    data. Two decimals is a hundredth of the radius, which at teaser size is
    well under a pixel, and it keeps the whole thing near six kilobytes over
    the wire.

    The fourth field carries the kind letter and, when the mark's apportioned
    word weight puts it above the smallest size band, a band digit straight
    after it: "i" is a mark in independent work in the smallest band, "i2"
    the same kind two bands up. The bands are the Atlas's own size rule
    quantised, so the home page and the atlas make the same claim about the
    same points; check 11a holds the positions to the placement pass."""
    code = {"independent": "i", "personal": "p", "course": "c", "author": "a"}
    surf = {r["s"]: ("t" if r["k"] == "Tool" else code[r["surface"]])
            for r in ATLAS["regions"]}
    out = []
    for q in ATLAS["points"]:
        band = teaser_band(q.get("w", 0))
        mark = surf[q["s"]] + ("" if band == 0 else str(band))
        out.append("%.2f,%.2f,%.2f,%s" % (q["p"][0], q["p"][1], q["p"][2], mark))
    return (format(len(ATLAS["points"]), ","), ";".join(out),
            format(len([q for q in ATLAS["points"] if q["n"] > 1]), ","))


_GLOBE_SAYS = {}


def globe_says():
    """The one sentence the globe gives under a piece's name, by slug: what the
    piece found, where the site records that. A result from the closing
    statement is its figure and what it measures; a role's own piece says what
    its scene says; the rest of the selected pieces their plain line. A piece
    with none of these is left out, and the globe gives its own second line,
    which the page already carries for its search."""
    if _GLOBE_SAYS:
        return _GLOBE_SAYS
    out = {}
    def plain(o):
        if isinstance(o, dict):
            if o.get("slug") and o.get("plain"):
                out[o["slug"]] = o["plain"]
            for v in o.values():
                plain(v)
        elif isinstance(o, list):
            for v in o:
                plain(v)
    plain(_read_json("content/review.json"))
    for r in _read_json("content/results.json")["rows"]:
        out[r["slug"]] = r["fig"] + " " + r["what"]
    facts, copy = lens_finding_facts(), exhibit_copy()
    for rid, key in (("tax", "h"), ("fpa", "h")):
        if facts.get(rid) and copy.get(rid):
            out[facts[rid]["slug"]] = copy[rid][key]
    if facts.get("data") and copy.get("data"):
        out[facts["data"]["slug"]] = facts["data"]["fig"] + " " + copy["data"]["unit"]
    _GLOBE_SAYS.update(out)
    return _GLOBE_SAYS


def globe_words(r):
    """What the globe calls a piece and says of it, where that differs from
    the title and the second line the page already carries."""
    if r["surface"] == "author":
        return {"n": SHORT, **({"f": f"Available for an accounting or finance co-op, {COOP_TERM}"} if COOP_TERM else {})}
    p = _by_slug_all.get(r["s"])
    out = {}
    if p and plain_name(p)[0] != r["t"]:
        out = {"n": plain_name(p)[0], "f": r["t"]}
    if r["s"] in globe_says():
        out["f"] = globe_says()[r["s"]]
    return out


def atlas_home_links():
    """The connective layer for the home sphere. The positions stay in
    data-pts, where check 11a reads them back against the placement; this
    carries only what a chord needs: the documents (centre, disc radius, title,
    address, kind, in placement order), which document each mark belongs to, run-length
    over the payload order, and the links edges() harvested from prose, as
    index pairs with their direction. No headings and no second copy of the
    marks, so the home page still draws from one placement and one harvest."""
    regs = ATLAS["regions"]
    idx = {r["s"]: i for i, r in enumerate(regs)}
    docs = [dict({"t": r["t"], "u": r["u"], "k": r["k"], "o": r["surface"],
                  "p": [round(x, 4) for x in r["p"]], "r": round(r["r"], 4)},
                 **globe_words(r),
                 **({"w": _by_slug_all[r["s"]]["words"]} if r["s"] in _by_slug_all else {}),
                 **({"card": author_card()} if r["surface"] == "author" else {})) for r in regs]
    own, run, last = [], 0, None
    for q in ATLAS["points"]:
        i = idx[q["s"]]
        if i == last:
            run += 1
        else:
            if last is not None:
                own.append(f"{last}*{run}" if run > 1 else str(last))
            last, run = i, 1
    if last is not None:
        own.append(f"{last}*{run}" if run > 1 else str(last))
    lk = [[idx[a], idx[b]] for a, b in ATLAS.get("edges", []) if a in idx and b in idx]
    return json.dumps({"docs": docs, "own": ",".join(own), "lk": lk},
                      separators=(",", ":")).replace("</", "<\\/")


def page_controls(register, instrument, counts, summary):
    """The tests of controls: the register, the page wall and the
    falsification ledger. Every glyph and every number on it is a record;
    check 29 reads the page back against the records on every build."""
    body = f"""
<section class="band shell colo" id="controls-top">
  <div class="sechead"><div class="markhead">{marks_mod.svg("controls")}<h1>What this site claims, what tests it, and what happened when each claim was made false</h1></div><span class="count">Tests of controls</span></div>
  <p class="lede">In plain words: the site makes {summary["rows"]} claims about itself, and this page shows what tests each one. To prove that a test works, the claim was broken on purpose in a copy of the site, and the test had to notice.</p>
  <div class="prose measure">
    <p>A register that prints <b>held</b> beside every claim proves only that the checks agree with
    themselves. In the language of audit that is inquiry: a control described, not observed. A test
    of controls is different. The control is watched operating, and a control that has never been
    seen to fail is not evidence that it can. So every check on this site has a falsification on
    record: an edit to a copy of the site that makes the claim false at its source (a piece, the
    content, a font, the workflow, or the build's own code), after which the whole build is run in
    that copy and must refuse, naming the check. A claim prints <b>held</b> only while a current,
    caught falsification stands behind every check it cites; otherwise it prints <b>untested</b>.
    A claim nothing tests prints <b>asserted</b>; a claim measured in a browser prints <b>not yet
    measured</b> when its record is older than the page.</p>
    <p>Nothing on this page is typed. Every number is a check's own tally or a record's count, every
    glyph in the two walls below is one record, and check 29 reads this page back against the
    records on every build. The <a href="colophon.html">colophon</a> says how the site is built and
    defines every number it counts; this page says which of its claims are tested, which are
    asserted, which are stale, and what happened when each was false.</p>
  </div>
</section>

<section class="band shell colo" id="register">
  <div class="sechead"><h2>The register</h2><span class="count">{summary["rows"]} claims</span></div>
  {register}
</section>

<section class="band shell colo ground" id="instrument">
  <div class="sechead"><h2>The same records, one glyph each</h2><span class="count">{counts["glyphs"]:,} glyphs</span></div>
  <div class="prose measure">
    <p>One line per page and one column per check that looks at pages. A glyph is a record: the
    check's outcome on that page for this build, or the browser's current measurement of it. A blank
    is a check that does not look at that page, so the columns that reach only the generated pages
    show their reach as absence. Under it, one line per check and one glyph per falsification.</p>
  </div>
  {instrument}
</section>

<section class="band shell colo" id="not-shown">
  <div class="sechead"><h2>What this page cannot show</h2><span class="count">Limits</span></div>
  <div class="prose measure">
    <p>Its own glyph. The cell for check 29 on this page is blank: a check that graded its own
    outcome could never settle, so the page is held to the records by a check the page does not
    grade in turn.</p>
    <p>Whether the deploy gate operated on a given publish. The workflow deploys only what the build
    passed, and a run that fails leaves no page to print its failure on; the record of that is the
    repository's Actions page. The falsifications were written by the same hand as the checks and
    break what the checks look for; each is described in one sentence so a reader can judge whether
    it is the failure that matters. A wall of held glyphs is the honest read-out of a site that
    refuses to publish a failure; its blanks are the argument.</p>
  </div>
</section>
"""
    return head(f"Controls · {SHORT}",
                "Every claim this site makes about itself, the check that tests it, and what happened when the claim was deliberately made false.",
                "controls.html", cls="quiet quiet-controls") + body + foot()


def page_404():
    """Generated like every other shell page, so its piece count and contact
    address cannot fall behind. It used to be the one page the build touched
    but never rewrote, and it sat at 21 pieces and a stale email for months."""
    body = f"""<div class="hero lost shell">
  <h1 class="lost-h">This page does not <em>reconcile.</em></h1>
  <div class="lost-t" role="img" aria-label="Two columns that should match: 4, 0, 4 on the left; 4, 0 and an empty line on the right.">
    <p><span>4</span><span>0</span><span>4</span></p><p><span>4</span><span>0</span><span class="gap"></span></p>
  </div>
  <p class="lost-p">Nothing is filed at this address. It may have a typo, or the piece may have been renamed.</p>
  <p class="links lost-go"><a href="library.html">Find it among {len(P)} pieces {icon("go")}</a> <a href="index.html">Start at the front page {icon("go")}</a>
  <a id="reader-target" class="lost-r" href="flagged-in-hindsight.html">From an old reader link? Open Flagged in Hindsight {icon("go")}</a></p>
  <script>
    if (location.pathname === "/reader.html") location.replace(document.getElementById("reader-target").href);
  </script>
</div>
"""
    out = head("Page not found \u00b7 " + SHORT,
               f"That address is not on this site. The library holds all {len(P)} pieces.",
               "404.html", cls="quiet quiet-404") + body + foot()
    # GitHub Pages serves this file's content at ANY missing path, including
    # nested ones, where relative URLs stop resolving: /foo/bar rendered the
    # page unstyled with every link broken. Every static relative reference
    # is therefore made root-relative here. Fragment, absolute, data: and
    # mailto: URLs pass through untouched.
    return re.sub(r'\b(href|src)="(?!https?:|/|#|data:|mailto:)', r'\1="/', out)


# ------------------------------------------------------- service worker ----
SW_TEMPLATE = r"""/* Offline machinery for the whole site. Generated by
   build/build_site.py; do not edit by hand, the next build overwrites it.
   Two caches with different lifetimes: CORE precaches the installable tools,
   and its versioned name retires it whenever a cached file changes. SAVED
   holds everything a reader has visited, plus the full offline copy if they
   asked for one. Its name is a digest of the contents of every file the
   offline copy lists, so a publish changes it; on activate the new worker
   carries every entry of the previous generation across before deleting
   it, so nothing a reader saved is lost. A saved full copy then refreshes
   itself: the manifest carries a digest per file, and only the files whose
   digest moved are fetched again.

   Both names carry this registration's own scope, and this worker deletes
   nothing outside it. Cache storage is scoped to the origin, not to the
   path, so a copy of this site served from a subpath of the same origin (a
   staging preview, a branch build) shares one cache store with the live
   site. Without the scope in the name, the preview's activate handler read
   the live site's saved copy as a previous generation of its own: it
   migrated every entry across and then deleted the original. The scope is
   bracketed because a path is a prefix of the paths under it, and "site[/]"
   must not match "site[/preview/]". Caches named term-* belong to the
   /term/ instrument's own worker, and are outside this namespace like
   everything else this worker does not own. */
// The two digests stay plain string literals on their own lines. The
// register digests this worker's behaviour with those two lines blanked,
// so that a publish which only changes what is cached does not read as a
// change to how it caches; fold either digest into an expression and every
// build looks like new behaviour, which never settles.
const VERSION  = "__VERSION__";
const PAGES    = "__PAGES__";
const SCOPE    = new URL(self.registration.scope).pathname;
const NS       = "site[" + SCOPE + "]";
const CORE     = NS + "core-" + VERSION;
const SAVED    = NS + "pages-" + PAGES;
const MINE     = k => k.indexOf(NS) === 0;
// The names this worker used before they carried a scope. Only a worker at
// the root may retire them: a copy at a subpath cannot tell its own legacy
// caches from the live site's, which is the whole reason for the scope.
const LEGACY   = k => SCOPE === "/" && /^site-(pages-)?[0-9a-f]{12}$/.test(k);
const MANIFEST = "offline-manifest.json";
const FILES    = __FILES__;
// The editor is never served from this cache: an administrative page read
// from a stale copy would show yesterday's list and publish over today's.
// It goes to the network every time, is stored by nothing here, and is
// dropped from any earlier generation that held it.
const NEVER_STORED = ["admin.html"];

self.addEventListener("install", e => {
  e.waitUntil(
    caches.open(CORE)
      // addAll is all-or-nothing, so one missing file would leave the tools
      // with no cache at all. Each file is added on its own and a failure is
      // survivable: the rest still work offline.
      .then(c => Promise.all(FILES.map(f => c.add(f).catch(() => null))))
      .then(() => self.skipWaiting())
  );
});

/* Carry the previous generation across. Every entry the reader held is
   copied into the new cache before the old one is deleted; a page copied
   this way is one publish old until it is visited (the fetch handler
   refreshes it then) or until the full copy syncs itself below. */
async function migrate() {
  const keys = await caches.keys();
  // the previous generation of this scope, and the one generation of saved
  // pages that predates the scope, so a reader's copy survives the rename
  const old = keys.filter(k => k !== SAVED
    && (k.indexOf(NS + "pages-") === 0 || (LEGACY(k) && k.indexOf("site-pages-") === 0)));
  if (!old.length) return false;
  const nc = await caches.open(SAVED);
  for (const k of old) {
    const oc = await caches.open(k);
    for (const req of await oc.keys()) {
      if (await nc.match(req)) continue;
      const res = await oc.match(req);
      if (res) await nc.put(req, res);
    }
    await caches.delete(k);
  }
  return true;
}

self.addEventListener("activate", e => {
  e.waitUntil((async () => {
    await migrate();
    const keys = await caches.keys();
    await Promise.all(keys
      .filter(k => k !== CORE && k !== SAVED && (MINE(k) || LEGACY(k)))
      .map(k => caches.delete(k)));
    await self.clients.claim();
    // a saved full copy refreshes itself against the new manifest
    const c = await caches.open(SAVED);
    for (const f of NEVER_STORED) await c.delete(f);
    if (await c.match(MANIFEST)) await sync(broadcast, false);
  })());
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (NEVER_STORED.indexOf(url.pathname.replace(/^\//, "")) >= 0) {
    e.respondWith(fetch(req).catch(() =>
      new Response("The editor is never served from the cache; it needs the network.",
        { status: 503, headers: { "content-type": "text/plain; charset=utf-8" } })));
    return;
  }

  // Cache first, refresh behind: a click on a saved page opens from disk
  // with no network wait at all, while the fetch that follows replaces the
  // stored copy so the next click is current. A page seen after a publish
  // is therefore at most one visit old, and never slow.
  e.respondWith(
    caches.match(req).then(hit => {
      const refresh = fetch(req)
        .then(res => {
          if (res && res.ok && res.type === "basic") {
            const copy = res.clone();
            caches.open(SAVED).then(c => c.put(req, copy)).catch(() => {});
          }
          return res;
        });
      if (hit) { refresh.catch(() => {}); return hit; }
      return refresh.catch(() =>
        caches.match(url.pathname.replace(/^\//, "") || "index.html")
          .then(h2 => h2 || caches.match("index.html")));
    })
  );
});

async function broadcast(m) {
  const cs = await self.clients.matchAll({ includeUncontrolled: true });
  cs.forEach(c => c.postMessage(m));
}

/* The full offline copy, saved or refreshed by the same routine: read the
   live manifest, compare each file's digest with the manifest last synced,
   fetch what is new or changed, drop what the site no longer lists, then
   store the manifest itself as the record of what is held. "force" fetches
   everything, which is what the colophon's button asks for. */
async function sync(tell, force) {
  let man;
  try {
    man = await (await fetch(MANIFEST, { cache: "no-cache" })).json();
  } catch (err) { tell({ type: "cache-all-done", ok: 0, failed: -1 }); return; }
  const c = await caches.open(SAVED);
  const heldRes = await c.match(MANIFEST);
  let held = null;
  try { held = heldRes ? await heldRes.json() : null; } catch (err) { held = null; }
  const was = (held && held.digests) || {};
  const now = man.digests || {};
  const files = man.files || [];
  const todo = [];
  for (const f of files) {
    if (force || !was[f] || was[f] !== now[f] || !(await c.match(f))) todo.push(f);
  }
  // files the site no longer lists leave the copy
  for (const req of await c.keys()) {
    const name = new URL(req.url).pathname.replace(/^\//, "");
    if (name && name !== MANIFEST && was[name] && !now[name]) await c.delete(req);
  }
  let ok = 0, failed = 0, i = 0;
  const pool = 6;
  async function worker() {
    while (i < todo.length) {
      const f = todo[i++];
      try {
        const res = await fetch(f, { cache: "no-cache" });
        if (res && res.ok) { await c.put(f, res); ok++; }
        else failed++;
      } catch (err) { failed++; }
      if ((ok + failed) % 5 === 0 || ok + failed === todo.length)
        tell({ type: "cache-all-progress", done: ok + failed, total: todo.length });
    }
  }
  await Promise.all(Array.from({ length: pool }, worker));
  if (!failed) {
    await c.put(MANIFEST, new Response(JSON.stringify(man),
      { headers: { "content-type": "application/json" } }));
  }
  tell({ type: "cache-all-done", ok, failed, total: todo.length, held: await count(c, files), of: files.length, version: man.version });
}

async function count(c, files) {
  let n = 0;
  for (const f of files) if (await c.match(f)) n++;
  return n;
}

/* What this phone holds, read from the cache rather than remembered: how
   many of the listed files are present, which manifest version they were
   synced against, and whether that is the live version when the network
   can say. */
async function status(tell) {
  const c = await caches.open(SAVED);
  const heldRes = await c.match(MANIFEST);
  let held = null;
  try { held = heldRes ? await heldRes.json() : null; } catch (err) { held = null; }
  let live = null;
  try { live = await (await fetch(MANIFEST, { cache: "no-cache" })).json(); } catch (err) { live = null; }
  const files = (held || live || {}).files || [];
  tell({ type: "status", held: await count(c, files), of: files.length,
         saved: !!held, version: held ? held.version : null,
         live: live ? live.version : null });
}

self.addEventListener("message", e => {
  const msg = e.data || {};
  const tell = m => { if (e.source) e.source.postMessage(m); };
  if (msg.type === "cache-all") {
    e.waitUntil(sync(tell, true));
  } else if (msg.type === "status") {
    e.waitUntil(status(tell));
  } else if (msg.type === "drop-all") {
    e.waitUntil(caches.delete(SAVED).then(() => tell({ type: "drop-all-done" })));
  }
});
"""

def page_sw(pages_version="v1"):
    """A real offline cache, generated so the file list and the version cannot
    fall behind. Three tools register this and three manifests promise the
    reader they work offline; the placeholder that shipped before cached
    nothing, so a reload with no connection failed and the promise was false.

    Precached: the installable tools and the icons their manifests name. They
    are single self-contained files that request nothing else, which is what
    makes a precache honest here rather than a partial one. The cache name
    carries a digest of those files, so publishing a new version of a tool
    retires the old cache instead of serving a stale page forever.

    The page cache is named by a digest of the offline copy's contents, and
    the worker carries the previous generation across on activate: a publish
    used to delete a reader's saved copy outright (measured: 182 files to 7
    after a one-character change to one page), which contradicted the
    colophon's promise that the copy refreshes itself."""
    want = []
    for p in P:
        if not p["pwa"]:
            continue
        want.append(p["url"])
        base = p["slug"]
        for suffix in ("-192.png", "-512.png"):
            if os.path.exists(os.path.join(OUT, base + suffix)):
                want.append(base + suffix)
        man = base + ".webmanifest"
        if os.path.exists(os.path.join(OUT, man)):
            want.append(man)
    want = sorted(set(want))

    h = hashlib.sha1()
    for f in want:
        path = os.path.join(OUT, f)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                h.update(f.encode("utf-8") + fh.read())
    version = h.hexdigest()[:12]
    files = json.dumps(want, indent=2)
    return (SW_TEMPLATE.replace("__VERSION__", version)
            .replace("__PAGES__", pages_version)
            .replace("__FILES__", files))


# ----------------------------------------------------- sitemap, robots ----
_MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], 1)}

def piece_month(d):
    """A piece's own date, "August 2026", as the sitemap's YYYY-MM, or None
    when the field does not carry a month. The build date is never used: a
    sitemap stamped with the day of the last build claims every page changed
    that day, and it rewrote itself on the first run of every new day."""
    m = re.match(r"([A-Z][a-z]+)\s+(\d{4})$", (d or "").strip())
    if not m or m.group(1) not in _MONTHS:
        return None
    return "%s-%02d" % (m.group(2), _MONTHS[m.group(1)])

def page_sitemap():
    """Every address on the site, in one file, so a search engine does not have
    to guess which of fifty-eight files matter. Generated from the same list
    that builds the pages, so a piece cannot be listed here and missing there.
    lastmod is each piece's own month; the generated pages carry the latest
    piece month, because that is when their content last changed."""
    months = {x["url"]: piece_month(x.get("d")) for x in P}
    have = [m for m in months.values() if m]
    latest = max(have) if have else None
    urls = [("", "1.0", latest)] + [(p, "0.8", latest) for p in SHELL_PAGES if p != "index.html"]
    urls += [(isles.PAGE, "0.6", latest)]
    urls += [(x["url"], "0.7" if x["featured"] else "0.6", months[x["url"]]) for x in P]
    seen, rows = set(), []
    for loc, pri, stamp in urls:
        if loc in seen or loc == "404.html":
            continue
        seen.add(loc)
        rows.append(f"  <url>\n    <loc>{SITE_URL}/{loc}</loc>\n"
                    + (f"    <lastmod>{stamp}</lastmod>\n" if stamp else "")
                    + f"    <priority>{pri}</priority>\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def page_robots():
    """The editor is not for readers and not for indexes."""
    return (f"User-agent: *\nAllow: /\nDisallow: /admin.html\n\n"
            f"Sitemap: {SITE_URL}/sitemap.xml\n")


def jsonld_site():
    data = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": f"{SHORT} · portfolio",
        "url": SITE_URL + "/",
        "inLanguage": "en-CA",
        "author": {"@type": "Person", "name": NAME},
    }
    return ('<script type="application/ld+json">'
            + json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
            + "</script>")


def jsonld_person():
    data = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": NAME,
        "alternateName": SHORT,
        "url": SITE_URL + "/",
        "email": "mailto:" + EMAIL,
        "affiliation": {"@type": "CollegeOrUniversity",
                        "name": S["affiliation"][0],
                        "department": S["affiliation"][1]},
        "knowsAbout": ["Financial reporting under IFRS and ASPE",
                       "Canadian taxation", "Accounting analytics"],
    }
    same_as = [u for u in (LINKEDIN, GITHUB) if u]
    if same_as:
        data["sameAs"] = same_as
    return ('<script type="application/ld+json">'
            + json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
            + "</script>")


# --------------------------------------- an address on every head ----
# Every section head on a generated page can be linked: a head without an id
# is given one here, read off its own words, and nothing else on the page is
# touched.
THUMB_MIN = 3
# the two instruments, whose pages are finished as they stand, and the home
# page, whose sections carry their own ids
THUMB_SKIP = ("atlas.html", "controls.html", "index.html")
_THUMB_HEAD = re.compile(r'<div class="sechead\b[^"]*">(?:(?!</div>).)*?<h2\b([^>]*)>(.*?)</h2>', re.S)


def _thumb_words(inner):
    """A heading's own words: its note references and markup left out."""
    inner = re.sub(r'<a class="nref"[^>]*>.*?</a>', "", inner, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", inner))).strip()


def _thumb_slug(words):
    return "sec-" + (re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")[:40].rstrip("-") or "part")


def thumb_heads(text):
    """(start, end, attrs, id or None, words) for every section head on a page,
    in document order."""
    out = []
    for m in _THUMB_HEAD.finditer(text):
        mid = re.search(r'\bid="([^"]+)"', m.group(1))
        out.append((m.start(1) - 3, m.end(1), m.group(1), mid.group(1) if mid else None, _thumb_words(m.group(2))))
    return out


def thumb_index(text, page):
    """The page with an address on every section head: one that had no id is
    given one, so any section can be linked."""
    if page in THUMB_SKIP:
        return text
    heads = thumb_heads(text)
    if len(heads) < THUMB_MIN or text.count("</main>") != 1:
        return text
    taken = set(re.findall(r'\bid="([^"]+)"', text))
    ids = []
    for _s, _e, _a, hid, words in heads:
        if not hid:
            base = hid = _thumb_slug(words)
            k = 2
            while hid in taken:
                hid, k = "%s-%d" % (base, k), k + 1
            taken.add(hid)
        ids.append(hid)
    # ids are written back to front so the offsets of the earlier heads hold
    for (s, e, attrs, hid, _w), want in reversed(list(zip(heads, ids))):
        if not hid:
            text = text[:s] + "<h2" + attrs + ' id="%s"' % want + text[e:]
    return text


# One list, in build/claims.py, because the register, the falsification wall
# and build/audit.js all read it from there. Kept as a literal here it drifted:
# a page added to this tuple and not to that list is generated, checked and
# never measured in a browser, and nothing said so.
SHELL_PAGES = tuple(claims.SHELL)

# ------------------------------------------------------------- checks ----
# The build guarantees what it generates. Everything it merely touches was
# still hand-maintained, and drifted: twenty-two pages claimed a canonical URL
# of /none, the footer printed the old address while linking to the new one,
# and two tools asked for an icon that was never there. None of that was
# visible in a diff, because nothing was looking. These three assertions look.
# They run on every build and fail it, which is the same move as the colophon
# applied to the build: state the rule, then let something disagree with you.

def _claims_ctx(problems=()):
    """What the register and the instrument are built from: the tallies and
    per-page records of the checks that have run, the audit's state, the
    falsifications on record, and the checks whose problems exist so far."""
    all_pages = list(SHELL_PAGES) + [p["url"] for p in P] + [k + ".html" for k in exceptions()["transcripts"]]
    fired = {m.group(1) for m in (re.match(r"check (\S+):", x) for x in problems) if m}
    return {"tally": getattr(check_site, "tally", {}), "records": getattr(check_site, "records", {}),
            "ran": getattr(check_site, "ran", set()),
            "shell_pages": list(SHELL_PAGES), "all_pages": all_pages, "aux_pages": list(claims.AUX),
            "audit": claims.audit_state(OUT, set(SHELL_PAGES), all_pages + list(claims.AUX)),
            "negatives": claims.negatives_state(ROOT), "fired": fired, "problems": []}


def _moment_text(body):
    """A finding as a reader can meet it: its text, the verdicts its options
    carry and its figures' labels."""
    attrs = " ".join(re.findall(r'\b(?:data-verdict|aria-label)="([^"]*)"', body))
    return html.unescape(re.sub(r"<[^>]+>", " ", body) + " " + attrs)


def _moment_numerals(text):
    """(value, decimals, as printed) for each numeral, leaving out the digits
    in file names, form names (T1, T4A), fiscal-year labels and run names."""
    text = re.sub(r"[\w./-]+\.(?:html|csv|json|py)\b", " ", text)
    text = re.sub(r"\b(?:T\d+A?|Run \d+)\b", " ", text)
    text = re.sub(r"\bFY(\d{4})\b", r"\1", text)
    out = []
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", text):
        s = m.group(0).rstrip(",")
        out.append((float(s.replace(",", "")), len(s.split(".")[1]) if "." in s else 0, s))
    return out


def _moment_records(problems):
    """{role: (headline figure, figures)}: what each finding may print, read
    from the record files directly and not through lens_finding_facts()."""
    import csv
    from fractions import Fraction
    import flagged_figures as ff
    rd = lambda rel: open(os.path.join(ROOT, rel), encoding="utf-8")
    out = {}
    # Audit: the results row, the filed lines and the readings the forensic
    # piece draws
    row = next(r for r in csv.DictReader(rd("mscore-results.csv"))
               if r["case"] == "Sino-Forest" and r["test_year"] == "FY2010")
    cuts = [float(k[len("flag_at_"):]) for k in row if k.startswith("flag_at_")]
    filed = {r["line_item"]: float(r["test_year"]) for r in csv.DictReader(rd("inputs-as-filed.csv"))
             if r["case"] == "Sino-Forest" and r["period"] == "FY2010 vs FY2009"}
    cont, net = filed["Income from continuing operations"], filed["Net income"]
    cfo, ta = filed["Cash from operating activities"], filed["Total assets"]
    m, w = float(row["M_score"]), ff.WEIGHT["TATA"]
    sf_t, sf_p, _pos = ff.load()
    v_c, v_n = ff.indices(sf_t, sf_p), ff.indices(sf_t, sf_p, tata=(net - cfo) / ta)
    if round(v_c["M"], 6) != m:
        problems.append(_p("53a", "mscore-results.csv: Sino-Forest FY2010 records M = %s; its filed lines give %.6f"
                                  % (row["M_score"], v_c["M"])))
    desc = re.search(r'<desc id="fhs-d">(.*?)</desc>', rd("flagged-in-hindsight.html").read(), re.S)
    reads = [float(x.replace("\u2212", "-")) for x in re.findall(r": ([\u2212-]\d+\.\d+)", desc.group(1) if desc else "")]
    out["audit"] = (("\u2212" if m < 0 else "") + "%.2f" % abs(m),
                    [m, float(row["TATA"]), v_c["M"], v_n["M"], v_n["TATA"], v_n["M"] - v_c["M"],
                     cont, net, cfo, ta, net - cont, w] + cuts + reads + [len(reads)])
    # Tax: the slips and the keyed return, in cents
    sc = json.load(rd("content/sign-case.json"))
    env, key = {}, {}
    for r in sc["envelope"]:
        env[r["line"]] = env.get(r["line"], 0) + int(r["cents"])
    for r in sc["keyed"]:
        key[r["line"]] = key.get(r["line"], 0) + int(r["cents"])
    var = [key.get(l, 0) - env.get(l, 0) for l in env]
    tax = [sum(env.values()), sum(key.values()), sum(var)] + list(env.values()) + list(key.values()) + var
    tax += [int(r["cents"]) for r in sc["envelope"] + sc["keyed"]]
    out["tax"] = ("$" + format(sum(env.values()) / 100.0, ",.2f"),
                  [c / 100.0 for c in tax] + [float(l) for l in env])
    # FP&A: the bridge
    vo = json.load(rd("content/valuation-output.json"))
    b = vo["bridge"]
    fpa = [b["from_value"], b["to_value"], b["gap"], b["adjustment"], b["growth_share_average"],
           b["terminal_growth_average"], vo["expansion_growth_capex_share"], b["corner_growth_share_percent"]]
    fpa += list(b["corners"].values()) + list(b["growth_share_first"].values()) + list(b["terminal_growth_first"].values())
    fpa += [b["terminal_growth_first"]["growth_share"] - b["growth_share_first"]["growth_share"]]
    fpa += [float(x) for k in b["corners"] for x in re.findall(r"\d+", k)]
    fpa += [b["corners"][k2] - b["corners"][k1] for k1 in b["corners"] for k2 in b["corners"]]
    out["fpa"] = ("$" + format(float(b["gap"]), ",.2f"), [float(x) for x in fpa])
    # Data: the four runs performed again on the published price lines
    lines = list(csv.DictReader(rd("disappearing-exception.csv")))
    prods = {}
    for r in lines:
        p = prods.setdefault(r["product"], {"stock": int(r["stock_units"]), "cost": [], "sell": []})
        p["cost" if r["line_type"] == "cost" else "sell"].append(
            (int(r["units"]), int(round(float(r["price_dollars"]) * 100))))
    def avg(ls, units):
        return (Fraction(sum(u * c for u, c in ls), sum(u for u, _c in ls)) if units
                else Fraction(sum(c for _u, c in ls), len(ls)))
    def cent(x):
        return Fraction(math.floor(x + Fraction(1, 2)))
    runs = []
    for units in (False, True):
        for early in (False, True):
            n, tot = 0, Fraction(0)
            for p in prods.values():
                cst, sll = avg(p["cost"], units), avg(p["sell"], units)
                if early:
                    cst, sll = cent(cst), cent(sll)
                if cst > sll:
                    n, tot = n + 1, tot + (cst - sll) * p["stock"]
            runs.append((n, float(cent(tot)) / 100.0))
    # the headline is the run the piece carries forward: weighted by units,
    # rounded once, at the end
    out["data"] = ("$" + format(runs[2][1], ",.2f"),
                   [x for r in runs for x in r] + [len(lines), len(prods)])
    # and Run 0 as filed, which the cockpit's row for it must agree with. No
    # role leads with it, so it is a record of two pages and of no finding
    r0 = rd("crucible-run-0.html").read()
    cut = re.search(r"<span>Cutoff (\d{4})-(\d{2})-(\d{2})</span>", r0)
    st = re.search(r'class="cm-bigstat num">([A-Z]+)<small>direction · probability ([\d.]+)</small>', r0)
    ck = re.search(r'crucible-run-0\.html">Run 0</a>.*?cutoff (\w{3}) (\d+) (\d{4}).*?<td>([A-Z]+) @ ([\d.]+)</td></tr>',
                   rd("crucible-cockpit.html").read(), re.S)
    if not (cut and st):
        problems.append(_p("53a", "crucible-run-0.html: the cutoff or verdict can no longer be read"))
        return out
    d = datetime.date(*map(int, cut.groups()))
    if not ck or (ck.group(1), int(ck.group(2)), int(ck.group(3)), ck.group(4), float(ck.group(5))) != (
            d.strftime("%b"), d.day, d.year, st.group(1), float(st.group(2))):
        problems.append(_p("53a", "crucible-cockpit.html: its Run 0 row disagrees with crucible-run-0.html "
                                  "on the cutoff or the result"))
    return out


def _ran(cid):
    """A check ran in this build. One that looks at pages says so through
    _look; one that reads the style sheet or the cards says so here. A claim
    citing a check that said neither rests on nothing, and claims.build()
    refuses it."""
    check_site.ran.add(cid)


def _look(cid, page):
    """A check looked at a page: recorded as held until a problem names it."""
    _ran(cid)
    check_site.records.setdefault(cid, {}).setdefault(page, True)


_PAGE_IN_PROBLEM = re.compile(r"^([A-Za-z0-9_.\-]+\.(?:html|webmanifest|json|css|js)): ")


def _p(cid, msg):
    """A problem line, named by the check that found it. When the line opens
    with a file name that check looked at, the record for that page turns
    false; otherwise the check's site-level record does."""
    m = _PAGE_IN_PROBLEM.match(msg)
    rec = check_site.records.setdefault(cid, {})
    page = "site"
    if m and m.group(1) in rec:
        page = m.group(1)
    else:
        m2 = re.match(r"^([\w.\-]+): ", msg)
        if m2 and (m2.group(1) + ".html") in rec:
            page = m2.group(1) + ".html"
    rec[page] = False
    return "check %s: %s" % (cid, msg)


class ResumeLinks(HTMLParser):
    """Count real links, ignoring commented markup and JavaScript strings."""
    found = False

    def handle_starttag(self, tag, attrs):
        if tag == "a" and re.fullmatch(r"/?resume\.html(?:[?#].*)?", dict(attrs).get("href") or ""):
            self.found = True


def check_site():
    problems, files = [], set(os.listdir(OUT))
    # every check tallies what it looked at, so the register on the colophon
    # can print a denominator beside each claim rather than a bare pass
    T = check_site.tally = {}
    # and which pages each check looked at, with the outcome per page, so the
    # instrument on the controls page can draw one glyph per (page, check)
    R = check_site.records = {}
    # and which ran at all
    check_site.ran = set()
    look = _look
    # check 13's coverage is known up front (the scan runs in main's fixpoint,
    # after the pages are written), so the controls page can be read back
    # against it by check 29
    for f in SHELL_PAGES:
        look("13", f)
    T["numerals"] = {"n": getattr(_typed_numerals, "checked", 0), "pages": len(SHELL_PAGES)}
    html_files = sorted(f for f in files if f.endswith(".html") and f not in VERIFICATION)
    # morphogenesis/ holds one self-contained application, full screen and
    # always animating, so it is not a piece: its project page,
    # morphogenesis.html, is the piece, and links into it.
    for sub in ("cards", "fonts", "content", "build", "morphogenesis"):
        if os.path.isdir(os.path.join(OUT, sub)):
            files |= {sub + "/" + f for f in os.listdir(os.path.join(OUT, sub))}

    def local(u):
        if not u or re.match(r"^(https?:|mailto:|tel:|#|data:|//|javascript:)", u):
            return None
        # The site is served at the domain root, so a root-relative URL names
        # the same file its bare form does. 404.html uses them on purpose:
        # GitHub Pages serves that page at any missing path, at any depth.
        return u.lstrip("/").split("#")[0].split("?")[0] or None

    for f in sorted(os.listdir(OUT)):
        if not f.endswith(".html") or f in VERIFICATION:
            continue
        text = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        look("1", f); look("2", f); look("3", f)

        # 1. every canonical resolves to a file that exists
        T.setdefault("hosts", {"pages": 0})["pages"] += 1
        for m in re.finditer(r'<link rel="canonical" href="([^"]+)"', text):
            href = m.group(1)
            T.setdefault("canonicals", {"n": 0})["n"] += 1
            if not href.startswith(SITE_URL):
                problems.append(_p("1", f"{f}: canonical points off-site, {href}"))
                continue
            rest = href[len(SITE_URL):].lstrip("/") or "index.html"
            if rest not in files:
                problems.append(_p("1", f"{f}: canonical is {href}, which is not a file here"))

        # 2. no page names a host other than this one
        # bare, not just inside a URL: the stale address that survived the
        # move was sitting in link text, where a URL pattern never saw it
        for host in set(re.findall(r"\b[A-Za-z0-9][A-Za-z0-9-]*\.github\.io\b", text)):
            if host != HOST and host not in CITED_HOSTS:
                problems.append(_p("2", f"{f}: mentions {host}, which is not this site"))

        # 3. every local href and src resolves. Script and style blocks are cut
        # first: a page that builds its own markup client-side has href= inside
        # a template literal, and `${esc(s.url)}` is live code, not a dead link.
        prose = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", text, flags=re.S | re.I)
        tl = T.setdefault("links", {"n": 0, "pages": 0})
        tl["pages"] += 1
        for m in re.finditer(r'(?:href|src)="([^"]+)"', prose):
            u = local(m.group(1))
            # a URL a script assembles is not a link
            if u and "' +" not in u:
                tl["n"] += 1
                if u not in files:
                    problems.append(_p("3", f"{f}: links to {u}, which does not exist"))

        # 43. The shell, converted documents and standalone pieces (including
        # transcripts) must offer a route even when scripts are disabled.
        if f not in PROTECTED:
            look("43", f)
            routes = T.setdefault("hire", {"pages": 0, "missing": 0})
            routes["pages"] += 1
            links = ResumeLinks()
            links.feed(prose)
            if not links.found:
                routes["missing"] += 1
                problems.append(_p("43", f"{f}: no link to resume.html"))

    # 4. every manifest icon resolves
    for f in sorted(os.listdir(OUT)):
        if not f.endswith(".webmanifest"):
            continue
        look("4", f)
        try:
            data = json.load(open(os.path.join(OUT, f), encoding="utf-8"))
        except Exception as e:
            problems.append(_p("4", f"{f}: is not readable as JSON ({e})"))
            continue
        for icon in data.get("icons", []):
            T.setdefault("icons", {"n": 0})["n"] += 1
            if icon.get("src") not in files:
                problems.append(_p("4", f"{f}: names icon {icon.get('src')}, which does not exist"))

    # 5. a figure shown on a page must have its colour scope generated. A
    # lifted figure inherits nothing from the page it lands on: registering it
    # in figures.json and forgetting the variables renders it in default black,
    # which is exactly what happened the first time a fourth one was added.
    sheet = ""
    fpath = os.path.join(OUT, "figures.css")
    if os.path.exists(fpath):
        sheet = open(fpath, encoding="utf-8").read()
    for f in list(SHELL_PAGES) + ["canadian-dcf-cca.html"]:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8", errors="ignore").read()
        look("5", f)
        for fid in set(re.findall(r'id="(fs-[a-z0-9]+)"', text)):
            T.setdefault("figscope", {"n": 0})["n"] += 1
            if ("#" + fid) not in sheet:
                problems.append(_p("5", f"{f}: shows figure {fid}, which has no colour "
                                f"scope in figures.css"))

    # 6. a converted document must carry exactly one top-level heading in its
    # body. More than one means the stylesheet's title-suppressing rule is
    # deleting section headings from the page, which is how eight of them
    # disappeared from one piece without anything failing.
    for f in sorted(os.listdir(OUT)):
        if not f.endswith(".html") or f in VERIFICATION:
            continue
        text = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        i = text.find('class="docbody"')
        if i == -1:
            continue
        look("6", f)
        # per document body: the reader edition embeds every converted note,
        # each with its own body and its own single heading
        bodies = re.findall(r'<article class="docbody"[^>]*>(.*?)</article>', text, re.S)
        counts = [len(re.findall(r"<h1[\s>]", b)) for b in bodies] if bodies else [len(re.findall(r"<h1[\s>]", text[i:]))]
        T.setdefault("onehead", {"docs": 0})["docs"] += len(counts)
        for n in counts:
            if n > 1:
                problems.append(_p("6", f"{f}: {n} top-level headings in a document body; "
                                f"all but the first are hidden by the stylesheet"))
                break

    # 7. the head has to hold. Every generated tag can be correct and still be
    # useless if the browser has already closed <head> before reaching it: one
    # stray element there ends the head, and the canonical and the Open Graph
    # tags after it are parsed into <body>, where no scraper reads them. The
    # tags are checked by name after quoted attribute values and comments are
    # removed, so a "<" inside a data URL is not mistaken for markup.
    HEAD_OK = {"html", "head", "meta", "link", "title", "/title", "script",
               "/script", "style", "/style", "base", "noscript", "/noscript",
               "!doctype", "/head"}
    for f in sorted(os.listdir(OUT)):
        if not f.endswith(".html") or f in VERIFICATION:
            continue
        text = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        j = text.lower().find("</head>")
        T.setdefault("heads", {"pages": 0})["pages"] += 1
        look("7", f)
        if j == -1:
            problems.append(_p("7", f"{f}: has no </head>"))
            continue
        # Style and script bodies go first. Their contents are not markup, and
        # the quotes inside a stylesheet do not pair with the quotes in the
        # tags around it: leaving them in let a run of CSS quotes swallow the
        # very element this check exists to find.
        head_txt = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", text[:j],
                          flags=re.S | re.I)
        head_txt = re.sub(r"<!--.*?-->", "", head_txt, flags=re.S)
        head_txt = re.sub(r'"[^"]*"', '""', head_txt)
        head_txt = re.sub(r"'[^']*'", "''", head_txt)
        for tag in set(re.findall(r"<(/?[A-Za-z!][A-Za-z0-9]*)", head_txt)):
            if tag.lower() not in HEAD_OK:
                problems.append(_p("7", f"{f}: <{tag}> inside <head> ends the head early; "
                                f"everything after it is parsed into the body"))

    # 8. every mark on the atlas lands somewhere real. The globe is only worth
    # having if a click opens the passage it names, and the passage is named by
    # an anchor inside another document, which nothing else on the site checks.
    # A heading renamed in a piece changes its generated id, and this is what
    # notices before the mark starts pointing at nothing.
    apath = os.path.join(OUT, "atlas.html")
    if os.path.exists(apath):
        atext = open(apath, encoding="utf-8", errors="ignore").read()
        marks = re.findall(r'<li data-p="[^"]*"[^>]*>\s*<a href="([^"]+)"', atext)
        want = {}
        for href in marks:
            f, _, frag = href.partition("#")
            want.setdefault(f, set()).add(frag)
        T["atlas_marks"] = {"n": len(marks), "files": len(want)}
        look("8", "atlas.html")
        for f, frags in sorted(want.items()):
            fp = os.path.join(OUT, f)
            if not os.path.exists(fp):
                problems.append(_p("8", f"atlas.html: {len(frags)} marks point into {f}, "
                                f"which does not exist"))
                continue
            have = set(re.findall(r'\bid="([^"]+)"',
                                  open(fp, encoding="utf-8", errors="ignore").read()))
            missing = sorted(x for x in frags if x and x not in have)
            if missing:
                problems.append(_p("8", f"atlas.html: {len(missing)} mark(s) point at "
                                f"anchors {f} does not carry, first is "
                                f"#{missing[0]}"))
        if marks and not want:
            problems.append(_p("8", "atlas.html: carries no marks"))

    # 9. every listed piece has a file behind it
    T["listed"] = {"n": len(P)}
    for x in P:
        look("9", x["url"])
        if x["url"] not in files:
            problems.append(_p("9", f"content/pieces.json: {x['slug']} points at {x['url']}, which does not exist"))
    # a lens may light only listed pieces, and must light enough to fill its flagships
    listed9 = {x["slug"] for x in P}
    ids9 = [r["id"] for r in LENSES]
    if len(set(ids9)) != len(ids9) or "all" in ids9 or "roles" in ids9:
        problems.append(_p("9", "content/pieces.json: lens ids must be unique; 'all' is Everything's, and 'roles' names the lens data"))
    for r in LENSES:
        for sl in r.get("pieces", []):
            if sl not in listed9:
                problems.append(_p("9", f"content/pieces.json: the {r['id']} lens names {sl}, which is not a listed piece"))
        if len(lens_pieces(r)) < LENS_FLAGSHIPS:
            problems.append(_p("9", f"content/pieces.json: the {r['id']} lens names fewer pieces than its flagships"))
        # a role's evidence is one of its own pieces, and the passage its link
        # opens at is one that piece carries
        ev9 = r.get("evidence") or {}
        if ev9:
            sl9 = ev9.get("slug") or ""
            if sl9 not in r.get("pieces", []) or sl9 not in listed9:
                problems.append(_p("9", f"content/pieces.json: the {r['id']} lens names {sl9 or 'nothing'} as its evidence, "
                                        "which is not a listed piece the lens names"))
            elif ev9.get("anchor"):
                url9 = next(x["url"] for x in P if x["slug"] == sl9)
                path9 = os.path.join(OUT, url9)
                # a listed file that does not exist is reported above; the
                # anchor cannot be looked for in it, and must not stop the run
                if os.path.exists(path9):
                    ids9e = set(re.findall(r'\bid="([^"]+)"', open(path9, encoding="utf-8", errors="ignore").read()))
                    if ev9["anchor"] not in ids9e:
                        problems.append(_p("9", f"content/pieces.json: the {r['id']} lens opens its evidence at "
                                                f"#{ev9['anchor']}, which {url9} does not carry"))

    # 10. every character the pages show that Inter could render is in the
    # self-hosted subset. A glyph outside the subset silently falls to the
    # metric-matched fallback, which is exactly the mixed typography the
    # self-hosting exists to prevent. When this fires, re-subset:
    #   pyftsubset node_modules/inter-ui/variable/InterVariable.woff2
    #     --unicodes-file=<updated set> --flavor=woff2 ...
    try:
        _sub = {int(x) for x in open(
            os.path.join(HERE, "font-subset-cmap.txt")).read().split(",")}
        _full = {int(x) for x in open(
            os.path.join(HERE, "font-full-cmap.txt")).read().split(",")}
        _missing = {}
        _seen_chars = set()
        _ts = T.setdefault("subset", {"chars": 0, "pages": 0})
        for f in sorted(os.listdir(OUT)):
            if not f.endswith(".html") or f in VERIFICATION:
                continue
            raw = open(os.path.join(OUT, f), encoding="utf-8",
                       errors="ignore").read()
            body = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", raw,
                          flags=re.S | re.I)
            body = re.sub(r"<[^>]+>", "", body)
            _ts["pages"] += 1
            look("10", f)
            for ch in set(body):
                cp = ord(ch)
                if cp > 32:
                    _seen_chars.add(cp)
                if cp > 32 and cp in _full and cp not in _sub:
                    _missing.setdefault(ch, f)
        _ts["chars"] = len(_seen_chars)
        for ch, f in sorted(_missing.items()):
            problems.append(_p("10", 
                "font subset: U+%04X (%r) in %s renders in the fallback, "
                "not Inter; re-subset InterVariable-sub.woff2" % (ord(ch), ch, f)))
    except FileNotFoundError:
        problems.append(_p("10", "font subset: build/font-*-cmap.txt missing"))

    # 10c. the chrome faces carry every character the shell can show. site.css
    # sets the shell in IBM Plex Mono as well as Inter, and
    # those faces were once borrowed from two pieces' subsets, which lacked the
    # degree sign every position angle prints. A character a page that loads
    # site.css can show (text, attributes, inline data, the scripts' strings,
    # the piece titles) and the family can render must be in the upright
    # subsets; the italic must carry what the thesis sets in italic. site.css
    # loads exactly the recorded chrome files, at their recorded weights.
    import chrome_fonts
    _man10 = {}
    try:
        _man10 = json.load(open(os.path.join(OUT, "fonts", "manifest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        problems.append(_p("10c", "fonts/manifest.json: unreadable"))
    _chrome10 = {f: r for f, r in (_man10.get("files") or {}).items() if r.get("piece") == "chrome"}
    _shown10 = chrome_fonts.shown(OUT)
    _shell10 = chrome_fonts.shell_pages(OUT)
    for _f10, _raw10 in _shell10:
        look("10c", _f10)
    T["chrome"] = {"faces": len(_chrome10), "pages": len(_shell10),
                   "roman": len(_shown10["roman"]), "italic": len(_shown10["italic"])}
    for _fn10, _r10 in sorted(_chrome10.items()):
        _have10 = set(_r10.get("codepoints") or [])
        _fam10 = set(((_man10.get("families") or {}).get(_r10.get("family_dir")) or {}).get("cmap") or [])
        _lack10 = [(cp, w) for cp, w in sorted(_shown10.get(_r10.get("shown"), {}).items())
                   if cp in _fam10 and cp not in _have10]
        for cp, w in _lack10[:6]:
            problems.append(_p("10c", "%s: U+%04X (%r) is not in %s; run build/chrome_fonts.py"
                               % (w, cp, chr(cp), _fn10)))
        if len(_lack10) > 6:
            problems.append(_p("10c", "%s lacks %d more characters the shell shows; run build/chrome_fonts.py"
                               % (_fn10, len(_lack10) - 6)))
    _css10 = open(os.path.join(OUT, "site.css"), encoding="utf-8").read()
    _faces10 = {}
    for _blk10 in re.findall(r"@font-face\s*\{([^}]*)\}", _css10):
        _fam = re.search(r'font-family:\s*"?([\w ]+?)"?\s*;', _blk10)
        _src = re.search(r'url\("?([^")]+)"?\)', _blk10)
        if not (_fam and _src) or _fam.group(1) not in ("IBMPlexMono", "SourceSerif4"):
            continue
        _w = re.search(r"font-weight:\s*([\d ]+);", _blk10)
        _faces10[_src.group(1)] = (_w.group(1).strip() if _w else "", "italic" in _blk10)
    for _fn10, (_w10, _it10) in sorted(_faces10.items()):
        _r10 = _chrome10.get(_fn10)
        if not _r10:
            problems.append(_p("10c", "site.css: sets the shell in %s, which is not a recorded chrome face" % _fn10))
        elif _w10 != str(_r10.get("weight")) or _it10 != bool(_r10.get("italic")):
            problems.append(_p("10c", "site.css: declares %s at weight %s%s; the manifest records %s%s"
                               % (_fn10, _w10, " italic" if _it10 else "", _r10.get("weight"),
                                  " italic" if _r10.get("italic") else "")))
    # every piece whose strip sets its title in the shell's serif shows only
    # characters those two faces hold
    _have10 = {k: set((_man10.get("files") or {}).get("fonts/sourceserif4-chrome%s.woff2" % x, {}).get("codepoints") or [])
               for k, x in (("up", ""), ("it", "-italic"))}
    for _q10 in P:
        if _q10["url"] not in files:
            continue                      # check 9 has named it
        _t10 = open(os.path.join(OUT, _q10["url"]), encoding="utf-8", errors="ignore").read()
        if 'id="__rb-style"' not in _t10:
            continue
        for _h10 in re.findall(r"<h1\b[^>]*>(.*?)</h1>", _t10, re.S):
            _it10 = html.unescape(re.sub(r"<[^>]+>", "", "".join(re.findall(r"<(?:em|i)\b[^>]*>(.*?)</(?:em|i)>", _h10, re.S))))
            _up10 = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<(em|i)\b[^>]*>.*?</\1>", "", _h10, flags=re.S)))
            for _k10, _s10 in (("up", _up10), ("it", _it10)):
                _miss10 = sorted({c for c in _s10 if ord(c) > 32 and ord(c) not in _have10[_k10]})
                if _miss10:
                    problems.append(_p("10c", "%s: its title shows %s, which the shell's serif lacks" % (_q10["url"], " ".join(map(repr, _miss10)))))
    for _fn10 in sorted(set(_chrome10) - set(_faces10)):
        problems.append(_p("10c", "site.css: never loads the chrome face %s" % _fn10))
    # 10d. a rule asks Plex Mono only for a weight a file supplies. The mono is
    # three static faces; a weight between them (560, 640, 660, 700 were all
    # asked for) is drawn from a neighbour while the stylesheet says otherwise.
    _mono_w10 = {w for _fn10, (w, _it) in _faces10.items() if "ibmplexmono" in _fn10}
    for _m10 in re.finditer(r"([^{}]*)\{([^{}]*)\}", _css10):
        _d10 = _m10.group(2)
        _sh10 = re.search(r'(?:^|;)\s*font:\s*(\d{3})\s[^;]*"IBMPlexMono"', _d10)
        _fw10 = re.search(r"font-weight:\s*(\d{3})", _d10) if re.search(r'font-family:\s*"IBMPlexMono"', _d10) else None
        for _hit in (_sh10, _fw10):
            if _hit and _hit.group(1) not in _mono_w10:
                _ln10 = _css10[:_m10.start(2)].count("\n") + 1
                problems.append(_p("10d", "site.css: line %d asks IBMPlexMono for weight %s; the faces are %s"
                                   % (_ln10, _hit.group(1), ", ".join(sorted(_mono_w10)))))
        if re.search(r'font-family:\s*"IBMPlexMono"', _d10) and re.search(r"var\(--meta-weight\)", _d10):
            _ln10 = _css10[:_m10.start(2)].count("\n") + 1
            problems.append(_p("10d", "site.css: line %d asks IBMPlexMono for var(--meta-weight); use var(--mono-weight) or %s"
                               % (_ln10, ", ".join(sorted(_mono_w10)))))

    # 53a. every figure a role's finding prints is a figure its record holds.
    # The verdicts a pick reveals once lived as typed strings in site.js, about
    # twenty figures no check read, and the Data moment named a mechanism
    # ("join and null rules") its piece never uses. Each finding on the pages
    # that carry one is read back: its headline figure must be the record's,
    # every numeral in its text, its verdicts and its figures' labels must be
    # one its own record files hold (read here, not through the code that
    # wrote the copy), and the Data moment may not use the retired words.
    _rec53 = _moment_records(problems)
    _seen53 = set()
    for _pg53 in ("index.html", "atlas.html", "selected.html"):
        _fp53 = os.path.join(OUT, _pg53)
        if not os.path.exists(_fp53):
            continue
        look("53a", _pg53)
        _raw53 = open(_fp53, encoding="utf-8").read()
        for _m53 in re.finditer(r'<aside class="lens-find" data-find="([\w-]+)"[^>]*>(.*?)</aside>', _raw53, re.S):
            _rid53, _body53 = _m53.group(1), _m53.group(2)
            _key53 = "audit" if _rid53 == "all" else _rid53
            _seen53.add(_key53)
            if _key53 not in _rec53:
                problems.append(_p("53a", "%s: the %s finding has no record to be held to" % (_pg53, _rid53)))
                continue
            _fig53, _ok53 = _rec53[_key53]
            _hd53 = re.search(r'<p class="lens-find-fig"><b>([^<]*)</b>', _body53)
            if not _hd53 or html.unescape(_hd53.group(1)) != _fig53:
                problems.append(_p("53a", "%s: the %s finding prints %s; its record gives %s"
                                   % (_pg53, _rid53, html.unescape(_hd53.group(1)) if _hd53 else "no figure", _fig53)))
            _txt53 = _moment_text(_body53)
            if _key53 == "data":
                for _w53 in re.findall(r"\b(join|null|errors logged|runtime error|ledger lines)\b", _txt53, re.I):
                    problems.append(_p("53a", "%s: the Data finding says \"%s\", which disappearing-exception.html "
                                              "never does" % (_pg53, _w53)))
            for _v53, _d53, _s53 in _moment_numerals(_txt53):
                if not any(abs(round(abs(x), _d53) - _v53) < 1e-9 for x in _ok53) and not (
                        _d53 == 0 and 1900 <= _v53 <= 2030):
                    problems.append(_p("53a", "%s: the %s finding prints %s, which no figure in its record gives"
                                       % (_pg53, _rid53, _s53)))
        if _pg53 == "index.html":
            for _rid53, (_fig53, _ok53) in sorted(_rec53.items()):
                _ls53 = re.search(r'id="lens-%s".*?class="ls-fig">([^<]*)<' % re.escape(_rid53), _raw53, re.S)
                if _ls53 and html.unescape(_ls53.group(1)) != _fig53:
                    problems.append(_p("53a", "index.html: the lead sheet prints %s for %s; its record gives %s"
                                       % (html.unescape(_ls53.group(1)), _rid53, _fig53)))
    for _rid53 in sorted(set(_rec53) - _seen53):
        problems.append(_p("53a", "index.html: no page carries the %s finding" % _rid53))

    # 10b. the Atlas address has one spelling. The atlas-url block in site.js
    # is the only code that writes the query string or the history entry;
    # atlas.html and every standalone return script carry it byte for byte;
    # and every view token the scripts and the markup use is one it declares.
    # Equal Earth once left the Atlas as view=equal and came back reading
    # eqearth, landing on the Globe under a strip that said List.
    _blk = atlas_url_block()
    _views = set(re.findall(r'(\w+):\s*"[^"]+"', re.search(r"VIEWS = \{([^}]*)\}", _blk).group(1)))
    for _f in ["atlas.html"] + sorted(f for f in os.listdir(OUT) if f.endswith(".html")
                                       and "<!--__rbp-->" in open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()):
        if _blk not in open(os.path.join(OUT, _f), encoding="utf-8", errors="ignore").read():
            problems.append(_p("10b", "%s: its copy of the atlas-url block differs from site.js's" % _f))
    for _js in ("site.js", "atlas.js", "atlas-sample.js"):
        _src = open(os.path.join(OUT, _js), encoding="utf-8").read()
        _src = _src.replace(_blk, "")
        for _m in re.finditer(r"searchParams\.set\(|history\.(?:replace|push)State\(", _src):
            _line = _src[:_m.start()].count("\n") + 1
            _ctx = _src[_m.start():_m.start() + 80]
            if '"#label-"' in _ctx:
                continue
            problems.append(_p("10b", "%s line %d writes the address outside the atlas-url block" % (_js, _line)))
        for _t in re.findall(r'setView\("(\w+)"\)|data-mob-view="(\w+)"|view === "(\w+)"', _src):
            _t = next(x for x in _t if x)
            if _t not in _views:
                problems.append(_p("10b", "%s uses the view token %r, which the atlas-url block does not declare" % (_js, _t)))
        if re.search(r"""["'=]eqearth\b""", _src):
            problems.append(_p("10b", "%s spells Equal Earth as eqearth; the token is equal" % _js))
    for _t in re.findall(r'data-mob-view="(\w+)"', open(os.path.join(OUT, "atlas.html"), encoding="utf-8").read()):
        if _t not in _views:
            problems.append(_p("10b", "atlas.html: the thumb bar offers the view %r, which the atlas-url block does not declare" % _t))

    # 11. the injected chrome carries the palette as literals, because the
    # standalone pieces do not load site.css. Nothing kept the two in
    # agreement: a palette change in the stylesheet would ship every piece
    # with last year's chrome. Every colour the chrome states must therefore
    # exist somewhere in site.css's own vocabulary (white and black are
    # allowed: the pill states them on purpose, on surfaces that never
    # change with the palette).
    def _hexes(text):
        out = set()
        for h in re.findall(r'#([0-9a-fA-F]{6})\b', text):
            out.add(h.lower())
        for h in re.findall(r'#([0-9a-fA-F]{3})\b(?![0-9a-fA-F])', text):
            out.add("".join(c * 2 for c in h.lower()))
        for r, g, b in re.findall(r'rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)', text):
            out.add("%02x%02x%02x" % (int(r), int(g), int(b)))
        return out
    try:
        _vocab = _hexes(open(os.path.join(OUT, "site.css"), encoding="utf-8").read())
        _chrome = _hexes(RETURN_BAR) | _hexes(RETURN_PILL) | _hexes(TOOL_ROW)
        T["chrome"] = {"n": len(_chrome)}
        look("11", "site")
        _stray = _chrome - _vocab - {"ffffff", "000000"}
        for h in sorted(_stray):
            problems.append(_p("11", "injected chrome: #%s is not a colour site.css knows; "
                            "the chrome palette in build_site.py has drifted from "
                            "the stylesheet" % h))
    except FileNotFoundError:
        problems.append(_p("11", "injected chrome: site.css missing, palette unverifiable"))
    # 11a. one placement, two renderers, one picture. The Atlas page's marks
    # and the home page's teaser payload are both read back from the built
    # files and held to the points place() produced: the same count, and the
    # same positions at the precision each carries. A heading harvested from
    # the build's own chrome once put a 1,553rd mark on the sphere and passed
    # every other check, because its anchor resolved.
    pts = ATLAS.get("points") or []
    apath = os.path.join(OUT, "atlas.html")
    if pts and os.path.exists(apath):
        atext = open(apath, encoding="utf-8", errors="ignore").read()
        look("11a", "atlas.html")
        marks = re.findall(r'<li data-p="([^"]+)"', atext)
        links = re.findall(r'<li data-p="[^"]*"[^>]*>\s*<a href="[^"]+"', atext)
        if len(marks) != len(pts) or len(links) != len(pts):
            problems.append(_p("11a", "atlas.html: %d marks and %d links read back, %d points placed"
                            % (len(marks), len(links), len(pts))))
        want = {p3(q["p"]) for q in pts}
        T.setdefault("placement", {})["marks"] = len(marks)
        stray = [m for m in marks if m not in want]
        if stray:
            problems.append(_p("11a", "atlas.html: %d mark(s) at positions the placement did not produce, first %s"
                            % (len(stray), stray[0])))
    ipath = os.path.join(OUT, "index.html")
    if pts and os.path.exists(ipath):
        itext = open(ipath, encoding="utf-8", errors="ignore").read()
        look("11a", "index.html")
        m = re.search(r'data-pts="([^"]*)"', itext)
        tease = [x for x in (m.group(1).split(";") if m else []) if x]
        T.setdefault("placement", {})["teaser"] = len(tease)
        if len(tease) != len(pts):
            problems.append(_p("11a", "index.html: teaser carries %d marks, %d points placed" % (len(tease), len(pts))))
        want2 = {"%.2f,%.2f,%.2f" % (q["p"][0], q["p"][1], q["p"][2]) for q in pts}
        stray2 = [x for x in tease if ",".join(x.split(",")[:3]) not in want2]
        if stray2:
            problems.append(_p("11a", "index.html: %d teaser mark(s) at positions the placement did not produce, first %s"
                            % (len(stray2), stray2[0])))

    # 11a2. the weights add back. Every mark's apportioned word weight is read
    # from the built page and summed; the sum must equal the corpus line, because
    # each document's weights add to its measured count and a shared heading
    # carries the sum of its owners' shares.
    if pts and os.path.exists(apath):
        ws = [int(x) for x in re.findall(r'<li data-p="[^"]*" data-w="(\d+)"', atext)]
        T["weights"] = {"marks": len(ws), "sum": sum(ws)}
        look("11a2", "atlas.html")
        if len(ws) != len(pts):
            problems.append(_p("11a2", "atlas.html: %d marks carry a weight, %d points placed" % (len(ws), len(pts))))
        elif sum(ws) != TOTAL_WORDS:
            problems.append(_p("11a2", "atlas.html: mark weights add to %s, the corpus line says %s"
                            % (format(sum(ws), ","), format(TOTAL_WORDS, ","))))
        # Every shared mark's nested owner list must reconcile to its pooled
        # weight with its listed owner first, and every document's own marks
        # plus shared contributions must equal its measured word count.
        doc_w11 = {}
        shared_checked11 = 0
        for sec11 in re.finditer(r'<section class="areg" data-s="([^"]+)".*?</section>', atext, re.S):
            dslug11 = sec11.group(1)
            ol11 = re.search(r'<ol class="areg-l">(.*)</ol>\s*</section>', sec11.group(0), re.S)
            if not ol11:
                continue
            for chunk11 in re.split(r'(?=<li data-p=")', ol11.group(1)):
                hm11 = re.match(r'<li data-p="[^"]*" data-w="(\d+)"([^>]*)>(.*)', chunk11, re.S)
                if not hm11:
                    continue
                mw11 = int(hm11.group(1))
                mattr11 = hm11.group(2)
                mbody11 = hm11.group(3)
                if ' data-o="' in mattr11:
                    shared_checked11 += 1
                    om11 = re.search(r'<ol class="aown">(.*?)</ol>', mbody11, re.S)
                    if not om11:
                        problems.append(_p("11a2", "atlas.html: shared mark under %s carries no owner breakdown" % dslug11))
                        continue
                    orows11 = re.findall(r'<li data-s="([^"]+)" data-w="(\d+)" data-k="(\d+)"><a href="([^"]+)">', om11.group(1))
                    if not orows11:
                        problems.append(_p("11a2", "atlas.html: empty owner breakdown under %s" % dslug11))
                        continue
                    if orows11[0][0] != dslug11:
                        problems.append(_p("11a2", "atlas.html: shared mark under %s lists %s first instead of %s" % (dslug11, orows11[0][0], dslug11)))
                    if sum(int(x[1]) for x in orows11) != mw11:
                        problems.append(_p("11a2", "atlas.html: shared mark under %s sums to %d across owners, pooled %d"
                                           % (dslug11, sum(int(x[1]) for x in orows11), mw11)))
                    for oslug11, ow11, _, _ in orows11:
                        doc_w11[oslug11] = doc_w11.get(oslug11, 0) + int(ow11)
                else:
                    doc_w11[dslug11] = doc_w11.get(dslug11, 0) + mw11
        want_shared11 = sum(1 for q in pts if q["n"] > 1)
        if shared_checked11 != want_shared11:
            problems.append(_p("11a2", "atlas.html: read %d shared marks, expected %d" % (shared_checked11, want_shared11)))
        for p11 in P:
            if doc_w11.get(p11["slug"], 0) != p11["words"]:
                problems.append(_p("11a2", "atlas.html: %s owner weights sum to %d, measured %d"
                                   % (p11["slug"], doc_w11.get(p11["slug"], 0), p11["words"])))
                break

    # 28. where a document sits is a rule, and the pages hold to it. The rule
    # gives each origin a zone of latitude with the area of its share of the
    # sections, draws each document as a disc of two thirds of its share's
    # area, settles the discs apart inside their zones until no two touch, and
    # lays a document's own sections on an equal-area spiral inside its disc,
    # the first at the centre. Every centre and radius the Atlas index and the
    # home sphere carry is recomputed from the section counts and compared;
    # every disc is held inside its zone and clear of every other; every own
    # mark is held at its spiral position; a shared heading is counted, not
    # held, because it sits between its owners.
    regs = ATLAS.get("regions") or []
    placed_slugs = {r["s"] for r in regs}
    counts28 = {}
    for pt28 in ATLAS.get("points") or []:
        for o28 in (pt28.get("o") or [pt28["s"]]):
            counts28[o28] = counts28.get(o28, 0) + 1
    # the author is a document of the rule too, with the origin the placement gave it
    pieces28 = [p for p in P if p["slug"] in placed_slugs]
    if "author" in placed_slugs:
        pieces28.append({"slug": "author", "surface": "author"})
    rule28, zones28 = atlas_mod.layout(pieces28, counts28)
    want_c = {slug: atlas_mod.centroid_of(e) for slug, e in rule28.items()}
    want_r = {slug: e["r"] for slug, e in rule28.items()}
    T["position"] = {"documents": len(want_c), "pages": 0, "zones": len(zones28), "read_back": 0,
                     "pairs": 0, "overlap": 0, "marks": 0, "shared": 0, "off": 0, "outside": 0}
    def _ang28(a, b):
        d = sum(x * y for x, y in zip(a, b)) / max(1e-9, math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(x * x for x in b)))
        return math.acos(max(-1.0, min(1.0, d)))
    def _hold_positions(f, got, radii):
        """got: slug -> (x, y, z) and radii: slug -> disc radius, as the page carries them."""
        look("28", f)
        T["position"]["pages"] += 1
        T["position"]["read_back"] += len(got)
        if set(got) != set(want_c):
            problems.append(_p("28", "%s: carries %d document positions, the rule places %d" % (f, len(got), len(want_c))))
        for slug, xyz in got.items():
            w = want_c.get(slug)
            if w and max(abs(a - b) for a, b in zip(xyz, w)) > 2e-3:
                problems.append(_p("28", "%s: %s sits at %s; its zone, its start and the settling put it at %s"
                                   % (f, slug, ",".join("%.3f" % v for v in xyz), ",".join("%.3f" % v for v in w))))
                break
        for slug, r in radii.items():
            if slug in want_r and abs(r - want_r[slug]) > 2e-3:
                problems.append(_p("28", "%s: %s is drawn as a disc of %.3f rad; two thirds of its share is %.3f"
                                   % (f, slug, r, want_r[slug])))
                break
        for surf, (ytop, ybot) in zones28.items():
            lo = math.acos(max(-1.0, min(1.0, ytop))); hi = math.acos(max(-1.0, min(1.0, ybot)))
            for s2 in sorted(got):
                if rule28.get(s2, {}).get("zone") != surf:
                    continue
                th = math.acos(max(-1.0, min(1.0, got[s2][1])))
                r = radii.get(s2, want_r.get(s2, 0.0))
                if (lo > 1e-9 and th < lo + r - 2e-3) or (hi < math.pi - 1e-9 and th > hi - r + 2e-3):
                    problems.append(_p("28", "%s: %s is %s work and its disc crosses out of its zone" % (f, s2, surf)))
                    break
        slugs = sorted(got)
        shown = 0
        for i28, a in enumerate(slugs):
            for b in slugs[i28 + 1:]:
                T["position"]["pairs"] += 1
                if _ang28(got[a], got[b]) < radii.get(a, want_r.get(a, 0.0)) + radii.get(b, want_r.get(b, 0.0)) - 2e-3:
                    T["position"]["overlap"] += 1
                    if shown < 2:
                        shown += 1
                        problems.append(_p("28", "%s: the discs of %s and %s overlap" % (f, a, b)))
    if regs and os.path.exists(apath):
        got, radii = {}, {}
        for m in re.finditer(r'<section class="areg" data-s="([^"]+)"[^>]*?data-c="([^"]+)" data-r="([^"]+)"', atext, re.S):
            got[m.group(1)] = tuple(float(v) for v in m.group(2).split(","))
            radii[m.group(1)] = float(m.group(3))
        _hold_positions("atlas.html", got, radii)
        # every own mark at its point on the spiral, and inside its disc. The
        # spiral is recomputed by the placement's own formula, so a change to
        # that formula would agree with itself; the disc is the invariant the
        # formula does not share, and it is what caught the first
        # falsification that doubled every ring. A heading several documents
        # carry is placed between them and is counted, not held.
        shown28 = 0
        for m in re.finditer(r'<section class="areg" data-s="([^"]+)".*?</section>', atext, re.S):
            slug = m.group(1); e = rule28.get(slug)
            if not e:
                continue
            lis = list(re.finditer(r'<li data-p="([^"]+)"([^>]*)>', m.group(0)))
            own = [mm for mm in lis if ' data-o="' not in mm.group(2)]
            T["position"]["shared"] += len(lis) - len(own)
            for i28, mm in enumerate(own):
                T["position"]["marks"] += 1
                pt = tuple(float(v) for v in mm.group(1).split(","))
                want = atlas_mod.mark_at(e, i28, len(own))
                if max(abs(a - b) for a, b in zip(pt, want)) > 2e-3:
                    T["position"]["off"] += 1
                    if shown28 < 3:
                        shown28 += 1
                        problems.append(_p("28", "atlas.html: section %d of %d of %s sits at %s; its spiral puts it at %s"
                                           % (i28 + 1, len(own), slug, ",".join("%.3f" % v for v in pt), ",".join("%.3f" % v for v in want))))
                if _ang28(pt, want_c[slug]) > e["r"] + 0.01:
                    T["position"]["outside"] += 1
                    if shown28 < 3:
                        shown28 += 1
                        problems.append(_p("28", "atlas.html: a mark of %s lies %.2f rad from its centre, outside its disc of %.2f"
                                           % (slug, _ang28(pt, want_c[slug]), e["r"])))
    if regs and os.path.exists(ipath):
        m = re.search(r'<script type="application/json" id="atlasmini-docs">(.*?)</script>', itext, re.S)
        if m:
            try:
                docs = json.loads(m.group(1).replace("<\\/", "</"))["docs"]
                url_slug = {p["url"]: p["slug"] for p in P}
                def _slug28(d):
                    return "author" if d.get("o") == "author" else url_slug.get(d["u"])
                got = {_slug28(d): tuple(d["p"]) for d in docs if _slug28(d)}
                radii = {_slug28(d): float(d.get("r", 0)) for d in docs if _slug28(d)}
                _hold_positions("index.html", got, radii)
            except (ValueError, KeyError) as e:
                problems.append(_p("28", "index.html: the sphere's document payload is unreadable (%s)" % e))
        mz = re.search(r'id="atlasmini"[^>]*data-zones="([^"]*)"', itext)
        want_z = ",".join("%.3f" % zones28[z][1] for z in ("independent", "course") if z in zones28)
        if mz and mz.group(1) != want_z:
            problems.append(_p("28", "index.html: the sphere draws its zone parallels at %s; the shares put them at %s" % (mz.group(1), want_z)))

    # 11b. the converted pieces' owned blocks changed nothing outside themselves
    for p in P:
        if os.path.exists(os.path.join(OUT, p["url"])) and \
           "<!--__docend" in open(os.path.join(OUT, p["url"]), encoding="utf-8", errors="ignore").read():
            look("11b", p["url"])
    for line in TAIL_PROBLEMS:
        problems.append(_p("11b", "converted piece: " + line))
    for line in TITLE_PROBLEMS:
        problems.append(_p("11b", "piece title: " + line))

    # 12. the statement's subtotals add to the corpus line. Three origins, one
    # total, and the arithmetic is the reader's to check on the page, so the
    # build checks it first.
    st = surface_totals()
    T["origins"] = {"keys": 4}
    look("12", "site")
    for key, tot in (("n", len(P)), ("words", TOTAL_WORDS),
                     ("figures", TOTAL_FIGS), ("tables", TOTAL_TBLS)):
        got = sum(st[k][key] for k in st)
        if got != tot:
            problems.append(_p("12", "origin totals: %s add to %s, the corpus line says %s"
                            % (key, got, tot)))

    # 14. a superlative in the owner's fields is held to the data. "The largest
    # essay" and "X is the largest piece on the site" are claims a build can
    # test, so it does: the piece carrying "largest essay" must be the essay
    # with the most words, and a piece named as the largest on the site must
    # have the most words of all. A field that stops being true fails the
    # build rather than staying published.
    essays = [x for x in P if x["k"] == "Essay"]
    top_essay = max(essays, key=lambda x: x["words"]) if essays else None
    top_piece = max(P, key=lambda x: x["words"])
    T["superlatives"] = {"fields": 3 * len(P)}
    for x in P:
        look("14", x["url"])
        text = " ".join(str(x.get(k) or "") for k in ("s", "blurb", "demo"))
        if re.search(r"\blargest essay\b", text, re.I) and top_essay and x is not top_essay:
            problems.append(_p("14", "content/pieces.json: %s calls itself the largest essay; %s is, at %s words"
                            % (x["slug"], top_essay["slug"], format(top_essay["words"], ","))))
        for m in re.finditer(r"([A-Z][^.()]*?) is the largest piece on the site", text):
            named = m.group(1).strip().lower()
            # a piece may be named by its title, or by its title before the colon
            full = top_piece["t"].lower()
            if named not in (full, full.split(":")[0].strip()):
                problems.append(_p("14", "content/pieces.json: %s says %s is the largest piece; %s is, at %s words"
                                % (x["slug"], named, top_piece["t"], format(top_piece["words"], ","))))

    # 15. nothing a piece claims has moved. Every numeral, reference,
    # provenance label, chip, anchor id, URL, heading and result sentence in
    # every piece is held to the record in content/invariants.json; a strike
    # or a stale-count fix must be declared in content/ledger.json for the
    # piece, and the record is renewed only by hand (build/invariance.py).
    inv_problems, inv_summary = invariance.check(OUT, P, extra=exceptions()["transcripts"])
    for p in P:
        look("15", p["url"])
    for k in exceptions()["transcripts"]:
        look("15", k + ".html")
    problems.extend((_p("15", _x) for _x in inv_problems))
    check_site.invariance = inv_summary
    T["invariance"] = dict(inv_summary, listed=len(P), transcripts=len(exceptions()["transcripts"]))

    # 18. every self-hosted typeface carries every character its piece shows.
    # fonts/manifest.json records each subset's codepoints and the size of
    # the source's full cmap; a character the piece shows that the source
    # could render and the subset cannot would fall to the fallback face.
    # The manifest is written by the subsetting script, never by hand.
    mpath = os.path.join(OUT, "fonts", "manifest.json")
    if os.path.exists(mpath):
        try:
            man = json.load(open(mpath, encoding="utf-8"))
        except Exception:
            man = None
            problems.append(_p("18", "fonts/manifest.json: unreadable"))
        if man:
            T["fonts"] = {"files": len(man.get("files") or {})}
            by_piece = {}
            for fname, rec in (man.get("files") or {}).items():
                if not os.path.exists(os.path.join(OUT, fname)):
                    problems.append(_p("18", "fonts/manifest.json: %s is listed but missing" % fname))
                    continue
                by_piece.setdefault(rec["piece"], []).append((fname, rec))
            for p in P:
                recs = by_piece.get(p["slug"])
                if not recs:
                    continue
                look("18", p["url"])
                raw = open(os.path.join(OUT, p["url"]), encoding="utf-8", errors="ignore").read()
                if "fonts.googleapis" in raw:
                    problems.append(_p("18", "%s: still loads Google Fonts although fonts/ carries its faces" % p["url"]))
                shown = re.sub(r"<style\b[^>]*>.*?</style>", " ", raw, flags=re.S | re.I)
                shown = html.unescape(re.sub(r"<[^>]+>", " ", shown))
                cps = {ord(c) for c in set(shown) if ord(c) > 32}
                for fname, rec in recs:
                    have = set(rec.get("codepoints") or [])
                    # only characters the face could render matter: a character
                    # outside the family's own repertoire falls back under any
                    # hosting, so the manifest carries each source's cmap
                    fam_cmap = set(((man.get("families") or {}).get(rec.get("family_dir")) or {}).get("cmap") or [])
                    lacking = sorted(c for c in cps if c not in have and c in fam_cmap)
                    for c in lacking[:3]:
                        problems.append(_p("18", "font subset: U+%04X (%r) in %s is not in %s; re-subset" % (c, chr(c), p["url"], fname)))
            for fname in sorted(os.listdir(os.path.join(OUT, "fonts"))):
                if fname.endswith(".woff2") and ("fonts/" + fname) not in (man.get("files") or {}):
                    problems.append(_p("18", "fonts/%s: not in the manifest" % fname))

            # the subsets are distributed under non-reserved internal names
            # (a subset is a Modified Version under the OFL); the rename
            # script records each file's alias and sha256, and a file re-cut
            # without the rename would carry the source's reserved name, so
            # every file is held to the recorded digest
            for fname, rec in (man.get("files") or {}).items():
                fp = os.path.join(OUT, fname)
                if not os.path.exists(fp):
                    continue
                if not rec.get("internal_name"):
                    problems.append(_p("18", "fonts/manifest.json: %s has no internal_name; run the rename" % fname))
                digest = hashlib.sha256(open(fp, "rb").read()).hexdigest()
                if digest != rec.get("sha256"):
                    problems.append(_p("18", "fonts/manifest.json: %s does not match its recorded sha256; run the rename" % fname))
            inter = man.get("inter") or {}
            if inter.get("file"):
                ip = os.path.join(OUT, inter["file"])
                if not os.path.exists(ip) or hashlib.sha256(open(ip, "rb").read()).hexdigest() != inter.get("sha256"):
                    problems.append(_p("18", "%s: does not match the sha256 in fonts/manifest.json; run the rename" % inter["file"]))

    # 17. every listed piece states what it was built from, in the owner's
    # voice: the field is present, never carries an em dash, and never
    # restates the label the template already prints. The field is the
    # complement of "Built from", which is how admin.html asks for it ("one
    # plain line in your own words"), so a value opening with those two
    # words renders as "Built from Built from ..." on the page. Forty-two
    # of them did.
    T["built_from"] = {"n": len(P)}
    for p in P:
        look("17", p["url"])
        bf = (p.get("built_from") or "").strip()
        if not bf:
            problems.append(_p("17", "content/pieces.json: %s has no built_from line" % p["slug"]))
        elif "\u2014" in bf:
            problems.append(_p("17", "content/pieces.json: %s built_from carries an em dash" % p["slug"]))
        elif " ".join(bf.split()[:2]).lower().strip(",;:") == "built from":
            problems.append(_p("17", "content/pieces.json: %s built_from restates the label; "
                            "the field is the complement of \"Built from\"" % p["slug"]))

    # 16. the ledger's class for every piece is what the files show. The
    # colophon prints the ledger's summary, so a stale ledger would print a
    # count the tree does not support; build/ledger.py rewrites it.
    if LEDGER:
        live = invariance.classes(OUT, P)
        T["ledger"] = {"n": len(live)}
        for slug, cls in live.items():
            look("16", slug + ".html")
            said = ((LEDGER.get("pieces") or {}).get(slug) or {}).get("class")
            if said != cls:
                problems.append(_p("16", "content/ledger.json: %s is %s, the files say %s; run build/ledger.py"
                                % (slug, said or "missing", cls)))
    # 19. headings on the generated pages run in order. A level skipped is a
    # section a screen reader's outline cannot place; the colophon claims the
    # order, so the build holds it.
    th = T["headings"] = {"pages": 0, "headings": 0}
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8", errors="ignore").read()
        body = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
        levels = [int(x) for x in re.findall(r"<h([1-6])[\s>]", body)]
        th["pages"] += 1
        look("19", f)
        th["headings"] += len(levels)
        last = 0
        for lv in levels:
            if lv > last + 1 and last:
                problems.append(_p("19", f"{f}: a heading skips from h{last} to h{lv}"))
                break
            last = lv

    # 20. every generated page opens with a skip link to its main content
    ts = T["skip"] = {"pages": 0}
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8", errors="ignore").read()
        ts["pages"] += 1
        look("20", f)
        if not re.search(r'<a class="skip" href="#main"', text) or 'id="main"' not in text:
            problems.append(_p("20", f"{f}: has no skip link to #main"))

    # 21. every figure on the generated pages carries an accessible name: a
    # top-level svg on a real artboard has role="img" with a label, or a
    # <title> a reader's assistive technology can read, or is marked
    # decorative outright.
    tf = T["fignames"] = {"pages": 0, "figures": 0}
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8", errors="ignore").read()
        tf["pages"] += 1
        look("21", f)
        depth = 0
        for m in re.finditer(r"<(/?)svg\b([^>]*)>", text):
            if m.group(1):
                depth -= 1
                continue
            depth += 1
            if depth != 1:
                continue
            attrs = m.group(2)
            vb = re.search(r'viewBox="([^"]+)"', attrs)
            area = 0
            if vb:
                q = [float(x) for x in re.split(r"[\s,]+", vb.group(1).strip()) if x]
                area = (q[2] * q[3]) if len(q) == 4 else 0
            if area < 6000:
                continue
            tf["figures"] += 1
            inner = text[m.end():m.end() + 600]
            named = (re.search(r'aria-label="[^"]+"|aria-labelledby="[^"]+"', attrs)
                     or re.search(r'aria-hidden="true"', attrs)
                     or re.search(r"<title[\s>]", inner))
            if not named:
                problems.append(_p("21", f"{f}: a figure carries no accessible name"))

    # 22. nothing on any page is loaded from another origin: no script,
    # stylesheet, image, frame, font or media with a src or href on another
    # host, except the Google Fonts typefaces the exceptions name in the
    # pieces that still load them; and no page or script touches the
    # cookie API. Check 2 holds hostnames; this holds what is fetched.
    te = T["external"] = {"pages": 0, "refs": 0, "allowed": 0, "cookie": 0}
    allowed_pages = {p["url"] for p in exceptions()["fonts"]}
    def styled22(css):
        return (re.findall(r"url\((?:'|\")?((?:https?:)?//[^)'\"]+)", css)
                + re.findall(r"@import\s+['\"]((?:https?:)?//[^'\"]+)", css))

    def hold22(f, asks):
        for u in asks:
            te["refs"] += 1
            host = re.sub(r"^(?:https?:)?//", "", u).split("/")[0]
            if host == HOST or f in allowed_pages and host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                te["allowed"] += 1
            else:
                problems.append(_p("22", f"{f}: loads {u} from another origin"))

    for f in html_files:
        text = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        te["pages"] += 1
        look("22", f)
        te["cookie"] += len(re.findall(r"document\.cookie", text))
        asks = re.findall(r'<(?:script|link|img|iframe|source|video|audio|embed|object)\b[^>]*\b(?:src|href)="((?:https?:)?//[^"]+)"', text)
        # a srcset names several files, each before its width or density
        for value in re.findall(r'<(?:img|source|link)\b[^>]*\b(?:srcset|imagesrcset)="([^"]+)"', text):
            asks += [u for word in value.split() if not word.startswith("data:")
                     for u in word.split(",") if re.match(r"(?:https?:)?//", u)]
        asks += styled22(text)
        hold22(f, asks)
    for f in sorted(x for x in files if x.endswith(".css")):
        look("22", f)
        hold22(f, styled22(open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()))
    for jsname in ("site.js", "atlas.js"):
        jp = os.path.join(OUT, jsname)
        if os.path.exists(jp):
            te["cookie"] += len(re.findall(r"document\.cookie", open(jp, encoding="utf-8").read()))
    if te["cookie"]:
        problems.append(_p("22", "the cookie API is used %d time(s); the colophon says no cookies" % te["cookie"]))

    # 24. the deploy gate: the site is deployed by the workflow only after the
    # build, its checks, the tests of controls, the browser audit and the
    # idempotence proof have passed. The workflow file is held to that shape:
    # a build job that runs those steps in that order, none allowed to fail
    # quietly, and a deploy job that needs the build job and deploys with
    # actions/deploy-pages. A workflow without the gate fails the build, so
    # the claim cannot outlive the file that makes it true.
    wf = os.path.join(ROOT, ".github", "workflows", "build.yml")
    look("24", "site")
    T["workflow"] = {"idempotence": False, "gate": False, "steps": 0, "missing": []}
    if not os.path.exists(wf):
        problems.append(_p("24", ".github/workflows/build.yml: missing; nothing gates the deploy"))
    else:
        wtext = open(wf, encoding="utf-8").read()
        wants = [("build_site.py", "python3 build/build_site.py"),
                 ("negatives.py", "python3 build/negatives.py"),
                 ("audit.js", "node build/audit.js"),
                 ("audit.js --falsify", "node build/audit.js --falsify"),
                 ("record-run", "claims.py --record-run"),
                 ("idempotence", 'grep -q "rewrote: nothing"'),
                 ("upload", "actions/upload-pages-artifact"),
                 ("deploy", "actions/deploy-pages")]
        pos, missing = -1, []
        for name, needle in wants:
            i = wtext.find(needle, pos + 1)
            if i == -1:
                missing.append(name)
            else:
                pos = i
        T["workflow"]["steps"] = len(wants) - len(missing)
        T["workflow"]["missing"] = missing
        T["workflow"]["idempotence"] = "idempotence" not in missing
        gated = bool(re.search(r"^\s*needs:\s*(\[\s*build\s*\]|build)\s*$", wtext, re.M)) and "branches: [main]" in wtext
        quiet = "continue-on-error: true" in wtext
        T["workflow"]["gate"] = gated and not missing and not quiet
        if missing:
            problems.append(_p("24", ".github/workflows/build.yml: the gate lacks, in order, %s" % ", ".join(missing)))
        if not gated:
            problems.append(_p("24", ".github/workflows/build.yml: no deploy job needs the build job"))
        if quiet:
            problems.append(_p("24", ".github/workflows/build.yml: a step may fail quietly (continue-on-error)"))

    # 23. no em dash in the prose of any page, except the records declared in
    # content/declared.json (transcripts and run reports kept as written). A
    # dash standing alone as a cell or a chip is a symbol, not prose, and
    # inline script literals that write prose are checked separately.
    # A declared record that no longer carries a prose dash is stale.
    td = T["emdash"] = {"pages": 0, "prose": 0, "alone": 0, "code": 0, "records": 0, "in_records": 0,
                        "generated_pages": 0}
    records = set(DECLARED.get("records") or [])
    for f in html_files:
        if f == "admin.html":
            continue
        text = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        pr, al, co = emdash.prose_dashes(text)
        if f in records:
            td["records"] += 1
            td["in_records"] += pr
            if not pr:
                problems.append(_p("23", f"{f}: is declared a record exempt from the em dash rule but carries none; content/declared.json is stale"))
            continue
        look("23", f)
        td["pages"] += 1
        if f in SHELL_PAGES:
            td["generated_pages"] += 1
        td["alone"] += al
        td["code"] += co
        script_hits = emdash.script_dashes(text)
        if script_hits:
            problems.append(_p("23", f"{f}: em dash in {len(script_hits)} script text segment(s)"))
        label_hits = emdash.label_dashes(text)
        if label_hits:
            problems.append(_p("23", f"{f}: em dash in {label_hits} label(s) or tip(s)"))
        css_hits = emdash.css_dashes("\n".join(re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.S | re.I)))
        if css_hits:
            problems.append(_p("23", f"{f}: a style sheet prints an em dash in {len(css_hits)} string(s)"))
        if pr:
            td["prose"] += pr
            problems.append(_p("23", f"{f}: carries {pr} em dash(es) in its prose"))
    for f in sorted(x for x in files if x.endswith(".css")):
        css_hits = emdash.css_dashes(open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read())
        if css_hits:
            problems.append(_p("23", f"{f}: a style sheet prints an em dash in {len(css_hits)} string(s)"))
    for f in records:
        if f not in html_files:
            problems.append(_p("23", f"content/declared.json: {f} is declared a record but is not a page here"))

    # 25. the build's own words are spelled the Canadian way. The generated
    # pages are scanned with the text the build quotes removed (the owner's
    # fields, the lifted captions, the Atlas index of the pieces' headings,
    # the last pass's notes, and the two run-transcript names), and held
    # against a list of American spellings, whole words, any case.
    quoted_text = []
    for p in P:
        for k in ("t", "s", "blurb", "demo", "built_from"):
            v = p.get(k)
            if v:
                quoted_text.append(str(v))
        for tg in p.get("tags") or []:
            quoted_text.append(str(tg))
    for text_c, _href in CAPTIONS:
        quoted_text.append(text_c)
    ts25 = T["spelling"] = {"pages": 0, "words": 0, "hits": 0, "list": len(US_SPELLINGS)}
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        look("25", f)
        raw = open(path, encoding="utf-8", errors="ignore").read()
        raw = re.sub(r'<section class="areg".*?</section>', " ", raw, flags=re.S)
        raw = re.sub(r'<section[^>]*id="limits".*?</section>', " ", raw, flags=re.S)
        raw = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        for q in quoted_text:
            if q:
                text = text.replace(html.unescape(q), " ")
        ts25["pages"] += 1
        words25 = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
        ts25["words"] += len(words25)
        found = sorted({w for w in words25 if w.lower() in US_SPELLINGS})
        if found:
            ts25["hits"] += len(found)
            problems.append(_p("25", f"{f}: spells {', '.join(found[:5])} the American way"))
    # and every page, pieces too, holds no word a Canadian spells another way,
    # British or American, outside the words declared as quoted: a quotation,
    # an official name or a title keeps the spelling it was published with
    quoted25 = _read_json("content/declared.json").get("quoted_spelling", {})
    ts25["every"] = ts25["every_words"] = ts25["quoted"] = 0
    for f in html_files:
        if f in records or f == "admin.html":
            continue
        raw = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        kept = quoted25.get(f, {}).get("words", {})
        seen = collections.Counter(w for _i, w, _v, _where in spelling.foreign(raw))
        ts25["every"] += 1; ts25["every_words"] += len(spelling.reads(raw)); ts25["quoted"] += sum(kept.values())
        for w in sorted(set(seen) | set(kept)):
            if seen.get(w, 0) != kept.get(w, 0):
                ts25["hits"] += 1
                problems.append(_p("25", f"{f}: {w} stands {seen.get(w, 0)} time(s) and {kept.get(w, 0)} are declared as quoted; the Canadian spelling is {spelling.canadian(w)}"))

    # 26. every counted number on the generated pages names a definition the
    # colophon prints, and carries the value the record holds for it: a
    # number with data-of must equal that piece's metric, and a total must be
    # one of the aggregates the build computes over the pieces for that
    # definition (the corpus, an origin, a course, a kind, or the transcripts).
    def _aggregates():
        agg = {k: set() for k in ("pieces", "words", "figures", "tables", "checkpoints", "mins")}
        groups = [P] + [[p for p in P if p["surface"] == sf] for sf in ("independent", "course", "personal")]
        groups += [[p for p in P if p["c"] == c] for c in COURSES]
        groups += [[p for p in P if p["k"] == kd] for kd in ("Essay", "Reference", "Tool")]
        groups += [[p for p in P if p["surface"] == sf and p["k"] == kd] for sf in ("independent", "course", "personal") for kd in ("Essay", "Reference", "Tool")]
        groups += [[p for p in P if p["slug"] in ("crucible-run-0", "crucible-run-b", "crucible-run-c")]]
        groups += [[p for p in P if not p["is_doc"]]]
        for g in groups:
            agg["pieces"].add(len(g)); agg["words"].add(sum(p["words"] for p in g))
            agg["figures"].add(sum(p["figures"] for p in g)); agg["tables"].add(sum(p["tables"] for p in g))
        agg["checkpoints"].add(CHECKPOINTS)
        agg["words"].add(TRANSCRIPT_WORDS); agg["words"].add(TOTAL_WORDS + TRANSCRIPT_WORDS)
        agg["pieces"].add(len(P) + len(exceptions()["transcripts"]))
        return agg
    agg26 = _aggregates()
    by_slug26 = {p["slug"]: p for p in P}
    t26 = T["defined"] = {"numbers": 0, "pages": 0, "undefined": 0, "disagree": 0}
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        look("26", f)
        t26["pages"] += 1
        raw = open(path, encoding="utf-8", errors="ignore").read()
        for m in re.finditer(r'<data class="m" value="([^"]*)" data-m="([^"]*)"(?: data-of="([^"]*)")?>', raw):
            t26["numbers"] += 1
            val, kind, of = m.group(1), m.group(2), m.group(3)
            if kind not in DEF_BY_ID:
                t26["undefined"] += 1
                problems.append(_p("26", f"{f}: a counted number names the definition {kind!r}, which the colophon does not print"))
                continue
            try:
                v = float(val)
            except ValueError:
                t26["disagree"] += 1
                problems.append(_p("26", f"{f}: a counted number carries the value {val!r}, which is not a number"))
                continue
            if of:
                pc = by_slug26.get(of)
                want = None if not pc else {"words": pc["words"], "figures": pc["figures"], "tables": pc["tables"],
                                            "mins": pc.get("mins"), "pieces": 1}.get(kind)
                if want is None or float(want) != v:
                    t26["disagree"] += 1
                    problems.append(_p("26", f"{f}: {kind} for {of} prints {val}; the record holds {want}"))
            elif v not in {float(x) for x in agg26.get(kind, set())}:
                t26["disagree"] += 1
                problems.append(_p("26", f"{f}: {kind} prints {val}, which is no aggregate the build computes for that definition"))

    # 32. the author is an entry in the register, by the rule, and Alex's card is
    # the build's own arithmetic. One region of origin author with one mark,
    # linking to the heading on the about page that names Alex; the card on
    # the Atlas and in the home sphere's payload equal to a second computation
    # of the standing, the co-op window and the featured subtotal, made here
    # without the writer's function, so a writer that drifts is caught.
    look("32", "atlas.html"); look("32", "index.html"); look("32", "about.html")
    T["author"] = {"marks": 0, "total": len(ATLAS.get("points") or []), "zone": "", "share": 0.0, "link": "", "cards": 0, "off": 0, "card": ""}
    aregs32 = [r for r in regs if r["surface"] == "author"]
    apts32 = [q for q in (ATLAS.get("points") or []) if q["s"] == "author"]
    T["author"]["marks"] = len(apts32)
    if len(aregs32) != 1 or len(apts32) != 1:
        problems.append(_p("32", "atlas.html: the author is not one entry of the register (%d regions, %d marks)" % (len(aregs32), len(apts32))))
    else:
        q32 = apts32[0]
        T["author"]["link"] = q32["u"]
        if q32["u"] != "about.html#author":
            problems.append(_p("32", "atlas.html: the author's anchor links to %s, not to the heading that names Alex" % q32["u"]))
        about32 = os.path.join(OUT, "about.html")
        if not (os.path.exists(about32) and 'id="author"' in open(about32, encoding="utf-8", errors="ignore").read()):
            problems.append(_p("32", "about.html: carries no heading with the id the author's anchor links to"))
        e32 = rule28.get("author") or {}
        T["author"]["zone"] = e32.get("zone", "")
        T["author"]["share"] = e32.get("share", 0.0)
        if e32.get("zone") != "author":
            problems.append(_p("32", "atlas.html: the author's mark is not in a zone of its own"))
        # the card, a second time, without author_card()
        f32 = [p for p in P if p.get("featured")]
        bits32 = [(STANDING + ", " if STANDING else "") + "Accounting and Financial Management, Analytics stream"]
        if COOP_TERM:
            bits32.append("co-op term " + COOP_TERM)
        bits32.append("%d featured pieces: %s words, %d figures, %d tables" % (len(f32), format(sum(p["words"] for p in f32), ","),
                                                                              sum(p["figures"] for p in f32), sum(p["tables"] for p in f32)))
        want32 = " \u00b7 ".join(bits32)
        T["author"]["card"] = want32
        def _norm32(s32):
            return re.sub(r"\s+", " ", html.unescape(s32 or "")).strip()
        m = re.search(r'id="author-card">([^<]*)<', atext)
        if m:
            T["author"]["cards"] += 1
            if _norm32(m.group(1)) != want32:
                T["author"]["off"] += 1
                problems.append(_p("32", "atlas.html: the author's card reads %r; the build's own arithmetic says %r" % (_norm32(m.group(1)), want32)))
        else:
            problems.append(_p("32", "atlas.html: carries no card for the author"))
        m = re.search(r'<script type="application/json" id="atlasmini-docs">(.*?)</script>', itext, re.S)
        card32 = None
        if m:
            try:
                for d32 in json.loads(m.group(1).replace("<\\/", "</"))["docs"]:
                    if d32.get("o") == "author":
                        card32 = d32.get("card")
            except (ValueError, KeyError):
                card32 = None
        if card32 is None:
            problems.append(_p("32", "index.html: the sphere's payload carries no card for the author"))
        else:
            T["author"]["cards"] += 1
            if _norm32(card32) != want32:
                T["author"]["off"] += 1
                problems.append(_p("32", "index.html: the author's card reads %r; the build's own arithmetic says %r" % (_norm32(card32), want32)))

        # The term stays absolute. Only the measurement date follows the build.
        atx32 = os.path.join(OUT, "about.html")
        if os.path.exists(atx32):
            nraw32 = open(atx32, encoding="utf-8", errors="ignore").read()
            facts32 = dict(re.findall(r"<dt>(.*?)</dt><dd[^>]*>(.*?)</dd>", nraw32, re.S))
            T["author"]["cards"] += 1
            if _norm32(facts32.get("Seeking", "")) != COOP_TERM:
                T["author"]["off"] += 1
                problems.append(_p("32", "about.html: the facts must give the recorded co-op term alone"))
            if TODAY.strftime("%B %Y") not in facts32.get("Standing", ""):
                T["author"]["off"] += 1
                problems.append(_p("32", "about.html: the standing does not carry this build's month, %s"
                                         % TODAY.strftime("%B %Y")))

    # 27. every visual channel the two sphere scripts declare is named in the
    # Atlas key, and every key entry is a channel one of them draws; the home
    # sphere's key is the Atlas key, one link from its caption.
    declared = {}
    for jsname in ("site.js", "atlas.js"):
        jp = os.path.join(OUT, jsname)
        if os.path.exists(jp):
            mm = re.search(r"CHANNELS\s*=\s*\[([^\]]*)\]", open(jp, encoding="utf-8").read())
            declared[jsname] = set(re.findall(r'"([a-z]+)"', mm.group(1))) if mm else set()
    key_items = set()
    if os.path.exists(apath):
        key_items = set(re.findall(r'<li[^>]*><i class="ak ak-([a-z]+)"', atext))
    t27 = T["channels"] = {"scripts": len(declared), "declared": len(set().union(*declared.values()) if declared else set()),
                           "key": len(key_items), "unnamed": 0, "stray": 0}
    look("27", "atlas.html"); look("27", "index.html")
    for jsname, chs in declared.items():
        if not chs:
            problems.append(_p("27", f"{jsname}: declares no channels; the sphere cannot be held to its key"))
        for ch in sorted(chs - key_items):
            t27["unnamed"] += 1
            problems.append(_p("27", f"{'index.html' if jsname == 'site.js' else 'atlas.html'}: {jsname} draws the channel {ch!r}, which the Atlas key does not name"))
    drawn27 = set().union(*declared.values()) if declared else set()
    for ch in sorted(key_items - drawn27):
        t27["stray"] += 1
        problems.append(_p("27", f"atlas.html: the key names {ch!r}, which neither sphere draws"))

    # 30. on the lifted figures, no meaning is carried by colour alone: every
    # colour variable a figure's marks use is declared with a meaning in
    # words, the declaration names no colour the marks do not use, and the
    # rendered key under the figure names each one.
    t30 = T["colour"] = {"figures": 0, "pages": 0, "colours": 0, "unnamed": 0, "stray": 0}
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8", errors="ignore").read()
        fids = re.findall(r'<figure class="spec(?: wide)?" id="(fs-[a-z0-9]+)"[^>]*>', text)
        if not fids:
            continue
        look("30", f)
        t30["pages"] += 1
        for fid in fids:
            if fid not in STRIP:
                continue
            t30["figures"] += 1
            used = figure_colour_vars(fid)
            means = STRIP[fid].get("meanings") or {}
            block = re.search(r'<figure class="spec(?: wide)?" id="%s"[^>]*>.*?</figure>' % fid, text, re.S)
            shown = set(re.findall(r'<span class="fk-item" data-var="([^"]+)">', block.group(0))) if block else set()
            t30["colours"] += len(used)
            for v in sorted(used - set(means)):
                t30["unnamed"] += 1
                problems.append(_p("30", f"{f}: {fid} draws with {v}, which carries no declared meaning"))
            for v in sorted(set(means) - used):
                t30["stray"] += 1
                problems.append(_p("30", f"{f}: {fid} declares a meaning for {v}, which its marks do not use"))
            for v in sorted(used - shown):
                t30["unnamed"] += 1
                problems.append(_p("30", f"{f}: {fid}'s key does not name {v}"))

    # 31. every number a figure on the generated pages draws is restated in
    # the page's text outside the drawing: the numerals in the figure's
    # visible text, each found in the page with its figures removed.
    t31 = T["restated"] = {"figures": 0, "pages": 0, "numerals": 0, "missing": 0}
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8", errors="ignore").read()
        svgs = []
        depth = 0; start = None
        for m in re.finditer(r"<(/?)svg\b([^>]*)>", text):
            if m.group(1):
                depth -= 1
                if depth == 0 and start is not None:
                    svgs.append(text[start:m.end()])
                continue
            if depth == 0:
                start = m.start()
            depth += 1
        big = []
        for sv in svgs:
            vb = re.search(r'viewBox="([^"]+)"', sv[:400])
            q = [float(x) for x in re.split(r"[\s,]+", vb.group(1).strip()) if x] if vb else []
            # the print on About draws no figures: its numerals are parts of
            # titles, and check 52 reads each title against its piece
            if 'class="tpr"' in sv[:80]:
                continue
            if len(q) == 4 and q[2] * q[3] >= 6000:
                big.append(sv)
        if not big:
            continue
        look("31", f)
        t31["pages"] += 1
        outside = re.sub(r"<svg\b.*?</svg>", " ", text, flags=re.S)
        outside = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", outside, flags=re.S | re.I)
        outside = html.unescape(re.sub(r"<[^>]+>", " ", outside))
        outside = re.sub(r"\s+", " ", outside)
        for sv in big:
            t31["figures"] += 1
            nums = set()
            for line in figure_numbers(sv):
                nums |= set(re.findall(r"\d[\d,]*(?:\.\d+)?", line))
            t31["numerals"] += len(nums)
            lost = sorted(x for x in nums if x not in outside)
            if lost:
                t31["missing"] += len(lost)
                problems.append(_p("31", f"{f}: a figure draws {', '.join(lost[:5])}, which the page's text does not restate"))
    # 34. the marks. Three files in content/marks are the geometry; every mark
    # a page draws is read back and recomputed here from those files, by this
    # check's own reader rather than by the module that wrote them, so an
    # emitter that invents an element or forgets to scale one is caught. Two
    # rules are held besides: a surface may only draw elements its source
    # carries, and the thinnest stroke it draws must clear one device pixel at
    # the size it is drawn (a stroke renders at its width times that size over
    # the 64 unit grid the marks are authored on), which is the whole reason a
    # reduction exists. The stylesheet may not resize a mark, or that
    # arithmetic would be about a size nothing draws.
    t34 = T["marks"] = {"files": 0, "elements": 0, "surfaces": 0, "drawn": 0,
                        "pages": 0, "mismatched": 0, "unknown": 0, "thin": 0,
                        "invariants": 0, "carried": 0, "detail": []}

    def _read_mark(path):
        """The elements of a mark file, in order, id'd by the comment above
        them: this check's own reading of the source."""
        raw = open(path, encoding="utf-8").read()
        label, seen, els = "", {}, []
        for m in re.finditer(r"<!--(.*?)-->|<(circle|path)\b([^>]*?)/>", raw, re.S):
            if m.group(1) is not None:
                label = re.sub(r"\s+", " ", m.group(1)).strip()
                continue
            a = dict(re.findall(r'([a-zA-Z-]+)\s*=\s*"([^"]*)"', m.group(3)))
            if "d" in a:
                a["d"] = re.sub(r"\s+", " ", a["d"]).strip()
            seen[label] = seen.get(label, 0) + 1
            els.append(("%s#%d" % (label, seen[label]), m.group(2), a))
        return els

    want34, FLOOR34 = {}, {"card": 1.5}
    for key, spec in marks_mod.VARIANTS.items():
        src = os.path.join(OUT, "content", "marks", marks_mod.FILES[spec["mark"]])
        if not os.path.exists(src):
            problems.append(_p("34", "content/marks/%s: missing, so the %s mark cannot be drawn"
                                     % (marks_mod.FILES[spec["mark"]], key))); continue
        els = _read_mark(src)
        t34["surfaces"] += 1
        ids = {e[0] for e in els}
        for want in (spec["keep"] or ()):
            if want not in ids:
                t34["unknown"] += 1
                problems.append(_p("34", "the %s mark draws %s, which %s does not carry"
                                         % (key, want, marks_mod.FILES[spec["mark"]])))
        def _layer(keep, scale, label):
            """One layer of a surface: the elements it keeps, every stroke on
            them multiplied by its factor, and the check that the finest of
            them still holds an edge at the size the surface draws."""
            parts, widths = [], []
            for eid, tag, a in els:
                if keep is not None and eid not in keep:
                    continue
                a = dict(a)
                if "stroke-width" in a:
                    w = float(a["stroke-width"]) * scale
                    widths.append(w)
                    a["stroke-width"] = ("%.4f" % w).rstrip("0").rstrip(".")
                parts.append("<%s %s/>" % (tag, " ".join('%s="%s"' % (k, a[k]) for k in
                             ("cx", "cy", "r", "d", "stroke-width", "opacity", "fill", "stroke") if k in a)))
            t34["drawn"] += len(parts)
            if widths:
                thin = min(widths) * spec["px"] / 64.0
                t34["detail"].append({"key": label, "drawn": len(parts), "of": len(els),
                                      "scale": scale, "px": spec["px"], "thin": round(thin, 2)})
                # one device pixel, unless the surface states a higher floor.
                # The card's is stated here a second time on purpose: it is
                # shown at well under the size it is drawn, and a floor this
                # check only inherited could be lowered with the factor
                floor = max(float(spec.get("floor", 1.0)), FLOOR34.get(key, 1.0))
                if thin < floor:
                    t34["thin"] += 1
                    problems.append(_p("34", "the %s mark's thinnest stroke draws %.3f device pixels at %dpx, "
                                             "under the %s an edge needs there"
                                             % (label, thin, spec["px"],
                                                "one pixel" if floor == 1.0 else "%g pixels" % floor)))
            return "".join(parts)

        body34 = _layer(spec["keep"], spec["scale"], key)
        ins34 = spec.get("inspect")
        if ins34:
            # a surface may carry a second layer, which a reader reveals; it is
            # held to the same two rules, drawn from the same file
            for want in ins34["keep"]:
                if want not in ids:
                    t34["unknown"] += 1
                    problems.append(_p("34", "the %s mark's inspection layer draws %s, which %s does not carry"
                                             % (key, want, marks_mod.FILES[spec["mark"]])))
            body34 = ('<g class="mk-nom">%s</g><g class="mk-ins">%s</g>'
                      % (body34, _layer(ins34["keep"], ins34["scale"], key + " inspected")))
            t34["surfaces"] += 1
        want34[key] = body34
    for name in sorted(marks_mod.FILES.values()):
        sp = os.path.join(OUT, "content", "marks", name)
        if os.path.exists(sp):
            t34["files"] += 1
            t34["elements"] += len(_read_mark(sp))
    # every mark on every page is the geometry above, and nothing else
    for f in html_files:
        text34 = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        found = re.findall(r'<svg class="[^"]*\bmk-([a-z]+)\b[^"]*"[^>]*>(.*?)</svg>', text34, re.S)
        if not found:
            continue
        look("34", f)
        t34["pages"] += 1
        for key, drawn in found:
            if key not in want34:
                t34["mismatched"] += 1
                problems.append(_p("34", "%s: draws a mark named %s, which the build defines no geometry for" % (f, key)))
            elif drawn != want34[key]:
                t34["mismatched"] += 1
                problems.append(_p("34", "%s: the %s mark drawn is not the geometry content/marks holds" % (f, key)))
    # the card's mark is a file, not a page: build/cards.js reads it before the
    # build runs, so it is read back here against the same geometry
    cpath34 = os.path.join(OUT, marks_mod.CARD_FILE)
    if "card" in want34:
        if not os.path.exists(cpath34):
            problems.append(_p("34", "%s: missing, so the link-preview cards have no mark to draw" % marks_mod.CARD_FILE))
        else:
            t34["pages"] += 1
            craw34 = open(cpath34, encoding="utf-8", errors="ignore").read()
            cfound = re.findall(r'<svg xmlns="http://www.w3.org/2000/svg" class="[^"]*\bmk-([a-z]+)\b[^"]*"'
                                r'[^>]*\bwidth="(\d+)" height="(\d+)"[^>]*>(.*?)</svg>', craw34, re.S)
            if len(cfound) != 1 or cfound[0][0] != "card" or cfound[0][3] != want34["card"]:
                t34["mismatched"] += 1
                problems.append(_p("34", "%s: the card's mark is not the geometry content/marks holds" % marks_mod.CARD_FILE))
            elif cfound[0][1:3] != (str(marks_mod.VARIANTS["card"]["px"]),) * 2:
                t34["mismatched"] += 1
                problems.append(_p("34", "%s: the card's mark is drawn at %sx%s, not the %dpx its stroke rule was computed for"
                                         % (marks_mod.CARD_FILE, cfound[0][1], cfound[0][2], marks_mod.VARIANTS["card"]["px"])))
    # the stylesheet may not resize a mark out from under that arithmetic
    css34 = open(os.path.join(OUT, "site.css"), encoding="utf-8", errors="ignore").read()
    for m in re.finditer(r"\.mk(-[a-z]+)?\s*\{([^}]*)\}", css34):
        key34, decl = (m.group(1) or "")[1:], m.group(2)
        for prop, val in re.findall(r"\b(width|height)\s*:\s*([^;}]+)", decl):
            want = marks_mod.VARIANTS.get(key34, {}).get("px")
            if want is None or val.strip() != "%dpx" % want:
                problems.append(_p("34", "site.css: a rule on the marks sets %s to %s; a mark may only be pinned to "
                                         "the size its stroke rule was computed for" % (prop, val.strip())))
    aud34 = marks_mod.audit(os.path.join(OUT, "content", "marks"))
    t34["invariants"], t34["carried"] = aud34["n"], aud34["carried"]
    t34["grid"] = marks_mod.grid(os.path.join(OUT, "content", "marks"))


    # 35. the glyphs, the seal and the figure on every statement row. Three
    # further families of drawn geometry, each recomputed here from the files
    # and the measurements rather than from the modules that emitted them.
    # The rules are the ones check 34 holds the brand marks to, plus one more
    # for the figures: a figure has to be the geometry its own document's four
    # measured values produce, so a row cannot carry a picture of some other
    # document, or a picture of nothing.
    t35 = T["instruments"] = {"glyphs": 0, "glyph_elements": 0, "drawn": 0, "seal": 0,
                              "figures": 0, "of": 0, "mismatched": 0, "thin": 0,
                              "pages": 0, "callouts": 0, "detail": []}
    MD = os.path.join(OUT, "content", "marks")

    def _els35(path, tags):
        """This check's own reader: every drawn element of one file, in order,
        with its attributes, keyed by tag."""
        if not os.path.exists(path):
            return None
        raw = open(path, encoding="utf-8").read()
        seen, out = {}, []
        for m in re.finditer(r"<(%s)\b([^>]*?)/>" % "|".join(tags), raw, re.S):
            a = dict(re.findall(r'([a-zA-Z-]+)\s*=\s*"([^"]*)"', m.group(2)))
            if "d" in a:
                a["d"] = re.sub(r"\s+", " ", a["d"]).strip()
            seen[m.group(1)] = seen.get(m.group(1), 0) + 1
            out.append((m.group(1), a))
        return out

    ORDER35 = ("cx", "cy", "r", "x", "y", "width", "height", "d", "stroke-width", "fill", "stroke")
    want35 = {}
    for gk, (gfile, glabel, _means) in marks_mod.GLYPHS.items():
        gp = os.path.join(MD, marks_mod.GLYPH_DIR, gfile)
        els = _els35(gp, ("circle", "path", "rect"))
        if els is None:
            problems.append(_p("35", "content/marks/%s/%s: missing, so the %s glyph cannot be drawn"
                                     % (marks_mod.GLYPH_DIR, gfile, gk))); continue
        raw = open(gp, encoding="utf-8").read()
        vb = re.search(r'viewBox="0 0 (\d+) (\d+)"', raw)
        sw = re.search(r'stroke-width="([\d.]+)"', raw)
        if not vb or int(vb.group(1)) != marks_mod.glyph_grid(gk, MD):
            problems.append(_p("35", "content/marks/%s: does not declare the grid the build draws it on" % gfile))
            continue
        t35["glyphs"] += 1
        t35["glyph_elements"] += len(els)
        want35["gl-" + gk] = "".join(
            "<%s %s/>" % (tag, " ".join('%s="%s"' % (k, a[k]) for k in ORDER35 if k in a))
            for tag, a in els)
        for size, px in marks_mod.GLYPH_SIZES.items():
            thin = float(sw.group(1)) * px / int(vb.group(1))
            t35["detail"].append({"key": "%s at %s" % (gk, size), "px": px, "thin": round(thin, 2)})
            if thin < 1.0:
                t35["thin"] += 1
                problems.append(_p("35", "the %s glyph draws %.3f device pixels at %dpx, under the one "
                                         "pixel an edge needs" % (gk, thin, px)))

    # the seal: the file, with exactly three changes and no others
    sealp = os.path.join(MD, marks_mod.SEAL_FILE)
    if not os.path.exists(sealp):
        problems.append(_p("35", "content/marks/%s: missing, so the seal cannot be drawn" % marks_mod.SEAL_FILE))
    else:
        raw = open(sealp, encoding="utf-8").read()
        inner = raw[raw.index(">", raw.index("<svg")) + 1: raw.rindex("</svg>")]
        inner = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
        dropped = len(re.findall(r'<[a-z]+\b[^>]*stroke-width="%s"[^>]*/>' % re.escape(str(marks_mod.SEAL_DROP)), inner))
        inner = re.sub(r'<[a-z]+\b[^>]*stroke-width="%s"[^>]*/>' % re.escape(str(marks_mod.SEAL_DROP)), "", inner)
        widths = [float(w) * marks_mod.SEAL_SCALE for w in re.findall(r'stroke-width="([\d.]+)"', inner)]
        inner = re.sub(r'stroke-width="([\d.]+)"',
                       lambda m: 'stroke-width="%s"' % ("%.4f" % (float(m.group(1)) * marks_mod.SEAL_SCALE)
                                                        ).rstrip("0").rstrip("."), inner)
        inner = inner.replace("seal-arc-seal", marks_mod.SEAL_ARC_ID)
        want35["sl-seal"] = re.sub(r">\s+<", "><", re.sub(r"\s+", " ", inner)).strip()
        t35["seal"] = 1
        if dropped != 1:
            problems.append(_p("35", "the seal drops %d element(s) at stroke %s; the rule drops exactly the one "
                                     "its finest stroke cannot hold" % (dropped, marks_mod.SEAL_DROP)))
        grid35 = int(re.search(r'viewBox="0 0 (\d+)', raw).group(1))
        thin = min(widths) * marks_mod.SEAL_PX / grid35 if widths else 0
        t35["detail"].append({"key": "seal", "px": marks_mod.SEAL_PX, "thin": round(thin, 2)})
        if thin < 1.0:
            t35["thin"] += 1
            problems.append(_p("35", "the seal's thinnest stroke draws %.3f device pixels at %dpx, under the "
                                     "one pixel an edge needs" % (thin, marks_mod.SEAL_PX)))

    # the fifteen dimensions, walked a second time. The ledger states a reading
    # off a vertex or an arc boundary; this walks the same two files with its
    # own reader and its own path walker, and the two have to agree.
    def _walk35(d):
        """The points a path passes through. A cubic names two control points
        before its endpoint, and a control point is not a place on a drawing."""
        toks = re.findall(r"[MmLlHhVvCcZz]|-?\d+(?:\.\d+)?", d)
        pts, i, x, y, cmd = [], 0, 0.0, 0.0, None
        while i < len(toks):
            t = toks[i]
            if re.match(r"[A-Za-z]", t):
                cmd = t; i += 1
                if cmd in "Zz":
                    continue
            if cmd in "MmLl":
                nx, ny = float(toks[i]), float(toks[i + 1])
                x, y = (nx, ny) if cmd in "ML" else (x + nx, y + ny); i += 2
            elif cmd in "HhVv":
                v = float(toks[i]); i += 1
                if cmd == "H": x = v
                elif cmd == "h": x += v
                elif cmd == "V": y = v
                else: y += v
            elif cmd in "Cc":
                vs = [float(toks[i + k]) for k in range(6)]
                x, y = (vs[4], vs[5]) if cmd == "C" else (x + vs[4], y + vs[5]); i += 6
            else:
                i += 1; continue
            pts.append((x, y))
        return pts

    dims35 = {}
    for mk35, fn35 in (("monogram", "01_vernier_monogram_AR.svg"), ("datum", "03_polar_datum.svg")):
        els35 = _els35(os.path.join(MD, fn35), ("circle", "path"))
        if els35 is None:
            problems.append(_p("35", "content/marks/%s: missing, so the callout ledger answers to nothing" % fn35))
            continue
        paths = [a for tag, a in els35 if tag == "path"]
        circs = [a for tag, a in els35 if tag == "circle"]
        if mk35 == "monogram":
            datum = _walk35(paths[0]["d"])
            A = _walk35(paths[1]["d"]); bar = _walk35(paths[2]["d"])
            bowl = _walk35(paths[3]["d"]); tick = _walk35(paths[6]["d"])
            feet = sorted(p for p in A if p[1] == max(q[1] for q in A))
            top35, bot35 = min(p[1] for p in bowl), max(p[1] for p in bowl)
            dims35["monogram"] = sorted([
                round(datum[1][1] - datum[0][1], 3), round(float(circs[0]["r"]), 3),
                round(min(p[1] for p in A), 3), round(feet[0][1], 3),
                round(feet[-1][0] - feet[0][0], 3), round(bar[-1][0] - bar[0][0], 3),
                round(bot35 - top35, 3), round(tick[-1][0] - tick[0][0], 3)])
        else:
            axis = _walk35(paths[0]["d"])
            rings = [float(c["r"]) for c in circs[:4]]
            pole, author = circs[4], circs[5]
            dims35["datum"] = sorted([
                round(2 * rings[0], 3), round(2 * rings[1], 3), round(2 * rings[2], 3),
                round(float(circs[0]["cy"]) - float(pole["cy"]), 3),
                round(axis[-1][1] - axis[0][1], 3),
                round(2 * float(pole["r"]), 3), round(2 * float(author["r"]), 3)])
    said35 = {}
    for c35 in marks_mod.callouts(MD):
        said35.setdefault(c35["mark"], []).append(round(float(c35["value"]), 3))
    t35["callouts"] = sum(len(v) for v in said35.values())
    for mk35 in sorted(set(dims35) | set(said35)):
        if sorted(said35.get(mk35, [])) != dims35.get(mk35, []):
            t35["mismatched"] += 1
            problems.append(_p("35", "the %s callouts read %s on a second walk of the same file; the ledger prints %s"
                                     % (mk35, dims35.get(mk35), sorted(said35.get(mk35, [])))))

    # the figure on a row: this check's own arithmetic, from the four values
    def _fp35(w, f, t, c):
        """The generator's rules, restated here. A radius from the words, a ray
        per table, a ring at 0.62 of the radius, a chord per recorded link and
        a node per figure, with the observer on the boundary and the author's
        datum at the centre."""
        W = max(1, min(200000, int(round(w)) or 1))
        F = max(0, min(80, int(round(f)))); T2 = max(0, min(80, int(round(t))))
        C = max(0, min(60, int(round(c))))
        hi = math.log10(50000)
        tt = min(1.0, max(0.0, (math.log10(W) - 3.0) / (hi - 3.0)))
        r3 = lambda n: round(n * 1000) / 1000
        R = r3(12.0 + 16.0 * tt); ring = r3(R * 0.62)
        stride = 0
        if F >= 2:
            k = max(1, int(round(F * 0.382)))
            stride = k + 1 if 2 * k == F else k
        sc = fingerprint.PLACES["row"]["scale"]
        wd = lambda x: ("%.4f" % (x * sc)).rstrip("0").rstrip(".")
        pt = lambda rr, deg: (r3(32 + rr * math.sin(math.radians(deg))),
                              r3(32 - rr * math.cos(math.radians(deg))))
        out = ['<circle cx="32" cy="32" r="%g" stroke-width="%s"/>' % (R, wd(1.0))]
        if T2:
            seg = "".join("M%g %gL%g %g" % (pt(R - 4, i * 360.0 / T2) + pt(R, i * 360.0 / T2))
                          for i in range(T2))
            out.append('<path d="%s" stroke-width="%s"/>' % (seg, wd(0.75)))
        if F:
            out.append('<circle cx="32" cy="32" r="%g" stroke-width="%s"/>' % (ring, wd(0.4)))
        if C and F >= 2:
            seg = ""
            for i in range(C):
                a = int(round(i * F / C)) % F
                b = (a + stride) % F
                seg += "M%g %gL%g %g" % (pt(ring, a * 360.0 / F) + pt(ring, b * 360.0 / F))
            out.append('<path d="%s" stroke-width="%s"/>' % (seg, wd(0.5)))
        if F:
            out.append('<g fill="currentColor" stroke="none">%s</g>' % "".join(
                '<circle cx="%g" cy="%g" r="1.1"/>' % pt(ring, i * 360.0 / F) for i in range(F)))
        out.append('<circle cx="32" cy="%g" r="1.6" fill="currentColor" stroke="none"/>' % r3(32 - R))
        out.append('<circle cx="32" cy="32" r="1" fill="currentColor" stroke="none"/>')
        return "".join(out), min(0.4, 0.5, 0.75, 1.0) * sc * fingerprint.PLACES["row"]["px"] / 64.0

    deg35 = {}
    for a35, b35 in ATLAS.get("edges") or ():
        deg35[a35] = deg35.get(a35, 0) + 1
        deg35[b35] = deg35.get(b35, 0) + 1
    by35 = {p["slug"]: p for p in P}

    # every glyph, seal and figure on every page is that geometry, and nothing else
    for f in html_files:
        text35 = open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        found = re.findall(r'<svg class="(?:gl gl-([a-z]+)|sl (sl-seal))"[^>]*>(.*?)</svg>', text35, re.S)
        figs35 = re.findall(r'<div class="sr-f" data-fp="([^"]+)">(<svg class="fp".*?</svg>)</div>', text35, re.S)
        if not found and not figs35:
            continue
        look("35", f)
        t35["pages"] += 1
        for gk, sk, drawn in found:
            key = ("gl-" + gk) if gk else sk
            t35["drawn"] += 1
            if key not in want35:
                t35["mismatched"] += 1
                problems.append(_p("35", "%s: draws an instrument named %s, which the build defines no geometry for"
                                         % (f, key)))
            elif drawn != want35[key]:
                t35["mismatched"] += 1
                problems.append(_p("35", "%s: the %s drawn is not the geometry content/marks holds" % (f, key)))
        for slug35, svg35 in figs35:
            t35["figures"] += 1
            pc = by35.get(slug35)
            if pc is None:
                t35["mismatched"] += 1
                problems.append(_p("35", "%s: carries a figure for %s, which is not a listed piece" % (f, slug35)))
                continue
            body35, thin35 = _fp35(pc["words"], pc["figures"], pc["tables"], deg35.get(slug35, 0))
            inner35 = re.sub(r"^<svg[^>]*>|</svg>$", "", svg35)
            if inner35 != body35:
                t35["mismatched"] += 1
                problems.append(_p("35", "%s: the figure on %s is not the geometry its %s words, %d figures, "
                                         "%d tables and %d recorded links produce"
                                         % (f, slug35, format(pc["words"], ","), pc["figures"], pc["tables"],
                                            deg35.get(slug35, 0))))
            if thin35 < 1.0:
                t35["thin"] += 1
                problems.append(_p("35", "a figure's thinnest stroke draws %.3f device pixels at %dpx, under the "
                                         "one pixel an edge needs" % (thin35, fingerprint.PLACES["row"]["px"])))
    t35["of"] = len(P)
    if t35["figures"] and t35["figures"] != len(P):
        problems.append(_p("35", "the whole statement carries %d figures for %d pieces"
                                 % (t35["figures"], len(P))))
    # the stylesheet may not resize an instrument either, by its own class or
    # through one of the frames the build fills with nothing else. The second
    # route is the one a selector like ".priority-fingerprint svg" takes: it
    # never names .fp and reaches every instrument on the page all the same.
    _own35 = re.compile(r"(?:^|[\s>+~])[a-z0-9_-]*\.(?:gl|sl|fp)(?:-[a-z]+)?$")
    _frame35 = re.compile(r"\.(?:%s)\b" % "|".join(re.escape(f) for f in INSTRUMENT_FRAMES))
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", " ", css34, flags=re.S)):
        sel35, decl35 = m.group(1).strip(), m.group(2)
        if sel35.startswith("@"):
            continue
        sized35 = re.findall(r"\b(width|height)\s*:\s*([^;}]+)", decl35)
        if not sized35:
            continue
        for one35 in sel35.split(","):
            one35 = one35.strip()
            parts35 = one35.replace(">", " ").replace("+", " ").replace("~", " ").split()
            reaches35 = bool(_own35.search(" " + one35)) or (
                parts35[-1:] == ["svg"] and bool(_frame35.search(one35)))
            if not reaches35:
                continue
            for prop, val in sized35:
                problems.append(_p("35", "site.css: a rule on the instruments sets %s to %s; each one is drawn at "
                                         "the size its stroke rule was computed for and is never resized"
                                         % (prop, val.strip())))

    # 36. contrast, from the tokens themselves. Every colour the site puts text
    # in has to clear 4.5:1 on every surface a page can stand it on, in both
    # themes. Two radial lights once stood behind the home page's type, and each
    # was composited here over the paper. The page is flat now, so the rule is
    # simpler and stricter: no --lamp- name may be declared or used at all.
    # The floor for a control's border is 3:1 (WCAG 2.2 SC 1.4.11), because on
    # a control the border is the only thing telling a reader it is there.
    _ran("36")
    t36 = T["contrast"] = {"tokens": 0, "pairs": 0, "themes": 0, "floor": 4.5,
                           "worst": None, "worst_at": "", "under": 0, "mirrored": 0,
                           "lamps": 0, "beacon_states": 0, "beacon_pairs": 0}
    TEXT36 = ("ink", "ink-2", "ink-3", "accent", "accent-2", "link", "cobalt", "tool", "ref")
    SURF36 = ("paper", "panel", "panel-2")
    EDGE36 = 3.0
    # Spaces preserve source offsets, including those inside rejected values.
    css36 = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group()), css34, flags=re.S)

    def _fail36(message):
        t36["under"] += 1
        problems.append(_p("36", "site.css: " + message))

    def _tok36(block):
        return dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", block))

    # Decode identifiers for inventory only. Escaped names are then rejected,
    # so CSS escapes cannot hide a declaration or a use from the closed grammar.
    esc36 = r"\\(?:[0-9a-fA-F]{1,6}[ \t\r\n\f]?|[^\r\n\f])"
    ident36 = r"(?:" + esc36 + r"|[-_a-zA-Z0-9\u0080-\uffff])+"

    def _name36(raw):
        def decode(m):
            value = m.group()[1:]
            if re.fullmatch(r"[0-9a-fA-F]{1,6}[ \t\r\n\f]?", value):
                code = int(value.strip(), 16)
                return chr(code) if 0 < code <= 0x10ffff and not 0xd800 <= code <= 0xdfff else "\ufffd"
            return value
        return re.sub(esc36, decode, raw)

    def _rgb36(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def _lum36(c):
        f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b = (f(v) for v in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def _cr36(foreground, low, high):
        light = _lum36(foreground)
        if low <= light <= high:
            return 1.0
        return min((max(light, ground) + 0.05) / (min(light, ground) + 0.05)
                   for ground in (low, high))

    mlight = re.search(r"(?m)^:root\{([^{}]*)\}", css36)
    mdark = re.search(r'(?m)^:root\[data-theme="dark"\]\{([^{}]*)\}', css36)
    mmedia = re.search(r"@media \(prefers-color-scheme: dark\)\{\s*"
                       r':root:where\(:not\(\[data-theme="light"\]\)\)\{([^{}]*)\}', css36)
    mprint = re.search(r'@media print\{\s*:root,:root\[data-theme="dark"\]\{([^{}]*)\}\s*\}', css36)
    scopes36 = {"Archival light": mlight, "Obsidian": mdark, "Obsidian (system)": mmedia, "Print": mprint}
    for m36 in re.finditer(ident36, css36):
        if _name36(m36.group()).startswith("--lamp-"):
            t36["lamps"] += 1
            _fail36("%s at line %d paints a light behind text, which this check does not measure"
                    % (_name36(m36.group()), css34.count("\n", 0, m36.start()) + 1))

    # Both dark paths are measured and also required to agree.
    if mmedia and mdark:
        a36, b36 = _tok36(mmedia.group(1)), _tok36(mdark.group(1))
        t36["mirrored"] = len(b36)
        for k36 in sorted(set(a36) | set(b36)):
            if a36.get(k36) != b36.get(k36):
                t36["under"] += 1
                problems.append(_p("36", "site.css: the two dark palettes disagree on %s, %s where the browser "
                                         "asks for dark and %s where the button sets it"
                                         % (k36, a36.get(k36, "not defined"), b36.get(k36, "not defined"))))
    # The names over the home sphere are links laid on the canvas, whose marks no
    # stylesheet declares and this check cannot composite. So every name stands
    # on an opaque ground of its own: each rule that styles one (.bcn as a class,
    # at the top level) may set its ink only from the measured text tokens and
    # its ground only from the measured surfaces, and a border, where a rule
    # draws one, only from those or the edge. Every state is measured below on
    # its own ground.
    bcn_rules36 = []
    for sel36, body36 in re.findall(r"(?m)^([^{}@\s][^{}]*)\{([^{}]*)\}", css36):
        if not re.search(r"\.bcn(?![-\w])", sel36):
            continue
        decl36 = {k.strip(): v.strip() for k, v in re.findall(r"([a-z-]+)\s*:\s*([^;]+)", body36)}
        bcn_rules36.append((sel36.strip(), decl36))
    bcn_states36 = []
    if LENSES:
        base36 = next((d for s, d in bcn_rules36 if s == ".bcn"), None)
        if base36 is None or not all(k in base36 for k in ("color", "background")):
            _fail36("the names over the home sphere declare no ink and ground of their own on .bcn")
        else:
            def _var36(value, allowed):
                m = re.fullmatch(r"var\(--([a-z0-9-]+)\)", value)
                return m.group(1) if m and m.group(1) in allowed else None

            def _border36(value):
                m = re.fullmatch(r"(?:1px\s+(?:solid|dashed)\s+)?var\(--([a-z0-9-]+)\)", value)
                return m.group(1) if m and m.group(1) in TEXT36 + ("edge",) else None
            for sel36, d36 in bcn_rules36:
                state36 = {}
                for prop36, kinds36 in (("color", TEXT36), ("background", SURF36)):
                    if prop36 in d36:
                        state36[prop36] = _var36(d36[prop36], kinds36)
                        if state36[prop36] is None:
                            _fail36("%s sets the beacon's %s to %s, which is not a %s this check measures"
                                    % (sel36, "ink" if prop36 == "color" else "ground", d36[prop36],
                                       "text token" if prop36 == "color" else "surface"))
                for prop36 in ("border", "border-color"):
                    if prop36 in d36:
                        state36["border"] = _border36(d36[prop36])
                        if state36["border"] is None:
                            _fail36("%s sets the beacon's border to %s, which is not a measured token"
                                    % (sel36, d36[prop36]))
                for prop36 in ("opacity", "filter", "mix-blend-mode", "background-color", "background-image"):
                    if prop36 in d36:
                        _fail36("%s sets %s on a beacon, which changes what this check measures" % (sel36, prop36))
                if any(v is None for v in state36.values()):
                    continue
                if sel36 == ".bcn" or state36:
                    bcn_states36.append((sel36, state36))
    for tname, match36 in scopes36.items():
        if tname != "Print" and match36:
            toks = _tok36(match36.group(1))
            t36["themes"] += 1
            missing = [k for k in TEXT36 + SURF36 + ("edge",) if k not in toks]
            if missing:
                problems.append(_p("36", "site.css: the %s palette defines no %s" % (tname, ", ".join(missing))))
                continue
            grounds = [(sname, _lum36(_rgb36(toks[sname])), _lum36(_rgb36(toks[sname]))) for sname in SURF36]
            for tk in TEXT36:
                t36["tokens"] += 1
                for sname, low36, high36 in grounds:
                    c = _cr36(_rgb36(toks[tk]), low36, high36)
                    t36["pairs"] += 1
                    if t36["worst"] is None or c < t36["worst"]:
                        t36["worst"] = round(c, 2)
                        t36["worst_at"] = "%s on %s in %s" % (tk, sname, tname)
                    if c < 4.5:
                        t36["under"] += 1
                        problems.append(_p("36", "site.css: %s on %s in %s is %.2f:1, under the 4.5:1 a "
                                                 "reader needs to read it" % (tk, sname, tname, c)))
            for sname, low36, high36 in grounds:
                if sname == "panel-2":
                    continue
                c = _cr36(_rgb36(toks["edge"]), low36, high36)
                t36["pairs"] += 1
                if c < EDGE36:
                    t36["under"] += 1
                    problems.append(_p("36", "site.css: the border of a control is %.2f:1 on the %s in %s, "
                                             "under the 3:1 that tells a reader the control is there"
                                             % (c, sname, tname)))
            base_state36 = next((st for sel, st in bcn_states36 if sel == ".bcn"), {})
            for sel36, st36 in bcn_states36:
                state36 = dict(base_state36, **st36)
                if not all(k in state36 for k in ("color", "background")):
                    continue
                t36["beacon_states"] += 1
                own36 = next((g for g in grounds if g[0] == state36["background"]), None)
                for gname36, low36, high36 in [g for g in (own36,) if g]:
                    t36["pairs"] += 1
                    t36["beacon_pairs"] += 1
                    c = _cr36(_rgb36(toks[state36["color"]]), low36, high36)
                    if c < 4.5:
                        _fail36("the beacon %s in %s, %s on %s, is %.2f:1, under 4.5:1"
                                % (sel36, tname, state36["color"], gname36, c))
                    if "border" not in state36:
                        continue
                    t36["pairs"] += 1
                    c = _cr36(_rgb36(toks[state36["border"]]), low36, high36)
                    if c < EDGE36:
                        _fail36("the beacon %s in %s has a %s border on %s at %.2f:1, under 3:1"
                                % (sel36, tname, state36["border"], gname36, c))

    # 37. a table header says which cells it heads. Every th the build writes
    # carries a scope, because a header cell with none leaves a screen reader
    # to guess from the shape of the table.
    t37 = T["scope"] = {"th": 0, "pages": 0, "bare": 0, "wrong": 0}
    for f in list(SHELL_PAGES):
        fp37 = os.path.join(OUT, f)
        if not os.path.exists(fp37):
            continue
        look("37", f)
        t37["pages"] += 1
        for tag in re.findall(r"<th\b[^>]*>", open(fp37, encoding="utf-8", errors="ignore").read()):
            t37["th"] += 1
            m37 = re.search(r'\bscope="([^"]*)"', tag)
            if not m37:
                t37["bare"] += 1
                problems.append(_p("37", "%s: a table header carries no scope, so nothing says which cells "
                                         "it heads" % f))
            elif m37.group(1) not in ("col", "row", "colgroup", "rowgroup"):
                t37["wrong"] += 1
                problems.append(_p("37", "%s: a table header declares scope=%s, which is not a scope"
                                         % (f, m37.group(1))))

    # 38. the case map. content/cases.json says where each of the eight slots
    # is answered for each featured piece, and every placement in it is a
    # reading rather than a measurement. What can be held is held here: the
    # piece is one the site lists and records as featured, the slot key is one
    # of the eight, a named section exists both in the file and in the piece's
    # invariance record, the heading printed beside it is the heading that
    # record holds, a named document is a listed piece the corpus records a
    # link to, and a named record is one this build actually carries. The
    # coverage the page prints is recomputed here from the files rather than
    # read back from the page, so a slot cannot be counted as carried by a
    # page that does not carry it.
    t38 = T["cases"] = {"pieces": 0, "slots": 0, "sec": 0, "doc": 0, "rec": 0,
                        "gap": 0, "broken": 0, "quoted": 0, "misquoted": 0}
    try:
        _inv38 = json.load(open(invariance.BASE_PATH, encoding="utf-8")).get("pieces") or {}
    except Exception:
        _inv38 = {}
    _slug38 = {q["slug"]: q for q in P}
    _feat38 = {q["slug"] for q in P if q.get("featured")}
    _keys38 = {k for k, _l, _m in CASE_SLOTS}
    _edge38 = set()
    for _a38, _b38 in (ATLAS.get("edges") or ()):
        _edge38.add((_a38, _b38)); _edge38.add((_b38, _a38))
    look("38", "selected.html")
    for slug38, spec38 in sorted((CASES.get("cases") or {}).items()):
        if slug38 not in _slug38:
            t38["broken"] += 1
            problems.append(_p("38", "content/cases.json: %s is not a listed piece" % slug38))
            continue
        if slug38 not in _feat38:
            t38["broken"] += 1
            problems.append(_p("38", "content/cases.json: %s carries a case but is not recorded as "
                                     "featured, so nothing on the site shows it" % slug38))
        t38["pieces"] += 1
        p38 = _slug38[slug38]
        heads38 = case_headings(p38["url"])
        rec38 = (_inv38.get(slug38) or {}).get("sets") or {}
        ids38 = set(rec38.get("ids") or ())
        for k38 in spec38:
            if k38 not in _keys38:
                t38["broken"] += 1
                problems.append(_p("38", "content/cases.json: %s names the slot %s, which is not one "
                                         "of the eight" % (slug38, k38)))
        for key38, _l38, _m38 in CASE_SLOTS:
            t38["slots"] += 1
            s38 = spec38.get(key38) or {}
            if not s38:
                t38["gap"] += 1
                continue
            if "sec" in s38:
                a38 = s38["sec"]
                if a38 not in heads38:
                    t38["broken"] += 1
                    problems.append(_p("38", "content/cases.json: %s names #%s for %s, and %s carries no "
                                             "heading with that id" % (slug38, a38, key38, p38["url"])))
                    continue
                if ids38 and a38 not in ids38:
                    t38["broken"] += 1
                    problems.append(_p("38", "content/cases.json: #%s is not an anchor the invariance "
                                             "record holds for %s" % (a38, slug38)))
                    continue
                t38["sec"] += 1
            elif "doc" in s38:
                ok38 = True
                for d38 in s38["doc"]:
                    if d38 not in _slug38:
                        ok38 = False
                        problems.append(_p("38", "content/cases.json: %s names %s for %s, which is not a "
                                                 "listed piece" % (slug38, d38, key38)))
                    elif (slug38, d38) not in _edge38:
                        ok38 = False
                        problems.append(_p("38", "content/cases.json: %s names %s for %s, and the corpus "
                                                 "records no link between them" % (slug38, d38, key38)))
                if ok38:
                    t38["doc"] += 1
                else:
                    t38["broken"] += 1
            elif "rec" in s38:
                v38 = s38["rec"]
                if v38 == "built_from" and p38.get("built_from"):
                    t38["rec"] += 1
                elif v38 == "piece":
                    t38["rec"] += 1
                else:
                    t38["broken"] += 1
                    problems.append(_p("38", "content/cases.json: %s asks %s for the record %r, which "
                                             "this build does not hold" % (slug38, key38, v38)))
            else:
                t38["broken"] += 1
                problems.append(_p("38", "content/cases.json: %s gives %s no source at all"
                                         % (slug38, key38)))
    # what the page actually printed, read back from the file rather than from
    # the generator that wrote it. An anchor that resolves is not the same
    # claim as a heading quoted correctly, and only the page can answer the
    # second one: a build that quotes a piece loosely still passes every test
    # that reads the piece instead of the page.
    _sel38 = os.path.join(OUT, "selected.html")
    if os.path.exists(_sel38):
        _raw38 = open(_sel38, encoding="utf-8", errors="ignore").read()
        _url38 = {q["url"]: q["slug"] for q in P}
        for _h38, _i38, _t38 in re.findall(
                r'<a class="cslot" href="([^"#]+)#([^"]+)">([^<]*)</a>', _raw38):
            t38["quoted"] += 1
            _sl38 = _url38.get(_h38)
            _rc38 = ((_inv38.get(_sl38) or {}).get("sets") or {}) if _sl38 else {}
            _hs38 = {invariance.norm_sentence(x) for x in (_rc38.get("headings") or ())}
            _said = invariance.norm_sentence(html.unescape(_t38))
            if _sl38 is None or _i38 not in set(_rc38.get("ids") or ()):
                t38["misquoted"] += 1
                problems.append(_p("38", "selected.html: quotes #%s of %s, which no invariance record "
                                         "holds" % (_i38, _h38)))
            elif _hs38 and _said not in _hs38:
                t38["misquoted"] += 1
                problems.append(_p("38", "selected.html: prints %r at #%s of %s, and the invariance record "
                                         "holds no such heading there" % (_said[:60], _i38, _h38)))
        if t38["quoted"] != t38["sec"]:
            problems.append(_p("38", "selected.html: prints %d quoted headings where the case map "
                                     "resolves %d" % (t38["quoted"], t38["sec"])))

    _said38 = case_coverage()
    for k38 in ("pieces", "slots", "sec", "doc", "rec", "gap"):
        if _said38.get(k38) != t38[k38]:
            problems.append(_p("38", "selected.html: the page counts %d %s and the files hold %d"
                                     % (_said38.get(k38, 0), k38, t38[k38])))

    # the review map, on the same terms. content/review.json says which three
    # featured pieces the page leads with and which four stand behind them,
    # and that split is a reading. What is held: every slug is a listed piece
    # recorded as featured, no slug is named twice, the two sets together are
    # exactly the featured set with nothing left out and nothing added, every
    # card carries the finding its record declares and the drawing made for it,
    # the title and link the page prints on a card are the piece's own, and the
    # list above the cards says of each piece the plain line written for it.
    # The cards are read back from the file, not from the generator.
    t38r = T["review"] = {"primary": 0, "supporting": 0, "cards": 0, "routes": 0,
                          "broken": 0, "misnamed": 0}
    _seen38 = {}
    for _side38 in ("primary", "supporting"):
        for _d38 in (REVIEW.get(_side38) or ()):
            _sl38 = _d38.get("slug")
            t38r[_side38] += 1
            if _sl38 in _seen38:
                t38r["broken"] += 1
                problems.append(_p("38", "content/review.json: %s is named under %s and under %s; a piece "
                                         "leads or it supports, not both"
                                         % (_sl38, _seen38[_sl38], _side38)))
                continue
            _seen38[_sl38] = _side38
            if _sl38 not in _slug38:
                t38r["broken"] += 1
                problems.append(_p("38", "content/review.json: %s is not a listed piece" % _sl38))
                continue
            if _sl38 not in _feat38:
                t38r["broken"] += 1
                problems.append(_p("38", "content/review.json: %s is reviewed but is not recorded as "
                                         "featured, so nothing on the site shows it" % _sl38))
            for _k38 in (("archetype", "domain", "plain", "callout", "note") if _side38 == "primary"
                         else ("archetype", "plain", "callout")):
                if not str(_d38.get(_k38) or "").strip():
                    t38r["broken"] += 1
                    problems.append(_p("38", "content/review.json: %s gives %s nothing to print"
                                             % (_sl38, _k38)))
            # a route sends a reader past the front of the document, so it is
            # held exactly as a case slot is: the section has to exist in the
            # piece and in the record that says what the piece carries
            _rt38 = (_d38.get("route") or "").strip()
            if _rt38:
                t38r["routes"] += 1
                _pr38 = _slug38[_sl38]
                if _rt38 not in case_headings(_pr38["url"]):
                    t38r["broken"] += 1
                    problems.append(_p("38", "content/review.json: %s routes to #%s, and %s carries no "
                                             "heading with that id" % (_sl38, _rt38, _pr38["url"])))
                elif _rt38 not in set(((_inv38.get(_sl38) or {}).get("sets") or {}).get("ids") or ()):
                    t38r["broken"] += 1
                    problems.append(_p("38", "content/review.json: #%s is not an anchor the invariance "
                                             "record holds for %s" % (_rt38, _sl38)))
                if not str(_d38.get("route_label") or "").strip():
                    t38r["broken"] += 1
                    problems.append(_p("38", "content/review.json: %s routes to #%s and gives the link "
                                             "no label" % (_sl38, _rt38)))
    for _sl38 in sorted(_feat38 - set(_seen38)):
        t38r["broken"] += 1
        problems.append(_p("38", "content/review.json: %s is featured and the review map does not "
                                 "place it, so the page would lose it" % _sl38))

    if os.path.exists(_sel38):
        _cards38 = re.findall(r'<article class="sp" data-side="(primary|supporting)" data-piece="([^"]+)">(.*?)</article>',
                              _raw38, re.S)
        t38r["cards"] = len(_cards38)
        _list38 = dict((u, (t, w)) for u, t, w in re.findall(
            r'<li data-roles="[^"]*"><a href="([^"]+)">.*?<span class="sx-t">([^<]*)</span> <span class="sx-s">([^<]*)</span>', _raw38, re.S))
        for _side38, _slug_c38, _inner38 in _cards38:
            if _seen38.get(_slug_c38) != _side38:
                t38r["broken"] += 1
                problems.append(_p("38", "selected.html: draws %s as a %s card, which the review map "
                                         "does not place there" % (_slug_c38, _side38)))
                continue
            _pc38 = _slug38[_slug_c38]
            _rec_c38 = dict((d["slug"], d) for d in (REVIEW.get(_side38) or {}) if isinstance(d, dict)).get(_slug_c38, {})
            _want_rt38 = _rec_c38.get("route") or ""
            if _want_rt38 and ('href="%s#%s"' % (_pc38["url"], _want_rt38)) not in _inner38:
                t38r["broken"] += 1
                problems.append(_p("38", "selected.html: the %s card does not open at #%s, which the review "
                                         "map routes it to" % (_slug_c38, _want_rt38)))
            if ('href="%s"' % _pc38["url"]) not in _inner38:
                t38r["broken"] += 1
                problems.append(_p("38", "selected.html: the %s card does not open %s"
                                         % (_slug_c38, _pc38["url"])))
            if ('<figure class="pl" data-plate="%s">' % _slug_c38) not in _inner38 or "<svg" not in _inner38 and "<i" not in _inner38:
                t38r["broken"] += 1
                problems.append(_p("38", "selected.html: the %s card has no drawing of its own" % _slug_c38))
            if _list38.get(_pc38["url"]) != (esc(_pc38["t"]), esc(_rec_c38.get("plain") or "")):
                t38r["misnamed"] += 1
                problems.append(_p("38", "selected.html: the list does not say of %s the title and the plain line the files "
                                         "hold for it, which are %s and %s" % (_slug_c38, _pc38["t"], _rec_c38.get("plain"))))
            for _v38, _lab38 in ((_pc38["t"], "title"), (_rec_c38.get("callout") or "", "finding")):
                if (">%s<" % esc(_v38)) not in _inner38:
                    t38r["misnamed"] += 1
                    problems.append(_p("38", "selected.html: the %s card does not print the %s the files "
                                             "hold for it, which is %s" % (_slug_c38, _lab38, _v38)))
        if t38r["cards"] != t38r["primary"] + t38r["supporting"]:
            problems.append(_p("38", "selected.html: draws %d review cards where the map places %d"
                                     % (t38r["cards"], t38r["primary"] + t38r["supporting"])))

    # the resume's proof figure is the owner's, and is held to the entry it
    # stands on: a card cannot print a number the entry's own lines do not.
    for _e38 in (RESUME_D.get("experience") or []):
        _pr38 = _e38.get("proof") or {}
        if not (_pr38.get("value") or "").strip():
            continue
        look("38", "resume.html")
        _lines38 = " ".join(_e38.get("lines") or [])
        if _pr38["value"].strip() not in _lines38:
            problems.append(_p("38", "content/resume.json: the proof on %s prints %s, which that entry's own "
                                     "lines do not carry" % (_e38.get("employer") or "an entry", _pr38["value"])))

    # 39. the capability map. content/capabilities.json says which pieces
    # evidence each of the four things the about page claims, and that
    # membership is a reading. What is held: every named piece is one the site
    # lists, no capability is left with nothing behind it, every capability the
    # page draws has a map entry and every entry has a block, every piece named
    # is linked on the page, and every total printed beside a block is the sum
    # of that block's own pieces, recomputed here from content/metrics.json
    # rather than read back off the page.
    t39 = T["capabilities"] = {"caps": 0, "named": 0, "unknown": 0, "empty": 0,
                               "unlinked": 0, "wrong": 0}
    _map39 = (CAPS.get("capabilities") or {})
    _slug39 = {q["slug"]: q for q in P}
    _about39 = os.path.join(OUT, "about.html")
    _raw39 = open(_about39, encoding="utf-8", errors="ignore").read() if os.path.exists(_about39) else ""
    look("39", "about.html")
    for cid39, title39, _pr39 in CAP_BLOCKS:
        t39["caps"] += 1
        spec39 = _map39.get(cid39)
        if spec39 is None:
            t39["empty"] += 1
            problems.append(_p("39", "content/capabilities.json: nothing evidences %s, which the about "
                                     "page claims" % cid39))
            continue
        names39 = spec39.get("pieces") or []
        if not names39:
            t39["empty"] += 1
            problems.append(_p("39", "content/capabilities.json: %s names no piece at all" % cid39))
        w39 = f39 = b39 = 0
        for sl39 in names39:
            t39["named"] += 1
            q39 = _slug39.get(sl39)
            if q39 is None:
                t39["unknown"] += 1
                problems.append(_p("39", "content/capabilities.json: %s names %s, which is not a listed "
                                         "piece" % (cid39, sl39)))
                continue
            w39 += q39["words"]; f39 += q39["figures"]; b39 += q39["tables"]
            if _raw39 and ('href="%s"' % q39["url"]) not in _raw39:
                t39["unlinked"] += 1
                problems.append(_p("39", "about.html: %s is named as evidence for %s and the page links "
                                         "no such piece" % (sl39, cid39)))
        said39 = capability_evidence(cid39)
        for key39, want39 in (("words", w39), ("figures", f39), ("tables", b39)):
            if said39[key39] != want39:
                t39["wrong"] += 1
                problems.append(_p("39", "about.html: %s prints %d %s and its own pieces measure %d"
                                         % (cid39, said39[key39], key39, want39)))
    # the resume names four of each capability's pieces and counts the rest;
    # held here so the two pages cannot disagree about what evidences a claim
    _res39 = os.path.join(OUT, "resume.html")
    if os.path.exists(_res39):
        _rraw39 = open(_res39, encoding="utf-8", errors="ignore").read()
        look("39", "resume.html")
        for cid39, title39, _pr39 in CAP_BLOCKS:
            e39 = capability_evidence(cid39)
            if not e39["n"]:
                continue
            want39 = ", and %d more on <a" % (e39["n"] - 4) if e39["n"] > 4 else ""
            if want39 not in _rraw39:
                t39["wrong"] += 1
                problems.append(_p("39", "resume.html: does not say how many more pieces evidence %s than the "
                                         "four it names" % cid39))

    for cid39 in sorted(_map39):
        if cid39 not in {c for c, _t, _p2 in CAP_BLOCKS}:
            t39["wrong"] += 1
            problems.append(_p("39", "content/capabilities.json: %s evidences nothing the about page "
                                     "claims" % cid39))

    # 40. the dossier is a register of recorded metadata, not a verdict on
    # the piece. Read the rendered structure independently of its emitters:
    # each existing shelf row and research header gets one bounded register,
    # and citation degree comes from the recorded graph, not the printed claim.
    from html.parser import HTMLParser
    t40 = T["dossier"] = {"pages": 0, "rows": 0, "headers": 0, "keys": 0, "rules": 0, "wrong": 0}

    def _fail40(file, message):
        t40["wrong"] += 1
        problems.append(_p("40", file + ": " + message))

    class _Dossier40(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.nodes, self.stack = [], []

        def handle_starttag(self, tag, attrs):
            node = {"tag": tag, "attrs": dict(attrs), "children": [], "content": [],
                    "parent": self.stack[-1] if self.stack else None}
            self.nodes.append(node)
            if self.stack:
                self.stack[-1]["children"].append(node)
                self.stack[-1]["content"].append(node)
            if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
                self.stack.append(node)

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            self.handle_endtag(tag)

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i]["tag"] == tag:
                    del self.stack[i:]
                    break

        def handle_data(self, data):
            if self.stack:
                self.stack[-1]["content"].append(data)

    def _classes40(node):
        return set(node["attrs"].get("class", "").split())

    def _text40(node):
        return "".join(x if isinstance(x, str) else _text40(x) for x in node["content"])

    def _ancestor40(node, cls=None, id=None, tag=None):
        while node is not None:
            if (cls and cls in _classes40(node)) or (id and node["attrs"].get("id") == id) or (tag and node["tag"] == tag):
                return node
            node = node["parent"]
        return None

    by40 = {p["slug"]: p for p in P}
    urls40 = {p["url"]: p["slug"] for p in P}
    # linked pieces are counted as pieces: two that link to each other are one
    # neighbour of each, not two
    joined40 = {}
    for a40, b40 in ATLAS.get("edges") or ():
        joined40.setdefault(a40, set()).add(b40)
        joined40.setdefault(b40, set()).add(a40)
    degree40 = {slug: len(joined40.get(slug, ())) for slug in by40}
    origins40 = {"independent": "Independent", "course": "Coursework", "personal": "Personal"}
    terms40 = {"ind": "Origin / independent", "per": "Origin / personal", "cou": "Origin / coursework",
               "too": "Tool marks", "shr": "Shared headings", "vis": "Reading record", "lnk": "Citation chords",
               "dsc": "Document discs", "zon": "Origin zones", "aut": "Author datum",
               "lns": "Lens", "lgt": "The light", "bcn": "Beacons", "cnt": "Density contours"}
    common40 = re.search(r"/\* dossier-type:start \*/(.*?)/\* dossier-type:end \*/", css34, re.S)
    scoped40 = []
    if common40:
        for selectors40, body40 in re.findall(r"([^{}]+)\{([^{}]*)\}", common40.group(1)):
            scoped40.append(",".join("#__rb " + s.strip() for s in selectors40.split(",")) + "{" + body40 + "}")
    token_names40 = ("meta-size", "meta-track", "meta-weight", "thead-weight", "radius", "ink-2", "ink-3", "rule", "rule-strong")
    palettes40, base40 = [], {}
    for match40, selector40, media40 in (
            (mlight, "#__rb", ""),
            (mmedia, ':root:where(:not([data-theme="light"])) #__rb', "@media (prefers-color-scheme:dark)"),
            (mdark, ':root[data-theme="dark"] #__rb', "")):
        values40 = dict(base40)
        if match40:
            values40.update({name: value.strip() for name, value in re.findall(r"--([a-z0-9-]+)\s*:\s*([^;{}]+);", match40.group(1))})
        if any(name not in values40 for name in token_names40):
            _fail40("site.css", "dossier palette omits a required typography or measured colour token")
            continue
        type_values40 = {"meta-size": ".875rem", "meta-track": "0em", "meta-weight": "500", "thead-weight": "670", "radius": "0px"}
        if any(values40.get(name) != value for name, value in type_values40.items()):
            _fail40("site.css", "dossier typography must retain its declared size, tracking, weight and square corners")
        if not base40:
            base40 = values40
        rule40 = selector40 + "{" + "".join("--%s:%s;" % (name, values40[name]) for name in token_names40) + "}"
        palettes40.append(media40 + "{" + rule40 + "}" if media40 else rule40)
    expected_css40 = "\n".join(["/* dossier-chrome:start */"] + palettes40 + scoped40 + ["/* dossier-chrome:end */"])
    for f40 in html_files:
        raw40 = open(os.path.join(OUT, f40), encoding="utf-8", errors="ignore").read()
        doc40 = _Dossier40()
        doc40.feed(raw40)
        regs40 = [n for n in doc40.nodes if "dossier" in _classes40(n)]
        rows40 = []
        for node40 in doc40.nodes:
            if "sr-t" not in _classes40(node40):
                continue
            owner40 = _ancestor40(node40, tag="li")
            if owner40 and ("data-kind" in owner40["attrs"] or "data-search" in owner40["attrs"]):
                rows40.append(node40)
            elif owner40 is None or not (_classes40(owner40) & {"sr-head", "sr-sub"}):
                _fail40(f40, "a shelf row has neither a piece record nor the existing subtotal/header role")
        keys40 = [n for n in doc40.nodes if "dossier-key" in _classes40(n)]
        required40 = f40 in urls40 and by40[urls40[f40]]["k"] != "Tool"
        if not (regs40 or rows40 or keys40 or required40 or f40 == "atlas.html"):
            continue
        look("40", f40)
        t40["pages"] += 1
        row_regs40 = []
        for row40 in rows40:
            metas40 = [n for n in row40["children"] if "meta" in _classes40(n)]
            links40 = [n for n in doc40.nodes if n["tag"] == "a" and _ancestor40(n, cls="sr-t") is row40]
            slug40 = urls40.get(links40[0]["attrs"].get("href")) if links40 else None
            if len(metas40) != 1 or "dossier" not in _classes40(metas40[0]) or metas40[0]["attrs"].get("data-dossier") != slug40:
                _fail40(f40, "each shelf row must carry one dossier for its linked piece")
            else:
                row_regs40.append(metas40[0])
        heads40 = [n for n in regs40 if _ancestor40(n, cls="sr-t") is None]
        if len(heads40) != int(required40) or (heads40 and heads40[0]["attrs"].get("data-dossier") != urls40.get(f40)):
            _fail40(f40, "each listed research header must carry exactly one dossier for that piece")
        if heads40 and _ancestor40(heads40[0], id="__rb") is not None:
            copies40 = re.findall(r"/\* dossier-chrome:start \*/.*?/\* dossier-chrome:end \*/", raw40, re.S)
            if copies40 != [expected_css40] or not scoped40 or len(palettes40) != 3:
                _fail40(f40, "the standalone dossier CSS disagrees with the measured source grammar or palettes")
        elif heads40 and heads40[0]["attrs"].get("id") != "__rb-from":
            _fail40(f40, "converted header metadata lacks the existing chrome-count exclusion")
        for reg40 in regs40:
            slug40 = reg40["attrs"].get("data-dossier")
            if slug40 not in by40:
                _fail40(f40, "dossier names an unknown piece " + repr(slug40))
                continue
            p40, children40 = by40[slug40], reg40["children"]
            shelf40 = _ancestor40(reg40, cls="sr-t") is not None
            t40["rows" if shelf40 else "headers"] += 1
            want40 = {"dossier-origin": origins40[p40["surface"]]}
            # the count of linked pieces is printed where there is one, and only there
            cites40 = degree40.get(slug40, 0)
            if cites40:
                want40["dossier-cites"] = "Linked pieces: %d" % cites40
            elif any("dossier-cites" in _classes40(n) for n in children40):
                _fail40(f40, slug40 + " prints a count of linked pieces and has none")
            if not shelf40:
                # a kind it has none of is not named: "0 figures" over a drawing reads as a mistake
                want40["dossier-counts"] = cn(p40["words"], "word") + "".join(", " + cn(p40[k], n) for k, n in (("figures", "figure"), ("tables", "table")) if p40[k])
            else:
                want40["kind"] = p40["k"]
                if p40["k"] != "Tool" and p40["words"] >= DOC_MIN:
                    want40["s-min"] = "%d min" % max(1, round(p40["words"] / WPM))
            for cls40, value40 in want40.items():
                fields40 = [n for n in children40 if cls40 in _classes40(n)]
                if len(fields40) != 1 or _text40(fields40[0]) != value40:
                    _fail40(f40, "%s has an incorrect or duplicate %s" % (slug40, cls40))
            # No wrappers, hidden stamps or decorative descendants can enter
            # a register. The shelf retains its original tags and date.
            expected40 = ((3 + len(p40["tags"]) + int(p40["k"] != "Tool" and p40["words"] >= DOC_MIN) if shelf40 else 2)
                          + int(bool(cites40)))
            if len(children40) != expected40 or any(n["tag"] != "span" or n["children"] or "style" in n["attrs"] or "hidden" in n["attrs"] for n in children40):
                _fail40(f40, slug40 + " exceeds the dossier's flat, recorded field budget")
            if "style" in reg40["attrs"] or "hidden" in reg40["attrs"]:
                _fail40(f40, slug40 + " overrides or hides its dossier")
            if shelf40:
                tags40 = [_text40(n) for n in children40 if "tag" in _classes40(n)]
                dates40 = [_text40(n) for n in children40 if "metadate" in _classes40(n)]
                if tags40 != p40["tags"] or dates40 != [p40["d"]]:
                    _fail40(f40, slug40 + " changed the recorded tags or date")
        statuses40 = [n for n in doc40.nodes if "dossier-status" in _classes40(n)]
        if statuses40:
            _fail40(f40, "a register states its facts and stamps none of them as verified")
        if f40 == "atlas.html":
            if len(keys40) != 1 or len(keys40[0]["children"]) != len(terms40):
                _fail40(f40, "the dossier key must retain every recorded mark definition")
            else:
                seen40 = []
                for item40 in keys40[0]["children"]:
                    fields40 = item40["children"]
                    if item40["tag"] != "li" or len(fields40) != 3:
                        _fail40(f40, "a key row must contain its existing swatch, term and explanation")
                        continue
                    mark40, term40, detail40 = fields40
                    key40 = next((k for k in terms40 if "ak-" + k in _classes40(mark40)), None)
                    seen40.append(key40)
                    nested40 = detail40["children"]
                    if (mark40["tag"] != "i" or mark40["children"] or term40["tag"] != "span" or term40["children"]
                            or "dossier-term" not in _classes40(term40) or _text40(term40) != terms40.get(key40)
                            or detail40["tag"] != "span" or "dossier-detail" not in _classes40(detail40) or not _text40(detail40).strip()
                            or len(nested40) != int(key40 == "vis") or any(n["attrs"].get("id") != "aseen" or n["children"] for n in nested40)):
                        _fail40(f40, "a dossier key term or its bounded explanation disagrees with the mark record")
                    t40["keys"] += 1
                if len(set(seen40)) != len(terms40) or set(seen40) != set(terms40):
                    _fail40(f40, "the dossier key repeats or omits a recorded mark")

    # These active rules use only the measured text tokens and square rules.
    # A closed property/value grammar refuses opacity, filters, raw colours,
    # custom overrides and other ways of evading Check 36's contrast floor.
    allowed40 = {
        "display": {"flex", "grid", "inline-block"}, "flex-wrap": {"wrap"}, "align-items": {"baseline"},
        "gap": {".35rem .75rem", "0", ".5rem .75rem", ".3rem .65rem"},
        "font-family": {"ui-monospace,SFMono-Regular,Menlo,Consolas,monospace", "inherit"},
        "font-size": {".875rem"}, "letter-spacing": {"0", ".01em"},
        "font-weight": {"480"}, "line-height": {"1.5"},
        "text-transform": {"none"}, "font-variant-numeric": {"tabular-nums"},
        "color": {"var(--ink-2)", "var(--ink-3)"},
        "border-top": {"1px solid var(--rule)"}, "border-bottom": {"1px solid var(--rule)"},
        "border": {"1px solid var(--rule-strong)"}, "border-radius": {"var(--radius)"},
        "padding-top": {".5rem"}, "padding": {".12rem .4rem", ".6rem 0"},
        "min-width": {"0"}, "white-space": {"normal"}, "overflow-wrap": {"anywhere"},
        "grid-template-columns": {"1rem minmax(7rem,10rem) minmax(0,1fr)", "1rem minmax(0,1fr)"},
        "grid-column": {"2"}}
    look("40", "site.css")
    rules40 = {}
    for selectors40, declarations40 in re.findall(r"([^{}]+)\{([^{}]*)\}", css36):
        if not re.search(r"\.dossier(?:[-\s.>:{,]|$)", selectors40):
            continue
        t40["rules"] += 1
        for declaration40 in declarations40.split(";"):
            if not declaration40.strip():
                continue
            prop40, sep40, value40 = declaration40.strip().partition(":")
            if not sep40 or value40.strip() not in allowed40.get(prop40, set()):
                _fail40("site.css", "unsupported dossier declaration " + declaration40.strip())
            for selector40 in selectors40.split(","):
                rules40.setdefault(selector40.strip(), {})[prop40] = value40.strip()
    if t40["rules"] < 8:
        _fail40("site.css", "the dossier's typography or key rules are missing")
    required_type40 = {"font-family": "inherit",
                       "font-size": ".875rem", "letter-spacing": "0",
                       "font-weight": "480", "line-height": "1.5", "text-transform": "none"}
    for selector40 in (".dossier", ".dossier-key .dossier-term"):
        if any(rules40.get(selector40, {}).get(prop) != value for prop, value in required_type40.items()):
            _fail40("site.css", selector40 + " omits the required metadata typography")

    # 41. every root is recorded. Read the actual SVG independently of its
    # emitter, then hold the two reconciliation identities to the filed
    # inputs. This is the tax-base figure's ancestry, not a claim that those
    # four inputs alone explain the model's two per-share valuation anchors.
    import xml.etree.ElementTree as ET
    t41 = T["lineage"] = {"nodes": 0, "edges": 0, "ancestors": 0, "identities": 0, "wrong": 0}
    file41 = "canadian-dcf-cca.html"
    look("41", file41)

    def fail41(message):
        t41["wrong"] += 1
        problems.append(_p("41", file41 + ": " + message))

    inputs41, output41 = {}, {}
    for kind41 in ("inputs", "output"):
        try:
            data41 = json.load(open(os.path.join(OUT, "content/valuation-" + kind41 + ".json"), encoding="utf-8"))
            if kind41 == "inputs":
                inputs41 = data41
            else:
                output41 = data41
        except (OSError, ValueError) as error41:
            fail41("cannot read the recorded valuation " + kind41 + ": " + str(error41))
    paths41 = {
        "filing": ("inputs", "filing/period_end"),
        "owned": ("inputs", "ppe_note/total_net_book_value_closing"),
        "rou": ("inputs", "leases_note/right_of_use_assets_net_book_value/current"),
        "dtl": ("inputs", "tax_note/deferred_tax_liability_ppe/current"),
        "rate": ("inputs", "tax_note/statutory_rate_combined/current"),
        "difference": ("output", "tax_base/current/temporary_difference"),
        "owned-reading": ("output", "tax_base/current/reading_owned_only_ucc"),
        "rou-reading": ("output", "tax_base/current/reading_with_right_of_use_ucc")}
    values41 = {}
    labels41 = {"filing": ["Audited filing"], "owned": ["Owned property", "book value"],
                "rou": ["Right of use", "book value"], "dtl": ["Deferred tax", "liability"],
                "rate": ["Statutory", "tax rate"], "difference": ["Reconciliation", "temporary difference"],
                "owned-reading": ["Owned only", "negative balance"], "rou-reading": ["With right", "of use assets"]}
    for key41, (kind41, pointer41) in paths41.items():
        value41 = inputs41 if kind41 == "inputs" else output41
        try:
            for part41 in pointer41.split("/"):
                value41 = value41[part41]
            if value41 is None or (key41 != "filing" and (isinstance(value41, bool) or not isinstance(value41, (int, float)) or not math.isfinite(value41))):
                raise ValueError("no finite recorded value")
            values41[key41] = value41
            t41["ancestors"] += int(kind41 == "inputs")
        except (KeyError, TypeError, ValueError):
            fail41("missing recorded ancestor content/valuation-%s.json#/%s" % (kind41, pointer41))
    if all(k in values41 for k in paths41):
        if values41["rate"] <= 0:
            fail41("the recorded statutory rate cannot divide the deferred tax liability")
        else:
            difference41 = values41["dtl"] / (values41["rate"] / 100)
            for key41, computed41 in (("difference", difference41),
                    ("owned-reading", values41["owned"] - difference41),
                    ("rou-reading", values41["owned"] + values41["rou"] - difference41)):
                t41["identities"] += 1
                if values41[key41] != round(computed41):
                    fail41(key41 + " disagrees with the recorded reconciliation inputs")
    try:
        accession41 = inputs41["filing"]["sedar_accession"]
        contexts41 = (inputs41["ppe_note"], inputs41["leases_note"]["right_of_use_assets_net_book_value"],
                      inputs41["tax_note"]["deferred_tax_liability_ppe"], inputs41["tax_note"]["statutory_rate_combined"])
        if not accession41 or any(c.get("accession") != accession41 or not c.get("page") or not c.get("note") for c in contexts41):
            fail41("every input ancestor must retain its filing accession, note and page")
    except (KeyError, TypeError):
        fail41("a filed input has lost its provenance record")
    want_edges41 = {("filing", "owned"), ("filing", "rou"), ("filing", "dtl"), ("filing", "rate"),
                    ("dtl", "difference"), ("rate", "difference"), ("owned", "owned-reading"),
                    ("difference", "owned-reading"), ("owned", "rou-reading"), ("rou", "rou-reading"),
                    ("difference", "rou-reading")}
    raw41 = open(os.path.join(OUT, file41), encoding="utf-8").read() if os.path.exists(os.path.join(OUT, file41)) else ""
    figures41 = re.findall(r'<figure id="fs-vroot"[^>]*>(.*?)</figure>', raw41, re.S)
    if len(figures41) != 1:
        fail41("the tax-base figure must carry exactly one recorded lineage")
    else:
        svg41 = re.findall(r"<svg\b.*?</svg>", figures41[0], re.S)
        try:
            if len(svg41) != 1:
                raise ValueError("expected one static SVG")
            tree41 = ET.fromstring(svg41[0])
            if tree41.get("role") != "img" or tree41.get("aria-labelledby") != "vroot-title vroot-desc":
                fail41("the lineage must retain its accessible image role and labels")
            for tag41, id41 in (("title", "vroot-title"), ("desc", "vroot-desc")):
                accessible41 = [e for e in tree41 if e.tag == tag41 and e.get("id") == id41]
                if len(accessible41) != 1 or not "".join(accessible41[0].itertext()).strip():
                    fail41("the lineage omits its accessible " + tag41)
            if tree41.get("viewBox") != "0 0 300 710":
                fail41("the lineage changed its declared readable artboard")
            forbidden41 = {"style", "opacity", "filter", "fill", "stroke", "transform", "hidden", "tabindex", "aria-hidden"}
            if any(e.tag not in {"svg", "title", "desc", "g", "rect", "text", "path"} or
                   forbidden41.intersection(e.attrib) or any(k.lower().startswith("on") for k in e.attrib) for e in tree41.iter()):
                fail41("the recorded lineage must remain static, visible and styled only by its declared scope")
            nodes41, bounds41 = list(tree41.iter("g")), {}
            t41["nodes"] = len(nodes41)
            if len(nodes41) != len(paths41) or {e.get("data-node") for e in nodes41} != set(paths41):
                fail41("drawn nodes do not cover every recorded ancestor and both readings exactly once")
            for node41 in nodes41:
                key41 = node41.get("data-node")
                if key41 not in paths41 or key41 not in values41:
                    continue
                kind41, pointer41 = paths41[key41]
                value41 = values41[key41]
                shown41 = str(value41) if key41 == "filing" else ("%g%%" % value41 if key41 == "rate" else format(value41, ","))
                texts41 = [e for e in node41 if e.tag == "text" and e.get("class") == "vr-value"]
                if (node41.get("class") != "vr-node" or node41.get("data-record") != "content/valuation-%s.json#/%s" % (kind41, pointer41)
                        or node41.get("data-value") != json.dumps(value41) or len(texts41) != 1 or texts41[0].text != shown41):
                    fail41("drawn value or source path disagrees with the recorded " + key41)
                if [e.text for e in node41 if e.tag == "text" and e.get("class") != "vr-value"] != labels41[key41]:
                    fail41("drawn label misidentifies the recorded " + key41)
                rects41 = list(node41.iter("rect"))
                if len(rects41) != 1:
                    fail41(key41 + " must have one square node boundary")
                    continue
                rect41 = rects41[0]
                x41, y41, w41, h41 = [float(rect41.get(k, "nan")) for k in ("x", "y", "width", "height")]
                if (not all(math.isfinite(v) for v in (x41, y41, w41, h41)) or not (0 <= x41 < x41 + w41 <= 300 and 0 <= y41 < y41 + h41 <= 710)
                        or rect41.get("rx") or rect41.get("ry")):
                    fail41(key41 + " leaves the declared square artboard")
                bounds41[key41] = (x41, y41, w41, h41)
            edges41 = list(tree41.iter("path"))
            t41["edges"] = len(edges41)
            if len(edges41) != len(want_edges41) or {(e.get("data-from"), e.get("data-to")) for e in edges41} != want_edges41:
                fail41("drawn edge set contains an unrecorded relation or omits a recorded ancestor")
            for edge41 in edges41:
                path41 = edge41.get("d", "")
                coordinates41 = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", path41)]
                source41, target41 = bounds41.get(edge41.get("data-from")), bounds41.get(edge41.get("data-to"))
                if edge41.get("class") != "vr-edge" or not re.fullmatch(r"M[ 0-9.LC]+", path41) or len(coordinates41) < 4 or not source41 or not target41:
                    fail41("a lineage edge has unsupported or unrecorded geometry")
                    continue
                x41, y41, w41, h41 = source41
                tx41, ty41, tw41, th41 = target41
                if not (x41 <= coordinates41[0] <= x41 + w41 and coordinates41[1] == y41 and
                        tx41 <= coordinates41[-2] <= tx41 + tw41 and coordinates41[-1] == ty41 + th41):
                    fail41("a lineage edge does not reach the ancestor and output it names")
        except (ET.ParseError, ValueError, TypeError) as error41:
            fail41("cannot read the static lineage SVG: " + str(error41))
    if not re.search(r'<link rel="stylesheet" href="figures.css(?:\?[^"<>]*)?">', raw41) or "#fs-vroot .vr-edge" not in sheet:
        fail41("the lineage does not load its declared figures.css scope")
    palettes41 = {}
    for name41, match41 in (("Archival light", mlight), ("Obsidian", mdark), ("Obsidian system", mmedia)):
        prefix41 = "#fs-vroot" if name41 == "Archival light" else (':root[data-theme="dark"] #fs-vroot' if name41 == "Obsidian" else ':root:where(:not([data-theme="light"])) #fs-vroot')
        block41 = re.search(re.escape(prefix41) + r"\{([^{}]*)\}", sheet)
        want41 = _tok36(match41.group(1)) if match41 else {}
        roles41 = ({"vr-surface": "var(--alt-paper)", "vr-label": "var(--alt-ink)",
                    "vr-value-ink": "var(--alt-ink)"} if prefix41 == "#fs-vroot" else
                   {"vr-surface": "var(--panel)", "vr-label": "var(--ink-2)",
                    "vr-value-ink": "var(--ink)"})
        palettes41[prefix41] = dict(want41, radius="0px", **roles41)
        got41 = _tok36(block41.group(1)) if block41 else {}
        if any(got41.get(k) != want41.get(k) or k not in got41 for k in
               ("paper", "panel", "ink", "ink-2", "ink-3", "rule", "rule-strong", "edge",
                "accent", "alt-paper", "alt-ink")):
            fail41(name41 + " lineage colours differ from the measured site tokens")
    style41 = {"margin": {"2rem 0", "0 0 1rem", ".6rem 0 0", "auto"}, "padding": {"1rem"},
               "border": {"1px solid var(--rule)"}, "border-radius": {"var(--radius)"}, "background": {"var(--paper)"},
               "color": {"var(--ink)", "var(--ink-2)"}, "display": {"block"},
               "font-family": {"ui-monospace,Menlo,Consolas,monospace", "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"},
               "font-size": {".8rem", ".9rem", "12px", "14px", "15px"},
               "letter-spacing": {".08em", ".055em", "0"}, "text-transform": {"uppercase"},
               "font-weight": {"600", "650"}, "line-height": {"1.5"},
               "width": {"100%"}, "max-width": {"40rem", "25rem", "18rem"}, "height": {"auto"}, "overflow": {"visible"},
               "fill": {"none", "var(--vr-surface)", "var(--vr-label)", "var(--vr-value-ink)"},
               "stroke": {"var(--edge)", "var(--rule-strong)", "var(--accent)"},
               "stroke-width": {"1", "2"}, "vector-effect": {"non-scaling-stroke"}, "text-anchor": {"middle"},
               "font-variant-numeric": {"tabular-nums"}, "break-inside": {"avoid"}, "page-break-inside": {"avoid"}}
    clean41 = re.sub(r"/\*.*?\*/", "", sheet, flags=re.S)
    actual41, custom41 = {}, set()
    for selector41, body41 in re.findall(r"([^{}]+)\{([^{}]*)\}", clean41):
        if "#fs-vroot" not in selector41:
            continue
        for declaration41 in body41.split(";"):
            if not declaration41.strip():
                continue
            property41, separator41, value41 = declaration41.strip().partition(":")
            value41 = value41.strip()
            if property41.startswith("--"):
                key41 = (selector41.strip(), property41)
                if (property41[2:] not in {"paper", "panel", "ink", "ink-2", "ink-3", "rule", "rule-strong", "edge",
                                                   "accent", "alt-paper", "alt-ink", "radius", "vr-surface", "vr-label", "vr-value-ink"}
                        or palettes41.get(selector41.strip(), {}).get(property41[2:]) != value41 or key41 in custom41):
                    fail41("the lineage declares an unmeasured, duplicate or unscoped custom property")
                custom41.add(key41)
                continue
            if not separator41 or value41 not in style41.get(property41, set()):
                fail41("unsupported lineage style " + declaration41.strip())
            actual41.setdefault(selector41.strip(), {})[property41] = value41
    if ("#fs-vroot", "--radius") not in custom41:
        fail41("the lineage must explicitly retain square corners")
    for selector41, property41, value41 in (("#fs-vroot .vr-edge", "stroke", "var(--edge)"),
            ("#fs-vroot .vr-value", "fill", "var(--vr-value-ink)"),
            ("#fs-vroot text", "fill", "var(--vr-label)"),
            ("#fs-vroot .vr-node rect", "fill", "var(--vr-surface)"),
            ('#fs-vroot .vr-node[data-node$="-reading"] rect', "stroke", "var(--accent)"),
            ("#fs-vroot svg", "display", "block")):
        if actual41.get(selector41, {}).get(property41) != value41:
            fail41("the lineage omits a required visible, measured mark style")

    # 54. the downloadable resume, read back as text and against the page
    look("54", "resume.html")
    pdf_error = check_resume_pdf()
    if pdf_error:
        problems.append(_p("54", "resume.html: " + pdf_error))

    # 44. the hire brief and the matrix key on selected.html, read back off
    # the page as written. One brief per lens and one for Everything, the
    # Everything brief the only one shown with scripts off; every brief states
    # the Taxwide line word for word and the co-op term the site records, links the resume and writes to the
    # address resume.html shows. It repeats nothing else: no proof figure, no
    # programme, no recorded finding, so the work follows the list. A role's
    # brief opens on the first piece its lens names, and Everything on none.
    # Under the matrix, the key names
    # the columns in the order and with the numbers the column heads carry,
    # and with the names the heads' titles give them. A lens's optional
    # review order names only pieces the review map places, once each.
    t44 = T["brief"] = {"briefs": 0, "lenses": 0, "shown": 0, "first": 0, "mail": 0,
                        "columns": 0, "keyed": 0, "ordered": 0, "wrong": 0}
    look("44", "selected.html")
    try:
        sel44 = open(os.path.join(OUT, "selected.html"), encoding="utf-8").read()
    except OSError:
        sel44 = ""
    want44 = ["all"] + [r["id"] for r in LENSES]
    t44["lenses"] = len(want44)
    found44 = re.findall(r'<section class="hirebrief" data-lens="([^"]*)" aria-label="About Alex"( hidden)?>(.*?)</section>',
                         sel44, re.S)
    t44["briefs"] = len(found44)
    if [b[0] for b in found44] != want44:
        t44["wrong"] += 1
        problems.append(_p("44", "selected.html: carries hire briefs for %s, and the lenses are %s"
                                 % (", ".join(b[0] for b in found44) or "nothing", ", ".join(want44))))
    shown44 = [b[0] for b in found44 if not b[1]]
    t44["shown"] = len(shown44)
    if shown44 != ["all"]:
        t44["wrong"] += 1
        problems.append(_p("44", "selected.html: with scripts off the page shows the %s brief, not Everything alone"
                                 % (", ".join(shown44) or "no")))
    try:
        res_mail44 = set(re.findall(r'href="mailto:([^"]*)"',
                                    open(os.path.join(OUT, "resume.html"), encoding="utf-8").read()))
    except OSError:
        res_mail44 = set()
    ed44 = (RESUME_D.get("education") or [{}])[0]
    cred44 = esc((ed44.get("credential") or "").strip())
    for rid44, _h44, body44 in found44:
        co44 = "Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files."
        if body44.count('<p class="hb-co">%s</p>' % co44) != 1:
            t44["wrong"] += 1
            problems.append(_p("44", "selected.html: the %s brief does not carry the Taxwide line word for word, once" % rid44))
        if COOP_TERM and esc(COOP_TERM) not in body44:
            t44["wrong"] += 1
            problems.append(_p("44", "selected.html: the %s brief does not state the co-op term the site records" % rid44))
        # the brief's address is the one the resume page shows, read off
        # that page as written rather than from the field both are built from
        mail44 = re.findall(r'href="mailto:([^"]*)"', body44)
        if EMAIL and (not mail44 or set(mail44) != res_mail44):
            t44["wrong"] += 1
            problems.append(_p("44", "selected.html: the %s brief writes to %s, and resume.html shows %s"
                                     % (rid44, ", ".join(sorted(set(mail44))) or "no address",
                                        ", ".join(sorted(res_mail44)) or "no address")))
        elif mail44:
            t44["mail"] += 1
        again44 = [w for w, there in (("the resume's proof figure", 'class="rproof' in body44),
                                      ("the program", bool(cred44) and cred44 in body44),
                                      ("a recorded finding", 'class="lens-find' in body44)) if there]
        if again44:
            t44["wrong"] += 1
            problems.append(_p("44", "selected.html: the %s brief repeats %s" % (rid44, ", ".join(again44))))
        if 'href="resume.html"' not in body44:
            t44["wrong"] += 1
            problems.append(_p("44", "selected.html: the %s brief does not link the resume" % rid44))
        lens44 = next((r for r in LENSES if r["id"] == rid44), None)
        ps44 = lens_pieces(lens44) if lens44 else []
        want_first44 = [(esc(evidence_href(lens44, ps44[0])), esc(ps44[0]["t"]))] if ps44 else []
        got_first44 = re.findall(r'<p class="hb-first"><b>Open first</b> <a href="([^"]*)">([^<]*)</a></p>', body44)
        if got_first44 != want_first44:
            t44["wrong"] += 1
            problems.append(_p("44", "selected.html: the %s brief opens on %s, and its lens names %s first"
                                     % (rid44, ", ".join(t for _h, t in got_first44) or "nothing",
                                        ", ".join(t for _h, t in want_first44) or "nothing")))
        elif got_first44:
            t44["first"] += 1
    heads44 = re.findall(r'<th scope="col"><abbr title="([^"]*)">(\d+)</abbr></th>', sel44)
    key44 = re.search(r'<ol class="slotnames"[^>]*>(.*?)</ol>', sel44, re.S)
    keyed44 = re.findall(r'<li><span class="num tnum">(\d+)</span> ([^<]*)</li>', key44.group(1)) if key44 else []
    t44["columns"], t44["keyed"] = len(heads44), len(keyed44)
    if [(n, t) for t, n in heads44] != keyed44 or not heads44:
        t44["wrong"] += 1
        problems.append(_p("44", "selected.html: the key under the matrix names %d columns, and the matrix "
                                 "heads %d; a number or a name disagrees" % (len(keyed44), len(heads44))))
    placed44 = {q["slug"] for side in ("primary", "supporting") for _i, _d, q in review_cards(side)}
    for r44 in LENSES:
        seen44 = set()
        for s44 in (r44.get("review_order") or []):
            t44["ordered"] += 1
            if s44 not in placed44:
                t44["wrong"] += 1
                problems.append(_p("44", "content/pieces.json: the %s lens orders %s, which the review map does not place"
                                         % (r44["id"], s44)))
            elif s44 in seen44:
                t44["wrong"] += 1
                problems.append(_p("44", "content/pieces.json: the %s lens orders %s twice" % (r44["id"], s44)))
            seen44.add(s44)

    # 45. the link-preview cards. build/cards.js draws them before the build
    # runs and records, for each card, the digest of every face it was set in
    # and, for a piece's card, the host it printed. A card is a picture, so
    # nothing here can read its text back: that record, written by the tool
    # that drew the card and never by hand, is the witness. Every card on disk
    # must be recorded as drawn from the font files this tree ships, and every
    # piece's card for the host of the site's own URL, so a site that moves, or
    # a face re-subset, without a redraw names every card it leaves behind. The
    # site's own card prints no address, so it records none. The host and the
    # digests are worked out here from the site's URL and the files' bytes,
    # not taken from the tool that wrote the record.
    _ran("45")
    t45 = T["cards"] = {"cards": 0, "recorded": 0, "host": 0, "font": 0, "unrecorded": 0, "art": 0, "art_wrong": 0}
    try:
        rec45 = json.load(open(os.path.join(OUT, "content", "cards.json"), encoding="utf-8"))
    except (OSError, ValueError):
        rec45 = {}
    cards45 = rec45.get("cards") if isinstance(rec45, dict) and isinstance(rec45.get("cards"), dict) else {}
    host45 = urllib.parse.urlparse(S["url"]).netloc
    face45 = {}
    for key45, file45 in (("font", "InterVariable-sub.woff2"), ("serif", "fonts/sourceserif4-chrome.woff2"),
                          ("italic", "fonts/sourceserif4-chrome-italic.woff2"),
                          ("mono", "fonts/ibmplexmono-chrome-500.woff2")):
        fp45 = os.path.join(OUT, file45)
        face45[key45] = (file45, hashlib.sha256(open(fp45, "rb").read()).hexdigest() if os.path.exists(fp45) else "")
    for slug45, png45 in [(p["slug"], "cards/%s.png" % p["slug"]) for p in P] + [("__site", "og-card.png")]:
        if not os.path.exists(os.path.join(OUT, png45)):
            if slug45 == "__site":
                problems.append(_p("45", "og-card.png: missing, and every page without a card of its own falls back to it"))
            continue
        t45["cards"] += 1
        r45 = cards45.get(slug45)
        if not isinstance(r45, dict):
            t45["unrecorded"] += 1
            problems.append(_p("45", "%s: content/cards.json holds no record of the host and faces it was drawn with; "
                                     "node build/cards.js redraws it" % png45))
            continue
        t45["recorded"] += 1
        if slug45 != "__site" and r45.get("host") != host45:
            t45["host"] += 1
            problems.append(_p("45", "%s: drawn for %s, and the site is at %s; node build/cards.js redraws it"
                                     % (png45, r45.get("host") or "no recorded host", host45)))
        # a card that shows its piece's drawing shows the one the page carries
        if r45.get("art"):
            page45 = open(os.path.join(OUT, slug45 + ".html"), encoding="utf-8").read() if os.path.exists(os.path.join(OUT, slug45 + ".html")) else ""
            t45["art"] += 1
            if r45["art"] not in [hashlib.sha256(m45.encode("utf-8")).hexdigest()
                                  for m45 in re.findall(r'<svg class="[a-z]+-svg".*?</svg>', page45, re.S)
                                  + re.findall(r'<script type="application/json" id="wd-data">(.*?)</script>', open(os.path.join(OUT, "index.html"), encoding="utf-8").read(), re.S)]:
                t45["art_wrong"] += 1
                problems.append(_p("45", "%s: shows a drawing its page no longer carries; node build/cards.js redraws it" % png45))
        wrong45 = [k for k in (("font", "serif", "italic", "mono") if slug45 == "__site" else ("font", "serif"))
                   if r45.get(k) != face45[k][1]]
        t45["font"] += bool(wrong45)
        for k45 in wrong45:
            problems.append(_p("45", "%s: set in a face whose digest is %s, not the shipped %s's %s; "
                                     "node build/cards.js redraws it"
                                     % (png45, (r45.get(k45) or "unrecorded")[:12], face45[k45][0], face45[k45][1][:12])))

    # 46. the desk. dollarama-desk.html prints figures read off the recorded
    # valuation, and carries a script the browser runs over them. Held here,
    # against content/valuation-output.json as it stands: the model embedded
    # in the page is the one build/desk.py reads from the record, cent for
    # cent; the page's own engine, read back out of the finished page and run
    # under node, returns every figure desk.parity() computes; the bridge the
    # desk derives from the lattice equals the bridge build/valuation.py
    # recorded on its own, order by order; every dollar figure the desk
    # shares with canadian-dcf-cca.html is printed there too, so a reader who
    # opens both reads one number; the workbook it links still labels the
    # cells the page tells a reader to change; and the numerals the reader
    # sees are exactly the ones a fresh render prints, so none was typed or
    # left stale. Without node the engine is not run and the check fails,
    # since a parity check that does not run holds nothing.
    t46 = T["desk"] = {"compared": 0, "bridge": 0, "shared": 0, "labels": 0, "numerals": 0, "wrong": 0}
    file46 = os.path.basename(desk_mod.OUT)
    if any(x["url"] == file46 for x in P):
        look("46", file46)

        def fail46(msg, page=file46):
            t46["wrong"] += 1
            problems.append(_p("46", page + ": " + msg))

        try:
            for part46 in desk_mod.stale():
                fail46(part46 + " is not what build/desk.py writes: run python3 build/desk.py, then this build")
        except (SystemExit, KeyError, TypeError) as e46:
            # as below: a record that has lost a field is refused here, and the
            # checks that name what was lost still run
            fail46("the page cannot be written again: %s%s" % ("no record of " if isinstance(e46, KeyError) else "", e46))

        text46 = open(os.path.join(OUT, file46), encoding="utf-8", errors="ignore").read() \
            if os.path.exists(os.path.join(OUT, file46)) else ""
        try:
            raw46 = desk_mod.load()
            want46 = desk_mod.model(raw46)
        except (SystemExit, OSError, ValueError, KeyError, TypeError) as e46:
            raw46 = want46 = None
            fail46("the recorded valuation cannot be read as a desk: %s" % e46)

        def nums46(t):
            mt = re.search(r'<main\b[^>]*\bid="main"[^>]*>(.*?)</main>', t, re.S)
            body = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", mt.group(1) if mt else "", flags=re.S | re.I)
            return sorted(re.findall(r"\d[\d,]*(?:\.\d+)?", html.unescape(re.sub(r"<[^>]+>", " ", body))))

        mm46 = re.search(r'<script type="application/json" id="desk-model">(.*?)</script>', text46, re.S)
        me46 = re.search(r'<script id="desk-engine">(.*?)</script>', text46, re.S)
        if not mm46 or not me46:
            fail46("carries no embedded model or no engine")
        if want46 is not None and mm46 and me46:
            try:
                got46 = json.loads(mm46.group(1))
            except ValueError:
                got46 = None
            if got46 != json.loads(json.dumps(want46)):
                fail46("the embedded model is not the one content/valuation-output.json records; run build/desk.py")
            node46 = shutil.which("node")
            if not node46:
                fail46("node is not on the path, so the engine was not run against the record")
            else:
                fd46, tmp46 = tempfile.mkstemp(suffix=".js")
                with os.fdopen(fd46, "w", encoding="utf-8") as fh:
                    fh.write(me46.group(1) + "\nprocess.stdout.write(JSON.stringify(DeskEngine.parity("
                             + json.dumps(want46) + ")));\n")
                try:
                    r46 = subprocess.run([node46, tmp46], capture_output=True, text=True, timeout=60)
                finally:
                    os.unlink(tmp46)
                try:
                    ran46 = json.loads(r46.stdout) if r46.returncode == 0 else None
                except ValueError:
                    ran46 = None
                if ran46 is None:
                    fail46("the engine did not run: %s" % ((r46.stderr or "").strip().splitlines() or ["no output"])[-1][:120])
                else:
                    ref46 = desk_mod.parity(want46)
                    t46["compared"] = desk_mod.leaves(ref46)
                    bad46 = []

                    def walk46(a, b, at):
                        if isinstance(a, dict):
                            for k in a:
                                walk46(a[k], b.get(k) if isinstance(b, dict) else None, at + "." + k)
                        elif isinstance(a, list):
                            for i, v in enumerate(a):
                                walk46(v, b[i] if isinstance(b, list) and i < len(b) else None, "%s[%d]" % (at, i))
                        elif a != b:
                            bad46.append("%s: engine %r, build %r" % (at, b, a))
                    walk46(ref46, ran46, "parity")
                    if bad46:
                        fail46("the engine disagrees with the build on %d of %d figures, first %s"
                               % (len(bad46), t46["compared"], bad46[0]))
        if want46 is not None:
            # the bridge, derived here from the lattice, against the one the
            # valuation computed and recorded by its own route
            sp46, rb46 = desk_mod.split(want46), desk_mod.recorded_bridge(raw46)
            pairs46 = [("the maintenance reading", want46["maintenance"]["cca"], rb46["from"]),
                       ("the expansion reading", want46["expansion"]["cca"], rb46["to"]),
                       ("the gap", sp46["total"], rb46["gap"]),
                       ("the growth share moved first", sp46["share2"], rb46["share2"]),
                       ("terminal growth moved second", sp46["growthN"], rb46["growthN"]),
                       ("terminal growth moved first", sp46["growth0"], rb46["growth0"]),
                       ("the growth share moved second", sp46["share3"], rb46["share3"]),
                       ("the growth share on average, in half-cents", sp46["share_x2"], 2 * rb46["share_avg"]),
                       ("terminal growth on average, in half-cents", sp46["growth_x2"], 2 * rb46["growth_avg"]),
                       ("the published-share adjustment", sp46["adj"], rb46["adj"])]
            t46["bridge"] = len(pairs46)
            for what46, mine46, theirs46 in pairs46:
                if mine46 != theirs46:
                    fail46("derives %s as %d cents from the lattice, and build/valuation.py recorded %d"
                           % (what46, mine46, theirs46))
            # one number on both pages
            sib46 = os.path.join(OUT, desk_mod.SIBLING)
            if os.path.exists(sib46):
                said46 = set(nums46(open(sib46, encoding="utf-8", errors="ignore").read()))
                shared46 = desk_mod.shared_figures(want46)
                t46["shared"] = len(shared46)
                for fig46 in shared46:
                    if fig46.lstrip("$") not in said46:
                        fail46("prints %s, which %s does not; one of the two pages is stale" % (fig46, desk_mod.SIBLING))
            else:
                fail46("names %s as its source, which does not exist" % desk_mod.SIBLING)
            # the workbook the page sends a reader to, and the cells it names
            wb46 = os.path.join(OUT, desk_mod.WORKBOOK)
            try:
                import zipfile
                with zipfile.ZipFile(wb46) as z46:
                    # the cell text, whether the workbook keeps it shared or inline
                    strings46 = html.unescape(" ".join(
                        z46.read(n46).decode("utf-8", "ignore") for n46 in z46.namelist()
                        if n46 == "xl/sharedStrings.xml" or n46.startswith("xl/worksheets/")))
                for lab46 in desk_mod.WORKBOOK_LABELS:
                    if lab46 in strings46:
                        t46["labels"] += 1
                    else:
                        fail46("tells a reader to change %r in %s, which no cell there is labelled"
                               % (lab46, desk_mod.WORKBOOK))
            except (OSError, KeyError, zipfile.BadZipFile):
                fail46("links %s, which is missing or is not a workbook" % desk_mod.WORKBOOK)
            # every numeral a reader sees is one a fresh render prints
            try:
                fresh46 = nums46(desk_mod.render(want46))
            except (SystemExit, KeyError) as e46:
                # a record that has lost a field is refused here, so that the
                # checks after this one still run and name what was lost
                fresh46 = None
                fail46("a fresh render refuses: %s%s" % ("no record of " if isinstance(e46, KeyError) else "", e46))
            if fresh46 is not None:
                # the surface beside the answer is Home's drawing, held to Home by check 80
                seen46 = nums46(opened_papers.strip(text46))
                t46["numerals"] = len(seen46)
                if seen46 != fresh46:
                    extra46 = sorted(set(seen46) - set(fresh46)) or sorted(set(fresh46) - set(seen46))
                    fail46("prints numerals a fresh render of the record does not (%s); run build/desk.py"
                           % ", ".join(extra46[:4] or ["a count differs"]))

    # 47. the Tax lens case. Every amount on would-you-sign.html is the
    # arithmetic of the fictional rows in content/sign-case.json: the module
    # that writes the page renders its region again here, and the page must
    # be that region byte for byte. A figure typed on the page, a row edited
    # in the content without the page being rewritten, an outcome put on the
    # page before the reader marks, or a form, box or line the page names
    # without a source it lists, is refused (the module raises on the last).
    # A role that names its evidence must name a listed piece that carries
    # the anchor, since the lens panel and the hire brief both open it there.
    import sign_case
    t47 = T["signcase"] = {"slips": 0, "rows": 0, "outcomes": 0, "sources": 0, "evidence": 0, "wrong": 0}
    look("47", sign_case.PAGE)
    try:
        f47 = sign_case.facts()
        t47["slips"], t47["rows"] = len(f47["env"]), len(f47["key"])
        t47["outcomes"], t47["sources"] = len(sign_case._outcomes(f47)), len(f47["sources"])
        why47 = sign_case.stale()
    except SystemExit as e47:
        why47 = str(e47)
    if why47:
        t47["wrong"] += 1
        problems.append(_p("47", sign_case.PAGE + ": " + why47))
    listed47 = {x["slug"]: x for x in P}
    for r47 in LENSES:
        ev47 = r47.get("evidence") or {}
        if not ev47:
            continue
        t47["evidence"] += 1
        hit47 = listed47.get(ev47.get("slug"))
        if not hit47:
            t47["wrong"] += 1
            problems.append(_p("47", "content/pieces.json: the %s lens names %s as its evidence, which is not a listed piece"
                                     % (r47["id"], ev47.get("slug"))))
            continue
        if (r47.get("pieces") or [None])[0] != hit47["slug"]:
            t47["wrong"] += 1
            problems.append(_p("47", "content/pieces.json: the %s lens names %s as its evidence and does not open with it"
                                     % (r47["id"], hit47["slug"])))
        path47 = os.path.join(OUT, hit47["url"])
        if ev47.get("anchor") and os.path.exists(path47):
            ids47 = set(re.findall(r'\bid="([^"]+)"', open(path47, encoding="utf-8", errors="ignore").read()))
            if ev47["anchor"] not in ids47:
                t47["wrong"] += 1
                problems.append(_p("47", "content/pieces.json: the %s lens opens %s at #%s, which the page does not carry"
                                         % (r47["id"], hit47["url"], ev47["anchor"])))

    # 58. Read the finished drawing independently. Check 47 alone would
    # accept a mistake shared by the page and the renderer that wrote it.
    t58 = T["tieout"] = {"labels": 0, "marks": 0, "wrong": 0}
    look("58", sign_case.PAGE)
    try:
        with open(os.path.join(OUT, sign_case.PAGE), encoding="utf-8") as fh58:
            t58.update(sign_case.check_figure(fh58.read(), sign_case.facts()))
    except (SystemExit, OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e58:
        t58["wrong"] += 1
        problems.append(_p("58", "%s: %s" % (sign_case.PAGE, e58)))

    # The standalone review owns its figures and the browser evaluator.
    # Check the published page here, before any source can overwrite evidence.
    import t1_review
    for cid, key, verify in (("60", "t1figures", t1_review.check_figures),
                             ("61", "t1cases", t1_review.check_cases)):
        look(cid, t1_review.PAGE)
        tally = T[key] = {"flags": 0, "sources": 0, "cases": 0, "wrong": 0}
        try:
            review = t1_review.load()
            flags = t1_review.active(review)
            tally.update(flags=len(flags), cases=len(review["cases"]),
                         sources=len({s["url"] for flag in flags for s in flag["sources"]}))
            verify(review)
        except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration,
                subprocess.SubprocessError) as exc:
            tally["wrong"] = 1
            problems.append(_p(cid, f"{t1_review.PAGE}: {exc}"))

    # 48. the link preview says what the site records. The site card is a
    # picture, so its words are held through the record build/cards.js wrote
    # when it drew them: they must be the lines preview_says() derives
    # from content/pieces.json, the name, the co-op term and the headline, so a
    # term or a headline that moves without a redraw is named. Each shell page that describes the person
    # (home, about, selected work) gives search and link previews one
    # description, the same in both tags, and it carries the availability and
    # the proof sentence exactly as derived.
    t48 = T["preview"] = {"cards": 0, "lines": 0, "pages": 0, "held": 0, "wrong": 0}
    says48 = preview_says()
    hire48 = preview_hire()
    rec48 = cards45.get("__site") if isinstance(cards45.get("__site"), dict) else None
    if rec48 is not None and os.path.exists(os.path.join(OUT, "og-card.png")):
        t48["cards"] += 1
        t48["lines"] = len([x for x in says48 if x])
        got48 = rec48.get("says")
        if got48 != says48:
            t48["wrong"] += 1
            problems.append(_p("48", "og-card.png: drawn saying %s, and the site now says %s; "
                                     "node build/cards.js redraws it"
                                     % (" | ".join(x for x in (got48 or []) if x) or "nothing recorded",
                                        " | ".join(x for x in says48 if x))))
    for f48 in ("index.html", "about.html", "selected.html"):
        look("48", f48)
        try:
            raw48 = open(os.path.join(OUT, f48), encoding="utf-8").read()
        except OSError:
            continue
        t48["pages"] += 1
        d48 = re.findall(r'<meta name="description" content="([^"]*)">', raw48)
        o48 = re.findall(r'<meta property="og:description" content="([^"]*)">', raw48)
        if len(d48) != 1 or len(o48) != 1 or d48 != o48:
            t48["wrong"] += 1
            problems.append(_p("48", "%s: carries %d description and %d og:description tags, and a link preview "
                                     "and a search result must read the same one" % (f48, len(d48), len(o48))))
            continue
        if hire48 and hire48 not in html.unescape(d48[0]):
            t48["wrong"] += 1
            problems.append(_p("48", "%s: its description does not say %r, which the site and the resume record"
                                     % (f48, hire48)))
            continue
        t48["held"] += 1

    # 49. the Audit lens case. Every amount on would-you-pass.html is the
    # arithmetic of the fictional journal content/journal-case.json seeds:
    # the module that writes the page generates the entries, draws the
    # sample and renders its region again here, and the page must be that
    # region byte for byte. A figure edited on the page, an outcome shown
    # before the reader marks, or a content edit without the page being
    # rewritten, is refused; so is content under which the sample no longer
    # finds the one entry in the wrong account.
    import journal_case
    t49 = T["journalcase"] = {"entries": 0, "picked": 0, "exceptions": 0, "outcomes": 0, "wrong": 0}
    file49 = journal_case.PAGE
    look("49", file49)
    try:
        f49 = journal_case.facts()
        t49["entries"], t49["picked"] = f49["N"], len(f49["sample"])
        t49["exceptions"] = sum(1 for r49 in f49["sample"] if r49["booked"] != r49["belongs"])
        t49["outcomes"] = len(journal_case._outcomes(f49))
        why49 = journal_case.stale()
        # the drawing a reader meets before marking may not give the answer:
        # it names no entry, and neither the vendor nor the amount of the one
        # in the wrong account
        fig49 = re.search(r'<figure class="wg".*?</figure>', open(os.path.join(OUT, file49), encoding="utf-8").read(), re.S)
        told49 = [w for w in (f49["ex"]["ref"], f49["ex"]["vendor"], journal_case.money(f49["a"]))
                  if fig49 and w in html.unescape(fig49.group(0))]
        if not why49 and not fig49:
            why49 = "the journal is no longer drawn"
        elif not why49 and told49:
            why49 = "its drawing says %r before the reader marks" % told49[0]
    except SystemExit as e49:
        why49 = str(e49)
    if why49:
        t49["wrong"] += 1
        problems.append(_p("49", file49 + ": " + why49))

    # 51. the opening plate on the valuation page. canadian-dcf-cca.html
    # opens on one scale that runs from the maintenance reading to the
    # expansion reading, with the close marked on it and both tax effects
    # drawn from the same origin. build/valuation_page.py holds the plate
    # when it writes the page; this holds the page as published, read back
    # here against content/valuation-output.json as it stands now, through
    # the module's own check_plate, which parses the finished plate rather
    # than asking the formatter that drew it. Every label must print the
    # recorded amount to the cent, in order, with no other text or number on
    # the plate; every bar and the close line must sit at its amount over
    # the gap; the bridge must close and each tax effect must equal its
    # reading less the same reading on book depreciation. A figure retyped
    # on the plate, a bar stretched, or a record that moves without the page
    # being written again is named.
    t51 = T["plate"] = {"values": 0, "marks": 0, "wrong": 0}
    file51 = "canadian-dcf-cca.html"
    look("51", file51)
    try:
        import valuation_page
        with open(os.path.join(OUT, file51), encoding="utf-8") as fh51:
            doc51 = fh51.read()
        with open(os.path.join(OUT, "content", "valuation-output.json"), encoding="utf-8") as fh51:
            out51 = json.load(fh51)
        t51["values"], t51["marks"] = valuation_page.check_plate(doc51, out51)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e51:
        t51["wrong"] += 1
        problems.append(_p("51", "%s: %s" % (file51, re.sub(r"^check 51: ", "", str(e51)))))

    # 55. the Crucible claim matrices. Each run page opens with a matrix of
    # its claims and the cockpit draws one strip per run, both written by
    # build/crucible_figures.py from the header of every claim card in the
    # docket. Held here: on each run, the cards number what "claims filed"
    # says, their verdicts and evidence tiers count to the "verdicts" and
    # "evidence tiers" cells, every claim the verdict rests on is a card, and
    # the cockpit's total and verdict counts are the run's own; and each page
    # carries exactly the matrix and strips those cards produce, so a card
    # whose verdict or tier moves, or a cell dropped from a matrix, is named.
    import crucible_figures
    t55 = T["crucible"] = {"runs": 0, "claims": 0, "basis": 0, "pages": 0, "wrong": 0}
    try:
        pages55 = crucible_figures.runs()
    except (OSError, IndexError) as e55:
        pages55 = []
        t55["wrong"] += 1
        problems.append(_p("55", "crucible-cockpit.html: its run table cannot be read: %s" % e55))
    for f55 in pages55:
        look("55", f55)
    if pages55:
        why55, tally55 = crucible_figures.stale()
        t55.update(tally55)
        t55["pages"] = len(pages55)
        for w55 in why55:
            t55["wrong"] += 1
            problems.append(_p("55", w55))

    # 56. the tool bench. Three practice tools share one set of controls and
    # each keeps its own measure, and what each one rests on is held here.
    # The IFRS 15 trainer: the standfirst that says what the bank covers, what
    # it was verified against and that judgment is not scored stands in the
    # masthead ahead of the tab list, outside any folded <details>, and no
    # rule in the page's own styles hides it at any width; the number it opens
    # with is the count of items in the embedded bank and the bank's own
    # item_count. The ECON 102 trainer: the spoken drill keeps one source per
    # row of its prompt table, in order, and every source it names by class
    # stands in the module that row cites. The Cockpit: the page links its own
    # manifest, the manifest starts at the page, every icon is the size the
    # manifest declares, the page registers the worker, and the worker the
    # build writes keeps the page, the manifest and every icon offline.
    t56 = T["bench"] = {"pages": 0, "standfirst": 0, "items": 0, "rows": 0, "sources": 0, "named": 0,
                        "icons": 0, "offline": 0, "wrong": 0}

    def _bad56(f, msg):
        t56["wrong"] += 1
        problems.append(_p("56", "%s: %s" % (f, msg)))

    _UNITS56 = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                "nineteen"]
    _TENS56 = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
               "eighty": 80, "ninety": 90}

    def _count_word56(w):
        w = w.lower()
        if w in _UNITS56:
            return _UNITS56.index(w)
        head, _, tail = w.partition("-")
        if head in _TENS56 and (not tail or tail in _UNITS56[1:10]):
            return _TENS56[head] + (_UNITS56.index(tail) if tail else 0)
        return None

    def _hides56(text):
        """The selectors in a page's own style blocks that hide the masthead or
        its standfirst, at any width."""
        out = []
        for css in re.findall(r"<style\b[^>]*>(.*?)</style>", text, re.S | re.I):
            css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
            for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
                if not re.search(r"display\s*:\s*none|visibility\s*:\s*hidden|content-visibility\s*:\s*hidden",
                                 body, re.I):
                    continue
                for part in sel.split(","):
                    if re.search(r"\.sub\b|\.masthead(?![\w-])", part):
                        out.append(part.strip())
        return out

    def _top_level56(src):
        """The entries of a JavaScript array literal's body, split on the
        commas that stand outside brackets and strings."""
        items, depth, cur, quote, i = [], 0, "", None, 0
        while i < len(src):
            ch = src[i]
            if quote:
                cur += ch
                if ch == "\\" and i + 1 < len(src):
                    cur += src[i + 1]; i += 2; continue
                if ch == quote:
                    quote = None
            elif ch in "'\"`":
                quote = ch; cur += ch
            elif ch in "([{":
                depth += 1; cur += ch
            elif ch in ")]}":
                depth -= 1; cur += ch
            elif ch == "," and depth == 0:
                items.append(cur.strip()); cur = ""
            else:
                cur += ch
            i += 1
        if cur.strip():
            items.append(cur.strip())
        return items

    def _read56(f):
        look("56", f)
        try:
            text = open(os.path.join(OUT, f), encoding="utf-8").read()
        except OSError:
            _bad56(f, "missing, and the tool bench lists it")
            return None
        t56["pages"] += 1
        return text

    # the IFRS 15 trainer's standfirst
    f56 = "ifrs15-judgment-trainer.html"
    raw56 = _read56(f56)
    if raw56 is not None:
        head56 = re.search(r'<header class="masthead">(.*?)</header>', raw56, re.S)
        tabs56 = raw56.find('role="tablist"')
        subs56 = list(re.finditer(r'<p class="sub"([^>]*)>(.*?)</p>', raw56, re.S))
        if not head56:
            _bad56(f56, "has no masthead for the standfirst to stand in")
        elif len(subs56) != 1:
            _bad56(f56, "carries %d standfirsts, and the masthead holds one" % len(subs56))
        else:
            m56 = subs56[0]
            words56 = re.sub(r"<[^>]+>", "", m56.group(2)).strip()
            before56 = raw56[head56.start(1):m56.start()]
            folded56 = len(re.findall(r"<details\b", before56)) - len(re.findall(r"</details>", before56))
            if not (head56.start(1) <= m56.start() < head56.end(1)):
                _bad56(f56, "the standfirst stands outside the masthead")
            elif tabs56 < 0 or m56.start() > tabs56:
                _bad56(f56, "the standfirst stands after the tab list, so the drill opens before a reader is told what it covers")
            elif folded56 > 0:
                _bad56(f56, "the standfirst is folded inside a <details>, so a reader sees a question before what the bank is and that judgment is not scored")
            elif re.search(r"\b(hidden|aria-hidden)\b", m56.group(1)):
                _bad56(f56, "the standfirst carries %s and is not shown" % m56.group(1).strip())
            elif _hides56(raw56):
                _bad56(f56, "the page's own styles hide the standfirst with %s" % ", ".join(_hides56(raw56)))
            elif "deliberately not scored" not in words56:
                _bad56(f56, "the standfirst no longer says the judgment calls are deliberately not scored")
            else:
                bank56 = re.search(r'<script id="bank" type="application/json">(.*?)</script>', raw56, re.S)
                try:
                    data56 = json.loads(bank56.group(1)) if bank56 else None
                except ValueError:
                    data56 = None
                n56 = _count_word56(words56.split()[0]) if words56 else None
                if data56 is None:
                    _bad56(f56, "the embedded item bank cannot be read")
                elif n56 is None:
                    _bad56(f56, "the standfirst does not open with the count of items")
                elif not (n56 == len(data56.get("items") or []) == (data56.get("meta") or {}).get("item_count")):
                    _bad56(f56, "the standfirst counts %d items, the bank holds %d and its meta says %s"
                                % (n56, len(data56.get("items") or []), (data56.get("meta") or {}).get("item_count")))
                else:
                    t56["standfirst"] += 1
                    t56["items"] = n56

    # the ECON 102 trainer's spoken drill
    f56 = "econ102-exam-trainer.html"
    raw56 = _read56(f56)
    if raw56 is not None:
        sec56 = {m.group(1): m.start() for m in re.finditer(r'<section class="mod" id="(\w+)">', raw56)}
        drill56 = re.search(r'<section class="mod" id="drill">.*?<tbody>(.*?)</tbody>', raw56, re.S)
        rows56 = re.findall(r"<tr><td>.*?</td><td class=\"m\">(\d+)</td></tr>", drill56.group(1)) if drill56 else []
        arr56 = re.search(r"const prompts=\[(.*?)\n  \];", raw56, re.S)
        t56["rows"] = len(rows56)
        if not rows56:
            _bad56(f56, "the final drill has no prompt rows")
        elif not arr56:
            _bad56(f56, "the spoken drill names no source for its prompts")
        else:
            srcs56 = _top_level56(arr56.group(1))
            t56["sources"] = len(srcs56)
            if len(srcs56) != len(rows56):
                _bad56(f56, "the spoken drill names %d sources for %d prompt rows, and each row needs its own"
                            % (len(srcs56), len(rows56)))
            for i56, (mod56, src56) in enumerate(zip(rows56, srcs56), 1):
                key56 = "m" + mod56
                if key56 not in sec56:
                    _bad56(f56, "prompt row %d cites module %s, which the page does not carry" % (i56, mod56))
                    continue
                ends56 = sorted(v for v in sec56.values() if v > sec56[key56]) + [len(raw56)]
                body56 = raw56[sec56[key56]:ends56[0]]
                lit56 = re.fullmatch(r"'(\.[\w-]+)'", src56)
                if lit56:
                    if not re.search(r'class="(?:[^"]*\s)?%s(?:\s[^"]*)?"' % re.escape(lit56.group(1)[1:]), body56):
                        _bad56(f56, "prompt row %d cites module %s, and its source %s is not in that module"
                                    % (i56, mod56, lit56.group(1)))
                        continue
                    t56["named"] += 1
                else:
                    other56 = set(re.findall(r"\$\('(m\d+)'\)", src56)) - {key56}
                    if other56:
                        _bad56(f56, "prompt row %d cites module %s, and its source reads %s"
                                    % (i56, mod56, ", ".join(sorted(other56))))

    # the Cockpit's offline copy
    f56 = "daily-learning-cockpit.html"
    man56 = "daily-learning-cockpit.webmanifest"
    raw56 = _read56(f56)
    if raw56 is not None:
        links56 = re.findall(r'<link rel="manifest" href="([^"]+)">', raw56)
        try:
            mdata56 = json.load(open(os.path.join(OUT, man56), encoding="utf-8"))
        except (OSError, ValueError):
            mdata56 = None
        try:
            sw56 = open(os.path.join(OUT, "sw.js"), encoding="utf-8").read()
        except OSError:
            sw56 = ""
        if links56 != [man56]:
            _bad56(f56, "links the manifest%s %s, not its own %s"
                        % ("s" if len(links56) != 1 else "", ", ".join(links56) or "nothing", man56))
        elif mdata56 is None:
            _bad56(man56, "cannot be read, and the Cockpit installs from it")
        elif re.sub(r"^\./", "", mdata56.get("start_url") or "") != f56:
            _bad56(man56, "starts at %s, not the Cockpit" % mdata56.get("start_url"))
        elif "serviceWorker.register(" not in raw56:
            _bad56(f56, "registers no worker, so nothing keeps it offline")
        else:
            keep56 = [f56, man56]
            for icon56 in mdata56.get("icons") or []:
                src56 = icon56.get("src") or ""
                keep56.append(src56)
                size56 = _png_size(os.path.join(OUT, src56)) if os.path.exists(os.path.join(OUT, src56)) else None
                want56 = icon56.get("sizes") or ""
                if not size56 or "%dx%d" % tuple(size56) != want56:
                    _bad56(man56, "declares %s at %s, and the file is %s"
                                  % (src56, want56, "%dx%d" % tuple(size56) if size56 else "not a PNG here"))
                    continue
                t56["icons"] += 1
            for k56 in keep56:
                if '"%s"' % k56 not in sw56:
                    _bad56(f56, "the worker the build writes does not keep %s offline" % k56)
                else:
                    t56["offline"] += 1

    # 63, 64 and 65. three pieces computed from their inputs. Every figure on
    # potter-ledger.html, chip-ledger.html and disappearing-exception.html is
    # an input in the piece's content file or the arithmetic of those inputs:
    # the module that writes each page renders its region again here, and the
    # page must be that region byte for byte. The modules refuse, by name,
    # inputs under which the page would say something untrue: spending that
    # no longer adds to its total, a quarter that does not add to its net
    # income, a margin series that parts from the quarter it ends on, a file
    # in which early rounding hides nothing, or a source cited and not
    # listed. Check 65 also holds the price lines the reader can download to
    # the file the seed generates.
    import potter_ledger, chip_ledger, exception_case
    t63 = T["potterledger"] = {"cards": 0, "sources": 0, "wrong": 0}
    t64 = T["chipledger"] = {"claims": 0, "held": 0, "part": 0, "failed": 0, "quarters": 0, "sources": 0, "wrong": 0}
    t65 = T["exceptioncase"] = {"products": 0, "lines": 0, "methods": 0, "hidden": 0, "wrong": 0}
    for cid63, mod63 in (("63", potter_ledger), ("64", chip_ledger), ("65", exception_case)):
        look(cid63, mod63.PAGE)
        tally63 = {"63": t63, "64": t64, "65": t65}[cid63]
        try:
            f63 = mod63.facts()
            if cid63 == "63":
                t63["cards"], t63["sources"] = mod63.count(f63), len(f63["d"]["sources"])
            elif cid63 == "64":
                said63 = [c63[0] for c63 in mod63._claims(f63)]
                t64["claims"], t64["held"] = len(said63), said63.count("ok")
                t64["part"], t64["failed"] = said63.count("part"), said63.count("no")
                t64["quarters"] = sum(len(s63) for s63 in f63["d"]["margins"].values())
                t64["sources"] = len(f63["d"]["sources"])
            else:
                t65["products"], t65["lines"] = len(f63["P"]), f63["lines"]
                t65["methods"], t65["hidden"] = len(f63["res"]), len(f63["lost"])
            why63 = mod63.stale()
        except (SystemExit, KeyError, TypeError, ValueError, ZeroDivisionError) as e63:
            why63 = "its content no longer computes: %s" % e63
        if why63:
            tally63["wrong"] += 1
            problems.append(_p(cid63, mod63.PAGE + ": " + why63))

    # Check 65 also holds the home page's demonstration, from the downloadable
    # file and not from the module that drew it: both totals and counts, the
    # tiles marked at rest, and every average and amount in the payload.
    if t65["wrong"] == 0:
        look("65", "index.html")
        for why65 in _inventory_demo():
            t65["wrong"] += 1
            problems.append(_p("65", "index.html: " + why65))
        t65["demo"] = 2

    # 50. the Atlas draws only links the corpus records. The chords a reader
    # can see are read from the payload atlas.html carries (afacts.lk), and
    # that payload must be, as a set, in count and in direction, the links
    # atlas_mod.edges() harvests again here from the documents' prose. The
    # "Cites / Cited by" lines the index prints under each document, which
    # are what a page with no JavaScript shows, are held to the same harvest.
    # In atlas.js, a chord is drawn from one place only, the attended
    # document's own lk, and lk is filled in one place only, the harvest of
    # FACTS.lk; any other call or push is refused, because it could draw a
    # string the corpus does not hold.
    t50 = T["chords"] = {"recorded": 0, "drawable": 0, "lines": 0, "calls": 0, "pushes": 0, "wrong": 0}
    look("50", "atlas.html")
    apath50 = os.path.join(OUT, "atlas.html")
    jpath50 = os.path.join(OUT, "atlas.js")

    def fail50(msg):
        t50["wrong"] += 1
        problems.append(_p("50", msg))

    want50 = [tuple(e) for e in atlas_mod.edges(OUT, P)]
    t50["recorded"] = len(want50)
    if os.path.exists(apath50):
        atext50 = open(apath50, encoding="utf-8", errors="ignore").read()
        m50 = re.search(r'<script type="application/json" id="afacts">(.*?)</script>', atext50, re.S)
        try:
            lk50 = [tuple(e) for e in json.loads(m50.group(1).replace("<\\/", "</")).get("lk", [])] if m50 else None
        except (ValueError, TypeError):
            lk50 = None
        if lk50 is None:
            fail50("atlas.html: the chord payload (afacts.lk) is missing or unreadable")
        else:
            t50["drawable"] = len(lk50)
            if len(lk50) != len(set(lk50)):
                fail50("atlas.html: the chord payload lists a link twice")
            if len(lk50) != len(want50) or set(lk50) != set(want50):
                gone50 = sorted(set(want50) - set(lk50))
                more50 = sorted(set(lk50) - set(want50))
                fail50("atlas.html: %d chords drawable of %d recorded links; %s"
                       % (len(lk50), len(want50), "; ".join(
                           ["missing %s -> %s" % e for e in gone50[:2]] +
                           ["not recorded %s -> %s" % e for e in more50[:2]]) or "a count differs"))
        # the index's own lines, document by document
        url_slug50 = {r["u"]: r["s"] for r in (ATLAS.get("regions") or [])}
        got50 = set()
        for sm in re.finditer(r'<section class="areg" data-s="([^"]+)".*?</section>', atext50, re.S):
            slug50 = sm.group(1)
            lm = re.search(r'<p class="areg-x">(.*?)</p>', sm.group(0), re.S)
            if not lm:
                continue
            t50["lines"] += 1
            for kind50, part50 in re.findall(r'<span class="areg-x([cb])">(.*?)</span>', lm.group(1), re.S):
                for href50 in re.findall(r'<a href="([^"]+)"', part50):
                    other50 = url_slug50.get(href50)
                    if not other50:
                        fail50("atlas.html: %s's link line names %s, which is not a placed document" % (slug50, href50))
                        continue
                    got50.add((slug50, other50) if kind50 == "c" else (other50, slug50))
        if got50 != set(want50):
            fail50("atlas.html: the index's Cites and Cited by lines hold %d links and the documents record %d%s"
                   % (len(got50), len(want50), "".join(
                       "; %s %s -> %s" % (w, a, b) for w, (a, b) in
                       ([("missing", e) for e in sorted(set(want50) - got50)[:1]] +
                        [("not recorded", e) for e in sorted(got50 - set(want50))[:1]]))))
    if os.path.exists(jpath50):
        js50 = open(jpath50, encoding="utf-8").read()
        calls50 = [m.start() for m in re.finditer(r"(?<![\w.])drawChord\s*\(", js50)
                   if not js50[max(0, m.start() - 9):m.start()].endswith("function ")]
        t50["calls"] = len(calls50)
        sanctioned50 = re.search(r"var (\w+) = att\.lk\[(\w+)\];\s*drawChord\(att, \1\.g, \1\.out, \1\.into\);", js50)
        lens50 = re.search(r"var (\w+) = g\.lk\[(\w+)\];\s*drawChord\(g, \1\.g, \1\.out, \1\.into\);", js50)
        allowed50 = []
        if sanctioned50:
            allowed50.append(sanctioned50.start() + sanctioned50.group(0).index("drawChord"))
        if lens50:
            allowed50.append(lens50.start() + lens50.group(0).index("drawChord"))
        if not sanctioned50 or not lens50 or sorted(calls50) != sorted(allowed50):
            fail50("atlas.js: drawChord( is called %d time(s); the allowed calls draw the attended document's own lk and the carried role's lk, both harvested from FACTS.lk"
                   % len(calls50))
        hs50 = js50.find("(FACTS.lk || []).forEach(function (e) {")
        he50 = js50.find("\n  });", hs50) if hs50 >= 0 else -1
        if hs50 < 0 or he50 < 0:
            fail50("atlas.js: the harvest of FACTS.lk into each document's lk is not where the check reads it")
        else:
            pushes50 = [m.start() for m in re.finditer(r"\.lk\s*\.\s*(?:push|unshift|splice)\s*\(", js50)]
            t50["pushes"] = len(pushes50)
            stray50 = [x for x in pushes50 if not (hs50 < x < he50)]
            if stray50:
                fail50("atlas.js: a document's lk is added to outside the FACTS.lk harvest (%d place%s), so a chord could be drawn that no document records"
                       % (len(stray50), "" if len(stray50) == 1 else "s"))
            for am in re.finditer(r"\.lk\s*=(?!=)\s*([^;]*);", js50):
                if am.group(1).strip() not in ("[]", "{}"):
                    fail50("atlas.js: a document's lk is assigned (%s) rather than harvested" % am.group(1).strip()[:40])

    # 57. the research shelf's openings agree with their pages. Three pieces
    # open on a plate that build/shelf_openings.py writes from the page's own
    # text: Predictive History's two rates and their intervals from its rail,
    # with the finding sentence naming the subject the page introduces; Five
    # Shall's paragraphs 10 to 14 from their verbatim extracts, and A4 and A8
    # from section 00; Zakaria's cells from each claim's reference and verdict
    # chip. Here each plate is written again from its page as it now stands,
    # and the page must already carry that plate byte for byte. A plate edited
    # by hand, a source sentence edited without the plate being rewritten, or
    # a page whose own statements the plate would have to contradict (a rate
    # outside its interval, intervals that overlap, a requirement paragraph
    # that names a percentage, verdict chips that no longer add to the
    # printed tally) is refused.
    import shelf_openings
    t57 = T["shelf"] = {"plates": 0, "current": 0, "stale": 0, "refused": 0}
    for f57 in shelf_openings.PLATES:
        look("57", f57)
        try:
            raw57 = open(os.path.join(OUT, f57), encoding="utf-8").read()
        except OSError:
            t57["refused"] += 1
            problems.append(_p("57", "%s: missing, and the shelf opens it on a plate" % f57))
            continue
        t57["plates"] += 1
        try:
            want57 = shelf_openings.render(f57, raw57)
        except shelf_openings.Refused as e57:
            t57["refused"] += 1
            problems.append(_p("57", "%s: refused, %s" % (f57, e57)))
            continue
        if want57 != raw57:
            t57["stale"] += 1
            problems.append(_p("57", "%s: the opening plate is not the one its page's own text writes; "
                                     "python3 build/shelf_openings.py rewrites it" % f57))
            continue
        t57["current"] += 1

    # 52. the first screens of the core five. Their drawings are read back off
    # the pages against the records they stand for: the Work profile against
    # content/pieces.json and the measured counts, the Atlas labels' strokes
    # against their place in the sequence, the titles in the print on
    # About against the placement, and the register that opens Notes against
    # the register's own summary and the falsifications on record.
    # And the beacons over the home sphere link what the lens says they do.
    # Read off index.html as written: for every role in content/pieces.json,
    # its set carries the role's first pieces less the one its own exhibit
    # draws, in the role's order, each named for the piece it opens; the layer
    # stands outside the canvas's box, which is hidden from assistive
    # technology, so the links can be reached; and no set stands for a role
    # the content does not declare. With no roles there is no layer.
    t52 = T["core"] = {"roles": 0, "links": 0, "wrong": 0}
    look("52", "index.html")

    def fail52(message):
        t52["wrong"] += 1
        problems.append(_p("52", "index.html: " + message))

    ip52 = os.path.join(OUT, "index.html")
    it52 = open(ip52, encoding="utf-8").read() if os.path.exists(ip52) else ""
    sets52 = {m.group(1): m.group(2) for m in
              re.finditer(r'<div class="bcn-set" data-lens="([^"]*)" hidden>(.*?)</div>', it52, re.S)}
    own52 = dict(re.findall(r'<section class="exhibit" id="[^"]*" data-role="([^"]*)" data-url="([^"]*)"', it52))
    n_sets52 = len(re.findall(r'class="bcn-set"', it52))
    host52 = re.search(r'<div class="tease-globe hero-globe" id="atlasmini"[^>]*>(.*?)</div>', it52, re.S)
    if host52 and "bcn" in host52.group(1):
        fail52("the beacons stand inside the sphere's box, which is hidden from assistive technology")
    if LENSES and 'id="atlasmini-bcn"' not in it52:
        fail52("the lens declares roles and the sphere carries no beacon layer")
    if not LENSES and 'id="atlasmini-bcn"' in it52:
        fail52("no role is declared and the sphere still carries beacons")
    if n_sets52 != len(sets52):
        fail52("a beacon set is written in a form this check cannot read")
    want_ids52 = {r["id"] for r in LENSES}
    for rid in sorted(set(sets52) - want_ids52):
        fail52(f"carries beacons for {rid!r}, which is not a declared role")
    for r in LENSES:
        t52["roles"] += 1
        ps52 = lens_pieces(r)
        want52 = [p for p in ps52[:LENS_FLAGSHIPS + 1] if p["url"] != own52.get(r["id"])][:LENS_FLAGSHIPS - 1]
        body52 = sets52.get(r["id"])
        if body52 is None:
            fail52(f"the {r['id']} role has no beacons over the sphere")
        else:
            links52 = re.findall(r'<a class="bcn" href="([^"]*)">([^<]*)</a>', body52)
            if len(re.findall(r"<a\b", body52)) != len(links52):
                fail52(f"a {r['id']} beacon is written in a form this check cannot read")
            t52["links"] += len(links52)
            got52 = [html.unescape(h) for h, _ in links52]
            if got52 != [p["url"] for p in want52]:
                fail52(f"the {r['id']} beacons link {', '.join(got52) or 'nothing'}, and the role's first "
                       f"pieces are {', '.join(p['url'] for p in want52)}")
            for (_, text52), p52 in zip(links52, want52):
                if html.unescape(text52) not in (p52["t"], p52["s"]):
                    fail52(f"the {r['id']} beacon for {p52['url']} is not named for the piece it opens")

    # The first screens. Each drawing is recomputed here from the records,
    # without the functions that drew it, and read back off the page.
    for k52 in ("marks", "origins", "plates", "north", "registers"):
        t52.setdefault(k52, 0)

    def page52(f):
        look("52", f)
        p = os.path.join(OUT, f)
        return open(p, encoding="utf-8").read() if os.path.exists(p) else ""

    # Work: one mark per piece, origin by origin in shelf order, each bar its
    # measured words over the corpus's longest piece, at a common height.
    lib52 = page52("library.html")
    prof52 = re.search(r'<figure class="oprof" id="profile">(.*?)</figure>', lib52, re.S)
    top52 = max((p["words"] for p in P), default=0) or 1
    want_rows52 = [(s, [p for p in P if p["surface"] == s]) for s in ("independent", "course", "personal")]
    want_rows52 = [(s, ps) for s, ps in want_rows52 if ps]
    rows52 = re.findall(r'<div class="op-row op-(\w+)">(.*?)</div>', prof52.group(1), re.S) if prof52 else []

    def failp52(msg):
        t52["wrong"] += 1
        problems.append(_p("52", "library.html: the profile " + msg))
    if not prof52:
        failp52("is missing from the page")
    if [s for s, _ in rows52] != [s for s, _ in want_rows52]:
        failp52("draws the origins %s, and the content has %s" % (
            ", ".join(s for s, _ in rows52) or "none", ", ".join(s for s, _ in want_rows52)))
    for (s52, body52), (_, ps52) in zip(rows52, want_rows52):
        t52["origins"] += 1
        g52 = re.findall(r'<g data-slug="([^"]*)" data-w="(\d+)"><title>[^<]*</title>'
                         r'<rect class="op-tick" x="([\d.]+)"[^>]*/><rect class="op-bar" x="([\d.]+)" y="([\d.]+)" '
                         r'width="[\d.]+" height="([\d.]+)"/></g>', body52)
        if len(re.findall(r"<g\b", body52)) != len(g52):
            failp52("draws a %s mark in a form this check cannot read" % s52)
        t52["marks"] += len(g52)
        got52 = [html.unescape(x[0]) for x in g52]
        if got52 != [p["slug"] for p in ps52]:
            failp52("draws %d %s marks, and the shelf holds %d pieces in another order or number"
                    % (len(got52), s52, len(ps52)) if len(got52) != len(ps52)
                    else "orders the %s marks differently from the shelf" % s52)
        for k, (g, p) in enumerate(zip(g52, ps52)):
            slug52, w52, xt52, xb52, y52, h52 = g
            want_h = 40 * p["words"] / top52
            if int(w52) != p["words"]:
                failp52("carries %s words for %s, and it measures %d" % (w52, p["slug"], p["words"]))
            if abs(float(h52) - want_h) > 0.011 or abs(float(y52) + float(h52) - 40) > 0.011:
                failp52("draws %s at %s of the full height, and its words put it at %.2f" % (p["slug"], h52, want_h))
            if float(xt52) != k * 10 or float(xb52) != k * 10:
                failp52("sets %s out of its place in shelf order" % p["slug"])
        c52 = re.search(r'<span class="op-c">(\d+)</span>', body52)
        if not c52 or int(c52.group(1)) != len(ps52):
            failp52("counts %s for %s, and the shelf holds %d" % (c52.group(1) if c52 else "nothing", s52, len(ps52)))

    # Atlas: each label's strokes, one per label, filled up to its own place.
    at52 = page52("atlas.html")
    plates52 = re.findall(r'<article class="plate" id="label-(\d+)" data-stage="(\w+)"[^>]*>\s*'
                          r'<p class="plate-n"><b>(\d+)</b> <span>/ (\d+)</span>'
                          r'(?:<span class="plate-prog" aria-hidden="true">(.*?)</span>)?</p>', at52)
    if len(plates52) != len(re.findall(r'<article class="plate"', at52)) or not plates52:
        t52["wrong"] += 1
        problems.append(_p("52", "atlas.html: a label's place in the sequence is written in a form this check cannot read"))
    for lid52, _, b52, of52, prog52 in plates52:
        t52["plates"] += 1
        marks52 = re.findall(r'<i( class="on")?></i>', prog52 or "")
        on52 = [bool(m) for m in marks52]
        want52 = [k <= int(lid52) for k in range(1, len(plates52) + 1)]
        if int(b52) != int(lid52) or int(of52) != len(plates52) or on52 != want52:
            t52["wrong"] += 1
            problems.append(_p("52", "atlas.html: label %s shows its place as %s of %s with %d of %d strokes filled, "
                                     "and it is %s of %d" % (lid52, b52, of52, sum(on52), len(on52), lid52, len(plates52))))

    # About: the print holds every piece's title once and once only, each on a
    # link to its own piece, and draws no title that is not a piece's.
    ab52 = page52("about.html")
    fp52 = re.search(r'<svg class="tpr".*?</svg>', ab52, re.S)
    got_n52 = sorted((html.unescape(t), html.unescape(u), k) for u, k, t in re.findall(
        r'<a href="([^"]*)" class="tpr-(\w+)" tabindex="-1"><text><textPath [^>]*>([^<]*)</textPath></text></a>', fp52.group(0) if fp52 else ""))
    kind52 = {"independent": "ind", "personal": "per", "course": "cou"}
    want_n52 = sorted((p["t"], p["url"], kind52[p["surface"]]) for p in P)
    t52["titles"] = len(got_n52)
    if got_n52 != want_n52:
        t52["wrong"] += 1
        off52 = [t for t, _u, _k in set(want_n52) ^ set(got_n52)]
        problems.append(_p("52", "about.html: the print sets %d titles and there are %d pieces; it differs at %s"
                                 % (len(got_n52), len(want_n52), ", ".join(sorted(set(off52))[:3]) or "a title set twice")))
    # the print a phone is given has one stroke for each piece, of its own kind
    rings52 = re.search(r'<div class="print" id="print">.*?</div>', ab52, re.S)
    got_k52 = sorted((s, k) for k, s in re.findall(r'<path class="fpb-s fpk-(\w+)" data-s="([^"]+)"', rings52.group(0) if rings52 else ""))
    want_k52 = sorted((p["url"].split("#")[0].split(".html")[0], kind52[p["surface"]]) for p in P)
    if got_k52 != want_k52:
        t52["wrong"] += 1
        problems.append(_p("52", "about.html: the print without letters has %d strokes of the right kind for %d pieces" % (len(set(got_k52) & set(want_k52)), len(P))))
    if len(re.findall(r"<textPath", fp52.group(0) if fp52 else "")) != len(got_n52):
        t52["wrong"] += 1
        problems.append(_p("52", "about.html: the print carries text this check cannot read"))
    # letters past the end of their line are not drawn: every title's line,
    # measured here from its own path, is at least as long as the title is set
    runs52 = {}
    for i52, d52 in re.findall(r'<path id="(tpr\d+)" d="([^"]*)"', fp52.group(0) if fp52 else ""):
        at52, long52 = None, 0.0
        for op52, args52 in re.findall(r"([MQL])([-\d. ]+)", d52):
            v52 = [float(x) for x in args52.split()]
            if op52 == "M":
                at52 = tuple(v52)
                continue
            c52, e52 = (tuple(v52[:2]), tuple(v52[2:])) if op52 == "Q" else (at52, tuple(v52))
            was52 = at52
            for k52 in range(1, 25):
                u52 = k52 / 24.0
                q52 = tuple((1 - u52) ** 2 * at52[n] + 2 * u52 * (1 - u52) * c52[n] + u52 ** 2 * e52[n] for n in (0, 1)) \
                    if op52 == "Q" else tuple(at52[n] + u52 * (e52[n] - at52[n]) for n in (0, 1))
                long52 += math.dist(was52, q52)
                was52 = q52
            at52 = e52
        runs52[i52] = long52
    cut52 = [html.unescape(t) for i52, n52, t in re.findall(r'<textPath href="#(tpr\d+)" textLength="([\d.]+)">([^<]*)<',
                                                           fp52.group(0) if fp52 else "")
             if runs52.get(i52, 0.0) < float(n52) + 0.5]
    if cut52:
        t52["wrong"] += 1
        problems.append(_p("52", "about.html: the print cuts %d titles short: %s" % (len(cut52), ", ".join(cut52[:3]))))

    # Notes: the register's results over their denominators, one stroke each.
    co52 = page52("colophon.html")
    reg52 = re.search(r'<aside class="register-top"[^>]*>(.*?)</aside>', co52, re.S)
    rrows52 = re.findall(r'<p class="rg-n">([^<]*)</p>\s*<p class="rg-v"><b>(\d+)</b> <span>/ (\d+)</span></p>\s*'
                         r'<a class="rg-a" href="([^"]*)">.*?</a>\s*<span class="rg-s" aria-hidden="true">(.*?)</span>',
                         reg52.group(1) if reg52 else "", re.S)
    neg52 = claims.negatives_state(OUT)
    want_r52 = []
    sent52 = re.search(r"This build: (\d+) claims, (\d+) held", co52)
    if sent52:
        want_r52.append(("Claims", int(sent52.group(2)), int(sent52.group(1)), "controls.html#register"))
    for name52, cases52 in (("Build cases", [c for cs in neg52["build"].values() for c in cs]),
                            ("Browser cases", [c for cs in neg52["runtime"].values() for c in cs])):
        want_r52.append((name52, sum(1 for c in cases52 if c.get("current") and c.get("caught")), len(cases52),
                         "controls.html#falsifications"))

    def failr52(msg):
        t52["wrong"] += 1
        problems.append(_p("52", "colophon.html: the register " + msg))
    if not reg52:
        failr52("is missing from the opening screen")
    if [r[0] for r in rrows52] != [w[0] for w in want_r52]:
        failr52("prints the rows %s, and the records give %s" % (", ".join(r[0] for r in rrows52) or "none",
                                                                ", ".join(w[0] for w in want_r52)))
    for (n52, g52, o52, h52, st52), (wn52, wg52, wo52, wh52) in zip(rrows52, want_r52):
        t52["registers"] += 1
        filled52 = len(re.findall(r"<i></i>", st52)); open52 = len(re.findall(r'<i class="o"></i>', st52))
        if (int(g52), int(o52)) != (wg52, wo52):
            failr52("prints %s at %s of %s, and the records give %d of %d" % (n52, g52, o52, wg52, wo52))
        if (filled52, open52) != (wg52, wo52 - wg52):
            failr52("draws %s with %d filled and %d open strokes, and the records give %d and %d"
                    % (n52, filled52, open52, wg52, wo52 - wg52))
        if h52 != wh52:
            failr52("links %s to %s, not to %s" % (n52, h52, wh52))

    # 62. Read the role sources and links the browser actually receives.
    t62 = T["carried_roles"] = {"pages": 0, "links": 0, "sources": 0, "wrong": 0}
    declared62 = {r["id"]: r["label"] for r in LENSES}
    expected62 = {r["id"]: [p["url"] for p in lens_pieces(r)] for r in LENSES}
    routed62 = {url for urls in expected62.values() for url in urls}
    routed62.update(p["url"] for p in featured_pieces()[:HOME_ROWS])

    def fail62(page, message):
        t62["wrong"] += 1
        problems.append(_p("62", page + ": " + message))

    class RoleReader62(HTMLParser):
        def __init__(self, page):
            super().__init__(convert_charrefs=True)
            self.page, self.resume, self.canadian, self.template = page, False, False, 0
            self.first = None
            self.hire_data = False

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "nav" and a.get("id") == "__rb-hire" and "data-hire-roles" in a:
                self.hire_data = True
                t62["sources"] += 1
                try:
                    roles = json.loads(a["data-hire-roles"])
                except (ValueError, TypeError):
                    roles = None
                if roles != declared62:
                    fail62(self.page, "hiring role data differs from declared roles")
            radio = tag == "input" and a.get("name") == "lens"
            if radio or "data-lens" in a:
                role = a.get("value" if radio else "data-lens")
                t62["sources"] += 1
                if role != "all" and role not in declared62:
                    fail62(self.page, "role selector names undeclared role %r" % role)
            if tag == "span" and "resume-links" in a.get("class", "").split():
                self.resume = True
                self.canadian = a.get("data-capability") == "canadian"
            if self.resume and tag == "template":
                self.template += 1
                t62["sources"] += 1
                if a.get("data-role") not in declared62:
                    fail62(self.page, "resume template names an undeclared role")
            if tag == "a":
                href = a.get("href") or ""
                if self.canadian and not self.template and self.first is None:
                    self.first = href
                query = urllib.parse.urlsplit(href).query
                carried = urllib.parse.parse_qs(query, keep_blank_values=True).get("lens", [])
                if "hire-more" in a.get("class", "").split() and len(carried) != 1:
                    fail62(self.page, "hiring role link must carry one role")
                for role in carried:
                    t62["links"] += 1
                    if role not in declared62:
                        fail62(self.page, "role link names undeclared role %r" % role)

        def handle_endtag(self, tag):
            if self.resume and tag == "template" and self.template:
                self.template -= 1
            elif self.resume and tag == "span":
                self.resume = self.canadian = False

    for page62 in html_files:
        look("62", page62)
        t62["pages"] += 1
        raw62 = open(os.path.join(OUT, page62), encoding="utf-8", errors="ignore").read()
        reader62 = RoleReader62(page62)
        reader62.feed(raw62)
        if page62 in routed62 and not reader62.hire_data:
            fail62(page62, "hiring role data is missing")
        if page62 == "resume.html" and reader62.first not in expected62.get("tax", []):
            fail62(page62, "first Canadian evidence is not a Tax role piece")
        if page62 == "index.html":
            data62 = re.search(r'<script[^>]*id="lens-roles"[^>]*>(.*?)</script>', raw62, re.S)
            try:
                roles62 = json.loads(data62.group(1)) if data62 else None
            except ValueError:
                roles62 = None
            t62["sources"] += 1
            if roles62 != expected62:
                fail62(page62, "lens role data differs from declared roles and pieces")

    # 67. The statement's origin counts are counted numbers a reader can
    # re-perform, the provenance dialog carries the Re-perform control and a
    # polite live region, and the corpus figure names the roles each document
    # belongs to. The check reads the rendered tree, not a source substring.
    # Id 66 is reserved for origin/main's hindsight cut-off control.
    look("67", "index.html")
    t66 = T["reperform"] = {"counts": 0, "roles": 0, "dialog": 0, "wrong": 0}
    def fail66(message):
        t66["wrong"] += 1
        problems.append(_p("67", message))
    raw66 = open(os.path.join(OUT, "index.html"), encoding="utf-8").read() if os.path.exists(os.path.join(OUT, "index.html")) else ""

    class ReperformReader66(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.in_statement = False
            self.row_class = ""
            self.in_data = False
            self.data_m = ""
            self.data_value = ""
            self.data_text = ""
            self.subs = []
            self.total = None
            self.dialog = False
            self.re_btn = False
            self.re_live = False
            self.re_legend = False
            self.cf_rows = []
            self._btn_id = ""
            self._p_id = ""
            self._capture_btn = False
            self._btn_text = ""
            self._legend = False

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            classes = a.get("class", "").split()
            if tag == "section" and a.get("id") == "flat":
                self.in_statement = True
            if self.in_statement and tag in ("li", "p"):
                self.row_class = {"fa-b": "sub", "fa-p": "total"}.get(a.get("class", ""), "")
            if tag == "data" and "m" in classes:
                self.in_data = True
                self.data_m = a.get("data-m", "")
                self.data_value = a.get("value", "")
                self.data_text = ""
            if tag == "dialog" and a.get("id") == "prov":
                self.dialog = True
            if tag == "button" and a.get("id") == "prov-reperform":
                self.re_btn = True
                self._capture_btn = True
                self._btn_text = ""
            if tag == "p" and a.get("id") == "prov-re":
                self.re_live = a.get("aria-live") == "polite"
            if tag == "p" and "prov-ticks" in classes:
                self._legend = True
            if tag == "a" and "cf-row" in classes:
                self.cf_rows.append((html.unescape(a.get("href", "")), html.unescape(a.get("data-roles", ""))))

        def handle_endtag(self, tag):
            if tag == "data" and self.in_data:
                if self.in_statement and self.data_m == "pieces":
                    rec = {"value": self.data_value, "text": self.data_text.strip()}
                    if "sub" in self.row_class.split():
                        self.subs.append(rec)
                    elif "total" in self.row_class.split():
                        self.total = rec
                self.in_data = False
            if tag == "button" and self._capture_btn:
                self._capture_btn = False
                if self._btn_text.strip() != "Re-perform":
                    fail66("index.html: the provenance Re-perform control does not carry its name")
            if tag == "p" and self._legend:
                self.re_legend = True
                self._legend = False
            if tag in ("li", "p"):
                self.row_class = ""
            if tag == "section" and self.in_statement:
                self.in_statement = False

        def handle_data(self, data):
            if self.in_data:
                self.data_text += data
            if self._capture_btn:
                self._btn_text += data

    reader66 = ReperformReader66()
    reader66.feed(raw66)
    look("67", "colophon.html")
    rows66 = ReperformReader66()
    rows66.feed(open(os.path.join(OUT, "colophon.html"), encoding="utf-8").read()
                if os.path.exists(os.path.join(OUT, "colophon.html")) else "")
    want_counts66 = [ST["independent"]["n"], ST["course"]["n"], ST["personal"]["n"]]
    got_counts66 = []
    for rec in reader66.subs:
        try:
            got_counts66.append(int(rec["value"]))
        except (TypeError, ValueError):
            fail66("index.html: a statement subtotal piece count is not a counted number")
            continue
        if rec["text"] != str(int(rec["value"])):
            fail66("index.html: a statement subtotal prints %r for the counted value %s" % (rec["text"], rec["value"]))
        else:
            t66["counts"] += 1
    if got_counts66 != want_counts66:
        fail66("index.html: the origin piece counts are %s, the corpus gives %s" % (got_counts66, want_counts66))
    if not reader66.total:
        fail66("index.html: the statement total carries no counted piece number")
    else:
        try:
            total66 = int(reader66.total["value"])
        except (TypeError, ValueError):
            total66 = None
            fail66("index.html: the statement total piece count is not a counted number")
        if total66 is not None and total66 != sum(want_counts66):
            fail66("index.html: the printed total is %s, the origin counts add to %s" % (total66, sum(want_counts66)))
        elif total66 is not None and sum(got_counts66) != total66:
            fail66("index.html: the origin addends sum to %s, the printed total is %s" % (sum(got_counts66), total66))
    if not reader66.dialog or not reader66.re_btn:
        fail66("index.html: the provenance dialog has no Re-perform control")
    else:
        t66["dialog"] += 1
    if not reader66.re_live:
        fail66("index.html: the Re-perform result is not a polite live region")
    if not reader66.re_legend:
        fail66("index.html: the provenance dialog has no tickmark legend")
    want_roles66 = {}
    for r66 in LENSES:
        for p66 in lens_pieces(r66):
            want_roles66.setdefault(p66["url"], []).append(r66["id"])
    if not rows66.cf_rows:
        fail66("colophon.html: the corpus figure carries no document rows")
    for url66, have66 in rows66.cf_rows:
        want66 = " ".join(want_roles66.get(url66, []))
        if want66 != have66:
            fail66("colophon.html: %s carries data-roles %r, and the lenses give %r" % (url66, have66, want66))
        elif want66:
            t66["roles"] += 1

    # 59. The home page's roles, exhibits and results. The role links name every
    # declared role in order and each lands on its own exhibit; each exhibit
    # prints its record's figure and names the role's first pieces less its
    # own; choosing a role, by address or by click, marks that role and no
    # other and announces it, and an address that names a role the site no
    # longer has (it once had consulting) opens with every role shown, which
    # is measured by running the page's own
    # handler; and every result is its record in content/results.json, word
    # for word, with its proof still printed by the piece it links.
    look("59", "index.html")
    t59 = T["exhibits"] = {"roles": 0, "also": 0, "chosen": 0, "results": 0, "wrong": 0}
    def fail59(message):
        t59["wrong"] += 1
        problems.append(_p("59", "index.html: " + message))
    raw59 = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()
    text59 = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()
    ids59 = [r["id"] for r in LENSES]
    nav59 = re.search(r'<nav class="lens" id="lens".*?</nav>', raw59, re.S)
    picks59 = re.findall(r'<a class="pick" href="#([^"]*)" data-role="([^"]*)"', nav59.group(0)) if nav59 else []
    if picks59 != [(i, i) for i in ids59]:
        fail59("the role links are %s, and the declared roles are %s" % (picks59, ids59))
    exh59 = re.findall(r'<section class="exhibit" id="([^"]*)" data-role="([^"]*)" data-url="([^"]*)".*?</section>', raw59, re.S)
    if [e[0] for e in exh59] != ids59 or any(a != b for a, b, _ in exh59):
        fail59("the exhibits are %s, and the declared roles are %s" % ([e[0] for e in exh59], ids59))
    facts59 = lens_finding_facts()
    for r59 in LENSES:
        t59["roles"] += 1
        m59 = re.search(r'<section class="exhibit" id="%s".*?</section>' % re.escape(r59["id"]), raw59, re.S)
        rec59 = facts59.get(r59["id"])
        if not m59 or not rec59:
            fail59("the %s role has no exhibit or no record" % r59["id"])
            continue
        fig59 = re.search(r'<p class="ex-fig"[^>]*><b>(.*?)</b>', m59.group(0), re.S)
        if not fig59 or text59(fig59.group(1)) != rec59["fig"]:
            fail59("the %s exhibit prints %s, and its record gives %s"
                   % (r59["id"], text59(fig59.group(1)) if fig59 else "no figure", rec59["fig"]))
        also59 = re.search(r'<h3>Also for .*?</ul>', m59.group(0), re.S)
        got59 = [html.unescape(h).split("#")[0] for h in re.findall(r'<a href="([^"]+)"', also59.group(0))] if also59 else []
        want59 = [p["url"] for p in lens_pieces(r59)[:LENS_FLAGSHIPS + 1]
                  if p["slug"] != rec59["slug"]][:LENS_FLAGSHIPS - 1]
        t59["also"] += len(got59)
        if got59 != want59:
            fail59("the %s exhibit goes on to %s, and the role's next pieces are %s" % (r59["id"], got59, want59))
    # the drawings: each is read back off the page and held to its record. A
    # tree's crown stands where its score does between the two cut-offs; the
    # nought has a stroke for each dollar of each error; the map's corners
    # print the bridge's four values where those two assumptions meet; and
    # the test's columns hold one stroke for every price line, both ways
    t59["drawn"] = 0
    pc59 = lambda x: float(x.rstrip("%"))
    _svg59, rd59, cuts59, _o59, _v59 = fig_readings()
    cut59 = [(float(m.replace("\u2212", "-")), pc59(y)) for y, m in
             re.findall(r'<p class="wd-cut[^"]*" style="--y:([\d.]+%)"><b>(.*?)</b>', raw59)]
    tree59 = [(float(m.replace("\u2212", "-")), pc59(y)) for y, m in
              re.findall(r'<li class="wd-t[^"]*" data-say="[^"]*" style="--x:[\d.]+%;--y:([\d.]+%)"><b>(.*?)</b>', raw59)]
    if [round(m, 2) for m, _y in tree59] != [round(m, 2) for _n59, _d59, m in rd59] or sorted(m for m, _y in cut59) != sorted(cuts59):
        fail59("the trees print %s, and the readings are %s" % ([m for m, _y in tree59], [round(m, 2) for _n59, _d59, m in rd59]))
    else:
        (m0, y0), (m1, y1) = sorted(cut59)
        for (_m59, y59), (_n59, _d59, m59x) in zip(tree59, rd59):
            t59["drawn"] += 1
            if abs(y59 - (y0 + (m59x - m0) * (y1 - y0) / (m1 - m0))) > .12:
                fail59("the tree for %.2f does not stand at its score" % m59x)
    dup59, miss59 = sign_case_slips()
    zero59 = re.search(r'<g class="z-over"><path id="z-up" d="([^"]*)"/></g><g class="z-under">(.*?)</g>', raw59, re.S)
    if not zero59:
        fail59("the nought is not on the page")
    else:
        up59 = zero59.group(1).count("M")
        low59 = up59 if '<use href="#z-up"' in zero59.group(2) else zero59.group(2).count("M")
        t59["drawn"] += up59 + low59
        want59z = (sum(c for _f, _l, c in dup59) / 100.0, sum(c for _f, _l, c in miss59) / 100.0)
        if (up59, low59) != want59z:
            fail59("the nought has %d and %d strokes, and the two errors are $%.0f and $%.0f" % ((up59, low59) + want59z))
    db59 = dollarama_bridge_details()
    pins59 = {(pc59(x), pc59(y)): v for x, y, v in
              re.findall(r'<span class="vm-p \w+" style="left:([\d.]+%);top:([\d.]+%)"><b>(.*?)</b>', raw59)}
    want59m = {((t - db59["tgs"][0]) * 100.0 / (db59["tgs"][1] - db59["tgs"][0]), 100.0 - g): _money(v) for (g, t), v in db59["corners"].items()}
    t59["drawn"] += len(pins59)
    if pins59 != want59m:
        fail59("the map's corners print %s, and the bridge records %s" % (pins59, want59m))
    # and the parts it prints add to the gap it prints, to the cent
    fpa59 = re.search(r'<section[^>]*id="fpa".*?</section>', raw59, re.S)
    said59 = html.unescape(re.sub(r"<[^>]+>", " ", fpa59.group(0))) if fpa59 else ""
    parts59 = (round(db59["gap"] - db59["avg"] - db59["adj"], 2), db59["avg"], db59["adj"])
    step59 = db59["corners"][(db59["shares"][1], db59["tgs"][1])] - db59["corners"][(db59["shares"][1], db59["tgs"][0])]
    for want59 in [_money(v) for v in parts59 + (db59["gap"],)] + ["+%s for one point" % _money(step59)]:
        t59["drawn"] += 1
        if not re.search(re.escape(want59) + r"(?!\d)", said59):
            fail59("the valuation's parts do not add to its gap: it never prints %s" % want59)
    # the map that stands up is drawn from what the page carries for it: the
    # recorded grid itself, the close, and the path at the published share, a
    # value for each tenth of growth. Every word it can put on the drawing is
    # one of those values, and a value between two columns of the grid lies
    # on the line between them to within two cents
    vo59, blob59 = _read_json("content/valuation-output.json"), re.search(r'id="rl-data">(.*?)</script>', raw59, re.S)
    try:
        rl59 = json.loads(blob59.group(1))
        g59, p59 = vo59["grid"], vo59["path"]["value_per_share"]
        tg59, gs59 = g59["terminal_growth_tenths_of_a_percent"], g59["growth_capex_share_percent"]
        if (rl59["tg"], rl59["gs"], rl59["v"], rl59["path"]) != (tg59, gs59, g59["rows"], p59):
            fail59("the standing map is not drawn from the grid and the path the model recorded")
        c59 = db59["corners"]
        want59r = {"close": desk_mod.model()["price"] / 100.0, "share": db59["shares"][1], "paid": [_money(v) for v in p59],
                   "say": ["%.1f%% terminal growth, %s a share" % (t / 10.0, _money(v)) for t, v in zip(tg59, p59)],
                   "base": [_money(c59[(db59["shares"][0], t)]) for t in db59["tgs"]],
                   "closed": "%s, the close" % _money(desk_mod.model()["price"] / 100.0), "step": "+%s for one point" % _money(step59)}
        for k59, v59 in want59r.items():
            t59["drawn"] += 1
            if rl59[k59] != v59:
                fail59("the standing map holds %s as %r, and the model gives %r" % (k59, rl59[k59], v59))
        sh59 = db59["shares"][1]
        j59 = max(j for j, x in enumerate(gs59[:-1]) if x <= sh59)
        w59 = (sh59 - gs59[j59]) / float(gs59[j59 + 1] - gs59[j59])
        for r59, v59, t10 in zip(g59["rows"], p59, tg59):
            t59["drawn"] += 1
            if abs(r59[j59] * (1 - w59) + r59[j59 + 1] * w59 - v59) > .02:
                fail59("the path's value at %.1f%% growth, %s, does not lie on the map" % (t10 / 10.0, _money(v59)))
        rise59 = re.search(r'<p class="rl-big"[^>]*><b>(.*?)</b>', raw59)
        if not rise59 or rise59.group(1) != "+" + _money(step59):
            fail59("the standing map's large figure is not the %s its path climbs" % _money(step59))
    except (AttributeError, KeyError, ValueError) as e59:
        fail59("the standing map's data cannot be read: %r" % e59)
    # the steps: a stroke for every unit on each side of the product shown,
    # and each average line at the height its price has between the steps
    iv59 = inventory_facts()
    q59 = next(q for q in iv59["prods"] if q["id"] == iv59["star"])
    lo59, hi59 = scenes.step_scale(q59["cost"], q59["sell"])
    at59 = re.search(r'<div class="ps"[^>]* style="--c:([\d.]+);--s:([\d.]+)"', raw59)
    for k59, (cls59, key59) in enumerate((("c", "cost"), ("s", "sell"))):
        half59 = re.search(r'<div class="ps-half ps-%s">.*?<path class="ps-u" d="([^"]*)"/><path class="ps-t" d="([^"]*)"/>' % cls59, raw59, re.S)
        n59 = half59.group(1).count("v-") if half59 else 0
        want59s = sum(u for u, _p59 in q59[key59])
        t59["drawn"] += n59
        if n59 != want59s or half59.group(2).count("M") != len(q59[key59]):
            fail59("the price test draws %d units of %s, and %s holds %d" % (n59, key59, iv59["star"], want59s))
        av59 = sum(u * p for u, p in q59[key59]) / float(want59s)
        if not at59 or abs(float(at59.group(k59 + 1)) - (hi59 - av59) / (hi59 - lo59)) > 1e-3:
            fail59("the average %s does not stand at its own price" % key59)
    js59 = open(os.path.join(ROOT, "site.js"), encoding="utf-8").read()
    handler59 = re.search(r'(/\* The lens\. .*?\n  \}\)\(\);)\s*/\* The hire brief', js59, re.S)
    if not handler59 or not shutil.which("node"):
        fail59("cannot run the role handler with node")
    else:
        harness59 = r'''
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
function el(a) { const at = {...a}, on = {}; return {at, on, hidden: false, focus() {},
  getAttribute: k => k in at ? at[k] : null, setAttribute: (k, v) => { at[k] = v; }, removeAttribute: k => { delete at[k]; },
  addEventListener: (n, f) => { on[n] = f; }}; }
function run(arrive, click) {
  const rows = input.ids.map(id => el({'data-role': id})), back = el({}), box = el({}), root = el({}), told = [], wrote = [];
  box.querySelectorAll = () => rows;
  const document = {getElementById: id => id === 'lens' ? box : id === 'lens-all' ? back : null,
    documentElement: root, dispatchEvent: e => told.push(e.detail)};
  const location = new URL('https://example.test/' + (arrive ? '?lens=' + arrive : ''));
  const store = {}, sessionStorage = {getItem: k => k in store ? store[k] : null, setItem: (k, v) => { store[k] = v; }};
  const window = {__atlasUrl: {write: x => wrote.push(x.lens)}};
  function CustomEvent(type, p) { this.detail = p.detail; }
  eval(input.handler);
  if (click) rows[input.ids.indexOf(click)].on.click();
  return [root.at['data-lens'], rows.filter(r => r.at['aria-current']).map(r => r.at['data-role']).join(), store.lens,
          told.join(), wrote.join(), back.hidden];
}
const out = {none: run('', ''), bad: run('nobody', ''), gone: run('consulting', '')};
input.ids.forEach(id => { out['at-' + id] = run(id, ''); out['on-' + id] = run('', id); });
console.log(JSON.stringify(out));
'''
        try:
            run59 = subprocess.run([shutil.which("node"), "-e", harness59],
                                   input=json.dumps({"ids": ids59, "handler": handler59.group(1)}),
                                   capture_output=True, text=True, timeout=60)
            if run59.returncode:
                raise ValueError((run59.stderr.strip().splitlines()[-1:] or ["unknown error"])[0])
            got59 = json.loads(run59.stdout)
            want59 = {"none": ["all", "", "all", "", "", True], "bad": ["all", "", "all", "", "", True], "gone": ["all", "", "all", "", "", True]}
            for i59 in ids59:
                want59["at-" + i59] = [i59, i59, i59, "", "", False]
                want59["on-" + i59] = [i59, i59, i59, i59, i59, False]
            for k59, w59 in want59.items():
                t59["chosen"] += 1
                if got59.get(k59) != w59:
                    fail59("choosing a role (%s) leaves the page at %s, not %s" % (k59, got59.get(k59), w59))
        except (ValueError, TypeError, subprocess.TimeoutExpired) as err59:
            fail59("could not run the role handler: %s" % err59)
    want_rows59 = _read_json("content/results.json")["rows"]
    # a row may open on the rule that is ruled with its count, which check 75 holds
    got_rows59 = re.findall(r'<tr class="item" data-piece="([^"]*)" id="[^"]*"><td class="res">(?:<span class="tly [^>]*>.*?</span>)?<b>(.*?)</b></td>'
                            r'<th scope="row"><span>(.*?)</span><a href="([^"]*)">', raw59, re.S)
    by59 = {p["slug"]: p for p in P}
    if [(a, text59(b), text59(c)) for a, b, c, _ in got_rows59] != [(r["slug"], r["fig"], r["what"]) for r in want_rows59]:
        fail59("the results are not the rows content/results.json records")
    for r59, g59 in zip(want_rows59, got_rows59):
        t59["results"] += 1
        p59 = by59.get(r59["slug"])
        if not p59 or html.unescape(g59[3]).split("#")[0] != p59["url"]:
            fail59("the result for %s does not link that piece" % r59["slug"])
            continue
        body59 = open(os.path.join(OUT, p59["url"]), encoding="utf-8", errors="ignore").read()
        body59 = re.sub(r"\s+", "", text59(re.sub(r"<(script|style)\b.*?</\1>", " ", body59, flags=re.S)))
        if re.sub(r"\s+", "", r59["proof"]) not in body59:
            fail59("%s no longer prints \u201c%s\u201d, which its result rests on" % (p59["url"], r59["proof"]))
    # the skills and what shows them. A role's skills are the record's own, in
    # its order, and each leads to what the records join to it and to nothing
    # else: a piece the role names, or a project it cites, whose record has one
    # of its tags whole in the skill's words, or half of the skill's words and
    # two at least. Here two words meet when they begin alike for more than half
    # of the longer one, which is not how the page was joined, and a scene's
    # words are read off the finished page. A skill that names a language or a
    # program is shown only by a record that names it. One with nothing leads nowhere
    t59["skills"] = t59["led"] = 0
    small59 = "a an and the to its for in of from under against or by on as at with built".split()
    split59 = lambda x: [w for w in re.findall(r"[a-z0-9]+", x.lower().replace("-", "")) if w not in small59]
    alike59 = lambda a, b: a == b or len(os.path.commonprefix([a, b])) > .55 * max(len(a), len(b))
    def shows59(skill, tags, said):
        want = split59(skill)
        # a language or a program is named by the record too, or the record shows nothing about it
        tools = {w for w in want if w in ("r", "python", "sql", "tableau", "excel")}
        if tools and not tools & set(split59(" ".join(tags) + " " + said)):
            return False
        met = sum(1 for w in want if any(alike59(w, x) for x in split59(" ".join(tags) + " " + said)))
        return any(all(any(alike59(t, w) for w in want) for t in split59(g)) for g in tags) or (met > 1 and 2 * met >= len(want))
    led59 = dict(re.findall(r'<div data-skills="([^"]+)">(.*?)</dd></div>', raw59, re.S))
    here59 = {facts59[i]["slug"]: i for i in ids59 if facts59.get(i)}
    lead59 = {r["slug"]: (r["fig"], "#found-" + r["slug"]) for r in want_rows59}
    lead59.update((k, (facts59[i]["fig"], "#" + i)) for k, i in here59.items())
    scene59 = {}
    for k, i in here59.items():
        m59 = re.search(r'<section class="exhibit" id="%s".*?</section>' % i, raw59, re.S).group(0)
        scene59[k] = " ".join(text59(x) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", m59, re.S) + re.findall(r'<p class="ex-p">(.*?)</p>', m59, re.S))
    job59 = {}
    for li59 in re.findall(r'<li id="(team-\d+)">(.*?)</li>', raw59, re.S):
        cited = re.findall(r'data-practice="(\w+)\.practice', li59[1])
        value = re.search(r'<p class="tm-fig"><b>(.*?)</b>', li59[1])
        job59[li59[0]] = (cited, " ".join(text59(x) for x in re.findall(r"<p>(.*?)</p>", li59[1], re.S)))
        lead59[li59[0]] = (text59(value.group(1)) if value else "in a team", "#" + li59[0])
    if not job59 or sorted(led59) != sorted(ids59):
        fail59("the ledger of skills stands for %s, and the declared roles are %s" % (sorted(led59), ids59))
    for r59 in LENSES:
        lines59 = re.findall(r'<p class="vl([^"]*)">(.*?)</p>', led59.get(r59["id"], ""), re.S)
        lines59 = [(text59(re.search(r'<span class="sk-n">(.*?)</span>', b, re.S).group(1)), "also" in c,
                    re.findall(r'<a class="sk-a" href="([^"]*)" data-to="([^"]*)">(?:<span class="sk-n">.*?</span>)?<b[^>]*>(.*?)</b></a>', b, re.S)) for c, b in lines59]
        if [n for n, also, _a in lines59 if not also] != (r59.get("skills") or []):
            fail59("the ledger lists other skills under %s than the record" % r59["id"])
            continue
        may59 = {k: (by59[k].get("tags") or [], " ".join((by59[k]["t"], by59[k].get("s") or "", scene59.get(k, ""))))
                 for k in r59["pieces"] if k in by59 and k in lead59}
        may59.update((k, ([], said)) for k, (cited, said) in job59.items() if r59["id"] in cited)
        shown59 = set()
        for name59, also59, to59 in lines59:
            want59 = {k for k, (tags, said) in may59.items() if (k not in shown59 and (k not in here59) if also59 else shows59(name59, tags, said))}
            shown59 |= want59
            t59["skills"] += 1
            t59["led"] += len(to59)
            if sorted(k for _h, k, _f in to59) != sorted(want59):
                fail59("under %s, \u201c%s\u201d leads to %s, and the records join it to %s"
                       % (r59["id"], name59, ", ".join(sorted(k for _h, k, _f in to59)) or "nothing", ", ".join(sorted(want59)) or "nothing"))
            for h59, k59, f59 in to59:
                if k59 in lead59 and ((text59(f59), html.unescape(h59)) != lead59[k59] or ' id="%s"' % h59[1:] not in raw59):
                    fail59("under %s, \u201c%s\u201d gives %s as %s at %s, and it is %s at %s" % ((r59["id"], name59, k59, text59(f59), h59) + lead59[k59]))
        left59 = {k for k in may59 if k not in shown59 and k not in here59}
        if left59:
            fail59("nothing under %s leads to %s" % (r59["id"], ", ".join(sorted(left59))))

    # 68. Every flowchart a piece carries as source is drawn, and the drawing is
    # its source. Eight pieces hold Mermaid source, which nothing here runs, so
    # readers were shown the statements. build/flowcharts.py draws each one
    # twice, wide and narrow. This check never asks it: it reads the source with
    # its own few patterns and reads both drawings off the finished page, and
    # the two must agree on every step, every arrow and every word, in both.
    # Each arrow must leave the step it leaves and point at the step it points
    # at, no word may stand outside the drawing, no word may be set under 11px
    # at the width the drawing is shown, and the source must be hidden.
    t68 = T["flowcharts"] = {"pages": 0, "charts": 0, "steps": 0, "arrows": 0, "labels": 0, "groups": 0, "wrong": 0}

    def fail68(page, message):
        t68["wrong"] += 1
        problems.append(_p("68", "%s: %s" % (page, message)))

    def words68(s):
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", s)).replace("\u00a0", " ")).strip()

    def label68(s):
        """A label's words; its em dash is a colon on the page, and a pair is commas."""
        s = words68(s)
        parts = [x.strip() for x in s.split("\u2014")]
        return (": " if len(parts) == 2 else ", ").join(parts)

    def source68(src):
        """Steps, arrows and groups, read off the statements."""
        steps, arrows, groups, group = {}, [], {}, None
        for ln in src.strip().split("\n")[1:]:
            ln = ln.strip()
            m = re.match(r'subgraph (\w+)\["(.*)"\]$', ln)
            if m or ln in ("", "end"):
                group = m.group(1) if m else None
                if m:
                    groups[group] = (label68(m.group(2)), set())
                continue

            def named(m):
                steps[m.group(1)] = label68(m.group(2)[1:-1])
                if group:
                    groups[group][1].add(m.group(1))
                return m.group(1)
            bare = re.sub(r'(\w+)(?:\[|\{)("[^"]*")(?:\]|\})', named, ln)
            parts = re.split(r'\s*(-->|-\.->)\s*(?:\|"([^"]*)"\|)?\s*', bare)
            for i in range(0, len(parts) - 3, 3):
                arrows.append((parts[i], parts[i + 3], label68(parts[i + 2] or ""), parts[i + 1] != "-->"))
        return steps, arrows, groups

    css68 = open(os.path.join(OUT, "site.css"), encoding="utf-8", errors="ignore").read()
    # the narrowest screen the site fits is 320px, which leaves a note 272
    for kind68, shown68 in (("wide", 704), ("narrow", 272)):
        sizes68 = [float(x) for x in re.findall(r"\.flow-%s [^{}]*\{[^{}]*font-size:([\d.]+)px" % kind68, css68)]
        if not sizes68 or min(sizes68) * shown68 / {"wide": 704, "narrow": 342}[kind68] < 11:
            fail68("site.css", "the %s flowcharts set words at %s px, under 11 as shown" % (kind68, min(sizes68) if sizes68 else "no"))
    for f68 in html_files:
        raw68 = open(os.path.join(OUT, f68), encoding="utf-8", errors="ignore").read()
        if "language-mermaid" not in raw68:
            continue
        look("68", f68)
        t68["pages"] += 1
        n68 = raw68.count("language-mermaid")
        pairs68 = re.findall(r'<pre hidden><code class="language-mermaid">(.*?)</code></pre>\s*<!--__flow-->(.*?)<!--/__flow-->', raw68, re.S)
        if len(pairs68) != n68:
            fail68(f68, "%d of its %d flowcharts are hidden source with a drawing after it" % (len(pairs68), n68))
        for i68, (src68, fig68) in enumerate(pairs68, 1):
            t68["charts"] += 1
            if "\u2014" in html.unescape(fig68):
                fail68(f68, "flowchart %d: an em dash is drawn" % i68)
            steps68, arrows68, groups68 = source68(html.unescape(src68))
            t68["steps"] += len(steps68); t68["arrows"] += len(arrows68)
            t68["labels"] += sum(1 for a in arrows68 if a[2]); t68["groups"] += len(groups68)
            for kind68 in ("wide", "narrow"):
                at68 = "flowchart %d, %s" % (i68, kind68)
                m68 = re.search(r'<svg class="flow-%s" viewBox="0 0 (\d+) (\d+)"[^>]*\brole="img"[^>]*>(.*?)</svg>' % kind68, fig68, re.S)
                if not m68:
                    fail68(f68, at68 + ": not drawn")
                    continue
                w68, h68, body68 = int(m68.group(1)), int(m68.group(2)), m68.group(3)
                said68 = words68(" ".join(re.findall(r"<desc[^>]*>(.*?)</desc>", body68, re.S)))
                drawn68, boxes68 = {}, {}
                for nid, box, inner in re.findall(r'<g class="n" data-n="(\w+)" data-box="([^"]*)">(.*?)</g>', body68, re.S):
                    drawn68[nid] = words68(inner)
                    boxes68[nid] = [float(v) for v in box.split()]
                if drawn68 != steps68:
                    fail68(f68, "%s: steps that are not the source's: %s" % (at68, ", ".join(sorted(
                        k for k in set(drawn68) | set(steps68) if drawn68.get(k) != steps68.get(k)))))
                got68 = []
                for ab, inner in re.findall(r'<g class="e" data-e="([^"]*)">(.*?)</g>', body68, re.S):
                    a, _, b = html.unescape(ab).partition(">")
                    got68.append((a, b, words68(inner), 'class="k dash"' in inner))
                    if a not in boxes68 or b not in boxes68:
                        continue
                    line = re.search(r'<path class="k[^"]*" d="([^"]*)"', inner).group(1)
                    pts = [(float(x), float(y)) for x, y in re.findall(r"[MLQ ](-?[\d.]+) (-?[\d.]+)(?=[MLQ]|$)", re.sub(r"Q(\S+) (\S+) (\S+) (\S+)", r"L\3 \4", line))]
                    # the words on the arrow head the step on a phone, so the
                    # arrow may point at them
                    tops = [float(y) for y in re.findall(r'<text class="l"[^>]*\by="([\d.]+)"', inner)]
                    for (x, y), nid, extra in ((pts[0], a, []), (pts[-1], b, tops)):
                        bx, by, bw, bh = boxes68[nid]
                        top = min([by] + [t - 14 for t in extra])
                        if not (bx - 20 <= x <= bx + bw + 20 and top - 20 <= y <= by + bh + 20):
                            fail68(f68, "%s: the arrow from %s to %s does not meet %s" % (at68, a, b, nid))
                if sorted(got68) != sorted(arrows68):
                    fail68(f68, "%s: arrows that are not the source's: %s" % (at68, "; ".join(
                        "%s to %s %s" % x[:3] for x in sorted(set(got68) ^ set(arrows68))) or "one drawn twice"))
                gr68 = {g: words68(inner) for g, inner in re.findall(r'<g class="gr" data-g="(\w+)">(.*?)</g>', body68, re.S)}
                if gr68 != {g: v[0] for g, v in groups68.items()}:
                    fail68(f68, at68 + ": the groups are not the source's")
                for a, b, lab, _d in arrows68:
                    if not all(x in said68 for x in (steps68.get(a, ""), steps68.get(b, ""), lab)):
                        fail68(f68, "%s: the description leaves out %s to %s" % (at68, a, b))
                for x, y in re.findall(r'<text class="\w+" x="(-?[\d.]+)" y="(-?[\d.]+)"', body68):
                    if not (0 <= float(x) <= w68 and 0 <= float(y) <= h68):
                        fail68(f68, at68 + ": a word stands outside the drawing")
                        break
    if not t68["charts"]:
        fail68("flowcharts", "no flowchart was read")

    # 69. The title a reader presses is the title that arrives. Each piece names
    # one element, its own title, piece-title, which is the name site.js gives
    # the pressed title; two elements with one name on a page and the browser
    # drops the move and says so in the console. The elements are counted in the
    # finished markup, by the selector the page's own style uses. The same style
    # must opt the page in, and out again where a reader has asked for less
    # motion, as site.css does for the site's own pages.
    t69 = T["title_carried"] = {"pages": 0, "named": 0, "wrong": 0}

    def fail69(page, message):
        t69["wrong"] += 1
        problems.append(_p("69", "%s: %s" % (page, message)))

    class Named69(HTMLParser):
        """How many elements in the page a short selector matches: a tag, a
        class or an id, alone or below one other."""
        VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

        def __init__(self, sel):
            super().__init__(convert_charrefs=True)
            self.want = [re.match(r"([a-z0-9]*)([.#]?)([\w-]*)$", part).groups() for part in sel.split()]
            self.open, self.n = [], 0

        def fits(self, want, tag, attrs):
            name, kind, value = want
            if name and name != tag:
                return False
            if kind == ".":
                return value in (attrs.get("class") or "").split()
            return kind != "#" or attrs.get("id") == value

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if self.fits(self.want[-1], tag, attrs) and (
                    len(self.want) == 1 or any(self.fits(self.want[0], a, b) for a, b in self.open)):
                self.n += 1
            if tag not in self.VOID:
                self.open.append((tag, attrs))

        def handle_endtag(self, tag):
            for i in range(len(self.open) - 1, -1, -1):
                if self.open[i][0] == tag:
                    del self.open[i:]
                    break

    pieces69 = open(os.path.join(OUT, "pieces.css"), encoding="utf-8", errors="ignore").read()

    def opts69(f69, css69):
        bare69 = re.sub(r"/\*.*?\*/", "", css69, flags=re.S)
        calm69 = "".join(re.findall(r"@media \(prefers-reduced-motion:\s*reduce\)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", bare69))
        if not re.search(r"@view-transition\s*\{\s*navigation:\s*auto", bare69):
            fail69(f69, "does not opt in to the move between pages")
        if not re.search(r"@view-transition\s*\{\s*navigation:\s*none", calm69):
            fail69(f69, "keeps the move between pages for a reader who asked for less motion")

    look("69", "site.css")
    opts69("site.css", css68)
    if '"piece-title"' not in open(os.path.join(OUT, "site.js"), encoding="utf-8", errors="ignore").read():
        fail69("site.js", "no longer names the pressed title piece-title")
    for p69 in P:
        f69 = p69["url"]
        if f69 not in files:
            continue                          # check 9 has named it
        look("69", f69)
        t69["pages"] += 1
        raw69 = open(os.path.join(OUT, f69), encoding="utf-8", errors="ignore").read()
        opts69(f69, "".join(re.findall(r'<style id="__title">(.*?)</style>', raw69, re.S)))
        # each rule that names the title, and its selector: the text back to the
        # last brace or angle bracket. Found from the brace; one expression that
        # tried every position as the selector's start took half of the build
        rules69, end69 = [], 0
        for m69 in re.finditer(r"\{[^{}]*view-transition-name:\s*piece-title", raw69):
            head69 = raw69[end69:m69.start()]
            rules69.append(head69[max(head69.rfind(c) for c in "{}<>") + 1:])
            end69 = m69.end()
        if len(rules69) != 1:
            fail69(f69, "%d rules name a title to carry across, not one" % len(rules69))
            continue
        seen69 = Named69(rules69[0].strip())
        seen69.feed(re.sub(r"<(script|style|template)\b.*?</\1>|<!--.*?-->", "", raw69, flags=re.S))
        t69["named"] += seen69.n
        if seen69.n != 1:
            fail69(f69, "%d elements carry the title's name, not one" % seen69.n)
        if not re.search(r'<link rel="stylesheet" href="pieces\.css(?:\?[^"]*)?">', raw69):
            fail69(f69, "does not load pieces.css, which times the move")

    # 70. One bar and one ground. The bar in a piece states the name in the face,
    # weight and size of the header on the site's own pages, and pieces.css, which
    # gives every piece its paper, inks, lines and accent, holds the same values
    # as site.css in both themes. Each side is read out of its own file. A piece
    # drawn before the site had one voice must load the sheet that gives it one.
    t70 = T["one_ground"] = {"bars": 0, "tokens": 0, "old": 0, "wrong": 0}

    def fail70(page, message):
        t70["wrong"] += 1
        problems.append(_p("70", "%s: %s" % (page, message)))

    def tokens70(css, prefix):
        """{(theme, name): value} for the nine values, from the first rule of each theme."""
        css, out70 = re.sub(r"/\*.*?\*/", "", css, flags=re.S), {}
        names = ("paper", "panel", "panel-2", "ink", "ink-2", "ink-3", "rule", "rule-strong", "accent")
        blocks = re.findall(r"([^{}]*)\{([^{}]*)\}", css)
        for theme, fits in (("light", lambda s: re.match(r":root(,\.viz-root)?$", s)),
                            ("dark", lambda s: s.startswith(':root[data-theme="dark"]') and not re.search(r"dark\"\] [#a-z]", s))):
            for sel, body in blocks:
                sel = re.split(r"[;}]", sel)[-1].strip()
                if not fits(sel):
                    continue
                for name in names:
                    m = re.search(r"(?:^|[;\s])--%s%s:\s*(#[0-9a-fA-F]{3,6})" % (prefix, name), body)
                    if m:
                        out70.setdefault((theme, name), m.group(1).lower())
        return out70

    look("70", "pieces.css")
    ours70, site70 = tokens70(pieces69, "pc-"), tokens70(css68, "")
    for key70 in sorted(set(ours70) | set(site70)):
        t70["tokens"] += 1
        if ours70.get(key70) != site70.get(key70):
            fail70("pieces.css", "%s in the %s theme is %s here and %s in site.css"
                   % (key70[1], key70[0], ours70.get(key70, "missing"), site70.get(key70, "missing")))
    if t70["tokens"] != 18:
        fail70("pieces.css", "%d of 18 values could be read" % t70["tokens"])
    brand70 = re.search(r"(?:^|\})\s*\.brand\{([^{}]*)\}", css68)
    brand70 = brand70.group(1) if brand70 else ""
    size70 = re.search(r"font-size:([\d.]+)rem", brand70)
    weight70 = re.search(r"font-weight:(\d+)", brand70)
    for p70 in P:
        f70 = p70["url"]
        if f70 not in files:
            continue
        raw70 = open(os.path.join(OUT, f70), encoding="utf-8", errors="ignore").read()
        if f70 in OLD_VOICE:
            look("70", f70)
            t70["old"] += 1
            if not re.search(r'<link rel="stylesheet" href="voice\.css(?:\?[^"]*)?">', raw70):
                fail70(f70, "is drawn in its old voice: it does not load voice.css")
        bar70 = re.search(r'<style id="__rb-style">(.*?)</style>', raw70, re.S)
        if not bar70:
            continue
        look("70", f70)
        t70["bars"] += 1
        home70 = re.search(r"#__rb \.__rb-home\{([^{}]*)\}", bar70.group(1))
        want70 = (size70 and weight70
                  and re.search(r"font(?:-weight)?:%s\b" % weight70.group(1), home70.group(1) if home70 else "")
                  and "var(--u)*%s)" % size70.group(1).lstrip("0") in home70.group(1).replace(" ", "")
                  and "SourceSerif4" in home70.group(1))
        if not want70:
            fail70(f70, "the name in its bar is not set as the header of the site sets it")
        if 'url("fonts/sourceserif4-chrome.woff2")' not in bar70.group(1):
            fail70(f70, "its bar does not carry the face of the name, so a saved copy would lose it")

    # 71. Figures line up in a table and nowhere else. The shared sheet gives
    # every table cell tabular figures; set on a page, a paragraph, a heading or
    # a label they open gaps around every 1, so no style may put them there.
    t71 = T["figures_line_up"] = {"sheets": 0, "rules": 0, "wrong": 0}

    def fail71(page, message):
        t71["wrong"] += 1
        problems.append(_p("71", "%s: %s" % (page, message)))

    look("71", "pieces.css")
    if not re.search(r"(?:^|\})\s*table :is\(td,th\)\{[^{}]*tabular-nums", re.sub(r"/\*.*?\*/", "", pieces69, flags=re.S)):
        fail71("pieces.css", "no longer lines up the figures in a table's cells")
    loose71 = re.compile(r"(?:^|[\s>+~,(])(?:html|body|:root|main|article|section|p|li|dd|dt|h[1-6]|label|figcaption|blockquote)$")
    for f71 in [p["url"] for p in P] + ["pieces.css", "voice.css", "long.css", "case-method.css", "crucible.css"]:
        if f71 not in files:
            continue
        look("71", f71)
        raw71 = open(os.path.join(OUT, f71), encoding="utf-8", errors="ignore").read()
        css71 = raw71 if f71.endswith(".css") else "\n".join(re.findall(r"<style\b[^>]*>(.*?)</style>", raw71, re.S))
        t71["sheets"] += 1
        for sel71, body71 in re.findall(r"([^{}]*)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css71, flags=re.S)):
            if "tabular-nums" not in body71:
                continue
            t71["rules"] += 1
            bad71 = [s.strip() for s in sel71.split(",") if loose71.search(s.strip())]
            if bad71:
                fail71(f71, "%s sets table figures on running text" % ", ".join(bad71))

    # 72. Where a drawing says area is dollars, its area is. build/drawn.py reads
    # the published curves alone, without the modules that drew them, and hands
    # back what each area says; the record says what it should. On the journal
    # the square of a week's vein and the area inside each half's outline, on the
    # deposits every one of the 249 months. A hundredth is allowed, for whole-
    # number paths; the rings' own module must also give the page's region.
    import drawn, deposit_rings
    t72 = T["areas_are_dollars"] = {"weeks": 0, "months": 0, "worst": 0.0, "wrong": 0}

    def fail72(page, message):
        t72["wrong"] += 1
        problems.append(_p("72", "%s: %s" % (page, message)))

    def hold72(page, says, want, what):
        if len(says) != len(want) or not sum(says):
            fail72(page, "draws %d %ss where the record has %d" % (len(says), what, len(want)))
            return 0
        scale = sum(want) / sum(says)
        off = [abs(a * scale / b - 1) for a, b in zip(says, want)]
        t72["worst"] = max(t72["worst"], max(off))
        if max(off) > .01:
            k = off.index(max(off))
            fail72(page, "the drawing gives %s %d %s where the record has %s"
                   % (what, k + 1, "${:,.2f}".format(says[k] * scale / 100), "${:,.2f}".format(want[k] / 100)))
        return len(want)

    page72 = {f: open(os.path.join(OUT, f), encoding="utf-8").read() for f in (journal_case.PAGE, deposit_rings.PAGE)}
    look("72", journal_case.PAGE)
    look("72", deposit_rings.PAGE)
    try:
        week72 = {}
        for r72 in journal_case.generate(journal_case.load())[0]:
            week72.setdefault(r72["day"].isocalendar()[1], []).append(r72["cents"])
        want72 = [sum(week72[w]) for w in sorted(week72)]
        reach72, lobes72, sides72 = drawn.journal(page72[journal_case.PAGE])
        half72 = len(want72) // 2
        t72["weeks"] = (hold72(journal_case.PAGE, reach72[:half72], want72[:half72], "week")
                        + hold72(journal_case.PAGE, reach72[half72:], want72[half72:], "later week"))
        hold72(journal_case.PAGE, lobes72, [sum(want72[:half72]), sum(want72[half72:])], "half")
        if sides72 != 2:
            fail72(journal_case.PAGE, "does not draw one shape twice, once for the debits and once for the credits")
        t72["months"] = hold72(deposit_rings.PAGE, drawn.ring_months(page72[deposit_rings.PAGE]),
                               deposit_rings.months()[0]["cells"], "month")
        why72 = deposit_rings.stale()
        if why72:
            fail72(deposit_rings.PAGE, why72)
    except (SystemExit, ValueError, KeyError, IndexError) as e72:
        fail72(deposit_rings.PAGE, "its drawing cannot be measured: %s" % e72)

    # 73. The wood behind the four readings is the filing 256 ways. The page
    # carries eight ratios and their weights, and the browser stands a tree at
    # every score they give. Here the scores are worked out again from the
    # results file and from the formula as mscore.py prints it, not from the
    # module that wrote the page, and the page's sentences are held to them:
    # how many cross the standard cut-off, that those are exactly the versions
    # with sales growth and receivables as filed and no accruals, and that at
    # the year before's accruals none would.
    t73 = T["the_wood"] = {"versions": 0, "over": 0, "wrong": 0}

    def fail73(message):
        t73["wrong"] += 1
        problems.append(_p("73", "index.html: %s" % message))

    look("73", "index.html")
    home73 = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()
    blob73 = re.search(r'<script type="application/json" id="wd-data">(.*?)</script>', home73, re.S)
    law73 = open(os.path.join(OUT, "mscore.py"), encoding="utf-8").read()
    law73 = re.search(r"^M = (.*\n[ \t]+.*)\n", law73, re.M)
    if not blob73 or not law73:
        fail73("the page carries no ratios for its wood" if not blob73 else "mscore.py no longer prints its formula")
    else:
        law73 = re.sub(r"\s+", "", law73.group(1))
        weigh73 = {k: float(w) for w, k in re.findall(r"([+-][\d.]+)\*([A-Z]+)", law73)}
        base73 = float(re.match(r"-?[\d.]+", law73).group(0))
        rows73 = [l.strip().split(",") for l in open(os.path.join(OUT, "mscore-results.csv"), encoding="utf-8") if l.strip()]
        rows73 = {r[1]: dict(zip(rows73[0], r)) for r in rows73[1:] if r[0] == "Sino-Forest"}
        filed73 = {k: float(rows73["FY2010"][k]) for k in weigh73}
        data73 = json.loads(blob73.group(1))
        names73 = sorted(weigh73)
        cut73 = -1.78

        def versions73(none):
            """{the ratios set to neutral: the score}, accruals at none when neutral."""
            out = {}
            for h in range(1 << len(names73)):
                off = frozenset(k for i, k in enumerate(names73) if h >> i & 1)
                out[off] = base73 + sum(weigh73[k] * ((none if k == "TATA" else 1) if k in off else filed73[k]) for k in names73)
            return out
        all73 = versions73(0)
        over73 = [off for off, m in all73.items() if m > cut73]
        t73["versions"], t73["over"] = len(all73), len(over73)
        if {q[0]: (q[1], q[2], q[3]) for q in data73["ratios"]} != {k: (weigh73[k], filed73[k], 0 if k == "TATA" else 1) for k in names73} \
                or data73["const"] != base73 or cut73 not in data73["cuts"]:
            fail73("the ratios or weights its wood is drawn from are not the ones mscore-results.csv and mscore.py hold")
        if any(("TATA" in off) != True or "SGI" in off or "DSRI" in off for off in over73) or len(over73) != 32:
            fail73("the versions that cross are no longer the ones with sales growth and receivables as filed and no accruals")
        if max(versions73(float(rows73["FY2009"]["TATA"])).values()) > cut73:
            fail73("at the year before's accruals a version now crosses, and the page says none does")
        low73 = sum(1 for m in all73.values() if m > -2.22)
        words73 = re.search(r'<p class="wd-say"[^>]*><b>(.*?)</b> <span>(.*?)</span>', home73)
        if not words73 or words73.groups() != ("\u22121.78", "%d of %d flagged" % (len(over73), len(all73))) or low73 != 128 \
                or "and %d at \u22122.22" % low73 not in data73["label"]:
            fail73("the line's words or its label do not give the counts the two cut-offs flag")
        said73 = html.unescape(re.sub(r"<[^>]+>", "", " ".join(re.findall(r'<span class="wd-(?:flat|wood)">.*?</figcaption>', home73, re.S))))
        for want73 in ("Of %d versions of this filing" % len(all73), "%d cross \u22121.78" % len(over73),
                       "the other %d versions" % (len(all73) - 1)):
            if want73 not in said73:
                fail73("its caption does not say %r" % want73)

    # 74. the sampling dial on Home. The journal is generated again from
    # content/journal-case.json, and from it are worked out the interval, the
    # rings, where each payment lies, the starts that catch the payment in the
    # wrong account (the gold arc) and how many starts in 100 catch it. Home's
    # dial data, its picked arcs, the gold arc's two ends, the gold stretches
    # of its slider and its words are held to those. Home's dial may not name
    # the payment in the wrong account: no entry, vendor, document or amount.
    t74 = T["sampling_dial"] = {"rings": 0, "payments": 0, "chance": 0, "wrong": 0}

    def fail74(message):
        t74["wrong"] += 1
        problems.append(_p("74", "index.html: " + message))

    look("74", "index.html")
    try:
        rows74, T74, J74, start74 = journal_case.generate(journal_case.load())
        ends74, cum74 = [], 0
        for r74 in rows74:
            cum74 += r74["cents"]
            ends74.append(cum74)
        odd74 = next(i for i, r74 in enumerate(rows74) if r74.get("exception"))
        rings74 = -(-T74 // J74)
        size74 = rows74[odd74]["cents"]
        a74 = ends74[odd74] - size74
        lo74 = a74 % J74
        hi74 = lo74 + size74
        catch74 = [(lo74, hi74)] if hi74 <= J74 else [(0, hi74 - J74), (lo74, J74)]
        chance74 = int(math.floor(100.0 * size74 / J74 + 0.5))
        picked74 = []
        for k74 in range(rings74):
            pt74 = start74 + k74 * J74
            if pt74 <= T74:
                picked74.append(next(i for i, e in enumerate(ends74) if e >= pt74))
        t74["rings"], t74["payments"], t74["chance"] = rings74, len(rows74), chance74
        home74 = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()
        m74 = re.search(r'<section class="second" id="sample".*?</section>', home74, re.S)
        if not m74:
            fail74("the sampling dial's scene is not on the home page")
        else:
            sec74 = m74.group(0)
            data74 = re.search(r'<script type="application/json" class="dl-data" id="dial-data">(.*?)<\/script>', sec74, re.S)
            if not data74:
                fail74("the dial carries no data")
            else:
                d74 = json.loads(data74.group(1))
                if d74.get("j") != J74:
                    fail74("its interval is %s cents, the journal's is %d" % (d74.get("j"), J74))
                if d74.get("s") != start74:
                    fail74("its start is %s cents, the case drew %d" % (d74.get("s"), start74))
                if d74.get("e") != ends74:
                    fail74("the payments' places are not the running totals of the journal")
            cls74 = re.findall(r'<path class="(dl-pm[^"]*)"', sec74)
            if len(cls74) != len(rows74):
                fail74("it draws %d payments, the journal has %d" % (len(cls74), len(rows74)))
            else:
                on74 = [i for i, c in enumerate(cls74) if "on" in c.split()]
                x74 = [i for i, c in enumerate(cls74) if "x" in c.split()]
                if on74 != sorted(set(picked74)):
                    fail74("the payments lit as picked are not the ones the drawn start picks")
                if x74 != [odd74]:
                    fail74("the payment drawn in gold is not the one in the wrong account")
            g74 = re.search(r'<path class="dl-gold" d="([^"]*)"', sec74)
            nums74 = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", g74.group(1))] if g74 else []
            pts74 = []
            if nums74:
                pts74.append((nums74[0], nums74[1]))
                pts74.append((nums74[-2], nums74[-1]))
            want74 = []
            for aa74, bb74 in catch74:
                for v74 in (aa74, bb74):
                    th74 = 2 * math.pi * (v74 / J74)
                    want74.append((500 + 436.0 * math.sin(th74), 500 - 436.0 * math.cos(th74)))
            if len(catch74) == 2:
                want74 = [want74[2], want74[1]]
            if len(pts74) != 2 or any(math.hypot(p0[0] - p1[0], p0[1] - p1[1]) > 0.05 for p0, p1 in zip(pts74, want74)):
                fail74("the gold arc's ends are not the starts where the wrong payment begins and ends")
            segs74 = [(int(x), int(x) + int(w)) for x, w in re.findall(r'<rect class="dl-c" x="(\d+)" y="3" width="(\d+)"', sec74)]
            if segs74 != catch74:
                fail74("the slider's gold stretches are not the starts that catch the wrong payment")
            words74 = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?<\/script>", " ", sec74, flags=re.S)))
            money74 = lambda c: "$%s.%02d" % (format(c // 100, ","), c % 100)
            for want_w74 in ("%d in 100" % chance74, "Each ring is %s of payments." % money74(J74),
                             "a sample of %d." % len(set(picked74)), "One of these %d payments" % len(rows74),
                             money74(start74)):
                if want_w74 not in words74:
                    fail74("its words do not say %r" % want_w74)
            ex74 = rows74[odd74]
            told74 = [w for w in (ex74["ref"], ex74["vendor"], ex74.get("docref", ""), money74(size74), "laptop", "Laptop")
                      if w and w in html.unescape(sec74)]
            if told74:
                fail74("the dial names %r, which gives the case away" % told74[0])
            if 'data-role' in sec74:
                fail74("the dial's scene carries a role, and it belongs to none")
    except (SystemExit, ValueError, KeyError, IndexError, TypeError) as e74:
        fail74("the dial cannot be checked: %s" % e74)

    # 77. the undersky, the ground behind the pages: the far side of the globe,
    # laid flat round it. What its script is given is read back out of
    # undersky.js and worked out again here with arithmetic of this check's own.
    # Its marks are the Atlas's, each where the Atlas has it; the sets each mark
    # is put down for are the ones content/pieces.json gives (a role, the
    # featured pieces, a group of the list on Work); and it is open where the
    # globe on the home page draws it open. From those marks, by the kernel the
    # script is given, the density is worked out at every eleventh cell of the
    # grid the globe carries, and must be the globe's to a step and a half of
    # the 255, or eight in the eight rows by each pole, where the Atlas's own
    # walk leaves out the far tails of some marks: so the ground and the globe
    # are one field. Each turn the ground is given for a set is tried against
    # turns of this check's own, spread evenly over all there are: none may
    # bring a tenth more of the set's marks into the margins of a window 2,000
    # by 1,200. The seconds to a step of the tide and to a turn are read in the
    # script and held to the colophon's words, and so are the two limits on its
    # ink: the page's own behind what is read, never over five parts in a
    # hundred, and the most in the open, never over twenty. That no dot passes
    # them, that the lines stand where the projection puts them and that the
    # ground follows the globe is measured in a browser. The pages, their ink
    # and the plain sentence that says what the ground is are held together.
    # Its stars are the pieces, each once: the place is the Atlas's, the arms are
    # the root of its words over the most any piece has, as the lines of the
    # globe's ring are, the sets are the ones that list it, and the name and the
    # address are the ones the home page gives the piece. Its links are the ones
    # the home page's globe is given, one for one and the same way round. The two
    # numbers of its waits are held to the colophon, and none is under fifteen
    # seconds. How a star answers and what a shooting star does is measured in a
    # browser.
    t77 = T["undersky"] = {"marks": 0, "sets": 0, "cells": 0, "off": 0, "turns": 0, "least": 0, "tried": 0, "pages": 0, "stars": 0, "links": 0, "wrong": 0}

    def fail77(f, message):
        t77["wrong"] += 1
        problems.append(_p("77", "%s: %s" % (f, message)))

    try:
        import zlib
        read77 = lambda f: open(os.path.join(OUT, f), encoding="utf-8").read()
        held77, open77, looks77 = {}, {}, {}
        for f in sorted(x for x in files if x.endswith(".html") and x != "admin.html"):
            page77 = read77(f)
            at77 = re.search(r'<body[^>]*\sdata-undersky="([^"]*)"', page77)
            has77 = re.search(r'<script src="undersky\.js', page77)
            if bool(at77) != bool(has77):
                fail77(f, "declares the ground behind the page without its script, or loads the script without declaring it")
            if at77:
                held77[f] = float(at77.group(1))
                wide77 = re.search(r'<body[^>]*\sdata-undersky-open="([^"]*)"', page77)
                as77 = re.search(r'<body[^>]*\sdata-undersky-look="([^"]*)"', page77)
                open77[f] = float(wide77.group(1)) if wide77 else 1.0
                looks77[f] = as77.group(1) if as77 else ""
        for f, ink77 in sorted(held77.items()):
            look("77", f)
            if not 0 < ink77 <= 0.05:
                fail77(f, "the ground behind the page has %g of ink, over five parts in a hundred" % ink77)
            if not ink77 <= open77[f] <= 0.2:
                fail77(f, "the ground may take %g of ink in the open, which is not between its %g behind what is read and twenty parts in a hundred" % (open77[f], ink77))
            # each kind of ground needs the thing it stands round
            round77 = {"globe": 'id="atlasmini"', "print": 'class="tpr', "weave": 'data-group="independent"', "far": 'class="sel-index"'}.get(looks77[f])
            if not round77 or round77 not in read77(f):
                fail77(f, "the ground is asked to stand as %r, and the page has nothing for it to stand round" % looks77[f])
        t77["pages"] = len(held77)
        if sorted(held77) != sorted(claims.UNDERSKIED):
            fail77("build/claims.py", "the pages that carry the ground are not the ones the audit measures: %s" % ", ".join(sorted(set(held77) ^ set(claims.UNDERSKIED))))

        sky77 = read77("undersky.js")
        pack77 = json.loads(re.search(r"PACK = (\{.*?\});", sky77).group(1))
        # the marks, six bytes each: where each stands, to a part in 65,535, and
        # a bit for each set that lists a piece that shares it
        doc77 = _read_json("content/pieces.json")
        sets77 = [(r["id"], set(r["pieces"])) for r in doc77["lenses"]["roles"]]
        sets77.append(("selected", {q["slug"] for q in doc77["pieces"] if q["featured"]}))
        sets77 += [(g, {q["slug"] for q in doc77["pieces"] if q["surface"] == g}) for g in ("independent", "course", "personal")]
        if pack77["names"] != [n for n, _ in sets77] or len(pack77["turns"]) != len(sets77):
            raise ValueError("its sets are %s" % ", ".join(pack77["names"]))
        home77 = read77("index.html")
        drawn77 = [q.rsplit(",", 1)[1][:1] for q in re.search(r'data-pts="([^"]*)"', home77).group(1).split(";")]
        raw77 = zlib.decompress(base64.b64decode(pack77["q"]))
        t77["marks"], bad77, at77 = len(raw77) // 6, 0, []
        if len(raw77) != 6 * len(ATLAS["points"]) or len(drawn77) != len(ATLAS["points"]):
            fail77("undersky.js", "it carries %d marks, and the Atlas has %d" % (len(raw77) // 6, len(ATLAS["points"])))
        for n77, q in enumerate(ATLAS["points"][:len(raw77) // 6]):
            six77 = raw77[6 * n77:6 * n77 + 6]
            lon77 = (six77[0] + 256 * six77[1]) / 65535 * 2 * math.pi - math.pi
            lat77 = (six77[2] + 256 * six77[3]) / 65535 * math.pi - math.pi / 2
            at77.append((math.cos(lat77) * math.sin(lon77), math.sin(lat77), math.cos(lat77) * math.cos(lon77)))
            size77 = math.sqrt(sum(c * c for c in q["p"]))
            seen77 = set([q["s"]] + [o["s"] for o in q.get("owners", ())])
            bits77 = sum(2 ** i for i, (_, of) in enumerate(sets77) if not seen77.isdisjoint(of)) + (2 ** 15 if drawn77[n77] == "c" else 0)
            bad77 += sum(abs(a - c / size77) for a, c in zip(at77[-1], q["p"])) > 4e-4 or six77[4] + 256 * six77[5] != bits77
        if bad77:
            fail77("undersky.js", "%d of its marks are not where the Atlas has them, or not put down for the sets that list their pieces, or not open as the globe draws them" % bad77)
        # the density they make, against the globe's own
        fld77 = json.loads(re.search(r'\{"[^{}]*"d":"[A-Za-z0-9+/=]+"[^{}]*\}', home77).group(0))
        k1, w2, k2, cut77, gain77 = pack77["kernel"]
        N77, M77, steps77, wrong77 = fld77["n"], fld77["m"], base64.b64decode(fld77["d"]), 0
        for row in range(M77 + 1):
            v77 = 0
            for i in range(N77):
                v77 = (v77 + steps77[row * N77 + i]) % 256
                if (row * N77 + i) % 11:
                    continue
                la, lo = math.pi * (row / M77 - 0.5), 2 * math.pi * i / N77
                x, y, z = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
                near = [d for d in (1 - x * a - y * b - z * c for a, b, c in at77) if d < cut77]
                want = gain77 * math.sqrt(sum(math.exp(-k1 * d) + w2 * math.exp(-k2 * d) for d in near)) * fld77["scale"]
                t77["cells"] += 1
                wrong77 += abs(want - v77) > (8 if min(row, M77 - row) < 8 else 1.6)
        t77["off"] = wrong77
        if wrong77:
            fail77("undersky.js", "at %d of the %d cells tried its marks do not make the density the globe carries" % (wrong77, t77["cells"]))

        # the turns: how many of a set's marks each puts in the margins. The
        # column is 1,368 px of the 2,000, and its half width is the circle the
        # far side begins at
        def margin77(turn, marks):
            w, a, b, c = turn
            m = ((1 - 2 * (b * b + c * c), 2 * (a * b - w * c), 2 * (a * c + w * b)),
                 (2 * (a * b + w * c), 1 - 2 * (a * a + c * c), 2 * (b * c - w * a)),
                 (2 * (a * c - w * b), 2 * (b * c + w * a), 1 - 2 * (a * a + b * b)))
            many = 0
            for v in marks:
                right, up, near = (sum(p * q for p, q in zip(line, v)) for line in m)
                if near > -0.999:
                    many += 684 < abs(right) / (1 + near) * 684 < 1000 and abs(up) / (1 + near) * 684 < 600
            return many

        rolls77 = []
        for n77 in range(240):
            # a spiral of facings with the roll going round as it winds: turns spread over all there are
            up77, round77, roll77 = 1 - (2 * n77 + 1) / 240, n77 * math.pi * (3 - math.sqrt(5)), n77 * math.pi * 2 * 0.7548776662
            half77 = math.acos(up77) / 2
            rolls77.append((math.cos(half77) * math.cos((round77 + roll77) / 2), math.sin(half77) * math.cos((round77 - roll77) / 2),
                            math.sin(half77) * math.sin((round77 - roll77) / 2), math.cos(half77) * math.sin((round77 + roll77) / 2)))
        least77 = 1.0
        for i, (name77, _) in enumerate(sets77):
            its77 = [at77[k] for k in range(len(at77)) if (raw77[6 * k + 4] + 256 * raw77[6 * k + 5]) >> i & 1]
            turn77 = pack77["turns"][i]
            if abs(sum(c * c for c in turn77) - 1) > 1e-3 or not its77:
                fail77("undersky.js", "the turn for %s is not a turn, or the set is empty" % name77)
                continue
            got77, few77 = margin77(turn77, its77), its77[::max(1, len(its77) // 120)]
            best77 = max(margin77(q, few77) for q in rolls77) / len(few77)
            t77["turns"] += 1
            t77["tried"] += len(rolls77)
            least77 = min(least77, got77 / len(its77))
            if got77 / len(its77) < best77 - 0.1:
                fail77("undersky.js", "the turn for %s puts %d of its %d marks in the margins, and another would put %d in a hundred there" % (name77, got77, len(its77), round(100 * best77)))
        t77["sets"], t77["least"] = len(sets77), int(100 * least77)

        # the stars and the links
        globe77 = json.loads(re.search(r'<script type="application/json" id="atlasmini-docs">(.*?)</script>', home77, re.S).group(1))
        words77 = {d["u"]: d["w"] for d in globe77["docs"] if d["o"] != "author"}
        name77 = {d["u"]: d.get("n") or d["t"] for d in globe77["docs"]}
        where77 = {r["u"]: (r["s"], [c / math.sqrt(sum(e * e for e in r["p"])) for c in r["p"]]) for r in ATLAS["regions"] if r["surface"] != "author"}
        stars77 = pack77["stars"]
        t77["stars"] = len(stars77)
        if sorted(q[5] for q in stars77) != sorted(q["url"] for q in doc77["pieces"]) or set(where77) != set(q[5] for q in stars77):
            fail77("undersky.js", "its %d stars are not the %d pieces, each once" % (len(stars77), len(doc77["pieces"])))
        for q in stars77:
            slug77, spot77 = where77.get(q[5], (None, (9, 9, 9)))
            if max(abs(a - b) for a, b in zip(q[:3], spot77)) > 2e-4:
                fail77("undersky.js", "the star of %s is not where the Atlas has the piece" % q[5])
            if abs(q[3] - math.sqrt(words77.get(q[5], 0) / max(words77.values()))) > 6e-4:
                fail77("undersky.js", "the star of %s is not as long as its words make it" % q[5])
            if q[4] != sum(2 ** i for i, (_, of) in enumerate(sets77) if slug77 in of):
                fail77("undersky.js", "the star of %s is not put down for the sets that list it" % q[5])
            if q[6] != name77.get(q[5]):
                fail77("undersky.js", "the star of %s calls it %r, and the globe calls it %r" % (q[5], q[6], name77.get(q[5])))
        joined77 = sorted((globe77["docs"][a]["u"], globe77["docs"][b]["u"]) for a, b in globe77["lk"])
        t77["links"] = len(pack77["links"])
        if sorted((stars77[a][5], stars77[b][5]) for a, b in pack77["links"]) != joined77:
            fail77("undersky.js", "its %d links are not the %d the pieces make" % (len(pack77["links"]), len(joined77)))

        time77 = re.search(r"TIDE = 1 / (\d+), REST = \d+, TURN = ([\d.]+);", sky77)
        colo77 = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", read77("colophon.html"))))
        said77 = [parts_words(max(held77.values())), parts_words(max(open77.values()))]
        if ("Behind anything that is read no line has more than %s parts of ink" % said77[0] not in colo77
                or "a single line may take %s," % said77[1] not in colo77
                or "over a whole window the ink never averages more than %s." % said77[0] not in colo77):
            fail77("colophon.html", "does not state the ink the pages give the ground (%s behind what is read, %s in the open)" % tuple(said77))
        if "the %s marks stand equally close together" % format(len(ATLAS["points"]), ",") not in colo77:
            fail77("colophon.html", "does not count the marks the ground is drawn from as the Atlas does")
        if "sinks by one step in %d seconds" % int(time77.group(1)) not in colo77:
            fail77("colophon.html", "does not state the %s seconds the script gives one step of the lines" % time77.group(1))
        if "Each of these ends within two seconds." not in colo77 or not 0 < float(time77.group(2)) <= 1.9:
            fail77("colophon.html", "says each answer ends within two seconds, and the script gives a turn %s" % time77.group(2))
        wait77 = re.search(r"LEAST = (\d+), MEAN = (\d+),", sky77)
        if int(wait77.group(1)) < 15 or "%s seconds on average and never under %s, never two together" % (wait77.group(2), wait77.group(1)) not in colo77:
            fail77("colophon.html", "does not state the waits the script gives the shooting stars, %s seconds at least and %s on average, or the least is under fifteen" % wait77.groups())
        if "one of the %d links the pieces make" % len(joined77) not in colo77:
            fail77("colophon.html", "does not count the links a shooting star can be")
        if "Each star there is a piece you can press, and a shooting star is one piece linking to another." not in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", home77)):
            fail77("index.html", "does not say in one plain sentence what a star and a shooting star are")
        for f in ("index.html", "colophon.html"):
            if "the side of the globe you cannot see, laid flat around it." not in re.sub(r"\s+", " ", read77(f)):
                fail77(f, "does not say in one plain sentence what the lines behind the page are")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, zlib.error) as e77:
        fail77("undersky.js", "the ground cannot be checked: %s" % e77)

    # 78. the seven plates on Selected. Every count, every place on a scale and
    # every joined line is read back off the finished page and worked out again
    # from the piece's own page, with patterns of this check's own: not from
    # build/selected_plates.py, and not from the record it reads where the
    # piece prints the same thing. A place is held to the scale the plate's
    # other marks make, so a mark that is right in words and wrong in place
    # fails as surely as a wrong number.
    t78 = T["plates"] = {"plates": 0, "places": 0, "counts": 0, "wrong": 0}

    def fail78(slug, message):
        t78["wrong"] += 1
        problems.append(_p("78", "selected.html: the plate of %s %s" % (slug, message)))

    def same78(slug, what, got, want):
        t78["counts"] += len(want) if isinstance(want, (list, tuple, set, dict)) else 1
        if got != want:
            fail78(slug, "%s: it shows %s, the piece gives %s" % (what, str(got)[:160], str(want)[:160]))

    def scale78(slug, what, pairs):
        """The marks of one scale, as (value, place): one straight rule from
        the lowest to the highest has to pass through every other one, to a
        tenth of one part in a hundred of the plate's width."""
        pairs = sorted(pairs)
        (v0, x0), (v1, x1) = pairs[0], pairs[-1]
        for v, x in pairs:
            t78["places"] += 1
            if v1 <= v0 or x1 <= x0 or abs(x0 + (v - v0) / (v1 - v0) * (x1 - x0) - x) > 0.1:
                fail78(slug, "%s: %s stands at %.2f, off the scale of the other marks" % (what, v, x))

    def flat78(raw):
        raw = re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.S)
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()

    def num78(text):
        return float(re.sub(r"[^\d.\u2212-]", "", text).replace("\u2212", "-"))

    look("78", "selected.html")
    try:
        with open(os.path.join(OUT, "selected.html"), encoding="utf-8") as fh:
            sel78 = fh.read()
        plate78 = dict(re.findall(r'<figure class="pl" data-plate="([^"]+)">(.*?)</figure>', sel78, re.S))
        piece78 = {}
        for p in P:
            if p.get("featured"):
                with open(os.path.join(OUT, p["url"]), encoding="utf-8", errors="ignore") as fh:
                    piece78[p["slug"]] = fh.read()
        t78["plates"] = len(plate78)
        if set(plate78) != set(piece78):
            fail78("the featured pieces", "is missing or extra: %s" % ", ".join(sorted(set(plate78) ^ set(piece78))))
        for slug78, body78 in plate78.items():
            if not re.search(r'<div class="pl-art [^"]*" role="img" aria-label="[^"]{60,}"', body78) or re.search(r"<(?:a|button|input|select)\b|tabindex", body78):
                fail78(slug78, "has no text alternative, or takes a Tab stop")

        # 1. each scored year, its score, and the cut-off; each case with none
        s78, d78, w78 = "flagged-in-hindsight", plate78["flagged-in-hindsight"], piece78["flagged-in-hindsight"]
        table78 = []
        for a, b in re.findall(r"<tr><td>([^<]*? (?:FY)?\d{4})</td><td class=\"num\">(.*?)</td>", w78):
            b = flat78(re.sub(r"<!--.*?-->", "", b))
            if b == "n/a" or b.startswith("M = "):
                table78.append((html.unescape(a).rsplit(" ", 1)[0], a.rsplit(" ", 1)[1].replace("FY", ""), None if b == "n/a" else num78(b)))
        cut78 = num78(re.search(r"flagged at the standard cut-off of (\u2212\d\.\d\d)", flat78(w78)).group(1))
        lanes78 = [(html.unescape(c), y, num78(m) if m else None, float(x) if x else None) for c, y, x, m in re.findall(
            r'<li[^>]*><span class="p1-n">([^<]*) <span>(\d+)</span></span>(?:<b class="p1-m" data-m="[^"]*" style="--x:([\d.]+)">([^<]*)</b>)?', d78)]
        same78(s78, "the cases and their scores", sorted((c, y, str(m)) for c, y, m, _x in lanes78), sorted((c, y, str(m)) for c, y, m in table78))
        gate78 = float(re.search(r'class="p1-field" style="--x:([\d.]+)"', d78).group(1))
        same78(s78, "the cut-off printed", [num78(x) for x in re.findall(r'class="p1-cut"[^>]*><b>([^<]*)</b>', d78)], [cut78])
        # the piece prints a score to a hundredth, so the exact ones are asked of the record
        exact78 = {}
        with open(os.path.join(OUT, "mscore-results.csv"), encoding="utf-8") as fh:
            for ln in fh.read().splitlines()[1:]:
                cell78 = ln.split(",")
                if re.match(r"-?\d", cell78[10]):
                    exact78[(cell78[0], cell78[1].replace("FY", ""))] = float(cell78[10])
        scale78(s78, "the scores and the cut-off", [(cut78, gate78)] + [(exact78[(c, y)], x) for c, y, m, x in lanes78 if m is not None])
        run78 = [float(x) / 10 for x in re.findall(r'class="p1-run"[^>]* d="M0 [\d.]+H([\d.]+)', d78)]
        same78(s78, "where the lines end", [round(x, 1) for x in run78], [round(x, 1) for _c, _y, m, x in lanes78 if m is not None])
        if any(x >= gate78 for x in run78) != any(m >= cut78 for m in exact78.values()):
            fail78(s78, "draws a score on the wrong side of the cut-off")
        low78 = min(((exact78[(c, y)], x) for c, y, m, x in lanes78 if m is not None))
        unit78 = (gate78 - low78[1]) / (cut78 - low78[0])
        read78 = re.search(r"Cash-flow accruals, the form used on this page: (\S+); .*?: (\S+); .*?: (\S+); .*?: (\S+)\. ", flat78(w78))
        same78(s78, "the last filing's three other readings",
               [round(cut78 + (float(x) - gate78) / unit78, 2) for x in re.findall(r'class="p1-q"[^>]*--x:([\d.]+)', d78)],
               [num78(x) for x in read78.groups()[1:]])

        # 2. two values, a line for every dollar between them, the close, the tax
        s78, d78, w78 = "canadian-dcf-cca", plate78["canadian-dcf-cca"], flat78(piece78["canadian-dcf-cca"])
        lo78, hi78 = [float(re.search(k + r" reading \$([\d.]+) per share", w78).group(1)) for k in ("Maintenance", "Expansion")]
        shut78 = float(re.search(r"The shares closed at \$([\d.]+)", w78).group(1))
        thi78, tlo78 = [float(x) for x in re.search(r"worth \$([\d.]+) per share on the first reading and \$([\d.]+) on the second", w78).groups()]
        gap78 = float(re.search(r"The two readings are \$([\d.]+) apart", w78).group(1))
        same78(s78, "the figures printed", [float(x) for x in re.findall(r"<b>\$([\d.]+)</b>", d78)] + [float(x) for x in re.findall(r"<span>closed at \$([\d.]+)</span>", d78)],
               [lo78, hi78, gap78, tlo78, thi78, shut78])
        post78 = [float(x) / 10 for x in re.findall(r"M([\d.]+) 0V100", re.search(r'class="p2-post" d="([^"]*)"', d78).group(1))]
        ink78 = [float(x) / 10 for x in re.findall(r"M([\d.]+) \d+V100", re.search(r'class="p2-ink" d="([^"]*)"', d78).group(1))]
        dollars78 = [k for k in range(int(lo78), int(hi78) + 1) if lo78 < k <= hi78]
        same78(s78, "how many dollars are drawn", len(ink78), len(dollars78))
        bars78 = [(float(x), float(x) + float(w)) for x, w in re.findall(r'class="p2-tax"[^>]*--x:([\d.]+);--w:([\d.]+)', d78)]
        scale78(s78, "the dollars, the close and the tax", list(zip(dollars78, ink78)) + [(lo78, post78[0]), (hi78, post78[1])]
                + [(shut78, float(re.search(r'class="p2-close" style="--x:([\d.]+)', d78).group(1)))]
                + [(lo78 - tlo78, bars78[0][0]), (lo78 + 1e-9, bars78[0][1]), (hi78 - thi78, bars78[1][0]), (hi78 + 1e-9, bars78[1][1])])

        # 3. one tooth to a case, in the order and under the step the trainer gives it
        s78, d78, w78 = "ifrs15-judgment-trainer", plate78["ifrs15-judgment-trainer"], piece78["ifrs15-judgment-trainer"]
        bank78 = re.findall(r'"step":\s*"(\w+)".*?"type":\s*"(determinate|judgment)"', re.search(r'<script id="bank"[^>]*>(.*?)</script>', w78, re.S).group(1), re.S)
        steps78 = []
        for k, _t in bank78:
            if k not in steps78:
                steps78.append(k)
        want78 = ["".join("|" if t == "determinate" else "o" for k, t in bank78 if k == st) for st in steps78]
        comb78 = re.findall(r'<li><span class="p3-g">(.*?)</span><span class="p3-n">([^<]*)</span></li>', d78)
        same78(s78, "the teeth, group by group", ["".join("o" if ' class="o"' in t else "|" for t in re.findall(r"<i[^>]*>", g)) for g, _n in comb78], want78)
        titles78 = dict(re.findall(r'(\w+):\s*"([^"]+)"', w78[w78.index("var STEPS = {"):w78.index("var STEP_ORDER")]))
        same78(s78, "the name under each group", [nm[:5].lower() in titles78[k].lower() for (_g, nm), k in zip(comb78, steps78)], [True] * len(steps78))
        same78(s78, "the two totals", [int(x) for x in re.findall(r"<b>(\d+)</b>", d78)], ["".join(want78).count("|"), "".join(want78).count("o")])

        # 4. every line leads from the slip an entry came from to that entry
        s78, d78, w78 = "would-you-sign", plate78["would-you-sign"], piece78["would-you-sign"]
        slips78, keyed78 = [[(html.unescape(a), num78(b)) for a, b in re.findall(
            r'<td data-h="Slip">([^<]*)</td>(?:<td data-h="Line">\d+</td>)?<td class="num" data-h="Amount">([^<]*)</td>', w78[w78.index(q):w78.index("</table>", w78.index(q))])]
            for q in ("The envelope: slips", "The return: rows keyed")]
        halves78 = d78.split('class="p4-mid"')
        shown78 = [[("%s \u00b7 %s" % (a, html.unescape(b)), num78(c)) for a, b, c in re.findall(
            r'<span class="p4-s"><b>([^<]*)</b> <span>([^<]*)</span></span> <span class="p4-c">([^<]*)</span>', q)] for q in halves78]
        same78(s78, "the slips", shown78[0], slips78)
        same78(s78, "the entries", shown78[1], keyed78)
        used78, true78, again78 = set(), [], []
        for j, row in enumerate(keyed78):
            i = slips78.index(row)
            (again78 if i in used78 else true78).append((i, j))
            used78.add(i)
        same78(s78, "the lines", [(int(a) // 100, int(b) // 100) for a, b in re.findall(r"M0 (\d+)L100 (\d+)", d78)], true78)
        same78(s78, "the line that crosses", [(int(a) // 100, int(b) // 100) for a, b in re.findall(r"M0 (\d+)C[\d. ]*? 100 (\d+)", d78)], again78)
        left78 = [k for k in range(len(slips78)) if k not in used78]
        same78(s78, "the slip with no line", [int(float(y) / 100 * len(slips78)) for y in re.findall(r'^ style="--y:([\d.]+)', halves78[1])]
               + [k for k, q in enumerate(re.findall(r"<li[^>]*>", halves78[0])) if "p4-lost" in q], left78 * 2)
        same78(s78, "the two totals", [num78(x) for x in re.findall(r"<b>\$([\d,.]+)</b></p>", d78)], [round(sum(a for _n, a in q), 2) for q in (slips78, keyed78)])

        # 5. which products each method lists, and what each list comes to
        s78, d78, w78 = "disappearing-exception", plate78["disappearing-exception"], piece78["disappearing-exception"]
        lists78 = []
        for rid in ("r-plain-0", "r-plain-1", "r-units-0", "r-units-1"):
            part78 = w78[w78.index('id="%s"' % rid):]
            part78 = part78[:part78.index("</table>")]
            lists78.append((sorted(re.findall(r'<th scope="row">(P\d+)</th>', part78)), re.search(r'class="cp-big recalc">([^<]*)<', part78).group(1)))
        n78 = int(re.search(r"\d+ of (\d+) products listed", flat78(w78)).group(1))
        wide78 = int(re.search(r'viewBox="0 0 (\d+) 400"', d78).group(1))

        def inked78(cls):
            out = [[] for _ in lists78]
            for x, a, b in re.findall(r"M(\d+) (\d+)V(\d+)", re.search(r'class="%s" d="([^"]*)"' % cls, d78).group(1)):
                for k in range(len(lists78)):
                    if int(a) < k * 100 + 50 < int(b):
                        out[k].append("P%02d" % (int(int(x) * n78 / wide78) + 1))
            return [sorted(q) for q in out]
        same78(s78, "how many uprights are drawn", len(re.findall(r"M\d+ 0V400", d78)), n78)
        for k, (got, (want, _a)) in enumerate(zip(inked78("p5-ink"), lists78)):
            same78(s78, "list %d" % (k + 1), got, want)
        same78(s78, "the totals and the counts", re.findall(r'<b>(\$[\d,.]+)</b> <span>(\d+)<', d78), [(a, str(len(q))) for q, a in lists78])
        keep78 = re.search(r"Carry forward[^.]*?: (\d+) products and (\$[\d,.]*\d)", flat78(w78))
        same78(s78, "the list to report", [(str(len(b)), a) for b, (_q, a) in zip(inked78("p5-ink p5-b"), lists78) if b], [keep78.groups()])
        for a78, k in re.findall(r'--x:([\d.]+)">P(\d+)<', d78):
            t78["places"] += 1
            if abs(float(a78) - (int(k) - 0.5) / n78 * 100) > 0.1:
                fail78(s78, "names P%s away from its own upright" % k)

        # 6. one ray to a claim, in filing order, and a needle at the probability
        s78, d78, w78 = "crucible-cockpit", plate78["crucible-cockpit"], piece78["crucible-cockpit"]
        dials78 = re.findall(r'<li data-run="([^"]+)"[^>]*>(.*?)</li>', d78, re.S)
        kind78 = {"HELD": "held", "NARROWED": "cut", "KILLED": "out", "CONTESTED": "doubt", "UNDETERMINED": "doubt"}
        runs78 = re.findall(r'<tr><td><a href="(crucible-run-\w+\.html)">.*?<!-- strip -->(.*?)<!-- /strip --></td><td>(\w+) @ ([\d.]+)</td></tr>', w78, re.S)
        same78(s78, "the runs", [u for u, _d in dials78], [u for u, _s, _v, _p2 in runs78])
        for (_u, dial78), (url78, strip78, verdict78, prob78) in zip(dials78, runs78):
            want78 = [kind78[x] for x in re.findall(r'data-fate="(\w+)"', strip78)]
            got78 = [None] * len(want78)
            for cls, path in re.findall(r'<path class="p6-(held|cut|out|doubt)"[^>]* d="([^"]*)"', dial78):
                for x1, y1 in re.findall(r"M-?[\d.]+ -?[\d.]+L(-?[\d.]+) (-?[\d.]+)", path):
                    turn = (180 - math.degrees(math.atan2(-float(y1), float(x1)))) / 180 * len(want78)
                    t78["places"] += 1
                    if abs(turn - int(turn) - 0.5) > 0.02 or got78[int(turn)]:
                        fail78(s78, "draws two rays in one place, or one out of place, in %s" % url78)
                    got78[int(turn)] = cls
            same78(s78, "the rays of %s" % url78, got78, want78)
            same78(s78, "the verdict of %s" % url78,
                   [re.search(r"--v:([\d.]+)", dial78).group(1), flat78(re.search(r'class="p6-v">(.*?)</p>', dial78).group(1)), flat78(re.search(r'class="p6-c">(.*?)</p>', dial78).group(1))],
                   [prob78, "%s, %s" % (verdict78.capitalize(), prob78), "%d claims" % len(want78)])

        # 7. two measures on a scale that is blank between them
        s78, d78, w78 = "the-trillion-dollar-vintage", plate78["the-trillion-dollar-vintage"], piece78["the-trillion-dollar-vintage"]
        a78, b78 = [float(x) for x in re.search(r"<tr><td>Gross revenue yield</td><td>([\d.]+)% per year</td><td>([\d.]+)% per year</td></tr>", w78).groups()]
        same78(s78, "the two measures", [float(x) for x in re.findall(r"<b>([\d.]+)%</b>", d78)], [a78, b78])
        ratio78 = re.search(r"The ratio between the anchors is <b>([\d.]+)", w78).group(1)
        same78(s78, "how far apart they are", re.findall(r"<b>([\d.]+)\u00d7</b>", d78), [ratio78])
        if "%.1f" % (b78 / a78) != ratio78:
            fail78(s78, "says they are %s times apart, and they are %.2f" % (ratio78, b78 / a78))
        top78 = int(re.search(r"<span>0%</span><span>(\d+)% a year", d78).group(1))
        # one set of marks, and none from one measure to the other: a mark there,
        # under any class, is a mark where nothing was measured
        stand78 = [(c, round(float(x) / 1000 * top78, 2)) for c, q in re.findall(r'class="(p7-t[^"]*)" d="([^"]*)"', d78) for x in re.findall(r"M([\d.]+) 100V", q)]
        same78(s78, "the marks on the scale", sorted(stand78), [("p7-t", float(v)) for v in range(top78 + 1) if v < a78 or v > b78])
        scale78(s78, "the two measures on the scale", [(0.0, 0.0), (top78, 100.0)] + list(zip((a78, b78), [float(x) for x in re.findall(r'class="p7-mast" style="--x:([\d.]+)', d78)])))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError) as e78:
        fail78("one of the seven", "cannot be checked: %r" % e78)

    # 80. the drawing in the head of a piece is the one the reader came from.
    # Check 78 works every figure of Selected's plates out again from the
    # pieces; here each head has to hold that same drawing, mark for mark and
    # word for word, so a figure cannot differ between the two pages. One is
    # not the same: Would you sign? shows, before the reader has chosen, only
    # the amounts the preparer matched. That one is worked out here from the
    # papers on its own page, and may not name a slip or say what is wrong. The
    # valuation opens on a drawing of its own, held to the same figures.
    # And the drawing Home has of a piece's claim, opened into that piece
    # (build/opened.py), is Home's own: its markup, figures and words are the
    # scene's, but for the line that says how it is worked where it can be
    # worked further, and its script and style are Home's parts, whole.
    t80 = T["drawn_heads"] = {"heads": 0, "same": 0, "figures": 0, "wrong": 0, "opened": 0, "words": 0}

    def fail80(slug, message):
        t80["wrong"] += 1
        problems.append(_p("80", "%s.html: the drawing in its head %s" % (slug, message)))

    try:
        with open(os.path.join(OUT, "selected.html"), encoding="utf-8") as fh:
            sel80 = dict(re.findall(r'<figure class="pl" data-plate="([^"]+)">(.*?)</figure>', fh.read(), re.S))
        tight80 = lambda s: re.sub(r"\s*\n\s*", "", s).strip()
        plain80 = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", s, flags=re.S)))).strip()
        money80 = lambda s: float(s.replace("$", "").replace(",", ""))
        if '"piece-plate"' not in open(os.path.join(OUT, "site.js"), encoding="utf-8").read():
            fail80("selected", "is not carried over: site.js no longer names it piece-plate")
        for p in P:
            if "/" in p["url"] or not os.path.exists(os.path.join(OUT, p["url"])):
                continue
            with open(os.path.join(OUT, p["url"]), encoding="utf-8", errors="ignore") as fh:
                raw80 = fh.read()
            s80, held80 = p["slug"], re.findall(r"<!--__plate-->(.*?)<!--/__plate-->", raw80, re.S)
            if len(held80) != (1 if p.get("featured") else 0):
                fail80(s80, "stands there %d times" % len(held80))
                continue
            if not held80:
                continue
            look("80", p["url"])
            t80["heads"] += 1
            own80 = raw80.replace("<!--__plate-->" + held80[0] + "<!--/__plate-->", "")
            if held80[0].count("view-transition-name:piece-plate") != 1:
                fail80(s80, "is not named once for the move from Selected")
            if s80 == "canadian-dcf-cca":
                w80 = plain80(own80)
                plate80 = re.search(r'<!--/__plate--><figure class="v-plate">(.*?)</figure>', raw80, re.S)
                say80 = plain80(plate80.group(1))
                got80 = [money80(x) for x in re.findall(r"(?:Maintenance|Gap|Expansion|Close) (\$[\d.]+)", say80)] + [
                    money80(x) for x in re.search(r"Tax effect (\$[\d.]+) to (\$[\d.]+)", say80).groups()]
                tax80 = sorted(float(x) for x in re.search(r"worth \$([\d.]+) per share on the first reading and \$([\d.]+) on the second", w80).groups())
                want80 = [float(re.search(k, w80).group(1)) for k in (r"Maintenance reading \$([\d.]+) per share", r"The two readings are \$([\d.]+) apart",
                                                                     r"Expansion reading \$([\d.]+) per share", r"The shares closed at \$([\d.]+)")] + tax80
                t80["figures"] += len(want80)
                if got80 != want80:
                    fail80(s80, "shows %s, the piece gives %s" % (got80, want80))
                continue
            here80 = re.search(r'<div class="pl pl-head" data-plate="%s">(.*)</div>' % re.escape(s80), held80[0], re.S).group(1)
            if "@media print{.pl-head{display:none!important}}" not in held80[0] or re.search(r"<(?:a|button|input|select)\b|tabindex", here80):
                fail80(s80, "is printed, or takes a Tab stop")
            if s80 != "would-you-sign":
                t80["same"] += 1
                if tight80(here80) != tight80(re.sub(r"<figcaption.*?</figcaption>", "", sel80[s80], flags=re.S)):
                    fail80(s80, "is not the drawing on Selected")
                continue
            papers80 = [re.findall(r'<td data-h="Slip">([^<]*)</td>(?:<td data-h="Line">\d+</td>)?<td class="num" data-h="Amount">([^<]*)</td>', own80[own80.index(q):own80.index("</table>", own80.index(q))])
                        for q in ("The envelope: slips", "The return: rows keyed")]
            sides80 = here80.split('class="p4-mid"')
            shown80 = [[money80(x) for x in re.findall(r'<span class="p4-c">([^<]*)</span>', q)] for q in sides80]
            want80 = [[money80(b) for _a, b in q] for q in papers80]
            t80["figures"] += sum(len(q) for q in want80) + 2
            if shown80 != want80:
                fail80(s80, "shows the amounts %s, the papers give %s" % (shown80, want80))
            sums80 = [money80(x) for x in re.findall(r"<b>(\$[\d,.]+)</b></p>", here80)]
            if sums80 != [round(sum(q), 2) for q in want80] or len(set(sums80)) != 1:
                fail80(s80, "adds to %s, the papers add to %s" % (sums80, [round(sum(q), 2) for q in want80]))
            join80 = [(int(a) // 100, int(b) // 100) for a, b in re.findall(r"M0 (\d+)L100 (\d+)", here80)]
            if (sorted(i for i, _j in join80) != list(range(len(want80[0]))) or sorted(j for _i, j in join80) != list(range(len(want80[1])))
                    or any(want80[0][i] != want80[1][j] for i, j in join80)):
                fail80(s80, "joins %s, and those are not equal amounts taken once each" % join80)
            names80 = {w for q in papers80 for a, _b in q for w in html.unescape(a).split(" \u00b7 ")}
            told80 = sorted(w for w in names80 if re.search(r"\b%s\b" % re.escape(w), html.unescape(here80)))
            told80 += re.findall(r"p4-(?:x|lost|twice|ring|no)\b|\b(?:never|twice|missing|wrong)\b", here80)
            if told80:
                fail80(s80, "gives the answer away before the reader has chosen: %s" % ", ".join(told80))
        with open(os.path.join(OUT, "index.html"), encoding="utf-8") as fh:
            home80 = fh.read()
        for s80, (scene80, files80, changed80) in opened_papers.SCENES.items():
            with open(os.path.join(OUT, s80 + ".html"), encoding="utf-8") as fh:
                raw80 = fh.read()
            open80 = "".join(re.findall(r"<!--__opened-->(.*?)<!--/__opened-->", raw80, re.S))
            look("80", s80 + ".html")
            t80["opened"] += 1
            sec80 = re.search(r'<section class="exhibit" id="%s".*?</section>' % scene80, home80, re.S).group(0)
            draw80 = re.search(r'<div class="ex-draw">(.*?)</div>(?:<div class="ex-art">(.*)</div>)?\n    </div>\n    <div class="ex-more">', sec80, re.S)
            for a80, b80 in changed80:
                if open80.count(b80) != 1:
                    fail80(s80, "does not say how it is worked there")
                open80 = open80.replace(b80, a80)
            for part80 in [x for x in draw80.groups() if x]:
                t80["words"] += len(plain80(part80).split())
                if part80 not in open80:
                    fail80(s80, "is not the one its scene on Home has")
            for x80 in ([] if s80 in ("dollarama-desk", "would-you-sign") else re.findall(r'<p class="ex-(?:fig|v)".*?</p>', sec80, re.S)):
                if x80 not in open80:
                    fail80(s80, "stands beside other words than on Home: %s" % plain80(x80))
            for f80 in files80:
                if opened_papers.part(f80) not in open80:
                    fail80(s80, "does not run on Home's own %s" % f80)
            if s80 == "would-you-sign" and not re.search(r'<template id="nought-of">.*?class="fig fig-rec".*?class="fig fig-zero.*?</template>', open80, re.S):
                fail80(s80, "stands in the page before the reader has chosen")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError) as e80:
        fail80("selected", "cannot be checked: %r" % e80)

    # 81. the islands, one page beside Home that shows what each of its
    # claims stands on, one island to a role. The page is what build/isles.py
    # writes from the records;
    # its figures are looked for again in the words of the piece each island
    # stands for, or of Home. Home leads to it once from the end of each scene
    # and once from beside its globe, where the ground opens onto it
    # (build/undersky/), the foot of every generated page once,
    # and no other page loads its script, its style or anything of it before a
    # reader comes near: that no request is made by itself is the gate's own measure.
    t81 = T["isles"] = {"isles": 0, "figures": 0, "links": 0, "pages": 0, "wrong": 0}

    def fail81(message, page=isles.PAGE):
        t81["wrong"] += 1
        problems.append(_p("81", page + ": " + message))

    look("81", isles.PAGE)
    try:
        read81 = lambda f: open(os.path.join(OUT, f), encoding="utf-8", errors="ignore").read()
        flat81 = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", s, flags=re.S)))).strip()
        num81 = lambda s: {x.replace(",", "") for x in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", s)}
        raw81, home81 = read81(isles.PAGE), read81("index.html")
        if raw81 != isles.render():
            fail81("is not what build/isles.py writes; run the build again")
        if "Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files." not in flat81(raw81):
            fail81("has lost the line about the work at Taxwide")
        url81 = {p["slug"]: p["url"] for p in P}
        for role81, slug81 in isles.ISLANDS.items():
            isle81 = re.search(r'<article class="isle" id="isle-%s".*?</article>' % role81, raw81, re.S)
            if not isle81:
                fail81("has no island for %s" % role81)
                continue
            t81["isles"] += 1
            # whole numbers only: 1.94 is not said by a piece that prints 1.9482
            words81 = num81(flat81(read81(url81[slug81]))) | num81(flat81(home81))
            for fig81 in re.findall(r'<h3><b class="fig[^"]*">([^<]*)</b>', isle81.group(0)):
                for n81 in sorted(num81(html.unescape(fig81))):
                    t81["figures"] += 1
                    if n81 not in words81:
                        fail81("the island for %s prints %s, which neither its piece nor Home does" % (role81, fig81))
            scene81 = re.search(r'<section class="exhibit" id="%s".*?</section>' % role81, home81, re.S)
            if not scene81 or scene81.group(0).count('href="isles.html#isle-%s"' % role81) != 1:
                fail81("the scene for %s does not lead to its island once" % role81, "index.html")
            else:
                t81["links"] += 1
        body81 = home81.split('<footer class="site">')[0]
        if body81.count('href="isles.html') != len(isles.ISLANDS) + 1 or body81.count('<a class="isles-go" href="isles.html">See what each claim stands on</a>') != 1:
            fail81("leads to the islands from somewhere other than the end of a scene and the side of the globe", "index.html")
        for f in sorted(os.listdir(OUT)):
            if not f.endswith((".html", ".js", ".css")) or f in (isles.PAGE, "isles.js", "isles.css", "sw.js", "admin.html"):
                continue
            src81 = read81(f)
            t81["pages"] += 1
            # the ground's own script names the islands' drawing once, in the one function that runs when a
            # reader comes near the gate, and is held as any other file is without that function
            if f == "undersky.js":
                ahead81 = re.findall(r"\n  function fetchAhead\(\) \{\n.*?\n  \}\n", src81, re.S)
                if len(ahead81) != 1 or len(re.findall(r"isles\\?\.js", ahead81[0])) != 1:
                    fail81("does not ask for the islands' drawing in the one place where it may", f)
                else:
                    src81 = src81.replace(ahead81[0], "\n")
            if re.search(r"isles\\?\.(?:js|css)|rel=\"(?:prefetch|preload|prerender|modulepreload)\"[^>]*isles", src81) or (f.endswith((".js", ".css")) and re.search(r"isles\.html|isles-(?:tax|audit|fpa|data)", src81)):
                fail81("loads a part of the islands before anybody asks for them", f)
            # the page for a missing address spells its links from the root
            if f in SHELL_PAGES and '<footer class="site">' in src81 and len(re.findall(r'href="/?isles\.html"', src81.split('<footer class="site">')[1])) != 1:
                fail81("does not lead to the islands once from its foot", f)
    except (Exception, SystemExit) as e81:   # whatever stops the page being written is named here
        fail81("cannot be checked: %s: %s" % (type(e81).__name__, e81))

    # 75. the drawings of the findings on Home. Each finding stands with a rule
    # ruled with that finding's own count, and words that say what it counts. The ticks and lengths are read off the
    # finished page and worked out again here from each piece, with patterns of
    # this check's own, not the ones the drawing was made with; and the figure
    # a row prints has to be the count its rule draws.
    t75 = T["counting_rules"] = {"rules": 0, "ticks": 0, "wrong": 0}

    def fail75(message):
        t75["wrong"] += 1
        problems.append(_p("75", "index.html: " + message))

    look("75", "index.html")
    home75 = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()

    def piece75(page):
        raw = open(os.path.join(OUT, page), encoding="utf-8", errors="ignore").read()
        flat = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", raw, flags=re.S)))
        return raw, re.sub(r"\s+", " ", flat)

    def drawn75(paths):
        """[(how many ticks, which of the pitches they stand on) or (length,)]
        for the lines one layer of a rule draws."""
        out = []
        for d in paths:
            run = re.search(r"H([\d.]+)", d)
            out.append(("q", float(run.group(1))) if run else
                       ("t", [int(x) for x in re.findall(r"M(\d+) \d+v\d+", d)]))
        return out

    def counts75(slug):
        """What this finding's rule should draw, as (faint lines, inked lines),
        and the words its row has to print."""
        raw, flat = piece75(slug + ".html")
        if slug == "canadian-dcf-cca":
            moved = float(re.search(r"per share on the first reading and \$([\d.]+) on the second", flat).group(1))
            share = float(re.search(r"Maintenance reading \$([\d.]+) per share", flat).group(1))
            return [("q", share)], [("q", moved)], "$%.2f" % moved, ""
        if slug == "the-trillion-dollar-vintage":
            a, b = [float(x) for x in re.search(r"A \u00b7 ([\d.]+)% B \u00b7 ([\d.]+)%", flat).groups()]
            return [("q", a), ("q", b)], [("q", a), ("q", b)], "%.1f\u00d7" % (b / a), ""
        if slug == "would-you-pass":
            n = len(set(re.findall(r">(J\d{4})<", raw)))
        elif slug == "ifrs15-judgment-trainer":
            n = int(re.search(r'"item_count":\s*(\d+)', raw).group(1))
        elif slug == "brittle-network":
            word = re.search(r"(\w+) conditions reject the study hypothesis", flat).group(1).lower()
            n = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten").index(word) + 1
        elif slug == "five-shall-paragraphs":
            first, last = [int(x) for x in re.search(r"CAS 320, paragraphs (\d+) to (\d+)", flat).groups()]
            body = int(re.search(r"Documentation (\d+) Requirement", flat).group(1))
            applied = int(re.search(r"Revision as the Audit Progresses A(\d+) Application material", flat).group(1))
            want = list(range(first - 1, last))
            return [("t", list(range(body + applied)))], [("t", want)], str(len(want)), ""
        elif slug == "predictive-history":
            said = [re.search(k + r"-\w+ claims confirmed, (\d+) of (\d+)", flat).groups() for k in ("conclusion", "predicate")]
            said = [(int(k), int(n)) for k, n in said]
            return ([("t", list(range(n))) for _k, n in said], [("t", list(range(k))) for k, _n in said],
                    "%d of %d" % said[0], "%d of %d" % said[1])
        else:
            raise ValueError("this check does not know how to count it")
        return [("t", list(range(n)))], [("t", list(range(n)))], str(n), ""

    for row75 in _read_json("content/results.json")["rows"]:
        slug75 = row75["slug"]
        m75 = re.search(r'<tr class="item" data-piece="%s" id="[^"]*">(.*?)</tr>' % re.escape(slug75), home75, re.S)
        rule75 = m75 and re.search(r'<span class="tly [^>]*>(.*?)</span>', m75.group(1), re.S)
        if not rule75:
            fail75("the finding from %s stands under no counted rule" % slug75)
            continue
        t75["rules"] += 1
        layers75 = [drawn75(re.findall(r'<path d="([^"]*)"', part))
                    for part in re.findall(r"<svg [^>]*>(.*?)</svg>", rule75.group(1), re.S)]
        try:
            faint75, ink75, fig75, also75 = counts75(slug75)
        except (AttributeError, ValueError, KeyError, OSError) as e75:
            fail75("the count for %s can no longer be read from the piece (%s)" % (slug75, e75))
            continue
        if len(layers75) != 2 or [len(x) for x in layers75] != [len(faint75), len(ink75)] \
                or [x[0] for x in layers75[0]] != [x[0] for x in faint75]:
            fail75("the rule for %s is not drawn in the lines its piece gives" % slug75)
            continue
        if faint75[0][0] == "t":
            if layers75 != [faint75, ink75]:
                fail75("the rule for %s draws %s ticks with %s inked, its piece gives %s with %s" % (
                    slug75, [len(x[1]) for x in layers75[0]], [len(x[1]) for x in layers75[1]],
                    [len(x[1]) for x in faint75], [len(x[1]) for x in ink75]))
                continue
            t75["ticks"] += sum(len(x[1]) for x in faint75)
        else:
            # lengths: the longest whole line spans the rule, the rest in proportion
            unit75 = max(x[1] for x in layers75[0]) / max(x[1] for x in faint75)
            if any(abs(got[1] - want[1] * unit75) > 0.02 for got, want in zip(layers75[0] + layers75[1], faint75 + ink75)):
                fail75("the lengths of the rule for %s are not in the proportion its piece gives" % slug75)
                continue
        if html.unescape(row75["fig"]) != fig75 or also75 not in row75["what"]:
            fail75("the row for %s says %r, its rule draws %r" % (
                slug75, " ".join(filter(None, (row75["fig"], also75 and row75["what"]))), " ".join(filter(None, (fig75, also75)))))

        # and the words under the drawing say what a stroke or a length of it is
        whole75, on75 = [[len(x[1]) if x[0] == "t" else x[1] for x in part] for part in (faint75, ink75)]
        want75 = {"canadian-dcf-cca": "The whole line is a share worth $%.2f. The mark at its left is the $%.2f." % (whole75[0], on75[0]),
                  "would-you-pass": "One stroke is one payment.", "ifrs15-judgment-trainer": "One stroke is one item.",
                  "brittle-network": "One stroke is one condition.",
                  "five-shall-paragraphs": "One stroke is one of the %d paragraphs, in order. The %d stand where they stand in the standard." % (whole75[0], on75[0]),
                  "the-trillion-dollar-vintage": "%.1f%% a year above, %.1f%% a year below." % tuple((whole75 * 2)[:2]),
                  "predictive-history": "One stroke is one claim. The %d that carry a conclusion are above, the %d that state a fact below." % tuple((whole75 * 2)[:2]),
                  }.get(slug75)
        small75 = re.search(r"<small>(.*?)</small>", m75.group(1))
        if not small75 or html.unescape(small75.group(1)) != want75:
            fail75("the words under the drawing for %s say %r, its piece gives %r" % (slug75, small75 and html.unescape(small75.group(1)), want75))

    # the scenes stand among them, one to a role, each drawn from what its own scene
    # prints, read here off the finished page
    amount75 = lambda x: float(re.sub(r"[^\d.]", "", x))
    try:
        cuts75 = [float(x.replace("\u2212", "-")) for x in re.findall(r'<p class="wd-cut[^"]*"[^>]*><b>(.*?)</b>', home75)]
        tree75 = [float(x.replace("\u2212", "-")) for x in re.findall(r'<li class="wd-t[^"]*"[^>]*><b>(.*?)</b>', home75)]
        over75 = [i for i, m in enumerate(tree75) if m > max(cuts75)]
        foot75 = [amount75(x) for x in re.findall(r"<td>([\d,.]+)</td>", re.search(r'<table class="fig fig-rec">.*?<tfoot>(.*?)</tfoot>', home75, re.S).group(1))[:2]]
        gap75 = [amount75(x) for x in re.search(r"between (\$[\d.]+) and (\$[\d.]+) a share</span>", home75).groups()]
        tile75 = [int(n) - 1 for on, n in re.findall(r'class="iv-p( on|)"[^>]*>(\d+)<', home75) if on]
        many75 = len(re.findall(r'class="iv-p(?: on|)"', home75))
        want75s = {
            "audit": ([("t", list(range(len(tree75))))], [("t", over75)], "One stroke is one reading of the filing. The %d in blue are flagged at the standard cut-off." % len(over75)),
            "tax": ([("q", x) for x in foot75],) * 2 + ("The slips above, the return below.",),
            "fpa": ([("q", x) for x in gap75],) * 2 + ("$%.2f a share above, $%.2f below." % tuple(gap75),),
            "data": ([("t", list(range(many75)))], [("t", tile75)], "One stroke is one product. The %d in blue are flagged." % len(tile75)),
        }
    except (AttributeError, ValueError, IndexError) as e75:
        fail75("a scene no longer prints what its drawing beside the skills is held to (%s)" % e75)
        want75s = {}
    for role75, (faint75, ink75, says75) in want75s.items():
        m75 = re.search(r'<tr class="above jsonly" data-piece="[^"]*">((?:(?!</tr>).)*?<a href="#%s">.*?)</tr>' % role75, home75, re.S)
        if not m75:
            fail75("the %s scene has no place among the findings" % role75)
            continue
        t75["rules"] += 1
        layers75 = [drawn75(re.findall(r'<path d="([^"]*)"', part)) for part in re.findall(r"<svg [^>]*>(.*?)</svg>", m75.group(1), re.S)]
        long75 = max([x[1] for x in layers75[0] if x[0] == "q"] or [1.0]) / max([x[1] for x in faint75 if x[0] == "q"] or [1.0])
        if [[(k, v if k == "t" else round(v / long75, 2)) for k, v in part] for part in layers75] != [faint75, ink75]:
            fail75("the drawing for the %s scene is not ruled with what the scene prints" % role75)
        small75 = re.search(r"<small>(.*?)</small>", m75.group(1))
        fig75 = re.search(r'id="%s".*?<p class="ex-fig"[^>]*><b>(.*?)</b> <span>(.*?)</span>' % role75, home75, re.S).groups()
        if html.unescape(small75.group(1)) != says75 or re.search(r"<b>(.*?)</b></td>.*?<span>(.*?)</span>", m75.group(1), re.S).groups() != fig75:
            fail75("the words of the %s scene's drawing are not the scene's own" % role75)

    # and the two returns of the case a team worked, at the heights of the three
    # figures the resume states, each labelled with its own
    said75 = re.search(r"sustained (\d+)% ROA against a decline from (\d+)% to (\d+)%",
                       " ".join(x for pr in _read_json("content/resume.json")["projects"] for x in pr.get("lines", [])))
    fig75 = re.search(r'<figure class="roa">(.*?)</figure>', home75, re.S)
    if bool(said75) != bool(fig75):
        fail75("the drawing of the two returns and the resume's line that states them do not stand together")
    elif said75:
        held75, from75, to75 = [int(x) for x in said75.groups()]
        labels75 = re.findall(r'<p class="roa-v roa-(\w+)"[^>]*><b>(\d+)%</b>', fig75.group(1))
        if sorted(labels75) != sorted([("from", str(from75)), ("held", str(held75)), ("to", str(to75))]):
            fail75("the returns are labelled %s, the resume states %d, %d and %d" % (
                ", ".join(v for _k, v in labels75), held75, from75, to75))
        flat75 = re.findall(r'<path class="roa-c" d="M0 ([\d.]+)H1000"/>', fig75.group(1))
        fall75 = re.findall(r'<path class="roa-a" d="M0 ([\d.]+)L1000 ([\d.]+)"/>', fig75.group(1))
        if len(flat75) != 2 or len(fall75) != 2 or len(set(flat75)) != 1 or len(set(fall75)) != 1:
            fail75("the two returns are not one line held and one line falling, the same faint and inked")
        else:
            # heights above the foot of the plot, which is nought
            h_c75, h_from75, h_to75 = [100.0 - float(x) for x in (flat75[0], fall75[0][0], fall75[0][1])]
            if h_from75 <= 0 or abs(h_c75 / h_from75 - held75 / from75) > 0.002 or abs(h_to75 / h_from75 - to75 / from75) > 0.002:
                fail75("the lines of the two returns are not at the heights of %d, %d and %d" % (held75, from75, to75))

    # 79. the links between the pieces, on Work. Every piece is read again here
    # with a parser of this check's own, not the harvest the rows are written
    # from: an anchor in the text of one piece whose address is another piece
    # is a link, and what the build put around the text is not text. Each row
    # must carry exactly the pieces its own text links to; each group must
    # print how many links it holds; the line over the list must print how
    # many there are; each row's count of linked pieces must be how many
    # different pieces it is joined to; and no link may join two groups,
    # because site.js draws inside a group and would leave that one out.
    t79 = T["weave"] = {"links": 0, "rows": 0, "joined": 0, "groups": [], "wrong": 0}

    def fail79(message):
        t79["wrong"] += 1
        problems.append(_p("79", "library.html: " + message))

    class _Links79(html.parser.HTMLParser):
        """The addresses of the anchors a piece's own text carries: what stands
        between a pair of the build's own comment marks, and what stands in a
        header bar, a menu, a footer, a script or a dialog, is passed over."""
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.found, self.shut, self.ours = [], [], []

        def handle_comment(self, data):
            mark = re.match(r"(/?)__([a-z]+)", data.strip())
            if not mark:
                return
            if not mark.group(1):
                self.ours.append(mark.group(2))
            elif mark.group(2) in self.ours:
                del self.ours[self.ours.index(mark.group(2)):]

        def handle_starttag(self, tag, attrs):
            at = dict(attrs)
            if tag in ("nav", "footer", "script", "style", "template") or (tag == "dialog" or at.get("role") == "dialog"):
                self.shut.append([tag, 1])
            elif self.shut and tag == self.shut[-1][0]:
                self.shut[-1][1] += 1
            if tag == "a" and not self.shut and not self.ours and at.get("href"):
                self.found.append(at["href"])

        def handle_endtag(self, tag):
            if self.shut and tag == self.shut[-1][0]:
                self.shut[-1][1] -= 1
                if not self.shut[-1][1]:
                    self.shut.pop()

    look("79", "library.html")
    try:
        slug79 = {p["url"]: p["slug"] for p in P if "/" not in p["url"]}
        said79 = {}
        for p in P:
            if p["url"] not in slug79 or not os.path.exists(os.path.join(OUT, p["url"])):
                continue
            reader79 = _Links79()
            reader79.feed(open(os.path.join(OUT, p["url"]), encoding="utf-8", errors="ignore").read())
            to79 = {slug79.get(urllib.parse.urlsplit(h).path[2:] if h.startswith("./") else urllib.parse.urlsplit(h).path)
                    for h in reader79.found if not urllib.parse.urlsplit(h).netloc}
            said79[p["slug"]] = to79 - {None, p["slug"]}
        pairs79 = {(a, b) for a, bs in said79.items() for b in bs}
        t79["links"] = len(pairs79)
        home79 = {p["slug"]: p["surface"] for p in P}
        lib79 = open(os.path.join(OUT, "library.html"), encoding="utf-8").read()
        for a79, b79 in sorted(pairs79):
            if home79[a79] != home79[b79]:
                fail79("%s links to %s, which stands in another group, and no curve can be drawn between two groups" % (a79, b79))
        rows79 = {}
        for part79 in re.findall(r"<li data-kind=.*?(?=<li |</ol>)", lib79, re.S):
            open79 = part79[:part79.index(">")]
            who79 = slug79.get(html.unescape(re.search(r'<h3><a href="([^"]*)"', part79).group(1)))
            carried79 = (re.search(r' data-to="([^"]*)"', open79) or [None, ""])[1].split()
            rows79[who79] = carried79
            if len(carried79) != len(set(carried79)) or set(carried79) != said79.get(who79, set()):
                gone79 = sorted(said79.get(who79, set()) - set(carried79))
                more79 = sorted(set(carried79) - said79.get(who79, set()))
                fail79("the row of %s carries %d links and its text makes %d%s" % (
                    who79, len(carried79), len(said79.get(who79, set())),
                    "".join("; %s %s" % (w, s) for w, l in (("missing", gone79), ("not in the text:", more79)) for s in l[:1])))
            near79 = len({b if a == who79 else a for a, b in pairs79 if who79 in (a, b)})
            t79["joined"] += 1 if near79 else 0
            shown79 = re.findall(r">Linked pieces: (\d+)<", part79)
            if shown79 != ([str(near79)] if near79 else []):
                fail79("the row of %s prints %s linked pieces and is joined to %d" % (who79, ", ".join(shown79) or "no", near79))
        t79["rows"] = len(rows79)
        if set(rows79) != set(home79) or None in rows79:
            fail79("the list holds %d of the %d pieces" % (len(set(rows79) & set(home79)), len(home79)))
        for key79 in PROFILE_ORDER:
            here79 = sum(1 for a, b in pairs79 if home79[a] == key79 and home79[b] == key79)
            if key79 not in home79.values():
                continue
            t79["groups"].append(here79)
            head79 = re.search(r'<section class="lgroup[^>]*data-group="%s".*?<span class="gcount">(.*?)</span></div>' % key79, lib79, re.S)
            text79 = html.unescape(re.sub(r"<[^>]+>", "", head79.group(1))) if head79 else ""
            want79 = "%d pieces" % sum(1 for v in home79.values() if v == key79) + (", %d link%s" % (here79, "" if here79 == 1 else "s") if here79 else "")
            if text79 != want79:
                fail79("the %s group says %r and holds %s" % (key79, text79, want79))
        line79 = re.search(r'<p class="wv-key"><b>(\d+)</b> links? between them', lib79)
        if not line79 or int(line79.group(1)) != len(pairs79):
            fail79("the line over the list says %s links and the pieces make %d" % (line79.group(1) if line79 else "nothing of", len(pairs79)))
    except (AttributeError, ValueError, KeyError, IndexError, TypeError, OSError) as e79:
        fail79("the links between the pieces cannot be checked: %s" % e79)

    # 33. the editor. admin.html is hand-maintained and the build never
    # writes it. Held here: the file is byte-identical to the bytes this run
    # started from; it is a whole document (the doctype at one end, </html> at
    # the other, every script and style block closed); every stylesheet,
    # script and local asset it references resolves to a file here; every
    # custom property its own styles read is defined by a stylesheet it loads
    # or by the page; every element id its script names as a literal is in
    # its markup; each inline script parses (node --check, when node is on
    # the path; the tally says whether it was, and without node the
    # falsification for it is missed and the row prints untested); it invites
    # no index (noindex on the page, Disallow in robots.txt); the worker the
    # build writes never stores it and the offline copy never lists it. What
    # the page does when opened (console errors, exceptions, failed requests,
    # its controls) is the audit's to measure, under the register's editor
    # row.
    t33 = T["editor"] = {"files": 0, "bytes": 0, "rewritten": 0, "refs": 0, "broken": 0, "tokens": 0,
                         "undefined": 0, "ids": 0, "missing": 0, "scripts": 0, "unparsed": 0,
                         "parsed_by": "node" if shutil.which("node") else "none"}

    def _scripts_parse(text):
        # Only the blocks a browser runs as script: one carrying a type that is
        # not JavaScript is data (a JSON payload is the case on the generated
        # pages) and is not parsed as a program.
        node = shutil.which("node")
        bad = []
        for i, m in enumerate(re.finditer(r"<script\b([^>]*)>(.*?)</script>", text, re.S | re.I)):
            attrs, src = m.group(1), m.group(2)
            mt = re.search(r'\btype\s*=\s*"([^"]*)"', attrs, re.I)
            if mt and mt.group(1).strip().lower() not in ("", "text/javascript", "application/javascript", "module"):
                continue
            if not src.strip():
                continue
            t33["scripts"] += 1
            if not node:
                continue
            fd, tmp = tempfile.mkstemp(suffix=".js")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(src)
            try:
                r = subprocess.run([node, "--check", tmp], capture_output=True, text=True, timeout=60)
            finally:
                os.unlink(tmp)
            if r.returncode != 0:
                lines = [ln.strip() for ln in (r.stderr or "").strip().splitlines() if ln.strip()]
                why = next((ln for ln in lines if "Error" in ln), lines[0] if lines else "did not parse")
                bad.append((i + 1, why[:120]))
        return bad

    for f in PROTECTED:
        look("33", f)
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            problems.append(_p("33", f"{f}: missing"))
            continue
        raw = open(path, "rb").read()
        text = raw.decode("utf-8", errors="ignore")
        t33["files"] += 1
        t33["bytes"] += len(raw)
        was = _PROTECTED_BYTES.get(f)
        if was is None:
            problems.append(_p("33", f"{f}: was not on disk when the build started"))
        elif raw != was:
            t33["rewritten"] += 1
            problems.append(_p("33", f"{f}: the build rewrote it ({len(was):,} bytes became {len(raw):,}); no build step may write the editor"))
        stripped = text.strip()
        if not stripped.lower().startswith("<!doctype html>") or not stripped.lower().endswith("</html>"):
            problems.append(_p("33", f"{f}: is not a whole document; it must open with the doctype and close with </html>"))
        for tag in ("script", "style"):
            opened = len(re.findall(r"<%s\b" % tag, text, re.I))
            closed = len(re.findall(r"</%s>" % tag, text, re.I))
            if opened != closed:
                problems.append(_p("33", f"{f}: {opened} <{tag}> tags open and {closed} close"))
        prose = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", text, flags=re.S | re.I)
        for m in re.finditer(r'(?:href|src)="([^"]+)"', prose):
            u = local(m.group(1))
            if u:
                t33["refs"] += 1
                if u not in files:
                    t33["broken"] += 1
                    problems.append(_p("33", f"{f}: references {u}, which is not a file here"))
        defined = set(re.findall(r"(--[A-Za-z0-9_-]+)\s*:", text))
        for sheet in re.findall(r'<link rel="stylesheet" href="([^"?]+)', text):
            sp = os.path.join(OUT, sheet)
            if os.path.exists(sp):
                defined |= set(re.findall(r"(--[A-Za-z0-9_-]+)\s*:", open(sp, encoding="utf-8", errors="ignore").read()))
        for tok in sorted(set(re.findall(r"var\((--[A-Za-z0-9_-]+)", text))):
            t33["tokens"] += 1
            if tok not in defined:
                t33["undefined"] += 1
                problems.append(_p("33", f"{f}: reads {tok}, which no stylesheet it loads defines"))
        ids = set(re.findall(r'\bid="([^"]+)"', prose))
        for name in sorted(set(re.findall(r"(?:\$|getElementById)\(\s*'([A-Za-z][\w-]*)'\s*\)", text))):
            t33["ids"] += 1
            if name not in ids:
                t33["missing"] += 1
                problems.append(_p("33", f"{f}: its script asks for #{name}, which its markup does not carry"))
        for which, why in _scripts_parse(text):
            t33["unparsed"] += 1
            problems.append(_p("33", f"{f}: script block {which} does not parse: {why}"))
        if not re.search(r'<meta name="robots" content="[^"]*noindex', text):
            problems.append(_p("33", f"{f}: carries no noindex"))
    robots33 = page_robots()
    m33 = re.search(r"const NEVER_STORED\s*=\s*\[(.*?)\]", SW_TEMPLATE, re.S)
    never33 = set(re.findall(r'"([^"]+)"', m33.group(1))) if m33 else set()
    off33 = set(offline_files())
    for f in PROTECTED:
        if f"Disallow: /{f}" not in robots33:
            problems.append(_p("33", f"robots.txt: does not disallow /{f}"))
        if f not in never33:
            problems.append(_p("33", f"sw.js: the worker the build writes does not name {f} among the files it never stores"))
        if f in off33:
            problems.append(_p("33", f"offline-manifest.json: the offline copy lists {f}"))

    # 29. every glyph on the controls page is a record. The page wall and the
    # falsification ledger are parsed back from the rendered page and each
    # glyph is compared with the record it stands for: the check's per-page
    # outcome, the audit's current measurement, or the falsification's
    # result, with the glyph vocabulary stated here a second time on purpose,
    # so the page is held to the records and not to the code that drew it.
    # Nor may a measure be graded in the browser and not here: without a rule in
    # claims.page_ok every fault planted for it is printed as not caught.
    cpath = os.path.join(OUT, "controls.html")
    look("29", "controls.html")
    for key29, why29 in claims.ungraded():
        problems.append(_p("29", "controls.html: the browser measure %s has %s, so its planted faults are counted wrongly" % (key29, why29)))
    t29 = T["instrument"] = {"glyphs": 0, "pages": 0, "columns": 0, "disagree": 0, "falsifications": 0, "ledger_disagree": 0}
    if not os.path.exists(cpath):
        problems.append(_p("29", "controls.html: missing"))
    else:
        ctext = open(cpath, encoding="utf-8", errors="ignore").read()
        cctx = _claims_ctx(problems)
        st29, R29 = cctx["audit"], check_site.records
        decl29 = set(DECLARED.get("overflow") or [])
        rt_keys = {lab: key for key, lab in claims.RUNTIME_COLS}
        wall = re.search(r'<table class="inst" id="page-wall">(.*?)</table>', ctext, re.S)
        if not wall:
            problems.append(_p("29", "controls.html: carries no page wall"))
        else:
            cols = re.findall(r'<th scope="col" class="ic ic-(build|runtime)"><span>([^<]+)</span></th>', wall.group(1))
            t29["columns"] = len(cols)
            seen_pages, shown = set(), 0
            colsum = {lab: 0 for _k, lab in cols}
            for m in re.finditer(r'<tr class="ir ir-\w+"><th scope="row" class="ip"><a href="([^"]+)">[^<]*</a></th>(.*?)</tr>', wall.group(1), re.S):
                page = m.group(1)
                cells = re.findall(r'<td class="g (g-[hxqdn])">([^<]*)</td>', m.group(2))
                t29["pages"] += 1
                seen_pages.add(page)
                if len(cells) != len(cols):
                    problems.append(_p("29", f"controls.html: {page} shows {len(cells)} glyph cells under {len(cols)} columns"))
                    continue
                for (kind, lab), (cls, glyph) in zip(cols, cells):
                    if glyph:
                        t29["glyphs"] += 1
                        colsum[lab] += 1
                    if kind == "build":
                        v = R29.get(lab, {}).get(page)
                        if lab == "29" and page == "controls.html":
                            v = None   # a check does not grade its own glyph
                        exp = "" if v is None else ("#" if v else "x")
                    else:
                        key = rt_keys.get(lab)
                        # which pages a runtime key applies to is said once, in claims.py
                        applies = key is not None and page in claims.runtime_pages(key, SHELL_PAGES, cctx["all_pages"], cctx["aux_pages"])
                        if not applies:
                            exp = ""
                        elif page in st29["fresh"] and st29["fresh"][page].get(key) is not None:
                            ok = claims.page_ok(key, st29["fresh"][page])
                            exp = "~" if (key == "fit" and not ok and page in decl29) else ("#" if ok else "x")
                        else:
                            exp = "?"
                    if glyph != exp:
                        t29["disagree"] += 1
                        if shown < 5:
                            shown += 1
                            problems.append(_p("29", f"controls.html: {page} under {lab} shows {glyph!r}, the record says {exp!r}"))
            all29 = set(cctx["all_pages"]) | set(cctx["aux_pages"])
            if seen_pages != all29:
                problems.append(_p("29", "controls.html: the wall lists %d pages, the site has %d" % (len(seen_pages), len(all29))))
            foot = re.search(r'<tr class="isum"><th scope="row" class="ip">pages the check looked at</th>(.*?)</tr>', wall.group(1), re.S)
            sums = [int(x) for x in re.findall(r'<td class="is">(\d+)</td>', foot.group(1))] if foot else []
            if sums != [colsum[lab] for _k, lab in cols]:
                problems.append(_p("29", "controls.html: the wall's column totals are not the count of its glyphs"))
        ledg = re.search(r'<table class="inst inst-ledger" id="falsifications">(.*?)</table>', ctext, re.S)
        if not ledg:
            problems.append(_p("29", "controls.html: carries no falsification ledger"))
        else:
            neg29 = cctx["negatives"]
            rt_names = {lab: key for key, lab in claims.RUNTIME_COLS} | {"O": "offline"}
            for m in re.finditer(r'<tr><th scope="row" class="ip">([^<]+)</th><td class="ig">(.*?)</td><td class="is">([^<]*)</td>', ledg.group(1), re.S):
                name, glyphs, count = m.group(1), re.findall(r'class="g (g-[hxqdn])"', m.group(2)), m.group(3)
                if name.startswith("check "):
                    cases = neg29["build"].get(name[6:], [])
                else:
                    cases = neg29["runtime"].get(name, [])
                exp = ["g-q" if not c.get("current") else ("g-h" if c.get("caught") else "g-x") for c in cases] or ["g-n"]
                t29["falsifications"] += len(cases)
                if glyphs != exp:
                    t29["ledger_disagree"] += 1
                    problems.append(_p("29", f"controls.html: the ledger line for {name} shows {len(glyphs)} glyph(s) that are not the record's"))

    # 13. no numeral in shell copy is typed. Every numeral of two or more
    # digits, or carrying a decimal or a thousands separator, on a generated
    # page must be a value the build computed, or a figure a piece states in
    # its own text where the shell quotes that piece. One-digit numerals are
    # left alone: note references and the small counts of a sentence.
    # The scan itself runs in main's fixpoint, on the pages as written from
    # this round's records, so the register's and the instrument's numbers
    # are known to it from the very records that produced them (read from the
    # computed strings, never from a claim sentence). Here the check records
    # its coverage and the previous scan's count for the register's row.

    return sorted(set(problems))


_NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+|\d{3,})(?![\w])")
# two-digit numerals, held to the same registry wherever they stand in shell
# prose; one-digit numerals stay free (note references, "the 6 above")
_SMALL = re.compile(r"(?<![\w.,])(\d{2})(?![\w.,%])")


@remember
def _readable_text(raw):
    raw = re.sub(_HIRE_BLOCK, "", raw, flags=re.S)
    raw = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def _num(s):
    return round(float(s.replace(",", "")), 6)


def _piece_numbers(url):
    """Every numeral a piece states in its own readable text, as values, so a
    shell caption that says 0.20 matches a piece that says 0.2. The text a
    piece draws inside its figures counts as stated: a lifted figure's
    restated numbers are held to it."""
    path = os.path.join(OUT, url)
    if not os.path.exists(path):
        return set()
    return _numbers_in(open(path, encoding="utf-8", errors="ignore").read())


@remember
def _numbers_in(raw):
    # Contact details are not evidence for a number quoted from a piece.
    text = _readable_text(raw)
    for sv in re.findall(r"<svg\b.*?</svg>", raw, flags=re.S | re.I):
        text += " " + " ".join(figure_numbers(sv))
    return {_num(x) for x in _NUM.findall(text)} | \
        {_num(x) for x in re.findall(r"(?<![\w.])(\d{1,2}(?:\.\d+)?)(?![\w])", text)}


# A figure an owner's field quotes from its piece is held to the place the
# piece says it, not only to the value: "5.5 per cent short" is not licensed
# by an equity risk premium of 5.50 per cent elsewhere on the same page. The
# piece must state the value with the same unit, and the forty characters on
# either side must share a word with the forty on either side in the field.
_CTX_SPAN = 40
_CTX_NUMERAL = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\w])")
_CTX_PERCENT = re.compile(r"\s*(?:%|per\s*cent\b)", re.I)
_CTX_WORD = re.compile(r"[a-z][a-z'&-]{2,}")
_CTX_COMMON = frozenset("""
    the and for are was but not its all one two any can our out who how has had
    that this with from than into over under which where when what were their there
    them they have been being also only more most such each other these those about
    after before between across within without upon onto your ours here then just
    very will would could should does done make made page piece rather because while
    per cent percent""".split())


def _ctx_words(s):
    return {w[:5] for w in _CTX_WORD.findall(s.lower()) if w not in _CTX_COMMON}


def _piece_flat_text(url):
    """A piece's readable text with its whitespace run together, so a span of
    characters around a numeral means the same thing in any piece."""
    path = os.path.join(OUT, url)
    if not os.path.exists(path):
        return ""
    return re.sub(r"\s+", " ", _readable_text(open(path, encoding="utf-8", errors="ignore").read()))


def _stated_in_context(field, m, url):
    """True when the piece states the numeral the match m found in field
    with the same unit and beside a word the field also uses."""
    value, start, end = _num(m.group(1)), m.start(1), m.end(1)
    percent = bool(_CTX_PERCENT.match(field, end))
    near = _ctx_words(field[max(0, start - _CTX_SPAN):end + _CTX_SPAN])
    text = _piece_flat_text(url)
    for q in _CTX_NUMERAL.finditer(text):
        if _num(q.group(1)) != value or bool(_CTX_PERCENT.match(text, q.end(1))) != percent:
            continue
        if near & _ctx_words(text[max(0, q.start(1) - _CTX_SPAN):q.end(1) + _CTX_SPAN]):
            return True
    return False


def _known_numbers():
    vals = set()
    def add(x):
        if isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            vals.add(round(float(x), 6)); vals.add(float(round(x)))
        elif isinstance(x, dict):
            for v in x.values(): add(v)
        elif isinstance(x, (list, tuple, set)):
            for v in x: add(v)
        elif isinstance(x, str):
            for m in _NUM.findall(x): vals.add(_num(m))
            for m in _SMALL.findall(x): vals.add(_num(m))
    add(case_coverage()); add(len(CASE_SLOTS))
    # the two review consoles print the size of the set under each of them
    add([len(review_cards("primary")), len(review_cards("supporting")),
         len(featured_pieces())])
    for _cid, _t, _pr in CAP_BLOCKS:
        add(capability_evidence(_cid))
    # the four capability sets read as sets: the citations, the distinct
    # pieces under them, how many carry two, and what none of them reaches
    _ov = capability_overlap()
    add([_ov["citations"], _ov["distinct"], _ov["shared"], _ov["most"], _ov["uncited"]])
    add([len(v) for v in _ov["sets"].values()])
    add([pr["n"] for pr in _ov["pairs"]])
    # the definitions the colophon lists, and the chain drawn beside them
    add([len(colo_defs()), len(DEFS), len(measured_keys()), len(DERIVED_KEYS), len(METRICS)])
    add([len(P), TOTAL_WORDS, TOTAL_FIGS, TOTAL_TBLS, CHECKPOINTS, DOC_MIN, WPM,
         FONT_BYTES, FONT_CODEPOINTS, N_TOOLS, N_PWA, N_INDEP, N_COURSE, N_PERSONAL,
         len(COURSES), UNIT, len(SHELL_PAGES), 404])
    add([[c["size"], len(c["codepoints"]), c["glyphs"]] + _chrome_weights(c) for c in CHROME_FACES])
    # the colophon's definitions: figure area floor, density bands and floor
    add([6000, 1.0, 3.0, 400])
    add(figs.group_totals()); add(surface_totals())
    for p in P:
        add([p["words"], p["figures"], p["tables"], p["apparatus"],
             p.get("mins"), reading_minutes(p["words"])])
    for c in COURSES:
        cs = [p for p in P if p["c"] == c]
        add([len(cs), sum(p["words"] for p in cs), sum(p["figures"] for p in cs),
             sum(p["tables"] for p in cs),
             sum(1 for p in cs if p["k"] == "Tool"), sum(1 for p in cs if p["k"] != "Tool")])
        add(re.findall(r"\d+", c))
    # the shelves' own subtotals: per kind, and per kind within an origin
    for kind in ("Essay", "Reference", "Tool"):
        ks = [p for p in P if p["k"] == kind]
        add([len(ks), sum(p["words"] for p in ks), sum(p["figures"] for p in ks), sum(p["tables"] for p in ks)])
    cru = [p for p in P if p["slug"] in ("crucible-run-0", "crucible-run-b", "crucible-run-c")]
    add(sum(p["words"] for p in cru))
    add(len(ATLAS.get("points") or [])); add(ATLAS.get("facts") or {})
    add([o["w"] for q in (ATLAS.get("points") or ()) for o in (q.get("owners") or ())])
    add(20)  # Sample 20 button label on Atlas
    add(len(ATLAS.get("edges") or []))
    add(atlas_light_recession())
    for r in ATLAS.get("regions") or []:
        add(r.get("n"))
    off = offline_files()
    add([len(off), round(sum(os.path.getsize(os.path.join(OUT, f)) for f in off) / 1048576)])
    ex = exceptions()
    add([len(ex["fonts"]), len(ex["undrawn"]), ex["undrawn_words"], len(ex["transcripts"]),
         len(ex["tools"]), ex["kinds"]["md"], ex["kinds"]["doc"],
         TRANSCRIPT_WORDS, TOTAL_WORDS + TRANSCRIPT_WORDS, len(P) + len(ex["transcripts"])])
    # the marks: every value the colophon's four ledgers print is read from
    # content/marks or computed by the generator on this build
    add(marks_mod.facts()); add(marks_mod.glyph_facts()); add(marks_mod.seal_facts())
    add(marks_mod.callout_numbers()); add(fingerprint.facts()); add(fingerprint_coverage())
    _gf, _sf = marks_mod.glyph_facts(), marks_mod.seal_facts()
    add([len(marks_mod.callouts()), len(marks_mod.GLYPHS), marks_mod.SEAL_DROP,
         # the count line adds the three families together
         marks_mod.facts()["elements"] + _gf["elements"] + _sf.get("elements", 0),
         len(marks_mod.FILES) + _gf["n"] + (0 if _sf.get("missing") else 1)])
    for r in marks_mod.audit()["rows"]:
        add([r["claimed"], r["read"]])
    # the lifted figures, and the tools the drawing reaches
    add([len(STRIP), len(LIFTS)])
    # the lens: each role's piece count in its caption, and the beacons'
    # numbers, which run from the first flagship to the last
    add([len(lens_pieces(r)) for r in LENSES]); add(list(range(1, LENS_FLAGSHIPS + 1)))
    add(lens_finding_numbers()); add(inventory_numbers())
    # the home page's dial: its interval, its start, its odds and its rim's marks
    _dm = __import__("journal_case").dial_model()
    add([_dm["J"] / 100, _dm["start"] / 100, _dm["chance"], _dm["rings"], len(_dm["rows"]), len(_dm["picks"])])
    add([v // 100 for v in range(0, _dm["J"], 50000)])
    _wd, _crossing, _prior = wood_facts()
    add([255, 256, _crossing, round(abs(_prior), 3)])
    # the exhibits: the return's line numbers and the lever the bridge names
    # last; and each further result, whose proof check 59 finds in its piece
    add([int(k) for k in _read_json("content/sign-case.json")["lines"]])
    add(float(_read_json("content/valuation-output.json")["bridge"]["terminal_growth_average"]))
    # the value map: its labelled contours, the close and the corners
    _g, _close, _db, _path = value_map_facts()
    add([_v for _v, _x, _y in scenes.value_map(_g, _close, [])[1]]); add([_close] + list(_db["corners"].values()) + [_db[_k] for _k in ("g_lo", "g_hi", "t_hi", "adj", "published")])
    # the path the relief walks: each step the model gave, and its whole climb
    add(_path["value_per_share"] + [round(_path["value_per_share"][-1] - _path["value_per_share"][0], 2)])
    add([t / 10.0 for t in _path["terminal_growth_tenths_of_a_percent"]] + [_path["growth_capex_share_percent"]])
    add([r["fig"] for r in _read_json("content/results.json")["rows"]])
    # the plate specification's kernel widths, cutoff and gain
    add(plate_field_numbers())
    add([len(x) for x in tools_drawn()])
    add(LEDGER.get("summary") or {})
    add(built_from_counts([p for p in P if p["surface"] == "course"]))
    # the register's numbers: every tally the checks kept on this run, what
    # the browser audit recorded for the pages whose record is current, the
    # sums the register prints over them, and the negatives' counts. Check
    # 13 runs after every other check, so the tallies are complete; the
    # register on the page was printed from the previous round of the
    # fixpoint, and the round that settles is the one whose numbers agree.
    add(getattr(check_site, "tally", {}))
    # the check identifiers the register and the instrument print ("check
    # 43"): the ids the checks recorded on this run. Until a check was added
    # alongside a new piece, they passed only where some count happened to
    # share the numeral
    add(sorted(getattr(check_site, "records", {}) or {}))
    return vals


# Check 13 also reads small numbers, dates, T1 and amounts like $575M
# within each cell. A match elsewhere on the page cannot clear a cell.
_PROOF_NUMBER = re.compile(r"[$]?\d+(?:,\d{3})*(?:\.\d+)?[KMB%+]?")


def _practice_captions(out, quoted):
    with open(os.path.join(OUT, "index.html"), encoding="utf-8") as f:
        raw = f.read()
    cells = {}
    for _tag, key, body in re.findall(r'<(aside|div) class="(?:rproof|paid|tm-1)"[^>]*\sdata-practice="([^"]+)"[^>]*>(.*?)</\1>', raw, re.S):
        # the count drawn large beside the paid work repeats its line and is
        # hidden from a reader who hears the line, so it is read once here
        body = re.sub(r'<p class="paid-n" aria-hidden="true">[^<]*</p>', " ", body)
        cells.setdefault(html.unescape(key), []).append(html.unescape(re.sub(r"<[^>]+>", " ", body)))
    base = LENS_ALL.get("practice") or []
    told = set()
    for rid, cell, ref in practice_cells():
        if rid != "all" and ref in base and cell not in cells:
            continue  # printed once, above every role
        name = f"index.html: {cell}"
        rendered = cells.pop(cell, [])
        try:
            proof = resolve_practice(ref)
        except (KeyError, IndexError, TypeError, ValueError, OSError) as error:
            out.append(f"{name} cannot resolve {ref}: {error}")
            continue
        if len(rendered) != 1:
            out.append(f"{name} expected one proof, found {len(rendered)}")
            continue
        text = rendered[0]
        # a project cited twice prints its figure once, over both its lines
        fields = ("line",) if proof["role"] in told else ("value", "unit", "when", "role", "employer", "note", "line")
        told.add(proof["role"])
        source = " ".join(proof.get(k) or "" for k in fields)
        actual, expected = _PROOF_NUMBER.findall(text), _PROOF_NUMBER.findall(source)
        if actual != expected:
            out.append(f"{name} prints {actual}, expected {expected} from {ref['from']}")
        if ref["from"] != "valuation-output":
            entry = practice_entry(ref)
            # A changed proof is rendered immediately. Hold it independently
            # to the underlying entry, excluding the proof itself.
            evidence = " ".join([entry.get(k, "") for k in ("title", "employer", "when", "note")]
                                + entry["lines"])
            missing = set(actual) - set(_PROOF_NUMBER.findall(evidence))
            if missing:
                out.append(f"{name} quotes {sorted(missing)} absent from {entry['title']} in content/resume.json")
            if entry.get("note") and len(fields) > 1 and entry["note"] not in text:
                out.append(f"{name} omits the project credit from content/resume.json")
        for token in expected:
            quoted.add(_num(token.strip("$KMB%+")))
    for cell in cells:
        out.append(f"index.html: unconfigured proof {cell}")


def _typed_numerals(extra_known=None):
    out = []
    known = _known_numbers() | set(extra_known or ())
    years = {float(y) for y in range(1900, 2031)}
    # what the shell quotes from pieces: the owner's own fields, and lifted captions
    quoted = set()
    _practice_captions(out, quoted)
    for p in P:
        stated = _piece_numbers(p["url"])
        for k in ("t", "s", "blurb", "demo", "tags"):
            # each tag is its own label, so its words are its own context
            fields = (p.get(k) or []) if k == "tags" else [str(p.get(k) or "")]
            for field in fields:
                for m in list(_NUM.finditer(field)) + list(_SMALL.finditer(field)):
                    n = m.group(1)
                    if _num(n) not in stated:
                        out.append("content/pieces.json: %s.%s quotes %s, which %s does not state"
                                   % (p["slug"], k, n, p["url"]))
                    elif not _stated_in_context(field, m, p["url"]):
                        out.append("content/pieces.json: %s.%s quotes %s, which %s states only "
                                   "away from it: no %s%s in the piece sits beside a word the field uses"
                                   % (p["slug"], k, n, p["url"], n,
                                      " per cent" if _CTX_PERCENT.match(field, m.end(1)) else ""))
                    else:
                        quoted.add(_num(n))
    for text, href in CAPTIONS:
        stated = _piece_numbers(href)
        for m in _NUM.findall(text) + _SMALL.findall(text):
            if _num(m) in stated:
                quoted.add(_num(m))
            else:
                out.append("lifted caption for %s quotes %s, which the piece does not state"
                           % (href, m))
    # the review map's archetypes, domains, callouts and notes are sentences
    # about one piece each, and are held to that piece exactly as a lifted
    # caption is: a callout may say a number only if the piece says it too
    for _side in ("primary", "supporting"):
        for _d in (REVIEW.get(_side) or ()):
            _p38 = CASE_BY_SLUG.get(_d.get("slug"))
            if not _p38:
                continue
            stated = _piece_numbers(_p38["url"])
            for _k in ("archetype", "domain", "signal", "plain", "callout", "note", "route_label"):
                for m in _NUM.findall(str(_d.get(_k) or "")) + _SMALL.findall(str(_d.get(_k) or "")):
                    if _num(m) in stated:
                        quoted.add(_num(m))
                    else:
                        out.append("content/review.json: the %s of %s quotes %s, which %s does not "
                                   "state" % (_k, _d["slug"], m, _p38["url"]))
    # the plates on the selected-work page are held the same way: a number
    # beside a drawing is a number the piece it draws states
    if os.path.exists(os.path.join(OUT, "selected.html")):
        with open(os.path.join(OUT, "selected.html"), encoding="utf-8") as _fh:
            _plates = re.findall(r'<figure class="pl" data-plate="([^"]+)">(.*?)</figure>', _fh.read(), re.S)
        for _slug, _drawn in _plates:
            if _slug not in CASE_BY_SLUG:
                continue
            stated = _piece_numbers(CASE_BY_SLUG[_slug]["url"])
            _drawn = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<svg\b.*?</svg>", " ", _drawn, flags=re.S)))
            for m in _NUM.findall(_drawn) + _SMALL.findall(_drawn):
                if _num(m) in stated:
                    quoted.add(_num(m))
                elif not 1900 <= _num(m) <= 2030:
                    out.append("selected.html: the plate of %s prints %s, which %s does not state"
                               % (_slug, m, CASE_BY_SLUG[_slug]["url"]))
    # the resume states figures nothing here can measure: a client count, a
    # deal size, a return on assets. They are the author's, declared in
    # content/resume.json, and are held to that file the way a lifted caption
    # is held to its piece. Only the strings the page actually renders are
    # taken, so a numeral loose in the file's own notes is not a licence.
    _rd = RESUME_D
    _res_text = []
    for _e in (_rd.get("education") or []):
        _res_text += [_e.get("credential") or "", _e.get("institution") or "", _e.get("note") or "",
                      _res_dates(_e)] + list(_e.get("awards") or []) + list(_e.get("activities") or [])
        for _c in (_e.get("coursework") or []):
            _res_text += [_c.get("label") or ""] + list(_c.get("items") or [])
    for _e in (_rd.get("experience") or []):
        _pr = _e.get("proof") or {}
        _res_text += [_e.get("employer") or "", _e.get("place") or "", _e.get("title") or "",
                      _res_dates(_e), _pr.get("value") or "", _pr.get("unit") or "",
                      _pr.get("when") or "", _pr.get("line") or ""] + list(_e.get("lines") or [])
    for _e in (_rd.get("projects") or []):
        _res_text += [_e.get("title") or "", _e.get("when") or "", _e.get("note") or ""] + list(_e.get("lines") or [])
    for _g in (_rd.get("skills") or []) + (_rd.get("service") or []):
        _res_text += [_g.get("group") or ""] + list(_g.get("items") or [])
    _res_nums = set()
    for _t in _res_text:
        for m in _NUM.findall(str(_t)) + _SMALL.findall(str(_t)):
            quoted.add(_num(m))
            _res_nums.add(_num(m))
    # a kicker is Alex's own line above the headline for one lens; a number in
    # it is held to the resume or to the pieces that lens names, as a review
    # callout is held to its piece, so a kicker cannot license a number
    for lens in LENSES:
        kicker = lens.get("kicker") or ""
        stated = set()
        for p in lens_pieces(lens):
            stated |= _piece_numbers(p["url"])
        for m in _NUM.findall(kicker) + _SMALL.findall(kicker):
            if _num(m) in _res_nums or _num(m) in stated:
                quoted.add(_num(m))
            else:
                out.append("content/pieces.json: %s.kicker quotes %s, which neither "
                           "content/resume.json nor that lens's pieces state" % (lens["id"], m))

    # the case map quotes each piece's own headings, so a numeral inside one is
    # the piece's, not this build's; the quote is held to the piece all the same
    for slug in (CASES.get("cases") or {}):
        if slug not in CASE_BY_SLUG:
            continue
        href = CASE_BY_SLUG[slug]["url"]
        stated = _piece_numbers(href)
        for r in case_rows(slug):
            if r["kind"] != "sec":
                continue
            for m in _NUM.findall(r["text"]) + _SMALL.findall(r["text"]):
                if _num(m) in stated:
                    quoted.add(_num(m))
                else:
                    out.append("the case map quotes %s from a heading of %s, which the piece "
                               "does not state" % (m, href))
    checked = 0
    for f in SHELL_PAGES:
        path = os.path.join(OUT, f)
        if not os.path.exists(path):
            continue
        raw = open(path, encoding="utf-8", errors="ignore").read()
        # the atlas index is the pieces' own headings, which are content
        raw = re.sub(r'<section class="areg".*?</section>', " ", raw, flags=re.S)
        # the last pass's notes on the colophon are a record reproduced as
        # written; their numerals are the pass's own, not this build's
        raw = re.sub(r'<section[^>]*id="limits".*?</section>', " ", raw, flags=re.S)
        raw = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
        # the statement rows are numbered by position, which is a count of
        # the list, not a quantity; the number is cut out before the scan
        raw = re.sub(r'<span class="num tnum">\d+</span>', " ", raw)
        # a check's number on the controls page names the check; it is an
        # identifier, not a quantity, and is cut out the same way: the
        # register's "check N" cells, the instrument's row heads and its
        # column heads. Nothing else in those cells is exempt.
        raw = re.sub(r'(<td class="rg-by">)checks? [0-9a-z, ]+(</td>)', r"\1\2", raw)
        raw = re.sub(r'(<th scope="row" class="ip">)check [0-9a-z]+(</th>)', r"\1\2", raw)
        raw = re.sub(r'(<th scope="col" class="ic[^"]*"><span>)[0-9a-z]+(</span>)', r"\1\2", raw)
        # the telephone number is an address, not a quantity. Only the number
        # content/pieces.json records, inside the link that dials it, is cut out
        if PHONE:
            raw = re.sub(r'(<a[^>]*%s)%s(</a>)' % (re.escape(phone_link()[2:].split(">")[0].strip() + ">"), re.escape(esc(PHONE))), r"\1\2", raw)
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        for m in _NUM.findall(text) + _SMALL.findall(text):
            checked += 1
            v = _num(m)
            if v in known or v in years or v in quoted:
                continue
            out.append("%s: prints %s, which the build did not compute and no piece states" % (f, m))
    _typed_numerals.checked = checked
    return out


def write_offline(changed):
    """The full-offline manifest and the worker, from the files as they stand.
    Called after the register settled, because both digest every file the
    offline copy holds, the colophon among them; and on its own by
    --offline-only, which build/audit.js uses to turn a copy of the tree with
    one changed page into the next generation a publish would produce."""
    # The full-offline manifest: every file a reader needs to hold the whole
    # site on a phone, from the one selection rule offline_files() states.
    off_files = offline_files()
    _oh = hashlib.sha1()
    digests = {}
    for f in off_files:
        _oh.update((f + str(os.path.getsize(os.path.join(OUT, f)))).encode())
        with open(os.path.join(OUT, f), "rb") as fh:
            digests[f] = hashlib.sha1(fh.read()).hexdigest()[:12]
    off_bytes = sum(os.path.getsize(os.path.join(OUT, f)) for f in off_files)
    # a digest per file, so a saved copy can refresh only what changed
    off = json.dumps({"version": _oh.hexdigest()[:12],
                      "bytes": off_bytes,
                      "files": off_files,
                      "digests": digests}, indent=1)
    offpath = os.path.join(OUT, "offline-manifest.json")
    if (not os.path.exists(offpath)) or open(offpath, encoding="utf-8").read() != off:
        open(offpath, "w", encoding="utf-8").write(off)
        changed.append("offline-manifest.json")

    # The page cache is named by a digest of the CONTENTS of every file the
    # offline copy holds, computed here, after the piece pass, for the same
    # reason the CORE digest is. It used to be the constant "site-pages-v1",
    # which the activate filter exempted, so every page a reader had ever
    # loaded persisted across every build and was served cache-first: two
    # generations of the site in one session. A size digest would not do:
    # 483,735 and 483,784 are the same number of characters.
    _ph = hashlib.sha1()
    for f in off_files:
        with open(os.path.join(OUT, f), "rb") as fh:
            _ph.update(f.encode("utf-8") + fh.read())
    sw = page_sw(_ph.hexdigest()[:12])
    swpath = os.path.join(OUT, "sw.js")
    if (not os.path.exists(swpath)) or open(swpath, encoding="utf-8").read() != sw:
        open(swpath, "w", encoding="utf-8").write(sw)
        changed.append("sw.js")



def main():
    # First, because it writes anchor ids into the pieces themselves and every
    # later pass reads those files. Giving a section a name is a content edit,
    # so it happens once and then never again: an id already present is kept.
    atlas_mod.AUTHOR = {"t": NAME, "url": "about.html", "id": "author"}
    ATLAS["points"], ATLAS["regions"], ATLAS["zones"] = (lambda d: (d["points"], d["regions"], d["zones"]))(
        atlas_mod.build(OUT, P)[0])
    ATLAS["edges"] = atlas_mod.edges(OUT, P)
    atlas_mod.write_excerpts(OUT, P, ATLAS["points"])
    atlas_mod.write_resonance_7(OUT, P)

    # The digests have to be known before any page is written, because every
    # page prints them. figures.css is generated by this build, so it is
    # stamped from the text about to be written rather than from the copy on
    # disk, which is still the previous build's.
    figures_css = ("/* Generated from build/figures.json. Do not edit: the next build\n"
                   "   overwrites it. Each lifted figure keeps the colour variables and\n"
                   "   class rules it was drawn against, scoped to its own id so nothing\n"
                   "   leaks into the page around it. The valuation lineage is emitted\n"
                   "   by build/build_site.py from its recorded inputs and outputs. */\n"
                   + strip_css() + "\n" + valuation_lineage_css())
    home_js, home_css = home_parts("js"), home_parts("css")
    undersky_text = undersky_js()
    stamp_assets({"figures.css": figures_css, "home.js": home_js, "home.css": home_css, "undersky.js": undersky_text})

    pages = {"index.html": page_index(), "research.html": page_research(),
             "atlas.html": page_atlas(),
             "coursework.html": page_coursework(), "tools.html": page_tools(),
             "selected.html": page_selected(),
             "library.html": page_library(), "about.html": page_about(),
             "404.html": page_404(),
             "sitemap.xml": page_sitemap(), "robots.txt": page_robots(),
             "figures.css": figures_css, "home.js": home_js, "home.css": home_css, "undersky.js": undersky_text,
             # the mark build/cards.js draws on every link-preview card
             marks_mod.CARD_FILE: marks_mod.card_svg()}
    # the thumb index, read off each page as it was written above
    for name in [k for k in pages if k.endswith(".html")]:
        pages[name] = thumb_index(pages[name], name)
    changed = []
    for name, text in pages.items():
        path = os.path.join(OUT, name)
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        if old != text:
            open(path, "w", encoding="utf-8").write(text)
            changed.append(name)

    transcript_fit = {slug + ".html": narrow_fit(".claim-body-html{overflow-wrap:anywhere}")
                      for slug in exceptions()["transcripts"]}
    for f, css in {**OVERFLOWING, **transcript_fit}.items():
        path = os.path.join(OUT, f)
        if os.path.exists(path) and f not in PROTECTED:
            fit_mobile(path, css)

    n, heads, navs, figs_named, tails, titles = add_returns_everywhere()

    # the islands read Home, the Atlas's sections and the records, so they come
    # last. A record they cannot use leaves the page as it stands: check 81 says
    # why, and the checks that hold that record still get to speak
    isles_path = os.path.join(OUT, isles.PAGE)
    try:
        isles_text = isles.render()
    except (Exception, SystemExit):
        isles_text = open(isles_path, encoding="utf-8").read() if os.path.exists(isles_path) else ""
    if not os.path.exists(isles_path) or open(isles_path, encoding="utf-8").read() != isles_text:
        open(isles_path, "w", encoding="utf-8").write(isles_text)
        changed.append(isles.PAGE)

    # The register on the colophon prints what the checks found, and the
    # checks read the colophon, so the two are run to a fixpoint: check,
    # print the register, rewrite the colophon if it moved, check again. The
    # register's shape does not depend on its numbers, so the second pass
    # settles it; a cap guards the loop all the same, and only the check
    # that ran on the colophon as finally written decides the build.
    all_pages = list(SHELL_PAGES) + [p["url"] for p in P] + [k + ".html" for k in exceptions()["transcripts"]]
    colpath = os.path.join(OUT, "colophon.html")
    ctlpath = os.path.join(OUT, "controls.html")
    respath = os.path.join(OUT, "resume.html")
    started_with = {pth: (open(pth, encoding="utf-8").read() if os.path.exists(pth) else None) for pth in (colpath, ctlpath, respath)}
    # the two pages are written only here, from the records: written first
    # without them and again with them, every build rewrote the pages
    if not os.path.exists(colpath):
        open(colpath, "w", encoding="utf-8").write(page_colophon())
        changed.append("colophon.html")
    if not os.path.exists(ctlpath):
        open(ctlpath, "w", encoding="utf-8").write("<!DOCTYPE html><html><head><title>Controls</title></head><body><a class=\"skip\" href=\"#main\">Skip to content</a><main id=\"main\"></main></body></html>")
        changed.append("controls.html")
    # the resume prints the register's tallies, so it is written here for the
    # same reason the colophon is: written before the checks it would say zero
    if not os.path.exists(respath):
        open(respath, "w", encoding="utf-8").write(page_resume())
        changed.append("resume.html")
    settled = False
    for _round in range(5):
        problems = check_site()
        ctx = _claims_ctx(problems)
        rows, summary = claims.build(ctx)
        problems = sorted(set(problems + ctx["problems"]))
        meta = (ctx["audit"]["audit"] or {}).get("meta") or {}
        register_html = claims.render(rows, summary, meta, ctx["negatives"])
        instrument_html, counts = claims.render_instrument(ctx)
        new_ctl = page_controls(register_html, instrument_html, counts, summary)
        new_col = thumb_index(page_colophon(summary=summary), "colophon.html")
        new_res = thumb_index(page_resume(summary=summary), "resume.html")
        moved = False
        for path, text, name in ((ctlpath, new_ctl, "controls.html"), (colpath, new_col, "colophon.html"),
                                 (respath, new_res, "resume.html")):
            on_disk = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            if text != on_disk:
                open(path, "w", encoding="utf-8").write(text)
                moved = True
        # check 13, on the pages just written, knowing every number this
        # round's records put on them
        for line in _typed_numerals(claims.known_numbers(ctx)):
            problems.append(_p("13", line))
        problems = sorted(set(problems))
        if not moved:
            settled = True
            break
    if not settled:
        problems.append("controls.html: the register did not settle in five rounds")
    # the first round prints the previous scan's count and is rewritten by the
    # second, so a page counts as rewritten only if it ends up different
    for pth, name in ((ctlpath, "controls.html"), (colpath, "colophon.html"), (respath, "resume.html")):
        if open(pth, encoding="utf-8").read() != started_with[pth] and name not in changed:
            changed.append(name)
    check_site.register = summary

    # the editor is never the build's to write: should any pass have changed
    # a protected file, the bytes the build started from go back, and check
    # 33 has already refused the build that did it
    for _f, _was in _PROTECTED_BYTES.items():
        _pth = os.path.join(OUT, _f)
        _now = open(_pth, "rb").read() if os.path.exists(_pth) else None
        if _was is not None and _now != _was:
            open(_pth, "wb").write(_was)
            problems.append(_p("33", f"{_f}: restored from the bytes the build started with"))
            problems = sorted(set(problems))
    # the verification token is not a page either; put its bytes back if a
    # pass wrote them, and do not fail the build for having done so
    for _f, _was in _VERIFICATION_BYTES.items():
        if _was is None:
            continue
        _pth = os.path.join(OUT, _f)
        _now = open(_pth, "rb").read() if os.path.exists(_pth) else None
        if _now != _was:
            open(_pth, "wb").write(_was)

    write_offline(changed)

    print(f"{len(P)} pieces · {TOTAL_WORDS:,} words · {TOTAL_FIGS} figures · {TOTAL_TBLS} tables")
    print("rewrote: " + (", ".join(changed) if changed else "nothing, pages already current"))
    _gaps = resume_gaps()
    if _gaps:
        print("resume: %s declared and unsupplied in content/resume.json; "
              "the page renders neither" % ", ".join(_gaps))
    if figs_named:
        print(f"accessible names written on {figs_named} figures")
    if navs:
        print(f"section nav rewritten on {navs} "
              f"{'piece' if navs == 1 else 'pieces'}")
    print(f"return navigation checked on {n} standalone pieces, "
          f"head metadata written on {heads}")
    if titles or TITLE_SKIPPED:
        print(f"page title owned on {titles} pieces; the title alone on {len(TITLE_ALONE)}; "
              f"left as written on {len(TITLE_SKIPPED)}" + (":" if TITLE_SKIPPED else ""))
        for slug, cur in TITLE_SKIPPED:
            print(f"  {slug}: {cur}")
    if getattr(add_returns_everywhere, "longs", 0):
        print(f"reading kit (section index, reading position, 66ch measure, print rules) on "
              f"{add_returns_everywhere.longs} pieces over {LONG_WORDS:,} words")
    if tails:
        ok = tails - len({x.split(":")[0] for x in TAIL_PROBLEMS})
        print(f"conversion sentence, footer and search block owned on {tails} converted pieces; "
              f"text outside the blocks byte-identical on {ok} of {tails}")
    inv = getattr(check_site, "invariance", None)
    if inv:
        n_tr = len(exceptions()["transcripts"])
        print(f"invariance: {inv['held']} of {inv['checked']} records hold every numeral, reference, "
              f"label, anchor and result sentence ({len(P)} listed pieces and {n_tr} transcripts); "
              f"{inv['declared']} carry declared strikes")
    if problems:
        # the checks that fired, by id, on one line: what build/negatives.py
        # reads to decide whether a falsification was caught by the check
        # the claim names, rather than by the build failing for any reason
        fired = sorted({m.group(1) for m in (re.match(r"check (\S+):", x) for x in problems) if m},
                       key=lambda k: (int(re.match(r"\d+", k).group(0)), k))
        print(f"\n{len(problems)} problem(s) found. The site was written, but this is broken:")
        if fired:
            print("checks that failed: " + ", ".join(fired))
        for line in problems[:40]:
            print("  " + line)
        if len(problems) > 40:
            print(f"  ... and {len(problems) - 40} more")
        sys.exit(1)
    print("checks passed: every link, canonical, icon and listed file resolves")

if __name__ == "__main__":
    if "--resume-pdf" in sys.argv:
        write_resume_pdf()
        sys.exit(0)
    if "--offline-only" in sys.argv:
        _ch = []
        write_offline(_ch)
        print("offline: " + (", ".join(_ch) if _ch else "nothing, already current"))
        sys.exit(0)
    main()
