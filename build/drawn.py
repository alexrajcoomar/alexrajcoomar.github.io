# -*- coding: utf-8 -*-
"""Measure a published drawing back into the figures it is drawn from.

Two drawings on this site say that area is dollars: the journal on
would-you-pass.html and the deposits on afm321-baby-us-investing.html. The
modules that draw them could both be wrong and still agree with their own
pages. This reads neither module: it takes the path data as published, does the
geometry again from the curves alone, and hands back what each area says in
dollars for the build to hold against the record.
"""
import re


def _numbers(s):
    return [float(x) for x in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", s)]


def _path(html, cls):
    m = re.search(r'<path class="%s" d="([^"]*)"' % re.escape(cls), html)
    return m.group(1) if m else ""


def polylines(d):
    """[[(x, y), ...]] from paths of the form M x y l dx dy ..."""
    out = []
    for sub in d.split("M")[1:]:
        n = _numbers(sub.replace("l", " "))
        x, y = n[0], n[1]
        pts = [(x, y)]
        for i in range(2, len(n) - 1, 2):
            x, y = x + n[i], y + n[i + 1]
            pts.append((x, y))
        out.append(pts)
    return out


def _area(pts):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2


# ------------------------------------------------------------ the deposits
def _cubics(d):
    """Every cubic in a path of M, c and s commands, as four absolute points."""
    out, x, y, h = [], 0.0, 0.0, None
    for cmd, args in re.findall(r"([McsL])([^McsL]*)", d):
        n = _numbers(args)
        if cmd in "ML":
            x, y, h = n[0], n[1], None
            continue
        size = 6 if cmd == "c" else 4
        for i in range(0, len(n) - size + 1, size):
            q = n[i:i + size]
            if cmd == "s":
                q = [h[0] - x, h[1] - y] + q if h else [0.0, 0.0] + q
            p = [(x, y), (x + q[0], y + q[1]), (x + q[2], y + q[3]), (x + q[4], y + q[5])]
            out.append(p)
            x, y = p[3]
            h = (2 * x - p[2][0], 2 * y - p[2][1])
    return out


def _sector(p, cx, cy):
    """The area swept from (cx, cy) by one cubic: half the integral of x dy - y dx."""
    x = [a[0] - cx for a in p]
    y = [a[1] - cy for a in p]
    w = lambda i, j: x[i] * y[j] - x[j] * y[i]
    return abs(6 * w(0, 1) + 3 * w(0, 2) + w(0, 3) + 3 * w(1, 2) + 3 * w(1, 3) + 6 * w(2, 3)) / 20


def ring_months(html, centre=500):
    """The area of every month as published: twelve curves to a ring, the last
    ring shorter, each less the ring inside it."""
    whole, last = _cubics(_path(html, "rg-e")), _cubics(_path(html, "rg-open"))
    curves = [_sector(p, centre, centre) for p in whole + last]
    if len(whole) % 12 or not last:
        return []
    return [a - (curves[i - 12] if i >= 12 else 0) for i, a in enumerate(curves)]


# ------------------------------------------------------------- the journal
def journal(html):
    """From the debit half as published: for each vein (a week, in order) the
    square of its length, and the area inside the outline above and below."""
    half = re.search(r'<g id="wg-half">(.*?)</g>', html, re.S)
    if not half:
        return [], [], 0
    veins = polylines(_path(half.group(1), "wv"))
    lobes = polylines(_path(half.group(1), "wo"))
    # one stretch is laid over the whole drawing, across and not down
    k = 1.08
    reach = [((v[-1][0] - v[0][0]) / k) ** 2 + (v[-1][1] - v[0][1]) ** 2 for v in veins]
    mirrored = len(re.findall(r'<use class="wg-(?:dr|cr)" href="#wg-half"', html))
    return reach, [_area(p) for p in lobes], mirrored
