# -*- coding: utf-8 -*-
"""isles.html: the claims from Home, one to a role, drawn as islands, on one page of its own.

From above, a claim looks as if it floats. Go down, and you see what it stands
on. Each piece is an island; under each one the page goes down through its
number, its test, the part that is still open, the source it was read from and
the document itself. isles.js draws that, and this file writes the words and
hands it the records.

Nothing here is typed: every figure, count, title and date is read from the
site's own records or worked out from them by the same code the pieces use. The
script stops if a record no longer says what a sentence here needs.

The builder writes the page (build_site.py calls render()), and check 81 holds
it to what this file writes. Home and the foot of the site link to it; no other
page loads its script, its style or any part of it.

    python3 build/isles.py          writes isles.html by itself
"""
import csv
import datetime
import hashlib
import html
import itertools
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import atlas                    # noqa: E402
import exception_case as xc     # noqa: E402
import flagged_figures as ff    # noqa: E402
import sign_case as sc          # noqa: E402

esc = lambda s: html.escape(str(s), quote=True)
rd = lambda name: open(os.path.join(ROOT, name), encoding="utf-8").read()
js = lambda name: json.loads(rd(name))
SITE = "https://alexrajcoomar.net"
PAGE = "isles.html"
# each role's claim and the piece it comes from: Home links a scene here only
# while both speak of the same piece
ISLANDS = {"tax": "would-you-sign", "audit": "flagged-in-hindsight", "fpa": "dollarama-desk",
           "data": "disappearing-exception"}


def stands(role, slug):
    return ISLANDS.get(role) == slug


WORD = "zero one two three four five six seven eight nine ten eleven twelve".split()


def need(ok, why):
    if not ok:
        raise SystemExit("isles: " + why)


def minus(x, d=2):
    return ("\u2212" if x < 0 else "") + "%.*f" % (d, abs(x))


def money(x):
    return "$" + format(x, ",.2f")


def word(n):
    return WORD[n] if 0 <= n < len(WORD) else str(n)


def day(iso):
    d = datetime.date.fromisoformat(iso)
    return "%s %d, %d" % (d.strftime("%B"), d.day, d.year)


def beds(values, flags=(), lo=None, hi=None, log=False):
    """One bed for one record, in the record's own order. With lo=0 a bed is as
    wide as its value, in proportion, and the page may say so. Otherwise the
    beds run from the lowest value to the highest and the page may only say
    that a wider bed is more."""
    exact = lo == 0
    v = [math.log10(max(abs(x), 1)) for x in values] if log else list(values)
    lo = min(v) if lo is None else lo
    hi = max(v) if hi is None else hi
    return {"w": [round((x - lo) / (hi - lo), 3) if hi > lo else 1 for x in v], "f": sorted(flags), "p": int(exact)}


# ------------------------------------------------------------- the islands
def audit():
    t_in, p_in, _ = ff.load()
    reads = [(n, d, v["M"]) for n, d, v in ff.readings(t_in, p_in)]
    row = next(r for r in csv.DictReader(rd("mscore-results.csv").splitlines())
               if r["case"] == "Sino-Forest" and r["test_year"] == "FY2010")
    need(abs(float(row["M_score"]) - reads[0][2]) < 1e-5, "the first reading is not the recorded score")
    cut = max(float(k[len("flag_at_"):]) for k in row if k.startswith("flag_at_"))
    need(reads[0][2] <= cut, "the first reading no longer passes at the standard cut-off")
    over = [i for i, r in enumerate(reads) if r[2] > cut]
    # the filing 256 ways: each of the eight ratios as filed, or neutral
    names = list(ff.WEIGHT)
    const = float(row["M_score"]) - sum(ff.WEIGHT[k] * float(row[k]) for k in names)
    ways = [const + sum(ff.WEIGHT[k] * (float(row[k]) if on else (0.0 if k == "TATA" else 1.0)) for k, on in zip(names, w))
            for w in itertools.product((1, 0), repeat=len(names))]
    hit = [i for i, m in enumerate(ways) if m > cut]
    need(("%d of %d flagged" % (len(hit), len(ways))) in rd("index.html"), "Home counts the versions over the cut-off differently")
    lines = [r for r in csv.DictReader(rd("inputs-as-filed.csv").splitlines())
             if r["case"] == "Sino-Forest" and r["period"].startswith("FY2010")]
    src = {r["source"] for r in lines}
    need(len(src) == 1, "the filing's lines come from more than one document")
    m = re.match(r"News release (\d+) (\w+) (\d{4})$", src.pop())
    when = datetime.datetime.strptime(" ".join(m.groups()), "%d %b %Y").date().isoformat()
    n = len(reads)
    return {
        "id": "audit", "slug": "flagged-in-hindsight", "href": "flagged-in-hindsight.html",
        "claim": "One filing, <em>%s readings</em> of the same fraud screen." % word(n),
        "about": "A standard fraud screen, run on Sino-Forest\u2019s last annual results.",
        "layers": [
            ("The number", minus(reads[0][2]), "Sino-Forest\u2019s FY2010 M-score",
             "Higher is more suspicious, and the standard cut-off is %s. On this reading, the filing passes." % minus(cut),
             "%s beds, one for each reading of the model. The wider the bed, the higher the score. The warm one is this figure." % word(n).capitalize(),
             beds([r[2] for r in reads], [0]), None),
            ("The test", "%d of %d" % (len(hit), len(ways)), "versions of the filing cross the cut-off",
             "Each of the %s ratios in the screen is taken as filed or set to neutral, in every combination, to see which ones carry the result." % word(len(names)),
             "%d beds, one for each version. The wider the bed, the higher the score. The warm ones cross the cut-off." % len(ways),
             beds(ways, hit), None),
            ("Still open", "%d of %d" % (len(over), n), "readings flag the filing at the standard cut-off",
             "The filing stays the same and so does the model. Only the way accruals and timber are read changes, and that is enough to change the verdict.",
             "The opening is as wide as the share of readings that flag it: %d of %d." % (len(over), n),
             len(over) / float(n), None),
            ("The source", str(len(lines)), "lines read from the results",
             "Revenue, receivables, cash flow, debt. Each one keeps its amounts and the place it was read.",
             "%d beds, one for each line. The wider the bed, the larger the amount, on a log scale." % len(lines),
             beds([float(r["test_year"]) for r in lines], log=True), ("inputs-as-filed.csv", "The lines, CSV")),
            ("The document", day(when), "the news release every line was read from",
             "Sino-Forest\u2019s own annual results, as the company released them.", "", None,
             ("flagged-in-hindsight.html", "Read Flagged in Hindsight")),
        ]}


def tax():
    f = sc.facts()
    total, gap = f["env_sum"] / 100.0, f["gap"] / 100.0
    need(f["env_sum"] == f["key_sum"], "the two totals no longer agree")
    over, short = f["over"], f["short"]
    need("No client file is used." in rd("index.html"), "Home no longer says the slips are fictional")
    TEN = 1000                      # a bed for every ten dollars
    keyed = [r for r in f["key"]]
    strokes, odd = [], []
    seen = set()
    for r in keyed:
        twice = (r["form"], r["issuer"]) in seen
        seen.add((r["form"], r["issuer"]))
        for k in range(r["cents"] // TEN):
            if twice:
                odd.append(len(strokes))
            strokes.append(r["cents"])
    return {
        "id": "tax", "slug": "would-you-sign", "href": "would-you-sign.html#mark",
        "claim": "The totals agree.<br> The return is <em>still wrong.</em>",
        "about": "A fictional T1 return and its slips, for you to check before any test runs.",
        "layers": [
            ("The number", money(total), "on both sides of a fictional T1",
             "The slips add up to it and so does the return, so adding up finds nothing.",
             "Two beds, the slips and the return. They are equally wide.",
             beds([1, 1], lo=0, hi=1), None),
            ("The test", "+%s \u2212%s" % (money(gap)[:-3], money(gap)[:-3]), "when each slip is matched to its line",
             "One %s was keyed twice and a %s never was. The two errors cancel, which is why the totals agree." % (over["form"], short["form"]),
             "%d beds, one for every $%d on the return, as wide as the slip they came from. The warm ones are the slip keyed twice." % (len(strokes), TEN // 100),
             beds(strokes, odd, lo=0), None),
            ("Still open", money(short["env"] / 100.0), "has a slip and no line on the return",
             "The %s from %s never reached the return. It has to go back before anyone signs." % (short["form"], short["issuer"]),
             "The opening is as wide as that slip\u2019s share of the total: %s of %s." % (money(short["env"] / 100.0), money(total)),
             short["env"] / float(f["env_sum"]), None),
            ("The source", "%d slips" % len(f["env"]), "against %d lines of the return" % len(f["lines"]),
             "The Canada Revenue Agency says which box goes on which line. The case cites its pages, and tests each slip against them.",
             "%s beds, one for each slip, as wide as its amount." % word(len(f["env"])).capitalize(),
             beds([r["cents"] for r in f["env"]], lo=0), ("would-you-sign.html#src-h", "The slips and the CRA pages")),
            ("The document", "The envelope", "the slips the client brought",
             "Every name and amount here is fictional. No client file is used.", "", None,
             ("would-you-sign.html#mark", "Would you sign it?")),
        ]}


def fpa():
    v, i = js("content/valuation-output.json"), js("content/valuation-inputs.json")
    b, g = v["bridge"], v["grid"]
    close = v["beta_correction"]["share_price"]
    cells = [x for row in g["rows"] for x in row]
    top = [k for k, x in enumerate(cells) if x >= close]
    need("which the filings do not disclose" in rd("index.html"), "Home no longer says the growth share is not disclosed")
    amounts = []

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("current"), (int, float)) and o.get("page"):
                amounts.append(o["current"])
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(i)
    tg = [t / 10.0 for t in g["terminal_growth_tenths_of_a_percent"]]
    return {
        "id": "fpa", "slug": "dollarama-desk", "href": "dollarama-desk.html#which-assumption-moves-the-value",
        "claim": "One share of Dollarama, <em>two values,</em> and what separates them.",
        "about": "A valuation built from the audited statements, with two assumptions left for you to change.",
        "layers": [
            ("The number", money(b["gap"]), "between %s and %s a share" % (money(b["from_value"]), money(b["to_value"])),
             "The same company and the same filings give both values. The distance between them is what needs explaining.",
             "Two beds, one for each value of a share, as wide as the value.",
             beds([b["from_value"], b["to_value"]], lo=0), None),
            ("The test", money(b["terminal_growth_average"]), "of the gap comes from one assumption: long-run growth of %g%% or %g%%" % (tg[0], tg[-1]),
             "Each assumption was changed first, then second, and the two answers averaged, so the order does not favour either one.",
             "%d beds, one for each pairing of the two assumptions, as wide as the value it gives. The warm ones reach the market price of %s." % (len(cells), money(close)),
             beds(cells, top, lo=0), None),
            ("Still open", money(b["growth_share_average"]), "rests on a figure the filings do not disclose",
             "How much of the capital spending goes to growth is not in the statements. The model says so, and shows what every answer would be worth.",
             "The opening is as wide as that part of the gap: %s of %s." % (money(b["growth_share_average"]), money(b["gap"])),
             b["growth_share_average"] / b["gap"], None),
            ("The source", str(len(amounts)), "amounts copied from the statements",
             "Each one keeps the page and the note it came from. Any of them can be looked up.",
             "%d beds, one for each amount. The wider the bed, the larger the amount, on a log scale." % len(amounts),
             beds(amounts, log=True), ("dollarama-model.xlsx", "The model, Excel")),
            ("The document", day(i["filing"]["filed_date"]), "the audited statements, as filed on SEDAR+",
             "%s, %s." % (i["issuer"]["name"], i["issuer"]["fiscal_year_label"][0].lower() + i["issuer"]["fiscal_year_label"][1:]), "", None,
             ("dollarama-desk.html#which-assumption-moves-the-value", "Open the Dollarama desk")),
        ]}


def data():
    f = xc.facts()
    P, res, tot = f["P"], f["res"], f["tot"]
    best, found = ("units", 0), f["found"]
    listed = res[best]
    avg = lambda p, k: float(xc._avg(p[k], "units")) / 100
    lines = [int(pr) / 100.0 for p in P for k in ("cost", "sell") for _u, pr in p[k]]
    need(len(lines) == f["lines"] and len(lines) == rd("disappearing-exception.csv").strip().count("\n"), "the price lines are not the file's")
    need("There is no real company behind it." in rd("disappearing-exception.html"), "the piece no longer says its data is synthetic")
    need("does not propose a write-down" in rd("disappearing-exception.html"), "the paper may now propose a write-down")
    ratio = [avg(p, "cost") / avg(p, "sell") for p in P]
    ways = [("plain", 0), ("plain", 1), ("units", 0), ("units", 1)]
    miss = float(listed[found]["cents"]) / float(tot[best])
    need(found not in res[("plain", 0)], "%s no longer depends on the weighting" % found)
    return {
        "id": "data", "slug": "disappearing-exception", "href": "disappearing-exception.html",
        "claim": "Which products <em>cost more</em> than they sell for?",
        "about": "One inventory test on one synthetic file, run %s ways, with %s different answers." % (word(len(ways)), word(len({float(tot[w]) for w in ways}))),
        "layers": [
            ("The number", xc.dollars(tot[best]), "to investigate, in stock that cost more than it sells for",
             "The same file gives %s if every price line counts the same. Weighted average cost counts every unit, so this one does too." % xc.dollars(tot[("plain", 0)]),
             "%s beds, one for each way to average and round. The wider the bed, the larger its total. The warm one is this figure." % word(len(ways)).capitalize(),
             beds([float(tot[w]) for w in ways], [ways.index(best)]), None),
            ("The test", "%d of %d" % (len(listed), len(P)), "products cost more than they sell for",
             "Average cost against average price, each weighted by units, rounded once at the end.",
             "%d beds, one for each product. The wider the bed, the higher its cost beside its price. The warm ones cost more." % len(P),
             beds(ratio, [k for k, p in enumerate(P) if p["id"] in listed]), None),
            ("Still open", xc.dollars(listed[found]["cents"]), "appears only when both sides are weighted",
             "Product %s is missing from the list if every line counts the same. The paper lists it for a reviewer and does not propose a write-down." % found,
             "The opening is as wide as that product\u2019s share: %s of %s." % (xc.dollars(listed[found]["cents"]), xc.dollars(tot[best])),
             miss, None),
            ("The source", str(len(lines)), "price lines, bought and sold",
             "Every purchase and every sale, with its units and its price.",
             "%d beds, one for each line in the order of the file. The wider the bed, the higher the price." % len(lines),
             beds(lines, log=False), ("disappearing-exception.csv", "The %d lines, CSV" % len(lines))),
            ("The document", "One file", "made from a fixed seed, so anyone can make it again",
             "The data is synthetic. There is no real company behind it.", "", None,
             ("disappearing-exception.html", "Read the working paper")),
        ]}


# ---------------------------------------------------------------- the page
ROLE_NAME = {}
DOWN = '<svg viewBox="0 0 12 16" width="12" height="16" aria-hidden="true"><path d="M6 1v13M1 9l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>'
plain = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def layer_html(k, lay, then=None):
    name, fig, unit, say, key, _beds, link = lay
    cls = ("number", "test", "open", "source", "doc")[k]
    out = ['<section class="lay l-%s" data-l="%d"><div class="say">' % (cls, k + 1),
           '<p class="k">%s</p>' % esc(name),
           '<h3><b class="fig%s">%s</b> <span class="unit">%s</span></h3>' % ("" if re.search(r"\d", fig) and len(fig) < 12 else " wordy", esc(fig), esc(unit)),
           '<p>%s</p>' % esc(say)]
    if key:
        out.append('<p class="key">%s</p>' % esc(key))
    if link:
        out.append('<p class="go"><a href="%s">%s</a></p>' % (esc(link[0]), esc(link[1])))
    if then:
        out.append('<p class="next"><a href="#isle-%s">Go down the next one: %s %s</a></p>' % (then["id"], esc(ROLE_NAME[then["id"]]), DOWN))
    return "".join(out) + "</div></section>"


def stand_html(n, x):
    """The words beside a foot in the walk at the bottom: nothing here is not already said higher up."""
    num, doc = x["layers"][0], x["layers"][4]
    return ('\n<section class="stand" data-i="%d" aria-labelledby="s-%s"><div class="say"><p class="k" id="s-%s">%s</p>'
            '<h3><b class="fig">%s</b> <span class="unit">%s</span></h3><p class="claim">%s</p><p class="key">%s: %s, %s</p>'
            '<p class="go"><a href="%s">%s</a></p><p class="next"><a href="#isle-%s">Go down this one: %s %s</a></p></div></section>'
            % (n, x["id"], x["id"], esc(ROLE_NAME[x["id"]]), esc(num[1]), esc(num[2]), x["claim"], esc(doc[0]), esc(doc[1]), esc(doc[2]),
               esc(doc[6][0]), esc(doc[6][1]), x["id"], esc(ROLE_NAME[x["id"]]), DOWN))


def chapters(url):
    """The words under each heading of a piece, in reading order: what the hills
    of an island that is read are. The Atlas gives a tool one mark however many parts it
    has, so these are read here by the Atlas's own pattern for a heading."""
    body = atlas._readable(rd(url))
    found = [(atlas._text(m.group(3)), m.span()) for m in atlas._HEAD.finditer(body)]
    found = [f for f in found if len(f[0]) > 2]
    ends = [f[1][0] for f in found[1:]] + [len(body)]
    return [atlas._words(body[f[1][1]:e]) for f, e in zip(found, ends)]


def render():
    """The page, from the records and the pages as they stand on disk."""
    rec = js("content/pieces.json")
    site, P = rec["site"], rec["pieces"]
    met = js("content/metrics.json")
    resume = js("content/resume.json")
    title = {p["slug"]: p["t"] for p in P}
    for r in rec["lenses"]["roles"]:
        ROLE_NAME[r["id"]] = r["label"]
    isles = [tax(), audit(), fpa(), data()]
    need({x["id"]: x["slug"] for x in isles} == ISLANDS, "an island stands for another piece than Home is told")
    need([x["id"] for x in isles] == [r["id"] for r in rec["lenses"]["roles"]], "the roles, or their order, are not the islands'")

    # every section of every piece, with its words: what an island's hills are
    pieces = [dict(p, words=met.get(p["slug"], {}).get("words", 0)) for p in P]
    secs, wrote = atlas.harvest(ROOT, pieces)
    need(not wrote, "the atlas wrote an anchor into a piece, which this script must not do")
    hills = {}
    for s in secs:
        hills.setdefault(s["slug"], []).append(s["w"])

    rows, read = [], [x["slug"] for x in isles]
    for s in read:
        hills[s] = chapters({p["slug"]: p for p in P}[s]["url"])
        need(len(hills[s]) > 2, "%s has no sections to stand on its island" % s)
    order = read + [p["slug"] for p in P if p["slug"] not in read]
    by = {p["slug"]: p for p in P}
    lit = {r["id"]: r["pieces"] for r in rec["lenses"]["roles"]}
    for s in order:
        bits = sum(1 << k for k, r in enumerate(lit) if s in lit[r])
        rows.append([by[s]["t"], by[s]["url"], met[s]["words"], hills.get(s, []), bits])

    arts = ""
    for n, x in enumerate(isles):
        role = ROLE_NAME[x["id"]]
        arts += ('\n<article class="isle" id="isle-%s" data-i="%d" aria-labelledby="h-%s">\n'
                 '<section class="lay l-claim" data-l="0"><div class="say"><p class="k">%s</p><h2 id="h-%s">%s</h2><p>%s</p>'
                 '<p class="go"><a href="%s">%s</a></p><p class="hint">Drag sideways to bring the next one round.</p></div></section>\n'
                 '<div class="mist" aria-hidden="true"></div>\n%s\n</article>'
                 % (x["id"], n, x["id"], esc(role), x["id"], x["claim"], esc(x["about"]), esc(x["href"]), esc(title[x["slug"]]),
                    "\n".join(layer_html(k, lay, isles[(n + 1) % len(isles)] if k == 4 else None) for k, lay in enumerate(x["layers"]))))

    top = lambda x: x["layers"][0][1]
    names = "".join('<li data-i="%d"><a href="#isle-%s"><b>%s</b> <span>%s</span></a></li>'
                    % (n, x["id"], esc(ROLE_NAME[x["id"]]), esc(top(x))) for n, x in enumerate(isles))
    tabs = "".join('<a href="#isle-%s" data-i="%d">%s</a>' % (x["id"], n, esc(ROLE_NAME[x["id"]])) for n, x in enumerate(isles))
    xp = resume["experience"][0]
    line = js("content/sign-case.json")["taxwide_line"]
    need(line == "Tax Associate (Co-op) at Taxwide Inc.: worked on 200+ client files.", "the Taxwide line has changed")
    need(site["headline"].count("<em>") == 1, "the headline has lost its word")
    blob = {
        "isles": [{"id": x["id"], "beds": [lay[5] for lay in x["layers"]]} for x in isles],
        "pieces": [[r[2], r[3], r[4]] for r in rows]}
    blob = json.dumps(blob, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    all_list = "".join('<li><a href="%s">%s</a></li>' % (esc(p["url"]), esc(p["t"])) for p in P)
    page = TEMPLATE
    ver = lambda n: n + "?v=" + hashlib.sha256(rd(n).encode("utf-8")).hexdigest()[:8]
    say = {
        "CSS": ver("isles.css"), "JS": ver("isles.js"), "SITE": SITE,
        "NAME": esc(site["short"]), "FULL": esc(site["name"]), "HEAD": site["headline"], "TERM": esc(site["coop_term"]),
        "UNI": esc(site["affiliation"][0]), "MAIL": esc(site["email"]), "IN": esc(site["linkedin"]),
        "TAXWIDE": esc(line), "SEASON": esc(xp["proof"]["when"]), "PROOF": esc(xp["proof"]["line"]),
        "NAMES": names, "TABS": tabs, "ISLES": arts, "WALK": "".join(stand_html(n, x) for n, x in enumerate(isles)), "COUNT": str(len(P)), "REST": str(len(P) - len(isles)), "ALL": all_list,
        "MANY": word(len(isles)).capitalize(), "DATA": blob, "many": word(len(isles)),
        "LIST": "".join('<li><a href="#isle-%s"><b>%s %s</b> <span>%s</span> <i>%s</i></a></li>' % (x["id"], DOWN, esc(ROLE_NAME[x["id"]]), esc(plain(x["claim"])), esc(top(x))) for x in isles),
        "ICON": re.search(r'<link rel="icon" href="([^"]*)"', rd("index.html"), re.S).group(1),
    }
    for k, v in say.items():
        page = page.replace("{{%s}}" % k, v)
    need("{{" not in page, "a slot in the page was not filled")
    need("\u2014" not in page and "\u2014" not in rd("isles.js") + rd("isles.css"), "an em dash")
    return page


def main():
    page = render()
    path = os.path.join(ROOT, "isles.html")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if old != page:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(page)
    size = sum(os.path.getsize(os.path.join(ROOT, n)) for n in ("isles.js", "isles.css"))
    print("isles.html: %d KB, script and style %d KB" % (len(page) // 1024, size // 1024))


TEMPLATE = open(os.path.join(HERE, "isles.template.html"), encoding="utf-8").read()

if __name__ == "__main__":
    main()
