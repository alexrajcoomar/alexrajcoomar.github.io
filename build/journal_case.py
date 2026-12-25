# -*- coding: utf-8 -*-
"""Write would-you-pass.html, the Audit lens case, from content/journal-case.json.

A fictional business's quarter of payments: every entry a debit to an
expense or asset account and a credit to bank. The trial balance is zero and
every entry balances, yet one entry is booked to the wrong account, and only
checking entries against their source documents finds it. The reader marks
the journal (pass, hold or propose an adjustment) before any test is shown.

No figure is typed here. The entries are generated from the seed in the
content file, the sample is drawn from the same seed, and every total, test
and effect is computed from those rows. The module refuses to write a page
whose data no longer holds the shape the case depends on: the entries
balance, the trial balance is zero, exactly one sampled entry disagrees with
its document, the sample could have missed it, and the reader's line can
fall on either side of it.

The page is generated between <!--__case--> and <!--/__case-->. The build
writes its own blocks (the head metadata, the bar, the pill) around that
region, so this module rewrites only the region when the page exists, and
the two can run in either order. Check 49 in build/build_site.py renders
the region again and refuses the build when the page differs from it.

build/journal_wings.py draws the journal in two matching halves under the
trial balance. The drawing as published names, sizes and separates no entry,
so it does not give the answer away before the reader marks.

The case is adapted from Grok's study "The file" (branch
grok/explore-investigation, file 02, "Would you pass the journal?").

Run:  python3 build/journal_case.py
"""
import bisect
import datetime
import html as H
import json, math, os, random, re

import journal_wings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "would-you-pass.html"
OUT = os.path.join(ROOT, PAGE)
DATA = os.path.join(ROOT, "content", "journal-case.json")
STORE = "journal-case.mark"
START, END = "<!--__case-->", "<!--/__case-->"
MARKS = (("pass", "Pass"), ("hold", "Hold"), ("propose", "Propose an adjustment"))


def esc(s):
    return H.escape(str(s), quote=True)


def money(cents, signed=False):
    sign = ""
    if cents < 0:
        sign = "\u2212"
    elif signed and cents > 0:
        sign = "+"
    whole, part = divmod(abs(int(cents)), 100)
    return "%s$%s.%02d" % (sign, format(whole, ","), part)


def load():
    return json.load(open(DATA, encoding="utf-8"))


def _days(period):
    """The weekdays of the period, in order."""
    y, months = period["year"], period["months"]
    d = datetime.date(y, months[0], 1)
    out = []
    while d.month in months and d.year == y:
        if d.weekday() < 5:
            out.append(d)
        d += datetime.timedelta(days=1)
    return out


def _normal(rng):
    # Box-Muller on the generator's own uniform draws, so the amounts depend
    # only on random.random(), which is stable across Python versions
    u1 = max(rng.random(), 1e-12)
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * rng.random())


def generate(d):
    """The quarter's entries, in date order, each with its document."""
    rng = random.Random(d["seed"])
    days = _days(d["period"])
    vendors = d["vendors"]
    weights = [v["weight"] for v in vendors]
    wsum = float(sum(weights))
    ex = d["exception"]
    cap = d["policy"]["cents"]
    rows = []
    for _ in range(d["entries"]):
        u, acc = rng.random() * wsum, 0.0
        v = vendors[-1]
        for cand, w in zip(vendors, weights):
            acc += w
            if u < acc:
                v = cand
                break
        item = v["items"][int(rng.random() * len(v["items"]))]
        # an ordinary expense stays an ordinary expense, well below the
        # policy line: a draw too large or too small is drawn again
        while True:
            cents = int(round(v["median"] * math.exp(v["spread"] * _normal(rng))))
            if 500 <= cents < cap * 7 // 10:
                break
        day = days[int(rng.random() * len(days))]
        doc = 10000 + int(rng.random() * 90000)
        rows.append({"day": day, "vendor": v["name"], "doc": v["doc"], "docno": doc,
                     "item": item, "booked": v["account"], "belongs": v["account"], "cents": cents})
    # one row becomes the exception: a capital item booked as an expense
    at = int(rng.random() * len(rows))
    cents = ex["low"] + int(rng.random() * (ex["high"] - ex["low"]))
    rows[at].update({"vendor": ex["vendor"], "doc": ex["doc"], "item": ex["item"],
                     "booked": ex["booked"], "belongs": ex["belongs"], "cents": cents, "exception": True})
    rows.sort(key=lambda r: (r["day"], r["docno"]))
    prefix = {}
    for v in vendors:
        prefix[v["name"]] = "".join(w[0] for w in v["name"].replace(".", "").split()[:2]).upper()
    for i, r in enumerate(rows, 1):
        r["ref"] = "J%04d" % i
        r["docref"] = "%s-%d" % (prefix[r["vendor"]], r["docno"])
    # the sample: every J-th dollar from a seeded start
    T = sum(r["cents"] for r in rows)
    n = d["sample"]["picks"]
    J = -(-T // n)
    start = 1 + int(rng.random() * J)
    return rows, T, J, start


def facts(d=None):
    d = d or load()
    rows, T, J, start = generate(d)
    accts = d["accounts"]
    bank = d["bank"]["code"]
    N = len(rows)

    # the journal, as debit and credit lines
    lines = []
    for r in rows:
        lines.append((r["ref"], r["booked"], r["cents"], 0))
        lines.append((r["ref"], bank, 0, r["cents"]))
    per_entry = {}
    for ref, _a, dr, cr in lines:
        per_entry[ref] = per_entry.get(ref, 0) + dr - cr
    unbalanced = [k for k, v in per_entry.items() if v]
    tb = {}
    for _ref, a, dr, cr in lines:
        t = tb.setdefault(a, [0, 0])
        t[0] += dr
        t[1] += cr
    tb_rows = []
    for code in sorted(tb):
        dr, cr = tb[code]
        net = dr - cr
        tb_rows.append({"code": code, "name": accts[code],
                        "dr": net if net > 0 else 0, "cr": -net if net < 0 else 0})
    D = sum(x["dr"] for x in tb_rows)
    C = sum(x["cr"] for x in tb_rows)

    # where each pick lands
    cum, edges = 0, []
    for r in rows:
        edges.append((cum, cum + r["cents"]))
        cum += r["cents"]
    points = [start + k * J for k in range(d["sample"]["picks"]) if start + k * J <= T]
    picked = []
    for p in points:
        i = next(i for i, (a, b) in enumerate(edges) if a < p <= b)
        if i not in picked:
            picked.append(i)
    sample = [rows[i] for i in sorted(picked)]
    disagree = [r for r in sample if r["booked"] != r["belongs"]]
    population_breaks = [r for r in rows if r["booked"] != r["belongs"]]
    ex = next(r for r in rows if r.get("exception"))
    a = ex["cents"]
    chance = round(100.0 * a / J)
    marks_lines = d["lines"]

    # the shape the case depends on; a data edit that breaks it is refused
    if unbalanced:
        raise SystemExit("journal_case: an entry no longer balances: %s" % unbalanced[0])
    if D != C:
        raise SystemExit("journal_case: the trial balance is not zero")
    if len(population_breaks) != 1:
        raise SystemExit("journal_case: the journal should hold exactly one entry in the wrong account")
    if len(disagree) != 1 or disagree[0] is not ex:
        raise SystemExit("journal_case: the sample should find the one entry in the wrong account; "
                         "with this seed it does not")
    if a < d["policy"]["cents"]:
        raise SystemExit("journal_case: the exception is below the policy line, so it is not in the wrong account")
    if not a < J:
        raise SystemExit("journal_case: the exception is at least one interval, so no start could miss it")
    if not 0 < chance < 100:
        raise SystemExit("journal_case: the chance of picking the exception rounds to a certainty")
    if not (any(x <= a for x in marks_lines) and any(x > a for x in marks_lines)):
        raise SystemExit("journal_case: the reader's lines should fall on both sides of the exception")
    if not 0 <= d["line_default"] < len(marks_lines):
        raise SystemExit("journal_case: the default line is not one of the lines")

    return {"d": d, "rows": rows, "N": N, "T": T, "J": J, "start": start,
            "points": points, "edges": edges, "picked": sorted(picked), "sample": sample,
            "ex": ex, "a": a, "chance": chance, "tb": tb_rows, "D": D, "C": C,
            "lines": marks_lines, "accts": accts}


def _date(day):
    return "%d %s" % (day.day, day.strftime("%B"))


def _acct(f, code):
    return "%s %s" % (code, f["accts"][code])


def _poss(name):
    """A name in the possessive, escaped: Stationers', Co.'s."""
    return esc(name) + ("&#8217;" if name.endswith("s") else "&#8217;s")


def _art(s):
    s = s[0].lower() + s[1:]
    return ("an " if s[0] in "aeiou" else "a ") + s


# ------------------------------------------------------------ the dial --
# The sample as an instrument. The payments are laid end to end and wrapped
# round a dial whose full turn is one interval: zero at twelve o'clock,
# clockwise, one ring to an interval, the first ring at the centre. Units are
# those of a 1000 square. build/home/20-dial.js turns it; the markup here
# already holds the answer, the sample from the start the case drew.
_R0, _SPAN, _GOLD = 158.0, 270.0, 436.0


def dial_model(d=None):
    """What the dial is drawn from. It never refuses: check 49 does that."""
    d = d or load()
    rows, T, J, start = generate(d)
    ends, cum = [], 0
    for r in rows:
        cum += r["cents"]
        ends.append(cum)
    odd = next(i for i, r in enumerate(rows) if r.get("exception"))
    rings = -(-T // J)
    picks = [bisect.bisect_left(ends, start + k * J) for k in range(rings) if start + k * J <= T]
    a, size = ends[odd] - rows[odd]["cents"], rows[odd]["cents"]
    # the starts that catch it, as (after, up to) in cents of one turn
    lo = a % J
    hi = lo + size
    catch = [(lo, hi)] if hi <= J else [(0, hi - J), (lo, J)]
    return {"rows": rows, "J": J, "T": T, "start": start, "ends": ends, "odd": odd, "rings": rings,
            "picks": picks, "catch": catch, "chance": round(100.0 * size / J)}


def _xy(r, turn):
    a = 2 * math.pi * turn
    return "%.2f %.2f" % (500 + r * math.sin(a), 500 - r * math.cos(a))


def _arc(r, t0, t1):
    return "M%sA%.2f %.2f 0 %d 1 %s" % (_xy(r, t0), r, r, t1 - t0 > 0.5, _xy(r, t1))


def dial_face(m):
    """The drawing, at the answer."""
    J, n = m["J"], m["rings"]
    pitch = _SPAN / n
    band = pitch * 0.744
    mid = lambda k: _R0 + pitch * k + pitch / 2
    arcs, cuts, lo = [], [], 0
    for i, hi in enumerate(m["ends"]):
        path, x = "", lo
        while x < hi:
            k = x // J
            y = min(hi, (k + 1) * J)
            path += _arc(mid(k), (x - k * J) / J, (y - k * J) / J)
            x = y
        cls = "dl-pm" + (" x" if i == m["odd"] else "") + (" on" if i in m["picks"] else "")
        arcs.append('<path class="%s" d="%s"/>' % (cls, path))
        if hi < m["T"]:
            k = (hi - 1) // J
            t = (hi - k * J) / J
            cuts.append("M%sL%s" % (_xy(mid(k) - band / 2 - 1, t), _xy(mid(k) + band / 2 + 1, t)))
        lo = hi
    # the hairs that part a payment into fine strokes: five on a wide dial,
    # three on a small one
    def grooves(cls, strokes, gap):
        line = (band - (strokes - 1) * gap) / strokes
        out = "".join('<circle cx="500" cy="500" r="%.2f"/>' % (mid(k) - band / 2 + j * (line + gap) - gap / 2)
                      for k in range(n) for j in range(1, strokes))
        return '<g class="%s" stroke-width="%.2f">%s</g>' % (cls, gap, out)
    gold = ""
    c = m["catch"]
    if len(c) == 2:
        gold = _arc(_GOLD, c[1][0] / J, 1 + c[0][1] / J)
    else:
        gold = _arc(_GOLD, c[0][0] / J, c[0][1] / J)
    caps = "".join("M%sL%s" % (_xy(_GOLD - 6, v / J), _xy(_GOLD + 6, v / J))
                   for v in ((c[1][0], c[0][1]) if len(c) == 2 else c[0]))
    ticks = "".join("M%sL%s" % (_xy(445, v / J), _xy(445 + (26 if v % 50000 == 0 else 17 if v % 10000 == 0 else 9), v / J))
                    for v in range(0, J, 1000))
    turn = m["start"] / J
    needle = ('<g class="dl-needle" transform="rotate(%.3f 500 500)"><line x1="500" y1="%.2f" x2="500" y2="58"/>%s</g>'
              % (turn * 360, 500 - _R0 + 12,
                 "".join('<circle cx="500" cy="%.2f" r="%.2f"/>' % (500 - mid(k), pitch * 0.31) for k in range(n))))
    labs = "".join('<span class="dl-lab" style="left:%.2f%%;top:%.2f%%">$%s</span>'
                   % (50 + 49.4 * math.sin(2 * math.pi * v / J), 50 - 49.4 * math.cos(2 * math.pi * v / J), format(v // 100, ","))
                   for v in range(0, J, 50000))
    return ('<div class="dl-face" aria-hidden="true">'
            '<svg class="dl-svg" viewBox="0 0 1000 1000" aria-hidden="true" focusable="false">'
            '<g class="dl-arcs" stroke-width="%.2f">%s</g><path class="dl-cuts" d="%s"/>%s%s'
            '<circle class="dl-hair" cx="500" cy="500" r="%.2f"/><circle class="dl-hair" cx="500" cy="500" r="431.5"/>'
            '<path class="dl-gold" d="%s"/><path class="dl-caps" d="%s"/><path class="dl-ticks" d="%s"/>%s</svg>'
            '%s<div class="dl-read"><span>Sample start</span><b>%s</b></div>'
            '<div class="dl-turn" style="transform:rotate(%.3fdeg)"><span class="grip dl-grip"></span></div></div>'
            % (band, "".join(arcs), "".join(cuts), grooves("dl-g5", 5, 2.0), grooves("dl-g3", 3, 2.4),
               _R0 - 8, gold, caps, ticks, needle, labs, money(m["start"]), turn * 360))


def dial_line(m, valuetext):
    """The starts unrolled into a straight line, gold where they catch, with
    the slider that moves along it."""
    J = m["J"]
    seg = "".join('<rect class="dl-c" x="%d" y="3" width="%d" height="4"/>' % (a, b - a) for a, b in m["catch"])
    edges = [0] + [v for ab in m["catch"] for v in ab] + [J]
    gaps = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2) if edges[i + 1] > edges[i]]
    g = max(gaps, key=lambda ab: ab[1] - ab[0])
    return ('<div class="dl-range"><svg class="dl-line" viewBox="0 0 %d 10" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
            '<rect class="dl-base" x="0" y="4.5" width="%d" height="1"/>%s</svg>'
            '<input class="hand dl-in jsonly" type="range" min="1" max="%d" step="1" value="%d" '
            'aria-label="Where the sample starts" aria-valuetext="%s"></div>'
            '<p class="dl-ends" aria-hidden="true"><span>$0</span><span class="dl-miss" style="left:%.2f%%">misses</span><span>%s</span></p>'
            % (J, J, seg, J, m["start"], esc(valuetext), 100.0 * (g[0] + g[1]) / 2 / J, money(J)))


def dial_data(m, ident=""):
    return ('<script type="application/json" class="dl-data"%s>{"j":%d,"s":%d,"e":[%s]}</script>'
            % (ident, m["J"], m["start"], ",".join(map(str, m["ends"]))))


def case_dial(f):
    """The same dial as on Home, in the case, after the reader has marked.
    Here it may name everything: the entry, its amount, its invoice, and the
    payments the start picks. It does not turn with the scroll, because the
    words beside it are there to be read; the reader turns it by hand."""
    m = dial_model(f["d"])
    ex = f["ex"]
    caught = m["odd"] in m["picks"]
    hit, miss = "This sample catches it.", "This sample misses it, and the journal still balances."
    state = hit if caught else miss
    text = "Start %s. %s" % (money(m["start"]), state)
    rows = m["rows"]
    items = "".join('<li data-i="%d"%s>%s, %s, %s</li>' % (
        i, ' class="odd"' if i == m["odd"] else "", esc(rows[i]["ref"]), esc(rows[i]["vendor"]), money(rows[i]["cents"]))
        for i in m["picks"])
    names = json.dumps([[r["ref"], r["vendor"], r["cents"]] for r in rows], separators=(",", ":"))
    face = dial_face(m).replace('<div class="dl-face" aria-hidden="true">', '<div class="dl-face">', 1)
    return ('<div class="dl dl-case%s">' % ("" if caught else " miss")
            + face
            + '<div class="dl-say">'
            + '<p class="dl-case-odd">The payment in gold is %s, %s <span class="nb">%s</span> for %s, %s, booked to %s.</p>' % (
                esc(ex["ref"]), esc(ex["doc"].lower()), esc(ex["docref"]), esc(_art(ex["item"])), money(f["a"]),
                esc(_acct(f, ex["booked"])))
            + dial_line(m, text)
            + '<p class="dl-state" aria-hidden="true" data-hit="%s" data-miss="%s" data-short="The needle finds nothing in the last ring, so it takes %d.">%s</p>' % (hit, miss, m["rings"] - 1, state)
            + '<p class="dl-sr">%s</p><p class="dl-live dl-sr" aria-live="polite"></p>' % esc(text)
            + '</div><div class="dl-list"><p class="dl-case-h">The payments this start picks</p><ol class="dl-picks">%s</ol></div>' % items
            + dial_data(m)
            + '<script type="application/json" class="dl-names">%s<%s>' % (names, "/script")
            + '</div>')


# ------------------------------------------------------------ the copy --
def _outcome(f, mark, li):
    """What a mark means, under the reader's line li."""
    d, ex, a = f["d"], f["ex"], f["a"]
    L = f["lines"][li]
    above = a >= L
    zero = money(f["D"] - f["C"])
    sup, eq = esc(f["accts"][ex["booked"]]), esc(f["accts"][ex["belongs"]])
    if mark == "pass":
        head = "You passed the journal"
        body = (f"The trial balance differs by {zero} either way, and a pass takes that zero as the whole test. "
                f"{ex['ref']} stays in {sup}: the quarter&#8217;s expenses are overstated by {money(a)} and "
                f"{eq} is understated by the same {money(a)}. ")
        body += (f"Your line for amounts too small to pursue is {money(L)}, and this one is above it."
                 if above else
                 f"Your line for amounts too small to pursue is {money(L)}, so by your own line this one is "
                 f"too small to pursue. It is still in the wrong account.")
    elif mark == "hold":
        head = "You held the journal"
        body = (f"Nothing wrong went out, and nothing was fixed. A hold with no reason attached leaves "
                f"{ex['ref']} in {sup} and leaves the preparer to guess what to look at. ")
        body += ("The sample has already found the reason: name the entry and propose the entry that corrects it."
                 if above else
                 f"Under your line of {money(L)} the exception is too small to pursue, so the hold costs time "
                 f"and changes nothing.")
    else:
        head = "You proposed an adjustment"
        body = (f"The documents back you. {ex['ref']} paid {_poss(ex['vendor'])} {esc(ex['doc'].lower())} "
                f"for {esc(_art(ex['item']))}, and {_poss(d['entity'])} policy is that {esc(d['policy']['text'])}. "
                f"Debit {eq} {money(a)}, credit {sup} {money(a)}: the trial balance still differs by {zero}, "
                f"{esc(f['accts'][d['bank']['code']])} does not move, and the quarter&#8217;s expenses fall by "
                f"{money(a)} before any depreciation. ")
        body += (f"It is above your line of {money(L)}, so it is worth the entry."
                 if above else
                 f"Your line of {money(L)} would let it go; proposing it anyway puts the account right at the "
                 f"cost of one entry.")
    return head, body


def _tb_table(f):
    rows = "".join(
        f'<tr><th scope="row" data-h="Account">{esc(x["code"])} <span class="why">{esc(x["name"])}</span></th>'
        f'<td class="num" data-h="Debit">{money(x["dr"]) if x["dr"] else ""}</td>'
        f'<td class="num" data-h="Credit">{money(x["cr"]) if x["cr"] else ""}</td></tr>'
        for x in f["tb"])
    return f'''<table class="t t-tb"><caption>Trial balance of the quarter&#8217;s payments</caption>
          <thead><tr><th scope="col">Account</th><th scope="col" class="num">Debit</th><th scope="col" class="num">Credit</th></tr></thead>
          <tbody>{rows}</tbody>
          <tfoot><tr><th scope="row">Total</th><td class="num" data-h="Debit">{money(f["D"])}</td><td class="num" data-h="Credit">{money(f["C"])}</td></tr></tfoot>
        </table>'''


def _tests(f):
    d, ex, a, J = f["d"], f["ex"], f["a"], f["J"]
    k, N = len(f["sample"]), f["N"]
    dial = case_dial(f)
    srows = []
    for r in f["sample"]:
        bad = r["booked"] != r["belongs"]
        srows.append(
            f'<tr{" class=\"open\"" if bad else ""}><th scope="row" data-h="Entry">{esc(r["ref"])} <span class="why">{esc(_date(r["day"]))}</span></th>'
            f'<td data-h="Document">{esc(r["vendor"])} <span class="why">{esc(r["doc"])} {esc(r["docref"])}: {esc(r["item"])}</span></td>'
            f'<td data-h="Booked to">{esc(_acct(f, r["booked"]))}</td>'
            f'<td data-h="Belongs in">{esc(_acct(f, r["belongs"]))}</td>'
            f'<td class="num" data-h="Amount">{money(r["cents"])}</td>'
            f'<td data-h="Agrees">{"No" if bad else "Yes"}</td></tr>')
    sup, eq = esc(f["accts"][ex["booked"]]), esc(f["accts"][ex["belongs"]])
    return f'''<h2 class="tests-h">Three tests, in order</h2>
    <ol class="tests">
      <li class="pass"><p><b>Does it balance?</b> <span class="verdict">yes</span></p>
        <p>Each of the {N} entries debits one account and credits {esc(f["accts"][d["bank"]["code"]])} for the same amount, and the trial balance is {money(f["D"] - f["C"])}. That says the entries were recorded in pairs. It says nothing about whether each debit went to the right account.</p>
        {_tb_table(f)}
      </li>
      <li class="fail"><p><b>Does a sample agree with its documents?</b> <span class="verdict">no</span></p>
        <p>The quarter&#8217;s payments total {money(f["T"])}. The sample takes {len(f["points"])} picks, one every {money(J)}, from a start at {money(f["start"])} drawn from the seed. Every dollar has the same chance of being picked, so an entry&#8217;s chance is its amount over {money(J)}: large entries are likely to be picked and small ones are not. The picks landed in {k} entries, and each was read against its document.</p>
        <figure class="fig fig-dial">
          {dial}
          <figcaption id="strip-cap">The same {N} entries, laid end to end and wrapped round a dial whose full turn is {money(J)}. Each ring is one interval, and the needle takes the entry it crosses in every ring: the entries in blue. The needle stands at {money(f["start"])}, the start the case drew. Turn it by its handle or the slider, or with the arrow keys, and you draw another sample.</figcaption>
        </figure>
        <table class="t t-sample"><caption>The {k} picked entries against their documents</caption>
          <thead><tr><th scope="col">Entry</th><th scope="col">Document</th><th scope="col">Booked to</th><th scope="col">Belongs in</th><th scope="col" class="num">Amount</th><th scope="col">Agrees</th></tr></thead>
          <tbody>{"".join(srows)}</tbody>
        </table>
      </li>
      <li class="fail"><p><b>What is the exception?</b> <span class="verdict">{esc(ex["ref"])}</span></p>
        <p>{esc(ex["ref"])}, {esc(_date(ex["day"]))}: {_poss(ex["vendor"])} {esc(ex["doc"].lower())} {esc(ex["docref"])} is for {esc(_art(ex["item"]))}, {money(a)}. It was booked to {sup}. {_poss(d["entity"])} policy is that {esc(d["policy"]["text"])}, so it belongs in {eq}. The entry balances. It is in the wrong account.</p>
        <p>This start caught it. At {money(a)} against an interval of {money(J)}, {f["chance"]} starts in 100 would pick it, and the other {100 - f["chance"]} would pass it by and find nothing wrong. The sample read {k} of the {N} entries against their documents; the other {N - k} were not read, so one wrong entry in the sample is a reason to look further, not a count of how many there are.</p>
      </li>
    </ol>'''


def _reclass(f):
    d, ex, a = f["d"], f["ex"], f["a"]
    by = {x["code"]: x["dr"] - x["cr"] for x in f["tb"]}
    bank = d["bank"]["code"]
    rows = []
    for code, adj in ((ex["belongs"], a), (ex["booked"], -a), (bank, 0)):
        was = by.get(code, 0)
        rows.append(f'<tr><th scope="row" data-h="Account">{esc(_acct(f, code))}</th>'
                    f'<td class="num" data-h="As booked">{money(was)}</td>'
                    f'<td class="num" data-h="Adjustment">{money(adj, signed=True) if adj else money(0)}</td>'
                    f'<td class="num" data-h="Proposed">{money(was + adj)}</td></tr>')
    tot = sum(by.values())
    return f'''<h2 class="tests-h">The proposed adjustment</h2>
    <table class="t t-je"><caption>Reclassify {esc(ex["ref"])}</caption>
      <thead><tr><th scope="col">Account</th><th scope="col" class="num">Debit</th><th scope="col" class="num">Credit</th></tr></thead>
      <tbody><tr><th scope="row" data-h="Account">{esc(_acct(f, ex["belongs"]))}</th><td class="num" data-h="Debit">{money(a)}</td><td class="num" data-h="Credit"></td></tr>
      <tr><th scope="row" data-h="Account">{esc(_acct(f, ex["booked"]))}</th><td class="num" data-h="Debit"></td><td class="num" data-h="Credit">{money(a)}</td></tr></tbody>
    </table>
    <table class="t t-eff"><caption>Balances from the quarter&#8217;s payments, net debit, with credits shown as negative</caption>
      <thead><tr><th scope="col">Account</th><th scope="col" class="num">As booked</th><th scope="col" class="num">Adjustment</th><th scope="col" class="num">Proposed</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
      <tfoot><tr><th scope="row">Trial balance</th><td class="num" data-h="As booked">{money(tot)}</td><td class="num" data-h="Adjustment">{money(0)}</td><td class="num" data-h="Proposed">{money(tot)}</td></tr></tfoot>
    </table>'''


def _journal(f):
    rows = "".join(
        f'<tr><td data-h="Entry">{esc(r["ref"])}</td><td data-h="Date">{esc(_date(r["day"]))}</td>'
        f'<td data-h="Vendor">{esc(r["vendor"])}</td><td data-h="Debit">{esc(r["booked"])}</td>'
        f'<td class="num" data-h="Amount">{money(r["cents"])}</td></tr>' for r in f["rows"])
    return f'''<details class="papers" id="papers">
  <summary>The journal: {f["N"]} entries</summary>
  <p class="pnote">Each entry debits the account shown and credits {esc(_acct(f, f["d"]["bank"]["code"]))}.</p>
  <div class="jscroll"><table class="t t-j"><caption>The quarter&#8217;s payments, in date order</caption>
    <thead><tr><th scope="col">Entry</th><th scope="col">Date</th><th scope="col">Vendor</th><th scope="col">Debit</th><th scope="col" class="num">Amount</th></tr></thead>
    <tbody>{rows}</tbody>
    <tfoot><tr><th scope="row" colspan="4">Total</th><td class="num" data-h="Total">{money(f["T"])}</td></tr></tfoot>
  </table></div>
</details>'''


def _outcomes(f):
    return {(m, li): _outcome(f, m, li) for m, _n in MARKS for li in range(len(f["lines"]))}



def _home_part(name):
    """A drawing's part from build/home/, without the note that says only the
    home page loads it, so the case is standalone and its dial is Home's."""
    with open(os.path.join(ROOT, "build", "home", name), encoding="utf-8") as fh:
        text = fh.read().strip("\n")
    return re.sub(r"\A/\* =+\n.*?=+ \*/\n+", "", text, flags=re.S)


def _home_css():
    """The dial's styles, less the few that lay out Home's own section."""
    dial = "\n".join(l for l in _home_part("20-dial.css").split("\n") if not l.startswith(".second"))
    return "/* ---- the sampling dial, from build/home/ ---- */\n" + _home_part("00-hand.css") + "\n" + dial


def region(d=None):
    """The generated region of the page, exactly as check 49 expects it."""
    f = facts(d)
    d = f["d"]
    outs = _outcomes(f)
    tpl = "".join(
        f'\n<template id="out-{m}-{li}"><h2 class="out-h" id="outcome" tabindex="-1">{esc(h)}</h2><p class="out-p">{p}</p></template>'
        f'\n<template id="alt-{m}-{li}"><li data-m="{m}"><h3>{esc(h)}</h3><p>{p}</p></li></template>'
        for (m, li), (h, p) in sorted(outs.items()))
    opts = "".join(
        f'<label class="lopt"><input type="radio" name="line" value="{i}"> {money(x)}</label>'
        for i, x in enumerate(f["lines"]))
    zero = money(f["D"] - f["C"])
    names = json.dumps({m: n for m, n in MARKS}, separators=(",", ":"))
    return f'''{START}
<main id="main" class="case">
  <div class="first">
    <header class="lead">
      <p class="kicker">Audit case &#183; a fictional journal</p>
      <h1>Would you pass the journal?</h1>
      <p class="tie">{esc(d["entity"])}, a fictional business: {f["N"]} payments in {esc(d["period"]["label"])}, each a debit to an expense or asset account and a credit to {esc(f["accts"][d["bank"]["code"]])}. The business, its vendors, its entries and its documents are fictional.</p>
    </header>
    <section class="totals" aria-label="The trial balance">
      <p><span class="tl">Trial balance, difference</span><strong>{zero}</strong><span class="tn">Debits {money(f["D"])} &#183; credits {money(f["C"])}</span></p>
      <p class="prep">Every entry balances. The preparer recommends a pass.</p>
{journal_wings.figure(f["rows"], f["accts"])}
    </section>
    <section class="marking" id="mark" aria-labelledby="mark-h">
      <h2 id="mark-h">Mark the journal</h2>
      <p class="ask" id="ask">No test is shown until you choose.</p>
      <p class="inspect"><a href="#papers" id="inspect">Inspect the {f["N"]} entries</a></p>
      <div class="marks" id="marks" role="group" aria-labelledby="mark-h" hidden>
        <button type="button" data-mark="pass"><b>Pass</b><span>The trial balance agrees.</span></button>
        <button type="button" data-mark="hold"><b>Hold</b><span>Keep the file open.</span></button>
        <button type="button" data-mark="propose"><b>Propose an adjustment</b><span>Book a correcting entry.</span></button>
      </div>
      <p class="kept" id="kept" hidden></p>
      <p class="kept-do" id="kept-do" hidden><button type="button" id="clear">Clear my mark</button></p>
      <noscript><p class="ask">Marking needs a browser that runs scripts. The journal below is all there is to go on.</p></noscript>
    </section>
  </div>
  <p class="whycase">Why this case: it stages a test an audit co-op is asked to run, checking journal entries against the documents behind them.</p>
  {_journal(f)}
  <section class="after" id="after" aria-live="polite"></section>
  <p class="src">Every amount on this page is computed from one fixed seed, never typed. Your mark and your line are kept in this browser only.</p>
</main>{tpl}
<template id="line"><fieldset class="line" id="line-set"><legend>Your line for amounts too small to pursue</legend>
    <div class="lopts">{opts}</div>
    <p class="lnote">The exception is {money(f["a"])}. Change the line and the outcomes above and below are rewritten for it.</p></fieldset></template>
<template id="tests">{_tests(f)}
    {_reclass(f)}
    <h2 class="tests-h">The other two marks</h2>
    <ul class="alts" id="alts"></ul></template>
<script>
(function(){{
  var K="{STORE}", names={names}, L={len(f["lines"])}, DEF={d["line_default"]};
  var marks=document.getElementById("marks"), kept=document.getElementById("kept"),
      keptDo=document.getElementById("kept-do"), ask=document.getElementById("ask"), after=document.getElementById("after");
  function read(){{ try{{ var v=JSON.parse(localStorage.getItem(K)||"null"); if(!v||!names[v.m]) return null;
    if(!(v.l>=0&&v.l<L)) v.l=DEF; return v; }}catch(e){{ return null; }} }}
  function save(v){{ try{{ localStorage.setItem(K,JSON.stringify(v)); }}catch(e){{}} }}
  function when(t){{ try{{ return new Date(t).toLocaleString("en-CA",{{dateStyle:"long",timeStyle:"short"}}).replace(/\\.$/,""); }}catch(e){{ return ""; }} }}
  function clone(id){{ return document.getElementById(id).content.cloneNode(true); }}
  function fill(v){{
    var o=document.getElementById("own"), a=document.getElementById("alts");
    o.innerHTML=""; o.appendChild(clone("out-"+v.m+"-"+v.l));
    a.innerHTML="";
    for(var m in names){{ if(m!==v.m) a.appendChild(clone("alt-"+m+"-"+v.l)); }}
  }}
  function show(v, fresh){{
    after.innerHTML="";
    if(!v){{ marks.hidden=ask.hidden=false; kept.hidden=true; keptDo.hidden=true; document.documentElement.removeAttribute("data-mark"); return; }}
    document.documentElement.setAttribute("data-mark", v.m);
    marks.hidden=ask.hidden=true; kept.hidden=false; keptDo.hidden=false;
    var w=when(v.t);
    kept.innerHTML=(fresh?"You marked this journal ":"Welcome back. You marked this journal ")+"<b>"+names[v.m]+"</b>"+(w?" on "+w:"")+".";
    var own=document.createElement("div"); own.id="own"; own.className="own"; after.appendChild(own);
    after.appendChild(clone("line"));
    after.appendChild(clone("tests"));
    var r=after.querySelectorAll('input[name="line"]');
    for(var i=0;i<r.length;i++){{ r[i].checked=(+r[i].value===v.l); }}
    after.querySelector(".line").addEventListener("change",function(e){{
      if(e.target.name!=="line") return; v.l=+e.target.value; save(v); fill(v);
    }});
    fill(v);
    var cased=after.querySelector(".dl-case");
    if(cased&&window.dial) window.dial.mount(cased,false);
    if(fresh){{ var h=document.getElementById("outcome"); if(h){{ h.focus({{preventScroll:true}}); h.scrollIntoView({{block:"nearest"}}); }} }}
  }}
  marks.addEventListener("click",function(e){{
    var b=e.target.closest("button[data-mark]"); if(!b) return;
    var p=read(), v={{m:b.getAttribute("data-mark"),t:Date.now(),l:p?p.l:DEF}};
    save(v); show(v,true);
  }});
  document.getElementById("clear").addEventListener("click",function(){{
    try{{ localStorage.removeItem(K); }}catch(err){{}}
    show(null,false);
    var first=marks.querySelector("button"); if(first) first.focus();
  }});
  var inspect=document.getElementById("inspect");
  if(inspect) inspect.addEventListener("click",function(e){{
    var d=document.getElementById("papers"); if(!d) return;
    e.preventDefault(); d.open=true; d.scrollIntoView({{block:"start"}});
    var sm=d.querySelector("summary"); if(sm) sm.focus({{preventScroll:true}});
  }});
  show(read(),false);
}})();
</script>
<script>
{_home_part('00-hand.js')}
{_home_part('20-dial.js')}
</script>
<script>
{journal_wings.SCRIPT}</script>
{END}'''


CSS = r"""
@font-face{font-family:"InterVar";font-style:normal;font-weight:100 900;font-display:swap;src:url("InterVariable-sub.woff2") format("woff2")}
:root{
  color-scheme:light;
  --paper:#faf9f6;--panel:#f2f0e9;--panel-2:#ebe8df;
  --ink:#16150f;--ink-2:#55524a;--ink-3:#66635a;
  --rule:#ddd9cf;--rule-strong:#bfb9aa;--edge:#8a847c;
  --accent:#14509b;--doubt:#8a6200;
  --meta-size:1rem;--meta-track:0em;--meta-weight:500;
}
@media (prefers-color-scheme:dark){
  :root:where(:not([data-theme="light"])){
    color-scheme:dark;
    --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
    --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
    --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
    --accent:#8fb6ee;--doubt:#e6c067;
  }
}
:root[data-theme="dark"]{
  color-scheme:dark;
  --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
  --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
  --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
  --accent:#8fb6ee;--doubt:#e6c067;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
/* the page grows with the site on a wide screen, by the site's own rule */
@media (min-width:100rem){html{font-size:clamp(100%,min(.5rem + .5vw,1.76svh),125%)}}
body{margin:0;background:var(--paper);color:var(--ink);
  font:400 1rem/1.55 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  font-feature-settings:"cv11","ss01";-webkit-font-smoothing:antialiased}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
a{color:var(--accent)}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.88em;overflow-wrap:anywhere}
.case{max-width:82rem;margin:0 auto;padding:clamp(1.9rem,4.4vw,3.4rem) clamp(1.25rem,4vw,3rem) 4rem}
.first{display:grid;gap:1.4rem 0;min-width:0}
.kicker,.tl,.tn,.ask,caption,.verdict,.papers summary,.line legend{font-size:var(--meta-size);letter-spacing:var(--meta-track);
  text-transform:none;font-weight:var(--meta-weight);color:var(--ink-3)}
.kicker{margin:0;font-size:.95rem;font-weight:480}
h1{margin:.7rem 0 0;font-family:"SourceSerif4","Iowan Old Style",Georgia,serif;font-size:clamp(2.5rem,5.4vw,4.9rem);line-height:1.02;letter-spacing:-.028em;font-weight:400}
.tie{margin:1.2rem 0 0;max-width:38rem;font-size:1.06rem;line-height:1.5;color:var(--ink-2)}
.totals{display:grid;grid-template-columns:minmax(0,1fr);gap:.8rem;min-width:0;margin:0}
.totals p{margin:0;display:grid;gap:.15rem;padding-top:.6rem;border-top:1px solid var(--rule)}
.totals strong{font-size:clamp(2.3rem,7.2vw,4.4rem);line-height:.95;font-family:"SourceSerif4","Iowan Old Style",Georgia,serif;font-weight:400;letter-spacing:-.032em;
  font-variant-numeric:lining-nums;color:var(--ink);white-space:nowrap}
.totals .tn{text-transform:none;letter-spacing:0;font-size:.86rem;font-variant-numeric:tabular-nums}
.totals .prep{border-top:0;padding-top:0;font-size:1.06rem;font-weight:560;color:var(--ink)}
.marking h2{margin:0;font-size:1.2rem;font-weight:600;letter-spacing:-.01em}
.ask{margin:.3rem 0 0}
.marks{display:grid;grid-template-columns:minmax(0,1fr);gap:.5rem;margin-top:.8rem;max-width:36rem}
.marks button{display:grid;grid-template-columns:minmax(0,1fr);align-content:start;gap:.1rem;
  min-height:48px;padding:.55rem .9rem;text-align:left;cursor:pointer;
  font:inherit;color:var(--ink);background:transparent;border:1px solid var(--edge);border-radius:0}
.marks button b{font-size:1.02rem;font-weight:600}
.marks button span{color:var(--ink-2);font-size:.9rem}
.marks button:hover{background:var(--panel)}
.marks[hidden],.kept[hidden],.kept-do[hidden]{display:none}
.kept{margin:.9rem 0 0;max-width:36rem;padding:.8rem 0 0;border-top:1px solid var(--ink);font-size:1rem}
.kept-do{margin:.55rem 0 0}
.kept-do button{min-height:44px;padding:0 .85rem;font:inherit;font-size:.88rem;color:var(--ink);
  background:transparent;border:1px solid var(--edge);border-radius:0;cursor:pointer}
.whycase{margin:2rem 0 0;max-width:40rem;font-size:.92rem;color:var(--ink-2)}
.papers{margin:1.2rem 0 0;border-top:1px solid var(--rule);padding-top:.4rem}
.papers summary{cursor:pointer;min-height:44px;display:flex;align-items:center;color:var(--ink-2)}
.papers summary::before{content:"";width:.42em;height:.42em;margin:0 .7em 0 .1em;border:solid currentColor;
  border-width:0 2px 2px 0;transform:rotate(-45deg);flex:none}
.papers[open] summary::before{transform:rotate(45deg)}
.papers summary:hover{color:var(--ink)}
.pnote{margin:.2rem 0 .8rem;font-size:.9rem;color:var(--ink-2)}
.jscroll{max-height:28rem;overflow-y:auto;overflow-x:hidden;border-bottom:1px solid var(--rule)}
.t{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.92rem}
.t caption{text-align:left;padding:0 0 .45rem}
.t th,.t td{padding:.42rem .5rem .42rem 0;border-top:1px solid var(--rule);text-align:left;vertical-align:baseline}
.t thead th{font-size:.8rem;font-weight:620;color:var(--ink-2);border-top:0;border-bottom:1px solid var(--ink)}
.t tbody th{font-weight:560}
.t-sample tbody th{white-space:nowrap}
.t tfoot th,.t tfoot td{border-top:1px solid var(--ink);font-weight:600}
.t .num{text-align:right;white-space:nowrap}
.why{display:block;font-size:.8rem;font-weight:500;color:var(--ink-3)}
.t tr.open th,.t tr.open td{color:var(--doubt)}
.t tr.open .why{color:var(--doubt)}
.after:empty{display:none}
.after{margin-top:2rem;border-top:1px solid var(--ink);padding-top:1.1rem;display:grid;gap:1rem;max-width:56rem;min-width:0}
.own{display:grid;gap:.6rem}
.out-h{margin:0;font-family:"SourceSerif4","Iowan Old Style",Georgia,serif;font-size:clamp(1.8rem,3.4vw,2.6rem);line-height:1.1;letter-spacing:-.022em;font-weight:400}
/* after a mark the page moves only as far as it must to show this heading, so
   the drawing, where the mark is seen to act, stays on the screen */
.out-h{scroll-margin-bottom:5rem}
.out-p{margin:0;max-width:40rem;font-size:1.04rem;line-height:1.55}
.line{margin:0;padding:.7rem .9rem .8rem;border:1px solid var(--edge);border-radius:0;max-width:40rem;min-width:0}
.line legend{padding:0 .3rem}
.lopts{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;margin-top:.2rem}
.lopt{display:inline-flex;align-items:center;gap:.45rem;min-height:44px;font-variant-numeric:tabular-nums;cursor:pointer}
.lopt input{width:1.1rem;height:1.1rem;margin:0;accent-color:var(--ink)}
.lnote{margin:.2rem 0 0;font-size:.9rem;color:var(--ink-2)}
.tests-h{margin:1.2rem 0 0;font-size:1.12rem;font-weight:600}
.tests{list-style:none;margin:0;padding:0;display:grid;gap:1.1rem;min-width:0}
.tests li{border-top:1px solid var(--rule);padding-top:.55rem;min-width:0}
.tests li p{margin:0 0 .5rem;max-width:40rem}
.tests li p:first-child{display:flex;flex-wrap:wrap;gap:.2rem .7rem;align-items:baseline}
.tests b{font-weight:600}
/* what is wrong is gold here and in the drawing; what holds is plain ink */
.fail .verdict{color:var(--doubt)}
.fig{margin:.8rem 0 1rem;max-width:40rem}
.fig figcaption{margin-top:.5rem;font-size:.86rem;color:var(--ink-2)}
.t-je,.t-eff{max-width:40rem}
.alts{list-style:none;margin:0;padding:0;display:grid;gap:.9rem;max-width:40rem}
.alts li{border-top:1px solid var(--rule);padding-top:.55rem}
.alts h3{margin:0 0 .2rem;font-size:1rem;font-weight:600}
.alts p{margin:0;color:var(--ink-2)}
.src{margin:2.4rem 0 0;max-width:40rem;font-size:.88rem;color:var(--ink-2)}
@media (min-width:48rem){
  .marks{grid-template-columns:repeat(3,minmax(0,1fr))}
}
@media (min-width:64rem){
  .first{grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);column-gap:clamp(2.5rem,5vw,5rem);align-items:start}
  .lead{grid-column:1;grid-row:1}
  .marking{grid-column:1;grid-row:2}
  .totals{grid-column:2;grid-row:1 / span 2;align-self:start;margin-top:1.6rem}
}
/* below 40rem the wide tables stack: the first cell on its own line, then
   each figure under its own label */
@media (max-width:40rem){
  .t-sample thead,.t-eff thead,.t-j thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
  .t-sample tr,.t-eff tr,.t-j tr{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:.6rem;
    border-top:1px solid var(--rule);padding:.45rem 0}
  .t-sample tr{grid-template-columns:minmax(0,1fr) 5.4rem 4.6rem;column-gap:.6rem}
  .t-sample td[data-h="Amount"],.t-sample td[data-h="Agrees"]{text-align:right}
  .t-sample tbody th{grid-column:1;grid-row:1}
  .t-sample td[data-h="Amount"]{grid-column:2;grid-row:1}
  .t-sample td[data-h="Agrees"]{grid-column:3;grid-row:1}
  .t-sample td[data-h="Booked to"]{grid-column:1}
  .t-sample td[data-h="Belongs in"]{grid-column:2 / -1}
  .t-eff tr{grid-template-columns:repeat(3,minmax(0,1fr))}
  .t-sample th,.t-sample td,.t-eff th,.t-eff td,.t-j td,.t-j th{border:0;padding:.1rem 0;min-width:0}
  .t-sample td[data-h="Document"],.t-eff tbody th,.t-eff tfoot th,.t-j tfoot th{grid-column:1 / -1}
  .t-sample td[data-h="Booked to"]::before,.t-sample td[data-h="Belongs in"]::before,.t-eff td::before,.t-j td::before{content:attr(data-h);display:block;font-size:.7rem;
    letter-spacing:.06em;text-transform:none;color:var(--ink-3);font-weight:560;white-space:normal}
  .t-eff tfoot tr,.t-j tfoot tr{border-top:1px solid var(--ink)}
  .t-sample td[data-h="Agrees"]::before{content:"Agrees ";color:var(--ink-3);font-size:.8rem}
  .t-sample td[data-h="Document"]{font-size:.88rem}
  .t-eff .num,.t-j .num{text-align:left}
  .t-j tr{grid-template-columns:repeat(3,minmax(0,1fr))}
  .t-j td[data-h="Vendor"]{grid-column:span 2}
}
@media print{.marks,.kept-do,.papers summary{display:none}.papers{display:block}.jscroll{max-height:none;overflow:visible}}

""" + _home_css() + """
/* in the case it names the payments, listed under the dial in columns */
.dl-case{margin:1.2rem 0 .4rem;--serif:"SourceSerif4","Iowan Old Style",Georgia,serif}
.dl-case .dl-face{width:min(100% - 1rem,32rem)}
.dl-case-odd{margin:0 0 1rem;font-size:1.02rem;line-height:1.5;color:var(--ink)}
.dl-case-h{margin:0 0 .35rem;font-weight:600;font-size:.95rem;color:var(--ink)}
.dl-picks{margin:0;padding:0;list-style:none;font-size:.9rem;line-height:1.75;color:var(--ink-2);font-variant-numeric:tabular-nums}
.dl-picks li{margin:0;padding:0;border:0;break-inside:avoid}
.dl-picks li.odd{color:var(--doubt);font-weight:600}
.dl-case-odd .nb{white-space:nowrap}
.fig-dial figcaption{margin-top:1rem}
.inspect{margin:.2rem 0 .9rem}
@media (min-width:40rem){.dl-picks{columns:2;column-gap:2rem}}
@media (min-width:64rem){
  .dl-case{grid-template-columns:minmax(0,1.25fr) minmax(13rem,.75fr);grid-template-rows:auto auto;column-gap:2.4rem}
  .dl-case .dl-face{grid-column:1;grid-row:1;justify-self:start;margin:0;width:calc(100% - 1rem)}
  .dl-case .dl-say{grid-column:2;grid-row:1;align-self:center}
  .dl-case .dl-list{grid-column:1/-1}
}
""" + journal_wings.CSS


def page(d=None):
    return f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Would you pass the journal?</title>
<style>{CSS}</style>
</head>
<body>
{region(d)}
</body>
</html>
'''


def write():
    """Rewrite the region in place, or write the page whole if it is new.
    Returns True when the file changed."""
    new_region = region()
    if os.path.exists(OUT):
        s = open(OUT, encoding="utf-8").read()
        i, j = s.find(START), s.find(END)
        if i < 0 or j < 0:
            raise SystemExit("journal_case: %s has lost its %s markers" % (PAGE, START))
        out = s[:i] + new_region + s[j + len(END):]
        # the stylesheet is the module's too
        out = re.sub(r"<style>\n@font-face\{font-family:\"InterVar\".*?</style>", lambda m: "<style>" + CSS + "</style>",
                     out, count=1, flags=re.S)
    else:
        s, out = None, page()
    if out != s:
        open(OUT, "w", encoding="utf-8").write(out)
        return True
    return False


def stale():
    """What check 49 asks: is the page's region the one this content produces?"""
    if not os.path.exists(OUT):
        return "the page does not exist"
    s = open(OUT, encoding="utf-8").read()
    i, j = s.find(START), s.find(END)
    if i < 0 or j < 0:
        return "the page has lost its generated region"
    if s[i:j + len(END)] != region():
        return "the page differs from what content/journal-case.json computes; run python3 build/journal_case.py"
    if ("<style>" + CSS + "</style>") not in s:
        return "the page's stylesheet differs from build/journal_case.py"
    return ""


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if write() else "already current"))
