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
price_steps()  Data: one product's purchases and sales, a stroke for each
             unit. A step's height is its price and its length is what the
             average lets it weigh.

The forest behind the audit readings is drawn by site.js, from the places
the four readings already hold on the page.
"""
import math


def _n(x, d=1):
    s = ("%.*f" % (d, x)).rstrip("0").rstrip(".") if d else "%d" % round(x)
    return "0" if s in ("-0", "") else s


# ------------------------------------------------------------- the zero
ZW, ZH = 1000, 1190           # the nought's box
OX, OY = 408, 589             # its outer half width and half height
IX, IY = 206, 520             # its inner ones: thick at the sides, thin at the crown
ZROWS, ZGAP = 18, 8           # lines side by side in the band, and the space between two strokes of a line


def zero_strokes(n):
    """n strokes in the upper half, laid end to end along the curve in lines
    side by side, as an engraver cuts a figure. The lines share the strokes out
    by their length, so a stroke is as long on one as on another and each can
    be counted. A line starts and ends on the cut, where the halves part."""
    P, lines = 720, []
    for j in range(ZROWS):
        t = (j + .5) / ZROWS
        ax, ay, far = OX + (IX - OX) * t, OY + (IY - OY) * t, [0.0]
        for i in range(P):
            a, b = math.pi * i / P, math.pi * (i + 1) / P
            far.append(far[-1] + math.hypot(ax * (math.cos(b) - math.cos(a)), ay * (math.sin(b) - math.sin(a))))
        lines.append((ax, ay, far))
    whole = sum(l[2][-1] for l in lines)
    share = [n * l[2][-1] / whole for l in lines]
    count = [int(x) for x in share]
    for j in sorted(range(ZROWS), key=lambda j: count[j] - share[j])[:n - sum(count)]:
        count[j] += 1
    out = []
    for (ax, ay, far), k in zip(lines, count):
        def at(d):
            """The angle a length along the line leads to."""
            lo, hi = 0, P
            while hi - lo > 1:
                m = (lo + hi) // 2
                lo, hi = (m, hi) if far[m] <= d else (lo, m)
            return math.pi * (lo + (d - far[lo]) / (far[hi] - far[lo])) / P
        for q in range(k):
            a = at(far[-1] * q / k + (ZGAP / 2 if q else 0))
            b = at(far[-1] * (q + 1) / k - (ZGAP / 2 if q < k - 1 else 0))
            h, x, y = (b - a) / 3, ZW / 2 + ax * math.cos(a), ZH / 2 - ay * math.sin(a)
            u, v = ZW / 2 + ax * math.cos(b), ZH / 2 - ay * math.sin(b)
            out.append("M%s %sc%s" % (_n(x), _n(y), " ".join(_n(c) for c in (
                -ax * math.sin(a) * h, -ay * math.cos(a) * h, u + ax * math.sin(b) * h - x, v + ay * math.cos(b) * h - y, u - x, v - y)).replace(" -", "-")))
    return out


def zero(n_over, n_under, over, under, label, shut=None):
    """over and under are (figure, words) for the two halves; shut is the
    figure and words the nought shows while it is whole. A reader with a
    script can pull the halves apart; without one it stands with both named."""
    up = "".join(zero_strokes(n_over))
    lo = "".join(zero_strokes(n_under)) if n_under != n_over else None
    half = ('<use href="#z-up" transform="matrix(1 0 0 -1 0 %d)"/>' % ZH if lo is None
            else '<path transform="matrix(1 0 0 -1 0 %d)" d="%s"/>' % (ZH, lo))
    return (f'<figure class="fig fig-zero"><div class="z-box"><div class="z-pic" role="img" aria-label="{label}">'
            f'<svg viewBox="0 0 {ZW} {ZH}" fill="none" aria-hidden="true" focusable="false"><g class="z-over"><path id="z-up" d="{up}"/></g>'
            f'<g class="z-under">{half}</g><path class="z-axis" d="M-70 {ZH // 2}H{ZW + 70}"/></svg>'
            f'<p class="z-a" aria-hidden="true"><span>{over[1]}</span><b>{over[0]}</b></p>'
            f'<p class="z-b" aria-hidden="true"><b>{under[0]}</b><span>{under[1]}</span></p>'
            + (f'<p class="z-c jsonly" aria-hidden="true"><b>{shut[0]}</b><span>{shut[1]}</span></p></div>'
               f'<input class="hand z-pull jsonly" type="range" min="0" max="100" value="100" aria-label="Pull the zero apart" '
               f'data-shut="Whole. The totals differ by {shut[0]}." data-open="Apart. {over[0]}, {over[1]}. {under[0]}, {under[1]}.">' if shut else "</div>")
            + '</div>')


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
    # a level's label keeps off a way that runs level across the map
    level = {Y(a[1]) for _k, way in reads for a, b in zip(way, way[1:]) if a[1] == b[1] and 0 < Y(a[1]) < H}
    v = math.ceil(lo / step) * step
    while v < hi:
        pts = contour(v)
        if len(pts) > 1:
            if abs(v / index - round(v / index)) < 1e-9:
                main.append(path(pts))
                # the label rides its line where a slope across the map meets it
                # and keeps out of the room over the way's right end, where the value stands
                mid = min(pts, key=lambda p: abs(p[1] - H * (.78 - .5 * p[0] / W)) + (1000 if not 45 < p[0] < W - 45 else 0)
                          + (500 if any(abs(p[1] - y) < .07 * H or (p[0] > .8 * W and 0 < y - p[1] < .25 * H) for y in level) else 0))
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


# ------------------------------------------------------- the price steps
def step_scale(cost, sell):
    """The price at the foot and at the top of a product's drawing. A step's
    average is where its level line balances it, which holds from any foot,
    so the foot is set to leave the lowest price something to stand on."""
    ps = [p for _u, p in cost + sell]
    lo, hi = min(ps), max(ps)
    return lo - .36 * (hi - lo), hi + .06 * (hi - lo)


def price_steps(lines, scale, weighted=True):
    """One half of the drawing, as the two paths site.js also writes: a
    stroke for each unit, and the step each line makes. Weighted, a line is
    as long as its units; counted equally, every line is as long as the next,
    and a heavy one shows as strokes crowded into the same room."""
    lo, hi = scale
    Y = lambda p: (hi - p) / (hi - lo) * 100
    whole = float(sum(u for u, _p in lines))
    x, units, tops = 0.0, [], []
    for u, p in lines:
        w = 1000 * (u / whole if weighted else 1.0 / len(lines))
        y = Y(p)
        h = _n(100 - y, 2)
        units.append("M%s 100v-%s" % (_n(x + w / u / 2, 2), h) + ("m%s %sv-%s" % (_n(w / u, 3), h, h)) * (u - 1))
        tops.append("M%s %sh%s" % (_n(x, 2), _n(y, 2), _n(w, 2)))
        x += w
    return "".join(units), "".join(tops)
