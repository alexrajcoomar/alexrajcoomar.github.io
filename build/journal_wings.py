# -*- coding: utf-8 -*-
"""The quarter's journal in two matching halves, for would-you-pass.html.
build/journal_case.py puts it on the page; check 49 renders it again.

    rows = journal_case.generate(journal_case.load())[0]
    figure(rows, d["accounts"])    the <figure>: the drawing and its words
    wings(rows, d["accounts"])     the <svg> alone
    CSS, SCRIPT                   for one <style> and one <script> (no tags)

    A vein is a week, a band is an account, and AREA is dollars: on every vein
    r squared is the dollars so far. Right half: the same entries to Bank.

The still is the state before a mark: fourteen unbroken veins, account bands,
a fine line for each $100. No entry is named, sized or separated in it.
Standard library only; no random numbers; the same bytes every run. SCRIPT
holds the same geometry for a phone and for what comes after a mark.
"""
import html, math

_DEG = math.pi / 180
_S = 18             # samples between two veins
_FINE = 10000       # cents between fine lines
_SPEC = {"W": 1150, "H": 920, "pad": 4, "gap": 10, "sx": 1.08,      # half pixels
         "wings": ({"from": 0, "a0": -3, "a1": 84, "root": 0, "swirl": 13},
                   {"from": 7, "a0": 94, "a1": 184, "root": 0.05, "swirl": 2})}


def _money(cents):
    return "${:,}.{:02d}".format(cents // 100, cents % 100)


def _read(rows):
    """[(ISO week, account code, cents)] in journal order, and the accounts,
    most debited first."""
    entries = [(r["day"].isocalendar()[1], r["booked"], r["cents"]) for r in rows]
    by = {}
    for _, code, cents in entries:
        by[code] = by.get(code, 0) + cents
    order = sorted(by, key=lambda k: -by[k])
    if len(order) != 5 or len({e[0] for e in entries}) != 14:
        raise ValueError("wings: drawn for five accounts over fourteen weeks; the record has %d over %d"
                         % (len(order), len({e[0] for e in entries})))
    return [(w, order.index(code), cents) for w, code, cents in entries], order


def _smooth(v):
    """Monotone cubic through values one apart, level at both ends."""
    n = len(v)
    d = [v[i + 1] - v[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])

    def f(t):
        k = max(0, min(n - 2, int(math.floor(t))))
        u = t - k
        u2 = u * u
        u3 = u2 * u
        return ((2 * u3 - 3 * u2 + 1) * v[k] + (u3 - 2 * u2 + u) * m[k]
                + (3 * u2 - 2 * u3) * v[k + 1] + (u3 - u2) * m[k + 1])
    return f


def _at(i):
    k = i // _S
    return k + (1 - math.cos(math.pi * (i - k * _S) / _S)) / 2


def _r(v):
    return int(math.floor(v + 0.5))


def _thin(pts, tol):
    """Fewer points, same line (Ramer, Douglas, Peucker)."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n, far, k = math.hypot(dx, dy), 0, 0
    for i in range(1, len(pts) - 1):
        p = pts[i]
        d = abs(dy * (p[0] - a[0]) - dx * (p[1] - a[1])) / n if n else math.hypot(p[0] - a[0], p[1] - a[1])
        if d > far:
            far, k = d, i
    if far <= tol:
        return [a, b]
    return _thin(pts[:k + 1], tol)[:-1] + _thin(pts[k:], tol)


def _path(pts):
    """Relative whole numbers, so the still carries few bytes."""
    pts = _thin(pts, 0.45)
    x, y = _r(pts[0][0]), _r(pts[0][1])
    head, steps = "M%d %dl" % (x, y), []
    for p in pts[1:]:
        qx, qy = _r(p[0]), _r(p[1])
        if qx != x or qy != y:
            steps.append("%d %d" % (qx - x, qy - y))
            x, y = qx, qy
    return head + (" ".join(steps).replace(" -", "-") if steps else "0 0")


class _Layout:
    def __init__(self, entries):
        self.entries = entries
        weeks = sorted({e[0] for e in entries})
        self.wings = []
        for wi, w in enumerate(_SPEC["wings"]):
            end = _SPEC["wings"][wi + 1]["from"] if wi + 1 < len(_SPEC["wings"]) else len(weeks)
            wk = weeks[w["from"]:end]
            cell = [[sum(e[2] for e in entries if e[0] == k and e[1] == a) for k in wk] for a in range(5)]
            self.wings.append({"spec": w, "weeks": wk, "n": len(wk),
                               "band": [_smooth([0] + c + [0]) for c in cell],
                               "total": [sum(c[i] for c in cell) for i in range(len(wk))],
                               "da": (w["a1"] - w["a0"]) * _DEG / (len(wk) + 1)})
        # dollars per radian are the same in both halves
        self.U = max(math.sqrt(c / (W["da"] / _DEG)) for W in self.wings for c in W["total"])
        x1, y0, y1 = 0, 1e9, -1e9
        for wi in range(len(self.wings)):
            t, _, outer = self.edges(wi)
            for ti, o in zip(t, outer):
                p = self.polar(wi, ti, o)
                x1, y0, y1 = max(x1, p[0]), min(y0, p[1]), max(y1, p[1])
        pad = _SPEC["pad"]
        self.k = min((_SPEC["W"] / 2 - _SPEC["gap"] - pad) / x1, (_SPEC["H"] - 2 * pad) / (y1 - y0))
        self.oy = pad + ((_SPEC["H"] - 2 * pad) - (y1 - y0) * self.k) / 2 - y0 * self.k

    def polar(self, wi, t, cents):
        W = self.wings[wi]
        w = W["spec"]
        rad = math.sqrt(max(0, cents) / (W["da"] / _DEG))
        th = w["a0"] * _DEG + W["da"] * t + w["swirl"] * _DEG * rad / self.U
        return rad * math.sin(th) * _SPEC["sx"], -rad * math.cos(th) + w["root"] * self.U

    def xy(self, wi, t, cents):
        p = self.polar(wi, t, cents)
        return _SPEC["W"] / 2 - _SPEC["gap"] - p[0] * self.k, self.oy + p[1] * self.k

    def edges(self, wi):
        W = self.wings[wi]
        t, cum, outer = [], [[] for _ in range(5)], []
        for i in range((W["n"] + 1) * _S + 1):
            x, s = _at(i), 0
            t.append(x)
            for a in range(5):
                s += W["band"][a](x)
                cum[a].append(s)
            outer.append(s)
        return t, cum, outer

    def lines(self, wi, t, base, top):
        """One fine line every $100 inside a band; it ends where the band thins."""
        v = [top[i] - base[i] for i in range(len(top))]
        mx = max([0] + v)
        out, run = [], []

        def pt(i, f, h):
            ti = t[i] + (t[i + 1] - t[i]) * f if f else t[i]
            bi = base[i] + (base[i + 1] - base[i]) * f if f else base[i]
            return self.xy(wi, ti, bi + h)
        q = _FINE
        while q < mx:
            for i in range(len(t)):
                on = v[i] >= q
                if on:
                    if not run and i > 0:
                        run.append(pt(i - 1, (q - v[i - 1]) / (v[i] - v[i - 1]), q))
                    run.append(pt(i, 0, q))
                if (not on or i == len(t) - 1) and run:
                    if not on:
                        run.append(pt(i - 1, (v[i - 1] - q) / (v[i - 1] - v[i]), q))
                    out.append(_path(run))
                    run = []
            q += _FINE
        return "".join(out)

    def edge(self, wi, t, c, base=None):
        """A band's outer edge, drawn only where the band has some depth."""
        out, pts, n = [], [], len(t)
        for i in range(n):
            deep = (base is None or c[i] - base[i] > 1 or (i > 0 and c[i - 1] - base[i - 1] > 1)
                    or (i + 1 < n and c[i + 1] - base[i + 1] > 1))
            if deep:
                pts.append(self.xy(wi, t[i], c[i]))
            if (not deep or i == n - 1) and pts:
                if len(pts) > 1:
                    out.append(_path(pts))
                pts = []
        return "".join(out)

    def vein(self, wi, n, cents):
        """Week n's vein, from the middle out to its total, as one unbroken line."""
        per, k = self.wings[wi]["da"] / _DEG, self.k
        rb = math.sqrt(cents / per) * k
        steps = max(2, int(math.ceil(rb / 14)) + 1)
        pts = []
        for j in range(steps):
            rr = rb * j / (steps - 1) / k
            pts.append(self.xy(wi, n + 1, rr * rr * per))
        return _path(pts)

    def half(self):
        fine, edge, outline, veins = [[] for _ in range(5)], [], [], []
        for wi, W in enumerate(self.wings):
            t, cum, outer = self.edges(wi)
            base = [0] * len(t)
            for a in range(5):
                fine[a].append(self.lines(wi, t, base, cum[a]))
                if a < 4:                       # the last band's edge is the outline
                    edge.append(self.edge(wi, t, cum[a], base))
                base = cum[a]
            outline.append(self.edge(wi, t, outer))
            for n, total in enumerate(W["total"]):
                veins.append(self.vein(wi, n, total))
        return ("".join('<path class="wf wf%d" d="%s"/>' % (a, "".join(d)) for a, d in enumerate(fine))
                + '<path class="wb" d="%s"/><path class="wo" d="%s"/><path class="wv" d="%s"/>'
                % ("".join(edge), "".join(outline), "".join(veins)))


def wings(rows, accounts):
    """The still <svg>, as it stands before a mark. accounts: {code: name}."""
    entries, order = _read(rows)
    L = _Layout(entries)
    names = [accounts[c].lower() for c in order]
    total = sum(e[2] for e in entries)
    label = ("The journal drawn in two matching halves. Fourteen veins are the quarter\u2019s weeks; five bands are "
             "the accounts, from the middle out %s and %s; area is dollars. Left, debits; right, the same entries "
             "credited to Bank. %d entries, %s on each side." % (", ".join(names[:-1]), names[-1], len(entries), _money(total)))
    x, u = _SPEC["W"] // 2, L.U * L.k
    y, z = _r(L.oy - u * 0.16), _r(L.oy + u * 0.27)
    return ('<svg class="wg-svg" viewBox="0 0 %d %d" role="img" aria-label="%s">'
            '<defs><g id="wg-half">%s</g></defs>'
            '<g class="wg-art"><use class="wg-dr" href="#wg-half"/><use class="wg-cr" href="#wg-half" transform="matrix(-1 0 0 1 %d 0)"/></g>'
            '<path class="wg-rule" d="M%d %dV%dM%d %dV%d"/><g class="wg-gold"></g><g class="wg-over"></g></svg>'
            % (_SPEC["W"], _SPEC["H"], html.escape(label), L.half(), _SPEC["W"], x - 3, y, z, x + 3, y, z))


def figure(rows, accounts):
    """The whole <figure>: to go after the line "Every entry balances...". """
    entries, order = _read(rows)
    names = "|".join("%s %s" % (c, accounts[c]) for c in order)
    return ('<figure class="wg" id="wg" data-year="%d" data-accounts="%s">\n'
            '<div class="wg-box">\n%s\n'
            '<div class="wg-side l" aria-hidden="true">Debit</div><div class="wg-side r" aria-hidden="true">Credit: Bank</div>\n'
            '<div class="wg-keys" hidden><button type="button" class="wg-prev" aria-label="Previous">&#8249;</button>'
            '<button type="button" class="wg-next" aria-label="Next">&#8250;</button></div>\n'
            '</div>\n'
            '<div class="wg-read" aria-hidden="true"></div>\n'
            '<figcaption class="wg-cap">%d fictional entries. Left, what was debited; right, the same entries credited '
            'to Bank. A vein is a week, a band is an account, and area is dollars. Between veins, lines only join one '
            'week to the next. <span class="wg-end">The two sides match because every entry balances.</span></figcaption>\n'
            '<div class="wg-live" aria-live="polite"></div>\n'
            '</figure>' % (rows[0]["day"].year, html.escape(names), wings(rows, accounts), len(entries)))

CSS = r"""/* the wings. --wg-dr and --wg-cr are the site's --accent and its --debit;
   --wg-doubt is the gold, which appears only after a mark, with its words */
:root{--wg-dr:#14509b;--wg-cr:#a8371f;--wg-doubt:#8a6200;--wg-faint:.66}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){--wg-dr:#8fb6ee;--wg-cr:#d98d76;--wg-doubt:#e6c067;--wg-faint:.58}}
:root[data-theme="dark"]{--wg-dr:#8fb6ee;--wg-cr:#d98d76;--wg-doubt:#e6c067;--wg-faint:.58}

.wg{margin:1.1rem 0 0;min-width:0}
.wg-box{position:relative}
.wg-svg{display:block;width:100%;height:auto;overflow:visible;fill:none}
/* units are half pixels. Plain class selectors reach inside the <use> copy.
   Fine lines .9 px and .65 px, account edges 1.3, outline 1.6, veins 1.8 */
.wf,.wb,.wo,.wv,.wg-patch,.wg-rim{stroke:currentColor;stroke-linejoin:round}
.wf{stroke-width:1.7;stroke-opacity:.85}
.wf1,.wf3{stroke-width:1.3;stroke-opacity:.75}
/* the inner band is the largest and its lines cross every vein: kept quiet */
.wf0{stroke-width:1.4;stroke-opacity:var(--wg-faint)}
.wb{stroke-width:2.6}
.wo{stroke-width:3.2}
.wv{stroke-width:3.6}
.wg.tall .wf{stroke-width:2.2}.wg.tall .wf1,.wg.tall .wf3{stroke-width:1.7}
.wg.tall .wb{stroke-width:2.8}.wg.tall .wo{stroke-width:3}.wg.tall .wv{stroke-width:3.2}
.wg-dr{color:var(--wg-dr)}.wg-cr{color:var(--wg-cr)}
.wg-rule{stroke:var(--ink-3);stroke-width:1.6}
.wg-halo{stroke:var(--paper);stroke-width:12}
.wg-on{stroke:var(--ink);stroke-width:6}
.wg-doubt{stroke:var(--wg-doubt);stroke-width:6}
.wg-patch{stroke:var(--wg-doubt);stroke-width:1.9}
.wg-rim{stroke:var(--wg-doubt);stroke-width:3}
.wg-gold-words{color:var(--wg-doubt);font-weight:600}
.wg-live{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}

/* the words set over the drawing: HTML, so they keep the page's sizes */
.wg{display:grid;grid-template-columns:minmax(0,1fr)}
.wg-box{grid-row:1;grid-column:1}
.wg-side{position:absolute;top:0;pointer-events:none;margin:0;font-size:.82rem;line-height:1.35;color:var(--ink-3)}
.wg-side.l{right:calc(50% + .55rem)}.wg-side.r{left:calc(50% + .55rem)}

/* arrows in the notch between the lower veins */
.wg-keys{position:absolute;left:50%;bottom:1.05rem;transform:translateX(-50%);display:flex}
.wg-keys[hidden]{display:none}
.wg-keys button{width:44px;height:44px;padding:0;background:transparent;border:0;color:var(--ink-3);font:inherit;font-size:1.25rem;cursor:pointer}
.wg-keys button:hover{color:var(--ink)}
.wg-box:focus-visible,.wg-keys button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

/* the caption, and in its place the entry being read */
.wg-cap,.wg-read{grid-row:2;grid-column:1;margin:.45rem 0 0;font-size:.86rem;line-height:1.45;color:var(--ink-2)}
.wg-read{visibility:hidden}
.wg.picked .wg-cap{visibility:hidden}
.wg.picked .wg-read{visibility:visible}
.wg-read b{font:400 1.5rem/1.2 "SourceSerif4","Iowan Old Style",Georgia,serif;color:var(--ink);font-variant-numeric:lining-nums;margin-right:.6rem}
.wg-read span{display:inline}
.wg-read .wg-more{display:block;color:var(--ink-3)}

/* a phone: the arrows go under the drawing */
.wg.tall .wg-keys{position:static;transform:none;justify-content:center;margin-top:.2rem}
.wg.tall .wg-box{padding-top:1.35rem}
@media (min-width:64rem){
  /* the drawing adds height to the right column only: the left keeps its own */
  .first{grid-template-rows:auto 1fr}
  .first>.wg{grid-column:2;grid-row:2;align-self:start}
}
@media print{
  .wg-keys,.wg-read{display:none}
  .wg.picked .wg-cap{visibility:visible}
  .wg-dr,.wg-cr{color:#000}
  .wg-halo{stroke:#fff}
  .wg .wf{stroke-width:1.1}.wg .wf0{stroke-width:.9}.wg .wb{stroke-width:1.6}.wg .wo{stroke-width:2.2}.wg .wv{stroke-width:2.2}
  /* narrower on paper, so the drawing and its caption stay on the first page */
  .wg{break-inside:avoid;max-width:4.3in;width:100%;justify-self:center;margin-inline:auto}
}
"""

SCRIPT = r"""// The quarter's journal, drawn in two matching halves.
//
//   across a half   fourteen veins, one a week: 1 to 7 above, 8 to 14 below
//   out from the    five bands, one an account, most debited first
//   middle
//   AREA            is dollars. On every vein r^2 = K x (dollars so far), so
//                   between two levels the drawn area is the money
//   fine lines      one for every $100 charged to an account in a week
//   a vein          its week's entries end to end, account by account
//   right half      the credit of the entry opposite, to Bank
//
// Between two veins nothing is recorded. There each band passes from one week
// to the next by a monotone cubic with level ends, which keeps every band's
// total exact. Turning by an amount that depends only on r, and one stretch for
// the whole drawing, leave every ratio of areas as it was: they carry nothing.
//
// build/journal_wings.py writes the still in Python; this is the same geometry,
// for a phone and for what comes after a mark. It reads entries from the page's own journal
// table. Nothing here says which entry is wrong: that is read from the page's
// own answer, after a mark.
(function(root){
"use strict";
var DEG = Math.PI / 180, S = 18, FINE = 10000, ACCOUNTS = 5, JOIN = 1.7;
// units are half pixels: 1150 across a 575 px column
var WIDE = {W:1150, H:920, pad:4, gap:10, sx:1.08, wings:[
  {from:0, a0:-3, a1:84, root:0, swirl:13},
  {from:7, a0:94, a1:184, root:0.05, swirl:2}]};
// a phone: the same areas, raised and drawn taller
var TALL = {W:700, H:720, snug:true, pad:3, gap:8, sx:0.92, wings:[
  {from:0, a0:-4, a1:78, root:0, swirl:12},
  {from:7, a0:92, a1:186, root:0.05, swirl:0}]};

// monotone cubic through values one apart, level at both ends
function smooth(v){
  var n = v.length, d = [], m = [0], i;
  for(i = 0; i < n - 1; i++) d.push(v[i + 1] - v[i]);
  for(i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]);
  m[n - 1] = 0;
  return function(t){
    var k = Math.max(0, Math.min(n - 2, Math.floor(t))), u = t - k, u2 = u * u, u3 = u2 * u;
    return (2*u3 - 3*u2 + 1) * v[k] + (u3 - 2*u2 + u) * m[k] + (3*u2 - 2*u3) * v[k + 1] + (u3 - u2) * m[k + 1];
  };
}
// samples, closer together near the veins, where the edges turn
function at(i){ var k = Math.floor(i / S); return k + (1 - Math.cos(Math.PI * (i - k * S) / S)) / 2; }

function r(v){ return Math.floor(v + 0.5); }
// fewer points, same line (Ramer, Douglas, Peucker)
function thin(pts, tol){
  if(pts.length < 3) return pts;
  var a = pts[0], b = pts[pts.length - 1], dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy), far = 0, k = 0;
  for(var i = 1; i < pts.length - 1; i++){
    var p = pts[i], d = len ? Math.abs(dy * (p[0] - a[0]) - dx * (p[1] - a[1])) / len : Math.hypot(p[0] - a[0], p[1] - a[1]);
    if(d > far){ far = d; k = i; }
  }
  if(far <= tol) return [a, b];
  return thin(pts.slice(0, k + 1), tol).slice(0, -1).concat(thin(pts.slice(k), tol));
}
// relative whole numbers, so a still carries few bytes
function pathOf(pts){
  pts = thin(pts, 0.45);
  var x = r(pts[0][0]), y = r(pts[0][1]), head = "M" + x + " " + y + "l", steps = [], i, qx, qy;
  for(i = 1; i < pts.length; i++){
    qx = r(pts[i][0]); qy = r(pts[i][1]);
    if(qx !== x || qy !== y){ steps.push((qx - x) + " " + (qy - y)); x = qx; y = qy; }
  }
  return head + (steps.length ? steps.join(" ").replace(/ -/g, "-") : "0 0");
}

// ------------------------------------------------------------------ layout
function Layout(rows, spec){
  var self = this, byWeek = {}, weeks, U = 0, x1 = 0, y0 = 1e9, y1 = -1e9;
  rows.forEach(function(row, i){ (byWeek[row[3]] = byWeek[row[3]] || []).push(i); });
  weeks = Object.keys(byWeek).map(Number).sort(function(a, b){ return a - b; });
  weeks.forEach(function(w){ byWeek[w].sort(function(a, b){ return rows[a][4] - rows[b][4] || a - b; }); });
  this.rows = rows; this.spec = spec; this.weeks = weeks; this.byWeek = byWeek; this.W = spec.W; this.H = spec.H;
  this.wings = spec.wings.map(function(w, wi){
    var wk = weeks.slice(w.from, wi + 1 < spec.wings.length ? spec.wings[wi + 1].from : weeks.length);
    var band = [], total, a;
    var sum = function(k, a){ return byWeek[k].reduce(function(s, i){ return s + (a === null || rows[i][4] === a ? rows[i][5] : 0); }, 0); };
    for(a = 0; a < ACCOUNTS; a++) band.push(smooth([0].concat(wk.map(function(k){ return sum(k, a); }), [0])));
    total = wk.map(function(k){ return sum(k, null); });
    return {spec:w, weeks:wk, n:wk.length, band:band, total:total, da:(w.a1 - w.a0) * DEG / (wk.length + 1)};
  });
  // dollars per radian are the same in both halves
  this.wings.forEach(function(W){ W.total.forEach(function(c){ U = Math.max(U, Math.sqrt(c / (W.da / DEG))); }); });
  this.U = U;
  this.wings.forEach(function(W, wi){
    var e = self.edges(wi);
    e.t.forEach(function(t, i){
      var p = self.polar(wi, t, e.outer[i]);
      x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]);
    });
  });
  this.k = Math.min((spec.W / 2 - spec.gap - spec.pad) / x1, (spec.H - 2 * spec.pad) / (y1 - y0));
  if(spec.snug) this.H = Math.ceil((y1 - y0) * this.k + 2 * spec.pad);
  this.oy = spec.pad + ((this.H - 2 * spec.pad) - (y1 - y0) * this.k) / 2 - y0 * this.k;
}
Layout.prototype.polar = function(wi, t, cents){
  var W = this.wings[wi], w = W.spec, rad = Math.sqrt(Math.max(0, cents) / (W.da / DEG));
  var th = w.a0 * DEG + W.da * t + w.swirl * DEG * rad / this.U;
  return [rad * Math.sin(th) * this.spec.sx, -rad * Math.cos(th) + w.root * this.U];
};
// the left half's point for so many dollars out on vein position t
Layout.prototype.xy = function(wi, t, cents){
  var p = this.polar(wi, t, cents);
  return [this.W / 2 - this.spec.gap - p[0] * this.k, this.oy + p[1] * this.k];
};
// band edges. move = {wi, at (vein), cents, share 0..1}: that much leaves the
// first account's band and stands outside the last one. The outline is the same
// function of t whatever the share.
Layout.prototype.edges = function(wi, move){
  var W = this.wings[wi], N = (W.n + 1) * S, t = [], cum = [], outer = [], taken = [], gone = null, i, a;
  if(move && move.wi === wi && move.share){
    var v = []; for(i = 0; i <= W.n + 1; i++) v.push(i === move.at ? move.cents : 0);
    gone = smooth(v);
  }
  for(a = 0; a < ACCOUNTS; a++) cum.push([]);
  for(i = 0; i <= N; i++){
    var x = at(i), s = 0, g = 0;
    t.push(x);
    for(a = 0; a < ACCOUNTS; a++){
      var h = W.band[a](x);
      if(a === 0 && gone){ g = Math.min(h, move.share * gone(x)); h -= g; }
      s += h; cum[a].push(s);
    }
    taken.push(g); outer.push(s + g);
  }
  return {t:t, cum:cum, outer:outer, taken:taken};
};
// one fine line every $100 inside a band; a line ends where the band thins
Layout.prototype.lines = function(wi, t, base, top){
  var self = this, d = "", q, i, run = [], mx = 0;
  var v = top.map(function(c, i){ var h = c - base[i]; mx = Math.max(mx, h); return h; });
  var pt = function(i, f, h){
    return self.xy(wi, f ? t[i] + (t[i + 1] - t[i]) * f : t[i], (f ? base[i] + (base[i + 1] - base[i]) * f : base[i]) + h);
  };
  for(q = FINE; q < mx; q += FINE){
    for(i = 0; i < t.length; i++){
      var on = v[i] >= q;
      if(on){
        if(!run.length && i > 0) run.push(pt(i - 1, (q - v[i - 1]) / (v[i] - v[i - 1]), q));
        run.push(pt(i, 0, q));
      }
      if((!on || i === t.length - 1) && run.length){
        if(!on) run.push(pt(i - 1, (v[i - 1] - q) / (v[i - 1] - v[i]), q));
        d += pathOf(run); run = [];
      }
    }
  }
  return d;
};
// a band's outer edge, drawn only where the band has some depth
Layout.prototype.edge = function(wi, t, c, from){
  var pts = [], i, d = "";
  for(i = 0; i < t.length; i++){
    var deep = !from || c[i] - from[i] > 1 || (i > 0 && c[i - 1] - from[i - 1] > 1) || (i + 1 < t.length && c[i + 1] - from[i + 1] > 1);
    if(deep) pts.push(this.xy(wi, t[i], c[i]));
    if((!deep || i === t.length - 1) && pts.length){ if(pts.length > 1) d += pathOf(pts); pts = []; }
  }
  return d;
};
// where each entry stands on week n's vein, in cents from the middle; a moved
// entry goes to the rim and the ones after it close up
Layout.prototype.stretch = function(wi, n, move){
  var idx = this.byWeek[this.wings[wi].weeks[n]], rows = this.rows, s = 0, out = [], total = 0;
  var mine = move && move.wi === wi && move.at === n + 1;
  idx.forEach(function(i){
    total += rows[i][5];
    if(mine && move.i === i) return;
    out.push({i:i, a:s, b:s + rows[i][5]}); s += rows[i][5];
  });
  if(mine){
    // the moved entry travels out; those after it close up behind it
    out.forEach(function(e){ if(e.a >= move.was){ e.a += move.cents * (1 - move.share); e.b += move.cents * (1 - move.share); } });
    var a = move.was + (total - move.cents - move.was) * move.share;
    out.push({i:move.i, a:a, b:a + move.cents});
  }
  return out;
};
// the line along week n's vein from a to b cents, less gap units at each end
Layout.prototype.seg = function(wi, n, a, b, gap, exact){
  var per = this.wings[wi].da / DEG, k = this.k;
  var rad = function(c){ return Math.sqrt(c / per) * k; };
  var ra = rad(a), rb = rad(b);
  if(gap){
    if(a > 0) ra += gap;
    rb -= gap;
    if(rb - ra < 1){ var m = (rad(a) + rad(b)) / 2; ra = m - 0.5; rb = m + 0.5; }
  }
  var steps = Math.max(2, Math.ceil((rb - ra) / 14) + 1), pts = [], j;
  for(j = 0; j < steps; j++){ var rr = (ra + (rb - ra) * j / (steps - 1)) / k; pts.push(this.xy(wi, n + 1, rr * rr * per)); }
  if(!exact) return pathOf(pts);
  // a vein's joins keep one decimal, so two small entries at the rim stay two
  return "M" + pts.map(function(p){ return p[0].toFixed(1) + " " + p[1].toFixed(1); }).join("L");
};
// the left half as markup. Before a mark each vein is one unbroken line: with a
// gap at every join, the longest entry would be the longest piece in the
// picture and would give the answer away.
Layout.prototype.half = function(move, joins){
  var self = this, fine = ["", "", "", "", ""], edge = "", outline = "", vein = "";
  this.wings.forEach(function(W, wi){
    var e = self.edges(wi, move), base = e.t.map(function(){ return 0; }), a;
    for(a = 0; a < ACCOUNTS; a++){
      fine[a] += self.lines(wi, e.t, base, e.cum[a]);
      // the last band's edge is the outline, unless gold now lies outside it
      if(a < ACCOUNTS - 1 || (move && move.wi === wi)) edge += self.edge(wi, e.t, e.cum[a], base);
      base = e.cum[a];
    }
    outline += self.edge(wi, e.t, e.outer);
    W.weeks.forEach(function(wk, n){
      var st = self.stretch(wi, n, move), end = 0;
      st.forEach(function(s){
        end = Math.max(end, s.b);
        if(joins) vein += self.seg(wi, n, s.a, s.b, JOIN, true);
      });
      if(!joins) vein += self.seg(wi, n, 0, end, 0);
    });
  });
  return fine.map(function(d, a){ return '<path class="wf wf' + a + '" d="' + d + '"/>'; }).join("") +
    '<path class="wb" d="' + edge + '"/><path class="wo" d="' + outline + '"/><path class="wv" d="' + vein + '"/>';
};
Layout.prototype.body = function(){
  var x = this.W / 2, u = this.U * this.k, y = r(this.oy - u * 0.16), z = r(this.oy + u * 0.27);
  return "M" + (x - 3) + " " + y + "V" + z + "M" + (x + 3) + " " + y + "V" + z;
};
Layout.prototype.mirror = function(){ return "matrix(-1 0 0 1 " + this.W + " 0)"; };
var API = {Layout:Layout, WIDE:WIDE, TALL:TALL, pathOf:pathOf};
if(typeof module !== "undefined" && module.exports){ module.exports = API; return; }

// ------------------------------------------------------------------ the page
var fig = document.getElementById("wg");
if(!fig) return;
var NS = "http://www.w3.org/2000/svg";
// The still is written under the trial balance. It moves to just after the
// marking buttons, so a phone shows them first and a keyboard meets them first;
// on a wide screen it is drawn back under the balance.
var first = fig.closest(".first"), marking = first && first.querySelector(".marking");
if(marking) first.insertBefore(fig, marking.nextSibling);
var MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
var box = fig.querySelector(".wg-box"), svg = box.querySelector("svg");
var read = fig.querySelector(".wg-read"), end = fig.querySelector(".wg-end"), live = fig.querySelector(".wg-live");
var endAtRest = end.textContent;
var accounts = fig.getAttribute("data-accounts").split("|"), year = +fig.getAttribute("data-year");
var codes = accounts.map(function(a){ return a.split(" ")[0]; });

// the entries, from the page's own journal
var table = [].map.call(document.querySelectorAll("#papers tbody tr"), function(tr){
  var c = {}; [].forEach.call(tr.children, function(td){ c[td.getAttribute("data-h")] = td.textContent; });
  var dm = c.Date.split(" ");
  return {ref:c.Entry, day:+dm[0], month:MONTHS.indexOf(dm[1]), date:c.Date, vendor:c.Vendor, code:c.Debit, cents:+c.Amount.replace(/\D/g, ""), money:c.Amount};
});
function isoWeek(y, m, d){
  var t = new Date(Date.UTC(y, m, d)), wd = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - wd);
  return Math.ceil(((t - Date.UTC(t.getUTCFullYear(), 0, 1)) / 864e5 + 1) / 7);
}
var rows = table.map(function(e){ return [e.ref, e.day, e.month + 1, isoWeek(year, e.month, e.day), codes.indexOf(e.code), e.cents]; });
function named(i){ return accounts[rows[i][4]].replace(/^\d+\s+/, ""); }

var L, seq, hits, where, pick = null, exc = null, move = null, joins = false, raf = 0, held = false;
var still = matchMedia("(prefers-reduced-motion: reduce)");
var narrow = matchMedia("(max-width: 40rem)"), wide = matchMedia("(min-width: 64rem)");
var gold = svg.querySelector(".wg-gold"), over = svg.querySelector(".wg-over");

function el(tag, attrs, parent){
  var e = document.createElementNS(NS, tag);
  for(var k in attrs) e.setAttribute(k, attrs[k]);
  if(parent) parent.appendChild(e);
  return e;
}
// the same line on both halves: a debit and its credit
function pair(parent, d, cls){
  el("path", {"class":cls, d:d}, parent);
  el("path", {"class":cls, d:d, transform:L.mirror()}, parent);
}
function redraw(){ svg.querySelector("#wg-half").innerHTML = L.half(move, joins); }

function index(){
  seq = []; hits = []; where = {};
  L.wings.forEach(function(W, wi){
    W.weeks.forEach(function(wk, n){
      var per = W.da / DEG;
      L.stretch(wi, n, move).sort(function(p, q){ return p.a - q.a; }).forEach(function(s){
        seq.push(s.i); where[s.i] = {wi:wi, n:n, a:s.a, b:s.b, week:wk};
        var ra = Math.sqrt(s.a / per), rb = Math.sqrt(s.b / per), m = Math.max(2, Math.ceil((rb - ra) * L.k / 7) + 1), j;
        for(j = 0; j < m; j++){
          var rr = ra + (rb - ra) * (j + 0.5) / m, p = L.xy(wi, n + 1, rr * rr * per);
          hits.push([p[0], p[1], s.i]);
        }
      });
    });
  });
}

// Before a mark, pointing and arrows read one account's week, lit whole:
// entry by entry, the longest stretch would read out the answer. After any
// mark they read each entry.
function group(i){
  var w = where[i], g = seq.filter(function(j){ return where[j].week === w.week && rows[j][4] === rows[i][4]; });
  return {first:g[0], n:g.length, a:where[g[0]].a, b:where[g[g.length - 1]].b,
          cents:g.reduce(function(s, j){ return s + rows[j][5]; }, 0)};
}
function steps(){ return joins ? seq : seq.filter(function(i){ return group(i).first === i; }); }
function cash(c){ return "$" + Math.floor(c / 100).toLocaleString("en-CA") + "." + ("0" + c % 100).slice(-2); }
function monday(i){
  var e = table[i], d = new Date(Date.UTC(year, e.month, e.day));
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() || 7) - 1));
  return d.getUTCDate() + " " + MONTHS[d.getUTCMonth()];
}
function put(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if(cls) n.className = cls; read.appendChild(n); }
function show(i, say){
  if(i !== null && !joins) i = group(i).first;
  pick = i; over.textContent = ""; read.textContent = "";
  fig.classList.toggle("picked", i !== null);
  if(i === null){ if(say) live.textContent = ""; return; }
  var w = where[i];
  if(!joins){
    var g = group(i), gd = L.seg(w.wi, w.n, g.a, g.b, 0), all = steps();
    var name = accounts[rows[i][4]], when = "week of " + monday(i), many = g.n + (g.n === 1 ? " entry" : " entries");
    pair(over, gd, "wg-halo"); pair(over, gd, "wg-on");
    put("b", cash(g.cents)); put("span", name + ", " + when);
    put("span", many + " \u00b7 " + (all.indexOf(i) + 1) + " of " + all.length, "wg-more");
    if(say) live.textContent = name + ", " + when + ", " + many + ", " + cash(g.cents) + ". Credit to Bank, the same amount.";
    return;
  }
  var e = table[i], d = L.seg(w.wi, w.n, w.a, w.b, JOIN);
  pair(over, d, "wg-halo");
  pair(over, d, "wg-on");
  var acct = accounts[rows[i][4]];
  if(exc && exc.i === i) acct = exc.moved ? "proposed: " + exc.name : "booked to " + acct + ", belongs in " + exc.name;
  put("b", e.money); put("span", e.vendor + ", " + e.date);
  put("span", acct + " \u00b7 " + e.ref + ", week " + w.week + ", " + (seq.indexOf(i) + 1) + " of " + seq.length, "wg-more");
  if(say) live.textContent = e.ref + ", " + e.date + ", week " + w.week + ", " + e.vendor + ", " + acct + ", " + e.money + ". Credit to Bank, the same amount.";
}

// ------------------------------------------------------------ after a mark
// Every mark brings the page's answer, so the entry turns gold where it was
// booked. Only a proposed adjustment books anything, so only then does it move:
// out of its band to the rim of the same week, on both halves. The week's total
// does not change, so neither does the outline.
function paint(){
  gold.textContent = "";
  var s = null;
  L.stretch(exc.wi, exc.at - 1, move).forEach(function(q){ if(q.i === exc.i) s = q; });
  if(move){
    var e = L.edges(exc.wi, move);
    var from = (exc.at - 1) * S, to = (exc.at + 1) * S + 1;
    var t = e.t.slice(from, to), top = e.outer.slice(from, to);
    var base = top.map(function(o, k){ return o - e.taken[from + k]; });
    var fine = L.lines(exc.wi, t, base, top);
    if(fine) pair(gold, fine, "wg-patch");
    pair(gold, L.edge(exc.wi, t, top, base) + L.edge(exc.wi, t, base, top.map(function(o, k){ return base[k] - (o - base[k]); })), "wg-rim");
  }
  var d = L.seg(exc.wi, exc.at - 1, s.a, s.b, JOIN);
  pair(gold, d, "wg-halo");
  pair(gold, d, "wg-doubt");
}
function clear(){
  cancelAnimationFrame(raf);
  if(move || joins){ move = null; joins = false; redraw(); index(); }
  exc = null; gold.textContent = "";
  end.textContent = endAtRest;
}
// the caption's last sentence becomes the answer
function answer(moved, money, from, to){
  end.textContent = "";
  var b = document.createElement("b"); b.className = "wg-gold-words"; b.textContent = money + " of " + to.toLowerCase();
  end.appendChild(b);
  end.appendChild(document.createTextNode(" was booked to " + from + ". " + (moved
    ? "Moving it changes the pattern, not the outline. Its credit is still to Bank, and the two sides still match."
    : "It belongs in " + to + ", and the two sides match either way.")));
}
function reveal(animate){
  clear();
  var mark = document.documentElement.getAttribute("data-mark");
  var cap = document.querySelector("#after .t-je caption"), row = document.querySelector("#after .t-je tbody th");
  if(!mark || !cap){ if(pick !== null) show(pick, false); return; }
  // the page's own answer names the entry and the account it belongs in
  var ref = cap.textContent.replace(/^\s*Reclassify\s+/, "").trim(), name = row.textContent.trim();
  var i = -1; table.forEach(function(e, n){ if(e.ref === ref) i = n; });
  if(i < 0) return;
  var w = where[i], moved = mark === "propose", short = name.replace(/^\d+\s+/, "");
  exc = {i:i, wi:w.wi, at:w.n + 1, name:name, moved:moved};
  var spec = {i:i, wi:w.wi, at:w.n + 1, cents:table[i].cents, was:w.a, share:0};
  var done = function(){
    joins = true;
    if(moved){ spec.share = 1; move = spec; }
    redraw(); index(); paint();
    answer(moved, table[i].money, named(i), short);
    if(pick !== null) show(pick, false);
  };
  if(animate) live.textContent = moved
    ? ref + " moves from " + named(i) + " to " + name + " in the same week. The outline does not change, and its credit is still to Bank."
    : ref + ", shown in gold, belongs in " + name + ". As marked, it stays where it was booked.";
  if(!moved || !animate || still.matches){ done(); return; }
  var t0 = 0;
  raf = requestAnimationFrame(function step(now){
    if(!t0) t0 = now;
    var f = Math.min(1, (now - t0) / 200);
    if(f >= 1){ done(); return; }
    spec.share = f * f * (3 - 2 * f); move = spec;
    redraw(); paint();
    raf = requestAnimationFrame(step);
  });
}
// only a choice just made moves anything: a mark restored on return is drawn
// where it stands, whichever script runs first
var chose = false;
document.addEventListener("click", function(ev){ if(ev.target.closest && ev.target.closest("#marks button[data-mark]")) chose = true; }, true);
new MutationObserver(function(){
  var now = chose; chose = false;
  // the page sets data-mark, then writes its answer; wait for both
  setTimeout(function(){ reveal(now); }, 0);
}).observe(document.documentElement, {attributes:true, attributeFilter:["data-mark"]});

// --------------------------------------------------------------- pointer
function nearest(ev){
  var m = svg.getScreenCTM(); if(!m) return null;
  var p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
  var x = p.x > L.W / 2 ? L.W - p.x : p.x;                       // the halves mirror
  var reach = (ev.pointerType === "touch" ? 30 : 18), best = reach * reach, found = null;
  hits.forEach(function(h){
    var d = (h[0] - x) * (h[0] - x) + (h[1] - p.y) * (h[1] - p.y);
    if(d < best){ best = d; found = h[2]; }
  });
  return found;
}
svg.addEventListener("pointermove", function(ev){
  if(held || ev.pointerType === "touch") return;
  var i = nearest(ev);
  if(i !== null && !joins) i = group(i).first;
  if(i !== null && i !== pick) show(i, false);
});
svg.addEventListener("pointerleave", function(ev){ if(!held && ev.pointerType !== "touch") show(null, false); });
svg.addEventListener("click", function(ev){
  var i = nearest(ev);
  held = i !== null;
  show(i, true);
});

// ------------------------------------------------------------------ keys
box.tabIndex = 0;
box.setAttribute("role", "group");       // the two buttons serve a screen reader, the arrows a keyboard
box.setAttribute("aria-label", "The journal drawn in two matching halves. Left and right arrows change the week, up and down arrows step through it, Escape clears.");
function step(by){ var s = steps(), n = pick === null ? (by > 0 ? -1 : 0) : s.indexOf(pick); held = true; show(s[(n + by + s.length) % s.length], true); }
function week(by){
  if(pick === null){ held = true; show(seq[0], true); return; }
  var order = []; seq.forEach(function(i){ var w = where[i].week; if(order.indexOf(w) < 0) order.push(w); });
  var to = order[(order.indexOf(where[pick].week) + by + order.length) % order.length];
  for(var j = 0; j < seq.length; j++) if(where[seq[j]].week === to){ held = true; show(seq[j], true); return; }
}
box.addEventListener("keydown", function(ev){
  var k = ev.key;
  if(k === "ArrowRight") week(1);
  else if(k === "ArrowLeft") week(-1);
  else if(k === "ArrowDown") step(1);
  else if(k === "ArrowUp") step(-1);
  else if(k === "Home"){ held = true; show(seq[0], true); }
  else if(k === "End"){ held = true; show(seq[seq.length - 1], true); }
  else if(k === "Escape"){ held = false; show(null, true); }
  else return;
  ev.preventDefault();
});
var keys = fig.querySelector(".wg-keys");
keys.hidden = false;
keys.querySelector(".wg-prev").addEventListener("click", function(){ step(-1); });
keys.querySelector(".wg-next").addEventListener("click", function(){ step(1); });

// ------------------------------------------------------------------ place
// The figure stays after the marking buttons in the document, so a keyboard
// meets the three marks first. On a wide screen it is drawn beside them, just
// under the trial balance, whose height is measured.
var totals = document.querySelector(".case .totals");
function place(){
  if(!wide.matches){ fig.style.gridRow = ""; fig.style.marginTop = ""; return; }
  fig.style.gridRow = "1 / span 2";
  var below = totals.offsetTop + totals.offsetHeight - totals.parentNode.offsetTop;
  fig.style.marginTop = (below + 18) + "px";
}
place(); wide.addEventListener("change", place);
new ResizeObserver(place).observe(totals);

// ------------------------------------------------------------------ start
function setUp(){
  var tall = narrow.matches;
  fig.classList.toggle("tall", tall);
  L = new Layout(rows, tall ? TALL : WIDE);
  move = null; joins = false;
  // the still in the page is the wide drawing; a phone draws its own
  if(tall || svg.getAttribute("data-tall")){
    svg.setAttribute("viewBox", "0 0 " + L.W + " " + L.H);
    svg.setAttribute("data-tall", tall ? "1" : "");
    svg.querySelector(".wg-rule").setAttribute("d", L.body());
    svg.querySelector(".wg-art").children[1].setAttribute("transform", L.mirror());
    redraw();
  }
  index(); reveal(false); show(pick, false);
}
setUp();
narrow.addEventListener("change", setUp);
})(this);
"""
