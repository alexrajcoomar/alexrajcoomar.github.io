# -*- coding: utf-8 -*-
"""The drawings on the home page, one per role, in one engraved line.

Each takes its figures from the records build_site.py already reads and
returns markup. Positions are per cent of the drawing or units of its view
box, so a drawing is the same drawing at every width, and the words on it
are HTML set over the lines, so they keep the size of the text around them.

zero(n)      Tax: an engraved nought, one stroke for each dollar of the
             doubled slip above the centre line and one for each dollar of
             the missing slip below it.
value_map()  FP&A: contours of value over the two assumptions, read off the
             grid build/valuation.py recorded.
price_lines()  Data: every purchase and selling line as one stroke, drawn
             under both ways of averaging.

The forest behind the audit readings is drawn by site.js, from the places
the four readings already hold on the page.
"""
import math


def _n(x, d=1):
    s = ("%.*f" % (d, x)).rstrip("0").rstrip(".") if d else "%d" % round(x)
    return "0" if s in ("-0", "") else s


# ------------------------------------------------------------- the zero
ZW, ZH = 1000, 1190           # the nought's box
OX, OY = 494, 589             # its outer half width and half height
IX, IY = 262, 462             # its inner ones: thick at the sides, thin at the crown


def zero_strokes(n):
    """n strokes round the upper half. Each crosses the band from the outer
    edge to the inner one, and the slow and quick swings of its angle are
    what gather neighbours into the pattern."""
    out, seg = [], 5
    for k in range(n):
        a = (k + .5) / n * math.pi

        def at(t):
            th = a + .085 * math.sin(20 * a) * math.sin(3 * math.pi * t) + .115 * math.sin(2 * math.pi * t) * math.sin(2 * a)
            r = .5 + .5 * math.cos(math.pi * t)
            return (ZW / 2 + (IX + (OX - IX) * r) * math.cos(th), ZH / 2 - (IY + (OY - IY) * r) * math.sin(th))
        h, d = 1.0 / seg, []
        x, y = at(0)
        d.append("M%d %d" % (round(x), round(y)))
        px, py = round(x), round(y)
        for i in range(seg):
            t0, t1, e = i * h, (i + 1) * h, 1e-4
            p0, p1 = at(t0), at(t1)
            v0 = [(b - c) / (2 * e) for b, c in zip(at(min(1, t0 + e)), at(max(0, t0 - e)))]
            v1 = [(b - c) / (2 * e) for b, c in zip(at(min(1, t1 + e)), at(max(0, t1 - e)))]
            q = [p0[0] + v0[0] * h / 3 - px, p0[1] + v0[1] * h / 3 - py, p1[0] - v1[0] * h / 3 - px, p1[1] - v1[1] * h / 3 - py,
                 p1[0] - px, p1[1] - py]
            q = [int(round(v)) for v in q]
            d.append("c" + " ".join(str(v) for v in q).replace(" -", "-"))
            px, py = px + q[4], py + q[5]
        out.append("".join(d))
    return out


def zero(n_over, n_under, over, under, label):
    """over and under are (figure, words) for the two halves."""
    up = "".join(zero_strokes(n_over))
    lo = "".join(zero_strokes(n_under)) if n_under != n_over else None
    half = ('<use href="#z-up" transform="matrix(1 0 0 -1 0 %d)"/>' % ZH if lo is None
            else '<path transform="matrix(1 0 0 -1 0 %d)" d="%s"/>' % (ZH, lo))
    return (f'<figure class="fig fig-zero"><div class="z-box" role="img" aria-label="{label}">'
            f'<svg viewBox="0 0 {ZW} {ZH}" fill="none" aria-hidden="true" focusable="false"><g class="z-over"><path id="z-up" d="{up}"/></g>'
            f'<g class="z-under">{half}</g><path class="z-axis" d="M-70 {ZH // 2}H{ZW + 70}"/></svg>'
            f'<p class="z-a" aria-hidden="true"><span>{over[1]}</span><b>{over[0]}</b></p>'
            f'<p class="z-b" aria-hidden="true"><b>{under[0]}</b><span>{under[1]}</span></p></div>')


# --------------------------------------------------------- the value map
def _cross(level, a, b):
    return (level - a) / (b - a)


def value_map(grid, close, reads, step=1.0, index=10):
    """grid: rows of value by terminal growth, columns by growth share.
    Returns the svg and a function placing a (growth, share) point."""
    gs = grid["growth_capex_share_percent"]
    tg = [t / 10.0 for t in grid["terminal_growth_tenths_of_a_percent"]]
    V = grid["rows"]
    W, H = 1000, 460
    X = lambda t: (t - tg[0]) / (tg[-1] - tg[0]) * W
    Y = lambda g: H - (g - gs[0]) / (gs[-1] - gs[0]) * H

    def contour(level):
        """Where each recorded row crosses the level, joined in order. Value
        rises along both axes, so a level crosses each line once at most."""
        pts = []
        for j, g in enumerate(gs):                       # along a share, across growth
            for i in range(len(tg) - 1):
                a, b = V[i][j], V[i + 1][j]
                if a <= level < b:
                    pts.append((X(tg[i] + (tg[i + 1] - tg[i]) * _cross(level, a, b)), Y(g)))
        for i, t in enumerate(tg):                       # along a growth, across share
            for j in range(len(gs) - 1):
                a, b = V[i][j], V[i][j + 1]
                if a <= level < b:
                    pts.append((X(t), Y(gs[j] + (gs[j + 1] - gs[j]) * _cross(level, a, b))))
        pts.sort(key=lambda p: (p[1], -p[0]))
        return pts

    def path(pts):
        return "M" + "L".join("%s %s" % (_n(x), _n(y)) for x, y in pts)
    lo, hi = min(map(min, V)), max(map(max, V))
    fine, main, labels = [], [], []
    v = math.ceil(lo / step) * step
    while v < hi:
        pts = contour(v)
        if len(pts) > 1:
            if abs(v / index - round(v / index)) < 1e-9:
                main.append(path(pts))
                # the label rides its line where a slope across the map meets it
                mid = min(pts, key=lambda p: abs(p[1] - H * (.78 - .5 * p[0] / W)) + (1000 if not 45 < p[0] < W - 45 else 0))
                labels.append((int(round(v)), mid[0] / W * 100, mid[1] / H * 100))
            else:
                fine.append(path(pts))
        v += step
    cl = contour(close)
    region = path(cl) + "L%d %s" % (W, _n(cl[-1][1])) + "L%d 0Z" % W if cl else ""
    svg = (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
           f'<path class="vm-reach" d="{region}"/><path class="vm-fine" d="{"".join(fine)}"/><path class="vm-main" d="{"".join(main)}"/>'
           f'<path class="vm-close" d="{path(cl)}"/>'
           + "".join('<path class="vm-way vm-%s" d="%s"/>' % (k, "M" + "L".join("%s %s" % (_n(X(t)), _n(Y(g))) for t, g in way)) for k, way in reads)
           + "</svg>")
    return svg, labels, cl, (lambda t, g: (X(t) / W * 100, Y(g) / H * 100)), len(fine) + len(main)


# ------------------------------------------------------- the price lines
PL_TOP, PL_BOT = 1.40, .64            # price over average price, top and foot of a column
LEVEL = (PL_TOP - 1.0) / (PL_TOP - PL_BOT)


def price_lines(prods, avgs):
    """One stroke per recorded line, a small drawing per product. Height is
    the line's price against that product's average selling price, which is
    the level rule; length is the line's weight in the average: every line
    alike, or by the units it moved."""
    W, H = 24, 300
    Y = lambda r: (PL_TOP - r) / (PL_TOP - PL_BOT) * H
    out = []
    for i, q in enumerate(prods):
        g = ""
        for how in (0, 1):
            c_av, s_av = avgs[i][how]
            d = {}
            for key in ("cost", "sell"):
                wt = [1.0 if how == 0 else float(u) for u, _p in q[key]]
                big = max(wt)
                bits = []
                for w, (_u, p) in zip(wt, q[key]):
                    ln = 20 * (.42 if how == 0 else max(.16, w / big))
                    bits.append("M%s %sh%s" % (_n(2 if key == "cost" else 22 - ln), _n(Y(p / 100.0 / s_av)), _n(ln)))
                d[key] = "".join(bits)
            g += ('<g class="w%d"><path class="pl-s" d="%s"/><path class="pl-c" d="%s"/><path class="pl-a" d="M0 %sh24"/></g>'
                  % (how, d["sell"], d["cost"], _n(Y(c_av / s_av))))
        out.append('<svg viewBox="0 0 %d %d" preserveAspectRatio="none" aria-hidden="true" focusable="false">%s</svg>' % (W, H, g))
    return out
