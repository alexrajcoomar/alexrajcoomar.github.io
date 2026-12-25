# -*- coding: utf-8 -*-
"""Cut the chrome faces: the Source Serif 4 and IBM Plex Mono subsets that
site.css sets the shell in, and record them in fonts/manifest.json.

The pieces carry their own subsets, each cut to the characters that piece
shows. The chrome is cut the same way, to what the shell can show: every
character in the files of a page that loads site.css (text, attribute values
and inline data, because the scripts print from all three), every character
in the strings of site.js, home.js, atlas.js and atlas-sample.js, every piece title,
and the instrument's own signs (degree, prime, arrows, the minus sign, the
multiplication sign). The italic covers what the shell sets in italic, which
is the emphasis inside a headline. Check 10c in build/build_site.py
reads shown() below and refuses a build that shows a character a chrome
subset lacks.

Only the cut needs fontTools and brotli; shown() needs neither, so the build
can import this module without them.

Run:  python3 build/chrome_fonts.py [source-dir]     (then build/build_site.py)
The source directory holds the google/fonts files at the commits the manifest
records; without one they are fetched into build/.font-src (ignored by git).
"""
import hashlib, html, io, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "fonts", "manifest.json")
VERIFICATION = {"googlec5e9495193e427b6.html"}
SCRIPTS = ("site.js", "home.js", "atlas.js", "atlas-sample.js")
# digits and the signs the instrument prints: degree, prime, middle dot,
# arrows, the minus sign, multiplication, and the accented e in "café"
SIGNS = "0123456789\u00b0\u2032\u00b7\u2190\u2191\u2192\u2193\u2212\u00d7\u00e9"
LINKS_SHELL = re.compile(r'<link[^>]+href="/?site\.css[?"]')
HEAD = re.compile(r'<(h[12])\b[^>]*>(.*?)</\1>', re.S)
DISPLAY_EM = re.compile(r'<(\w+)[^>]*\bclass="display\b[^"]*"[^>]*>(.*?)</\1>', re.S)

# (file, family dir, source file, shown set, CSS weight, italic, instancer limits)
FACES = (
    ("fonts/sourceserif4-chrome.woff2", "sourceserif4", "SourceSerif4[opsz,wght].ttf",
     "roman", "400 640", False, {"wght": (400, 640)}),
    ("fonts/sourceserif4-chrome-italic.woff2", "sourceserif4", "SourceSerif4-Italic[opsz,wght].ttf",
     "italic", "400", True, {"wght": 400}),
    ("fonts/ibmplexmono-chrome-400.woff2", "ibmplexmono", "IBMPlexMono-Regular.ttf",
     "roman", "400", False, None),
    ("fonts/ibmplexmono-chrome-500.woff2", "ibmplexmono", "IBMPlexMono-Medium.ttf",
     "roman", "500", False, None),
    ("fonts/ibmplexmono-chrome-600.woff2", "ibmplexmono", "IBMPlexMono-SemiBold.ttf",
     "roman", "600", False, None),
)
RENAME = {"sourceserif4": (("Source Serif 4", "Portfolio Text Serif"), ("SourceSerif4", "PortfolioTextSerif")),
          "ibmplexmono": (("IBM Plex Mono", "Portfolio Mono"), ("IBMPlexMono", "PortfolioMono"))}
FEATURES = ["kern", "liga", "calt", "locl", "mark", "mkmk", "ccmp", "tnum", "lnum", "pnum"]


def _unescape_js(s):
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)


def shell_pages(root=ROOT):
    out = []
    for f in sorted(os.listdir(root)):
        if not f.endswith(".html") or f in VERIFICATION:
            continue
        raw = open(os.path.join(root, f), encoding="utf-8", errors="ignore").read()
        if LINKS_SHELL.search(raw):
            out.append((f, raw))
    return out


def shown(root=ROOT):
    """{"roman": {codepoint: first file}, "italic": {codepoint: first file}}:
    what the shell can set upright and what it sets in italic."""
    roman, italic = {}, {}
    def take(into, text, where):
        for ch in text:
            cp = ord(ch)
            if cp > 32 and cp not in into:
                into[cp] = where
    for f, raw in shell_pages(root):
        body = re.sub(r"<style\b[^>]*>.*?</style>", " ", raw, flags=re.S | re.I)
        take(roman, _unescape_js(html.unescape(body)), f)
        for _tag, inner in DISPLAY_EM.findall(raw) + HEAD.findall(body):
            for em in re.findall(r"<em\b[^>]*>(.*?)</em>", inner, re.S):
                take(italic, html.unescape(re.sub(r"<[^>]+>", "", em)), f)
    for js in SCRIPTS:
        p = os.path.join(root, js)
        if os.path.exists(p):
            take(roman, _unescape_js(open(p, encoding="utf-8").read()), js)
    pj = os.path.join(root, "content", "pieces.json")
    if os.path.exists(pj):
        for piece in json.load(open(pj, encoding="utf-8")).get("pieces", []):
            take(roman, piece.get("t") or "", "content/pieces.json")
    take(roman, SIGNS, "build/chrome_fonts.py")
    return {"roman": roman, "italic": italic}


def _source(src_dir, family_dir, name, commit):
    p = os.path.join(src_dir, name)
    if not os.path.exists(p):
        os.makedirs(src_dir, exist_ok=True)
        url = ("https://raw.githubusercontent.com/google/fonts/%s/ofl/%s/%s"
               % (commit, family_dir, urllib.request.quote(name)))
        open(p, "wb").write(urllib.request.urlopen(url).read())
    return p


def _rename(font, family_dir):
    for rec in font["name"].names:
        if rec.nameID in (0, 7, 13, 14):
            continue
        s = rec.toUnicode()
        for a, b in RENAME[family_dir]:
            s = s.replace(a, b)
        rec.string = s


def cut(src_dir):
    from fontTools.ttLib import TTFont
    from fontTools import subset
    from fontTools.varLib import instancer
    man = json.load(open(MANIFEST, encoding="utf-8"))
    sets = shown()
    for fname, fam, src, kind, weight, italic, limits in FACES:
        lic = man["licences"][fam]
        path = _source(src_dir, fam, src, lic["source_commit"])
        raw = open(path, "rb").read()
        font = TTFont(path)
        cmap = set(font.getBestCmap())
        want = sorted(c for c in sets[kind] if c in cmap) + ([32] if 32 in cmap else [])
        if limits:
            buf = io.BytesIO()
            instancer.instantiateVariableFont(font, limits, updateFontNames=False).save(buf)
            buf.seek(0)
            font = TTFont(buf)
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = FEATURES
        opts.hinting = False
        opts.name_IDs = ["*"]
        opts.notdef_outline = True
        sub = subset.Subsetter(opts)
        sub.populate(unicodes=want)
        sub.subset(font)
        _rename(font, fam)
        out = os.path.join(ROOT, fname)
        font.flavor = "woff2"
        font.save(out)
        data = open(out, "rb").read()
        back = TTFont(out)
        man["files"][fname] = {
            "bytes": len(data),
            "codepoints": sorted(back.getBestCmap()),
            "family": lic["family"],
            "family_dir": fam,
            "glyphs": back["maxp"].numGlyphs,
            "internal_name": man["internal_names"][fam],
            "italic": italic,
            "licence": lic["file"],
            "piece": "chrome",
            "shown": kind,
            "sha256": hashlib.sha256(data).hexdigest(),
            "source": "ofl/%s/%s" % (fam, src),
            "source_bytes": len(raw),
            "source_commit": lic["source_commit"],
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "variable": "fvar" in back,
            "weight": weight,
        }
        print("%s: %d codepoints, %d glyphs, %d bytes" % (fname, len(man["files"][fname]["codepoints"]),
                                                         back["maxp"].numGlyphs, len(data)))
    man["files"] = dict(sorted(man["files"].items()))
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(man, fh, indent=1, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


if __name__ == "__main__":
    cut(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".font-src"))
