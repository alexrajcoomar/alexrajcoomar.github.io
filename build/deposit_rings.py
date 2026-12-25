# -*- coding: utf-8 -*-
"""Draw the deposits as growth rings on afm321-baby-us-investing.html.

One ring is a year of $700 deposits, oldest at the centre; the angle is the
month; AREA is what that month's $700 was worth on 30 September 2026. The
monthly results are read from the team's workbook, which the page already
offers for download; no price is copied out of it. Standard library only, no
random numbers, the same bytes every run.

The page is written by hand. This module owns only what stands between
<!--__rings--> and <!--/__rings-->: the figure, its style and its script.
Check 72 in build/build_site.py renders that region again, refuses the build
when the page differs, and measures the drawn curves against the workbook.

    months()     nine options, each 249 monthly results in cents
    figure(m)    the <figure>: drawing, list, words and monthly results
    rings(m)     the <svg> alone

Run:  python3 build/deposit_rings.py
"""
import datetime, html, json, math, os, re, zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "afm321-baby-us-investing.html"
START, END = "<!--__rings-->", "<!--/__rings-->"

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December")
# key, sheet, short name (in the list), name in a sentence
_OPTIONS = (
    ("swppx", "SWPPX", "S&P 500 index fund", "the index fund"),
    ("gs", "GS", "Goldman Sachs", "Goldman Sachs"),
    ("vtrs", "VTRS", "Mylan / Viatris", "Mylan, then Viatris"),
    ("hog", "HOG", "Harley-Davidson", "Harley-Davidson"),
    ("apc", "APC-EMR", "APC, then Emerson", "APC, then Emerson"),
    ("lxk", "LXK-HPQ", "Lexmark, then HP Inc.", "Lexmark, then HP Inc."),
    ("msft", "MSFT", "Microsoft", "Microsoft"),
    ("cost", "COST", "Costco", "Costco"),
    ("seven", None, "Seven-stock portfolio", "the seven-stock portfolio"),
)
_N = 249                      # January 2006 to September 2026


def _sheets(path, names):
    """{name: [ {column: value} per row ]}, cached values only, standard library."""
    out = {}
    with zipfile.ZipFile(path) as z:
        book = ET.fromstring(z.read("xl/workbook.xml"))
        target = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        shared = ["".join(t.text or "" for t in si.iter(_NS + "t"))
                  for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(_NS + "si")]
        for s in book.find(_NS + "sheets"):
            if s.get("name") not in names:
                continue
            t = target[s.get(_RNS + "id")].lstrip("/")
            rows = []
            for row in ET.fromstring(z.read(t if t.startswith("xl/") else "xl/" + t)).iter(_NS + "row"):
                cells = {}
                for c in row.findall(_NS + "c"):
                    v = c.find(_NS + "v")
                    if v is None:
                        continue
                    kind = c.get("t")
                    cells[re.match("[A-Z]+", c.get("r")).group()] = (
                        shared[int(v.text)] if kind == "s" else v.text if kind in ("str", "e") else float(v.text))
                rows.append(cells)
            out[s.get("name")] = rows
    return out


def _worths(sheet, rows):
    """What each month's $700 was worth on 30 September 2026, in dollars."""
    if sheet in ("APC-EMR", "LXK-HPQ"):       # a takeover: cash per share went into the buyer
        cash = next(r["E"] for r in rows if str(r.get("A", "")).startswith("Cash paid"))
        dep = [r for r in rows if r.get("H") == 700]
        take = next(i for i, r in enumerate(dep) if " to " in str(r.get("B")))
        end, factor = dep[-1]["D"], cash / dep[take]["D"]
        return [r["I"] * (factor if i <= take else 1) * end for i, r in enumerate(dep)], dep
    dep = [r for r in rows if r.get("G") == 700]
    return [r["H"] * dep[-1]["C"] for r in dep], dep


def months(path=None):
    """Read the team's workbook. Returns the nine options, the index fund first:
    {key, label, name, total (cents), cells [249 cents, January 2006 onward]}.
    Monthly results only: no price is returned."""
    if path is None:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "afm321-baby-us-investing.xlsx")
    book = _sheets(path, [o[1] for o in _OPTIONS if o[1]])
    exact, out = {}, []
    for key, sheet, label, name in _OPTIONS:
        if sheet:
            v, dep = _worths(sheet, book[sheet])
            first = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(dep[0]["A"]))
            if len(v) != _N or (first.year, first.month) != (2006, 1):
                raise ValueError("rings: %s does not run January 2006 to September 2026" % sheet)
        else:                                  # $100 a month in each of the seven stocks
            v = [sum(exact[k][i] for k in exact if k != "swppx") / 7 for i in range(_N)]
        exact[key] = v
        out.append({"key": key, "label": label, "name": name,
                    "total": int(math.floor(sum(v) * 100 + 0.5)),
                    "cells": [int(math.floor(x * 100 + 0.5)) for x in v]})
    return out


# ------------------------------------------------------------------ geometry
# Angle is the month, clockwise from 12 o'clock; a ring is a year; AREA is
# dollars. Outward from the centre, r^2 is the dollars so far in that
# direction, so the area between two ring edges over a month is that month's
# worth. Between months the dollars pass along the derivative of a cubic spline
# of their running total, which keeps every month's area exact.
_W = 1000                     # half pixels: a 500 px square
_C = 500
_R = 476                      # the widest the bark may be
_DT = math.pi / 6
_FINE = 50000                 # cents between fine lines


def _slopes(d, periodic):
    n = len(d)
    if periodic:
        m = [(d[k - 1] + d[k]) / 2 for k in range(n)]
        for _ in range(40):
            for k in range(n):
                m[k] = (3 * (d[k - 1] + d[k]) - m[k - 1] - m[(k + 1) % n]) / 4
        return m + [m[0]]
    m = [d[0]] + [(d[k - 1] + d[k]) / 2 for k in range(1, n)] + [d[n - 1]]
    for _ in range(40):
        m[0] = (3 * d[0] - m[1]) / 2
        for k in range(1, n):
            m[k] = (3 * (d[k - 1] + d[k]) - m[k - 1] - m[k + 1]) / 4
        m[n] = (3 * d[n - 1] - m[n - 1]) / 2
    return m


def _poly(d, m0, m1):
    """f(u) = a u^2 + b u + c on a month; its integral over the month is d."""
    return (3 * (m0 + m1) - 6 * d, 6 * d - 4 * m0 - 2 * m1, m0)


def _rings(cells):
    """[year][month] -> (a, b, c): the dollars per month at angle u of that month."""
    out = []
    for y in range(0, len(cells), 12):
        d = cells[y:y + 12]
        full = len(d) == 12
        m = _slopes(d, full)
        p = [_poly(d[k], m[k], m[k + 1]) for k in range(len(d))]
        if any(min(c, a + b + c, _low(a, b, c)) < 0.5 * min(d) for a, b, c in p):
            # a jump too sharp for the spline: take the slopes that cannot overshoot
            m = [2 * d[k - 1] * d[k % len(d)] / (d[k - 1] + d[k % len(d)]) for k in range(len(d) + 1)]
            if not full:
                m[0], m[-1] = d[0], d[-1]
            p = [_poly(d[k], m[k], m[k + 1]) for k in range(len(d))]
        out.append(p)
    return out


def _low(a, b, c):
    if a > 0:
        u = -b / (2 * a)
        if 0 < u < 1:
            return a * u * u + b * u + c
    return min(c, a + b + c)


class _Disc:
    def __init__(self, cells, scale=None):
        self.ring = _rings(cells)
        # running totals by year: total[y][k] is the sum of the polys 0..y on month k
        acc, self.total = [(0.0, 0.0, 0.0)] * 12, []
        for p in self.ring:
            acc = [tuple(x + z for x, z in zip(acc[k], p[k])) if k < len(p) else acc[k] for k in range(12)]
            self.total.append(acc)
        widest = max(max(_high(*q) for q in year) for year in self.total)
        fit = _R * _R * _DT / (2 * widest)
        self.s = min(fit, scale) if scale else fit         # units^2 per cent

    def point(self, q, k, u):
        """The point and tangent (per radian) on the curve r^2 = 2 s q(u) / dt."""
        a, b, c = q
        r2 = 2 * self.s * (a * u * u + b * u + c) / _DT
        r = math.sqrt(max(r2, 0))
        dr = 2 * self.s * (2 * a * u + b) / _DT / _DT / (2 * r) if r else 0
        t = (k + u) * _DT
        s, co = math.sin(t), math.cos(t)
        return (_C + r * s, _C - r * co), (dr * s + r * co, -dr * co + r * s)


def _high(a, b, c):
    if a < 0:
        u = -b / (2 * a)
        if 0 < u < 1:
            return a * u * u + b * u + c
    return max(c, a + b + c)


class _Pen:
    """Relative path commands. unit: parts of a viewBox unit kept. The year
    edges carry the areas, so they keep hundredths; the fine lines, whole units."""
    def __init__(self, unit=1):
        self.unit, self.d, self.x, self.y, self.cmd, self.b2 = unit, [], None, None, "", None

    def _n(self, v):
        return int(math.floor(v * self.unit + 0.5))

    def _s(self, n):
        if self.unit == 1:
            return "%d" % n
        t = ("%.2f" % (n / self.unit)).rstrip("0").rstrip(".")
        return t.replace("0.", ".") if t.startswith(("0.", "-0.")) else t

    def arc(self, disc, q, k, u0, u1):
        p0, t0 = disc.point(q, k, u0)
        p1, t1 = disc.point(q, k, u1)
        h = (u1 - u0) * _DT / 3
        near = self.unit if self.unit == 1 else self.unit // 20     # 1 unit, or .05
        x0, y0 = self._n(p0[0]), self._n(p0[1])
        if self.x is None or abs(x0 - self.x) > near or abs(y0 - self.y) > near:
            self.d.append("M%s %s" % (self._s(x0), self._s(y0)))
            self.x, self.y, self.cmd, self.b2 = x0, y0, "", None
        nums = (p0[0] + t0[0] * h, p0[1] + t0[1] * h, p1[0] - t1[0] * h, p1[1] - t1[1] * h, p1[0], p1[1])
        n = [self._n(v) for v in nums]
        rel = [n[i] - (self.x if i % 2 == 0 else self.y) for i in range(6)]
        full = u1 - u0 == 1
        # a whole month after a whole month: the first handle is the last one
        # turned round ("s"), two numbers fewer
        cmd = "c"
        if (full and self.b2 and abs(2 * self.x - self.b2[0] - n[0]) <= near
                and abs(2 * self.y - self.b2[1] - n[1]) <= near):
            cmd, rel = "s", rel[2:]
        self.d.append((" " if self.cmd == cmd else cmd) + " ".join(self._s(v) for v in rel))
        self.cmd, self.b2 = cmd, (n[2], n[3]) if full else None
        self.x, self.y = n[4], n[5]

    def line(self, a, b):
        self.d.append("M%s %sL%s %s" % tuple(self._s(self._n(v)) for v in (a[0], a[1], b[0], b[1])))
        self.x, self.cmd, self.b2 = None, "", None

    def out(self):
        return "".join(self.d).replace(" -", "-")


def _draw(disc, step=_FINE):
    """(ring edges, the unfinished year, fine lines) as three path strings."""
    edge, open_, fine = _Pen(100), _Pen(100), _Pen()
    for y, total in enumerate(disc.total):
        own = disc.ring[y]
        before = disc.total[y - 1] if y else [(0.0, 0.0, 0.0)] * 12
        pen = open_ if len(own) < 12 else edge
        for k in range(len(own)):
            pen.arc(disc, total[k], k, 0, 1)
        if len(own) < 12:                                  # the open year: close its two ends
            open_.line(disc.point(before[0], 0, 0)[0], disc.point(total[0], 0, 0)[0])
            open_.line(disc.point(before[len(own) - 1], len(own) - 1, 1)[0],
                       disc.point(total[len(own) - 1], len(own) - 1, 1)[0])
        level = step
        while level < max(_high(*p) for p in own):
            for k in range(len(own)):
                for u0, u1 in _above(own[k], level):
                    q = before[k]
                    fine.arc(disc, (q[0], q[1], q[2] + level), k, u0, u1)
            level += step
    return edge.out(), open_.out(), fine.out()


def _above(p, level):
    """The stretches of a month where the ring is at least `level` deep."""
    a, b, c = p[0], p[1], p[2] - level
    cuts = [0.0, 1.0]
    if abs(a) > 1e-9:
        disc = b * b - 4 * a * c
        if disc > 0:
            cuts += [u for u in ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)) if 0 < u < 1]
    elif abs(b) > 1e-9 and 0 < -c / b < 1:
        cuts.append(-c / b)
    cuts.sort()
    out = []
    for u0, u1 in zip(cuts, cuts[1:]):
        um = (u0 + u1) / 2
        if a * um * um + b * um + c >= 0 and u1 - u0 > 0.02:
            if out and abs(out[-1][1] - u0) < 1e-9:
                out[-1] = (out[-1][0], u1)
            else:
                out.append((u0, u1))
    return out


# ------------------------------------------------------------------ markup
def _money(cents, whole=False):
    return "${:,}".format(cents // 100) if whole else "${:,}.{:02d}".format(cents // 100, cents % 100)


def _b36(n):
    s = ""
    while True:
        n, r = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
        if not n:
            return s


def _when(i):
    return "%s %d" % (_MONTHS[i % 12], 2006 + i // 12)


def _label(o):
    top = max(range(_N), key=lambda i: o["cells"][i])
    return ("Twenty-one rings, one for each year of $700 monthly deposits in %s, 2006 at the centre to 2026 at the "
            "edge, months clockwise from January at the top. Area is what each month\u2019s $700 was worth on 30 "
            "September 2026, dividends left out: %s in all. The largest month is %s, %s."
            % (o["name"], _money(o["total"]), _when(top), _money(o["cells"][top])))


def rings(months):
    """The still <svg>: the index fund."""
    o = months[0]
    disc = _Disc(o["cells"])
    edge, open_, fine = _draw(disc)
    # the leader for March 2009: from the middle of that cell to the corner
    q, p = disc.total[3][2], disc.total[2][2]
    mid = lambda t: 2 * disc.s * (t[0] * 0.25 + t[1] * 0.5 + t[2]) / _DT
    rr, th = math.sqrt((mid(q) + mid(p)) / 2), 2.5 * _DT
    x, y = int(math.floor(_C + rr * math.sin(th) + 0.5)), int(math.floor(_C - rr * math.cos(th) + 0.5))
    return ('<svg class="rg-svg" viewBox="0 0 %d %d" role="img" aria-label="%s">'
            '<g class="rg-disc"><path class="rg-f" d="%s"/><path class="rg-e" d="%s"/><path class="rg-open" d="%s"/></g>'
            '<path class="rg-halo" d=""/><path class="rg-ref" d=""/><path class="rg-hl" d=""/>'
            '<path class="rg-lead" d="M%d %dL894 100H986"/><circle class="rg-dot" cx="%d" cy="%d" r="5"/></svg>'
            % (_W, _W, html.escape(_label(o)), fine, edge, open_, x, y, x, y))


def figure(months):
    """The whole <figure>, to go between the two marker comments."""
    o = months[0]
    data = [[m["key"], m["label"], m["name"], m["total"], " ".join(_b36(c) for c in m["cells"])] for m in months]
    opts = "".join('<option value="%d">%s</option>' % (i, html.escape(m["label"])) for i, m in enumerate(months))
    return ('<figure class="rg">\n<div class="rg-box">\n%s\n'
            '<div class="rg-label" aria-hidden="true"><b>March 2009</b> <span>%s</span></div>\n'
            '<div class="rg-nine" aria-hidden="true" hidden></div>\n</div>\n'
            '<div class="rg-bar" hidden><label for="rg-option">Show</label> <select id="rg-option">%s'
            '<option value="all">All nine, at one scale</option></select>'
            '<button type="button" class="rg-prev" aria-label="Earlier year">&#8249;</button>'
            '<button type="button" class="rg-next" aria-label="Later year">&#8250;</button></div>\n'
            '<div class="rg-read">$174,300 of deposits, worth %s.</div>\n'
            '<figcaption class="rg-cap">One ring is a year of $700 deposits in <span class="rg-name">%s</span>, '
            'oldest at the centre, January at the top. Area is what each month\u2019s $700 was worth on 30 September '
            '2026, dividends left out. A fine line for each <span class="rg-step">$500</span>; the outer ring, 2026, stops after September.<span class="rg-refnote"></span> Drawn from the monthly tabs of the workbook.</figcaption>\n'
            '<div class="rg-live" aria-live="polite"></div>\n'
            '<script type="application/json" class="rg-data">%s</script>\n</figure>'
            % (rings(months), _money(o["cells"][38]), opts, _money(o["total"]), o["name"],
               json.dumps(data, separators=(",", ":"))))


CSS = r"""/* the rings. Ink for the years, a lighter line for each $500, the one blue
   for the year still open and for the cell being read */
.rg{margin:1.6rem auto 2rem;max-width:30rem;min-width:0;
  --rg-ink:var(--pc-ink,var(--fg));--rg-2:var(--pc-ink-2,var(--muted));--rg-3:var(--pc-ink-3,var(--muted));--rg-blue:var(--pc-accent,var(--accent))}
.rg-box{position:relative}
.rg-svg{display:block;width:100%;height:auto;overflow:visible;fill:none;stroke-linejoin:round;stroke-linecap:round;touch-action:manipulation}
.rg-e{stroke:var(--rg-ink);stroke-width:2.4}
.rg-f{stroke:var(--rg-3);stroke-width:.65;stroke-opacity:.75}
.rg-open{stroke:var(--rg-blue);stroke-width:3.2}
.rg-halo{stroke:var(--pc-paper,var(--bg));stroke-width:8}
.rg-ref{stroke:var(--rg-ink);stroke-width:3;stroke-dasharray:11 9;stroke-linecap:butt}
.rg-hl{fill:var(--rg-blue);fill-opacity:.4;stroke:var(--rg-blue);stroke-width:3}
.rg-lead{stroke:var(--rg-ink);stroke-width:2}
.rg-dot{fill:var(--rg-ink)}
.rg-label{position:absolute;right:1.4%;bottom:90.6%;text-align:right;font-size:.8125rem;line-height:1.25;color:var(--rg-ink);pointer-events:none;white-space:nowrap}
.rg-label b{display:block;font-weight:600}
.rg-label span{display:block;color:var(--rg-3);font-variant-numeric:tabular-nums}
.rg.nine .rg-label{display:none}
.rg-nine div{position:absolute;transform:translateX(-50%);width:32%;text-align:center;font-size:.75rem;line-height:1.25;color:var(--rg-ink)}
.rg-nine b{display:block;font-weight:500}
.rg-nine span{display:block;color:var(--rg-3);font-variant-numeric:tabular-nums}
.rg-bar{display:flex;align-items:center;gap:.5rem;margin:.6rem 0 0;font-size:.875rem;color:var(--rg-3)}
.rg-bar[hidden]{display:none}
.rg-bar select{flex:1;min-width:0;min-height:44px;font:inherit;font-size:.95rem;color:var(--rg-ink);background:var(--pc-paper,var(--bg));border:0;border-bottom:1px solid var(--pc-rule-strong,var(--line));border-radius:0;padding:0 .2rem}
.rg-bar button{width:44px;height:44px;flex:none;padding:0;background:transparent;border:0;color:var(--rg-3);font:inherit;font-size:1.25rem;cursor:pointer}
.rg-bar button:hover{color:var(--rg-ink)}
.rg.nine .rg-bar button{visibility:hidden}
.rg-box:focus-visible,.rg-bar select:focus-visible,.rg-bar button:focus-visible{outline:2px solid var(--rg-blue);outline-offset:2px}
.rg-read{min-height:2.2rem;margin:.35rem 0 0;font-size:.95rem;line-height:1.4;color:var(--rg-ink);font-variant-numeric:tabular-nums}
.rg-read b{font:400 1.45rem/1.2 SourceSerif4,"Source Serif 4",Georgia,serif;font-variant-numeric:lining-nums}
.rg-cap{margin:.35rem 0 0;font-size:.84rem;line-height:1.5;color:var(--rg-2);text-align:left}
.rg-live{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
/* a wide screen has room beside the answer: under the team's names, level with
   the question */
@media (min-width:80rem){
  section[aria-labelledby="answer"]{position:relative}
  .rg{position:absolute;top:0;margin:0;left:calc(100% + 2.5rem);
    width:min(30rem,100vw - 2*(max(0px,(100vw - 82rem)/2) + clamp(1.25rem,4vw,3rem)) - 860px - 2.5rem)}
}
@media print{
  /* its own page: otherwise the four figures above are carried over with it */
  .rg{position:static;width:auto;max-width:4in;margin:0 auto 1rem;break-before:page;break-inside:avoid;--rg-ink:#000;--rg-2:#000;--rg-3:#777;--rg-blue:#000}
  .rg-bar,.rg-hl{display:none}
  .rg-e{stroke-width:1.5}.rg-f{stroke-width:.4}.rg-open{stroke-width:2.8}
}
"""

SCRIPT = r"""// The rings: angle is the month, a ring is a year, AREA is dollars. The still
// for the index fund is written by build/deposit_rings.py; this is the same geometry, for the
// other options and for reading a cell. Monthly results only, never prices.
(function(root){
"use strict";
var MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
var C = 500, R = 476, DT = Math.PI / 6, FINE = 50000, N = 249, SVG = "http://www.w3.org/2000/svg";
function r(v){ return Math.floor(v + 0.5); }
function slopes(d, periodic){
  var n = d.length, m = [], i, k;
  if(periodic){
    for(k = 0; k < n; k++) m[k] = (d[(k + n - 1) % n] + d[k]) / 2;
    for(i = 0; i < 40; i++) for(k = 0; k < n; k++) m[k] = (3 * (d[(k + n - 1) % n] + d[k]) - m[(k + n - 1) % n] - m[(k + 1) % n]) / 4;
    return m.concat([m[0]]);
  }
  m[0] = d[0]; for(k = 1; k < n; k++) m[k] = (d[k - 1] + d[k]) / 2; m[n] = d[n - 1];
  for(i = 0; i < 40; i++){
    m[0] = (3 * d[0] - m[1]) / 2;
    for(k = 1; k < n; k++) m[k] = (3 * (d[k - 1] + d[k]) - m[k - 1] - m[k + 1]) / 4;
    m[n] = (3 * d[n - 1] - m[n - 1]) / 2;
  }
  return m;
}
function poly(d, m0, m1){ return [3 * (m0 + m1) - 6 * d, 6 * d - 4 * m0 - 2 * m1, m0]; }
function at(p, u){ return p[0] * u * u + p[1] * u + p[2]; }
function peak(p, sign){
  var best = sign > 0 ? Math.max(p[2], at(p, 1)) : Math.min(p[2], at(p, 1));
  if(p[0] * sign < 0){ var u = -p[1] / (2 * p[0]); if(u > 0 && u < 1) best = at(p, u); }
  return best;
}
// [year][month] -> the dollars per month across that month's angle
function rings(cells){
  var out = [], y, d, m, p, k, low;
  for(y = 0; y < cells.length; y += 12){
    d = cells.slice(y, y + 12);
    m = slopes(d, d.length === 12);
    p = d.map(function(v, k){ return poly(v, m[k], m[k + 1]); });
    low = 0.5 * Math.min.apply(null, d);
    if(p.some(function(q){ return peak(q, -1) < low; })){
      // a jump too sharp for the spline: take the slopes that cannot overshoot
      m = []; for(k = 0; k <= d.length; k++){ var a = d[(k + d.length - 1) % d.length], b = d[k % d.length]; m[k] = 2 * a * b / (a + b) || 0; }
      if(d.length < 12){ m[0] = d[0]; m[d.length] = d[d.length - 1]; }
      p = d.map(function(v, k){ return poly(v, m[k], m[k + 1]); });
    }
    out.push(p);
  }
  return out;
}
function Disc(cells, scale){
  this.ring = rings(cells);
  var acc = [], k, self = this, widest = 0;
  for(k = 0; k < 12; k++) acc.push([0, 0, 0]);
  this.total = this.ring.map(function(p){
    acc = acc.map(function(q, k){ return k < p.length ? [q[0] + p[k][0], q[1] + p[k][1], q[2] + p[k][2]] : q; });
    acc.forEach(function(q){ widest = Math.max(widest, peak(q, 1)); });
    return acc;
  });
  this.fit = R * R * DT / (2 * widest);
  this.s = scale ? Math.min(this.fit, scale) : this.fit;
}
Disc.prototype.before = function(y){ return y ? this.total[y - 1] : [[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0]]; };
Disc.prototype.radius = function(q, u){ return Math.sqrt(Math.max(0, 2 * this.s * at(q, u) / DT)); };
Disc.prototype.point = function(q, k, u, cx, cy){
  var rad = this.radius(q, u), dr = rad ? 2 * this.s * (2 * q[0] * u + q[1]) / DT / DT / (2 * rad) : 0;
  var t = (k + u) * DT, s = Math.sin(t), c = Math.cos(t);
  return [(cx === undefined ? C : cx) + rad * s, (cy === undefined ? C : cy) - rad * c, dr * s + rad * c, -dr * c + rad * s];
};
// the four points of the curve from u0 to u1 of month k
Disc.prototype.cubic = function(q, k, u0, u1, cx, cy){
  var a = this.point(q, k, u0, cx, cy), b = this.point(q, k, u1, cx, cy), h = (u1 - u0) * DT / 3;
  return [a[0], a[1], a[0] + a[2] * h, a[1] + a[3] * h, b[0] - b[2] * h, b[1] - b[3] * h, b[0], b[1]];
};
// relative path commands. unit: parts of a viewBox unit kept. The year edges
// carry the areas, so they keep hundredths; the fine lines, whole units.
function Pen(unit){ this.u = unit || 1; this.d = []; this.x = null; this.y = null; this.cmd = ""; this.b2 = null; }
Pen.prototype.n = function(v){ return Math.floor(v * this.u + 0.5); };
Pen.prototype.s = function(n){
  if(this.u === 1) return "" + n;
  var t = (n / this.u).toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
  return t.replace(/^(-?)0\./, "$1.");
};
Pen.prototype.arc = function(p, full){
  var u = this.u, near = u === 1 ? 1 : u / 20, self = this, i, n = [], rel = [];
  var x = this.n(p[0]), y = this.n(p[1]);
  if(this.x === null || Math.abs(x - this.x) > near || Math.abs(y - this.y) > near){ this.d.push("M" + this.s(x) + " " + this.s(y)); this.x = x; this.y = y; this.cmd = ""; this.b2 = null; }
  for(i = 2; i < 8; i++){ n.push(this.n(p[i])); rel.push(n[i - 2] - (i % 2 ? this.y : this.x)); }
  // a whole month after a whole month: the first handle is the last one turned round
  var cmd = full && this.b2 && Math.abs(2 * this.x - this.b2[0] - n[0]) <= near && Math.abs(2 * this.y - this.b2[1] - n[1]) <= near ? "s" : "c";
  this.d.push((this.cmd === cmd ? " " : cmd) + (cmd === "s" ? rel.slice(2) : rel).map(function(v){ return self.s(v); }).join(" "));
  this.cmd = cmd; this.b2 = full ? [n[2], n[3]] : null;
  this.x = n[4]; this.y = n[5];
};
Pen.prototype.line = function(a, b){ this.d.push("M" + this.s(this.n(a[0])) + " " + this.s(this.n(a[1])) + "L" + this.s(this.n(b[0])) + " " + this.s(this.n(b[1]))); this.x = null; this.cmd = ""; this.b2 = null; };
Pen.prototype.out = function(){ return this.d.join("").replace(/ -/g, "-"); };
function above(p, level){
  var a = p[0], b = p[1], c = p[2] - level, cuts = [0, 1], out = [], i, d;
  if(Math.abs(a) > 1e-9){ d = b * b - 4 * a * c; if(d > 0) [(-b - Math.sqrt(d)) / (2 * a), (-b + Math.sqrt(d)) / (2 * a)].forEach(function(u){ if(u > 0 && u < 1) cuts.push(u); }); }
  else if(Math.abs(b) > 1e-9 && -c / b > 0 && -c / b < 1) cuts.push(-c / b);
  cuts.sort(function(x, y){ return x - y; });
  for(i = 0; i + 1 < cuts.length; i++){
    var u0 = cuts[i], u1 = cuts[i + 1], um = (u0 + u1) / 2;
    if(a * um * um + b * um + c >= 0 && u1 - u0 > 0.02){
      if(out.length && Math.abs(out[out.length - 1][1] - u0) < 1e-9) out[out.length - 1][1] = u1; else out.push([u0, u1]);
    }
  }
  return out;
}
// {e: ring edges, open: the unfinished year, f: a fine line for each $500}
function draw(disc, step){
  var edge = new Pen(100), open = new Pen(100), fine = new Pen();
  disc.total.forEach(function(total, y){
    var own = disc.ring[y], before = disc.before(y), n = own.length, k, level;
    var pen = n < 12 ? open : edge;
    for(k = 0; k < n; k++) pen.arc(disc.cubic(total[k], k, 0, 1), true);
    if(n < 12){
      open.line(disc.point(before[0], 0, 0), disc.point(total[0], 0, 0));
      open.line(disc.point(before[n - 1], n - 1, 1), disc.point(total[n - 1], n - 1, 1));
    }
    var top = Math.max.apply(null, own.map(function(p){ return peak(p, 1); }));
    for(level = step || FINE; level < top; level += step || FINE)
      for(k = 0; k < n; k++) above(own[k], level).forEach(function(s){
        var q = before[k]; fine.arc(disc.cubic([q[0], q[1], q[2] + level], k, s[0], s[1]), s[1] - s[0] === 1);
      });
  });
  return {e:edge.out(), open:open.out(), f:fine.out()};
}

var API = {Disc:Disc, draw:draw, rings:rings};
if(typeof module !== "undefined" && module.exports){ module.exports = API; return; }

// ------------------------------------------------------------------ the page
var fig = document.querySelector("figure.rg");
if(!fig) return;
var data = JSON.parse(fig.querySelector(".rg-data").textContent).map(function(o){
  return {key:o[0], label:o[1], name:o[2], total:o[3], cells:o[4].split(" ").map(function(v){ return parseInt(v, 36); })};
});
var box = fig.querySelector(".rg-box"), svg = box.querySelector("svg"), read = fig.querySelector(".rg-read"), live = fig.querySelector(".rg-live");
var label = box.querySelector(".rg-label"), nine = box.querySelector(".rg-nine"), bar = fig.querySelector(".rg-bar"), select = bar.querySelector("select");
var cap = fig.querySelector(".rg-cap"), capOne = cap.innerHTML;
var disc = svg.querySelector(".rg-disc"), ref = svg.querySelector(".rg-ref"), halo = svg.querySelector(".rg-halo"), hl = svg.querySelector(".rg-hl"), lead = svg.querySelector(".rg-lead");
var still = matchMedia("(prefers-reduced-motion: reduce)");
var cur = 0, pick = null, D = null, held = false, raf = 0, index = new Disc(data[0].cells);
D = index;
function money(c, whole){ return "$" + (whole ? Math.round(c / 100) : Math.floor(c / 100)).toLocaleString("en-CA") + (whole ? "" : "." + ("0" + c % 100).slice(-2)); }
function when(i){ return MONTHS[i % 12] + " " + (2006 + Math.floor(i / 12)); }
function rest(){ var o = data[cur]; return money(17430000, true) + " of deposits, worth " + money(o.total) + "."; }

// where the label for March 2009 points: the middle of that cell
function mark(d){
  var q = d.total[3][2], in_ = d.total[2][2];
  var rr = Math.sqrt((Math.pow(d.radius(q, 0.5), 2) + Math.pow(d.radius(in_, 0.5), 2)) / 2), t = 2.5 * DT;
  var x = C + rr * Math.sin(t), y = C - rr * Math.cos(t);
  lead.setAttribute("d", "M" + r(x) + " " + r(y) + "L894 86H916");
  lead.nextElementSibling.setAttribute("cx", r(x)); lead.nextElementSibling.setAttribute("cy", r(y));
  label.querySelector("span").textContent = money(data[cur].cells[38]);
}
// when the scale shrinks to fit a bigger pot, $500 lines would close up
function fineStep(d){ var k = index.s / d.s; return k <= 1.05 ? FINE : k <= 2 ? 2 * FINE : 3 * FINE; }
function compare(path){ ref.setAttribute("d", path); halo.setAttribute("d", path); }
function paint(d, o, step){
  var p = draw(d, step);
  disc.querySelector(".rg-f").setAttribute("d", p.f);
  disc.querySelector(".rg-e").setAttribute("d", p.e);
  disc.querySelector(".rg-open").setAttribute("d", p.open);
  // the index fund's size at this scale, to compare by
  if(o){ var rr = Math.sqrt(d.s * data[0].total / Math.PI).toFixed(1); compare("M" + (C - rr) + " " + C + "a" + rr + " " + rr + " 0 1 0 " + 2 * rr + " 0a" + rr + " " + rr + " 0 1 0 " + -2 * rr + " 0"); }
  else compare("");
  mark(d);
}
// ------------------------------------------------------------ all nine
function dotShown(v){ lead.nextElementSibling.style.display = v ? "" : "none"; }
function allNine(){
  var most = Math.max.apply(null, data.map(function(o){ return o.total; }));
  var s = Math.PI * 115 * 115 / most, i, parts = "", words = "";
  data.forEach(function(o, i){
    var d = new Disc(o.cells); d.s = s;
    var cx = 167 + 333 * (i % 3), cy = 128 + 340 * Math.floor(i / 3), pen = new Pen(100);
    [4, 9, 14, 20].forEach(function(y){
      d.total[y].forEach(function(q, k){ if(k < d.ring[y].length || y === 20) pen.arc(d.cubic(q, k, 0, 1, cx, cy), true); });
    });
    parts += '<path class="' + (i ? "rg-e" : "rg-open") + '" d="' + pen.out() + '"/>';
    words += '<div style="left:' + (cx / 10) + '%;top:' + ((cy + 127) / 10) + '%"><b>' + o.label + '</b><span>' + money(o.total, true) + '</span></div>';
  });
  return [parts, words];
}
var nineCap = "Nine ways to put in the same " + money(17430000, true) + ", drawn at one scale: area is what each was worth on 30 September 2026, dividends left out. The lines mark 2010, 2015, 2020 and September 2026. The first is the index fund. Drawn from the monthly tabs of the workbook.";

// ------------------------------------------------------------ choosing
function setView(v, animate){
  cancelAnimationFrame(raf);
  pick = null; held = false; hl.setAttribute("d", "");
  var was = D, from = cur, isNine = v === "all";
  fig.classList.toggle("nine", isNine);
  nine.hidden = !isNine;
  if(isNine){
    var a = allNine(); disc.innerHTML = '<g>' + a[0] + '</g>'; nine.innerHTML = a[1]; compare(""); lead.setAttribute("d", ""); dotShown(false);
    cap.textContent = nineCap; read.textContent = "Choose one option to read its months.";
    cur = -1;
    return;
  }
  var i = +v; cur = i;
  dotShown(true);
  if(!disc.querySelector(".rg-e") || disc.firstElementChild.tagName !== "path") disc.innerHTML = '<path class="rg-f"/><path class="rg-e"/><path class="rg-open"/>';
  if(from === -1){ cap.innerHTML = capOne; was = null; }
  cap.querySelector(".rg-name").textContent = data[i].name;
  cap.querySelector(".rg-refnote").textContent = i ? " The dashed circle is the index fund, at the same scale." : "";
  svg.setAttribute("aria-label", describe(i));
  read.textContent = rest();
  var to = new Disc(data[i].cells, index.s), step = fineStep(to);
  D = to;
  cap.querySelector(".rg-step").textContent = money(step, true);
  if(!animate || still.matches || !was || from < 0){ paint(to, i !== 0, step); return; }
  var a0 = data[from].cells, a1 = data[i].cells, s0 = was.s, t0 = 0;
  raf = requestAnimationFrame(function tick(now){
    if(!t0) t0 = now;
    var f = Math.min(1, (now - t0) / 200), e = f * f * (3 - 2 * f);
    if(f >= 1){ paint(to, i !== 0, step); return; }
    var mid = new Disc(a1.map(function(v, k){ return a0[k] + (v - a0[k]) * e; }));
    mid.s = s0 + (to.s - s0) * e;
    paint(mid, i !== 0, step);
    raf = requestAnimationFrame(tick);
  });
}
function describe(i){
  var o = data[i];
  var top = o.cells.indexOf(Math.max.apply(null, o.cells));
  return "Twenty-one rings, one for each year of $700 monthly deposits in " + o.name + ", 2006 at the centre to 2026 at the edge, months clockwise from January at the top. Area is what each month’s $700 was worth on 30 September 2026, dividends left out: " + money(o.total) + " in all. The largest month is " + when(top) + ", " + money(o.cells[top]) + ".";
}
// ------------------------------------------------------------ reading a cell
function show(i, say){
  pick = i;
  if(i === null){ hl.setAttribute("d", ""); read.textContent = rest(); if(say) live.textContent = ""; return; }
  var y = Math.floor(i / 12), k = i % 12, o = D.total[y][k], p = D.before(y)[k];
  var a = D.cubic(o, k, 0, 1), b = D.cubic(p, k, 0, 1);
  var f = function(n){ return n.toFixed(1); };
  hl.setAttribute("d", "M" + f(a[0]) + " " + f(a[1]) + "C" + [a[2], a[3], a[4], a[5], a[6], a[7]].map(f).join(" ") +
    "L" + f(b[6]) + " " + f(b[7]) + "C" + [b[4], b[5], b[2], b[3], b[0], b[1]].map(f).join(" ") + "Z");
  var v = money(data[cur].cells[i]);
  read.textContent = "";
  var m = document.createElement("span"); m.textContent = when(i) + ": $700 became "; read.appendChild(m);
  var w = document.createElement("b"); w.textContent = v; read.appendChild(w);
  if(say) live.textContent = when(i) + ": $700 became " + v + ".";
}
function locate(ev){
  if(cur < 0) return null;
  var m = svg.getScreenCTM(); if(!m) return null;
  var p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
  var x = p.x - C, y = p.y - C, rad = Math.hypot(x, y), t = (Math.atan2(x, -y) + 2 * Math.PI) % (2 * Math.PI);
  var k = Math.min(11, Math.floor(t / DT)), u = t / DT - k, yr;
  var last = k < 9 ? 20 : 19;
  for(yr = 0; yr <= last; yr++) if(rad <= D.radius(D.total[yr][k], u)) return yr * 12 + k;
  return rad <= D.radius(D.total[last][k], u) + (ev.pointerType === "touch" ? 30 : 12) ? last * 12 + k : null;
}
svg.addEventListener("pointermove", function(ev){ if(held || ev.pointerType === "touch") return; var i = locate(ev); if(i !== null && i !== pick) show(i, false); });
svg.addEventListener("pointerleave", function(ev){ if(!held && ev.pointerType !== "touch") show(null, false); });
svg.addEventListener("click", function(ev){ if(cur < 0) return; var i = locate(ev); held = i !== null; show(i, true); });
function step(by){ if(cur < 0) return; held = true; show(pick === null ? (by > 0 ? 0 : N - 1) : (pick + by + N) % N, true); }
function year(by){
  if(cur < 0) return; held = true;
  if(pick === null){ show(by > 0 ? 0 : N - 1, true); return; }
  var k = pick % 12, y = Math.floor(pick / 12), last = k < 9 ? 20 : 19;
  show(Math.max(0, Math.min(last, y + by)) * 12 + k, true);
}
box.tabIndex = 0;
box.setAttribute("role", "group");
box.setAttribute("aria-label", "Growth rings of the deposits. Left and right arrows change the month, up and down the year, Escape clears.");
box.addEventListener("keydown", function(ev){
  var k = ev.key;
  if(k === "ArrowRight") step(1);
  else if(k === "ArrowLeft") step(-1);
  else if(k === "ArrowUp") year(1);
  else if(k === "ArrowDown") year(-1);
  else if(k === "Home"){ held = true; show(0, true); }
  else if(k === "End"){ held = true; show(N - 1, true); }
  else if(k === "Escape"){ held = false; show(null, true); }
  else return;
  ev.preventDefault();
});
bar.hidden = false;
bar.querySelector(".rg-prev").addEventListener("click", function(){ year(-1); });
bar.querySelector(".rg-next").addEventListener("click", function(){ year(1); });
select.addEventListener("change", function(){ setView(select.value, true); live.textContent = select.value === "all" ? "All nine options at one scale." : data[+select.value].label + ": " + money(data[+select.value].total) + "."; });
// a browser may keep the list's choice across a reload: draw what it says
if(select.value !== "0") setView(select.value, false);
})(this);
"""


def region(m=None):
    """What stands between the markers, exactly as check 72 expects it."""
    return "%s\n<style>\n%s</style>\n%s\n<script>\n%s</script>\n%s" % (START, CSS, figure(m or months()), SCRIPT, END)


def write():
    """Rewrite the region, or put it in at the end of the page's answer if it
    is not there yet. Returns True when the file changed."""
    p = os.path.join(ROOT, PAGE)
    s = open(p, encoding="utf-8").read()
    i, j = s.find(START), s.find(END)
    if i >= 0 and j > i:
        out = s[:i] + region() + s[j + len(END):]
    else:
        a = s.index('<section aria-labelledby="answer">')
        b = s.index("</section>", a)
        out = s[:b] + region() + "\n" + s[b:]
    if out != s:
        open(p, "w", encoding="utf-8").write(out)
        return True
    return False


def stale():
    """What check 72 asks first: is the page's region the one the workbook gives?"""
    s = open(os.path.join(ROOT, PAGE), encoding="utf-8").read()
    i, j = s.find(START), s.find(END)
    if i < 0 or j < i:
        return "the page has lost its rings"
    if s[i:j + len(END)] != region():
        return "the rings differ from what the workbook gives; run python3 build/deposit_rings.py"
    return ""


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if write() else "already current"))
