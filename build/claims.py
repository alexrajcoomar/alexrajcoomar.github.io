# -*- coding: utf-8 -*-
"""The register of the site's claims about itself, and the instrument that
draws it.

Every sentence the generated pages say about the site is listed here beside
the check that tests it. A claim with a check prints the check's last
result with its denominator: so many links of so many, on so many pages.
A claim with no check prints the word "asserted" where a result would be.
A claim measured in a browser prints "not yet measured for this build" when
the record in content/audit.json is older than the pages it describes.

A check that has never been observed to fail is not evidence that it
operates, so a claim prints "held" only while a current, caught
falsification stands behind every check it cites (content/negatives.json,
written by build/negatives.py and build/audit.js --falsify); with no
falsification on record, or one the check missed, or one recorded against
other code, it prints "untested". The build refuses to publish when a
checked claim fails; the workflow deploys only what the build passed.

The controls page draws the same records as glyphs: one line per page, one
column per check that looks at pages, one glyph per (page, check) the check
covered; and one line per check with a glyph per falsification. Every glyph
is a record, and check 29 reads the rendered page back against the records.
"""
import datetime, hashlib, json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT_PATH = os.path.join(ROOT, "content", "audit.json")
NEG_PATH = os.path.join(ROOT, "content", "negatives.json")
DECL_PATH = os.path.join(ROOT, "content", "declared.json")
# how many roles the site declares: each has a link, a scene and an island
with open(os.path.join(ROOT, "content", "pieces.json"), encoding="utf-8") as _fh:
    ROLES = len(json.load(_fh)["lenses"]["roles"])
# The pages the build generates. build/build_site.py takes SHELL_PAGES from
# this list rather than keeping its own: the two drifted apart the moment a
# page was added to one of them, and a page missing from this copy is a page
# the audit never opens and the register never grades.
SHELL = ["index.html", "research.html", "coursework.html", "tools.html",
         "selected.html", "library.html", "atlas.html", "about.html",
         "resume.html", "colophon.html", "controls.html", "404.html"]
# the pages the register measures on their own terms, each under a row of its
# own: the editor, hand-maintained, and the islands, which the build writes
# (build/isles.py) but which share no frame, style or script with the rest
AUX = ["admin.html", "isles.html"]
# the code a runtime falsification exercises: the audit, this module's
# aggregators, what the pages run, and the editor's page (its falsifications
# edit it); the worker is read with its per-build constants removed
# the pages that carry the undersky, as build_site.UNDERSKY_INK lists them; check 77 holds the two together
UNDERSKIED = ("index.html", "selected.html", "library.html", "about.html")
RUNTIME_CODE = ["build/audit.js", "build/claims.py", "site.js", "site.css", "home.js", "home.css", "undersky.js", "atlas.js", "admin.html", "isles.js", "isles.css"]


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def n(x):
    return format(x, ",") if isinstance(x, int) else str(x)


def _load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def load_audit():
    return _load(AUDIT_PATH, {})


def load_negatives():
    return _load(NEG_PATH, {})


def declared():
    return _load(DECL_PATH, {})


def git_short():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


# ----------------------------------------------------------- the audit --
# What a browser measured, per page, with the fingerprint of the inputs it
# measured. A page whose inputs moved since is unmeasured for this build.

def page_input_digest(out_dir, name, shell):
    """The inputs a runtime measurement of a page depends on. For a piece, its
    own file as rendered, the build's blocks included, and every style sheet
    and script of the site's that it loads.
    A generated page is a function of its sources, so the text of the page
    with what prints the records removed (the register, the instrument and
    the lines under them print the audit, and a measurement must not go
    stale because its own result was printed), plus the stylesheet and the
    scripts it loads."""
    path = os.path.join(out_dir, name)
    if not os.path.exists(path):
        return None
    raw = open(path, encoding="utf-8", errors="ignore").read()
    h = hashlib.sha1()
    if shell:
        raw = re.sub(r'<aside class="register-top".*?</aside>', "", raw, flags=re.S)
        raw = re.sub(r'<section[^>]*id="claims".*?</section>', "", raw, flags=re.S)
        raw = re.sub(r'<section[^>]*id="register".*?</section>', "", raw, flags=re.S)
        raw = re.sub(r'<section[^>]*id="instrument".*?</section>', "", raw, flags=re.S)
        # matched as a class token rather than as the whole attribute: the
        # resume prints the register's tallies too, and a page that carries
        # one of these lines beside a class of its own was going stale on
        # every build for having printed its own result
        raw = re.sub(r'<p class="[^"]*\b(?:audit-line|register-line)\b[^"]*">.*?</p>', "", raw, flags=re.S)
        raw = re.sub(r'\?v=[0-9a-f]{8}', "", raw)
        h.update(raw.encode("utf-8"))
        for dep in ("site.css", "site.js", "atlas.js", "figures.css") + (("home.css", "home.js") if name == "index.html" else ()) + (("undersky.js",) if name in UNDERSKIED else ()):
            dp = os.path.join(out_dir, dep)
            if os.path.exists(dp):
                h.update(open(dp, "rb").read())
    elif name == "isles.html":
        # Home's links to it are pressed too, so they are one of its inputs
        home = open(os.path.join(out_dir, "index.html"), encoding="utf-8", errors="ignore").read()
        h.update(" ".join(re.findall(r'href="(isles\.html[^"]*)"', home)).encode("utf-8"))
        for dep in ("isles.js", "isles.css"):
            h.update(open(os.path.join(out_dir, dep), "rb").read())
        h.update(re.sub(r"\?v=[0-9a-f]{8}", "", raw).encode("utf-8"))
    elif name in AUX:
        # the editor loads the site's stylesheet and nothing else of the site's
        h.update(raw.encode("utf-8"))
        dp = os.path.join(out_dir, "site.css")
        if os.path.exists(dp):
            h.update(open(dp, "rb").read())
    else:
        raw = re.sub(r"\?v=[0-9a-f]{8}", "", raw)
        h.update(raw.encode("utf-8"))
        for dep in re.findall(r'<(?:link\b[^>]*\brel="stylesheet"[^>]*\bhref|script\b[^>]*\bsrc)="([\w./-]+\.(?:css|js))"', raw):
            dp = os.path.join(out_dir, dep)
            if os.path.exists(dp):
                h.update(open(dp, "rb").read())
    return h.hexdigest()[:12]


def sw_input_digest(out_dir):
    """The worker's behaviour, with its per-build constants removed."""
    path = os.path.join(out_dir, "sw.js")
    if not os.path.exists(path):
        return None
    raw = open(path, encoding="utf-8").read()
    raw = re.sub(r'const (VERSION|PAGES)\s*=\s*"[^"]*";', r'const \1 = "";', raw)
    raw = re.sub(r"const FILES\s*=\s*\[.*?\];", "const FILES = [];", raw, flags=re.S)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def runtime_code_digest(out_dir=ROOT):
    h = hashlib.sha1()
    for f in RUNTIME_CODE:
        p = os.path.join(out_dir, f)
        if os.path.exists(p):
            h.update(f.encode()); h.update(open(p, "rb").read())
    h.update((sw_input_digest(out_dir) or "").encode())
    return h.hexdigest()[:12]


def audit_state(out_dir, shell_pages, all_pages):
    """Per measurement, which pages the record covers for this build."""
    audit = load_audit()
    pages = audit.get("pages") or {}
    fresh, stale = {}, {}
    for name in all_pages:
        want = page_input_digest(out_dir, name, name in shell_pages)
        rec = pages.get(name)
        if rec and want and rec.get("inputs") == want:
            fresh[name] = rec
        else:
            stale[name] = rec
    off = audit.get("offline") or {}
    off_fresh = bool(off) and off.get("inputs") == sw_input_digest(out_dir)
    return {"audit": audit, "fresh": fresh, "stale": stale,
            "offline": off if off_fresh else None, "offline_stale": off if (off and not off_fresh) else None}


# ------------------------------------------------- the runtime aggregators --
# One place for the rule each runtime row applies to a page's record, so the
# row, the instrument's glyph and the falsification are graded the same way.

# the states build/audit.js photographs the home page's drawings in, and the
# least detail a drawing may show there (its MIN_DETAIL)
SCENE_DRAWINGS = ("globe", "forest", "dial", "zero", "map", "strokes", "flat")
SCENE_STATES = ("wide.dark", "wide.light", "phone.light", "phone.dark")
SCENE_MIN_DETAIL = 0.004


def page_ok(key, rec, declared_overflow=()):
    """Whether one page's record holds the claim for this key, or None when
    the record has no measurement for it."""
    r = rec.get(key) if rec else None
    if r is None:
        return None
    if key == "ext":
        return r.get("external", 0) == 0
    if key == "idle":
        # frames and canvas calls; on the home page, the second after each
        # role link has landed counts too
        return (r.get("frames", 0) == 0 and r.get("canvas", 0) == 0 and r.get("animations", 0) == 0
                and all(v == 0 for o in ("lenses", "lensesCanvas", "lensesAnimations") for v in (r.get(o) or {}).values()))
    if key == "errors":
        return r == 0
    if key == "keyboard":
        return r.get("noRing", 0) == 0
    if key == "print":
        return r.get("stickyLeft", 0) == 0 and r.get("hidden", 0) == 0 and r.get("figuresBreakable", 0) == 0
    if key == "motion":
        return r.get("animations", 0) == 0
    if key == "fit":
        return not r.get("overflow")
    if key == "chrome":
        return r.get("a") == r.get("b")
    if key == "descent":
        shapes = [r.get("wide") or {}, r.get("phone") or {}]
        return all(sh.get("rows", 0) > 0 and sh.get("links", -1) == sh.get("rows") and sh.get("aimed", -1) == sh.get("rows")
                   and sh.get("faced", -1) == sh.get("rows") and sh.get("answered", -1) == sh.get("rows")
                   and len(sh.get("sphere") or []) == 2 and sh["sphere"][0] != "none" and sh["sphere"][0] == sh["sphere"][1] and sh.get("framesAfter", 1) == 0 and sh.get("canvasAfter", 0) == 0
                   and sh.get("framesAtTop", 1) == 0 and sh.get("canvasAtTop", 0) == 0 for sh in shapes)
    if key == "scenes":
        # each drawing photographed alone in both themes at both widths shows
        # detail; the forest's four marked trees each stand, and of all its
        # trees the ones over each cut-off line are the ones whose score is
        names = SCENE_DRAWINGS
        return all(isinstance(r.get(at), dict) and r[at].get("theme") == at.split(".")[1]
                   and all((r[at].get(d) or {}).get("present") and (r[at].get(d) or {}).get("edges", 0) >= SCENE_MIN_DETAIL for d in names)
                   and (r[at].get("forest") or {}).get("marked", 0) > 0
                   and r[at]["forest"].get("trees") == r[at]["forest"].get("marked")
                   and r[at]["forest"].get("tips", 0) == r[at]["forest"].get("tipsWanted", -1) > 0
                   and r[at]["forest"].get("over", 0) == r[at]["forest"].get("overWanted", -1) > 0
                   and r[at]["forest"].get("overLow", 0) == r[at]["forest"].get("overLowWanted", -1) > r[at]["forest"].get("over", 0)
                   for at in SCENE_STATES)
    if key == "contrast":
        return all(isinstance(r.get(at), dict) and r[at].get("lines", 0) > 0 and r[at].get("below", 1) == 0 for at in SCENE_STATES)
    if key == "jump":
        shapes = [r.get("wide") or {}, r.get("phone") or {}]
        return all(sh.get("stops", 0) > 0 and sh.get("jumped", -1) == sh.get("stops") and sh.get("landed", -1) == sh.get("stops")
                   and sh.get("between", 1) == 0 and sh.get("animations", 1) == 0 and sh.get("framesAfter", 1) == 0
                   and sh.get("canvasAfter", 1) == 0 for sh in shapes)
    if key == "figband":
        vps = r.get("viewports") or []
        return bool(vps) and all(v.get("frames", 0) > 0 and v.get("whole", -1) == v.get("frames") for v in vps)
    if key == "lens":
        # every role chosen at every width: each beacon placed, none over
        # another, none outside the sphere's box, the page no wider than the
        # viewport, and no frame in the second after the turn settled
        return (r.get("roles", 0) > 0 and len(r.get("widths") or []) > 0
                and r.get("placed", -1) == r.get("expected", -2) and r.get("overlap", 1) == 0
                and r.get("outside", 1) == 0 and r.get("wider", 1) == 0 and r.get("framesAfter", 1) == 0
                and r.get("canvasAfter", 0) == 0)
    if key == "theme":
        # and one glow on a first visit, two seconds at the most, never again
        glow = r.get("glow") or {}
        return (r.get("options") == 2 and r.get("pressed") == 1 and r.get("moved", 1) == 0
                and glow.get("runs") == 1 and 0 < glow.get("ms", 0) <= 2000 and r.get("again", 1) == 0 and r.get("reduced", 1) == 0
                and bool(r.get("switched")) and r.get("framesAfterSwitch", 1) == 0 and bool(r.get("focusRing")))
    if key == "hands":
        # the four things a reader can work on the home page, by hand at both
        # widths and once with reduced motion: each reaches its end state,
        # and nothing asks for a frame once it has
        shapes = [r.get("wide") or {}, r.get("phone") or {}]
        red = r.get("reduced") or {}
        return (all(sh.get("done", 0) == sh.get("controls", -1) and sh.get("framesAfter", 1) == 0 for sh in shapes + [red])
                and red.get("frames", 1) == 0)
    if key == "held":
        # the globe turned by hand: the same rule as grade() in build/audit.js
        role, cost, fin, first = (r.get(k) or {} for k in ("role", "cost", "finger", "first"))
        return (not r.get("err") and r.get("errors", 1) == 0 and r.get("asked", 0) > 90 and r.get("grip", 99) <= 2 and r.get("thrown") == 20
                and r.get("back", 1) == 0 and r.get("same") == 4 and r.get("rested") == 3
                and r.get("reduced") == 4 and r.get("between", 99) <= 1 and r.get("framesReduced", 1) == 0 and r.get("reached") is True
                and r.get("keys") == 4 and r.get("opened") is True and all(role.get(k) is True for k in ("passing", "pointed", "left", "keyed"))
                and all(r.get(k, 1) == 0 for k in ("frames", "canvas", "animations")) and cost.get("frames", 0) > 60 and cost.get("middle", 99) < 8
                and abs(fin.get("up", 0) - fin.get("beside", 99)) <= 1 and fin.get("up", 0) > 150 and fin.get("upTurned", 1) == 0
                and fin.get("leanTurned", 1) == 0 and fin.get("leanScroll", 0) > 100 and fin.get("over", 1) == 0 and fin.get("overTurned", 0) > 0.2
                and fin.get("overOff", 1) < 0.008 and fin.get("role") is True and fin.get("frames", 1) == 0
                and len(first) == 2 and all(f[0] >= 0.94 * w and f[2] <= f[3] and bool(f[4]) for f, w in zip(first, (390, 360))))
    if key == "lamp":
        # the light a turn ends in: there after each act, out in time, the
        # picture after it the one with less motion, and none unasked for
        pair = lambda k, good: len(r.get(k) or []) == 2 and all(good(v) for v in r[k])
        return (not r.get("err") and r.get("errors", 1) == 0 and r.get("acts") == 5 and r.get("lit") == 5 and r.get("longest", 9999) <= 1500
                and all(r.get(k, 9999) <= 400 for k in ("load", "scroll", "reduced")) and pair("shown", lambda v: v >= 400)
                and pair("same", lambda v: v <= 40) and pair("over", lambda v: v <= 40) and r.get("frames", 1) == 0 and r.get("canvas", 1) == 0)
    if key == "gate":
        # the opening beside the globe: clear of every word and of the globe's
        # face, open and shut in time, nothing fetched ahead, the way through
        # with its picture, the same by key, still for less motion, in its row on a phone; one island to a press on
        # it; and the last picture of the way the first one of the page beyond (audit.js holds the same three limits)
        one, seam = r.get("isle") or {}, lambda w: len(w.get("seam") or []) == 3 and w["seam"][0] <= 0.03 and w["seam"][1] <= 0.07 and w["seam"][2] <= 0.12
        way, by, less, ph, bare, many = r.get("way") or {}, r.get("key") or {}, r.get("less") or {}, r.get("phone") or {}, r.get("bare") or {}, r.get("sizes", 0)
        return (not r.get("err") and r.get("errors", 1) == 0 and many == 3 and r.get("up") == many and r.get("read", 1) <= 0.054 and r.get("face", 1) <= 0.02
                and r.get("touch") == 72 * many and r.get("words", 0) >= 4.5 and all(len(r.get(k) or []) == many and max(r[k]) <= 2000 for k in ("opens", "shuts"))
                and len(r.get("wider") or []) == many and min(r["wider"]) >= 1.8 and r.get("sideways", 1) <= 0 and r.get("rests") == many and r.get("gone") == many
                and r.get("early", 1) == 0 and r.get("fetched", 0) > 0 and all(r.get(k, 1) == 0 for k in ("frames", "canvas", "others", "printed"))
                and way.get("ms", 9999) <= 2600 and way.get("came") is True and way.get("left", 9999) <= 8000 and way.get("kept") is False and way.get("back") is True
                and seam(way) and seam(one) and len(r.get("names") or []) == many and r["names"][0] == ROLES and one.get("says") == "Audit \u22121.95" and one.get("url") == "#isle-audit"
                and one.get("front") == 1 and one.get("words") is True and one.get("ms", 9999) <= 2600
                and by.get("stays") is True and by.get("low") is True and by.get("opens", 9999) <= 2000 and by.get("ms", 9999) <= 2600
                and less.get("alone") == 0 and less.get("open") == 1 and less.get("drawn", 99) <= 2 and less.get("shut") == 0 and less.get("ms", 9999) <= 1500 and less.get("came") is False
                and ph.get("gate") == 1 and ph.get("drawn") is True and ph.get("read", 1) <= 0.054 and ph.get("way") is False and ph.get("words") is True and ph.get("wide", 1) <= 0
                and ph.get("ms", 9999) <= 2600 and ph.get("came") is True and ph.get("isles") == 1 and less.get("many", 99) <= 2
                and all((r.get("turned") or {}).get(k) is True for k in ("tablet", "words", "from", "again", "large"))
                and bare.get("way") is False and bare.get("ground") is True and bare.get("ms", 9999) <= 2000 and bare.get("faded") == "1")
    if key == "state":
        # a control on a piece: changed within a quarter of a second, in the
        # same end state at once with reduced motion, the mark beside a re-run
        # figure lit and let go, and nothing running after
        return (r.get("controls", 0) > 0 and r.get("inTime", -1) == r.get("controls") and r.get("instant", -1) == r.get("controls")
                and r.get("same", -1) == r.get("controls") and r.get("marks", 0) > 0 and r.get("lit", -1) == r.get("marks")
                and r.get("letGo", -1) == r.get("marks") and r.get("litReduced", 1) == 0
                and all(r.get(k, 1) == 0 for k in ("frames", "canvas", "animations")))
    if key == "worked":
        # each drawing the scroll works: its question, a change, the answer
        # the page was written with, the way back and the jump, at both
        # widths; where it begins, where it lands and how it settles; and the
        # answer at every step under reduced motion
        shapes = [r.get(k) or {} for k in ("wide", "phone", "reduced")]
        return (all(sh.get("drawings", 0) > 0 and sh.get("framesAfter", 1) == 0
                    and all(sh.get(q, -1) == sh.get("drawings") for q in ("asked", "changed", "answered", "back", "jumped")) for sh in shapes)
                and all(sh.get("large", 0) > 0 and sh.get(q, -1) == sh.get("large") for q in ("begun", "whole", "settled", "clear") for sh in shapes[:2]))
    if key == "undersky":
        # the ground behind the pages, the one thing that moves at rest: what it
        # is, what it costs, what it answers and when it stops
        n = lambda k, d=0: r.get(k, d) if isinstance(r.get(k), (int, float)) else d
        return (not r.get("err") and r.get("many") == 1 and r.get("parts") == "canvas" and r.get("words", 1) == 0
                and bool(r.get("quietly")) and bool(r.get("behind")) and 0 < n("quiet") <= 0.05 and n("quiet") <= n("wide", 1) <= 0.2
                and 0 < n("ink", 1) <= n("wide") + 0.004 and n("places") > 100 and n("read", 1) <= n("quiet") + 0.004 and n("tone", 1) <= 0.05
                and r.get("frames", 1) == 0 and r.get("canvas", 1) == 0 and r.get("others", 1) == 0
                and 38 < n("tide") < 42 and 8 < n("pace") < 17 and n("moved") > 0.004
                and bool(r.get("answers")) and all(r["answers"].get(k) is True for k in ("scroll", "pointer", "press", "role"))
                and bool(r.get("settles")) and all(r["settles"].get(k) is True for k in ("scroll", "pointer", "press", "role"))
                and n("cost", 99) < 2 and n("draw", 99) < 2 and r.get("printed", True) is False and r.get("hidden", 1) == 0
                and (r.get("look") == "weave" or (r.get("stars") or {}).get("good") is True)
                and r.get("still") is True and n("true") >= 0.97 and n("fourth") >= 0.97 and n("follows") >= 0.97
                and (n("turned", 99) < 0.1 if r.get("look") == "print" else n("turned") > 8 and n("left", 1) < 0.75))
    if key == "papers":
        # the same rule as grade() in build/audit.js. Which paper it is, its own fields say
        def paper(k):
            s = r.get(k) or {}
            if any(s.get(q, 1) for q in ("frames", "canvas", "animations")) or s.get("sideways", 1) > 0:
                return False
            if "sealed" in s:
                return s["sealed"] is True and s.get("whole") == (1 if k == "reduced" else 0) and s.get("open") == 1 and s.get("again") == 1 and s.get("halves") == "+$450 \u2212$450"
            if s.get("same") is not True or not (k == "reduced" or (s.get("via") is True and s.get("up") is True and isinstance(s.get("pushed"), (int, float)) and s["pushed"] <= 1)):
                return False
            if "total" in s:
                return s["total"] is True
            if k != "reduced" and not (isinstance(s.get("off"), (int, float)) and s["off"] <= 2):
                return False
            if "stops" in s:
                return s["stops"] == s.get("asked") == s.get("right") and s.get("both") is True and s.get("under", 99) <= 34
            return k == "reduced" or (s.get("lines", 0) > 60 and s.get("words", 0) >= 4.5)
        return all(paper(k) for k in ("wide", "phone", "reduced"))
    if key in ("inked", "woven"):
        shapes = [r.get(k) or {} for k in ("wide", "phone", "reduced")]
        return all(sh.get("asked", 0) > 0 and sh.get("held", -1) == sh.get("asked") and sh.get("framesAfter", 1) == 0 for sh in shapes)
    if key == "isles":
        return (r.get("errors", 1) == 0 and r.get("failed", 1) == 0 and r.get("external", 1) == 0 and r.get("up") is True and r.get("words") is True
                and 0 < r.get("above", 0) <= 28 and all(r.get(k, 1) == 0 for k in ("below", "unseen", "reduced", "early"))
                and all(r.get(k, 0) == ROLES for k in ("turned", "printed", "plain", "undrawn", "links", "led"))
                and len(r.get("dots") or []) == 2 and r["dots"][0] < 0.85 and 0.499 <= r["dots"][1] < 0.55
                and len(r.get("wide") or []) == 2 and not any(r["wide"])
                and len(r.get("walk") or []) == 2 and all(w.get("seen") == ROLES and w.get("jump", 99) <= 4.01 and 0 < w.get("turn", 0) <= 0.03
                                                          and w.get("wrong", 1) == 0 and w.get("moves", 1) == 0 and w.get("back") is True for w in r["walk"]))
    if key == "admin":
        return (r.get("errors", 1) == 0 and r.get("failed", 1) == 0 and r.get("external", 1) == 0 and r.get("idleFrames", 1) == 0
                and r.get("tabs", 0) > 0 and r.get("switched", -1) == r.get("tabs") and r.get("threwUnconnected", 1) == 0
                and bool(r.get("themeSwitched")) and bool(r.get("themeStored"))
                and bool(r.get("cfgSaved")) and bool(r.get("tokenInSession")) and not r.get("tokenInLocal", True)
                and r.get("pieces", 0) > 0 and r.get("rows", -1) == r.get("pieces") and r.get("searched", -1) == r.get("searchExpected", -2)
                and bool(r.get("editorOpened")) and bool(r.get("editEnabledPublish")) and bool(r.get("promptShown"))
                and bool(r.get("forgotten")) and bool(r.get("guardHeld"))
                and r.get("files", 0) > 0 and r.get("files", -1) == r.get("filesExpected", -2) and r.get("siteFields", 0) > 0
                and r.get("writes", 1) == 0 and not r.get("overflow", True))
    return None


def ungraded():
    """The browser's measures the register would count wrongly, each with what
    it lacks. A measure build/audit.js grades or plants a fault for needs its
    rule in page_ok, or every one of its faults is printed as not caught, and
    a column of its own, or they are counted and never shown."""
    raw = open(os.path.join(ROOT, "build", "audit.js"), encoding="utf-8").read()
    listed = re.search(r"const FALSIFICATIONS = \[(.*?)\n\];", raw, re.S)   # the worker's own have offline_ok
    planted = set(re.findall(r"\{ key: '(\w+)', page: '", listed.group(1) if listed else ""))
    graded = re.search(r"const GRADED = \[([^\]]*)\]", raw)
    keys = planted | set(re.findall(r"'(\w+)'", graded.group(1) if graded else ""))
    if not planted or not graded:
        return [("build/audit.js", "no list of measures or of planted faults where this check reads them")]
    shown, out = {k for k, _ in RUNTIME_COLS}, []
    for key in sorted(keys):
        if page_ok(key, {key: {}}) is None:
            out.append((key, "no rule in page_ok"))
        if key not in shown:
            out.append((key, "no column on the controls page"))
    return out


def runtime_pages(key, shell, allp, aux=()):
    """The pages one runtime claim is made about: said once, here, and read
    by the register's rows, the wall and check 29."""
    shell = list(shell)
    if key in ("keyboard", "print", "motion", "theme"):
        return shell
    if key == "chrome":
        return [p for p in allp if p not in shell]
    if key in ("descent", "lens", "scenes", "contrast", "jump", "hands", "held", "lamp", "gate", "worked"):
        return ["index.html"]
    if key == "undersky":
        return list(UNDERSKIED)
    if key == "papers":
        return ["disappearing-exception.html", "dollarama-desk.html", "flagged-in-hindsight.html", "would-you-sign.html"]
    if key == "state":
        return ["disappearing-exception.html", "dollarama-desk.html"]
    if key == "figband":
        return ["index.html", "research.html"]
    if key == "inked":
        return ["about.html", "resume.html", "selected.html", "library.html", "research.html", "coursework.html", "tools.html"]
    if key == "woven":
        return ["library.html"]
    if key == "admin":
        return [p for p in aux if p == "admin.html"]
    if key == "isles":
        return [p for p in aux if p == "isles.html"]
    return list(allp)


def _runtime(state, key, pages):
    recs = [(p, state["fresh"][p]) for p in pages if p in state["fresh"] and state["fresh"][p].get(key) is not None]
    missing = [p for p in pages if p not in {r[0] for r in recs}]
    return recs, missing


def agg(key, recs, names, declared_overflow=()):
    """(text, ok) for a set of page records under one runtime claim."""
    rs = [(r.get(key) or {}) if key != "errors" else {} for r in recs]
    if key == "ext":
        req = sum(r.get("requests", 0) for r in rs); ext = sum(r.get("external", 0) for r in rs)
        return (f"{n(req)} requests on {len(rs)} pages, {ext} to another origin", ext == 0)
    if key == "idle":
        fr = sum(r.get("frames", 0) for r in rs) + sum(sum((r.get("lenses") or {}).values()) for r in rs)
        cv = sum(r.get("canvas", 0) for r in rs) + sum(sum((r.get("lensesCanvas") or {}).values()) for r in rs)
        an = sum(r.get("animations", 0) for r in rs) + sum(sum((r.get("lensesAnimations") or {}).values()) for r in rs)
        return (f"{fr} frames requested, {cv} canvas calls made and {an} animations running in three seconds left alone, over {len(rs)} pages",
                fr == 0 and cv == 0 and an == 0)
    if key == "keyboard":
        st = sum(r.get("stops", 0) for r in rs); bad = sum(r.get("noRing", 0) for r in rs)
        return (f"{n(st)} Tab stops on {len(rs)} pages, {bad} where focus changed no outline, shadow or underline border", bad == 0)
    if key == "print":
        sticky = sum(r.get("stickyLeft", 0) for r in rs); hidden = sum(r.get("hidden", 0) for r in rs)
        figs = sum(r.get("figures", 0) for r in rs); nobreak = sum(r.get("figuresBreakable", 0) for r in rs)
        return (f"{len(rs)} pages under print media: {sticky} sticky elements left pinned, {hidden} blocks left hidden, "
                f"{nobreak} of {figs} figures allowed to break", sticky == 0 and hidden == 0 and nobreak == 0)
    if key == "motion":
        an = sum(r.get("animations", 0) for r in rs)
        return (f"{an} animations running under reduced motion, over {len(rs)} pages", an == 0)
    if key == "fit":
        over = {nm for nm, r in zip(names, rs) if r.get("overflow")}
        decl = set(declared_overflow)
        undeclared = sorted(over - decl); stale = sorted((decl & set(names)) - over)
        text = f"{len(rs) - len(over)} of {len(rs)} pages fit a 320px viewport; {len(decl)} declared exceptions"
        if undeclared:
            text += "; wider and not declared: " + ", ".join(undeclared)
        if stale:
            text += "; declared but fitting now: " + ", ".join(stale)
        return (text, not undeclared and not stale)
    if key == "chrome":
        bad = [nm for nm, r in zip(names, rs) if r and r.get("a") != r.get("b")]
        return (f"{len(rs) - len(bad)} of {len(rs)} pages count the same words with and without the build's own blocks removed"
                + ("; " + ", ".join(bad) if bad else ""), not bad)
    if key == "descent":
        r = rs[0] if rs else {}
        w, ph = r.get("wide") or {}, r.get("phone") or {}
        ok = page_ok("descent", {"descent": r})
        return (f"{w.get('faced', 0)} of {w.get('rows', 0)} role links landed on their scene at 1440, the locator and the sphere naming it, and {ph.get('faced', 0)} of {ph.get('rows', 0)} at 390; "
                f"{w.get('answered', 0) + ph.get('answered', 0)} of {w.get('rows', 0) + ph.get('rows', 0)} found the drawing at its answer; "
                f"back at the top the sphere was as large as it began at {sum(1 for sh in (w, ph) if len(sh.get('sphere') or []) == 2 and sh['sphere'][0] == sh['sphere'][1])} of 2 widths; "
                f"{w.get('framesSettle', 0) + ph.get('framesSettle', 0)} frames while the spring settled (within 700ms of each stop), "
                f"{w.get('framesAfter', 0) + ph.get('framesAfter', 0)} in the second after that, "
                f"{w.get('framesAtTop', 0) + ph.get('framesAtTop', 0)} at the top", bool(ok))
    if key == "lens":
        r = rs[0] if rs else {}
        ws = r.get("widths") or [0]
        return (f"{r.get('roles', 0)} roles chosen at {len(r.get('widths') or [])} widths from {min(ws)} to {max(ws)}px: "
                f"{r.get('placed', 0)} of {r.get('expected', 0)} beacons placed, {r.get('overlap', 0)} overlapping another, "
                f"{r.get('outside', 0)} outside the sphere's box, {r.get('wider', 0)} widths scrolled sideways; "
                f"{r.get('framesAfter', 0)} frames in the second after each turn settled", bool(page_ok("lens", {"lens": r})))
    if key == "errors":
        bad = [nm for nm, r in zip(names, recs) if (r.get("errors") or 0) != 0]
        tot = sum((r.get("errors") or 0) for r in recs)
        return (f"{tot} console errors or uncaught exceptions over {len(recs)} pages, counted in every browser each page was opened in"
                + ("; on " + ", ".join(bad) if bad else ""), not bad)
    if key == "scenes":
        r = rs[0] if rs else {}
        names_ = SCENE_DRAWINGS
        shown = sum(1 for at in SCENE_STATES for d in names_ if (((r.get(at) or {}).get(d) or {}).get("edges", 0) >= SCENE_MIN_DETAIL))
        trees = sum(((r.get(at) or {}).get("forest") or {}).get("trees", 0) for at in SCENE_STATES)
        marked = sum(((r.get(at) or {}).get("forest") or {}).get("marked", 0) for at in SCENE_STATES)
        return (f"{shown} of {len(names_) * len(SCENE_STATES)} drawings show detail, the globe, the forest, the dial, the zero, the map, the price steps and the flat map, "
                f"each photographed alone in both themes at 1440 and 390; {trees} of {marked} marked trees stand; "
                f"{(((r.get('wide.dark') or {}).get('forest') or {}).get('tips') or 0)} trees drawn each time, "
                f"{(((r.get('wide.dark') or {}).get('forest') or {}).get('over') or 0)} of them over the standard cut-off line and "
                f"{(((r.get('wide.dark') or {}).get('forest') or {}).get('overLow') or 0)} over the lower one", bool(page_ok("scenes", {"scenes": r})))
    if key == "contrast":
        r = rs[0] if rs else {}
        lines = sum((r.get(at) or {}).get("lines", 0) for at in SCENE_STATES)
        below = sum((r.get(at) or {}).get("below", 0) for at in SCENE_STATES)
        worst = min([(r.get(at) or {}).get("worst") or 99 for at in SCENE_STATES] or [0])
        return (f"{lines} lines of text over the audit forest read in both themes at 1440 and 390 against the pixels drawn under them, "
                f"{below} below 4.5:1; the lowest reads {worst:.2f}:1", bool(page_ok("contrast", {"contrast": r})))
    if key == "jump":
        r = rs[0] if rs else {}
        w, ph = r.get("wide") or {}, r.get("phone") or {}
        return (f"with reduced motion, {w.get('jumped', 0)} of {w.get('stops', 0)} role links at 1440 and {ph.get('jumped', 0)} of {ph.get('stops', 0)} at 390 "
                f"moved the page in one jump, {w.get('landed', 0) + ph.get('landed', 0)} landing on their scene; "
                f"{w.get('animations', 0) + ph.get('animations', 0)} animations running a tenth of a second later, "
                f"{w.get('framesAfter', 0) + ph.get('framesAfter', 0)} frames and {w.get('canvasAfter', 0) + ph.get('canvasAfter', 0)} canvas calls after", bool(page_ok("jump", {"jump": r})))
    if key == "figband":
        vps = [v for r in rs for v in (r.get("viewports") or [])]
        frames = sum(v.get("frames", 0) for v in vps); whole = sum(v.get("whole", 0) for v in vps)
        at = ", ".join(sorted({"%dx%d" % (v.get("width", 0), v.get("height", 0)) for v in vps}, key=lambda x: int(x.split("x")[0])))
        widest = max([v.get("widest", 0) for v in vps] or [0])
        ok = bool(rs) and all(page_ok("figband", {"figband": r}) is True for r in rs)
        return (f"{whole} of {frames} figure frames on {len(rs)} pages show their figure whole, measured at {at or 'no viewport'}"
                + (f"; the widest overflow is {widest}px" if widest else ""), ok)
    if key == "theme":
        two = sum(1 for r in rs if r.get("options") == 2 and r.get("pressed") == 1)
        still = sum(1 for r in rs if r.get("moved", 1) == 0)
        once = sum(1 for r in rs if (r.get("glow") or {}).get("runs") == 1)
        longest = max([(r.get("glow") or {}).get("ms", 0) for r in rs] or [0])
        more = sum(r.get("again", 0) for r in rs); less = sum(r.get("reduced", 0) for r in rs)
        sw = sum(1 for r in rs if r.get("switched"))
        fr = sum(max(0, r.get("framesAfterSwitch", 0)) for r in rs)
        ring = sum(1 for r in rs if r.get("focusRing"))
        return (f"{two} of {len(rs)} pages show two named states with one pressed; on a first visit the button glowed once on {once}, for {longest / 1000:.1f} seconds at the most, and nothing else moved by itself on {still}; "
                f"{more} glows on a second visit and {less} with less motion; "
                f"the switch changed the theme on {sw}, with {fr} frames requested in the second after settling; "
                f"a focus ring on the offer from the keyboard on {ring}",
                bool(rs) and all(page_ok("theme", {"theme": r}) for r in rs))
    if key == "hands":
        r = rs[0] if rs else {}
        w, ph, red = r.get("wide") or {}, r.get("phone") or {}, r.get("reduced") or {}
        return (f"{w.get('done', 0)} of {w.get('controls', 0)} controls reached their end state at 1440 and {ph.get('done', 0)} of {ph.get('controls', 0)} at 390, "
                f"with {w.get('framesAfter', 0) + ph.get('framesAfter', 0)} frames in the second after each; under reduced motion {red.get('done', 0)} of "
                f"{red.get('controls', 0)} did, with {red.get('frames', 0)} frames in all", bool(page_ok("hands", {"hands": r})))
    if key == "held":
        r = rs[0] if rs else {}
        fin, cost = r.get("finger") or {}, r.get("cost") or {}
        return (f"{r.get('asked', 0)} places taken hold of stayed within {r.get('grip', 0):g} px of the pointer; {r.get('thrown', 0)} throws of 20 ended on a piece, named it and never turned back; "
                f"{r.get('keys', 0)} of 4 arrow keys went to a piece on their side; a frame of a turn takes {cost.get('middle', 0):g} ms of script, half of them less; "
                f"on a phone a swipe up from the globe scrolled {fin.get('up', 0)} px and turned nothing; {r.get('frames', 0)} frames at rest", bool(page_ok("held", {"held": r})))
    if key == "lamp":
        r = rs[0] if rs else {}
        return (f"{r.get('lit', 0)} of {r.get('acts', 0)} turns ended in the light, the longest {r.get('longest', 0) / 1000:.1f} seconds after the globe had stopped; "
                f"the picture after it differed from the one with less motion in at most {max((r.get('same') or []) + (r.get('over') or []) + [0])} dots; "
                f"{r.get('frames', 0)} frames and {r.get('canvas', 0)} canvas calls once it was out", bool(page_ok("lamp", {"lamp": r})))
    if key == "gate":
        r = rs[0] if rs else {}
        ms = lambda k: max(r.get(k) or [0]) / 1000
        return (f"at {r.get('up', 0)} of {r.get('sizes', 0)} window sizes it stood clear of every word, opened within {ms('opens'):.1f} seconds and shut within {ms('shuts'):.1f}; "
                f"at most {r.get('face', 0) * 100:.1f}% of ink on the globe's face and {r.get('touch', 0)} of {72 * r.get('sizes', 0)} places there still under the hand; "
                f"a press was on the islands' page {(r.get('way') or {}).get('ms', 0) / 1000:.1f} seconds later, its first picture {max([0] + [(r.get(k) or {}).get('seam', [1])[0] for k in ('way', 'isle')]) * 100:.1f}% from the last one here; {r.get('early', 0)} files of theirs asked for before it was pointed at; "
                f"{r.get('frames', 0)} frames asked of the page", bool(page_ok("gate", {"gate": r})))
    if key == "papers":
        w = [r.get(k) or {} for r in rs for k in ("wide", "phone")]
        gone = [s for s in w if "same" in s]
        ok = bool(rs) and all(page_ok("papers", {"papers": r}) for r in rs)
        return (f"{sum(1 for s in gone if s.get('same') is True)} of {len(gone)} arrivals found the drawing as it was left, {sum(1 for s in gone if s.get('up') is True)} in the first picture, "
                f"at most {max([s.get('off') or 0 for s in gone] + [0]):g} px from where it had stood; the words over the wood at least {min([s['words'] for s in w if 'words' in s] or [0]):g}:1; "
                f"{sum(s.get('right', 0) for s in w)} of {sum(s.get('asked', 0) for s in w)} places of the ring on the record's own value", ok)
    if key == "state":
        tot = lambda k: sum(r.get(k, 0) for r in rs)
        ok = bool(rs) and all(page_ok("state", {"state": r}) for r in rs)
        return (f"{tot('inTime')} of {tot('controls')} controls on {len(rs)} pieces had changed a quarter of a second after the hand, "
                f"{tot('instant')} at once with reduced motion; the rule beside a re-run figure lit and let go {tot('letGo')} of {tot('marks')} times; "
                f"{tot('frames')} frames, {tot('canvas')} canvas calls and {tot('animations')} animations once they had", ok)
    if key == "worked":
        r = rs[0] if rs else {}
        w, ph, red = r.get("wide") or {}, r.get("phone") or {}, r.get("reduced") or {}
        return (f"{w.get('answered', 0)} of {w.get('drawings', 0)} drawings ended on the page's own answer at 1440 and {ph.get('answered', 0)} of {ph.get('drawings', 0)} at 390, "
                f"{w.get('back', 0) + ph.get('back', 0)} of {w.get('drawings', 0) + ph.get('drawings', 0)} went back to their question; under reduced motion "
                f"{red.get('changed', 0)} of {red.get('drawings', 0)} gave the answer at every step; "
                f"{w.get('framesAfter', 0) + ph.get('framesAfter', 0) + red.get('framesAfter', 0)} frames once the scroll had stopped",
                bool(page_ok("worked", {"worked": r})))
    if key == "undersky":
        good = sum(1 for r in rs if page_ok("undersky", {"undersky": r}))
        top = lambda k: max([r.get(k) or 0 for r in rs] or [0])
        return (f"{good} of {len(rs)} pages: at most {top('ink') * 100:.1f}% of ink in the picture itself; left alone, "
                f"one step of its lines in {top('tide'):g} seconds, with {sum(r.get('frames') or 0 for r in rs)} frames and {sum(r.get('canvas') or 0 for r in rs)} canvas calls on the page's side and {top('pace'):g} pictures a second on its own; "
                f"it answered a scroll, the pointer, a press and a role on {sum(1 for r in rs if all((r.get('answers') or {}).get(k) for k in ('scroll', 'pointer', 'press', 'role')))} and was back in its slow drift "
                f"two seconds after each on {sum(1 for r in rs if all((r.get('settles') or {}).get(k) for k in ('scroll', 'pointer', 'press', 'role')))}; at most {top('cost'):g} ms of script for one event and {top('draw'):g} for one picture; "
                f"still in a hidden tab on {sum(1 for r in rs if r.get('hidden') == 0)} and for a reader who asked for less motion on {sum(1 for r in rs if r.get('still') is True)}; "
                f"at least {min([r.get('true') or 0 for r in rs] or [0]) * 100:.1f}% of its strong dots lie on a whole level of the marks' density, laid back on the globe, and {min([r.get('follows') or 0 for r in rs] or [0]) * 100:.1f}% "
                f"still do after the globe has been turned by hand, or a role chosen where there is none"
                + "".join(f"; {t.get('shot')} shooting stars on the home page in a quarter of an hour or more, the closest two {t.get('gap'):g} seconds apart and {t.get('mean'):g} on average, {t.get('unreal')} of them not a link and {t.get('read')} dots of five photographed behind anything that is read; "
                          f"a star named its piece and a press turned the globe to it, and each of {t.get('roles')} roles under the globe on a phone sent one to its piece"
                          for t in [r.get("stars") or {} for r in rs] if "shot" in t),
                bool(rs) and good == len(rs))
    if key == "inked":
        shapes = [r.get(k) or {} for r in rs for k in ("wide", "phone", "reduced")]
        return (f"{sum(sh.get('held', 0) for sh in shapes)} of {sum(sh.get('asked', 0) for sh in shapes)} readings held on {len(rs)} pages at 1440, "
                f"at 390 and under reduced motion, with {sum(sh.get('framesAfter', 0) for sh in shapes)} frames once the scroll had stopped",
                all(page_ok("inked", {"inked": r}) for r in rs))
    if key == "woven":
        r = rs[0] if rs else {}
        shapes = [r.get(k) or {} for k in ("wide", "phone", "reduced")]
        return (f"{sum(sh.get('held', 0) for sh in shapes)} of {sum(sh.get('asked', 0) for sh in shapes)} readings held at 1440, at 390 and under reduced motion; "
                f"{max(sh.get('drawn', 0) for sh in shapes)} curves drawn, every end within {max(sh.get('worst', 0) for sh in shapes):g} px of its row, "
                f"and {sum(sh.get('framesAfter', 0) for sh in shapes)} frames at rest", bool(page_ok("woven", {"woven": r})))
    if key == "isles":
        r = rs[0] if rs else {}
        return (f"{r.get('above', 0)} pictures of the cloud in two seconds at rest, {r.get('below', 0)} under it, {r.get('unseen', 0)} in a hidden tab and "
                f"{r.get('reduced', 0)} with less motion; {r.get('turned', 0)} of {ROLES} islands come round by key; {r.get('early', 0)} requests for it from Home before a press; "
                f"{r.get('led', 0)} of {r.get('links', 0)} links open their own island; "
                f"scrolling alone comes to {min([w.get('seen', 0) for w in r.get('walk') or [{}]])} of {ROLES} claims", bool(page_ok("isles", {"isles": r})))
    if key == "admin":
        r = rs[0] if rs else {}
        ok = page_ok("admin", {"admin": r})
        kept = bool(r.get("cfgSaved")) and bool(r.get("tokenInSession")) and not r.get("tokenInLocal", True)
        return (f"served from this tree with no connection saved: {r.get('errors', 0)} console errors or uncaught exceptions, "
                f"{r.get('failed', 0)} failed requests, {r.get('external', 0)} requests to another origin, {r.get('idleFrames', 0)} idle frames; "
                f"{r.get('switched', 0)} of {r.get('tabs', 0)} tabs switched and the search answered before a connection, {r.get('threwUnconnected', 0)} exceptions; "
                f"the theme button {'switched the theme and it was remembered' if r.get('themeSwitched') and r.get('themeStored') else 'did not switch the theme'}; "
                f"the connection form kept the repository in this browser and the token in this tab only: {'yes' if kept else 'no'}; "
                f"connected through a stub of GitHub: {r.get('rows', 0)} of {r.get('pieces', 0)} recorded pieces listed, "
                f"a search matched {r.get('searched', 0)} of {r.get('searchExpected', 0)}, "
                f"the editor {'opened on the first piece' if r.get('editorOpened') else 'did not open'}, "
                f"an edit {'marked it and enabled Publish' if r.get('editEnabledPublish') else 'did not enable Publish'}, "
                f"Publish {'asked for a note' if r.get('promptShown') else 'asked for nothing'}, "
                f"forgetting the token {'disabled Publish' if r.get('forgotten') else 'did not disable Publish'}, "
                f"and without a token Publish {'stopped at the Connection tab' if r.get('guardHeld') else 'did not stop'}; "
                f"{r.get('files', 0)} of {r.get('filesExpected', 0)} files listed, {r.get('siteFields', 0)} site text fields; "
                f"{r.get('writes', 0)} writes attempted; {r.get('scrollWidth', 0)}px wide at 320px", bool(ok))
    return ("", False)


def offline_ok(off):
    ed = (off or {}).get("editor") or {}
    return (bool(off) and off.get("before", 0) > 0 and off.get("after", 0) >= off.get("before", 0) and off.get("refreshed") is True
            and ed.get("stored") is False and ed.get("fresh") is True)


# ----------------------------------------------------------- negatives --

def negatives_state(out_dir=ROOT):
    """The falsifications on record, by check id and by runtime key, each
    marked current or recorded against other code."""
    neg = load_negatives()
    out = {"build": {}, "runtime": {}, "build_meta": {}, "runtime_meta": {}}
    b = neg.get("build") or {}
    out["build_meta"] = b.get("meta") or {}
    bcode = _build_code_digest(out_dir)
    bcur = out["build_meta"].get("code") == bcode
    for c in b.get("cases") or []:
        out["build"].setdefault(c["check"], []).append(dict(c, current=bcur))
    r = neg.get("runtime") or {}
    out["runtime_meta"] = r.get("meta") or {}
    rcur = out["runtime_meta"].get("code") == runtime_code_digest(out_dir)
    for c in r.get("cases") or []:
        rec = c.get("rec") or {}
        if c["key"] == "offline":
            caught = not offline_ok(rec)
        else:
            ok = page_ok(c["key"], rec, declared().get("overflow") or [])
            caught = ok is False
        out["runtime"].setdefault(c["key"], []).append(dict(c, caught=caught, current=rcur))
    return out


def _build_code_digest(out_dir):
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("negatives", os.path.join(out_dir, "build", "negatives.py"))
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return mod.code_digest()
    except Exception:
        return None


def _when_false(cases):
    """The negatives column for a row: (text, status_gate) where the gate is
    None when the row may be held, or the reason it is untested."""
    if not cases:
        return ("no falsification on record", "no falsification on record")
    stale = [c for c in cases if not c.get("current")]
    caught = [c for c in cases if c.get("caught")]
    missed = [c for c in cases if not c.get("caught")]
    text = f"caught {len(caught)} of {len(cases)}: " + "; ".join(c["what"] for c in cases)
    if stale:
        return (text + " (recorded against other code)", "falsified against other code")
    if missed:
        return (text, f"{len(missed)} of {len(cases)} falsifications missed")
    return (text, None)


# --------------------------------------------------------- the register --

def _row(claim, by, checks, result, status, where=None, note=None, when=None, key=None):
    return {"claim": claim, "by": by, "checks": checks, "result": result, "status": status,
            "where": where or [], "note": note, "when": when, "key": key}


def build(ctx):
    """ctx: tally, records, shell_pages, all_pages, audit (state), negatives
    (state), fired (check ids whose problems exist), problems (appended
    to). Returns the rows and a summary."""
    T = ctx["tally"]
    state = ctx["audit"]
    neg = ctx["negatives"]
    fired = set(ctx.get("fired") or ())
    ran = ctx["ran"]
    shell = ctx["shell_pages"]
    allp = ctx["all_pages"]
    aux = ctx.get("aux_pages") or []
    decl = declared()
    rows = []

    def checked(claim, checks, result, where=None, note=None):
        by = ("check " if len(checks) == 1 else "checks ") + ", ".join(checks)
        cases = [c for cid in checks for c in neg["build"].get(cid, [])]
        when, gate = _when_false(cases)
        if any(c in fired or c not in ran for c in checks):
            status = "failed"
        elif gate:
            status, note = "untested", (note + " " if note else "") + gate.capitalize() + "."
        else:
            status = "held"
        rows.append(_row(claim, by, checks, result, status, where, note, when))

    def asserted(claim, where=None, note=None):
        rows.append(_row(claim, "nothing yet", [], "asserted", "asserted", where, note, None))

    # --- checked by the build, on every publish ---
    t = T.get("numerals", {})
    checked("Every number on the generated pages is one the build computed or a piece states in its own text; "
            "the numbers on this page are held to the checks' own tallies.",
            ["13"], f"{n(t.get('n', 0))} numerals on {t.get('pages', 0)} pages, 0 typed. Not scanned: the Atlas index and the colophon's notes on the editing, which are quoted records",
            ["controls.html", "index.html"])
    t1, t3, t4, t9 = T.get("canonicals", {}), T.get("links", {}), T.get("icons", {}), T.get("listed", {})
    checked("Every link from a page to a file of this site, every canonical address, manifest icon and listed file resolves to a file that exists.",
            ["1", "3", "4", "9"],
            f"{n(t3.get('n', 0))} links on {t3.get('pages', 0)} pages, {n(t1.get('n', 0))} canonicals, {t4.get('n', 0)} icons, {t9.get('n', 0)} listed files, 0 unresolved",
            ["colophon.html"],
            note="Links to other sites are not opened. The check reads href and src in the markup, not the links a script builds, and not the place within a page a link names.")
    t = T.get("hosts", {})
    checked("No page names another GitHub Pages address, except a work it cites by name.", ["2"], f"{t.get('pages', 0)} pages, 0 other github.io hosts", ["colophon.html"],
            note="A piece that names the site's former address is corrected by the build before this check runs, so the check can fail only on a generated page. Another person's site is never rewritten: the build names each one it cites, with the work it hosts.")
    t = T.get("external", {})
    checked("No tag or style sheet of this site names a file on another origin to load, except the typefaces the exceptions name.", ["22"],
            f"{n(t.get('refs', 0))} references on {t.get('pages', 0)} pages, {t.get('allowed', 0)} to the named typefaces, 0 others; {t.get('cookie', 0)} uses of the cookie API",
            ["colophon.html", "index.html"],
            note="It reads src, href and srcset on the tags that load, and url() and @import in pages and style sheets, with or without a scheme. What a script asks for is measured by the audit, in the row on runtime requests.")
    t = T.get("invariance", {})
    checked("Nothing a piece claims has moved since its record was written: not a numeral, a reference, a label, an anchor or a result sentence.",
            ["15"], f"{t.get('held', 0)} of {t.get('checked', 0)} records hold ({t.get('listed', 0)} listed pieces and {t.get('transcripts', 0)} transcripts); {t.get('declared', 0)} carry declared changes",
            ["colophon.html"])
    t = T.get("origins", {})
    checked("The three origins add to the corpus line in pieces, words, figures and tables.", ["12"], f"{t.get('keys', 0)} totals, 0 that disagree", ["index.html", "colophon.html"])
    t8, ta = T.get("atlas_marks", {}), T.get("placement", {})
    checked("Every mark on the Atlas opens a passage that exists, and the marks drawn are the marks the placement produced.", ["8", "11a"],
            f"{n(t8.get('n', 0))} marks into {t8.get('files', 0)} documents, 0 dead; {n(ta.get('marks', 0))} on the Atlas and {n(ta.get('teaser', 0))} on the home sphere read back against the placement, 0 stray",
            ["atlas.html", "index.html"])
    t = T.get("weights", {})
    checked("The marks' apportioned word weights add back to the corpus line.", ["11a2"], f"{n(t.get('marks', 0))} weights sum to {n(t.get('sum', 0))}", ["atlas.html"])
    t = T.get("position", {})
    checked("Where a document sits on the sphere is a rule: each origin's zone of latitude has the area of its share of the sections, each document is a disc of two thirds of its share's area, settled clear of every other inside its zone, and its own sections lie on an equal-area spiral inside the disc, the first at the centre.", ["28"],
            f"{t.get('documents', 0)} documents in {t.get('zones', 0)} zones; {t.get('read_back', 0)} centres and radii read back from {t.get('pages', 0)} pages against the rule, 0 out of place; {t.get('overlap', 0)} of {n(t.get('pairs', 0))} disc pairs overlap; {n(t.get('marks', 0))} marks held at their spiral positions and inside their discs, {t.get('off', 0)} off, {t.get('outside', 0)} outside; {t.get('shared', 0)} shared marks placed between their owners",
            ["atlas.html", "index.html"])
    t = T.get("author", {})
    checked("The author is an entry in the section register, placed by the rule every document follows: one mark in an origin of its own, in a zone of latitude with the area of its share, linking to the passage that names Alex; Alex's card is the recorded standing, the recorded co-op term and the featured pieces' subtotal. The facts on the about page give that term and the month of this build.", ["32"],
            f"{t.get('marks', 0)} mark of {n(t.get('total', 0))}, zone {t.get('zone') or 'none'} of {t.get('share', 0.0):.3%} of the sphere, linked to {t.get('link') or 'nothing'}; the card read back from {t.get('cards', 0)} pages, {t.get('off', 0)} off: {t.get('card') or ''}",
            ["atlas.html", "index.html", "about.html"])
    t = T.get("channels", {})
    checked("Every visual channel either sphere draws is named in the Atlas key, and every entry in the key is drawn.", ["27"],
            f"{t.get('declared', 0)} channels declared by {t.get('scripts', 0)} scripts, {t.get('key', 0)} key entries, {t.get('unnamed', 0)} unnamed, {t.get('stray', 0)} stray",
            ["atlas.html", "index.html"])
    t10, t18 = T.get("subset", {}), T.get("fonts", {})
    checked("Every character the pages show that Inter can render is in the self-hosted subset, and every other self-hosted face carries its piece's characters.",
            ["10", "18"], f"{n(t10.get('chars', 0))} distinct characters on {t10.get('pages', 0)} pages against the subset; {t18.get('files', 0)} other subsets held to their manifest and digest",
            ["colophon.html"])
    t = T.get("chrome", {})
    checked("The chrome the build writes into a piece uses only colours the stylesheet knows.", ["11"], f"{t.get('n', 0)} colours, 0 unknown", ["colophon.html"])
    t = T.get("ledger", {})
    checked("The ledger's class for every piece (untouched, styling, copy, new) is what the files show.", ["16"], f"{t.get('n', 0)} pieces recomputed, 0 stale", ["colophon.html"])
    t = T.get("built_from", {})
    checked("Every listed piece states what it was built from, in the owner's own words.", ["17"], f"{t.get('n', 0)} of {t.get('n', 0)} pieces", ["research.html", "coursework.html"])
    t6, t7 = T.get("onehead", {}), T.get("heads", {})
    checked("Every converted document carries one top-level heading, and every page's head holds to its end.", ["6", "7"],
            f"{t6.get('docs', 0)} document bodies, {t7.get('pages', 0)} heads, 0 broken", ["colophon.html"])
    t = T.get("headings", {})
    checked("Headings on the generated pages run in order, never skipping a level.", ["19"], f"{n(t.get('headings', 0))} headings on {t.get('pages', 0)} pages, 0 skips", ["colophon.html"])
    t = T.get("skip", {})
    checked("Every generated page opens with a skip link to its content.", ["20"], f"{t.get('pages', 0)} pages", ["colophon.html"])
    t = T.get("fignames", {})
    checked("Every figure on the generated pages carries an accessible name.", ["21"], f"{t.get('figures', 0)} figures on {t.get('pages', 0)} pages, 0 unnamed", ["colophon.html"])
    t = T.get("emdash", {})
    checked("Page prose contains no em dashes, including the words in a drawing, labels and tips, HTML entities and text written by inline scripts. The editor and the six declared records are excluded.", ["23"],
            f"{t.get('pages', 0)} pages, 0 in prose; {n(t.get('alone', 0))} standing alone as a cell or a chip and {n(t.get('code', 0))} inside code and data, counted and not held; "
            f"the {t.get('records', 0)} declared records carry {n(t.get('in_records', 0))}",
            ["colophon.html"])
    t = T.get("spelling", {})
    checked("The site is spelled the Canadian way, the pieces included.", ["25"],
            f"{n(t.get('every_words', 0))} words on {t.get('every', 0)} pages, 0 spelled another way; {n(t.get('quoted', 0))} stand as published inside quotations, names and titles, each declared; "
            f"the {T.get('emdash', {}).get('records', 0)} run records are kept as written and are not read",
            ["colophon.html"])
    t = T.get("defined", {})
    checked("Every counted number names a definition the colophon prints and carries the value the record holds for it.", ["26"],
            f"{n(t.get('numbers', 0))} counted numbers on {t.get('pages', 0)} pages, 0 undefined, 0 that disagree with the record",
            ["colophon.html", "index.html"])
    t = T.get("superlatives", {})
    checked("A superlative in the owner's own fields is true of the data.", ["14"], f"{t.get('fields', 0)} fields scanned, 0 false", ["research.html"])
    t = T.get("workflow", {})
    checked("The site is deployed only after the build, its checks, the tests of controls, the browser audit and the idempotence proof have passed; a false claim is not published.",
            ["24"], f"the workflow carries the {t.get('steps', 0)} gate steps in order and a deploy job that needs the build job" if t.get("gate")
            else "the workflow lacks " + ", ".join(t.get("missing") or ["the gate"]),
            ["controls.html", "colophon.html"],
            note="Whether the gate operated on a given publish is visible on the repository's Actions page, not here: a run that fails leaves no page to print it on.")

    # --- measured in a browser, per page, with a fingerprint of what was measured ---
    def rt(claim, key, pages, where, note=None):
        recs, missing = _runtime(state, key, pages)
        cases = neg["runtime"].get(key, [])
        when, gate = _when_false(cases)
        if not recs:
            rows.append(_row(claim, "build/audit.js", [], f"for this build: {len(pages)} pages to measure", "open", where, note, when, key))
            return
        text, ok = agg(key, [r for _, r in recs], [p for p, _ in recs], decl.get("overflow") or [])
        if missing:
            text += f"; {len(missing)} of {len(pages)} pages not measured for this build"
        if not ok:
            status = "failed"
            ctx["problems"].append("register: a measured claim fails: %s (%s)" % (claim, text))
        elif gate:
            status, note = "untested", (note + " " if note else "") + gate.capitalize() + "."
        else:
            status = "held"
        rows.append(_row(claim, "build/audit.js", [], text, status, where, note, when, key))

    rt("At runtime the pages request nothing from another origin.", "ext", runtime_pages("ext", shell, allp, aux), ["index.html", "colophon.html"])
    rt("Left alone for three seconds after it has loaded, no page requests a frame, makes a canvas call or has a CSS or web animation running, "
       "with three exceptions: the faint ground behind four of the pages, which a worker draws away from the page, and which the next row holds, the cloud on the islands page, and the one glow of the theme button on a first visit, each of which has a row of its own.",
       "idle", runtime_pages("idle", shell, allp, aux), ["atlas.html", "index.html", "colophon.html"],
       note="On the home page the three seconds after each role link has settled are read too. A script that changes a page on a timer by none of these is not seen. The pages are opened in a browser that has been here before, so the glow of a first visit is not among what is counted.")
    rt("The ground behind the pages moves with nobody touching it, and beside the cloud on the islands page it is the one thing on the site that goes on doing so. There is one to a page, with no words, behind everything and never "
       "over five parts of ink in a hundred behind anything that is read, or twenty anywhere, and over a whole window its ink averages no more than five. It is the far side of the globe: "
       "laid back on the globe, its lines lie where the density of the Atlas's marks has a whole level, and when the globe is turned by hand they turn with it. Left alone its lines widen by one step in 40 seconds, "
       "while the page asks for no frame and draws nothing. A scroll, the pointer, a press and a role each move it, and within two seconds it is back in its slow drift. "
       "Its stars are the pieces: one under the pointer says its name, and a press turns the globe to it or opens the piece. A shooting star is a real link between two pieces, drawn along the great circle between them and only in open ground, never within fifteen seconds of the last; "
       "a press on a role or a star sends one, which ends at the piece in the middle of the globe. "
       "It stops in a hidden tab, stands still for a reader who asked for less motion, and is not printed.",
       "undersky", runtime_pages("undersky", shell, allp, aux), ["colophon.html", "controls.html"],
       note="Measured at 2000 by 1200 with two dots to a pixel. The time is that of its script for one event, 95 events in 100 taking no longer; what the graphics chip spends drawing it is not in it. On the pages with no globe the ground is held to the turn the build gave the set the page shows, and to the role's after one is chosen.")
    rt("At every keyboard stop on the generated pages, focus gives the control an outline, a shadow or an underline border it does not have without focus.",
       "keyboard", runtime_pages("keyboard", shell, allp, aux), ["colophon.html"],
       note="Each stop is compared with the same element at rest; a drawn marker's filled hit area counts too. The mark's contrast and size are not measured.")
    rt("The generated pages print: sticky elements release, nothing stays hidden, figures do not break across pages.", "print", runtime_pages("print", shell, allp, aux), ["colophon.html"])
    rt("Reduced motion is respected: nothing animates for a reader who asked for none.", "motion", runtime_pages("motion", shell, allp, aux), ["colophon.html"])
    rt("Every page fits a 320px viewport, except the pages declared in content/declared.json, each of which must still need the exception.", "fit", runtime_pages("fit", shell, allp, aux), ["colophon.html"])
    rt("The word count leaves out the site's own chrome around a piece.", "chrome", runtime_pages("chrome", shell, allp, aux), ["colophon.html"])
    rt("Each role link on the home page lands on its role's scene with the heading in view, at desktop and phone widths; where the side locator is shown it names that role and the sphere faces the scene's document; back at the top the sphere is as large as it began; once the scroll has stopped no frame is requested and no canvas is drawn.",
       "descent", runtime_pages("descent", shell, allp, aux), ["index.html"])
    rt("No page logs a console error or throws an uncaught exception while it is measured.", "errors", runtime_pages("errors", shell, allp, aux), ["colophon.html"])
    rt("Every drawing the home page is made of is drawn: the globe, the audit forest with its four marked trees, the sampling dial, the tax zero, the FP&A map, the price steps and the flat map that ends the page, in both themes at desktop and phone widths. Of the trees in the forest, those that stand over each cut-off line are as many as score over it.",
       "scenes", runtime_pages("scenes", shell, allp, aux), ["index.html"])
    rt("Text over the audit forest reaches 4.5:1 against the pixels the forest draws behind it, in both themes.",
       "contrast", runtime_pages("contrast", shell, allp, aux), ["index.html"],
       note="Words cut to a 1 px box, kept for a screen reader and not drawn, are not measured.")
    rt("For a reader who asked for reduced motion, a role link moves the page in one jump, and nothing animates after it.",
       "jump", runtime_pages("jump", shell, allp, aux), ["index.html"])
    rt("At desktop widths the figures of the home page's scenes and of the research shelf show whole: no figure frame on either page "
       "scrolls sideways or runs past what clips it.",
       "figband", runtime_pages("figband", shell, allp, aux), ["index.html", "research.html"])

    rt("With a role chosen in the address, the home sphere numbers that role's pieces to open first with labels joined to their discs where the "
       "sphere stands beside the text: at every width from 64rem up every label is placed, none covers another or leaves the sphere's "
       "box, and below 64rem none is shown; at no width does the page scroll sideways, and once the sphere has turned to the role no "
       "frame is requested.",
       "lens", runtime_pages("lens", shell, allp, aux), ["index.html"])
    rt("The theme selector is an offer, not an icon: two named states, Obsidian and Archival light, one pressed; one soft glow on the button on a first visit, over within two seconds, and never on a later visit or for a reader who asked for less motion; nothing else that moves by itself; a switch that settles with no frame requested; a focus ring on the offer from the keyboard.",
       "theme", runtime_pages("theme", shell, allp, aux), ["index.html"])
    rt("What a reader can work on the home page answers the hand and then rests: following the headline's word back to its check and changing a digit there, choosing a reading, pulling the zero apart, weighting either side "
       "of the price test, pressing a skill, which brings the finding that shows it, and pointing at one tree of the forest, which then says its score and where that stands, each reach their end state at desktop and phone widths, no frame is requested once they have, and for a reader who asked for "
       "reduced motion they arrive at once.",
       "hands", runtime_pages("hands", shell, allp, aux), ["index.html"])
    rt("The globe on the home page can be turned by hand, with a mouse, a finger or the keys. The place taken hold of stays under the pointer; let go, the globe runs on in one movement, never turns back, and comes to rest on a piece, "
       "one of the chosen role's if there is one, which the page then names, says something of and links to. A hand that rests before it lets go throws nothing, a finger that means to scroll the page is never caught, and for a reader who asked for less motion the globe is on its piece at once.",
       "held", runtime_pages("held", shell, allp, aux), ["index.html"])
    rt("When the reader has turned the globe and it settles, light wells up from the piece it came to and dies away within a second and a half. It comes after the button, a key, a role or a throw, and never by itself: not when the page loads and not for a scroll alone. "
       "The picture it leaves is the one that a reader who asked for less motion, and is shown no light, has at once, and no frame is requested after it.",
       "lamp", runtime_pages("lamp", shell, allp, aux), ["index.html"],
       note="Read from the globe's own canvas: how long it goes on being drawn while the globe stands still, and its pictures, dot for dot.")
    rt("Beside the globe the ground's own lines bend round an opening that leads to the islands. It stands clear of every word, opens when it is pointed at or reached by key, shuts when it is let go, and never covers the globe or keeps the hand from it. "
       "What is seen through it is the islands' own drawing, and a press goes through: to the head of their page, or to one island if that was pressed, and the page there begins with the same picture the way ended on. Nothing of the islands is asked for before the reader comes near, no frame is asked of the page, a reader who asked for less motion has it open or shut with nothing between, and on a phone it stands small beside the words that lead there. A tablet turned half way down the page, a page opened there again and a machine without the graphics each leave the page whole and the link a link.",
       "gate", runtime_pages("gate", shell, allp, aux), ["index.html"],
       note="Read from photographs of its own sheet at three window sizes, from its worker, and from what stands under the pointer.")
    rt("Scrolling works the home page's drawings and never decides what they say: each stands on its question until a third of it is on screen (a quarter, for one that nearly fills the window), ends on the "
       "answer the page was written with, in the same words and figures a reader without a script is given, while it can be seen as whole as the window allows, goes back the way it came, and gives "
       "the same answer at once to a reader who jumps to it. A turn of a wheel is followed in several steps, the last within a third of a second, and wherever the scroll rests no word of the drawing is left part faded. The count drawn beside the skills and the two returns below the scenes answer the scroll too, and every skill with a figure, pressed in turn, brings the one finding it names and marks itself alone. For a reader who asked for reduced motion the answer stands from the start. No frame is requested "
       "once the scroll has stopped.",
       "worked", runtime_pages("worked", shell, allp, aux), ["index.html"])
    rt("A control on the desk and the disappearing exception answers within a quarter of a second, stands in the same state at once for a reader "
       "who asked for reduced motion, and once a figure has been re-run the rule beside it takes the accent, gives it back, and nothing runs after.",
       "state", runtime_pages("state", shell, allp, aux), ["disappearing-exception.html"])
    rt("A drawing the home page has of a claim goes with the reader into that claim's paper: pressed from its scene, the forest, the value map and the price steps are there in the paper's first picture, say what they said when they were left, "
       "the first two set out from the very place they stood in, and nothing that comes later pushes them. There the words over the forest reach 4.5:1 with the cut-off at rest and at its lowest, the ring on the value map can be taken to every recorded value and "
       "goes with the two sliders, and the nought of the tax case is kept back until the reader has marked the file and opens then. For a reader who asked for reduced motion the same states come at once, and once anything has answered no frame is requested.",
       "papers", runtime_pages("papers", shell, allp, aux), ["index.html", "flagged-in-hindsight.html"],
       note="Read with the cut-off at its lowest, the numbers that stand on lit trees are left out: they carry a halo of their own, which the measure takes away with the words.")
    rt("On the other main pages, scrolling inks what is already printed there: a section's own line, and under each row of a shelf a line as long as "
       "that piece's measured words. What is in the first window is whole as the page opens, a line below it is inked as it is reached and gives the "
       "ink back on the way up, all are whole at once for a reader who asked for reduced motion, and no frame is requested once the scroll has "
       "stopped. On About the print beside the short version lights exactly the pieces the records put behind each row. On Selected each of the seven "
       "drawings stands on its question as it comes in, on its answer once it is above the middle of the window, and goes back by the same way.",
       "inked", runtime_pages("inked", shell, allp, aux), ["about.html", "library.html", "selected.html"])
    rt("On Work every link the Atlas records between two pieces is one curve in the margins, from the one row to the other within half a pixel, and stays so when the list "
       "is filtered, searched, sorted or pushed down by opened names. Pointing at a row, or reaching it by keyboard, lights its own curves and no other, marks the rows they "
       "reach, and says in the group's heading how many links there are and with which pieces, without moving anything on the page; the hand gone, all of it goes back. A press on a row's "
       "count of linked pieces opens their names as links, on a phone too. No frame is requested at rest.",
       "woven", runtime_pages("woven", shell, allp, aux), ["library.html"])
    rt("The islands page loads only when it is asked for, and each scene's link opens its own island. Its cloud is the only thing on it that moves while nobody touches it: "
       "slowly, not under the cloud, not in a hidden tab and not for a reader who asked for less motion. Scrolling alone goes down one claim and then past the feet of the others, each with its figure and its document. The arrow keys reach every island, a slow chip is given fewer dots, "
       "and every word is there without the script, without the drawing and on paper.",
       "isles", runtime_pages("isles", shell, allp, aux), ["controls.html"])
    rt("The editor, admin.html, loads with no console error, no uncaught exception and no failed request, asks nothing of another origin until it is connected, "
       "requests no frame while idle, and its controls respond: the tabs and the search before a connection exists, the theme button, the connection form "
       "keeping the repository in this browser and the token in this tab only, and, connected through a stub of GitHub that refuses every write, "
       "the list of every recorded piece, the search, the editor, an edit that enables Publish, the guard that holds Publish without a token, "
       "the files and the site text; nothing is written.",
       "admin", runtime_pages("admin", shell, allp, aux), ["controls.html"],
       note="Measured on this tree's copy, served locally, with GitHub stubbed. On the live site the editor talks to GitHub, and a refusal there "
            "(a rate limit, an expired token) logs one resource error in the console that the page reports in its own words.")

    off = state.get("offline")
    cases = neg["runtime"].get("offline", [])
    when, gate = _when_false(cases)
    claim = "A saved offline copy survives a publish, the file that changed is refreshed in it, and the editor is never served from it."
    if off:
        ok = offline_ok(off)
        ed = off.get("editor") or {}
        edt = ("not measured" if not ed else "served from the network on both visits and held in no cache"
               if (ed.get("stored") is False and ed.get("fresh") is True) else "held in the cache" if ed.get("stored") else "served stale after the publish")
        text = (f"{off.get('before', 0)} files held before a simulated publish, {off.get('after', 0)} after, "
                f"the changed page {'refreshed' if off.get('refreshed') else 'not refreshed'}; the editor {edt}")
        status = "failed" if not ok else ("untested" if gate else "held")
        if not ok:
            ctx["problems"].append("register: the offline claim fails: %s" % json.dumps(off))
        rows.append(_row(claim, "build/audit.js", [], text, status, ["colophon.html"], (gate.capitalize() + ".") if (ok and gate) else None, when, "offline"))
    else:
        rows.append(_row(claim, "build/audit.js", [], "for this build", "open", ["colophon.html"], None, when, "offline"))

    t = T.get("colour", {})
    checked("On the figures the site lifts out of its pieces, no meaning is carried by colour alone: every colour a figure's marks use is declared with a meaning in words and named in a key under the figure.",
            ["30"], f"{t.get('colours', 0)} meaning colours across {t.get('figures', 0)} lifted figures on {t.get('pages', 0)} pages, {t.get('unnamed', 0)} unnamed, {t.get('stray', 0)} declared and unused",
            ["research.html", "index.html", "colophon.html"],
            note="The figures a piece draws inside itself are the piece's own and are not held to this; the sphere and the corpus figure carry their keys on their pages.")
    t = T.get("restated", {})
    checked("Every number a figure on the generated pages draws is restated in the page's text outside the drawing.", ["31"],
            f"{n(t.get('numerals', 0))} numerals drawn by {t.get('figures', 0)} figures on {t.get('pages', 0)} pages, {t.get('missing', 0)} not restated",
            ["research.html", "index.html", "colophon.html"])

    t = T.get("marks", {})
    checked("The three marks the pages draw are the geometry in content/marks and nothing else: every element, "
            "coordinate and stroke width is the file's, no surface draws an element its file does not carry, "
            "the thinnest stroke on every surface clears one device pixel at the size it is drawn, and the "
            "stylesheet does not resize any of them.", ["34"],
            f"{t.get('files', 0)} files of {t.get('elements', 0)} elements on a {t.get('grid', 0)} unit grid, drawn on {t.get('pages', 0)} pages: "
            + "; ".join("%s draws %d of %d at %g times, %.2f device pixels at %gpx"
                        % (d["key"], d["drawn"], d["of"], d["scale"], d["thin"], d["px"])
                        for d in (t.get("detail") or []))
            + f"; {t.get('mismatched', 0)} marks that are not their file's geometry, {t.get('unknown', 0)} elements "
              f"drawn that no file carries, {t.get('thin', 0)} strokes under a device pixel; of the "
              f"{t.get('invariants', 0)} values the marks' own sheet states, {t.get('carried', 0)} are readings the files bear out",
            ["colophon.html", "controls.html"],
            note="The sheet that came with the marks is not a source here: where a stated value and the drawn path "
                 "disagree, the path is what the site draws and what this check reads.")

    t = T.get("instruments", {})
    checked("The six verification glyphs, the seal and the figure on every statement row are the geometry their "
            "files and their measurements produce and nothing else: each glyph is its file's elements, the seal is "
            "its file with the one stroke no size can hold dropped and the rest lifted by one factor, every figure "
            "is what its own document's words, figures, tables and recorded links draw, every dimension the callout "
            "ledger prints is what a second walk of the same path data reads, and the stylesheet resizes none of them.", ["35"],
            f"{t.get('glyphs', 0)} glyphs of {t.get('glyph_elements', 0)} elements and {t.get('seal', 0)} seal, "
            f"{t.get('drawn', 0)} drawn across {t.get('pages', 0)} pages; "
            f"{t.get('figures', 0)} figures for {t.get('of', 0)} pieces, each rebuilt here from the four measured values; "
            f"{t.get('callouts', 0)} dimension callouts walked a second time from the same two files; "
            f"{t.get('mismatched', 0)} that are not the geometry they claim, {t.get('thin', 0)} strokes under a device pixel",
            ["colophon.html", "library.html", "about.html"],
            note="This check keeps its own reader and its own arithmetic, so an emitter that invents an element or "
                 "draws one document's figure on another document's row is caught by something that never asked it.")

    t = T.get("contrast", {})
    checked("Every colour the site sets text in clears the 4.5:1 a reader needs, on every surface a page stands it "
            "on, in both themes, and no light or gradient is painted behind it. The dark ground is declared "
            "twice, once for a browser that asks for it and once for the button, and the two say the same thing. "
            "The border of a control clears 3:1.",
            ["36"],
            f"{t.get('tokens', 0)} text colours across {t.get('themes', 0)} themes, {t.get('pairs', 0)} colour and "
            f"ground pairs measured, {t.get('under', 0)} under the floor; the narrowest is "
            f"{t.get('worst_at', 'nothing measured')} at {t.get('worst', 0)}:1 against a floor of {t.get('floor', 0)}:1; "
            f"{t.get('mirrored', 0)} tokens of the dark ground declared in both places and agreeing in both",
            ["colophon.html", "controls.html"],
            note="Computed from the tokens in site.css on this build, not from a comment beside them: a palette edit "
                 "that lowers a ratio fails the build rather than the audit.")

    t = T.get("scope", {})
    checked("Every table header the build writes says which cells it heads.", ["37"],
            f"{t.get('th', 0)} header cells on {t.get('pages', 0)} generated pages, {t.get('bare', 0)} with no scope, "
            f"{t.get('wrong', 0)} with a scope that is not one",
            ["colophon.html"],
            note=f"The generated pages only. The tables inside the {T.get('listed', {}).get('n', 0)} pieces are the pieces' own markup and are not "
                 "rewritten here, so this claim does not reach them.")

    t = T.get("cases", {})
    checked("Every slot the selected-work page fills points at something already on the site: a heading the piece "
            "itself carries, quoted as the invariance record holds it; another listed piece the corpus records a "
            "link to; or a value this build computed. A slot nothing answers is printed as not carried and counted.",
            ["38"],
            f"{t.get('slots', 0)} slots over {t.get('pieces', 0)} pieces: {t.get('sec', 0)} a section, "
            f"{t.get('doc', 0)} a linked document, {t.get('rec', 0)} a record, {t.get('gap', 0)} not carried; "
            f"{t.get('quoted', 0)} headings quoted, {t.get('misquoted', 0)} that the record does not hold, "
            f"{t.get('broken', 0)} placements that resolve to nothing",
            ["selected.html", "colophon.html"],
            note="Which heading answers which slot is a reading of the piece and is declared in content/cases.json. "
                 "The check holds that every placement resolves and that every quotation is exact. It does not hold "
                 "that the reading is the right one, and nothing here claims it does.")

    t = T.get("capabilities", {})
    checked("Every capability the about page claims names the work that evidences it, every piece it names is one "
            "the site lists and links, and every total printed beside a claim is the sum of that claim's own "
            "pieces, recomputed on the build rather than typed.",
            ["39"],
            f"{t.get('caps', 0)} capabilities, {t.get('named', 0)} pieces named, {t.get('unknown', 0)} not listed, "
            f"{t.get('empty', 0)} with nothing behind them, {t.get('unlinked', 0)} named but not linked, "
            f"{t.get('wrong', 0)} totals that do not match their pieces",
            ["about.html", "colophon.html"],
            note="Which pieces evidence which capability is a reading and is declared in content/capabilities.json. "
                 "The sets overlap, so their subtotals do not add to the corpus. The check holds the arithmetic and "
                 "the membership's existence, not the judgment.")

    t = T.get("dossier", {})
    checked("The dossier register reads origin, citation degree and header counts from the recorded work. "
            "No register stamps its own facts as verified, and all of them share one measured typography.",
            ["40"],
            f"{t.get('rows', 0)} shelf rows, {t.get('headers', 0)} piece headers and {t.get('keys', 0)} Atlas definitions; "
            f"{t.get('wrong', 0)} readback disagreements",
            ["library.html", "atlas.html", "controls.html"],
            note="The register states what was measured. Converted-header registers are excluded from document prose counts.")

    t = T.get("lineage", {})
    checked("The tax-base roots name recorded valuation inputs and outputs. Every drawn value, ancestor and "
            "branch matches the recorded reconciliation, with both readings checked independently of the SVG emitter.",
            ["41"],
            f"{t.get('nodes', 0)} recorded nodes, {t.get('edges', 0)} branches, {t.get('ancestors', 0)} source records and "
            f"{t.get('identities', 0)} reconciliation identities; {t.get('wrong', 0)} readback disagreements",
            ["canadian-dcf-cca.html", "controls.html"],
            note="This figure traces the tax-base reconstruction. It does not claim to map every dependency of the valuation model.")

    t = T.get("hire", {})
    checked("Every generated page and every piece with site navigation links to the resume.", ["43"],
            f"{t.get('missing', 0)} of {t.get('pages', 0)} pages without a resume link",
            ["resume.html", "controls.html"])

    t = T.get("brief", {})
    checked("The hire brief on the selected-work page is written once per lens and once for Everything, which is the "
            "only one shown with scripts off; every brief carries the resume's own proof figure, the co-op term, the "
            "program the resume declares and the email address the resume page shows. The key under the matrix names its columns with the numbers and titles the "
            "column heads carry, and a lens's optional review order names only pieces the review map places.",
            ["44"],
            f"{t.get('briefs', 0)} briefs for {t.get('lenses', 0)} lenses, {t.get('shown', 0)} shown with scripts off, "
            f"{t.get('proofs', 0)} carrying the proof, {t.get('mail', 0)} writing to the resume's address; {t.get('keyed', 0)} keyed names for {t.get('columns', 0)} columns; "
            f"{t.get('ordered', 0)} ordered pieces; {t.get('wrong', 0)} that disagree",
            ["selected.html", "controls.html"],
            note="The brief restates what the resume and the lens record already hold; which piece a lens opens first "
                 "and the order it gives the cards are readings, declared in content/pieces.json.")

    checked("The downloadable resume is built from the current entries and print layout.",
            ["54"],
            "The PDF and page give the recorded name, contact details, co-op term, employer, dates and degree.",
            ["resume.html"],
            note="The build checks the print inputs against their digest in the file and reads the text back from the PDF.")

    t = T.get("cards", {})
    checked("Every link-preview card was drawn in the self-hosted faces, and every piece's card for this site's own "
            "address: the tool that draws the cards records the digest of each font it set and the host a piece's card "
            "prints, and the build holds every record to the font files this site ships and to the host of its URL. A card "
            "that shows its piece's own drawing shows the one the page carries.",
            ["45"],
            f"{t.get('cards', 0)} cards, {t.get('recorded', 0)} recorded; {t.get('host', 0)} drawn for another host, "
            f"{t.get('font', 0)} in another face, {t.get('unrecorded', 0)} with no record; "
            f"{t.get('art', 0)} with a drawing, {t.get('art_wrong', 0)} of them no longer the page's",
            ["colophon.html"],
            note="A card is a picture, so its text cannot be read back here; the record written by build/cards.js "
                 "when it drew the card is the witness, and that tool refuses to record a card whose face did not load "
                 "or that asked the network for anything.")

    t = T.get("desk", {})
    checked("The Dollarama desk prints only what the recorded valuation holds. The model inside the page is the one "
            "the valuation wrote; the page's own script, run outside the browser on every build, returns every figure "
            "the build computes from that record; the bridge the desk derives from the lattice equals the one the "
            "valuation recorded by its own route; every dollar figure it shares with the valuation page is printed "
            "there too; the workbook it links still labels the cells it names; every numeral the reader sees is "
            "one a fresh render prints; and the page's style and main part are, to the letter, what its own module writes today.",
            ["46"],
            f"{t.get('compared', 0)} figures compared between the page's engine and the build, {t.get('bridge', 0)} "
            f"bridge figures against the record, {t.get('shared', 0)} shared with the valuation page, "
            f"{t.get('labels', 0)} workbook labels, {t.get('numerals', 0)} numerals read back; {t.get('wrong', 0)} disagreements",
            ["dollarama-desk.html", "controls.html"],
            note="The desk reads surfaces computed at one discount rate. The check holds that the page, its script and "
                 "the valuation page agree with those surfaces. It does not hold that another rate would rank the "
                 "drivers the same way.")

    t = T.get("signcase", {})
    checked("The Tax lens case is the arithmetic of its fictional slips. Every total, test result and line effect on the "
            "page is rendered again from content/sign-case.json by the module that wrote it, and the page must match; "
            "every form, box and line it names cites a source the page lists, and a lens that names its evidence opens "
            "with a listed piece that carries the anchor it points at.",
            ["47"],
            f"{t.get('slips', 0)} slips and {t.get('rows', 0)} keyed rows, {t.get('outcomes', 0)} outcomes of which the "
            f"reader is shown one, {t.get('sources', 0)} sources cited, {t.get('evidence', 0)} lens evidence links; "
            f"{t.get('wrong', 0)} that disagree",
            ["would-you-sign.html", "controls.html"],
            note="The slips, issuers and amounts are fictional, and the page says so. The check holds the arithmetic and "
                 "that each citation exists, not the judgment of which mark is right, and not what the CRA pages say today.")

    t = T.get("tieout", {})
    checked("The Tax case drawing traces each slip to its keyed rows. The bars share one scale and the "
            "overstatement on one line cancels the shortfall on another, leaving total income unchanged.",
            ["58"],
            f"{t.get('labels', 0)} labels read and {t.get('marks', 0)} marks measured, "
            f"{t.get('wrong', 0)} drawings that disagree",
            ["would-you-sign.html", "controls.html"],
            note="The check reads the figure off the finished page against the fictional slips in "
                 "content/sign-case.json. It holds the drawing to the arithmetic. Which mark to make "
                 "remains the reader's judgment.")

    t = T.get("t1figures", {})
    checked("The T1 review diagnostic's visible figures match a fresh rendering from its recorded content.",
            ["60"],
            f"{t.get('flags', 0)} active flags and {t.get('sources', 0)} sources; {t.get('wrong', 0)} disagreements",
            ["t1-review-diagnostic.html", "controls.html"],
            note="The comparison holds the page to its content and renderer; it does not verify the CRA sources independently.")

    t = T.get("t1cases", {})
    checked("Each fictional T1 return fires exactly the flags its record expects when the page's JavaScript runs.",
            ["61"],
            f"{t.get('cases', 0)} cases and {t.get('flags', 0)} active flags; {t.get('wrong', 0)} disagreements",
            ["t1-review-diagnostic.html", "controls.html"],
            note="The cases exercise the implemented questions, not the completeness or correctness of tax advice.")

    t = T.get("preview", {})
    checked("A link to the site says what the site records before anyone clicks it: the site card was drawn saying the "
            "name, the co-op term and the headline content/pieces.json records, and the home, about and selected-work pages each give "
            "search and link previews one description that carries the recorded co-op term and the first paid-work "
            "proof content/resume.json declares, in the resume's own words.",
            ["48"],
            f"{t.get('cards', 0)} site card of {t.get('lines', 0)} lines and {t.get('pages', 0)} page descriptions, "
            f"{t.get('held', 0)} holding; {t.get('wrong', 0)} that disagree",
            ["index.html", "about.html", "selected.html"],
            note="The card's words are read from the record build/cards.js wrote when it drew them, as check 45 reads "
                 "its host and face; which proof leads is content/resume.json's order, not a judgment made here.")

    t = T.get("journalcase", {})
    checked("The Audit lens case is the arithmetic of its fictional journal. Every entry, the sample, and every total, "
            "test and effect on the page is generated again from the seed and rows in content/journal-case.json by the "
            "module that wrote it, and the page must match; the module refuses content under which the sample no "
            "longer finds the one entry in the wrong account.",
            ["49"],
            f"{t.get('entries', 0)} entries, {t.get('picked', 0)} picked and read against their documents, "
            f"{t.get('exceptions', 0)} found in the wrong account; {t.get('outcomes', 0)} outcomes of which the reader "
            f"is shown one; {t.get('wrong', 0)} pages that differ from the computation",
            ["would-you-pass.html", "controls.html"],
            note="The business, its vendors, entries and documents are fictional, and the page says so. The check "
                 "holds the arithmetic, not the judgment of which mark is right.")

    t = T.get("potterledger", {})
    checked("The Potter Ledger's answers are computed, not typed. Every worked answer, and every reported figure beside it, "
            "is rendered again from content/potter-ledger.json by the module that wrote the page, and the page must match; "
            "the two years of spending add to the reported total, and every source cited is listed and every source listed "
            "is cited.",
            ["63"],
            f"{t.get('cards', 0)} worked cards and {t.get('sources', 0)} sources; {t.get('wrong', 0)} pages that differ from the "
            f"computation",
            ["potter-ledger.html", "controls.html"],
            note="The practice numbers are invented, and the page says so. The check holds the arithmetic and that each "
                 "citation exists, not what the sources say today.")

    t = T.get("chipledger", {})
    checked("The Chip Ledger's figures are its inputs and their arithmetic. The quarter's lines add to its net income, the "
            "margin series ends on that quarter's own margin, the supplier rows add to the total the claim names, and every "
            "figure on the page is rendered again from content/chip-ledger.json by the module that wrote it.",
            ["64"],
            f"{t.get('claims', 0)} statements tested, {t.get('held', 0)} confirmed, {t.get('part', 0)} in part, "
            f"{t.get('failed', 0)} not; {t.get('quarters', 0)} quarterly margins, {t.get('sources', 0)} sources; "
            f"{t.get('wrong', 0)} pages that differ from the computation",
            ["chip-ledger.html", "controls.html"],
            note="The check holds the arithmetic and that the figures agree with each other. It does not read the filings, "
                 "and which verdict a statement earns is a judgment made on the page.")

    t = T.get("exceptioncase", {})
    checked("The disappearing exception is what its synthetic file produces. The products and price lines are generated again "
            "from the seed in content/exception-case.json, the test is run four ways in exact fractions, and the page and the "
            "file it offers for download must both match; the module refuses a file in which rounding early hides nothing. "
            "The version of the test on the home page is worked out again from the downloadable file.",
            ["65"],
            f"{t.get('products', 0)} synthetic products, {t.get('lines', 0)} price lines, {t.get('methods', 0)} methods; "
            f"{t.get('hidden', 0)} products hidden by rounding first; {t.get('wrong', 0)} pages or files that differ",
            ["disappearing-exception.html", "index.html", "controls.html"],
            note="The file is synthetic, its seed was chosen to show every effect, and the page says both. The check holds "
                 "the computation, not that a real file would behave this way.")

    t = T.get("plate", {})
    checked("The opening plate on the Dollarama valuation draws the close, the gap between the two readings and both "
            "tax effects on one scale from the recorded valuation. Every label prints the recorded amount to the cent "
            "in order, with no other text or number on the plate; every bar and the close line sits at its amount over "
            "the gap; the bridge closes; and each tax effect equals its reading less the same reading on book "
            "depreciation.",
            ["51"],
            f"{t.get('values', 0)} labelled values and {t.get('marks', 0)} drawn marks read back against the record; "
            f"{t.get('wrong', 0)} that disagree",
            ["canadian-dcf-cca.html", "controls.html"],
            note="The plate is read off the finished page against content/valuation-output.json, not against the "
                 "formatter that drew it. It holds that the plate states the recorded amounts at their proportions. "
                 "It gives neither reading a probability and does not hold that the close endorses either one.")

    t = T.get("crucible", {})
    checked("Each Crucible run's claim matrix is its own docket: every claim card's verdict and evidence tier counts "
            "to the totals the run page states, every claim the verdict rests on is a card on that page, the cockpit's "
            "counts are each run's own, and the matrix and the cockpit's strips are exactly what the cards produce.",
            ["55"],
            f"{t.get('claims', 0)} claim cards in {t.get('runs', 0)} runs, {t.get('basis', 0)} verdict basis links, "
            f"{t.get('pages', 0)} pages compared; {t.get('wrong', 0)} that disagree",
            ["crucible-cockpit.html", "crucible-run-0.html", "crucible-run-b.html", "crucible-run-c.html"],
            note="The check holds the counts and the order to the cards. It does not judge a verdict, or whether "
                 "the claims a verdict rests on survived the audit.")

    t = T.get("bench", {})
    checked("The three practice tools keep what each rests on in view. The IFRS 15 trainer's standfirst, which says "
            "what the bank covers, what it was verified against and that judgment is not scored, stands above the "
            "drill at every width, folded into nothing and hidden by no rule, and the count it opens with is the "
            "bank's. The ECON 102 spoken drill keeps one source per prompt row, and every source it names stands in "
            "the module that row cites. The Cockpit links its own manifest, every icon is the size the manifest "
            "declares, and the worker the build writes keeps the page, the manifest and the icons offline.",
            ["56"],
            f"{t.get('pages', 0)} tools; {t.get('standfirst', 0)} standfirst in view counting {t.get('items', 0)} "
            f"items; {t.get('sources', 0)} drill sources for {t.get('rows', 0)} prompt rows, {t.get('named', 0)} "
            f"named by class in their own module; {t.get('icons', 0)} icons at their declared size, "
            f"{t.get('offline', 0)} files kept offline; {t.get('wrong', 0)} that disagree",
            ["ifrs15-judgment-trainer.html", "econ102-exam-trainer.html", "daily-learning-cockpit.html"],
            note="Read from the pages' own markup, styles and scripts on this build. Whether a judgment is scored, "
                 "whether a spoken answer is right and whether a phone installs the Cockpit are behaviour in a "
                 "browser, not held here.")

    t = T.get("chords", {})
    checked("The Atlas draws only the links the documents record. Every chord it can draw is a link one document's "
            "prose makes to another, read back from the page and harvested again from the documents, as a set, in "
            "count and in direction; the index under the sphere names the same links, both ways, for a reader with "
            "no JavaScript; and the script draws a chord from one place only, the lit or pointed document's own "
            "links, filled from that harvest alone.",
            ["50"],
            f"{t.get('drawable', 0)} chords drawable of {t.get('recorded', 0)} recorded links, {t.get('lines', 0)} "
            f"index lines, {t.get('calls', 0)} place that draws a chord; {t.get('wrong', 0)} that disagree",
            ["atlas.html", "controls.html"],
            note="The script half reads atlas.js as source rather than counting chords in a browser, so it holds where "
                 "a chord can come from, not that every chord drawn is seen.")

    from flagged_figures import check_cutoff
    ran.add("66")
    for problem in check_cutoff():
        fired.add("66")
        ctx["problems"].append("check 66: flagged-in-hindsight.html: " + problem)
    checked("The cut-off slider uses the published scores and marks the turn from a miss to a flag in hindsight.",
            ["66"], "Every slider step compared with the scored years and the no-score case",
            ["flagged-in-hindsight.html"],
            note="The check runs the page's decision and rendering functions with stand-in elements. "
                 "A browser test is still needed to measure contrast and layout.")

    t = T.get("shelf", {})
    checked("The plates that open three research pieces say what their pages say. Each is written again on every "
            "build from its own page's text, and the page must carry exactly that plate: Predictive History's two "
            "rates and intervals as its rail states them, Five Shall's requirement paragraphs as their verbatim "
            "extracts read, and Zakaria's verdict cells as its claims' chips, which must add to the tally the page "
            "prints.",
            ["57"],
            f"{t.get('plates', 0)} plates read, {t.get('current', 0)} current; {t.get('stale', 0)} stale, "
            f"{t.get('refused', 0)} refused",
            ["predictive-history.html", "five-shall-paragraphs.html", "zakaria-putin-audited.html"],
            note="The check holds each plate to its own page, not the page to the record behind it: whether a rate or "
                 "a verdict is right is the piece's own argument, held by its own sources.")

    t = T.get("core", {})
    checked("The first screens of the five core pages draw what the records hold. On Work, the profile carries one mark "
            "per piece, origin by origin in shelf order, each bar its measured words on one scale and each row counting "
            "its own pieces; on the Atlas, every label's strokes stand at its place in the sequence; on About, the print "
            "sets the title of every piece once and once only, each on a link to its own piece; on Notes, the opening register prints each result over its "
            "denominator, the claims as the register counts them and the falsifications as the record holds them, one "
            "stroke each. Over the home sphere, each role's names link the pieces its exhibit goes on to, in the role's "
            "order, each named for the piece it opens, outside the box hidden from assistive technology, and nothing "
            "stands for a role not declared.",
            ["52"],
            f"{t.get('marks', 0)} profile marks in {t.get('origins', 0)} origins, {t.get('plates', 0)} label progress rows, "
            f"{t.get('titles', 0)} titles in the print, {t.get('registers', 0)} register rows; {t.get('roles', 0)} roles, "
            f"{t.get('links', 0)} names over the sphere; {t.get('wrong', 0)} that disagree",
            ["library.html", "atlas.html", "about.html", "colophon.html", "index.html"],
            note="Read from the pages as written. Which pieces a role opens with is declared in content/pieces.json "
                 "under lenses, and the check holds the links to that declaration, not the choice. Where the beacons "
                 "land on the sphere is measured in a browser, under L.")

    t = T.get("exhibits", {})
    checked("On the home page every declared role has a link and an exhibit, in the declared order; each exhibit prints the figure its record gives and goes on to the role's next pieces; each drawing is read back against its record, the trees against the scores, the nought's strokes against the two errors, the map's corners against the bridge, whose parts must add to its gap, and the price strokes against the lines; choosing a role marks that role and no other; every further result is the one content/results.json records, with its proof still printed by the piece it links; and every skill leads to the findings its records join it to, with their own figures, or to nothing.",
            ["59"],
            f"{t.get('roles', 0)} roles, {t.get('also', 0)} further pieces, {t.get('drawn', 0)} drawn marks read, {t.get('chosen', 0)} choices run, {t.get('results', 0)} results checked and {t.get('skills', 0)} lines of skills followed to {t.get('led', 0)} figures; {t.get('wrong', 0)} disagreements",
            ["index.html"],
            note="The choices are run through the page's own handler. The check holds the figures and the links to their records. Which figure or result is worth showing is an editor's choice. A skill and a finding are joined when the role names the piece and the words of the piece's record meet the skill's, which the check works out in a way of its own; that the piece shows the skill well is for a reader to judge.")

    t = T.get("carried_roles", {})
    checked("Hiring links and role selectors use declared roles. The first piece under Canadian tax and law on the resume belongs to the Tax list.",
            ["62"],
            f"{t.get('pages', 0)} pages, {t.get('links', 0)} role links and {t.get('sources', 0)} role sources checked, {t.get('wrong', 0)} disagreements",
            ["index.html", "resume.html"],
            note="The build reads the links and role data from the finished pages and compares them with content/pieces.json.")

    t = T.get("reperform", {})
    checked("The home page's origin piece counts are counted numbers that add to the printed total, the provenance dialog can re-perform that footing, and the corpus figure on the method page names the roles each document belongs to.",
            ["67"],
            f"{t.get('counts', 0)} origin counts, {t.get('roles', 0)} corpus rows with roles, {t.get('dialog', 0)} Re-perform control; {t.get('wrong', 0)} disagreements",
            ["index.html", "colophon.html"],
            note="The check reads the rendered totals, the provenance dialog and the corpus figure. It holds the counted addends and the role attributes, not the wording of the footing sentence.")

    t = T.get("flowcharts", {})
    checked("Every flowchart a piece carries as source is drawn from that source, once for a wide screen and once for a phone: every step, every arrow and every word on one is in both drawings, no more and no fewer, and the source itself is hidden.",
            ["68"],
            f"{t.get('charts', 0)} flowcharts on {t.get('pages', 0)} pages: {t.get('steps', 0)} steps, {t.get('arrows', 0)} arrows, {t.get('labels', 0)} of them with words, {t.get('groups', 0)} groups; {t.get('wrong', 0)} disagreements",
            ["controls.html"],
            note="The check reads the source with its own patterns and the drawings off the finished page. It holds the drawings to the source, not the source to the textbook it restates.")

    t = T.get("title_carried", {})
    checked("Every piece names exactly one element to receive the title pressed on this site's own pages, under the name site.js gives that title, and turns the move between pages off for a reader who asks for less motion.",
            ["69"],
            f"{t.get('pages', 0)} pieces, {t.get('named', 0)} titles named, {t.get('wrong', 0)} disagreements",
            ["controls.html"],
            note="The check counts the named element in the finished markup and reads the two style rules. It does not read which element carries the name, or watch the browser move it. A browser without the feature changes the page plainly.")

    t = T.get("one_ground", {})
    checked("The name in each piece's return bar is set with the face, weight and size of the header on the site's own pages, and the sheet the pieces share holds the same nine colours as the site's: paper, panels, inks, rules and the accent, in light and in dark.",
            ["70"],
            f"{t.get('bars', 0)} bars, {t.get('tokens', 0)} values compared, {t.get('old', 0)} older pieces given the shared voice, {t.get('wrong', 0)} disagreements",
            ["controls.html"],
            note="It compares written values, not how a page looks. The dark values it reads are the ones the theme switch sets, not the copy that follows the system setting. A piece without the bar is not read for the name.")

    t = T.get("figures_line_up", {})
    checked("The sheet the pieces share gives every table cell figures of one width, so columns line up, and no piece's style puts them on the page body, a paragraph, a list item, a heading or a label element.",
            ["71"],
            f"{t.get('sheets', 0)} styles read, {t.get('rules', 0)} rules that set tabular figures, {t.get('wrong', 0)} on running text",
            ["controls.html"],
            note="It reads selectors that end in those element names. A class that sets them on a sentence is not caught, nor is a piece's own style that switches them off in a table.")

    t = T.get("areas_are_dollars", {})
    checked("Where a drawing says area is dollars, its area is. The journal drawn on the audit case and the deposits drawn on the AFM 321 assignment are read back from their published curves alone, and every week and every month is within one part in a hundred of the amount in the record.",
            ["72"],
            f"{t.get('weeks', 0)} weeks and {t.get('months', 0)} months measured, the furthest {100 * t.get('worst', 0):.2f}% from its amount; {t.get('wrong', 0)} disagreements",
            ["would-you-pass.html", "afm321-baby-us-investing.html", "controls.html"],
            note="It measures the drawing sent with the page: the weeks, the two halves and the index fund's months. The other eight options, and what the drawings do when a reader chooses, are drawn in the browser by the same geometry and are not measured here.")

    t = T.get("the_wood", {})
    checked("The wood behind the four audit readings on the home page is one filing 256 ways: the ratios and weights it is drawn from are the recorded ones, and the page's count of the versions over the standard cut-off, what they share, and that none would cross at the year before's accruals, are worked out again and hold.",
            ["73"],
            f"{t.get('versions', 0)} versions scored again from mscore-results.csv and the formula in mscore.py, {t.get('over', 0)} over the cut-off; {t.get('wrong', 0)} disagreements",
            ["index.html", "controls.html"],
            note="The versions are a calculation made for the drawing: they ask which ratios decide the screen, not how likely a flag is. That a tree stands where its score puts it is measured in a browser, in the row on the home page's drawings.")

    t = T.get("undersky", {})
    checked("The ground behind the pages is given the Atlas's own marks and nothing else: each stands where the Atlas has it, is open where the globe draws it open, and is put down for the roles, the featured pieces and the group that list "
            "its pieces; by the kernel its script is given they make the density the globe carries; no other turn tried brings a tenth more of a set's marks into the margins than the one the build chose; it keeps the times and the ink the colophon "
            "states, no more than five parts in a hundred behind what is read and twenty in the open; and the pages that carry it are the ones listed. Its stars are the pieces, each once, where the Atlas has them, as long as their words make them and under the names the globe gives them, and the links a shooting star can follow are the ones the pieces make.", ["77"],
            f"{n(t.get('marks', 0))} marks and {t.get('sets', 0)} sets worked out again; {t.get('off', 0)} of {n(t.get('cells', 0))} cells of the globe's field off by more than a step and a half; {t.get('turns', 0)} turns, each against {t.get('tried', 0) // max(1, t.get('turns', 0))} others, "
            f"with at least {t.get('least', 0)} in a hundred of the set's marks in the margins; {t.get('stars', 0)} stars and {t.get('links', 0)} links; {t.get('pages', 0)} pages; {t.get('wrong', 0)} disagreements",
            ["colophon.html", "controls.html"],
            note="The globe's field is read back from the page the globe is on, and the density is worked out from the script's marks with this check's own arithmetic. That the ground is drawn where the projection puts it is measured in a browser.")

    t = T.get("plates", {})
    checked("Each of the seven drawings on the selected-work page shows what its piece says and nothing else: every score, dollar, case, slip, product, claim and "
            "measure it draws is counted again from the piece's own page, every place on a scale is worked out again from the number beside it, and every joined "
            "line leads to the slip its entry came from.", ["78"],
            f"{t.get('plates', 0)} drawings, {n(t.get('counts', 0))} things counted again and {t.get('places', 0)} places worked out again; {t.get('wrong', 0)} disagreements",
            ["selected.html", "controls.html"],
            note="It reads the drawings sent with the page and the seven pieces behind them, with patterns of its own. That the scroll takes each drawing from its question to its answer is measured in a browser, in the row on lines that take their ink.")

    t = T.get("drawn_heads", {})
    checked("The drawing in the head of a piece is the one the reader came from: each of the seven on the selected-work page stands in its piece mark for mark, but for the tax case, whose own keeps the answer back until the reader has chosen. "
            "And what the home page draws of a claim is opened into that claim's paper as the same drawing, with the same figures and words and run by the same script.", ["80"],
            f"{t.get('heads', 0)} heads, {t.get('same', 0)} the same mark for mark and {t.get('figures', 0)} figures of the others worked out again; {t.get('opened', 0)} of the home page's scenes in their own papers, {n(t.get('words', 0))} words and figures of them the same; {t.get('wrong', 0)} disagreements",
            ["selected.html", "controls.html"],
            note="That a drawing arrives as the reader left it, and answers there, is measured in a browser, in the row on the papers.")

    t = T.get("counting_rules", {})
    checked("The drawing of each finding beside the skills on the home page is ruled with that finding's own count, read from the piece, or for the scenes above them from what the scene prints: its ticks, the ones inked and its lengths are worked out again and hold, the figure beside it is the one it draws, and the words under it say what a stroke is. The two returns drawn under the team work stand at the heights of the figures the resume states.",
            ["75"],
            f"{t.get('rules', 0)} drawings, {t.get('ticks', 0)} ticks counted again; {t.get('wrong', 0)} disagreements",
            ["index.html", "controls.html"],
            note="It reads the drawings sent with the page and the pieces behind them. That the ink follows the scroll is measured in a browser, in the row on the home page's drawings.")

    t = T.get("weave", {})
    groups79 = t.get("groups") or []
    checked("Every link drawn on Work is one a piece's own text makes, and every one it makes is there: each row carries exactly the pieces its text links to, each group and the "
            "line over the list print how many links they hold, and a row's count of linked pieces is how many different pieces it is joined to.", ["79"],
            f"{t.get('links', 0)} links read again from {t.get('rows', 0)} pieces, {' + '.join(str(g) for g in groups79) or 0} by group; {t.get('joined', 0)} pieces joined to another; {t.get('wrong', 0)} disagreements",
            ["library.html", "controls.html"],
            note="The pieces are read with a parser of this check's own, not with the harvest the rows and the Atlas are written from. That each link is drawn, and where its curve ends, is measured in a browser, in the row on Work.")

    t = T.get("isles", {})
    checked("The islands page is what the build writes from the records, and every figure that heads a layer of an island is printed by the piece that island stands for, or by the home page. "
            "The home page leads to it once from the end of each scene, every generated page once from its foot, and no other page loads a part of it.", ["81"],
            f"{t.get('isles', 0)} islands, {t.get('figures', 0)} numbers looked for again; {t.get('links', 0)} scenes that lead to their own island; "
            f"{t.get('pages', 0)} pages, scripts and style sheets read for anything of it; {t.get('wrong', 0)} disagreements",
            ["controls.html"],
            note="That the page loads only when it is opened, and what moves on it, is measured in a browser, in the row on the islands page.")

    t = T.get("editor", {})
    checked("The editor, admin.html, exists and the build never writes it: every stylesheet, script and local asset it references resolves to a file, "
            "every custom property its styles read is defined by the stylesheet it loads, every element id its script names is in its markup, "
            "its script parses, the worker never stores it, the offline copy never lists it, and no index is invited to it.", ["33"],
            f"{t.get('files', 0)} file of {n(t.get('bytes', 0))} bytes, {t.get('rewritten', 0)} rewritten by the build; {t.get('refs', 0)} references, {t.get('broken', 0)} broken; "
            f"{t.get('tokens', 0)} custom properties read, {t.get('undefined', 0)} undefined; {t.get('ids', 0)} element ids named, {t.get('missing', 0)} missing; "
            f"{t.get('scripts', 0)} scripts, {t.get('unparsed', 0)} that do not parse"
            + (" (parsed by node)" if t.get("parsed_by") == "node" else " (node was not on the path, so parsing was not checked)"),
            ["controls.html"],
            note="Hand-maintained, so the em dash rule and the head rewrite leave it alone; what it does when opened is the editor row below, measured in a browser.")

    # --- asserted: no check exists ---
    # (none this build: the two claims that stood here are checks 30 and 31)

    # Unrelated controls must not share a check id. Several falsification
    # fixtures for one control stay allowed: negatives.py keys those cases
    # by the same id on purpose.
    owners = {}
    for row in rows:
        claim = row.get("claim") or ""
        for cid in row.get("checks") or []:
            if not re.fullmatch(r"\d+[a-z0-9]*", str(cid)):
                continue
            prev = owners.get(cid)
            if prev is None:
                owners[cid] = claim
            elif prev != claim:
                msg = "check %s: unrelated controls share this id" % cid
                if msg not in ctx["problems"]:
                    ctx["problems"].append(msg)

    # and none may rest on a check the build no longer calls: with nothing to
    # report it, that reads as a check that found nothing wrong
    for cid in sorted(set(owners) - ran):
        ctx["problems"].append("check 29: controls.html: a claim cites check %s, and no such check ran in this build" % cid)

    summary = {"rows": len(rows)}
    for st in ("held", "untested", "open", "asserted", "failed"):
        summary[st] = sum(1 for r in rows if r["status"] == st)
    return rows, summary


STATUS_WORD = {"held": "held", "untested": "untested", "open": "not yet measured", "asserted": "asserted", "failed": "failed"}


def _audit_age(audit):
    """How many recorded publishes since the browser audit last ran."""
    runs = ((audit.get("meta") or {}).get("runs")) or []
    age = 0
    for r in reversed(runs):
        if r.get("audit") == "ran":
            break
        age += 1
    return age, len(runs)


def render(rows, summary, audit_meta, neg_state=None):
    """The register as one table, with the lines that say when its records
    were taken."""
    groups = [("Checked by the build on every publish", lambda r: r["by"].startswith("check")),
              ("Measured in a browser, per page", lambda r: r["by"] == "build/audit.js"),
              ("Asserted, with no check yet", lambda r: r["status"] == "asserted")]
    out = []
    for title, want in groups:
        rs = [r for r in rows if want(r)]
        if not rs:
            continue
        out.append(f'<tr class="grp"><th scope="rowgroup" colspan="4">{esc(title)}</th></tr>')
        for r in rs:
            note = f'<span class="rg-note">{esc(r["note"])}</span>' if r.get("note") else ""
            when = esc(r["when"]) if r.get("when") else ("" if r["status"] == "asserted" else "")
            # a browser claim names no check number, so its row carries the letter
            # of the instrument's column for the script that links the two
            col = dict(RUNTIME_COLS).get(r.get("key"))
            letter = f' data-k="{col}"' if col else ""
            out.append(
                f'<tr class="rg-{r["status"]}"{letter}><td class="rg-claim">{esc(r["claim"])}{note}</td>'
                f'<td class="rg-by">{esc(r["by"])}</td>'
                f'<td class="rg-res"><span class="rg-st">{esc(STATUS_WORD[r["status"]])}</span> '
                f'{esc(r["result"]) if r["status"] != "asserted" else ""}</td>'
                f'<td class="rg-when">{when}</td></tr>')
    lines = []
    if audit_meta:
        audit = load_audit()
        age, nruns = _audit_age(audit)
        since = ("this publish measured" if age == 0 and nruns else
                 f"{age} publish{'es' if age != 1 else ''} since kept its records because no input moved")
        lines.append(f'<p class="audit-line">The browser measurements were recorded by <code>build/audit.js</code> '
                     f'on {esc(audit_meta.get("date", "an unknown date"))} at commit <code>{esc(audit_meta.get("commit", "unknown"))}</code> '
                     f'in {esc(audit_meta.get("browser", "a headless browser"))}; the record is '
                     f'<a href="content/audit.json">content/audit.json</a>, a page whose inputs moved since is marked not yet measured, '
                     f'and {since}.</p>')
    if neg_state:
        bm, rm = neg_state.get("build_meta") or {}, neg_state.get("runtime_meta") or {}
        nb = sum(len(v) for v in neg_state["build"].values()); nr = sum(len(v) for v in neg_state["runtime"].values())
        cb = sum(1 for v in neg_state["build"].values() for c in v if c.get("caught"))
        cr = sum(1 for v in neg_state["runtime"].values() for c in v if c.get("caught"))
        lines.append(f'<p class="register-line">The falsifications were recorded by <code>build/negatives.py</code> '
                     f'on {esc(bm.get("date", "no date"))} at commit <code>{esc(bm.get("commit", "unknown"))}</code> against code <code>{esc(bm.get("code", "unknown"))}</code>: '
                     f'{cb} of {nb} caught; the runtime falsifications by <code>build/audit.js --falsify</code> '
                     f'on {esc(rm.get("date", "no date"))}: {cr} of {nr} caught. The record is '
                     f'<a href="content/negatives.json">content/negatives.json</a>; a record taken against other code prints untested.</p>')
    table = ('<div class="tw"><table class="ctab register" id="register-table">'
             '<caption>Every claim the generated pages make about this site, the check that tests it, the last result with its denominator, '
             'and what happened when the claim was deliberately made false. '
             f'{summary["held"]} held, {summary["untested"]} untested, {summary["open"]} not yet measured for this build, '
             f'{summary["asserted"]} asserted with no check, {summary["failed"]} failed. A claim is held only while a current falsification '
             'stands behind every check it cites; a failed claim is never deployed, because the build refuses it.</caption>'
             '<thead><tr><th scope="col">The claim</th><th scope="col">Checked by</th><th scope="col">Last result</th><th scope="col">When made false</th></tr></thead>'
             '<tbody>' + "".join(out) + '</tbody></table></div>')
    return "".join(lines) + fold(f'All {n(len(rows))} claims, {n(summary["held"])} held', table)


def fold(words, table):
    """A long table, open in the page as written, so that a laptop, paper, a
    reader without a script and a search inside the page have all of it. On a
    narrow window site.js shuts it once, and its summary, which only a narrow
    window shows, opens it."""
    return f'<details class="cfold" open><summary>{esc(words)}</summary>{table}</details>'


# --------------------------------------------------------- the instrument --
GLYPH = {"held": "#", "failed": "x", "stale": "?", "declared": "~", "none": ""}
GLYPH_CLASS = {"held": "g-h", "failed": "g-x", "stale": "g-q", "declared": "g-d", "none": "g-n"}
RUNTIME_COLS = [("ext", "E"), ("idle", "I"), ("keyboard", "K"), ("print", "P"), ("motion", "M"), ("fit", "F"), ("chrome", "C"), ("descent", "D"), ("theme", "T"), ("figband", "B"), ("lens", "L"), ("admin", "A"), ("isles", "G"), ("errors", "R"), ("scenes", "S"), ("contrast", "N"), ("jump", "J"), ("hands", "W"), ("held", "Q"), ("lamp", "X"), ("gate", "O"), ("worked", "Y"), ("undersky", "U"), ("state", "V"), ("inked", "H"), ("woven", "Z"), ("papers", "p")]


def _sort_key(cid):
    m = re.match(r"(\d+)(.*)", cid)
    return (int(m.group(1)), m.group(2)) if m else (999, cid)


def matrix(ctx):
    """The page wall: for every page, the state of every check that looks at
    pages. Returns (columns, rows) where columns are (id, label, kind) and
    rows are (page, {col_id: state})."""
    R = ctx["records"]
    state = ctx["audit"]
    shell = ctx["shell_pages"]
    allp = ctx["all_pages"]
    aux = ctx.get("aux_pages") or []
    decl = set((declared().get("overflow")) or [])
    listed = set(allp) | set(aux)
    cols = [(cid, cid, "build") for cid in sorted(R, key=_sort_key) if any(p in listed for p in R[cid])]
    cols += [(k, lab, "runtime") for k, lab in RUNTIME_COLS]
    rows = []
    for page in list(allp) + [p for p in aux if p not in allp]:
        cells = {}
        for cid, _lab, kind in cols:
            if kind == "build":
                v = R[cid].get(page)
                # a check does not grade its own glyph: the cell for check 29 on
                # the controls page itself is blank, or the page could never settle
                if cid == "29" and page == "controls.html":
                    v = None
                cells[cid] = "none" if v is None else ("held" if v else "failed")
            else:
                applies = page in runtime_pages(cid, shell, allp, aux)
                if not applies:
                    cells[cid] = "none"
                elif page in state["fresh"] and state["fresh"][page].get(cid) is not None:
                    ok = page_ok(cid, state["fresh"][page])
                    if cid == "fit" and not ok and page in decl:
                        cells[cid] = "declared"
                    else:
                        cells[cid] = "held" if ok else "failed"
                else:
                    cells[cid] = "stale"
        rows.append((page, cells))
    return cols, rows


def ledger(ctx):
    """The falsification wall: one line per check or runtime key, one glyph
    per falsification on record."""
    neg = ctx["negatives"]
    R = ctx["records"]
    lines = []
    ids = sorted(set(R) | set(neg["build"]), key=_sort_key)
    for cid in ids:
        cases = neg["build"].get(cid, [])
        lines.append(("check " + cid, cid, [("stale" if not c.get("current") else ("held" if c.get("caught") else "failed"), c["what"]) for c in cases]))
    for key, lab in RUNTIME_COLS + [("offline", "O")]:
        cases = neg["runtime"].get(key, [])
        lines.append((key, lab, [("stale" if not c.get("current") else ("held" if c.get("caught") else "failed"), c["what"]) for c in cases]))
    return lines


def render_instrument(ctx, page_titles=None):
    cols, rows = matrix(ctx)
    lines = ledger(ctx)
    titles = page_titles or {}
    # column sums: covered and held, the denominators as glyph counts
    covered = {c[0]: sum(1 for _, cells in rows if cells[c[0]] != "none") for c in cols}
    held = {c[0]: sum(1 for _, cells in rows if cells[c[0]] in ("held", "declared")) for c in cols}
    stale = {c[0]: sum(1 for _, cells in rows if cells[c[0]] == "stale") for c in cols}
    failed = {c[0]: sum(1 for _, cells in rows if cells[c[0]] == "failed") for c in cols}
    head = "".join(f'<th scope="col" class="ic ic-{kind}"><span>{esc(lab)}</span></th>' for _cid, lab, kind in cols)
    body = []
    for page, cells in rows:
        kind = ("shell" if page in ctx["shell_pages"] or page == "isles.html" else "editor" if page in (ctx.get("aux_pages") or [])
                else "record" if page in (declared().get("records") or []) else "piece")
        tds = "".join(f'<td class="g {GLYPH_CLASS[cells[cid]]}">{GLYPH[cells[cid]]}</td>' for cid, _l, _k in cols)
        body.append(f'<tr class="ir ir-{kind}"><th scope="row" class="ip"><a href="{esc(page)}">{esc(page)}</a></th>{tds}</tr>')
    foot_cov = "".join(f'<td class="is">{covered[c[0]]}</td>' for c in cols)
    foot_held = "".join(f'<td class="is">{held[c[0]]}</td>' for c in cols)
    total_cells = sum(covered.values())
    total_held = sum(held.values()); total_stale = sum(stale.values()); total_failed = sum(failed.values())
    wall = ('<div class="tw inst-wrap"><table class="inst" id="page-wall">'
            f'<caption>One line per page, one column per check that looks at pages: {len(rows)} pages, {len(cols)} columns, '
            f'{n(total_cells)} glyphs, of which {n(total_held)} held, {total_failed} failed, {total_stale} not measured for this build. '
            'A blank is a check that does not look at that page.</caption>'
            f'<thead><tr><th scope="col" class="ip">page</th>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody>'
            f'<tfoot><tr class="isum"><th scope="row" class="ip">pages the check looked at</th>{foot_cov}</tr>'
            f'<tr class="isum"><th scope="row" class="ip">of them held</th>{foot_held}</tr></tfoot></table></div>')
    lb = []
    nc = sum(len(cs) for _, _, cs in lines); ncaught = sum(1 for _, _, cs in lines for st, _ in cs if st == "held")
    for name, lab, cases in lines:
        glyphs = "".join(f'<span class="g {GLYPH_CLASS[st]}" title="{esc(what)}">{GLYPH[st]}</span>' for st, what in cases) or '<span class="g g-n"></span>'
        whats = "; ".join(what for _, what in cases)
        count = f'{sum(1 for st, _ in cases if st == "held")} of {len(cases)}' if cases else "none on record"
        lb.append(f'<tr><th scope="row" class="ip">{esc(name)}</th><td class="ig">{glyphs}</td><td class="is">{esc(count)}</td><td class="iw">{esc(whats)}</td></tr>')
    ledg = ('<div class="tw inst-wrap"><table class="inst inst-ledger" id="falsifications">'
            f'<caption>One line per check, one glyph per falsification on record: {nc} falsifications, {ncaught} caught.</caption>'
            '<thead><tr><th scope="col" class="ip">check</th><th scope="col">when made false</th><th scope="col">caught</th><th scope="col">the falsification</th></tr></thead>'
            f'<tbody>{"".join(lb)}</tbody></table></div>')
    key = ('<p class="inst-key"><code>#</code> held on that page for this build &middot; <code>x</code> failed &middot; '
           '<code>?</code> not measured for this build &middot; <code>~</code> held by a declared exception &middot; '
           'blank: the check does not look at that page. Columns: the build\'s checks by number; E requests from another origin, '
           'I idle frames, K keyboard focus, P print media, M reduced motion, F fit at 320px, C the chrome exclusion, D the role links on the home page, T the theme selector, B the figures whole at desktop widths, L the lens and its beacons, A the editor, G the islands page, R script errors, S the home page\'s drawings, N contrast over the forest, J one jump under reduced motion, W the controls a reader works, Q the globe turned by hand, X the light a turn of it ends in, Y the drawings the scroll works, U the ground behind the pages, V a piece\'s controls answering, H the lines that take ink on the other main pages, Z the links between the pieces on Work, p the drawings opened into their papers, O the offline copy.</p>')
    wall = fold(f'The instrument: {n(len(rows))} pages by {n(len(cols))} checks', wall)
    ledg = fold(f'{n(nc)} falsifications, {n(ncaught)} caught', ledg)
    return key + wall + ledg, {"pages": len(rows), "columns": len(cols), "glyphs": total_cells, "held": total_held,
                              "failed": total_failed, "stale": total_stale, "falsifications": nc, "caught": ncaught}


def known_numbers(ctx):
    """Every numeral the register and the instrument print that the build
    computed: read from the computed strings (results, the when-false
    column, the summary, the instrument's counts and the record lines),
    never from the claim sentences, so a typed numeral in a claim is still
    caught by check 13."""
    rows, summary = build(dict(ctx, problems=[]))
    vals = set()
    def take(s):
        for m in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", str(s)):
            try:
                vals.add(round(float(m.replace(",", "")), 6))
            except ValueError:
                pass
    for r in rows:
        take(r["result"]); take(r.get("when") or ""); take(r.get("note") or "")
    take(json.dumps(summary))
    _html, counts = render_instrument(ctx)
    take(json.dumps(counts))
    neg = ctx["negatives"]
    take(json.dumps(neg.get("build_meta") or {})); take(json.dumps(neg.get("runtime_meta") or {}))
    for v in list(neg["build"].values()) + list(neg["runtime"].values()):
        take(len(v)); take(sum(1 for c in v if c.get("caught")))
    # and the totals the ledger sentence states, which are the sum over the
    # checks rather than any one check's count: "70 of 70 caught" printed a
    # number nothing here had computed until it did
    for side in ("build", "runtime"):
        cases = [c for v in neg[side].values() for c in v]
        take(len(cases)); take(sum(1 for c in cases if c.get("caught")))
    audit = ctx["audit"]["audit"] or {}
    take(json.dumps(audit.get("meta") or {}))
    take(json.dumps(_audit_age(audit)))
    cols, mrows = matrix(ctx)
    for c in cols:
        take(sum(1 for _, cells in mrows if cells[c[0]] != "none")); take(sum(1 for _, cells in mrows if cells[c[0]] in ("held", "declared")))
    return vals


# ------------------------------------------------------------------ CLI --

def _cli(argv):
    """--digests: every page the register covers with its input fingerprint,
    the generated pages named, and the worker's, as JSON for build/audit.js.
    --stale: how many of those records content/audit.json lacks or holds
    for other inputs, for the workflow's plan step.
    --record-run <1|0>: append this publish to the audit's run record."""
    content = json.load(open(os.path.join(ROOT, "content", "pieces.json"), encoding="utf-8"))
    metrics = json.load(open(os.path.join(ROOT, "content", "metrics.json"), encoding="utf-8"))
    listed = [p.get("url") or (p["slug"] + ".html") for p in content["pieces"]]
    slugs = {p["slug"] for p in content["pieces"]}
    transcripts = sorted(k + ".html" for k in metrics if k not in slugs and os.path.exists(os.path.join(ROOT, k + ".html")))
    pages = [f for f in SHELL + AUX + listed + transcripts if os.path.exists(os.path.join(ROOT, f))]
    # aux goes out with the shell so that build/measure.js and build/audit.js
    # take both lists from here rather than keeping their own
    dig = {"shell": SHELL, "aux": AUX,
           "pages": {f: page_input_digest(ROOT, f, f in SHELL) for f in pages},
           "sw": sw_input_digest(ROOT), "runtime_code": runtime_code_digest(ROOT)}
    if "--digests" in argv:
        print(json.dumps(dig, indent=1))
        return 0
    if "--stale" in argv:
        audit = load_audit()
        recs = audit.get("pages") or {}
        stale = [f for f, d in dig["pages"].items() if not recs.get(f) or recs[f].get("inputs") != d]
        off = audit.get("offline") or {}
        off_stale = (not off) or off.get("inputs") != dig["sw"]
        neg = load_negatives()
        rt = (neg.get("runtime") or {}).get("meta") or {}
        print(json.dumps({"pages": len(stale), "offline": off_stale, "total": len(dig["pages"]),
                          "falsify": rt.get("code") != dig["runtime_code"]}))
        return 0
    if "--record-run" in argv:
        flag = argv[argv.index("--record-run") + 1] if len(argv) > argv.index("--record-run") + 1 else "0"
        audit = load_audit()
        meta = audit.setdefault("meta", {})
        runs = meta.setdefault("runs", [])
        runs.append({"commit": git_short(), "date": datetime.date.today().isoformat(),
                     "audit": "ran" if flag == "1" else "kept"})
        meta["runs"] = runs[-40:]
        json.dump(audit, open(AUDIT_PATH, "w", encoding="utf-8"), indent=1)
        open(AUDIT_PATH, "a", encoding="utf-8").write("\n")
        print("recorded: audit %s, %d runs on record" % (runs[-1]["audit"], len(meta["runs"])))
        return 0
    print("usage: claims.py --digests | --stale | --record-run <1|0>")
    return 2


if __name__ == "__main__":
    import sys
    sys.exit(_cli(sys.argv[1:]))
