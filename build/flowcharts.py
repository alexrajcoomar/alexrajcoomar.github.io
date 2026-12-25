# -*- coding: utf-8 -*-
"""The flowcharts inside the pieces, drawn at build time from their own source.

Eight pieces carry fifteen diagrams written as Mermaid source in a
`<pre><code class="language-mermaid">` block. Nothing on this site runs
Mermaid, so readers were shown the source. This module reads the statements
those fifteen diagrams use, lays each graph out in ranks, and writes it as
inline SVG beside the source, which stays in the file, hidden, as the record
the drawing is made from.

Each diagram is drawn twice, and the stylesheet shows one of the two:

  wide     ranks across or down a 704px column, the width of a converted
           note's text column at every screen from 768px up
  narrow   one column to read down, 342px wide, for a phone: every step is a
           block, a rule runs down from it to what follows, and an edge that
           rejoins a later step comes back in on the right

There are no boxes. A question is set in the serif, a step in the sans, and
the words on an edge in the accent. No word is written here: every label is
the source's, and check 68 reads both drawings back against the source.

Anything the reader below does not know is refused rather than skipped, so a
new kind of statement fails the build instead of leaving a step out.
"""
import html
import re

FENCE = re.compile(
    r'<pre(?: hidden)?><code class="language-mermaid">(.*?)</code></pre>'
    r'(?:\n<!--__flow-->.*?<!--/__flow-->)?', re.S)
WIDE, NARROW = 704, 342


class Unread(ValueError):
    """A statement this module has no drawing for."""


# ---------------------------------------------------------------- reading --
_NODE = re.compile(r'([A-Za-z][A-Za-z0-9_]*)\s*(?:\["([^"]*)"\]|\{"([^"]*)"\})?')
_LINK = re.compile(r'\s*(-->|-\.->)\s*(?:\|"([^"]*)"\|)?\s*')
_GROUP = re.compile(r'subgraph\s+([A-Za-z][A-Za-z0-9_]*)\s*\["([^"]*)"\]$')


def parse(source):
    """The graph a source describes: its direction, its nodes in the order
    they are first named, its edges in the order they are written, and the
    groups that hold some of the nodes."""
    lines = [ln.strip() for ln in source.strip().split("\n")]
    m = re.match(r"(?:flowchart|graph)\s+(TD|LR)$", lines[0])
    if not m:
        raise Unread(lines[0])
    g = {"dir": m.group(1), "nodes": {}, "edges": [], "groups": []}
    group = None

    def node(m):
        nid = m.group(1)
        label = m.group(2) if m.group(2) is not None else m.group(3)
        n = g["nodes"].setdefault(nid, {"id": nid, "label": None, "ask": False})
        if label is not None:
            n["label"], n["ask"] = label, m.group(3) is not None
        if group is not None and nid not in group["nodes"] and label is not None:
            group["nodes"].append(nid)
        return nid

    for ln in lines[1:]:
        if not ln:
            continue
        m = _GROUP.match(ln)
        if m:
            group = {"id": m.group(1), "label": m.group(2), "nodes": []}
            g["groups"].append(group)
            continue
        if ln == "end":
            group = None
            continue
        m = _NODE.match(ln)
        if not m:
            raise Unread(ln)
        at, pos = node(m), m.end()
        while pos < len(ln):
            link = _LINK.match(ln, pos)
            nxt = _NODE.match(ln, link.end()) if link else None
            if not nxt:
                raise Unread(ln)
            to = node(nxt)
            g["edges"].append({"a": at, "b": to, "label": link.group(2), "dashed": link.group(1) != "-->"})
            at, pos = to, nxt.end()
    for n in g["nodes"].values():
        if n["label"] is None:
            raise Unread("%s is never given a label" % n["id"])
    for x in list(g["nodes"].values()) + g["edges"] + g["groups"]:
        x["label"] = plain(x["label"])
    return g


def plain(label):
    """A label as the site sets it: the pages carry no em dash, so one between
    two parts is a colon, and a pair round an aside is two commas. The words
    are the source's, and the source keeps its own."""
    if not label or "\u2014" not in label:
        return label
    mark = "," if label.count("\u2014") > 1 else ":"
    return re.sub(r"\s*\u2014\s*(<br\s*/?>)?\s*", lambda m: mark + (m.group(1) or " "), label)


# ------------------------------------------------------------------- type --
# advance widths in thousandths of an em, read in the browser at the sizes the
# drawings use, because both faces change their widths with their size: Inter
# at 13px and weight 500, Source Serif 4 at 16.5px
_INTER = {252: "ijl", 266: " I", 277: "’", 304: ",.:·!", 314: "';", 340: "t", 370: "()[]/", 379: "f", 387: "r",
          415: "1", 463: "-", 494: '"', 500: "–", 527: "?", 539: "s", 559: "xkz", 567: "La", 575: "7Jvyc", 588: "eF",
          602: "nhu5Eo", 618: "2bdgpq", 629: "3869", 640: "#ZP", 648: "0$SR", 656: "&T4B", 667: "+=~", 692: "KY",
          708: "XAV", 722: "D", 737: "CU", 750: "HGN", 768: "OQ", 829: "w", 888: "m", 913: "M", 954: "→", 1000: "%\u2014W"}
_SERIF = {181: "'", 218: "’", 235: " ", 262: ",./", 282: "[]!j", 302: "()·:;", 316: "il-", 339: "f", 351: "t",
          370: 'JI"', 415: "?", 442: "r1", 452: "s", 476: "z", 492: "7", 507: "c", 523: "e25368S$#–", 529: "a40g9+=~",
          557: "xvy", 569: "okZ", 591: "bdpqLF", 604: "Pu", 624: "BEhnT", 649: "CY", 672: "→XR", 695: "KDVA", 720: "GU&",
          735: "OQ", 754: "N", 803: "H", 815: "w\u2014", 925: "mM%", 984: "W"}
_ADV = {k: {c: w for w, cs in t.items() for c in cs} for k, t in (("s", _INTER), ("q", _SERIF))}

# class, face, size, leading; the narrow drawing sets its words a pixel or two
# larger, so a 320px screen still draws the smallest of them at 11px
STYLE = {"wide": {"q": ("q", 16.5, 20), "h": ("s", 13, 17), "s": ("s", 13, 17), "b": ("s", 13, 17), "l": ("s", 12.25, 15.5), "g": ("s", 13, 17)},
         "narrow": {"q": ("q", 18, 22), "h": ("s", 14.5, 19), "s": ("s", 14.5, 19), "b": ("s", 14.5, 19), "l": ("s", 14, 18), "g": ("s", 14.5, 19)}}


def _width(text, cls, size):
    face, px, _ = STYLE[size][cls]
    return sum(_ADV[face].get(c, 600) for c in text) * px / 1000.0 * (1.025 if cls in "hg" else 1.0)


def _caps(text):
    return re.sub(r"[^A-Za-z]", "", text).isupper()


def _lines(label, cls, size, limit, flow=False):
    """The label in lines no wider than limit. The source's own breaks are
    kept where they fit; where one does not, and on the narrow drawing, a
    sentence the source broke only to fit a box runs on and is set afresh."""
    parts = re.split(r"<br\s*/?>", label)
    if flow or any(_width(p, cls, size) > limit for p in parts):
        joined = [parts[0]]
        for p in parts[1:]:
            if cls == "s" and _caps(joined[-1]):
                # capitals are a heading: they run on into capitals only
                if _caps(p) and not joined[-1].endswith("."):
                    joined[-1] += " " + p
                else:
                    joined.append(p)
                continue
            if (re.match(r"[a-z]", p) and not re.match(r"[a-z]\. ", p) or joined[-1].endswith(",")
                    or cls in "ql" and not re.search(r"[.:;?!]$", joined[-1])):
                joined[-1] += " " + p
            else:
                joined.append(p)
        parts = joined
    out, heading = [], cls == "s" and len(parts) > 1
    for i, part in enumerate(parts):
        c = cls
        if cls == "s" and len(parts) > 1:
            # a label that opens in capitals carries its own heading
            heading = heading and _caps(part)
            if i == 0:
                headed = heading
            c = ("h" if heading else "b") if headed else "s"
        line = ""
        for w in re.sub(r" \u2014", "\u00a0\u2014", part).split(" "):
            trial = (line + " " + w).strip()
            if line and _width(trial, c, size) > limit:
                out.append((line, c)); line = w
            else:
                line = trial
        out.append((line, c))
    return out


class Block(object):
    """A run of lines that moves as one: a node with the words of the edge
    into it above it, or those words alone."""

    def __init__(self, size, node=None, label=None, limit=200, flow=False):
        self.node, self.size, self.rows = node, size, []
        self.lab = _lines(label, "l", size, limit, flow) if label else []
        # a question is set larger, and is given the longer line that asks for
        ask = bool(node and node["ask"])
        body = _lines(node["label"], "q" if ask else "s", size, limit * (1.12 if ask and not flow else 1), flow) if node else []
        y = 0.0
        for text, cls in self.lab + body:
            lead = STYLE[size][cls][2]
            if self.lab and len(self.rows) == len(self.lab) and body:
                y += 2
            self.rows.append((text, cls, y + lead * 0.76))
            y += lead
        self.h = y
        self.w = max([_width(t, c, size) for t, c, _ in self.rows] or [0.0])


# ---------------------------------------------------------------- drawing --
def _n(v):
    s = "%.1f" % v
    return s[:-2] if s.endswith(".0") else s


def _path(points, r=5.0):
    """A polyline with its corners rounded; a None breaks the line."""
    out, run = [], []

    def flush():
        if len(run) < 2:
            return
        out.append("M%s %s" % (_n(run[0][0]), _n(run[0][1])))
        for i in range(1, len(run) - 1):
            (ax, ay), (bx, by), (cx, cy) = run[i - 1], run[i], run[i + 1]
            la, lc = abs(ax - bx) + abs(ay - by), abs(cx - bx) + abs(cy - by)
            k = min(r, la / 2, lc / 2)
            if k < 0.6:
                out.append("L%s %s" % (_n(bx), _n(by)))
                continue
            p = (bx + (ax - bx) / la * k, by + (ay - by) / la * k)
            q = (bx + (cx - bx) / lc * k, by + (cy - by) / lc * k)
            out.append("L%s %sQ%s %s %s %s" % (_n(p[0]), _n(p[1]), _n(bx), _n(by), _n(q[0]), _n(q[1])))
        out.append("L%s %s" % (_n(run[-1][0]), _n(run[-1][1])))

    last = None
    for p in points:
        if p is None:
            flush(); run = []; last = None
            continue
        if last and abs(p[0] - last[0]) < 0.05 and abs(p[1] - last[1]) < 0.05:
            continue
        if len(run) > 1 and ((abs(run[-2][0] - run[-1][0]) < 0.05 and abs(run[-1][0] - p[0]) < 0.05)
                             or (abs(run[-2][1] - run[-1][1]) < 0.05 and abs(run[-1][1] - p[1]) < 0.05)):
            run[-1] = p
        else:
            run.append(p)
        last = p
    flush()
    return "".join(out)


def _head(x, y, way):
    d = {"d": "M%s %sl4 6l4 -6" % (_n(x - 4), _n(y - 6)), "r": "M%s %sl6 4l-6 4" % (_n(x - 6), _n(y - 4)),
         "l": "M%s %sl-6 4l6 4" % (_n(x + 6), _n(y - 4))}[way]
    return '<path class="a" d="%s"/>' % d


def _text(block, x, y, anchor=None, only=None):
    """The rows of a block. only='lab' or 'body' takes one part of it."""
    k = len(block.lab)
    rows = block.rows if only is None else (block.rows[:k] if only == "lab" else block.rows[k:])
    a = ' text-anchor="middle"' if anchor else ""
    return "".join('<text class="%s" x="%s" y="%s"%s>%s</text>' % (c, _n(x), _n(y + dy), a, html.escape(t, quote=False))
                   for t, c, dy in rows)


def _box(nid, x, y, w, h):
    return 'data-n="%s" data-box="%s %s %s %s"' % (nid, _n(x), _n(y), _n(w), _n(h))


def _edge(e, d, head, words=""):
    return ('<g class="e" data-e="%s&gt;%s"><path class="k%s" d="%s"/>%s%s</g>'
            % (e["a"], e["b"], " dash" if e["dashed"] else "", d, head, words))


# ------------------------------------------------------------ ranks: wide --
def _components(g):
    left, out = list(g["nodes"]), []
    while left:
        seen, todo = set(), [left[0]]
        while todo:
            v = todo.pop()
            if v in seen:
                continue
            seen.add(v)
            for e in g["edges"]:
                if v in (e["a"], e["b"]):
                    todo.append(e["b"] if v == e["a"] else e["a"])
        out.append([v for v in left if v in seen])
        left = [v for v in left if v not in seen]
    return out


def _settle(wants, before, after, gap, lo, hi):
    """Positions nearest the wanted ones that keep their order and their
    distance: isotonic regression, by pooling neighbours that would cross."""
    off, acc = [], 0.0
    for i in range(len(wants)):
        if i:
            acc += after[i - 1] + gap + before[i]
        off.append(acc)
    pools = []
    for i, w in enumerate(wants):
        pools.append([w - off[i], 1])
        while len(pools) > 1 and pools[-2][0] > pools[-1][0]:
            b, a = pools.pop(), pools.pop()
            pools.append([(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1]])
    vals = [v for v, n in pools for _ in range(n)]
    if hi is not None:
        lo, hi = lo + before[0], hi - after[-1] - off[-1]
        vals = [min(max(v, lo), max(lo, hi)) for v in vals]
    return [v + o for v, o in zip(vals, off)]


LINE = (260, 240, 222, 205, 190, 175, 160, 146, 132, 119, 106)


def _layout(g, ids, way, held_to):
    """One connected part of the graph, in ranks. held_to gives the rank and
    the place in LINE of each rank whose lines are held shorter than the
    first; when the drawing is still too wide for the column the rank to
    shorten next is returned instead of a drawing."""
    down = way == "TD"
    nodes = {v: g["nodes"][v] for v in ids}
    edges = [e for e in g["edges"] if e["a"] in nodes]
    into = {}
    for e in edges:
        into.setdefault(e["b"], []).append(e)
    groups = [[v for v in gr["nodes"] if v in nodes] for gr in g["groups"]]
    groups = [gr for gr in groups if gr]
    pairs = {}
    for e in edges:
        pairs[(e["a"], e["b"])] = pairs.get((e["a"], e["b"]), 0) + 1
    # the words of an edge stand on the line, except where the drawing runs
    # across and only one edge arrives: there they head the block it points at
    online = [bool(e["label"]) and (down or len(into[e["b"]]) > 1) for e in edges]
    span = [2 if o or pairs[(e["a"], e["b"])] > 1 else 1 for e, o in zip(edges, online)]
    rank = {v: 0 for v in nodes}
    held = [(a, b) for i, gr in enumerate(groups) for nx in groups[i + 1:i + 2] for a in gr for b in nx
            if any(e["a"] in gr and e["b"] in nx for e in edges)]
    for _ in range(len(nodes) * 3 + 3):
        moved = False
        for (a, b), s in [((e["a"], e["b"]), s) for e, s in zip(edges, span)] + [(p, 1) for p in held]:
            if rank[b] < rank[a] + s:
                rank[b] = rank[a] + s; moved = True
        if not moved:
            break
    items = []

    def limit(r):
        return LINE[held_to.get(r, 0)]

    def shorter(rows):
        """The widest rank whose lines can still be shortened."""
        left = [(w, r) for w, r in rows if held_to.get(r, 0) < len(LINE) - 1]
        return max(left)[1] if left else None

    def item(kind, r, block=None, **kw):
        it = dict(kind=kind, r=r, block=block, up=[], dn=[], i=len(items), **kw)
        if block is None:
            it["cb"] = it["ca"] = 3.0; it["m"] = 0.0
        elif down:
            it["cb"] = it["ca"] = block.w / 2; it["m"] = block.h
        else:
            it["cb"] = it["ca"] = block.h / 2; it["m"] = block.w
        items.append(it)
        return it

    # across, a step only an aside leads to and nothing follows may run on under
    # the ranks to its right, so it is set at full length and widens nothing
    aside = {v for v in nodes if not down and not any(e["a"] == v for e in edges)
             and into.get(v) and all(e["dashed"] for e in into[v])}
    at = {}
    for v in nodes:
        lab = into[v][0]["label"] if not down and len(into.get(v, [])) == 1 else None
        at[v] = item("node", rank[v], Block("wide", nodes[v], lab, LINE[1] if v in aside else limit(rank[v])), id=v)
    chains = []
    for e, o in zip(edges, online):
        a, b = at[e["a"]], at[e["b"]]
        chain, mid = [a], (a["r"] + 1 if b["r"] - a["r"] > 1 else None)
        for r in range(a["r"] + 1, b["r"]):
            chain.append(item("label" if o and r == mid else "bend", r,
                              Block("wide", None, e["label"], limit(r) * 0.86) if o and r == mid else None))
        chain.append(b)
        for p, q in zip(chain, chain[1:]):
            p["dn"].append(q); q["up"].append(p)
        chains.append(chain)
    nr = max(it["r"] for it in items) + 1
    # how hard an edge pulls towards straight: a long one hard, an aside, which
    # the source writes dashed, hardly at all
    tie = {}
    for e, chain in zip(edges, chains):
        for p, q in zip(chain, chain[1:]):
            tie[(p["i"], q["i"])] = tie[(q["i"], p["i"])] = (
                0.02 if e["dashed"] else 6.0 if p["block"] is None or q["block"] is None else 1.0)
    order, seen = [[] for _ in range(nr)], set()

    def visit(it):
        if it["i"] in seen:
            return
        seen.add(it["i"]); order[it["r"]].append(it)
        for q in it["dn"]:
            visit(q)
    for v in nodes:
        if not into.get(v):
            visit(at[v])

    def crossings(o):
        pos = {it["i"]: k for row in o for k, it in enumerate(row)}
        n = 0
        for row in o:
            segs = [(pos[it["i"]], pos[q["i"]]) for it in row for q in it["dn"]]
            n += sum(1 for i, s in enumerate(segs) for t in segs[i + 1:] if (s[0] - t[0]) * (s[1] - t[1]) < 0)
        return n
    best = [list(r) for r in order]
    trial = [list(r) for r in order]
    for k in range(12):
        rows = range(1, nr) if k % 2 == 0 else range(nr - 2, -1, -1)
        for r in rows:
            pos = {it["i"]: j for row in trial for j, it in enumerate(row)}
            side = "up" if k % 2 == 0 else "dn"
            keyed = [(sum(pos[q["i"]] for q in it[side]) / float(len(it[side])) if it[side] else pos[it["i"]], j, it)
                     for j, it in enumerate(trial[r])]
            trial[r] = [it for _, _, it in sorted(keyed, key=lambda t: t[:2])]
        if crossings(trial) < crossings(best):
            best = [list(r) for r in trial]
    order = best
    gap = 22.0 if down else 15.0
    lo, hi = (0.0, float(WIDE)) if down else (0.0, None)
    if down:
        over = [(sum(it["cb"] + it["ca"] for it in row) + gap * (len(row) - 1), r) for r, row in enumerate(order)]
        if max(over)[0] > WIDE:
            return shorter([o for o in over if o[0] > WIDE])
    for row in order:
        c = 0.0
        for it in row:
            it["c"] = c + it["cb"]; c += it["cb"] + it["ca"] + gap

    def pull(row, sides):
        want = []
        for it in row:
            near = [(q["c"], tie.get((it["i"], q["i"]), 1.0)) for s in sides for q in it[s]]
            want.append(sum(c * w for c, w in near) / sum(w for _, w in near) if near else it["c"])
        got = _settle(want, [it["cb"] for it in row], [it["ca"] for it in row], gap, lo, hi)
        for it, c in zip(row, got):
            it["c"] = c
    for k in range(80):
        for row in (order if k % 2 == 0 else reversed(order)):
            pull(row, ("up", "dn"))
    for k in range(6):
        for row in reversed(order[:-1]):
            pull(row, ("dn",) if k % 2 else ("up", "dn"))
    # a step that all but stands in line with the one before it stands in line

    def free(it, c):
        row, j = order[it["r"]], order[it["r"]].index(it)
        return ((j == 0 or c - it["cb"] - gap >= row[j - 1]["c"] + row[j - 1]["ca"] - .01)
                and (j == len(row) - 1 or c + it["ca"] + gap <= row[j + 1]["c"] - row[j + 1]["cb"] + .01)
                and (hi is None or (c - it["cb"] >= lo - .01 and c + it["ca"] <= hi + .01)))
    solid = {(p["i"], q["i"]) for e, chain in zip(edges, chains) if not e["dashed"] for p, q in zip(chain, chain[1:])}
    alone = [(it["up"][0], it) for row in order for it in row if len(it["up"]) == 1 and (it["up"][0]["i"], it["i"]) in solid
             and sum((it["up"][0]["i"], q["i"]) in solid for q in it["up"][0]["dn"]) == 1]

    def centre():
        if down:
            by = (WIDE - min(it["c"] - it["cb"] for it in items) - max(it["c"] + it["ca"] for it in items)) / 2
            for it in items:
                it["c"] += by
    centre()
    for _ in range(6):
        for p, q in alone:
            if free(q, p["c"]):
                q["c"] = p["c"]
        for p, q in reversed(alone):
            if abs(p["c"] - q["c"]) > .01 and free(p, q["c"]):
                p["c"] = q["c"]
    centre()
    if not down:
        top = min(it["c"] - it["cb"] for it in items)
        for it in items:
            it["c"] -= top
    # the space between two ranks, and a track in it for each run that would
    # otherwise lie on another
    size = [max([it["m"] for it in row if it.get("id") not in aside] or [0.0]) for row in order]
    tracks = []
    for r in range(nr - 1):
        runs = {}
        for it in order[r]:
            for q in it["dn"]:
                if abs(it["c"] - q["c"]) < 0.6:
                    continue
                key = ("b", q["i"]) if len(q["up"]) > 1 and len(it["dn"]) == 1 else ("a", it["i"])
                lohi = runs.setdefault(key, [1e9, -1e9])
                lohi[0], lohi[1] = min(lohi[0], it["c"], q["c"]), max(lohi[1], it["c"], q["c"])
        placed = []
        for key, (a, b) in sorted(runs.items(), key=lambda kv: (kv[1][0], kv[1][1])):
            t = 0
            while any(p[2] == t and a < p[1] + 6 and b > p[0] - 6 for p in placed):
                t += 1
            placed.append((a, b, t, key))
        tracks.append({"at": {p[3]: p[2] for p in placed}, "n": max([p[2] for p in placed] or [0]) + 1})
    start, m = [], 0.0
    heads = {}
    for gi, gr in enumerate(groups):
        heads[min(rank[v] for v in gr)] = gi
    title = [gr["label"] for gr in g["groups"] if any(v in nodes for v in gr["nodes"])]
    lead = {}
    for r in range(nr):
        if down and r in heads:
            block = Block("wide", None, None)
            block.rows, y = [], 0.0
            for t, _ in _lines(title[heads[r]], "g", "wide", WIDE):
                block.rows.append((t, "g", y + 13)); y += 17
            block.h = y
            lead[r] = (m + (6 if r else 0), block)
            m += block.h + (6 if r else 0) + 26
        start.append(m)
        if r < nr - 1:
            nxt = order[r + 1]
            arrow = any(q["kind"] == "node" for q in nxt)
            m += size[r] + (13 if down else 15) + 8 * tracks[r]["n"] + (13 if arrow else 7)
    total = m + size[-1]
    if not down and total > WIDE:
        return shorter([(m, r) for r, m in enumerate(size)])
    spare = (WIDE - total) / (nr - 1) if not down and nr > 1 else 0.0
    if spare > 0:
        spare = min(spare, 34.0)
        start = [s + spare * r for r, s in enumerate(start)]
        total += spare * (nr - 1)
    out, words = [], []

    def ends(it):
        s = start[it["r"]]
        if it["kind"] == "label" and down:
            s += (size[it["r"]] - it["m"]) / 2
        return s, s + it["m"]

    def pt(m_, c):
        return (c, m_) if down else (m_, c)
    for e, chain in zip(edges, chains):
        pts = []
        for p, q in zip(chain, chain[1:]):
            m0, m1 = ends(p)[1] + (0 if p["block"] is None else 5), ends(q)[0] - (0 if q["block"] is None else 4)
            if p["block"] is not None:
                if pts:
                    pts.append(None)
                pts.append(pt(m0, p["c"]))
            if abs(p["c"] - q["c"]) >= 0.6:
                key = ("b", q["i"]) if len(q["up"]) > 1 and len(p["dn"]) == 1 else ("a", p["i"])
                t = start[p["r"]] + size[p["r"]] + (11 if down else 11) + 8 * tracks[p["r"]]["at"][key]
                pts += [pt(t, p["c"]), pt(t, q["c"])]
            pts.append(pt(m1, q["c"]))
        x, y = pts[-1]
        lab = ""
        for it in chain[1:-1]:
            if it["kind"] == "label":
                s = ends(it)[0]
                lab = (_text(it["block"], it["c"], s, "middle") if down
                       else _text(it["block"], s, it["c"] - it["block"].h / 2))
        last = chain[-1]
        if last["block"].lab:
            lab = _text(last["block"], start[last["r"]], last["c"] - last["cb"], only="lab")
        out.append(_edge(e, _path(pts), _head(x, y, "d" if down else "r"), lab))
    for v in nodes:
        it = at[v]
        b, s = it["block"], start[it["r"]]
        x, y = (it["c"] - b.w / 2, s) if down else (s, it["c"] - b.h / 2)
        words.append('<g class="n" %s>%s</g>' % (_box(v, x, y, b.w, b.h), _text(b, it["c"] if down else x, y,
                                                                                "middle" if down else None, only="body")))
    marks = []
    if down:
        for r, (y, block) in lead.items():
            gid = [gr["id"] for gr in g["groups"] if any(v in nodes for v in gr["nodes"])][heads[r]]
            marks.append('<g class="gr" data-g="%s"><path class="k" d="M0 %sH%d"/>%s</g>' % (gid, _n(y), WIDE, _text(block, 0, y + 7)))
        return {"svg": "".join(marks + out + words), "h": total, "w": WIDE, "lines": sum(len(it["block"].rows) for it in items if it["block"])}
    high = max(it["c"] + it["ca"] for it in items)
    drop = 0.0
    if groups:
        cols, tall = [], 0
        for gi, gr in enumerate(groups):
            a = start[min(rank[v] for v in gr)]
            last = max(rank[v] for v in gr)
            b = start[last] + size[last]
            if gi + 1 < len(groups):
                b = max(b, start[min(rank[v] for v in groups[gi + 1])] - 24)
            else:
                b = max(b, WIDE)
            rows = _lines(title[gi], "g", "wide", b - a)
            cols.append((a, b, rows)); tall = max(tall, len(rows))
        drop = 7 + 17 * tall + 20
        for gi, (a, b, rows) in enumerate(cols):
            block = Block("wide")
            block.rows = [(t, "g", 13 + 17 * j) for j, (t, _) in enumerate(rows)]
            gid = [gr["id"] for gr in g["groups"] if any(v in nodes for v in gr["nodes"])][gi]
            marks.append('<g class="gr" data-g="%s"><path class="k" d="M%s 0H%s"/>%s</g>' % (gid, _n(a), _n(b), _text(block, a, 7)))
    return {"svg": "".join(out + words), "h": high, "w": total, "marks": "".join(marks), "drop": drop,
            "lines": sum(len(it["block"].rows) for it in items if it["block"])}


def _shift(svg, dy):
    """Move a finished part down the figure, numbers and all: the check reads
    positions, so none is hidden in a transform."""
    if not dy:
        return svg

    def path(m):
        def cmd(c):
            k, nums = c.group(1), [float(x) for x in re.findall(r"-?[\d.]+", c.group(2))]
            if k in "ML" or k == "Q":
                nums = [v + dy if i % 2 else v for i, v in enumerate(nums)]
            return k + " ".join(_n(v) for v in nums)
        return ' d="' + re.sub(r"([MLQHl])([^MLQHl]*)", cmd, m.group(1)) + '"'
    svg = re.sub(r' d="([^"]*)"', path, svg)
    svg = re.sub(r' y="([^"]*)"', lambda m: ' y="%s"' % _n(float(m.group(1)) + dy), svg)
    return re.sub(r'data-box="(\S+) (\S+) ', lambda m: 'data-box="%s %s ' % (m.group(1), _n(float(m.group(2)) + dy)), svg)


def draw_wide(g):
    parts = []
    for ids in _components(g):
        got = None
        for way in (g["dir"], {"TD": "LR", "LR": "TD"}[g["dir"]]):
            held = {}
            got = _layout(g, ids, way, held)
            while isinstance(got, int):
                held[got] = held.get(got, 0) + 1
                got = _layout(g, ids, way, held)
            if got:
                break
        if not got:
            raise Unread("no layout fits the column: %s" % ", ".join(ids))
        parts.append(got)
    y, out = 1.0, []
    for i, p in enumerate(parts):
        if i:
            y += 40
        if p.get("marks"):
            out.append(_shift(p["marks"], y)); y += p["drop"]
        out.append(_shift(p["svg"], y)); y += p["h"]
    return "".join(out), WIDE, y + 4


# ------------------------------------------------------- one column: narrow --
STEP, PADX, LANE = 17.0, 15.0, 4.0


def _mid(block):
    """The middle of a block's first line, where a rule meets it."""
    return STYLE["narrow"][block.rows[0][1]][2] / 2.0


def draw_narrow(g):
    """Every node a block in one column, in reading order. A block's level is
    its indent; the rule that leaves a block runs down at that level. An edge
    that cannot run down there without crossing another block's words leaves
    on the right and comes back in on the right."""
    into, outof = {v: [] for v in g["nodes"]}, {v: [] for v in g["nodes"]}
    for e in g["edges"]:
        into[e["b"]].append(e); outof[e["a"]].append(e)
    order, done = [], set()

    def visit(v):
        if v in done or any(e["a"] not in done for e in into[v]):
            return
        done.add(v); order.append(v)
        for e in outof[v]:
            visit(e["b"])
    for v in g["nodes"]:
        if not into[v]:
            visit(v)
    row = {v: i for i, v in enumerate(order)}
    kids = {v: list(dict.fromkeys(e["b"] for e in outof[v])) for v in order}
    level, main = {}, {}
    for v in order:
        ps = list(dict.fromkeys(e["a"] for e in into[v]))
        if not ps:
            level[v] = 0
            continue
        said = [e["a"] for e in into[v] if e["label"]]
        p = main[v] = said[0] if said else max(ps, key=lambda q: row[q])
        lone = len(kids[p]) == 1 or (len(ps) > 1 and row[v] == max(row[k] for k in kids[p]))
        level[v] = level[p] + (0 if lone else 1)

    def kind(e):
        a, b = e["a"], e["b"]
        between = order[row[a] + 1:row[b]]
        if main[b] != a and not (level[b] == level[a] + 1):
            return "back"
        if any(level[k] <= level[a] for k in between):
            return "back"
        return "down" if level[b] == level[a] else "turn"
    kinds = {id(e): kind(e) for e in g["edges"]}
    back = [e for e in g["edges"] if kinds[id(e)] == "back"]
    if any(e["label"] for e in back):
        raise Unread("a labelled edge has to come back in on the right")
    lanes = {}
    for b in dict.fromkeys(e["b"] for e in back):
        top = min(row[e["a"]] for e in back if e["b"] == b)
        t = 0
        while any(u == t and not (row[o] < top or row[b] < row[s]) for o, (u, s) in lanes.items()):
            t += 1
        lanes[b] = (t, min((e["a"] for e in back if e["b"] == b), key=lambda q: row[q]))
    room = NARROW - (14 + 9 * max([t for t, _ in lanes.values()] or [0]) if back else 0)
    first = {}
    for gr in g["groups"]:
        first[min(gr["nodes"], key=lambda v: row[v])] = gr
    y, pos, marks, ports = 1.0, {}, [], {}
    for v in order:
        x = level[v] * STEP + PADX
        limit = room - x - 4
        roots = not into[v]
        if v in first:
            y += 20 if order[0] != v else 0
            rows = _lines(first[v]["label"], "g", "narrow", NARROW - x, True)
            block = Block("narrow"); block.rows = [(t, "g", 14 + 19 * j) for j, (t, _) in enumerate(rows)]
            marks.append('<g class="gr" data-g="%s"><path class="k" d="M%s %sH%d"/>%s</g>'
                         % (first[v]["id"], _n(x), _n(y), NARROW, _text(block, x, y + 7)))
            y += 7 + 19 * len(rows) + 8
        elif roots and order[0] != v:
            y += 30 if not any(e["b"] in kids[order[row[v] - 1]] for e in outof[v]) else 14
        elif order[0] != v:
            y += 13 if g["nodes"][v]["ask"] or into[v][0]["label"] else 12
        # the edges in, one row of words each, then the node's own words
        rows, yy = [], y
        said = [e for e in into[v] if kinds[id(e)] != "back"]
        for e in said:
            if kinds[id(e)] == "down":
                yy += 15 if not e["label"] else 6
            if e["label"]:
                b = Block("narrow", None, e["label"], limit, True)
                rows.append((e, b, yy)); ports[id(e)] = yy + 9.5
                yy += b.h + 1
                if kinds[id(e)] == "down":
                    yy += 13
        b = Block("narrow", g["nodes"][v], None, limit, True)
        for e in said:
            if kinds[id(e)] == "turn" and not e["label"]:
                ports[id(e)] = yy + _mid(b)
        pos[v] = {"x": x, "y": yy, "b": b, "rows": rows, "end": yy + b.h, "top": y}
        y = yy + b.h
    dotted = [v for v in order if any(kinds[id(e)] != "back" for e in outof[v]) or any(kinds[id(e)] == "down" for e in into[v])]
    out, words = [], []
    for v in order:
        p = pos[v]
        words.append('<g class="n" %s>%s</g>' % (_box(v, p["x"], p["y"], p["b"].w, p["b"].h), _text(p["b"], p["x"], p["y"])))
        for e in into[v]:
            a = pos[e["a"]]
            k = kinds[id(e)]
            lx = level[e["a"]] * STEP + LANE
            said = next((_text(b, p["x"], yy) for q, b, yy in p["rows"] if q is e), "")
            if k == "down":
                x_, y_, head = lx, p["y"] + _mid(p["b"]) - 6, "d"
                pts = [(lx, a["y"] + _mid(a["b"]) + 6), (lx, y_)]
            elif k == "turn":
                y_ = ports[id(e)]
                x_, head = p["x"] - (5 if e["label"] or v not in dotted else 15), "r"
                pts = [(lx, a["y"] + _mid(a["b"]) + 6), (lx, y_), (x_, y_)]
            else:
                rx = NARROW - 5 - 9 * lanes[v][0]
                ay = a["y"] + a["b"].rows[-1][2] - 5
                y_ = p["y"] + p["b"].rows[0][2] - 5
                ax = a["x"] + _width(a["b"].rows[-1][0], a["b"].rows[-1][1], "narrow") + 7
                x_, head = p["x"] + _width(p["b"].rows[0][0], p["b"].rows[0][1], "narrow") + 7, "l"
                pts = [(ax, ay), (rx, ay), (rx, y_), (x_, y_)]
            out.append(_edge(e, _path(pts), _head(x_, y_, head), said))
    dots = "".join('<circle class="d" cx="%s" cy="%s" r="2.6"/>' % (_n(level[v] * STEP + LANE), _n(pos[v]["y"] + _mid(pos[v]["b"])))
                   for v in dotted)
    return "".join(marks) + "".join(out) + dots + "".join(words), NARROW, y + 6


# ------------------------------------------------------------ the figure --
def _flat(label):
    return re.sub(r"\s+", " ", re.sub(r"<br\s*/?>", " ", label)).strip()


def describe(g):
    """The drawing in words, for a reader who cannot see it: every edge, in
    the order the source writes them, in the source's own words."""
    say = []
    for gr in g["groups"]:
        say.append("%s: %s." % (_flat(gr["label"]), "; ".join(_flat(g["nodes"][v]["label"]) for v in gr["nodes"])))
    for e in g["edges"]:
        a, b = _flat(g["nodes"][e["a"]]["label"]), _flat(g["nodes"][e["b"]]["label"])
        say.append("%s \u2192 %s%s." % (a, _flat(e["label"]) + " \u2192 " if e["label"] else "", b))
    return re.sub(r"([.?!])\.", r"\1", " ".join(say))


def figure(source, name, key):
    g = parse(source)
    out = []
    for size, draw in (("wide", draw_wide), ("narrow", draw_narrow)):
        body, w, h = draw(g)
        ids = "%s-%s" % (key, size[0])
        out.append('<svg class="flow-%s" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-labelledby="%s-t %s-d">'
                   '<title id="%s-t">%s</title><desc id="%s-d">%s</desc>%s</svg>'
                   % (size, w, round(h), w, round(h), ids, ids, ids, html.escape(name, quote=False), ids,
                      html.escape(describe(g), quote=False), body))
    return '<div class="flow">%s</div>' % "".join(out)


_HEAD = re.compile(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", re.S)


def redraw(text):
    """The page with every diagram drawn beside its hidden source. Drawing a
    page that is already drawn gives the same page."""
    n = [0]

    def one(m):
        n[0] += 1
        heads = _HEAD.findall(text[:m.start()])
        name = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", heads[-1]))).strip() if heads else "Flowchart"
        return ('<pre hidden><code class="language-mermaid">%s</code></pre>\n<!--__flow-->%s<!--/__flow-->'
                % (m.group(1), figure(html.unescape(m.group(1)), name, "flow-%d" % n[0])))
    return FENCE.sub(one, text), n[0]
