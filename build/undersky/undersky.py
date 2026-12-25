# -*- coding: utf-8 -*-
"""The undersky, the ground behind the pages: what its script is given to draw.

The ground is the globe's far side laid flat, so what it is given is the
globe's own marks and nothing else: six bytes each, the longitude and the
latitude in 65,536ths and sixteen bits, one for each set of pieces that shares
the mark, the last for a mark the globe draws open (coursework). A mark that
several pieces share belongs to a set when one of them does. The script works
the lines of equal density out of these marks with the Atlas's own kernel
(atlas.scalar_field), which is given to it here rather than typed there.

The sets are the five roles, the pieces on Selected, and the three groups of
the list on Work. On the pages that have no globe the ground turns until as
many of a set's marks as can be stand in the margins, where nothing is read:
"turns" gives each set that turn, as a quaternion from the globe's own axes to
the reader's (right, up, towards the reader), found here once.

Over the marks stand the stars, one for each piece, at the place the Atlas gives
the piece. A star is sized as the piece's line on the globe's ring is, by the
root of its words over the most there are, and carries the piece's address and
the name the globe calls it by. "links" are the links the pieces make to one
another, as Work draws them, each from the piece whose words make it.

pack(points, sets, open_, works, links), open_ being the pieces whose marks are
drawn open, works {slug, place, words, url, name} for each star and links pairs
of slugs, gives {"names", "kernel", "turns", "q", "stars", "links"}. A star is
[x, y, z, size, sets, url, name], sets a bit for each set that lists it."""
import base64
import math
import zlib

import atlas

OPEN = 15                       # the bit of a mark that is drawn open

# the margins, in radii of the circle the far side begins at: from just past the
# column's edge to where a window 2,000 px wide ends, and as far up and down
SIDE = (1.03, 1.10, 1.24, 1.44)
TALL = (0.62, 0.92)


def _place(q):
    x, y, z = q["p"]
    size = math.sqrt(x * x + y * y + z * z) or 1.0
    return x / size, y / size, z / size


def _of(q):
    return set([q["s"]] + [o["s"] for o in q.get("owners") or []])


def _ramp(a, b, v):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _turned(q, v):
    """v turned by the quaternion q (w, x, y, z)."""
    w, a, b, c = q
    x, y, z = v
    s, t, u = 2 * (b * z - c * y), 2 * (c * x - a * z), 2 * (a * y - b * x)
    return x + w * s + b * u - c * t, y + w * t + c * s - a * u, z + w * u + a * t - b * s


def _in_margins(q, marks):
    """How much of these (place, weight) pairs stands in the margins when the ground is turned by q."""
    total = 0.0
    for v, many in marks:
        x, y, z = _turned(q, v)
        if z > 0.2 or z < -0.995:
            continue
        x, y = abs(x) / (1 + z), abs(y) / (1 + z)
        if SIDE[0] < x < SIDE[3] and y < TALL[1]:
            total += many * _ramp(SIDE[0], SIDE[1], x) * (1 - _ramp(SIDE[2], SIDE[3], x)) * (1 - _ramp(TALL[0], TALL[1], y))
    return total


def _times(a, b):
    return (a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3], a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
            a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1], a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0])


def _about(axis, angle):
    out = [math.cos(angle / 2), 0.0, 0.0, 0.0]
    out[axis + 1] = math.sin(angle / 2)
    return tuple(out)


def turn(marks):
    """The turn that brings the most of these marks into the margins: every
    fifteen degrees round three axes with a mark in six, then smaller steps from
    the best three with all of them."""
    few = [(v, 1) for v in marks[::max(1, len(marks) // 40)]]
    best = []
    for i in range(24):
        yaw = _about(1, math.pi * i / 12)
        for j in range(-6, 7):
            tilt = _times(_about(0, math.pi * j / 12), yaw)
            for k in range(12):
                q = _times(_about(2, math.pi * k / 12), tilt)
                best.append((_in_margins(q, few), q))
    best.sort(key=lambda b: -b[0])
    every, top = [(v, 1) for v in marks], None
    for _, q in best[:3]:
        score, step = _in_margins(q, every), math.pi / 24
        while step > 0.004:
            near = [_times(_about(axis, way * step), q) for axis in (0, 1, 2) for way in (-1, 1)]
            tried = max(((_in_margins(n, every), n) for n in near), key=lambda b: b[0])
            if tried[0] > score:
                score, q = tried
            else:
                step /= 2
        if top is None or score > top[0]:
            top = (score, q)
    return [round(c, 4) for c in top[1]]


def pack(points, sets, open_, works, links):
    marks, own = bytearray(), [set(s["pieces"]) for s in sets]
    if len(sets) > OPEN:
        raise ValueError("a mark has %d bits for the sets, and there are %d" % (OPEN, len(sets)))
    inside = [[] for _ in sets]
    for q in points:
        x, y, z = _place(q)
        lon = int(round((math.atan2(x, z) + math.pi) / (2 * math.pi) * 65535))
        lat = int(round((math.asin(max(-1.0, min(1.0, y))) + math.pi / 2) / math.pi * 65535))
        bits, of = (1 << OPEN) if q["s"] in open_ else 0, _of(q)
        for i, pieces in enumerate(own):
            if of & pieces:
                bits |= 1 << i
                inside[i].append((x, y, z))
        marks += bytes((lon & 255, lon >> 8, lat & 255, lat >> 8, bits & 255, bits >> 8))
    longest, at, stars = max(p["words"] for p in works), {}, []
    for i, p in enumerate(works):
        at[p["slug"]] = i
        stars.append([round(c, 4) for c in _place({"p": p["place"]})] + [round(math.sqrt(p["words"] / longest), 3),
                     sum(1 << k for k, mine in enumerate(own) if p["slug"] in mine), p["url"], p["name"]])
    return {"names": [s["id"] for s in sets], "turns": [turn(m) for m in inside],
            "kernel": [atlas.FIELD_K1, atlas.FIELD_W2, atlas.FIELD_K2, atlas.FIELD_CUT, atlas.FIELD_GAIN],
            "q": base64.b64encode(zlib.compress(bytes(marks), 9)).decode("ascii"),
            "stars": stars, "links": [[at[a], at[b]] for a, b in links]}
