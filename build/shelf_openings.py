# -*- coding: utf-8 -*-
"""The research shelf's openings: each piece's finding, drawn from its own text.

Three independent pieces open on a plate that puts their finding in the first
screen. Nothing on a plate is typed here. Every number, quotation and label it
prints is read out of the same page, from the sentence or block that already
states it further down, and the plate is written between two authored markers:

    <!--shelf:opening--> ... <!--/shelf:opening-->

Where the plate draws (an interval's position, a cell's verdict), the geometry
is computed from those same numbers and only placed, never printed. Where the
page states one fact twice, the script requires the two to agree and refuses
to write a plate that would contradict the page:

  predictive-history     the two rates, read from "The two rates" rail; the
                         plate requires the intervals not to overlap, because
                         the rail says they do not. The finding sentence's
                         "He" is replaced by the name the page introduces him
                         with, because the plate comes before that paragraph.
  five-shall-paragraphs  CAS 320 paragraphs 10 to 14, read from the verbatim
                         extracts in section 2.3; the plate requires each to
                         carry "shall" and no percentage, because section 00
                         says they contain "Not one number". A4 and A8 are
                         read from section 00's own extracts.
  zakaria-putin-audited  one cell per audited claim, read from each claim's
                         reference and verdict chip; the plate requires the
                         chips to add up to the tally the short answer prints.

usage: python3 build/shelf_openings.py             rewrite the three plates
       python3 build/shelf_openings.py --check     exit 1 if a plate is stale
       python3 build/shelf_openings.py --declare   print each plate as a ledger
                                                   "additions" entry, for
                                                   build/ledger-notes.json

The markers are placed by hand, once; this script never decides where a plate
goes. The build does not run it: check 57 renders each plate again from its
page and refuses the build when the page does not already carry that plate,
or when this script refuses.
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPEN, CLOSE = "<!--shelf:opening-->", "<!--/shelf:opening-->"


class Refused(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Refused(msg)


def one(pattern, text, what, flags=re.S):
    m = re.findall(pattern, text, flags)
    need(len(m) == 1, "%s: expected exactly one match, found %d" % (what, len(m)))
    return m[0]


def plain(fragment):
    """The readable text of an HTML fragment, entities decoded, space collapsed."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def e(s):
    return html.escape(s, quote=True)


def pct(x):
    """A position on a 0 to 100 scale, as a CSS length. Geometry only: the
    number is never printed, and two decimals keep the output stable."""
    return "%.2f%%" % float(x)


# ------------------------------------------------------------------ predictive history
def predictive_history(page):
    rail_head, rail = one(r'<aside class="arail">\s*<h5 aria-level="3">(The two rates)</h5>(.*?)</aside>', page,
                          "predictive-history: the two rates rail")
    rows = re.findall(r'<p class="big">(\d+)%</p><p>([^<,]+), (\d+) of (\d+)</p>\s*'
                      r'<p class="iv">95% interval (\d+)&#8211;(\d+)%</p>', rail)
    need(len(rows) == 2, "predictive-history: expected two rates in the rail, found %d" % len(rows))
    overlap = plain(one(r'<h5 aria-level="4">Why this pair and not the five-row order</h5>\s*<p>(These two intervals do not overlap\.)',
                        rail, "predictive-history: the overlap sentence"))
    claim = plain(one(r'<div class="pull key"><p><strong>(He is far more reliable[^<]*)</strong>', page,
                      "predictive-history: the finding sentence"))
    # On the page the sentence follows the paragraph that names its subject, so
    # "He" is clear there. The plate sits above that paragraph, on a portfolio
    # whose author is someone else, so the plate names him, with the name read
    # from the paragraph that introduces him.
    who = one(r'<p>In May 2024, in a Beijing classroom, a former high-school teacher named\s+([A-Z]\w+ [A-Z]\w+)\s',
              page, "predictive-history: the subject's name")
    need(claim.startswith("He "), "predictive-history: the finding sentence no longer opens on \"He\"")
    claim = who + claim[2:]
    (r1, l1, k1, n1, lo1, hi1), (r2, l2, k2, n2, lo2, hi2) = rows
    for r, k, n, lo, hi in ((r1, k1, n1, lo1, hi1), (r2, k2, n2, lo2, hi2)):
        need(int(lo) <= int(r) <= int(hi), "predictive-history: a rate outside its own interval")
        need(int(k) <= int(n), "predictive-history: more confirmed than rated")
    need(int(hi2) < int(lo1), "predictive-history: the rail says the intervals do not overlap, "
                              "and %s is not below %s" % (hi2, lo1))

    # the band between the two intervals: where neither class's interval reaches
    gap_at, gap_w = pct(hi2), pct(int(lo1) - int(hi2))

    def row(r, label, k, n, lo, hi):
        return (
            '  <li class="so-row">\n'
            '    <p class="so-lab"><b class="so-rate">%s%%</b> <span>%s, %s of %s</span></p>\n'
            '    <span class="so-track" aria-hidden="true"><i class="so-gap" style="left:%s;width:%s"></i>'
            '<i class="so-iv" style="left:%s;width:%s"></i><i class="so-pt" style="left:%s"></i></span>\n'
            '    <p class="so-iv-t">95%% interval %s&#8211;%s%%</p>\n'
            '  </li>\n'
            % (r, e(label), k, n, gap_at, gap_w, pct(lo), pct(int(hi) - int(lo)), pct(r), lo, hi))

    return (
        '<figure class="shelf-open" aria-labelledby="so-cap">\n'
        '  <figcaption id="so-cap"><span class="so-k">%s</span> %s</figcaption>\n'
        '  <ol class="so-plot">\n'
        '%s%s'
        '  </ol>\n'
        '  <p class="so-foot"><span class="so-mk" aria-hidden="true"></span>%s '
        '<span class="so-scale">Scale: share of the claims in each class confirmed, none at the left edge, all at the right.</span></p>\n'
        '</figure>'
        % (e(rail_head), e(claim),
           row(r1, l1, k1, n1, lo1, hi1), row(r2, l2, k2, n2, lo2, hi2), e(overlap)))


# ------------------------------------------------------------------ five shall paragraphs
# What each requirement paragraph obliges, in the page's own section 0.1 words.
# Each brief must be found, verb and object, after "shall" in the verbatim extract
# it labels; a brief that the extract does not support refuses the plate.
FIVE_SHALL_BRIEF = {
    "10": ("determine materiality", r"shall determine materiality"),
    "11": ("determine performance materiality", r"shall determine performance materiality"),
    "12": ("revise materiality", r"shall revise materiality"),
    "13": ("decide whether to revise performance materiality", r"shall determine whether it is necessary to revise performance materiality"),
    "14": ("document the amounts and the factors considered", r"shall include in the audit documentation the following amounts and the factors considered"),
}


def five_shall(page):
    s0 = one(r'(<section class="sec" id="s0-framing">.*?</section>)', page, "five-shall: section 00")
    # section 00 opens on its finding: the first claim and body under the heading
    claim, body = one(r'</h2>.*?</div>\s*<div class="finding">\s*<p class="finding__claim">(.*?)</p>\s*'
                      r'<div class="finding__body">\s*<p>(.*?)</p>', s0[:s0.find('<h3 ')], "five-shall: the opening finding")
    claim, body = plain(claim), plain(body)
    need("paragraphs 10 to 14" in body and "Not one number." in body,
         "five-shall: section 00 no longer says paragraphs 10 to 14 carry not one number")
    a8 = plain(one(r'<span class="ex__cite">CAS 320, paragraph A8</span>.*?<div class="ex__body">(.*?)</div>', s0,
                   "five-shall: the A8 extract in section 00"))
    five = one(r'(five percent of profit before tax from continuing operations)', a8, "five-shall: A8 five percent")
    one_ = one(r'(one percent of total revenue or total expenses)', a8, "five-shall: A8 one percent")
    who5 = one(r'(a profit-oriented entity in a manufacturing industry)', a8, "five-shall: A8 manufacturer")
    who1 = one(r'(a not-for-profit entity)', a8, "five-shall: A8 not-for-profit")
    a4 = plain(one(r'<span class="ex__cite">CAS 320, paragraph A4, first two sentences</span>.*?<div class="ex__body">(.*?)</div>',
                   s0, "five-shall: the A4 extract in section 00"))
    a4q = one(r'(A percentage is often applied to a chosen benchmark as a starting point[^.]*\.)', a4, "five-shall: A4 sentence")
    s2 = one(r'(<h3 id="s-2-3-the-requirements-verbatim">.*?)<h3 ', page, "five-shall: section 2.3")
    s2_num = one(r'<h3 id="s-2-3-the-requirements-verbatim">([\d.]+) The requirements, verbatim</h3>', page,
                 "five-shall: section 2.3 heading")
    cells = []
    for n in ("10", "11", "12", "13", "14"):
        block = one(r'<blockquote class="ex ex--req">\s*<div class="ex__bar">\s*<span class="ex__cite">CAS 320, paragraph %s</span>'
                    r'.*?<div class="ex__body">(.*?)</div>' % n, s2, "five-shall: paragraph %s verbatim" % n)
        text = plain(block)
        brief, must = FIVE_SHALL_BRIEF[n]
        need(re.search(must, text), "five-shall: paragraph %s no longer says %r" % (n, must))
        need(not re.search(r"\d\s*%|\bper ?cent\b|\bpercentage\b", text, re.I),
             "five-shall: paragraph %s names a percentage, and section 00 says it names none" % n)
        cells.append('    <li><a href="#s-2-3-the-requirements-verbatim"><span class="sp-n">%s</span>'
                     '<span class="sp-v">shall %s</span><span class="sp-0">no percentage</span></a></li>\n' % (n, e(brief)))
    return (
        '<figure class="shelf-open" aria-labelledby="sp-cap">\n'
        '  <figcaption id="sp-cap"><span class="sp-k">The framing check, in one drawing</span> %s</figcaption>\n'
        '  <p class="sp-shelf sp-shelf--req"><span class="sp-tag">Requirement</span> CAS 320, paragraphs 10 to 14, '
        'paraphrased; <a href="#s-2-3-the-requirements-verbatim">verbatim in section %s</a></p>\n'
        '  <ol class="sp-five">\n%s  </ol>\n'
        '  <p class="sp-shelf sp-shelf--app"><span class="sp-tag">Application material</span> one shelf below</p>\n'
        '  <div class="sp-app">\n'
        '    <p><a href="#s-0-2-what-is-false"><span class="sp-n">A4</span></a> %s</p>\n'
        '    <p><a href="#cas320-a8"><span class="sp-n">A8</span></a> <q>%s</q>, for %s; <q>%s</q>, for %s.</p>\n'
        '  </div>\n'
        '</figure>'
        % (e(claim), s2_num, "".join(cells), e(a4q), e(five), e(who5), e(one_), e(who1)))


# ------------------------------------------------------------------ zakaria
ZK_CLASSES = {"c-holds": "t-holds", "c-qual": "t-qual", "c-wrong": "t-gone", "c-gone": "t-gone"}


def zakaria(page):
    tally = one(r'<div class="tally">((?:\s*<div class="t-[a-z]+">.*?</div>)+)\s*</div>', page, "zakaria: the tally")
    printed = re.findall(r'<div class="(t-[a-z]+)"><span class="n">(\d+)</span><span class="l">([^<]+)</span></div>', tally)
    need(len(printed) == 4, "zakaria: expected four tally cells, found %d" % len(printed))
    aired = plain(one(r'<span><b>Aired:</b> ([^<]+)</span>', page, "zakaria: the aired date"))
    parts = []
    for eyebrow in ("Part one", "Part two"):
        sec = one(r'<p class="eyebrow">%s</p>\s*<h2 id="([^"]+)">([^<]+)</h2>(.*?)</section>' % eyebrow, page,
                  "zakaria: %s" % eyebrow)
        claims = re.findall(r'<article class="claim">\s*<div class="rail">\s*<span class="ref">([\d.]+)</span>\s*'
                            r'<span class="chip (c-[a-z]+)">([^<]+)</span>\s*</div>\s*<div class="body">\s*'
                            r'<h3 id="([^"]+)">(.*?)</h3>', sec[2])
        need(claims, "zakaria: no claims under %s" % eyebrow)
        parts.append((sec[0], plain(sec[1]), claims))
    # the drawing may not disagree with the tally the short answer prints
    counts = {}
    for _, _, claims in parts:
        for ref, chip, word, hid, title in claims:
            need(chip in ZK_CLASSES, "zakaria: claim %s carries an unknown verdict chip %s" % (ref, chip))
            key = "wrong" if chip == "c-wrong" else ("gone" if chip == "c-gone" else chip[2:])
            counts[key] = counts.get(key, 0) + 1
    want = {"holds": None, "qual": None, "wrong": None, "gone": None}
    for cls, n, label in printed:
        if cls == "t-holds":
            want["holds"] = int(n)
        elif cls == "t-qual":
            want["qual"] = int(n)
        elif "wrong" in label.lower():
            want["wrong"] = int(n)
        else:
            want["gone"] = int(n)
    need(counts == want, "zakaria: the chips count %r and the tally prints %r" % (counts, want))

    legend = {"holds": None, "qual": None, "wrong": None, "gone": None}
    for cls, n, label in printed:
        k = "holds" if cls == "t-holds" else "qual" if cls == "t-qual" else ("wrong" if "wrong" in label.lower() else "gone")
        legend[k] = (n, label)

    def group(anchor, heading, claims, keys, side):
        cells = "".join(
            '      <li><a class="zk-c %s" href="#%s" aria-label="%s, %s: %s" title="%s: %s"><span class="zk-r">%s</span></a></li>\n'
            % (chip, e(hid), e(ref), e(word), e(plain(title)), e(word), e(plain(title)), e(ref))
            for ref, chip, word, hid, title in claims)
        keys_html = "".join(
            '<span class="zk-key zk-key--%s"><i aria-hidden="true"></i>%s %s</span>' % (k, legend[k][0], e(legend[k][1]))
            for k in keys)
        return (
            '    <div class="zk-g zk-g--%s">\n'
            '      <p class="zk-h"><a href="#%s">%s</a></p>\n'
            '      <ol class="zk-cells">\n%s      </ol>\n'
            '      <p class="zk-keys">%s</p>\n'
            '    </div>\n' % (side, e(anchor), e(heading), cells, keys_html))

    (a1, h1, c1), (a2, h2, c2) = parts
    return (
        '<figure class="shelf-open" aria-labelledby="zk-cap">\n'
        '  <figcaption id="zk-cap" class="zk-cap">Every audited claim, one cell each, either side of the broadcast. '
        'Select a cell to read its claim.</figcaption>\n'
        '  <div class="zk-plot">\n'
        '%s'
        '    <p class="zk-line" aria-hidden="true"><span>Aired %s</span></p>\n'
        '%s'
        '  </div>\n'
        '</figure>'
        % (group(a1, h1, c1, ("holds", "qual", "wrong"), "before"), e(aired),
           group(a2, h2, c2, ("gone",), "after")))


PLATES = {
    "predictive-history.html": predictive_history,
    "five-shall-paragraphs.html": five_shall,
    "zakaria-putin-audited.html": zakaria,
}


def render(name, page):
    start, end = page.find(OPEN), page.find(CLOSE)
    need(start >= 0 and end > start and page.count(OPEN) == 1 and page.count(CLOSE) == 1,
         "%s: the opening markers are missing or repeated" % name)
    # the plate is read from the page without its own plate, so it can never
    # quote itself
    bare = page[:start + len(OPEN)] + page[end:]
    plate = PLATES[name](bare)
    return page[:start + len(OPEN)] + "\n" + plate + "\n" + page[end:]


SLUGS = {"predictive-history.html": "predictive-history",
         "five-shall-paragraphs.html": "five-shall-paragraphs",
         "zakaria-putin-audited.html": "zakaria-putin-audited"}


def declarations():
    """Each plate as the invariance ledger's "additions" entry would declare it:
    its readable text exactly as build/invariance.py reads the page, the anchor
    ids it brings, and the in-page links it carries. Printed, never written:
    build/ledger-notes.json is the owner's file."""
    sys.path.insert(0, os.path.join(ROOT, "build"))
    import invariance  # noqa: E402
    out = {}
    for name, slug in SLUGS.items():
        page = open(os.path.join(ROOT, name), encoding="utf-8").read()
        start, end = page.find(OPEN), page.find(CLOSE)
        need(start >= 0 and end > start, "%s: the opening markers are missing" % name)
        frag = page[start + len(OPEN):end]
        out[slug] = [{
            "text": invariance.readable("<div>" + frag + "</div>"),
            "ids": sorted(set(re.findall(r'\bid="([^"]+)"', frag))),
            "urls": sorted(re.findall(r'\bhref="(#[^"]+)"', frag)),
            "why": ("The opening plate written by build/shelf_openings.py: every numeral, quotation and "
                    "label on it is read from this page's own text further down, and nothing is removed."),
        }]
    return out


def main(argv):
    if "--declare" in argv:
        import json
        print(json.dumps(declarations(), indent=1, ensure_ascii=False))
        return 0
    check = "--check" in argv
    stale, wrote, outs = [], [], {}
    # every plate is rendered before any is written: one refusal writes nothing
    for name in PLATES:
        path = os.path.join(ROOT, name)
        page = open(path, encoding="utf-8").read()
        try:
            outs[name] = (path, page, render(name, page))
        except Refused as err:
            print("shelf openings: refused: %s" % err)
            return 1
    for name, (path, page, out) in outs.items():
        if out != page:
            if check:
                stale.append(name)
            else:
                open(path, "w", encoding="utf-8").write(out)
                wrote.append(name)
    if check:
        print("shelf openings: %d of %d plates current%s"
              % (len(PLATES) - len(stale), len(PLATES), (": stale " + ", ".join(stale)) if stale else ""))
        return 1 if stale else 0
    print("shelf openings: rewrote %s" % (", ".join(wrote) if wrote else "nothing, plates already current"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
