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
claim_lines()  Consulting: one line for each claim an audit run filed, and
             what became of it.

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


def zero(n_over, n_under, over, under, label, shut=None):
    """over and under are (figure, words) for the two halves; shut is the
    figure and words the nought shows while it is whole. A reader with a
    script can pull the halves apart; without one it stands with both named."""
    up = "".join(zero_strokes(n_over))
    lo = "".join(zero_strokes(n_under)) if n_under != n_over else None
    half = ('<use href="#z-up" transform="matrix(1 0 0 -1 0 %d)"/>' % ZH if lo is None
            else '<path transform="matrix(1 0 0 -1 0 %d)" d="%s"/>' % (ZH, lo))
    return (f'<figure class="fig fig-zero"><div class="z-box" role="img" aria-label="{label}">'
            f'<svg viewBox="0 0 {ZW} {ZH}" fill="none" aria-hidden="true" focusable="false"><g class="z-over"><path id="z-up" d="{up}"/></g>'
            f'<g class="z-under">{half}</g><path class="z-axis" d="M-70 {ZH // 2}H{ZW + 70}"/></svg>'
            f'<p class="z-a" aria-hidden="true"><span>{over[1]}</span><b>{over[0]}</b></p>'
            f'<p class="z-b" aria-hidden="true"><b>{under[0]}</b><span>{under[1]}</span></p>'
            + (f'<p class="z-c jsonly" aria-hidden="true"><b>{shut[0]}</b><span>{shut[1]}</span></p>'
               f'<input class="z-pull jsonly" type="range" min="0" max="100" value="0" aria-label="Pull the zero apart" '
               f'data-shut="Whole. {shut[1]}, {shut[0]}" data-open="Apart. {over[0]}, {over[1]}. {under[0]}, {under[1]}">' if shut else "")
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


# ------------------------------------------------------- the claim lines
CL_W, CL_GATE, CL_PITCH, CL_SWAY, CL_PAD = 720, 300, 3.0, 13.0, 13.0
CL_FATES = ("HELD", "NARROWED", "CONTESTED", "UNDETERMINED", "KILLED")
CL_DOUBT = ("CONTESTED", "UNDETERMINED")


def claim_lines(claims, rests):
    """claims: id to fate, in the order filed; rests: the ids the verdict
    rests on. Every claim enters at one pitch and meets the attack at the
    rule. One that held goes on; one that was narrowed goes on thinner; one
    left in doubt goes on dotted; one that was killed stops there. The lines
    the verdict rests on run on to it, broken where the claim did not hold."""
    loose = {f: [k for k, v in claims.items() if v == f and k not in rests] for f in CL_FATES}
    order = loose["HELD"] + [k for k in claims if k in rests] + [k for f in CL_FATES[1:] for k in loose[f]]
    n, first = len(order), len(loose["HELD"])
    H = (n - 1) * CL_PITCH + 2 * (CL_SWAY + CL_PAD)
    mid, basis = H / 2, [k for k in order if k in rests]
    before, after = {}, {}

    def to(x0, y0, x1, y1):
        # a smooth step from one level to another, as one cubic
        w = (x1 - x0) / 3.0
        return "C%s %s %s %s %s %s" % (_n(x0 + w), _n(y0), _n(x1 - w), _n(y1), _n(x1), _n(y1))
    for i, k in enumerate(order):
        fate, on = claims[k], k in rests
        y = mid + (i - (n - 1) / 2.0) * CL_PITCH
        neck = mid + (i - first - 1) * CL_PITCH * .86
        turn = CL_GATE * .7
        before.setdefault("b" if on else fate[0].lower(), []).append(
            "M0 %s" % _n(y - CL_SWAY) + to(0, y - CL_SWAY, turn, y + CL_SWAY) + to(turn, y + CL_SWAY, CL_GATE, neck))
        if on:
            end, x1 = mid + (basis.index(k) - (len(basis) - 1) / 2.0) * 9, CL_W
        elif fate == "KILLED":
            continue
        else:
            end, x1 = neck + (-13 if i < first else 13), CL_W * .8
        way = ("bx" if fate == "KILLED" or fate in CL_DOUBT else "b") if on else ("d" if fate in CL_DOUBT else fate[0].lower())
        after.setdefault(way, []).append("M%d %s" % (CL_GATE, _n(neck)) + to(CL_GATE, neck, CL_GATE + (x1 - CL_GATE) * .72, end) + "H%d" % x1)
    draw = lambda part, d: "".join('<path class="cl-%s %s" d="%s"/>' % (k, part, "".join(v)) for k, v in d.items())
    return ('<svg viewBox="0 0 %d %s" style="height:%spx" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
            '<path class="cl-gate" d="M%d 0V%s"/>%s%s</svg>'
            % (CL_W, _n(H), _n(H), CL_GATE, _n(H), draw("in", before), draw("out", after)))
