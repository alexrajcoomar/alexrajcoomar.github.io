# -*- coding: utf-8 -*-
"""Tests of controls: for every check, a recorded case where the claim is
deliberately made false and the check is shown to catch it.

A register that prints "held" beside every claim proves only that the
checks agree with themselves. A control that has never been observed to
fail is not evidence that it operates. So each check here has at least one
falsification: an edit to a copy of the tree that makes the claim false at
its source (a piece, the content, the fonts, the workflow, or the build's
own code), after which the whole build is run in that copy and must refuse,
naming the check. The result is recorded in content/negatives.json with a
digest of the code it was recorded against; the register prints a checked
claim as held only while a current, caught falsification stands behind
every check it cites, and prints "untested" otherwise.

The falsifications are edits to sources, never to the checks: a falsifier
that reached into a check would prove nothing. Each one is described in
one sentence beside its row, so a reader can judge whether it is the
failure that matters.

usage: python3 build/negatives.py            run the cases the record lacks
                                             or holds for other code
       python3 build/negatives.py --all      run every case again
       python3 build/negatives.py --only 3,15
       python3 build/negatives.py --stale    print whether the record is
                                             current for this code
       python3 build/negatives.py --list
Options: --jobs N (default 3), --keep (leave the last copy on disk).
"""
import concurrent.futures, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "content", "negatives.json")
BS = "build/build_site.py"
# the code a build-level falsification exercises: the checks, the modules
# they call, this file, and the workflow the deploy gate reads
BUILD_CODE = ["build/build_site.py", "build/claims.py", "build/atlas.py", "build/invariance.py",
              "build/ledger.py", "build/marks.py", "build/fingerprint.py", "build/negatives.py", "build/desk.py", "build/sign_case.py", "build/journal_case.py", "build/valuation_page.py",
              "build/journal_wings.py", "build/deposit_rings.py", "build/drawn.py",
              "build/crucible_figures.py", "build/t1_review.py", "build/t1_review.js", "build/t1_review.css",
              "build/case_page.py", "build/potter_ledger.py", "build/chip_ledger.py", "build/exception_case.py",
              "build/shelf_openings.py", "build/scenes.py", "build/home_scenes.py", "build/selected_plates.py", "build/heads.py", "build/isles.py", "build/isles.template.html", "build/titleprint.py", "build/weave.py", "site.js",
              "build/flagged_figures.py", "build/remember.py", "build/flowcharts.py", "build/opened.py", "build/emdash.py", "build/undersky/undersky.py",
              ".github/workflows/build.yml", "build/spelling.py"]
PIECE_SMALL = "positive-vs-normative.html"          # a short listed piece, not a record
PIECE_CONVERTED = "afm291-ch1-theory-and-analytics.html"   # a converted document with a body


class Falsifier(Exception):
    pass


def code_digest(files=BUILD_CODE):
    h = hashlib.sha1()
    for f in files:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            h.update(f.encode()); h.update(open(p, "rb").read())
    return h.hexdigest()[:12]


# ------------------------------------------------------------ editing --
def _edit(tree, rel, old, new, count=1):
    p = os.path.join(tree, rel)
    s = open(p, encoding="utf-8").read()
    if s.count(old) != count:
        raise Falsifier("anchor %r found %d time(s) in %s, expected %d" % (old[:50], s.count(old), rel, count))
    open(p, "w", encoding="utf-8").write(s.replace(old, new))


def _regex(tree, rel, pattern, repl, count=1, flags=0):
    p = os.path.join(tree, rel)
    s = open(p, encoding="utf-8").read()
    new, n = re.subn(pattern, repl, s, count=count, flags=flags)
    if n != count:
        raise Falsifier("pattern %r matched %d time(s) in %s" % (pattern[:50], n, rel))
    open(p, "w", encoding="utf-8").write(new)


def _json(tree, rel, fn):
    p = os.path.join(tree, rel)
    d = json.load(open(p, encoding="utf-8"))
    fn(d)
    json.dump(d, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def _run(tree, rel):
    """Run one of the copy's own page writers, so the page agrees with it."""
    subprocess.run([sys.executable, os.path.join(tree, rel)], cwd=tree, check=True, capture_output=True)


def _append_bytes(tree, rel, data):
    with open(os.path.join(tree, rel), "ab") as fh:
        fh.write(data)


def _before_body_end(tree, rel, html):
    _edit(tree, rel, "</body>", html + "\n</body>")


def _in_block(tree, rel, start, end, pattern, repl):
    """A regex replacement confined to the text between two anchors."""
    p = os.path.join(tree, rel)
    s = open(p, encoding="utf-8").read()
    i = s.index(start); j = s.index(end, i + len(start))
    block, n = re.subn(pattern, repl, s[i:j], count=1)
    if n != 1:
        raise Falsifier("pattern %r not found between %r and %r in %s" % (pattern, start, end, rel))
    open(p, "w", encoding="utf-8").write(s[:i] + block + s[j:])


def _set_case(slug, slot, value):
    """Move one slot of the case map, so the build meets a placement that
    resolves to nothing."""
    def fn(d):
        d["cases"][slug][slot] = value
    return fn


def _set_evidence(field, value):
    """Move the first role that names its evidence, so its route opens a
    piece, or a passage, that does not exist."""
    def fn(d):
        r = next(x for x in d["lenses"]["roles"] if x.get("evidence"))
        r["evidence"][field] = value
    return fn


def _set_piece(field, value, slug=None, index=None):
    def fn(d):
        ps = d["pieces"]
        p = next(x for x in ps if x["slug"] == slug) if slug else ps[index]
        p[field] = value
    return fn


def _set_evidence(field, value):
    """Move the first role that names its evidence, so its link opens a
    piece, or a passage, that is not there."""
    def fn(d):
        r = next(x for x in d["lenses"]["roles"] if x.get("evidence"))
        r["evidence"][field] = value
    return fn


def _bump(path, cents=1):
    """Move one recorded figure by a cent, as a valuation run would that
    nobody followed with build/desk.py."""
    def fn(d):
        *head, last = path
        for k in head:
            d = d[k]
        d[last] = round(d[last] + cents / 100.0, 2)
    return fn


def _remove(tree, rel):
    os.remove(os.path.join(tree, rel))


def _ifrs_drop_item(tree):
    """The IFRS 15 bank loses its last item, as a pass that cut one would,
    and nobody changes the standfirst that counts them."""
    rel = "ifrs15-judgment-trainer.html"
    p = os.path.join(tree, rel)
    s = open(p, encoding="utf-8").read()
    m = re.search(r'(<script id="bank" type="application/json">)(.*?)(</script>)', s, re.S)
    if not m:
        raise Falsifier("no item bank in %s" % rel)
    d = json.loads(m.group(2))
    d["items"].pop()
    d["meta"]["item_count"] = len(d["items"])
    body = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    open(p, "w", encoding="utf-8").write(s[:m.start(2)] + body + s[m.end(2):])


# -------------------------------------------------------------- cases --
def C(check, name, what, mutate, expect=""):
    return {"id": "%s-%s" % (check, name), "check": check, "what": what, "mutate": mutate, "expect": expect}


def _strip_figure_name(d):
    svg = d["fs-tv1"]["svg"]
    svg = re.sub(r'\s+aria-labelledby="[^"]*"', "", svg)
    svg = re.sub(r'\s+aria-label="[^"]*"', "", svg)
    svg = svg.replace("<title", "<desc").replace("</title>", "</desc>")
    d["fs-tv1"]["svg"] = svg


def _ledger_class_flip(d):
    slug, entry = next(iter(d["pieces"].items()))
    entry["class"] = "styling" if entry["class"] != "styling" else "copy"


def _font_sha_flip(d):
    fname, rec = next(iter(d["files"].items()))
    rec["sha256"] = "0" * 64


CASES = [
    C("60", "t1-visible-dollar-drift", "a visible dollar amount on the T1 page is changed without changing its record",
      lambda t: _in_block(t, "t1-review-diagnostic.html", "<main ", "</main>", r"<b>\$[0-9,]+</b>", "<b>$999,999</b>")),
    C("60", "t1-visible-number-drift", "a visible number on the T1 page is changed without changing its record",
      lambda t: _in_block(t, "t1-review-diagnostic.html", "<main ", "</main>", r"Line [0-9]+", "Line 99999")),
    C("61", "t1-unwanted-expected-flag", "a fictional return expects the empty flag slot to fire",
      lambda t: _json(t, "content/t1-review.json", lambda d: d["cases"][0]["expected"].append(10))),
    C("61", "t1-missing-expected-flag", "a fictional return omits a flag its inputs fire from its expected set",
      lambda t: _json(t, "content/t1-review.json", lambda d: d["cases"][0]["expected"].pop())),
    C("41", "lineage-missing-ancestor", "the tax-base lineage loses the filed right-of-use ancestor",
      lambda t: _json(t, "content/valuation-inputs.json", lambda d: d["leases_note"].pop("right_of_use_assets_net_book_value"))),
    C("41", "lineage-wrong-value", "a drawn lineage value disagrees with its recorded input or output",
      lambda t: _in_block(t, BS, "def valuation_lineage():", "def own_valuation_lineage(path):",
                         r'else format\(value, ","\)', 'else format(value + 1, ",")')),
    C("41", "lineage-unrecorded-edge", "the tree draws a relation the tax-base reconciliation never records",
      lambda t: _in_block(t, BS, "def valuation_lineage():", "def own_valuation_lineage(path):",
                         r'for source, target in edges:', 'for source, target in edges + (("owned", "rate"),):')),
    C("41", "lineage-unmeasured-fill", "the lineage draws its values in an unmeasured decorative rule token",
      lambda t: _edit(t, BS, '#fs-vroot .vr-value{font-size:15px;font-weight:650;letter-spacing:0;fill:var(--vr-value-ink)}',
                     '#fs-vroot .vr-value{font-size:15px;font-weight:650;letter-spacing:0;fill:var(--rule)}')),
    C("40", "dossier-invented-citation", "the piece register counts one more linked piece than its recorded links supply",
      lambda t: _edit(t, BS, 'Linked pieces: {linked_pieces(p["slug"])}',
                     'Linked pieces: {linked_pieces(p["slug"]) + 1}')),
    C("40", "dossier-unmeasured-text", "the active register sets metadata in the decorative rule token instead of measured ink",
      lambda t: _in_block(t, "site.css", "/* dossier-type:start */", "/* dossier-type:end */",
                         r"color:var\(--ink-2\)", "color:var(--rule)")),
    C("40", "dossier-stamps-itself", "a piece register stamps its own facts as verified",
      lambda t: _in_block(t, BS, "def piece_row(p):", "def dossier_chrome_css():",
                         r'Linked pieces: \{linked_pieces\(p\["slug"\]\)\}</span>',
                         'Linked pieces: {linked_pieces(p["slug"])}</span><span class="dossier-status">Metadata verified by build</span>')),
    C("40", "dossier-faded-ink", "the register fades its measured ink through an unmeasured opacity declaration",
      lambda t: _in_block(t, "site.css", "/* dossier-type:start */", "/* dossier-type:end */",
                         r"color:var\(--ink-2\)", "color:var(--ink-2);opacity:.25")),
    C("40", "dossier-uncopied-token", "a shared register reads an ink token the standalone header does not carry",
      lambda t: _in_block(t, "site.css", "/* dossier-type:start */", "/* dossier-type:end */",
                         r"color:var\(--ink-2\)", "color:var(--ink)")),
    C("40", "dossier-counted-as-prose", "a converted header loses the existing exclusion that keeps metadata out of measured words",
      lambda t: _edit(t, BS, '<p class="dossier" id="__rb-from" data-dossier=',
                     '<p class="dossier" id="__meta-dossier" data-dossier=')),
    C("1", "canonical-offsite", "the build writes every canonical address on another site",
      lambda t: _edit(t, BS, '<link rel="canonical" href="{SITE_URL}/', '<link rel="canonical" href="https://elsewhere.invalid/')),
    # a piece cannot carry this falsification: the build rewrites any stale
    # GitHub Pages host in a piece to this site's before the check runs, so
    # the check can only ever fail on a page the build writes from a template
    C("2", "other-host-named", "the footer of every generated page names another GitHub Pages host",
      lambda t: _edit(t, BS, "all of them running rather than described.", "all of them running rather than described, formerly at someone-else.github.io.")),
    C("3", "dead-link", "a piece links to a file that does not exist",
      lambda t: _before_body_end(t, PIECE_SMALL, '<p><a href="no-such-page.html">a page that is not there</a></p>')),
    C("4", "icon-missing", "the site manifest names an icon file that does not exist",
      lambda t: _edit(t, "site.webmanifest", '"src": "site-192.png"', '"src": "site-192-gone.png"')),
    C("5", "figure-scope-missing", "a lifted figure loses its colour scope in figures.css",
      lambda t: _json(t, "build/figures.json", lambda d: d["fs-tv1"].update({"css": "", "light": {}, "dark": {}}))),
    C("6", "second-h1", "a converted document gains a second top-level heading in its body",
      lambda t: _regex(t, PIECE_CONVERTED, r"(<h1\b[^>]*>.*?</h1>)", r"\1<h1>Another top-level heading</h1>", flags=re.S)),
    C("7", "head-ended-early", "the build puts a div inside head, which ends the head before the canonical",
      lambda t: _edit(t, BS, "<noscript><style>.hbtns", "<div></div><noscript><style>.hbtns")),
    C("8", "atlas-anchor-dead", "the placement points every mark at an anchor no document carries",
      lambda t: _edit(t, "build/atlas.py", '"u": s["url"] + ("#" + s["id"] if s["id"] else ""),',
                      '"u": s["url"] + ("#" + s["id"] + "-gone" if s["id"] else ""),')),
    C("9", "listed-file-missing", "content/pieces.json lists a file that does not exist",
      lambda t: _json(t, "content/pieces.json", _set_piece("url", "not-there.html", index=-1))),
    C("9", "lens-evidence-not-its-piece", "a role names as its evidence a piece it does not name and the site does not list",
      lambda t: _json(t, "content/pieces.json", _set_evidence("slug", "not-a-listed-piece")), expect="as its evidence"),
    C("9", "lens-evidence-anchor-missing", "a role opens its evidence at a passage the piece does not carry",
      lambda t: _json(t, "content/pieces.json", _set_evidence("anchor", "no-such-passage")), expect="does not carry"),
    C("10", "glyph-outside-subset", "the build prints a character Inter could render that the self-hosted subset lacks",
      lambda t: _edit(t, BS, "<span>&copy; {TODAY.year} {esc(NAME)}</span>", "<span>&copy; {TODAY.year} {esc(NAME)} Ω</span>")),
    C("11", "chrome-colour-unknown", "the chrome the build writes into pieces states a colour the stylesheet does not know",
      lambda t: _in_block(t, BS, 'RETURN_BAR = """', '"""\n', r"#[0-9a-fA-F]{6}\b", "#123456")),
    C("11a", "stray-mark", "the Atlas page carries a mark at a position the placement did not produce",
      lambda t: _edit(t, BS, '        word = "section" if len(items) == 1 else "sections"\n',
                      '        lis += \'\\n<li data-p="0.100,0.200,0.300" data-w="0"><a href="atlas.html">stray</a></li>\'\n'
                      '        word = "section" if len(items) == 1 else "sections"\n')),
    C("11a2", "weight-inflated", "one mark on the Atlas carries a word weight the apportionment did not give it",
      lambda t: _edit(t, BS, '% (p3(q["p"]), q.get("w", 0),', '% (p3(q["p"]), q.get("w", 0) + (1 if q is items[0] else 0),')),
    C("12", "corpus-line-off", "the corpus line's word total is one more than the three origins add to",
      lambda t: _edit(t, BS, 'TOTAL_WORDS = sum(p["words"] for p in P)\n', 'TOTAL_WORDS = sum(p["words"] for p in P) + 1\n')),
    C("13", "typed-numeral", "the build types a numeral into the footer that nothing computed",
      lambda t: _edit(t, BS, "<span>&copy; {TODAY.year} {esc(NAME)}</span>", "<span>&copy; {TODAY.year} {esc(NAME)}, 1,234 lines</span>")),
    C("14", "false-superlative", "a short essay's blurb calls it the largest essay on the site",
      lambda t: _json(t, "content/pieces.json", lambda d: _set_piece("blurb", next(x for x in d["pieces"] if x["slug"] == "heartbeat-budget")["blurb"] + " This is the largest essay on the site.", slug="heartbeat-budget")(d))),
    C("15", "result-sentence-added", "a piece gains a result sentence with a numeral that its record does not hold",
      lambda t: _before_body_end(t, PIECE_SMALL, "<p>The result is therefore 12,345, not 12,344.</p>")),
    C("16", "ledger-class-stale", "the ledger's class for a piece is not what the files show",
      lambda t: _json(t, "content/ledger.json", _ledger_class_flip)),
    C("17", "built-from-empty", "a listed piece has no built_from line",
      lambda t: _json(t, "content/pieces.json", _set_piece("built_from", "", index=0))),
    C("18", "font-digest-wrong", "a self-hosted font file no longer matches the digest its manifest records",
      lambda t: _json(t, "fonts/manifest.json", _font_sha_flip)),
    C("19", "heading-skips", "the footer's headings skip from h2 to h4",
      lambda t: _edit(t, BS, "<h2>Sections</h2>", "<h4>Sections</h4>", count=2)),
    C("20", "skip-link-gone", "the generated pages open without a skip link",
      lambda t: _edit(t, BS, '<a class="skip" href="#main">Skip to content</a>\n', "")),
    C("21", "figure-unnamed", "a lifted figure on the home and research pages loses its accessible name",
      lambda t: _json(t, "build/figures.json", _strip_figure_name)),
    C("22", "script-from-elsewhere", "every generated page loads a script from another origin",
      lambda t: _edit(t, BS, "</footer>\n", '<script src="https://cdn.elsewhere.invalid/x.js"></script>\n</footer>\n')),
    C("23", "dash-on-generated-page", "the footer of every generated page carries an em dash",
      lambda t: _edit(t, BS, "all of them running rather than described.", "all of them running \u2014 rather than described.")),
    C("23", "dash-in-piece-prose", "a listed piece that is not a declared record carries an em dash in its prose",
      lambda t: _before_body_end(t, PIECE_SMALL, "<p>A dash — in the prose.</p>")),
    C("23", "dash-entity-in-piece", "a listed piece carries an em dash entity in its prose",
      lambda t: _before_body_end(t, PIECE_SMALL, "<p>A dash &mdash; in the prose.</p>")),
    C("23", "dash-in-a-drawing", "a label inside an inline drawing carries an em dash",
      lambda t: _before_body_end(t, PIECE_SMALL, '<svg viewBox="0 0 200 20" role="img" aria-label="A label"><text x="0" y="14">A label \u2014 with a dash</text></svg>'),
      expect="in its prose"),
    C("23", "dash-in-a-label", "a label that only a screen reader speaks carries an em dash",
      lambda t: _before_body_end(t, PIECE_SMALL, '<div role="img" aria-label="A label \u2014 with a dash"></div>'),
      expect="label(s) or tip(s)"),
    C("23", "dash-in-script-text", "an inline script appends text containing an em dash",
      lambda t: _before_body_end(t, PIECE_SMALL, '<script>document.body.append("a — b")</script>')),
    C("24", "idempotence-step-gone", "the workflow no longer fails the run when a further build rewrites something",
      lambda t: _edit(t, ".github/workflows/build.yml", '          grep -q "rewrote: nothing" /tmp/build-again.log\n', "")),
    C("24", "deploy-ungated", "the deploy job no longer waits for the build job",
      lambda t: _edit(t, ".github/workflows/build.yml", "    needs: build\n", "")),
    C("25", "american-spelling", "the page for a missing address spells colour the American way",
      lambda t: _edit(t, BS, "Nothing is filed at this address.", "Nothing of any color is filed at this address.")),
    C("25", "british-spelling-in-a-piece", "one of the pieces spells program the British way",
      lambda t: _edit(t, "not-significant.html", "Brand, loyalty programs, switching costs", "Brand, loyalty programmes, switching costs")),
    C("26", "number-without-record", "the footer carries a counted number whose value no record holds",
      lambda t: _edit(t, BS, "<b>{md(len(P), \"pieces\")}</b> pieces", "<b>{md(len(P) + 7, \"pieces\")}</b> pieces")),
    C("27", "channel-unnamed", "the home sphere declares a channel the Atlas key does not name",
      lambda t: _edit(t, "site.js", 'var CHANNELS = ["ind", "cou", "per", "too", "shr", "vis", "lnk", "dsc", "zon", "aut", "lns", "bcn", "cnt"];', 'var CHANNELS = ["ind", "cou", "per", "too", "shr", "vis", "lnk", "dsc", "zon", "aut", "lns", "bcn", "cnt", "halo"];')),
    C("28", "placed-by-lattice", "documents are spread over the sphere by the old even lattice instead of settled by their sections",
      lambda t: _edit(t, "build/atlas.py", '    cents = {p["slug"]: centroid_of(rule[p["slug"]]) for p in order}\n',
                      '    cents = dict(zip([p["slug"] for p in order], _fib_sphere(len(order))))\n')),
    C("28", "marks-off-the-spiral", "a document's sections leave the spiral: every ring is drawn twice as far out",
      lambda t: _edit(t, "build/atlas.py", '    rho = math.acos(max(-1.0, min(1.0, 1.0 - (1.0 - math.cos(radius)) * frac)))\n',
                      '    rho = 2.0 * math.acos(max(-1.0, min(1.0, 1.0 - (1.0 - math.cos(radius)) * frac)))\n')),
    C("28", "discs-left-overlapping", "the discs are never settled apart, so documents overlap where their starting heights put them",
      lambda t: _edit(t, "build/atlas.py", "SETTLE_STEPS = 800\n", "SETTLE_STEPS = 0\n")),
    C("28", "discs-drawn-too-large", "every disc is drawn at the whole of its share rather than two thirds of it",
      lambda t: _edit(t, "build/atlas.py", "DISC_AREA = 2.0 / 3.0\n", "DISC_AREA = 1.0\n")),
    # one page's record is made stale first, so the case bites whatever the
    # last audit left: run against a record that was current on every page,
    # the glyph change alone had nothing to draw wrongly and was missed
    C("29", "stale-drawn-as-held", "the instrument draws a page whose record is stale as held",
      lambda t: (_json(t, "content/audit.json", lambda d: d["pages"]["404.html"].update({"inputs": "000000stale0"})),
                 _edit(t, "build/claims.py", 'GLYPH = {"held": "#", "failed": "x", "stale": "?", "declared": "~", "none": ""}',
                       'GLYPH = {"held": "#", "failed": "x", "stale": "#", "declared": "~", "none": ""}'))),
    C("29", "cited-check-not-called", "the build stops calling the resume check, and a claim still rests on it",
      lambda t: _edit(t, BS, '    look("54", "resume.html")\n    pdf_error = check_resume_pdf()\n', "    pdf_error = ''\n"),
      expect="cites check 54"),
    C("29", "measure-without-its-rule", "the register loses its rule for the globe turned by hand, so every fault planted for it is printed as not caught",
      lambda t: _edit(t, "build/claims.py", '    if key == "held":\n        # the globe turned by hand', '    if key == "held by hand":\n        # the globe turned by hand'),
      expect="browser measure held has no rule"),
    C("30", "colour-unnamed", "a lifted figure's colour loses its declared meaning",
      lambda t: _json(t, "build/figures.json", lambda d: d["fs-wlc"]["meanings"].pop("--outside"))),
    C("31", "numbers-not-restated", "the lifted figures no longer restate the numbers they draw",
      lambda t: _edit(t, BS, "          {figure_restated(fid, href)}\n", "")),
    C("32", "author-unplaced", "the author is left off the sphere: no entry, no zone, no anchor",
      lambda t: _edit(t, "build/atlas.py", "    if AUTHOR:\n", "    if AUTHOR and False:\n")),
    C("32", "author-card-inflated", "the author's card claims seven words more than the featured pieces hold",
      lambda t: _edit(t, BS, "{f['words']:,} words, {f['figures']} figures", "{f['words'] + 7:,} words, {f['figures']} figures")),
    # the editor: hand-maintained, never the build's to write, held whole
    C("33", "asset-missing", "the editor links a stylesheet that does not exist",
      lambda t: _edit(t, "admin.html", 'href="site.css"', 'href="site-editor.css"')),
    C("33", "editor-overwritten", "the build writes the editor as if it were a generated page",
      lambda t: _edit(t, BS, '             "404.html": page_404(),\n', '             "404.html": page_404(), "admin.html": page_404(),\n')),
    C("33", "token-undefined", "the editor reads a custom property no stylesheet it loads defines",
      lambda t: _regex(t, "admin.html", r"var\(--edge\)", "var(--edge-2)")),
    C("33", "id-missing", "the editor's script asks for an element its markup no longer carries",
      lambda t: _edit(t, "admin.html", 'id="save-setup"', 'id="save-setup-2"')),
    C("33", "script-broken", "a syntax error in the editor's script",
      lambda t: _edit(t, "admin.html", '"use strict";\n', '"use strict";\nthis is not javascript;\n')),
    C("33", "worker-stores-the-editor", "the worker the build writes stores the editor like any other page",
      lambda t: _edit(t, BS, 'const NEVER_STORED = ["admin.html"];', 'const NEVER_STORED = [];')),
    C("33", "truncated", "the editor's file ends before its markup does",
      lambda t: _edit(t, "admin.html", "</script>\n</body>\n</html>\n", "</script>\n")),
    # the marks: geometry the files do not carry, a stroke too thin to hold an
    # edge at the size it is drawn, and a source file that is not there
    C("34", "mark-element-invented", "the pages draw a line the mark's file does not carry",
      lambda t: _edit(t, "build/marks.py", '    return "".join(parts)\n\nMONO_PRIMARY',
                      '    return "".join(parts) + \'<path d="M2 2 L62 62" stroke-width="1"/>\'\n\nMONO_PRIMARY')),
    C("34", "mark-stroke-unscaled", "the tab icon is drawn at the authored stroke, which cannot hold an edge at that size",
      lambda t: _edit(t, "build/marks.py", '"keep": ("A#1", "A#2", "R leg#1"), "scale": 3.3, "px": 16',
                      '"keep": ("A#1", "A#2", "R leg#1"), "scale": 1.0, "px": 16')),
    C("34", "mark-source-missing", "a mark's source file is gone, so what the pages draw answers to nothing",
      lambda t: os.remove(os.path.join(t, "content", "marks", "02_forensic_audit_delta.svg"))),
    C("34", "inspection-unscaled", "the header's construction layer is drawn at the letters' factor, which cannot hold an edge at 24px",
      lambda t: _edit(t, "build/marks.py", '"inspect": {"keep": MONO_CONSTRUCTION, "scale": 3.6}',
                      '"inspect": {"keep": MONO_CONSTRUCTION, "scale": 2.2}')),

    C("35", "glyph-element-invented", "a glyph is drawn with a line its file does not carry",
      lambda t: _edit(t, "build/marks.py", '    return "".join(parts)\n\n\ndef glyph_svg',
                      '    return "".join(parts) + \'<path d="M1 1 L23 23"/>\'\n\n\ndef glyph_svg')),
    C("35", "glyph-drawn-too-small", "a glyph is drawn at a size its authored stroke cannot hold",
      lambda t: _edit(t, "build/marks.py", 'GLYPH_SIZES = {"head": 20, "band": 24}',
                      'GLYPH_SIZES = {"head": 18, "band": 24}')),
    C("35", "glyph-source-missing", "a glyph's source file is gone, so the column head answers to nothing",
      lambda t: os.remove(os.path.join(t, "content", "marks", "glyphs", "04_tested.svg"))),
    C("35", "seal-keeps-the-ring-it-cannot-hold", "the seal draws the ring whose stroke is under a device pixel at every size",
      lambda t: _edit(t, "build/marks.py", "SEAL_DROP = 0.5", "SEAL_DROP = 0.0")),
    C("35", "figure-of-another-document", "every statement row draws the first piece's figure instead of its own",
      lambda t: _edit(t, "build/build_site.py",
                      'return fingerprint.svg(p["words"], p["figures"], p["tables"], link_degree(p["slug"]))',
                      'return fingerprint.svg(P[0]["words"], P[0]["figures"], P[0]["tables"], link_degree(P[0]["slug"]))')),
    C("35", "figure-resized-by-the-stylesheet", "the stylesheet draws the figure at a size its stroke rule was not computed for",
      lambda t: _edit(t, "site.css", ".fp{flex:none;display:block;", ".fp{width:40px;flex:none;display:block;")),
    C("35", "figure-resized-through-its-frame", "a descendant rule resizes the figure without naming its class",
      lambda t: _edit(t, "site.css", ".priority-fingerprint > svg{\n  flex:none;\n}",
                      ".priority-fingerprint > svg{\n  flex:none;\n  width:3rem;\n  height:3rem;\n}")),

    C("36", "ink-under-the-floor", "the faintest ink in Obsidian is set to a value that measures under 4.5:1 on the paper it stands on",
      lambda t: _edit(t, "site.css", "--ink-3:       #8f929a;", "--ink-3:       #7a7a74;", 2)),
    C("36", "light-painted-behind-text", "a radial light is declared behind the page's type, where no check composites it",
      lambda t: _edit(t, "site.css", ".home{position:relative}",
                      ".home{position:relative;--lamp-warm:radial-gradient(#fff,transparent);background:var(--lamp-warm)}"),
      expect="paints a light behind text"),
    C("36", "light-declared-under-an-escape", "the light's name is written with a CSS escape, so a plain search does not see it",
      lambda t: _edit(t, "site.css", ".home{position:relative}",
                      ".home{position:relative;--l\\61mp-warm:radial-gradient(#fff,transparent)}"),
      expect="paints a light behind text"),

    C("36", "dark-palettes-disagree", "the dark ground the browser asks for and the dark ground the button sets stop agreeing",
      lambda t: _edit(t, "site.css", "    --panel-2:     #1c1d22;", "    --panel-2:     #2a2b33;")),

    C("37", "header-without-scope", "a generated table header no longer says which cells it heads",
      lambda t: _edit(t, BS, '<thead><tr><th scope="col">Piece</th><th scope="col">Kind</th>',
                      '<thead><tr><th>Piece</th><th scope="col">Kind</th>')),

    C("38", "anchor-that-is-not-there", "a case slot points at a heading the piece does not carry",
      lambda t: _json(t, "content/cases.json",
                      _set_case("disappearing-exception", "finding", {"sec": "the-finding-nobody-wrote"}))),
    C("38", "heading-quoted-loosely", "the page prints a heading the piece's own record does not hold",
      lambda t: _edit(t, "build/build_site.py",
                      'r.update(kind="sec", id=s["sec"], text=heads[s["sec"]],',
                      'r.update(kind="sec", id=s["sec"], text=heads[s["sec"]].replace("The", "A"),')),
    C("38", "document-that-is-not-linked", "a slot names a document the corpus records no link to",
      lambda t: _json(t, "content/cases.json",
                      _set_case("crucible-cockpit", "finding", {"doc": ["not-significant"]}))),
    C("38", "case-for-a-piece-nothing-features", "a case is written for a piece the site does not feature",
      lambda t: _json(t, "content/cases.json",
                      lambda d: d["cases"].update({"not-significant": {"artifact": {"rec": "piece"}}}))),
    C("38", "coverage-counted-generously", "the page counts a slot as carried that the files leave empty",
      lambda t: _edit(t, "build/build_site.py",
                      'out[r["kind"] or "gap"] += 1',
                      'out[r["kind"] or "rec"] += 1')),
    C("38", "review-leads-with-an-unfeatured-piece", "the review map leads with a piece the site does not feature",
      lambda t: _json(t, "content/review.json",
                      lambda d: d["primary"][0].update({"slug": "not-significant"}))),
    C("38", "review-places-a-piece-twice", "one piece both leads the review and supports it",
      lambda t: _json(t, "content/review.json",
                      lambda d: d["supporting"][0].update({"slug": d["primary"][0]["slug"]}))),
    C("38", "review-card-prints-another-piece-s-line", "a card prints the first piece's finding instead of its own",
      lambda t: _in_block(t, BS, "def piece_card(i, d, p, side, first=1):", "def handoff():",
                          r'\{esc\(d\["callout"\]\)\}', '{esc(REVIEW["primary"][0]["callout"])}'),
      expect="does not print the finding"),
    C("38", "list-says-another-line", "the list at the head of the page falls back to the piece's subtitle, not the plain line written for it",
      lambda t: _edit(t, BS, 'esc(d.get("plain") or p["s"])', 'esc(p["s"])'),
      expect="the title and the plain line"),
    C("38", "review-routes-to-a-section-that-is-not-there", "a review card opens at a heading the piece does not carry",
      lambda t: _json(t, "content/review.json",
                      lambda d: d["primary"][0].update({"route": "the-section-nobody-wrote"}))),
    C("38", "review-route-dropped-from-the-page", "the page sends a routed card to the front of the document instead",
      lambda t: _edit(t, "build/build_site.py",
                      '        route = "%s#%s" % (p["url"], d["route"])',
                      '        route = p["url"]')),
    C("38", "resume-proof-figure-its-own-entry-does-not-carry", "the resume prints a figure the entry's own lines never state",
      lambda t: _json(t, "content/resume.json",
                      lambda d: d["experience"][0]["proof"].update({"value": "900+"}))),
    C("13", "lens-proof-value", "a project proof changes to an amount absent from its own resume entry",
      lambda t: _json(t, "content/resume.json",
                      lambda d: d["projects"][0]["proof"].update({"value": "$576M"})),
      expect="fpa.practice[0]"),
    C("13", "lens-proof-team", "the callout drops the project team credit",
      lambda t: _edit(t, BS, '(pr["employer"], pr.get("note"))', '(pr["employer"], "")'),
      expect="fpa.practice[0]"),
    C("13", "lens-kicker-number", "a lens kicker states a number neither the resume nor its pieces state",
      lambda t: _json(t, "content/pieces.json",
                      lambda d: d["lenses"]["roles"][0].update({"kicker": "Read 7,777 files"})),
      expect="tax.kicker"),
    C("13", "demo-figure-held-by-a-coincidence",
      "a demo's figure goes stale to a value the piece states only for something else",
      lambda t: _edit(t, "content/pieces.json", "it lands 5.9 per cent short", "it lands 5.5 per cent short"),
      expect="canadian-dcf-cca.demo quotes 5.5"),
    C("13", "callout-quotes-a-number-the-piece-does-not-state",
      "a review callout states a count the piece it describes never states",
      lambda t: _json(t, "content/review.json",
                      lambda d: d["primary"][0].update(
                          {"callout": "Contains a 150-node interactive cascade laboratory"}))),

    C("32", "now-block-countdown", "the facts on About add a frozen countdown to the co-op term",
      lambda t: _edit(t, BS, '<dt>Seeking</dt><dd>{esc(COOP_TERM)}</dd>',
                      '<dt>Seeking</dt><dd>{esc(COOP_TERM)}, 7 days from this build</dd>')),

    C("39", "capability-evidenced-by-nothing", "a capability the page claims is left with no work behind it",
      lambda t: _json(t, "content/capabilities.json",
                      lambda d: d["capabilities"]["canadian"].update({"pieces": []}))),
    C("39", "capability-names-an-unlisted-piece", "a capability names a piece the site does not list",
      lambda t: _json(t, "content/capabilities.json",
                      lambda d: d["capabilities"]["reporting"]["pieces"].append("a-piece-nobody-wrote"))),
    C("39", "capability-total-that-is-not-the-sum", "the words printed beside a claim are not the words of its pieces",
      lambda t: _edit(t, "build/build_site.py",
                      '"words": sum(q["words"] for q in items),',
                      '"words": sum(q["words"] for q in items) + 1000,')),

    C("43", "return-bar-without-resume", "the standalone return bar loses its resume link",
      lambda t: _edit(t, BS, '<a class="__rb-cv" href="resume.html">Resume</a>', '')),

    C("44", "hire-brief-loses-a-lens", "the selected-work page writes no hire brief for the last lens",
      lambda t: _edit(t, BS, "    for r in LENSES:\n        ps = lens_pieces(r)\n        briefs.append(",
                      "    for r in LENSES[:-1]:\n        ps = lens_pieces(r)\n        briefs.append(")),
    C("44", "hire-brief-loses-the-taxwide-line", "the briefs on the selected-work page no longer carry the Taxwide line",
      lambda t: _edit(t, BS, """            + f'    <p class="hb-co">{esc(CO_LINE)}</p>\\n'\n""", ""), expect="word for word"),
    C("44", "hire-brief-role-shown-without-script", "every role's brief is shown with scripts off, not Everything alone",
      lambda t: _edit(t, BS, 'hidden = "" if rid == "all" else " hidden"', 'hidden = ""')),
    C("44", "hire-brief-repeats-the-proof", "the brief restates the resume's proof figure between the list and the work",
      lambda t: _edit(t, BS, "    briefs = [(\"all\", None, None)]", "    avail += proof_callout()\n    briefs = [(\"all\", None, None)]"),
      expect="repeats"),
    C("44", "hire-brief-opens-on-another-piece", "a role's brief sends the reader to the second piece of its lens",
      lambda t: _edit(t, BS, "briefs.append((r[\"id\"], ps[0] if ps else None, r))", "briefs.append((r[\"id\"], ps[1] if ps else None, r))"),
      expect="names"),
    C("44", "hire-brief-writes-to-another-address", "the brief's Email Alex button writes to an address the resume page does not show",
      lambda t: _edit(t, BS, "% (esc(EMAIL), esc(HIRE_ACTS[1])))", "% (esc(EMAIL.replace('@', ' at ')), esc(HIRE_ACTS[1])))")),
    C("44", "matrix-key-names-the-wrong-column", "the key under the matrix gives each column number the title of another piece",
      lambda t: _edit(t, BS, "f'<li><span class=\"num tnum\">{i:02d}</span> {esc(t)}</li>' for i, t in names)",
                      "f'<li><span class=\"num tnum\">{i:02d}</span> {esc(t)}</li>' for (i, _x), (_y, t) in zip(names, names[::-1]))")),
    C("44", "review-order-names-an-unplaced-piece", "a lens orders the review cards by a piece the review map does not place",
      lambda t: _json(t, "content/pieces.json",
                      lambda d: d["lenses"]["roles"][0].update({"review_order": ["a-piece-the-map-does-not-place"]}))),

    C("54", "resume-countdown", "the resume prints a countdown that is frozen at the day it was built",
      lambda t: _edit(t, BS, "Available for co-op, {esc(COOP_TERM)}.</p>",
                      "Available for co-op, {esc(COOP_TERM)}, 7 days from this build.</p>"), expect="countdown"),
    C("54", "resume-pdf-missing", "the downloadable resume file is missing",
      lambda t: os.remove(os.path.join(t, "Alex-Rajcoomar-Resume.pdf"))),
    C("54", "resume-pdf-stale", "a skill changes after the PDF was printed",
      lambda t: _json(t, "content/resume.json", lambda d: d["skills"][0]["items"].append("Example"))),
    C("54", "resume-page-loses-dates", "the web resume drops the employment dates printed in the PDF",
      lambda t: _edit(t, BS, 'ed, ex, pj, sk, sv = resume_entries()',
                      'ed, ex, pj, sk, sv = resume_entries()\n    ex = ex.replace(_res_dates(RESUME_D["experience"][0]), "")')),
    C("45", "site-moved-without-redraw", "the site's address moves to another host and no link-preview card is redrawn",
      lambda t: _json(t, "content/pieces.json", lambda d: d["site"].update({"url": "https://moved.example"}))),
    C("45", "face-replaced-without-redraw", "the self-hosted face is replaced by other bytes and no link-preview card is redrawn",
      lambda t: _append_bytes(t, "InterVariable-sub.woff2", b"\0")),
    C("45", "headline-face-replaced-without-redraw", "the headline's italic is replaced by other bytes and the site card is not redrawn",
      lambda t: _append_bytes(t, "fonts/sourceserif4-chrome-italic.woff2", b"\0"), expect="og-card.png"),
    C("45", "drawing-moved-without-redraw", "a week is drawn too long on the journal's page and its link-preview card is not redrawn",
      lambda t: _regex(t, "would-you-pass.html", r'(class="wv" d="M\d+ \d+l-?\d+)', lambda m: m.group(1) + "0"), expect="shows a drawing"),
    C("46", "desk-typed-figure", "a figure on the desk is retyped by hand and no longer matches a fresh render of the record",
      lambda t: _edit(t, "dollarama-desk.html", "<b>$44.75</b>", "<b>$44.80</b>"), expect="fresh render"),
    C("46", "desk-engine-drift", "the script on the desk adds a cent to the growth share's order-independent share",
      lambda t: _edit(t, "dollarama-desk.html", "share_x2:share2+share3,", "share_x2:share2+share3+1,"),
      expect="engine disagrees"),
    C("46", "desk-stale-record", "the valuation records a different cell and the desk is not rewritten from it",
      lambda t: _json(t, "content/valuation-output.json", _bump(["lattice", "rows", 37, "high_book"])),
      expect="embedded model"),
    C("46", "desk-left-behind", "the desk's script is changed where it is written, and the page a reader gets still carries the old one",
      lambda t: _edit(t, "build/desk.py", "out.classList.remove('now'); },350);", "out.classList.remove('now'); },250);"),
      expect="is not what build/desk.py writes"),
    C("46", "desk-bridge-unrecorded", "the bridge the valuation recorded moves a cent, and the desk's bridge from the lattice does not",
      lambda t: _json(t, "content/valuation-output.json", _bump(["bridge", "growth_share_average"])),
      expect="build/valuation.py recorded"),
    C("46", "desk-sibling-disagrees", "the valuation page prints another split of the gap than the desk",
      lambda t: _edit(t, "canadian-dcf-cca.html", "47.86", "47.87", count=8), expect="one of the two pages"),
    C("46", "desk-workbook-gone", "the workbook the desk sends a reader to is not in the tree",
      lambda t: _remove(t, "dollarama-model.xlsx"), expect="not a workbook"),
    C("47", "sign-case-row-moved", "a slip's amount is changed in the content and the page is not rewritten",
      lambda t: _json(t, "content/sign-case.json",
                      lambda d: d["envelope"][0].update({"cents": d["envelope"][0]["cents"] + 100}) or
                                d["keyed"][0].update({"cents": d["keyed"][0]["cents"] + 100}))),
    C("47", "sign-case-figure-typed", "a total on the case page is typed over the one the rows compute",
      lambda t: _regex(t, "would-you-sign.html", r"<strong>\$2,450\.00</strong>", "<strong>$2,540.00</strong>")),
    C("47", "sign-case-all-outcomes-shown", "the case page shows an outcome before the reader marks instead of keeping it in a template",
      lambda t: _edit(t, "would-you-sign.html", '<template id="out-withhold">', '<div id="out-withhold">')),
    C("47", "sign-case-line-uncited", "a line the case page names loses the source that says which slip box goes on it",
      lambda t: _json(t, "content/sign-case.json", lambda d: d["lines"]["13000"].update({"src": "no-such-source"}))),
    C("47", "sign-case-slip-on-wrong-line", "a slip is keyed to a line the case reads from another form's box",
      lambda t: _json(t, "content/sign-case.json", lambda d: d["keyed"][-1].update({"line": "13000"}))),
    C("47", "lens-evidence-unlisted", "a role's evidence names a piece the site does not list",
      lambda t: _json(t, "content/pieces.json", _set_evidence("slug", "not-a-listed-piece"))),
    C("47", "lens-evidence-anchor", "a role's evidence points at an anchor its piece does not carry",
      lambda t: _json(t, "content/pieces.json", _set_evidence("anchor", "no-such-passage"))),
]


def _redraw(tree, old, new, regex=False):
    # Rebuild the region so check 47 agrees with the broken renderer.
    edit = _regex if regex else _edit
    edit(tree, "build/sign_case.py", old, new)
    subprocess.run([sys.executable, os.path.join(tree, "build", "sign_case.py")],
                   cwd=tree, check=True, capture_output=True)


CASES += [
    C("58", "tieout-slip-scale", "one envelope bar is drawn at half the shared scale",
      lambda t: _redraw(t, "{r['cents'] * scale:.2f}",
                      "{r['cents'] * scale * (0.5 if kind == 'env' and i == 0 else 1):.2f}"), expect="bar geometry"),
    C("58", "tieout-missing-connector", "one of the duplicated slip's connectors is omitted",
      lambda t: _redraw(t, 'if _slipname(e) == _slipname(k):',
                        'if _slipname(e) == _slipname(k) and k not in f["key"][:j]:'), expect="connectors"),
    C("58", "tieout-extra-connector", "the unkeyed slip is given a connector to a return row",
      lambda t: _redraw(t, 'if _slipname(e) == _slipname(k):',
                        'if _slipname(e) == _slipname(k) or (_slipname(e) == _slipname(s) and j == 0):'),
      expect="connectors"),
    C("58", "tieout-typed-amount", "a slip label is replaced with an amount the facts do not produce",
      lambda t: _redraw(t, "{money(r['cents'])}</text>", "$999.00</text>"), expect="SVG numbers"),
    C("58", "tieout-total-difference", "the total income line is drawn with a nonzero difference",
      lambda t: _redraw(t, "abs(x['diff']) * scale",
                      "(abs(x['diff']) if i < len(line_data) - 1 else f['gap']) * scale"), expect="line difference"),
    C("58", "tieout-before-mark", "the figure is placed outside the tests template before a mark",
      lambda t: _redraw(t, '<template id="tests">{_figure(f)}',
                      '{_figure(f)}<template id="tests">'), expect="figure placement"),
    C("58", "tieout-desc-dropped", "the figure loses its accessible description",
      lambda t: _redraw(t, r'    <desc id="tie-desc">.*?</desc>\n', '', regex=True), expect="accessible name"),
    C("48", "site-card-drawn-before-the-headline-moved", "the headline moves and the site card still shows the one it was drawn with",
      lambda t: _json(t, "content/pieces.json", lambda d: d["site"].update({"headline": "I make arguments you can <em>check</em>."})),
      expect="og-card.png"),
    C("48", "site-card-name-not-the-site-s", "the name the site prints changes and the site card still shows the name it was drawn with",
      lambda t: _json(t, "content/pieces.json", lambda d: d["site"].update({"short": "A. Rajcoomar"})),
      expect="og-card.png"),
    C("48", "site-card-term-moved", "the co-op term moves and the site card still shows the one it was drawn with",
      lambda t: _json(t, "content/pieces.json", lambda d: d["site"].update({"coop_term": "May to August 2027"})),
      expect="og-card.png"),
    C("48", "about-preview-drops-the-availability", "the about page's description stops carrying the availability and the proof",
      lambda t: _edit(t, BS, '"University of Waterloo. " + preview_hire()).strip(),', '"University of Waterloo.").strip(),'),
      expect="about.html"),
    C("51", "plate-close-moves-a-cent", "the recorded close moves a cent and the opening plate on the valuation page is not written again",
      lambda t: _json(t, "content/valuation-output.json", _bump(["cost_of_capital", "share_price"])),
      expect="Close label"),
    C("51", "plate-growth-bar-stretched", "the terminal growth bar on the opening plate is drawn at half the scale instead of its share of the gap",
      lambda t: _in_block(t, "canadian-dcf-cca.html", '<figure class="v-plate">', "</figure>",
                          r'(<rect class="growth" [^>]*width=")[^"]+', r"\g<1>50%"),
      expect="growth width"),

    C("56", "ifrs-standfirst-folded", "the IFRS 15 standfirst is folded back inside About the trainer, so a phone opens on a question",
      lambda t: _regex(t, "ifrs15-judgment-trainer.html",
                       r'(    <p class="sub">[^\n]*?</p>)(<!--__plate-->.*?<!--/__plate-->)?\n(    <details class="guide">\n      <summary>About the trainer</summary>\n)',
                       r'\3\1\n', flags=re.S), expect="folded"),
    C("56", "ifrs-standfirst-hidden-on-phones", "a phone rule in the IFRS 15 trainer's own styles hides the standfirst",
      lambda t: _edit(t, "ifrs15-judgment-trainer.html", "  .masthead .sub{order:0;",
                      "  .masthead .sub{display:none}\n  .masthead .sub{order:0;"), expect="hide the standfirst"),
    C("56", "ifrs-bank-loses-an-item", "the IFRS 15 bank loses an item and the standfirst still counts sixty-two",
      _ifrs_drop_item, expect="the standfirst counts"),
    C("56", "econ-drill-source-dropped", "the ECON 102 spoken drill drops the source of its last prompt row",
      lambda t: _edit(t, "econ102-exam-trainer.html", "'.answer-tax','.wy','.tk','.answer-poverty'",
                      "'.answer-tax','.wy','.tk'"), expect="sources for"),
    C("56", "econ-drill-source-wrong-module", "the ECON 102 tax prompt reveals a passage from the poverty module instead of its own",
      lambda t: _edit(t, "econ102-exam-trainer.html", "'.answer-tax','.wy'", "'.answer-poverty','.wy'"),
      expect="is not in that module"),
    C("56", "cockpit-links-the-site-manifest", "the Cockpit links the site's manifest instead of its own, so it installs as the site",
      lambda t: _edit(t, "daily-learning-cockpit.html", '<link rel="manifest" href="daily-learning-cockpit.webmanifest">',
                      '<link rel="manifest" href="site.webmanifest">'), expect="not its own"),
    C("56", "cockpit-icon-not-its-size", "the Cockpit manifest's 192 pixel icon points at the 180 pixel touch icon",
      lambda t: _json(t, "daily-learning-cockpit.webmanifest",
                      lambda d: d["icons"][0].update({"src": "daily-learning-cockpit-180.png"})), expect="declares"),

    C("50", "atlas-chord-payload-drops-a-link", "the payload the Atlas draws its chords from drops one link the documents record",
      lambda t: _edit(t, BS, 'F["js"]["lk"] = [list(e) for e in ATLAS.get("edges", [])]',
                      'F["js"]["lk"] = [list(e) for e in ATLAS.get("edges", [])][1:]'),
      expect="chords drawable"),
    C("50", "atlas-chord-drawn-unrecorded", "the script draws a second chord, from the lit document to the first one on the sphere, beside the one it may draw",
      lambda t: _edit(t, "atlas.js", "        drawChord(att, lke.g, lke.out, lke.into);\n",
                      "        drawChord(att, lke.g, lke.out, lke.into);\n        drawChord(att, regions[0], true, false);\n"),
      expect="drawChord("),
    C("50", "atlas-chord-fabricated-link", "the script adds a link to a document after the harvest, one no document's prose makes",
      lambda t: _edit(t, "atlas.js", "  /* ------------------------------------------------------- colours ---- */\n",
                      "  if (regions.length > 1) regions[0].lk.push({ g: regions[1], out: true, into: false });\n"
                      "  /* ------------------------------------------------------- colours ---- */\n"),
      expect="outside the FACTS.lk harvest"),

    C("66", "cutoff-early-warning", "the hindsight warning appears before the line crosses the score",
      lambda t: _edit(t, "flagged-in-hindsight.html", "hindsight:flagged && m>loose", "hindsight:m>loose"),
      expect="cut-off decision disagrees"),
    C("66", "cutoff-solid", "the reader's line stays solid after leaving the standard cut-off",
      lambda t: _edit(t, "flagged-in-hindsight.html", "stroke-dasharray:5 3", "stroke-width:2"),
      expect="lost its dashed danger line"),
    C("66", "cutoff-rounded", "the bench compares the displayed rounded score instead of the filed score",
      lambda t: _edit(t, "flagged-in-hindsight.html", "m!=null && m>cut", "m!=null && Number(m.toFixed(2))>cut"),
      expect="cut-off decision disagrees"),
    C("66", "cutoff-tab-not-marked", "a newly flagged year loses its danger marking",
      lambda t: _edit(t, "flagged-in-hindsight.html", 'year.moved && year.flagged', 'false'),
      expect="cut-off rendering disagrees"),

    C("57", "shelf-rail-rate-moved", "Predictive History's rail moves its predicate rate and the plate above it is not rewritten",
      lambda t: _edit(t, "predictive-history.html",
                      '<p class="big">58%</p><p>predicate-asserting claims confirmed, 14 of 24</p>',
                      '<p class="big">57%</p><p>predicate-asserting claims confirmed, 14 of 24</p>'),
      expect="predictive-history.html: the opening plate"),
    C("57", "shelf-plate-says-he-again", "the Predictive History plate is edited by hand back to a bare \"He\" that a reader can take for the site's author",
      lambda t: _edit(t, "predictive-history.html",
                      '<span class="so-k">The two rates</span> Jiang Xueqin is far more reliable',
                      '<span class="so-k">The two rates</span> He is far more reliable'),
      expect="predictive-history.html: the opening plate"),
    C("57", "shelf-requirement-names-a-percentage", "a requirement paragraph quoted on the Five Shall page is made to name a percentage, which the page says none of them does",
      lambda t: _edit(t, "five-shall-paragraphs.html",
                      "The auditor shall determine performance materiality for purposes",
                      "The auditor shall determine performance materiality, at 5% of overall materiality, for purposes"),
      expect="five-shall-paragraphs.html: refused"),
    C("57", "shelf-plate-label-reworded", "a requirement cell on the Five Shall plate is reworded by hand, which keeps every numeral and so passes the invariance check",
      lambda t: _edit(t, "five-shall-paragraphs.html",
                      '<span class="sp-v">shall determine performance materiality</span>',
                      '<span class="sp-v">shall set performance materiality</span>'),
      expect="five-shall-paragraphs.html: the opening plate"),
    C("57", "shelf-verdict-chip-flipped", "one of Zakaria's verdict chips is flipped, so the chips no longer add to the tally the page prints",
      lambda t: _regex(t, "zakaria-putin-audited.html",
                       r'(<span class="ref">1\.1</span>\s*)<span class="chip c-qual">Overstated</span>',
                       r'\1<span class="chip c-holds">Overstated</span>'),
      expect="zakaria-putin-audited.html: refused"),
    C("34", "card-mark-not-the-geometry", "the file the cards draw their mark from is written from the header's reduction, not the card's",
      lambda t: _edit(t, "build/marks.py", 'svg("card", src_dir=src_dir)[len("<svg"):]', 'svg("brand", src_dir=src_dir)[len("<svg"):]')),
    C("34", "card-mark-under-its-floor", "the card's mark takes a factor that leaves its thinnest stroke under the card's one and a half device pixels, and its stated floor is lowered to match",
      lambda t: _edit(t, "build/marks.py", '"scale": 2.4, "px": 48, "floor": 1.5', '"scale": 1.3, "px": 48, "floor": 1.0')),

    C("49", "journal-case-content-moved", "a vendor's amounts are changed in the content and the page is not rewritten",
      lambda t: _json(t, "content/journal-case.json", lambda d: d["vendors"][0].update({"median": d["vendors"][0]["median"] + 100}))),
    C("49", "journal-case-figure-typed", "the trial balance on the page is typed over the one the journal computes",
      lambda t: _regex(t, "would-you-pass.html", r"<strong>\$0\.00</strong>", "<strong>$0.01</strong>")),
    C("49", "journal-case-outcome-shown", "the page shows an outcome before the reader marks instead of keeping it in a template",
      lambda t: _edit(t, "would-you-pass.html", '<template id="out-pass-1">', '<div id="out-pass-1">')),
    C("49", "journal-case-drawing-tells", "the drawing of the journal is changed to name the entry in the wrong account, and the page is written again to match",
      lambda t: (_edit(t, "build/journal_wings.py", "%d fictional entries. Left,", "%d fictional entries, J0140 among them. Left,"),
                 _run(t, "build/journal_case.py"))),
    C("49", "journal-case-sample-misses", "the sample is cut to a size whose draw no longer reaches the entry in the wrong account",
      lambda t: _json(t, "content/journal-case.json", lambda d: d["sample"].update({"picks": 10}))),

    C("55", "crucible-card-verdict-flipped", "a held claim card in Run B is marked killed, and the run's verdict totals are left as they were",
      lambda t: _edit(t, "crucible-run-b.html",
                      '<article class="claim v-held" data-verdict="HELD" id="C-03">\n<div class="claim-head"><span class="claim-id">C-03</span>'
                      '<span class="claim-chips"><span class="chip verdict-HELD">HELD</span>',
                      '<article class="claim v-killed" data-verdict="KILLED" id="C-03">\n<div class="claim-head"><span class="claim-id">C-03</span>'
                      '<span class="claim-chips"><span class="chip verdict-KILLED">KILLED</span>'),
      expect="disagree with verdicts"),
    C("55", "crucible-docket-cell-dropped", "Run C's claim matrix loses the cell for one of its killed claims",
      lambda t: _edit(t, "crucible-run-c.html",
                      '<a href="#C-14" data-fate="KILLED" aria-label="C-14, KILLED, E3, SUPPORTING" title="C-14, KILLED, E3, SUPPORTING">'
                      '<b><i>×</i> C-14</b><span><em class="open"></em> E3</span></a>\n', ''),
      expect="claim matrix or strips differ"),
    C("55", "crucible-card-tier-changed", "a claim card in Run 0 moves from evidence tier E1 to E2, and the run's tier totals are left as they were",
      lambda t: _edit(t, "crucible-run-0.html",
                      '<span class="claim-id">C-01</span><span class="claim-chips"><span class="chip verdict-HELD">HELD</span><span class="chip ">E1</span>',
                      '<span class="claim-id">C-01</span><span class="claim-chips"><span class="chip verdict-HELD">HELD</span><span class="chip ">E2</span>'),
      expect="disagree with evidence tiers"),

    C("52", "profile-mark-removed", "the Work profile drops the last piece of every origin, so a shelf reads one piece short",
      lambda t: _edit(t, BS, "        for i, (p, h) in enumerate(ms):\n            x = i * PROFILE_PITCH",
                      "        for i, (p, h) in enumerate(ms[:-1]):\n            x = i * PROFILE_PITCH"),
      expect="the shelf holds"),
    C("52", "profile-bar-height-halved", "the Work profile draws every bar at half the height its measured words give it",
      lambda t: _edit(t, BS, 'round(PROFILE_H * p["words"] / top, 2)', 'round(PROFILE_H * p["words"] / top / 2, 2)'),
      expect="its words put it at"),
    C("52", "register-result-flipped", "the register on Notes fills the strokes of the unresolved results and leaves the held ones open",
      lambda t: _edit(t, BS, """strokes = '<i></i>' * got + '<i class="o"></i>' * (of - got)""",
                      """strokes = '<i class="o"></i>' * got + '<i></i>' * (of - got)"""),
      expect="filled and"),
    C("52", "atlas-progress-short", "each Atlas label leaves its own stroke open, so the sequence reads one place behind",
      lambda t: _edit(t, BS, """'<i class="on"></i>' if k <= i else "<i></i>\"""", """'<i class="on"></i>' if k < i else "<i></i>\""""),
      expect="strokes filled"),
    C("52", "print-leaves-a-title-out", "the fingerprint on About is set without the last independent piece",
      lambda t: _edit(t, BS, "drawn, _n, _d = titleprint.svg(print_groups(), esc)", "drawn, _n, _d = titleprint.svg([print_groups()[0][:-1]] + print_groups()[1:], esc)"),
      expect="the print sets"),
    C("52", "print-title-runs-off-its-line", "a title in the fingerprint is longer than the line it is set on, and loses its last letter",
      lambda t: _edit(t, "build/titleprint.py", "        if short > 0:\n", "        if short > 1e9:\n"),
      expect="cuts"),
    C("52", "print-bare-colours-swapped", "the print a phone is given draws coursework in the colour of independent work",
      lambda t: _edit(t, BS, 'kind = {url: k for group in print_groups() for _t, url, k in group}', 'kind = {url: "ind" for group in print_groups() for _t, url, k in group}'),
      expect="without letters"),
    C("52", "print-links-another-piece", "every coursework title in the fingerprint links the vault instead of its own piece",
      lambda t: _edit(t, BS, 'return [[(p["t"], p["url"], kind) for p in P', 'return [[(p["t"], p["url"] if kind != "cou" else "afm291.html", kind) for p in P'),
      expect="the print sets"),
    C("52", "beacon-swapped", "the second name over the sphere links the piece after the one the role lists there",
      lambda t: _edit(t, BS, "        links = \"\".join(f'<a class=\"bcn\" href=\"{esc(p[\"url\"])}\">",
                      "        ps = ps[:1] + lens_pieces(r)[LENS_FLAGSHIPS + 1:LENS_FLAGSHIPS + 2]\n"
                      "        links = \"\".join(f'<a class=\"bcn\" href=\"{esc(p[\"url\"])}\">"),
      expect="beacons link"),
    C("52", "beacon-names-another-piece", "every name over the sphere is the name of the piece before it",
      lambda t: _edit(t, BS, "\">{esc(plain_name(p)[0])}</a>' for p in ps)", "\">{esc(plain_name(ps[0])[0])}</a>' for p in ps)"),
      expect="is not named for the piece it opens"),
    C("59", "exhibit-figure-typed", "the audit exhibit prints a score its record does not give",
      lambda t: _edit(t, BS, 'if c.get("live") else ""}><b>{esc(f["fig"])}</b>', 'if c.get("live") else ""}><b>{esc(f["fig"]).replace("1.95", "1.59")}</b>'),
      expect="audit exhibit prints"),
    C("59", "exhibit-goes-on-to-its-own-piece", "an exhibit names its own piece again among the ones it goes on to",
      lambda t: _edit(t, BS, 'if p["slug"] != slug][:LENS_FLAGSHIPS - 1]', 'if p["slug"]][:LENS_FLAGSHIPS - 1]'),
      expect="exhibit goes on to"),
    C("59", "tree-off-its-score", "every tree in the audit drawing stands a little above its score",
      lambda t: _edit(t, BS, '--x:{_pct((i + .5) / len(reads) * 100)};--y:{Y(m)}', '--x:{_pct((i + .5) / len(reads) * 100)};--y:{Y(m + .04)}'),
      expect="does not stand at its score"),
    C("59", "nought-short-a-stroke", "the nought is engraved with one stroke fewer than the dollars it stands for",
      lambda t: _edit(t, BS, 'return (scenes.zero(over, under,', 'return (scenes.zero(over - 1, under,'),
      expect="the nought has"),
    C("59", "map-corner-swapped", "the map prints one middle corner's value at the other",
      lambda t: _edit(t, BS, 'pin(t0, s1, "ne", _money(c[(s1, t0)]))', 'pin(t0, s1, "ne", _money(c[(s0, t1)]))'),
      expect="the map's corners print"),
    C("59", "standing-map-value-moved", "the map that stands up is drawn with one recorded value raised by a dollar",
      lambda t: _edit(t, BS, '"v": grid["rows"],', '"v": [grid["rows"][0][:-1] + [grid["rows"][0][-1] + 1]] + grid["rows"][1:],'),
      expect="not drawn from the grid"),
    C("59", "path-value-typed", "the point on the white path says a value the model did not give at that growth",
      lambda t: _edit(t, BS, '"paid": [_money(v) for v in steps]', '"paid": [_money(v + (.1 if i == 5 else 0)) for i, v in enumerate(steps)]'),
      expect="the standing map holds paid"),
    C("59", "gap-short-ten-cents", "the valuation's parts are printed without the last ten cents, so they no longer add to the gap",
      lambda t: _edit(t, BS, "The last {_money(db['adj'])} is the published share", "The rest is the published share"),
      expect="do not add to its gap"),
    C("59", "price-line-undrawn", "each product's first purchase is left out of the drawing",
      lambda t: _edit(t, "build/scenes.py", '    for u, p in lines:\n        w = 1000', '    for u, p in lines[1:]:\n        w = 1000'),
      expect="the price test draws"),
    C("10c", "italic-title-uncut", "an italic word in a home headline uses a letter the shell's italic lacks",
      lambda t: _json(t, "fonts/manifest.json", lambda d: d["files"]["fonts/sourceserif4-chrome-italic.woff2"].update(
          {"codepoints": [c for c in d["files"]["fonts/sourceserif4-chrome-italic.woff2"]["codepoints"] if c != ord("w")]})),
      expect="is not in fonts/sourceserif4-chrome-italic.woff2"),
    C("59", "role-chosen-and-not-marked", "choosing a role leaves every role link unmarked",
      lambda t: _edit(t, "site.js", 'if (a.getAttribute("data-role") === v) a.setAttribute("aria-current", "true");', 'if (false) a.setAttribute("aria-current", "true");'),
      expect="choosing a role"),
    C("59", "result-typed", "a further result is typed as another figure on the page",
      lambda t: _edit(t, BS, '<b>{esc(r["fig"])}</b></td>', '<b>{esc(r["fig"]).replace("180", "190")}</b></td>'),
      expect="results are not the rows"),
    C("59", "skill-led-to-another-finding", "a skill leads to a finding no record joins it to",
      lambda t: _edit(t, "build/home_scenes.py", "return len(met) if tagged or (len(met) > 1 and 2 * len(met) >= len(want)) else 0", "return len(met)"),
      expect="the records join it to"),
    C("59", "skill-left-without-its-finding", "a skill whose only join is a tag of the piece is printed as though nothing showed it",
      lambda t: _edit(t, "build/home_scenes.py", "return len(met) if tagged or (len(met) > 1", "return len(met) if (len(met) > 1"),
      expect="the records join it to"),
    C("59", "skill-in-a-language-nobody-names", "a skill in two languages leads to a finding whose record names neither",
      lambda t: _edit(t, "build/home_scenes.py", "if want & NAMED and not met & NAMED:", "if False:"),
      expect="the records join it to"),
    C("59", "skill-with-another-figure", "a skill is given the figure of another finding",
      lambda t: _edit(t, BS, 'found = {r["slug"]: (esc(r["fig"]),', 'found = {r["slug"]: (esc(r["fig"]).replace("180", "62"),'),
      expect="gives would-you-pass as"),
    C("59", "result-without-its-proof", "a result rests on a sentence its piece does not print",
      lambda t: _json(t, "content/results.json", lambda d: d["rows"][0].update({"proof": "$0.96 on the second"})),
      expect="no longer prints"),
    C("36", "beacon-on-an-unmeasured-ground", "the beacons over the home sphere drop their own ground, so the canvas's unmeasured corona shows through behind their numbers",
      lambda t: _edit(t, "site.css", "background:var(--paper);color:var(--ink);font-size:.88rem;font-weight:560;text-wrap:balance",
                      "background:transparent;color:var(--ink);font-size:.88rem;font-weight:560;text-wrap:balance")),
    C("13", "phone-digit-typed", "About prints a telephone number that is not the one the site records",
      lambda t: _edit(t, BS, '{(" &middot; " + phone_link("inlink")) if PHONE else ""}', '{(" &middot; " + phone_link("inlink").replace("3023<", "3024<")) if PHONE else ""}'),
      expect="about.html: prints 3024"),
    C("62", "hire-undeclared-role", "a hiring bar links to a role that is not declared",
      lambda t: _edit(t, BS, 'href="index.html?lens={esc(role["id"])}#{esc(role["id"])}">More', 'href="index.html?lens=undeclared#undeclared">More'),
      expect="role link names undeclared"),
    C("62", "hire-role-data-missing", "a hiring bar's carried-role data omits a declared role",
      lambda t: _edit(t, BS, 'roles = esc(json.dumps({r["id"]: r["label"] for r in LENSES}, ensure_ascii=True))',
                      'roles = esc(json.dumps({r["id"]: r["label"] for r in LENSES[:-1]}, ensure_ascii=True))'),
      expect="hiring role data differs"),
    C("62", "canadian-first-not-tax", "the rendered Canadian evidence begins with a piece outside the Tax role",
      lambda t: _edit(t, BS, '    default = links(items)\n    variants = []',
                      '    default = links(items[-1:] + items[:-1] if e["id"] == "canadian" else items)\n    variants = []'),
      expect="first Canadian evidence"),
    C("62", "lens-role-data-omitted", "the home lens data omits a declared role",
      lambda t: _edit(t, BS, 'data = json.dumps({r["id"]: [p["url"] for p in lens_pieces(r)] for r in LENSES}',
                      'data = json.dumps({r["id"]: [p["url"] for p in lens_pieces(r)] for r in LENSES[:-1]}', count=1),
      expect="lens role data differs"),
    C("67", "reperform-control-removed", "the provenance dialog loses its Re-perform control",
      lambda t: _edit(t, BS, '<button type="button" class="reperform" id="prov-reperform" hidden>Re-perform</button>',
                      ''),
      expect="no Re-perform control"),
    C("67", "reperform-live-region-stripped", "the Re-perform result is no longer a polite live region",
      lambda t: _edit(t, BS, '<p class="prov-re" id="prov-re" aria-live="polite"></p>',
                      '<p class="prov-re" id="prov-re"></p>'),
      expect="not a polite live region"),
    C("67", "corpus-roles-dropped", "a corpus figure row loses the roles the lenses give that document",
      lambda t: _edit(t, BS, "        role_attr = (' data-roles=\"%s\"' % esc(roles)) if roles else \"\"",
                      "        role_attr = \"\""),
      expect="carries data-roles"),
    C("67", "origin-count-unmarked", "an origin subtotal prints its piece count as plain text rather than a counted number",
      lambda t: _edit(t, BS, 'return [(lab, md(ST[k]["n"], "pieces", None, str(ST[k]["n"])), href)', 'return [(lab, ST[k]["n"], href)'),
      expect="origin piece counts"),
    C("68", "flowchart-arrow-dropped", "the first arrow of every wide flowchart is left out",
      lambda t: _edit(t, "build/flowcharts.py", "    for e, chain in zip(edges, chains):\n        pts = []",
                      "    for e, chain in list(zip(edges, chains))[1:]:\n        pts = []"),
      expect="arrows that are not the source's"),
    C("68", "flowchart-words-cut", "a flowchart cuts a long line of a step or an arrow short",
      lambda t: _edit(t, "build/flowcharts.py", "html.escape(t, quote=False))\n                   for t, c, dy in rows",
                      "html.escape(t[:24], quote=False))\n                   for t, c, dy in rows"),
      expect="steps that are not the source's"),
    C("68", "flowchart-arrow-astray", "an arrow on the phone drawing stops short of the step it points at",
      lambda t: _edit(t, "build/flowcharts.py", "pts = [(lx, a[\"y\"] + _mid(a[\"b\"]) + 6), (lx, y_)]",
                      "pts = [(lx, a[\"y\"] + _mid(a[\"b\"]) + 6), (lx, y_ - 40)]"),
      expect="does not meet"),
    C("68", "flowchart-dash-drawn", "the em dashes of a flowchart's source are drawn as they stand",
      lambda t: _edit(t, "build/flowcharts.py", 'x["label"] = plain(x["label"])', 'x["label"] = x["label"]'),
      expect="an em dash is drawn"),
    C("68", "flowchart-source-shown", "the build leaves a flowchart's source in the reader's view",
      lambda t: _edit(t, "build/flowcharts.py", "return ('<pre hidden><code", "return ('<pre><code"),
      expect="are hidden source with a drawing after it"),


    C("36", "beacon-ink-under-the-floor", "the beacons' numbers are set in the edge token, which is drawn for borders and never measured as text",
      lambda t: _edit(t, "site.css", "background:var(--paper);color:var(--ink);font-size:.88rem;font-weight:560;text-wrap:balance",
                      "background:var(--paper);color:var(--edge);font-size:.88rem;font-weight:560;text-wrap:balance")),

    C("63", "potter-answer-typed", "the net present value of the studio rebuild is typed over the one the inputs compute",
      lambda t: _regex(t, "potter-ledger.html", r"net present value is \u00a3302\.6m", "net present value is \u00a3312.6m"),
      expect="differs from what its content computes"),
    C("63", "potter-spend-does-not-add", "the 2025 spending is raised by ten million and the reported total is left as it was",
      lambda t: _json(t, "content/potter-ledger.json", lambda d: d["reported"].update({"spend_2025": 139.0})),
      expect="no longer add to the reported total"),
    C("63", "potter-source-unlisted", "the studio tour's 2023 results are dropped from the sources while a card still cites them",
      lambda t: _json(t, "content/potter-ledger.json",
                      lambda d: d.update({"sources": [x for x in d["sources"] if x["id"] != "t23"]})),
      expect="which the page does not list"),
    C("63", "potter-input-moved", "the fourth film's marketing budget is halved in the content and the page is not written again",
      lambda t: _json(t, "content/potter-ledger.json", lambda d: d["practice"]["film"].update({"market": 50})),
      expect="differs from what its content computes"),

    C("64", "chip-quarter-does-not-add", "the quarter's cost of revenue is lowered by a thousand million and its net income is left as it was",
      lambda t: _json(t, "content/chip-ledger.json", lambda d: d["quarter"].update({"cost": 28168})),
      expect="do not add to its net income"),
    C("64", "chip-verdict-flipped", "the claim about the cost of a B200's parts is marked confirmed on the page",
      lambda t: _regex(t, "chip-ledger.html", r'<p class="cp-v no">Does not hold</p>(<h3 id="[^"]+">The parts in a B200)',
                       r'<p class="cp-v ok">Confirmed</p>\1'),
      expect="differs from what its content computes"),
    C("64", "chip-low-quarter-raised", "the one quarter below 45% is raised above it, so the forecast the page calls broken would have held",
      lambda t: _json(t, "content/chip-ledger.json",
                      lambda d: [x.__setitem__(1, 48.5) for x in d["margins"]["nvidia"] if x[0] == "Q2 FY23"]),
      expect="forecast is no longer broken"),
    C("64", "chip-margin-line-redrawn", "the lowest point of Micron's margin line is moved up on the drawing",
      lambda t: _regex(t, "chip-ledger.html", r'(<circle class="hot" cx="[\d.]+" cy=")1\d\d\.\d(")', r"\g<1>120.0\2"),
      expect="differs from what its content computes"),

    C("65", "exception-total-typed", "the weighted total is typed a thousand dollars lower in the comparison table",
      lambda t: _regex(t, "disappearing-exception.html", r'(Weighted by units</th><td>At the end</td><td class="num">\d+</td><td class="num">)\$2,512\.20',
                       r"\g<1>$1,512.20"),
      expect="differs from what its content computes"),
    C("65", "exception-hides-nothing", "the seed is changed to one whose file loses no product to early rounding",
      lambda t: _json(t, "content/exception-case.json", lambda d: d.update({"seed": 382})),
      expect="no longer drops a product"),
    C("65", "exception-download-edited", "one price line in the downloadable file is changed and the page is left as it was",
      lambda t: _regex(t, "disappearing-exception.csv", r"(?m)^(P01,\d+,cost,\d+),(\d+)\.", r"\1,9\2."),
      expect="is not the one the seed generates"),
    C("65", "exception-product-removed", "the product hidden by early rounding is taken off the full-precision list",
      lambda t: _regex(t, "disappearing-exception.html", r'<tr><th scope="row">P35</th>.*?</tr>', ""),
      expect="differs from what its content computes"),
    C("65", "demo-rounds-early", "the home page's inventory test rounds each average before it compares them",
      lambda t: _edit(t, BS, "runs = {h: xc.run(prods, h, 0) for h in xc.WEIGH}", "runs = {h: xc.run(prods, h, 1) for h in xc.WEIGH}"),
      expect="the inventory test"),
    C("65", "trail-figure-typed", "the figure the headline's word follows back is typed with another first digit",
      lambda t: _edit(t, "build/home_scenes.py", '<b class="aw-fig">{fig}</b>', '<b class="aw-fig">{wrong}</b>'),
      expect="the headline's trail does not follow"),
    C("65", "demo-count-typed", "the home page counts one flagged product more than the test finds",
      lambda t: _edit(t, BS, "to investigate, {iv['n']['units']} of", "to investigate, {iv['n']['units'] + 1} of"),
      expect="the inventory test's total is not"),
    C("69", "title-not-named", "the pieces' own titles lose the name the pressed title travels to",
      lambda t: _in_block(t, BS, "def title_style(", "def head_block(", r"view-transition-name:piece-title;", ""),
      expect="rules name a title"),
    C("69", "two-titles-named", "a second title on a page carries the same name, which makes the browser drop the move",
      lambda t: _before_body_end(t, "flagged-in-hindsight.html", "<h1>Second</h1>"),
      expect="elements carry the title's name"),
    C("69", "motion-kept", "the title still moves for a reader who asked for less motion",
      lambda t: _in_block(t, BS, "def title_style(", "def head_block(", r"navigation:none", "navigation:auto"),
      expect="asked for less motion"),
    C("70", "name-bold-again", "the name in a piece's bar is bold again and no longer the site's own header",
      lambda t: _edit(t, BS, "font-optical-sizing:auto;font-weight:400;font-size:calc(var(--u)*1.5)",
                      "font-optical-sizing:auto;font-weight:700;font-size:calc(var(--u)*1.5)"),
      expect="the name in its bar"),
    C("70", "ground-drifts", "the pieces' paper drifts from the site's",
      lambda t: _regex(t, "pieces.css", r"--pc-paper:#faf9f6", "--pc-paper:#ffffff"),
      expect="paper in the light theme"),
    C("70", "old-voice", "the older pieces stop loading the sheet that gives them the site's voice",
      lambda t: _edit(t, BS, "if p['url'] in OLD_VOICE else ''", "if False else ''"),
      expect="old voice"),
    C("73", "wood-weight-typed", "one weight in the data the home page's wood is drawn from is changed as the page is written",
      lambda t: _edit(t, "build/build_site.py", '    data = {"const": ff.CONST, "cuts": cuts, "ratios": ratios,', '    ratios[0][1] = 0.95\n    data = {"const": ff.CONST, "cuts": cuts, "ratios": ratios,')),
    C("73", "wood-count-typed", "the caption's count of the versions that cross is typed over as the page is written",
      lambda t: _edit(t, "build/build_site.py", "f'{crossing} cross {std}, all with", "f'36 cross {std}, all with")),
    C("74", "dial-chance-typed", "the dial's figure of starts in 100 is typed over in the home page's words",
      lambda t: _edit(t, "build/home_scenes.py", '<b>{m["chance"]} in 100</b>', '<b>78 in 100</b>')),
    C("74", "dial-gold-arc-moved", "the gold arc of the starts that catch the wrong payment is drawn from the wrong place",
      lambda t: _edit(t, "build/journal_case.py", 'gold = _arc(_GOLD, c[1][0] / J, 1 + c[0][1] / J)', 'gold = _arc(_GOLD, (c[1][0] + 4000) / J, 1 + c[0][1] / J)')),
    C("74", "dial-names-the-payment", "the home page's dial lead names the payment in the wrong account",
      lambda t: _edit(t, "build/home_scenes.py", "is booked to the wrong account. It is drawn in gold.", "is booked to the wrong account: the laptop. It is drawn in gold.")),
    C("77", "undersky-sinks-faster", "the lines behind the pages are given thirty seconds to a step, and the colophon still says forty",
      lambda t: _edit(t, "build/undersky/undersky.js", "TIDE = 1 / 40", "TIDE = 1 / 30"),
      expect="does not state the 30 seconds"),
    C("77", "undersky-turns-too-long", "the ground takes six seconds to turn to a role, and the colophon says each answer ends within two",
      lambda t: _edit(t, "build/undersky/undersky.js", "TURN = 1.8;", "TURN = 6;"),
      expect="says each answer ends within two seconds"),
    C("77", "undersky-another-field", "the ground is worked out with a kernel a little stronger than the globe's, so its lines are not the globe's",
      lambda t: _edit(t, "build/undersky/undersky.py", "atlas.FIELD_GAIN]", "atlas.FIELD_GAIN * 1.05]"),
      expect="do not make the density the globe carries"),
    C("77", "undersky-another-side", "the ground is given the marks of a globe seen in a mirror",
      lambda t: _edit(t, "build/undersky/undersky.py", "math.atan2(x, z) + math.pi", "math.atan2(-x, z) + math.pi"),
      expect="marks are not where the Atlas has them"),
    C("77", "undersky-turned-for-another", "every set is given the turn that suits the first role, so Audit is chosen and its marks are not in the margins",
      lambda t: _edit(t, "build/undersky/undersky.py", '"turns": [turn(m) for m in inside]', '"turns": [turn(inside[0]) for m in inside]'),
      expect="and another would put"),
    C("77", "undersky-too-much-ink", "the home page's ground is given eight parts of ink in a hundred",
      lambda t: _edit(t, "build/build_site.py", 'UNDERSKY_INK = {"index.html": 0.05,', 'UNDERSKY_INK = {"index.html": 0.08,'),
      expect="over five parts"),
    C("77", "undersky-open-too-strong", "the ground is let take thirty parts of ink in a hundred in the margins",
      lambda t: _edit(t, "build/build_site.py", "UNDERSKY_OPEN = 0.2", "UNDERSKY_OPEN = 0.3"),
      expect="in the open"),
    C("77", "undersky-marks-of-another-role", "every set's marks are the first role's, so whatever is chosen the ground lights Tax",
      lambda t: _edit(t, "build/undersky/undersky.py", '[set(s["pieces"]) for s in sets]', '[set(sets[0]["pieces"]) for s in sets]'),
      expect="marks are not where the Atlas has them"),
    C("77", "undersky-stars-mirrored", "the stars stand on the other side of the globe from their pieces",
      lambda t: _edit(t, "build/undersky/undersky.py", '_place({"p": p["place"]})]', '_place({"p": [-c for c in p["place"]]})]'),
      expect="is not where the Atlas has the piece"),
    C("77", "undersky-stars-one-size", "every star is given the arms of the longest piece",
      lambda t: _edit(t, "build/undersky/undersky.py", 'round(math.sqrt(p["words"] / longest), 3)', "1"),
      expect="is not as long as its words make it"),
    C("77", "undersky-star-misnamed", "a star says the piece's file and not its name",
      lambda t: _edit(t, "build/undersky/undersky.py", 'p["url"], p["name"]]', 'p["url"], p["slug"]]'),
      expect="and the globe calls it"),
    C("77", "undersky-link-invented", "the first link is turned round, so a shooting star would say a piece links to one it does not",
      lambda t: _edit(t, "build/undersky/undersky.py", '[[at[a], at[b]] for a, b in links]', '[[at[b], at[a]] if k == 0 else [at[a], at[b]] for k, (a, b) in enumerate(links)]'),
      expect="the pieces make"),
    C("77", "undersky-shoots-too-often", "a shooting star may follow the last after five seconds, and the colophon still says fifteen",
      lambda t: _edit(t, "build/undersky/undersky.js", "LEAST = 15,", "LEAST = 5,"),
      expect="does not state the waits"),
    C("77", "undersky-stars-unexplained", "the home page no longer says what a star and a shooting star are",
      lambda t: _edit(t, "build/build_site.py", "Each star there is a piece you can press, and a shooting star is one piece linking to another.</span>", "Each star there can be pressed.</span>"),
      expect="what a star and a shooting star are"),
    C("77", "undersky-on-the-resume", "the ground is put behind the resume, where the audit does not look for it",
      lambda t: _edit(t, "build/build_site.py", '"library.html": 0.035, "about.html": 0.03}', '"library.html": 0.035, "resume.html": 0.03, "about.html": 0.03}'),
      expect="are not the ones the audit measures"),
    C("79", "weave-link-invented", "a row on Work is given a link its piece does not make, and a curve would be drawn for it",
      lambda t: _edit(t, "build/weave.py", "    return out\n", '    out.setdefault(pieces[8]["slug"], []).append(pieces[11]["slug"])\n    return out\n'),
      expect="not in the text"),
    C("79", "weave-link-lost", "the last link of every row that has more than six is left off, and every count still says it is there",
      lambda t: _edit(t, "build/weave.py", '" ".join(to) if to else ""', '" ".join(to[:6]) if to else ""'),
      expect="; missing "),
    C("79", "weave-group-counts-both-ways", "a group counts its links from both ends, so its heading says twice as many as it holds",
      lambda t: _edit(t, "build/weave.py", "return sum(1 for a, b in edges if a in here and b in here)", "return sum((a in here) + (b in here) for a, b in edges)"),
      expect="group says"),
    C("78", "plate-close-in-the-middle", "the closing price is drawn half way between the two values it lies near the end of",
      lambda t: _edit(t, "build/selected_plates.py", "_money(gap), _n(X(close)), _money(close)", "_money(gap), _n(50), _money(close)"),
      expect="off the scale of the other marks"),
    C("78", "plate-line-to-the-wrong-slip", "the entry keyed twice is joined to the slip that was never entered",
      lambda t: _edit(t, "build/selected_plates.py", 'cross = "M0 %dC46 %d 54 %d 100 %d" % (y(i), y(i), y(j), y(j))', 'cross = "M0 %dC46 %d 54 %d 100 %d" % (y(j), y(j), y(j), y(j))'),
      expect="the line that crosses"),
    C("78", "plate-lists-one-product-more", "one product the test passes is inked on every list",
      lambda t: _edit(t, "build/selected_plates.py", 'on = len(prods), {m: set(f["res"][m]) for m in order}', 'on = len(prods), {m: set(f["res"][m]) | {"P01"} for m in order}'),
      expect="list 1"),
    C("78", "plate-ticks-where-nothing-was-measured", "the scale between the two measures is ticked as if something had been measured there",
      lambda t: _edit(t, "build/selected_plates.py", "if v < a or v > b)\n", "if True)\n"),
      expect="the marks on the scale"),
    C("78", "plate-tooth-filled", "one case left to judgment is drawn as settled",
      lambda t: _edit(t, "build/selected_plates.py", '"" if i["type"] == "determinate" else', '"" if i["type"] == "determinate" or i["id"] == "S1-02" else'),
      expect="the teeth, group by group"),
    C("80", "head-other-figure", "the head of the vintage piece prints a measure a tenth away from the one on Selected",
      lambda t: _edit(t, "build/heads.py", 'art = selected_plates.plate(slug, runs, sealed=slug in SEALED)',
                      'art = selected_plates.plate(slug, runs, sealed=slug in SEALED).replace("<b>18.0%</b>", "<b>18.1%</b>")'),
      expect="is not the drawing on Selected"),
    C("80", "head-tells-the-answer", "the head of Would you sign? shows the crossing before the reader has chosen",
      lambda t: _edit(t, "build/heads.py", 'SEALED = {"would-you-sign"}', "SEALED = set()"),
      expect="gives the answer away before the reader has chosen"),
    C("80", "head-joins-unequal-amounts", "the lines in the head of Would you sign? run to the wrong amounts",
      lambda t: _edit(t, "build/selected_plates.py", "pairs.append((i, j))", "pairs.append(((i + 1) % n, j))"),
      expect="and those are not equal amounts taken once each"),
    C("80", "head-lost", "one piece on Selected opens without its drawing",
      lambda t: _edit(t, "build/heads.py", "    if slug not in HEADS:\n", '    if slug not in HEADS or slug == "crucible-cockpit":\n'),
      expect="stands there 0 times"),
    C("80", "opened-other-figure", "the wood opened into its paper prints one flagged version more than the one on Home",
      lambda t: _edit(t, "build/opened.py", '% (d["say"], d["fig"])', '% (d["say"], d["fig"].replace("32 of 256", "33 of 256"))'),
      expect="is not the one its scene on Home has"),
    C("80", "opened-other-words", "the score beside the wood in the paper is a hundredth away from the one on Home",
      lambda t: _edit(t, "build/opened.py", '% (d["say"], d["fig"])', '% (d["say"].replace("1.95", "1.94"), d["fig"])'),
      expect="stands beside other words than on Home"),
    C("80", "opened-other-script", "the value map in its paper is seen from another height than on Home",
      lambda t: _edit(t, "build/opened.py", 'part("40-relief.js") + DESK_JS', 'part("40-relief.js").replace("EL = 28", "EL = 38") + DESK_JS'),
      expect="does not run on Home's own"),
    C("80", "opened-too-soon", "the two errors of the tax case stand in its page before the reader has chosen",
      lambda t: _edit(t, "build/opened.py", '<template id="nought-of">', '<div id="nought-of">'),
      expect="stands in the page before the reader has chosen"),
    C("81", "isles-figure-typed", "the islands print an M-score of their own, a hundredth away from the piece's",
      lambda t: _edit(t, "build/isles.py", '("The number", minus(reads[0][2]),', '("The number", minus(reads[0][2] + .01),'),
      expect="which neither its piece nor Home does"),
    C("81", "isles-page-edited", "a sentence on the islands page is changed by hand and the builder no longer writes the page",
      lambda t: (_edit(t, "build/build_site.py", "    if not os.path.exists(isles_path) or open(isles_path", "    if False and open(isles_path"),
                 _edit(t, "isles.html", "Go down and see what it stands on.", "Go down and see.")),
      expect="is not what build/isles.py writes"),
    C("81", "isles-loaded-by-home", "Home fetches the islands' script ahead of any press",
      lambda t: _edit(t, "build/build_site.py", '<link rel="manifest" href="site.webmanifest">\n', '<link rel="manifest" href="site.webmanifest">\n<link rel="prefetch" href="isles.js">\n'),
      expect="loads a part of the islands before anybody asks"),
    C("81", "isles-fetched-by-the-ground", "the ground's script asks for the islands' drawing as the page opens, and not when a reader comes near",
      lambda t: _edit(t, "build/undersky/undersky.js", "  function begin() {\n", "  function begin() {\n    fetch(\"isles.js\");\n"),
      expect="undersky.js: loads a part of the islands"),
    C("81", "isles-link-crossed", "one scene on Home leads to another scene's island",
      lambda t: _edit(t, "build/build_site.py", '{isles.PAGE}#isle-{rid}">See', '{isles.PAGE}#isle-{"audit" if rid == "tax" else rid}">See'),
      expect="does not lead to its island once"),
    C("81", "isles-taxwide-reworded", "the islands say the returns were prepared, not that the files were worked on",
      lambda t: _edit(t, "build/isles.template.html", "<p class=\"line\">{{TAXWIDE}}</p>", "<p class=\"line\">Prepared 200+ returns at Taxwide Inc.</p>", 2),
      expect="has lost the line about the work at Taxwide"),
    C("75", "rule-count-typed", "one further finding's count is typed over in the content, and its rule still draws the recorded one",
      lambda t: _json(t, "content/results.json", lambda d: next(r for r in d["rows"] if r["slug"] == "ifrs15-judgment-trainer").update({"fig": "64"})),
      expect="its rule draws"),
    C("75", "rule-ticks-typed", "one rule is ruled with a typed count, sixty ticks for the sixty-two items",
      lambda t: _edit(t, "build/home_scenes.py", 'n = len(json.loads(bank.group(1))["items"])', 'n = 60'),
      expect="ticks with"),
    C("75", "rule-sentence-typed", "the words under one drawing say another share value than the one it is ruled with",
      lambda t: _edit(t, "build/home_scenes.py", "The mark at its left is the %s.\" % (of[0], fig)", "The mark at its left is the %s.\" % (125.0, fig)"),
      expect="the words under the drawing"),
    C("75", "scene-ruled-with-another-count", "the forest's place among the findings is ruled as if every reading were flagged",
      lambda t: _edit(t, BS, 'flagged = [i for i, (_n, _d, m) in enumerate(reads) if m > cuts[-1]]', 'flagged = [i for i, (_n, _d, m) in enumerate(reads) if m > cuts[0]]'),
      expect="audit scene"),
    C("75", "return-line-off-its-figure", "the aggressive case's line is drawn ending a point above the figure the resume states",
      lambda t: _edit(t, "build/home_scenes.py", '("roa-a", "M0 %sL1000 %s" % (y(start), y(end))))', '("roa-a", "M0 %sL1000 %s" % (y(start), y(end + 1))))'),
      expect="not at the heights"),
    C("72", "area-week-stretched", "one week is drawn too long in the journal's module, and the page is written again to match",
      lambda t: (_edit(t, "build/journal_wings.py", "veins.append(self.vein(wi, n, total))", "veins.append(self.vein(wi, n, total * (1.06 if n == 3 else 1)))"),
                 _run(t, "build/journal_case.py"))),
    C("72", "area-length-for-area", "the rings are drawn with length for dollars instead of area, and the page is written again to match",
      lambda t: (_edit(t, "build/deposit_rings.py", "r = math.sqrt(max(r2, 0))", "r = max(r2, 0) / 476"),
                 _run(t, "build/deposit_rings.py"))),
    C("72", "area-rings-moved", "the published rings are moved twelve units off their centre by hand",
      lambda t: _regex(t, "afm321-baby-us-investing.html", r'(class="rg-e" d="M500 )(\d+)', lambda m: m.group(1) + str(int(m.group(2)) - 12))),
    C("71", "cells-do-not-line-up", "the shared rule stops lining up the figures in a table",
      lambda t: _regex(t, "pieces.css", r"(table :is\(td,th\)\{[^}]*?) tabular-nums", r"\1"),
      expect="lines up the figures"),
    C("71", "tabular-prose", "a piece sets table figures on its running text, which opens a gap around every 1",
      lambda t: _edit(t, "econ102-exam-trainer.html", "</head>", "<style>body{font-variant-numeric:tabular-nums}</style></head>"),
      expect="on running text"),
    C("40", "dossier-prints-a-zero", "a piece with no linked piece prints a count of none",
      lambda t: _edit(t, BS, 'if not linked_pieces(p["slug"]):', "if False:"),
      expect="prints a count of linked pieces and has none"),
    C("23", "dash-printed-by-a-style-sheet", "a style sheet in a listed piece writes an em dash into the page",
      lambda t: _edit(t, PIECE_SMALL, "</head>", '<style>li::before{content:"\\2014 "}</style>\n</head>'),
      expect="style sheet prints"),
    C("10b", "address-written-elsewhere", "a script writes the Atlas address outside the one block that spells it",
      lambda t: _append_bytes(t, "atlas.js", b'\nhistory.replaceState(null, "", "?neg=1");\n'),
      expect="outside the atlas-url block"),
    C("10d", "mono-weight-no-file-has", "a rule asks the mono for a weight none of its files supplies",
      lambda t: _append_bytes(t, "site.css", b'\n.neg-mono{font-family:"IBMPlexMono";font-weight:700}\n'),
      expect="asks IBMPlexMono for weight 700"),
    C("11b", "tail-writer-strays", "the writer of a converted piece's foot also changes a byte outside its own blocks",
      lambda t: _edit(t, BS, "text = text[:m.start()] + new_docend + text[m.end():]",
                      "text = (text[:m.start()] + new_docend + text[m.end():]).replace('<body', '<body data-neg', 1)"),
      expect="bytes outside the owned blocks changed"),
    C("53a", "finding-figure-not-in-record", "a role's finding prints a figure its record does not give",
      lambda t: _edit(t, BS, '<p class="lens-find-fig"><b>{esc(f["fig"])}</b>', '<p class="lens-find-fig"><b>9{esc(f["fig"])}</b>'),
      expect="finding prints"),
    C("22", "another-origin-without-a-scheme", "a listed piece names a picture on another host, with no scheme and only in srcset",
      lambda t: _before_body_end(t, PIECE_SMALL, '<img src="apple-touch-icon.png" srcset="//not-this-origin.invalid/x.png 2x" alt="">'),
      expect="from another origin"),
]


# ------------------------------------------------------------- running --
def _copy_tree(dst):
    # .github/pr is 130 MB of before and after pictures that nothing reads;
    # the workflow beside it is what check 24 reads, so only the pictures stay
    skip = shutil.ignore_patterns(".git", "node_modules", "__pycache__", ".pytest_cache")
    def ignore(folder, names):
        out = set(skip(folder, names))
        if os.path.basename(folder) == ".github":
            out.add("pr")
        return out
    shutil.copytree(ROOT, dst, ignore=ignore)


def run_case(case, keep=False):
    tmp = tempfile.mkdtemp(prefix="neg-")
    tree = os.path.join(tmp, "site")
    t0 = time.time()
    rec = {"id": case["id"], "check": case["check"], "what": case["what"]}
    try:
        _copy_tree(tree)
        case["mutate"](tree)
        r = subprocess.run([sys.executable, os.path.join(tree, "build", "build_site.py")], cwd=tree,
                           capture_output=True, text=True, timeout=900)
        out = (r.stdout or "") + (r.stderr or "")
        m = re.search(r"^checks that failed: (.*)$", out, re.M)
        fired = [x.strip() for x in m.group(1).split(",")] if m else []
        line = next((ln.strip() for ln in out.splitlines() if ln.strip().startswith("check %s:" % case["check"])
                     and case["expect"] in ln), "")
        rec.update({"exit": r.returncode, "fired": fired, "caught": r.returncode != 0 and case["check"] in fired
                    and (not case["expect"] or bool(line)),
                    "line": line[:240]})
        if r.returncode != 0 and not fired:
            # the build fell over before its checks ran: a refusal, not a catch
            tail = [ln for ln in out.strip().splitlines() if ln.strip()][-1:]
            rec["line"] = ("the build stopped before its checks: " + " ".join(tail))[:240]
    except Falsifier as e:
        rec.update({"exit": None, "fired": [], "caught": False, "line": "the falsification could not be applied: %s" % e})
    except subprocess.TimeoutExpired:
        rec.update({"exit": None, "fired": [], "caught": False, "line": "the build did not finish in 900 s"})
    finally:
        rec["seconds"] = round(time.time() - t0, 1)
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            rec["kept"] = tree
    return rec


def load():
    try:
        return json.load(open(OUT_PATH, encoding="utf-8"))
    except Exception:
        return {}


def git_short():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def main(argv):
    if "--list" in argv:
        for c in CASES:
            print("%-6s %-28s %s" % (c["check"], c["id"], c["what"]))
        return 0
    digest = code_digest()
    rec = load()
    build = rec.get("build") or {}
    have = {c["id"]: c for c in (build.get("cases") or [])}
    current = (build.get("meta") or {}).get("code") == digest
    if "--stale" in argv:
        missing = [c["id"] for c in CASES if c["id"] not in have]
        print(json.dumps({"stale": (not current) or bool(missing), "code": digest,
                          "recorded": (build.get("meta") or {}).get("code"), "missing": missing}))
        return 0
    only = None
    if "--only" in argv:
        only = set(argv[argv.index("--only") + 1].split(","))
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 3
    keep = "--keep" in argv
    todo = [c for c in CASES if (only and (c["check"] in only or c["id"] in only))
            or (not only and ("--all" in argv or not current or c["id"] not in have))]
    if only and not todo:
        print("negatives: no case and no check is called %s; --list names them all" % ", ".join(sorted(only)))
        return 1
    if not todo:
        print("negatives: the record is current for this code (%s); %d cases" % (digest, len(have)))
        return 0
    print("negatives: running %d of %d cases with %d jobs (code %s)" % (len(todo), len(CASES), jobs, digest))
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = {ex.submit(run_case, c, keep): c for c in todo}
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            results[r["id"]] = r
            print("  %-6s %-28s %s  %5.1fs  %s" % (r["check"], r["id"], "caught" if r["caught"] else "MISSED",
                                                  r["seconds"], r["line"][:110]))
    if not current or "--all" in argv:
        have = {}   # a record for other code is not carried forward
    have.update(results)
    cases = [have[c["id"]] for c in CASES if c["id"] in have]
    out = {
        "note": ("Written by build/negatives.py: for each check, a falsification applied to a copy of "
                 "the tree and the build's answer. A claim is held only while a current, caught "
                 "falsification stands behind every check it cites."),
        "build": {"meta": {"tool": "build/negatives.py", "date": datetime.date.today().isoformat(),
                           "commit": git_short(), "code": digest, "code_files": BUILD_CODE},
                  "cases": cases},
        "runtime": rec.get("runtime") or None,
    }
    json.dump(out, open(OUT_PATH, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(OUT_PATH, "a", encoding="utf-8").write("\n")
    caught = sum(1 for c in cases if c["caught"])
    print("negatives: %d of %d falsifications caught; record written to content/negatives.json" % (caught, len(cases)))
    return 0 if caught == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
