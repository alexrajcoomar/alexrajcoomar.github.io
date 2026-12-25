# -*- coding: utf-8 -*-
"""The links between the pieces, for the Work page.

A link is recorded when the text of one piece links to another; atlas.edges
reads them from the pieces themselves, so nothing here is typed. The build
writes, on each row, the pieces that row links to (data-to). From that alone
site.js draws one fine curve for each link in the margins of the list, names
the links of the row a reader points at, and opens the names under a row. A
reader without a script keeps the count each row prints.

Which margin a curve runs in is its direction: a link to a piece further down
the list runs down the left, a link to an earlier one runs up the right. How
far out it runs is how far it has to go, counted in rows.

Check 79 in build_site.py reads the pieces again by its own route and holds
the rows, the counts and the words printed here to what it finds.
"""


def joined(edges, slug):
    """The pieces this one is joined to, each once, whichever of the two
    makes the link. Two pieces that link to each other are one, not two."""
    return {b if a == slug else a for a, b in edges if slug in (a, b)}


def leads(edges, pieces):
    """{slug: the slugs it links to, in the order the list has them}."""
    place = {p["slug"]: i for i, p in enumerate(pieces)}
    out = {}
    for a, b in sorted(edges, key=lambda e: (place[e[0]], place[e[1]])):
        out.setdefault(a, []).append(b)
    return out


def within(edges, pieces):
    """How many links have both ends in this part of the list."""
    here = {p["slug"] for p in pieces}
    return sum(1 for a, b in edges if a in here and b in here)


def row_attr(to):
    """What a row says of itself: the pieces its own text links to."""
    return ' data-to="%s"' % " ".join(to) if to else ""


def group_count(k, plural):
    """The words beside a group's own count of pieces."""
    return ', <span class="wv-n">%s</span>' % plural(k, "link") if k else ""


def key(k, plural):
    """One line over the list: how many links there are and how they are
    drawn. The second half shows only where there are margins to draw in."""
    return ('  <p class="wv-key"><b>%d</b> %s between them<span class="wv-how">, drawn in the margins: '
            'down the left to a later piece, up the right to an earlier one. '
            'Point at a row to see its own.</span></p>' % (k, plural(k, "link").split(" ", 1)[1]))
