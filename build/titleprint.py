# -*- coding: utf-8 -*-
"""The mark on the About page: a fingerprint whose ridges are the titles of
the published pieces, each title set once and once only.

The ridges follow the zero-pole model that fingerprint work uses for a loop
print: one core, one delta, and an orientation at every point that is half
the difference of the two angles. Lines are laid along that orientation at an
even distance from one another, so where the field crowds a line stops, as a
ridge does. The spacing is not chosen: it is the widest at which every title
still finds a place. Titles are packed from the core outward, independent work
first, then personal, then coursework.

It stands for the work and for nothing about a person: no real print was
used. The build reads the titles back off the page in check 52.
"""
import math

# advance widths of Source Serif 4 at 12 px, in thousandths of an em, read off
# the shipped subset; a title's length only has to be close, because the text
# is fitted to its stretch of ridge
ADVANCE = {
    181: "'",
    229: '’',
    238: ' ',
    288: '!',
    289: '|',
    303: ',.:;·',
    311: 'j',
    323: '-',
    339: 'il',
    340: '[]',
    344: '/\\',
    364: '{}',
    369: '()',
    370: 't',
    373: 'f',
    377: 'I',
    383: 'J',
    389: '"',
    400: '`',
    413: '?',
    464: '*',
    466: 'r',
    475: 's',
    501: 'z',
    515: '_–',
    524: '$',
    525: '#',
    531: 'c',
    535: '+<=>^~',
    539: '0123456789',
    541: 'eé',
    551: 'a',
    555: 'S',
    570: 'g',
    583: 'x',
    588: 'o',
    597: 'Z',
    603: 'v',
    609: 'k',
    611: 'y',
    615: 'q',
    622: 'F',
    625: 'L',
    629: 'd',
    631: 'P',
    632: 'b',
    634: 'p',
    641: 'T',
    642: 'u',
    649: 'E',
    654: 'h',
    655: 'n',
    660: 'B',
    672: 'C',
    678: 'Y',
    680: 'X',
    702: 'R',
    721: 'V',
    724: 'K',
    728: 'A',
    731: '&',
    737: 'G',
    748: 'OQ',
    749: 'D',
    768: 'U',
    778: 'N',
    823: 'H',
    833: '@',
    860: 'w',
    946: 'M',
    949: '%',
    972: 'm',
    1019: 'W',
}
WIDTH = {c: w for w, s in ADVANCE.items() for c in s}
W, H = 520.0, 660.0
CORE, DELTA = (-6.0, 34.0), (150.0, -236.0)      # y runs up; origin at the centre
SIZE = .70                                       # type size over ridge spacing


def _theta(x, y):
    a = math.atan2(y - CORE[1], x - CORE[0]) - math.atan2(y - DELTA[1], x - DELTA[0])
    t = a / 2.0
    # above the core the ridges round into the arch of a fingertip
    lift = max(0.0, min(1.0, (y + 60.0) / 260.0))
    return t - lift * .55 * x / (W / 2.0)


def _inside(x, y):
    ry = H / 2.0
    rx = W / 2.0 * (1.0 + .05 * y / ry)
    return abs(x / rx) ** 2.25 + abs(y / ry) ** 2.25 <= 1.0


def ridges(d):
    """Evenly spaced lines along the field, each a list of points."""
    cell, grid, lines = d, {}, []
    step, near = d / 7.0, .86 * d

    def crowded(x, y, own=None, at=0.0):
        cx, cy = int(math.floor(x / cell)), int(math.floor(y / cell))
        for i in range(cx - 1, cx + 2):
            for j in range(cy - 1, cy + 2):
                for px, py, line, s in grid.get((i, j), ()):
                    if line == own and abs(s - at) < 3.0 * d:
                        continue
                    if (px - x) ** 2 + (py - y) ** 2 < near * near:
                        return True
        return False

    def walk(x, y, sign, own, seen):
        out, s = [], 0.0
        t = _theta(x, y)
        vx, vy = sign * math.cos(t), sign * math.sin(t)
        while len(out) < 900:
            t = _theta(x + vx * step / 2, y + vy * step / 2)
            nx, ny = math.cos(t), math.sin(t)
            if nx * vx + ny * vy < 0:
                nx, ny = -nx, -ny
            if nx * vx + ny * vy < .72:
                break                            # the core itself: no ridge turns on a point
            vx, vy = nx, ny
            x, y, s = x + vx * step, y + vy * step, s + step
            if not _inside(x, y) or crowded(x, y):
                break
            if any((px - x) ** 2 + (py - y) ** 2 < near * near for px, py, ps in seen if abs(ps - sign * s) > 3.0 * d):
                break
            out.append((x, y))
            seen.append((x, y, sign * s))
        return out

    seeds = [(CORE[0], CORE[1] + d * .55)]
    k = 0
    while k < len(seeds):
        x, y = seeds[k]
        k += 1
        if not _inside(x, y) or crowded(x, y):
            continue
        seen = [(x, y, 0.0)]
        fwd = walk(x, y, 1, len(lines), seen)
        back = walk(x, y, -1, len(lines), seen)
        pts = back[::-1] + [(x, y)] + fwd
        for i, (px, py) in enumerate(pts):
            grid.setdefault((int(math.floor(px / cell)), int(math.floor(py / cell))), []).append((px, py, len(lines), i * step))
        lines.append(pts)
        for i in range(0, len(pts), 4):
            t = _theta(*pts[i])
            for side in (1, -1):
                seeds.append((pts[i][0] - side * math.sin(t) * d * 1.001, pts[i][1] + side * math.cos(t) * d * 1.001))
    return [(l, step) for l in lines]


def length(text, size):
    return sum(WIDTH.get(c, 520) for c in text) * size / 1000.0


def pack(groups, d):
    """Titles onto ridges from the core outward: [(ridge, start, length, item)]
    or None when they do not all fit at this spacing."""
    size, gap = d * SIZE, d * .62
    left = [list(g) for g in groups]
    lines = []
    for pts, step in ridges(d):
        far = min(math.hypot(x - CORE[0], y - CORE[1]) for x, y in pts)
        lines.append((far, pts, step))
    lines.sort(key=lambda q: q[0])
    placed, bare = [], []
    for _far, pts, step in lines:
        room = (len(pts) - 1) * step
        here, used = [], 0.0
        while True:
            pick = None
            for g in left:
                fits = [it for it in g if used + length(it[0], size) + (gap if here else 0) <= room]
                if fits:
                    pick = (g, max(fits, key=lambda it: (length(it[0], size), it[0])))
                    break
            if not pick:
                break
            g, it = pick
            g.remove(it)
            used += length(it[0], size) + (gap if here else 0)
            here.append(it)
        if not here:
            bare.append(pts)
            continue
        slack = (room - used) / len(here)
        stretch = min(slack, .16 * sum(length(i[0], size) for i in here) / len(here))
        at = (room - used - stretch * len(here)) / 2.0
        for it in here:
            n = length(it[0], size) + stretch
            placed.append((pts, step, at, n, it))
            at += n + gap
    return None if any(left) else (placed, bare, size)


_FIT = {}


def fit(groups):
    """The widest spacing at which every title is placed: stepped down
    coarsely, then finely over the last step."""
    key = repr(groups)
    if key not in _FIT:
        wide = 24.0
        while wide > 8 and not pack(groups, wide):
            wide -= .8
        if wide <= 8:
            raise SystemExit("titleprint: the titles do not fit")
        d = wide
        for i in range(7, 0, -1):
            if pack(groups, wide + .1 * i):
                d = wide + .1 * i
                break
        _FIT[key] = pack(groups, d) + (d,)
    return _FIT[key]


def _path(pts):
    q = ["M%.1f %.1f" % pts[0]]
    for i in range(1, len(pts) - 1):
        q.append("Q%.1f %.1f %.1f %.1f" % (pts[i] + ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)))
    q.append("L%.1f %.1f" % pts[-1])
    return "".join(q)


def _long(pts):
    """How long _path(pts) is as it is drawn."""
    at, total = pts[0], 0.0
    curve = [(pts[i], ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)) for i in range(1, len(pts) - 1)]
    for c, e in curve + [(None, pts[-1])]:
        was = at
        for k in range(1, 13):
            u = k / 12.0
            q = tuple((1 - u) * (1 - u) * at[n] + 2 * u * (1 - u) * c[n] + u * u * e[n] if c else at[n] + u * (e[n] - at[n])
                      for n in (0, 1))
            total += math.dist(was, q)
            was = q
        at = e
    return total


def svg(groups, esc):
    """groups: lists of (title, url, kind), nearest the core first."""
    placed, bare, size, d = fit(groups)
    defs, marks = [], []
    flip = lambda p: (p[0] + W / 2, H / 2 - p[1])
    for i, (pts, step, at, n, (title, url, kind)) in enumerate(placed):
        a, b = int(at / step), min(len(pts) - 1, int(math.ceil((at + n) / step)))
        seg = [flip(p) for p in pts[a:b + 1]]
        if seg[-1][0] < seg[0][0]:
            seg.reverse()                        # read from the left
        # the baseline sits a third of the type below the ridge's middle
        base = []
        for j, (x, y) in enumerate(seg):
            x0, y0 = seg[max(0, j - 1)]
            x1, y1 = seg[min(len(seg) - 1, j + 1)]
            r = math.hypot(x1 - x0, y1 - y0) or 1.0
            base.append((x - (y1 - y0) / r * size * .32, y + (x1 - x0) / r * size * .32))
        base = base[::3] + ([base[-1]] if (len(base) - 1) % 3 else [])
        # smoothing and the step to the inner side of a curve both shorten the
        # line, and letters that run past its end are not drawn, which cut the
        # last letter off a title: run it on until the whole title has room
        short = n * .985 + 2.0 - _long(base)
        if short > 0:
            (x0, y0), (x1, y1) = base[-2], base[-1]
            r = math.hypot(x1 - x0, y1 - y0) or 1.0
            base.append((x1 + (x1 - x0) / r * short, y1 + (y1 - y0) / r * short))
        defs.append('<path id="tpr%d" d="%s"/>' % (i, _path(base)))
        marks.append('<a href="%s" class="tpr-%s" tabindex="-1"><text><textPath href="#tpr%d" textLength="%.1f">%s</textPath></text></a>'
                     % (esc(url), kind, i, n * .985, esc(title)))
    # where a ridge carries no title it runs on as a plain line
    taken = {}
    for pts, step, at, n, _it in placed:
        taken.setdefault(id(pts), (pts, step, []))[2].append((at, at + n))
    plain = [(pts, d / 7.0, []) for pts in bare] + list(taken.values())
    lines = []
    for pts, step, used in plain:
        at, end = 0.0, (len(pts) - 1) * step
        for a, b in sorted(used) + [(end + size * .5, end)]:
            i, j = int(math.ceil(at / step)), int((a - size * .5) / step)
            if (j - i) * step > size * .45:
                run = [flip(p) for p in pts[i:j + 1]]
                lines.append(_path(run[::4] + ([run[-1]] if (len(run) - 1) % 4 else [])))
            at = b + size * .5
    marks.insert(0, '<path class="tpr-r" d="%s"/>' % "".join(lines))
    return ('<svg class="tpr" viewBox="-6 -6 %d %d" style="--tpr:%.2fpx" aria-hidden="true" focusable="false"><defs>%s</defs>%s</svg>'
            % (W + 12, H + 12, size, "".join(defs), "".join(marks))), len(placed), d


def blind(groups, tags):
    """The same print with the letters taken out, small enough to stand beside
    a table or on a phone, where no letter of the other could be read: each title's stretch of ridge is one stroke, so there is exactly
    one stroke for each piece, and where a ridge carried no title it stays a
    fine line. tags(url) gives the class names a stroke answers to."""
    placed, bare, size, d = fit(groups)
    flip = lambda p: (p[0] + W / 2, H / 2 - p[1])
    strokes, taken = [], {}
    for pts, step, at, n, (_title, url, _kind) in placed:
        # pulled in at both ends by the round cap, so neighbours stay apart
        a = min(len(pts) - 2, max(0, int(math.ceil((at + d * .2) / step))))
        b = max(a + 1, min(len(pts) - 1, int((at + n * .985 - d * .2) / step)))
        seg = [flip(p) for p in pts[a:b + 1]]
        seg = seg[::3] + ([seg[-1]] if (len(seg) - 1) % 3 else [])
        strokes.append('<path class="fpb-s %s" data-s="%s" d="%s"/>' % (tags(url), url.split("#")[0].split(".html")[0], _path(seg)))
        taken.setdefault(id(pts), (pts, step, []))[2].append((at, at + n))
    lines = []
    for pts, step, used in [(pts, d / 7.0, []) for pts in bare] + list(taken.values()):
        at, end = 0.0, (len(pts) - 1) * step
        for a, b in sorted(used) + [(end + size * .5, end)]:
            i, j = int(math.ceil(at / step)), int((a - size * .5) / step)
            if (j - i) * step > size * .9:
                run = [flip(p) for p in pts[i:j + 1]]
                lines.append(_path(run[::4] + ([run[-1]] if (len(run) - 1) % 4 else [])))
            at = b + size * .5
    return ('<svg class="fpb" viewBox="-6 -6 %d %d" style="--fpb:%.2f" aria-hidden="true" focusable="false">'
            '<path class="fpb-r" d="%s"/>%s</svg>' % (W + 12, H + 12, d, "".join(lines), "".join(strokes)))
