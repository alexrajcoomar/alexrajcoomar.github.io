# -*- coding: utf-8 -*-
"""Two scenes of the home page that belong to no role's exhibit.

dial(...)   after the audit forest: the journal's payments laid round a dial,
            and a needle that draws the sample.
atlas(...)  before the last line: the globe opened flat.

Each returns markup for page_index() in build/build_site.py. What moves is in
build/home/, and every figure comes from the record its caller passes in.

The band after the last scene is here too: the skills and what shows them, the
drawing of each finding, which is ruled with that finding's own count, and the
two returns a team compared.
"""
import json
import os
import re


def dial():
    """The journal's sample on a dial. Home says one payment is in the wrong
    account and draws it in gold, and never says which payment it is."""
    import journal_case as jc
    m = jc.dial_model()
    caught = m["odd"] in m["picks"]
    hit, miss = "This sample catches it.", "This sample misses it, and the journal still balances."
    state = hit if caught else miss
    text = "Start %s. %s" % (jc.money(m["start"]), state)
    return f"""
  <section class="second" id="sample" aria-labelledby="sample-h">
    <div class="dl{"" if caught else " miss"}">
      <div class="dl-head"><p class="ex-role">Audit sampling</p>
      <h2 id="sample-h">Would another sample <em>miss it?</em></h2>
      <p class="dl-lead">One of these {len(m["rows"])} payments, in a fictional business, is booked to the wrong account. It is drawn in gold.</p></div>
      {jc.dial_face(m)}
      <div class="dl-say">
        <p class="dl-fig"><b>{m["chance"]} in 100</b> <span>starting points catch it</span></p>
        {jc.dial_line(m, text)}
        <p class="dl-state" aria-hidden="true" data-hit="{hit}" data-miss="{miss}" data-short="The needle finds nothing in the last ring, so it takes {m["rings"] - 1}.">{state}</p>
        <p class="dl-sr">{text}</p><p class="dl-live dl-sr" aria-live="polite"></p>
        <p class="dl-how">Each ring is {jc.money(m["J"])} of payments. The needle takes one from every ring, in blue: a sample of {len(m["picks"])}. Turn it and you draw another.</p>
        <p class="invite jsonly"><b><button type="button" class="dl-go">Turn the needle.</button></b> <span class="dl-next" data-back="Press those words again for the start the case drew.">Drag it round, or press those words for a start that misses.</span></p>
        <p class="links"><a href="would-you-pass.html">Find the wrong payment yourself</a></p>
      </div>
      {jc.dial_data(m, ' id="dial-data"')}
    </div>
  </section>"""


def atlas(bands, marks, pieces, meridian, go):
    """The globe the page opened with, laid flat before the closing line.
    bands: (name, how many pieces, the page that lists them) for Independent,
    Coursework and Personal, north to south; marks: how many marks the globe
    holds; pieces: how many pieces; meridian: the central meridian of the
    flat map, in degrees; go: the arrow a link ends with."""
    names = "".join('<li class="fa-b"><a href="%s">%s</a><b>%s</b><i>pieces</i></li>' % (href, n, c) for n, c, href in bands)
    return """<section class="band flat" id="flat" aria-labelledby="flat-h" data-meridian="%d">
  <div class="shell">
    <h2 id="flat-h">The whole file, <em>laid flat.</em></h2>
    <p class="fa-p">The globe you started with, unrolled. Its %s marks are every section of %s pieces, and one for the author. An Equal Earth map keeps areas true, so each band is as large as its share of the work.</p>
    <div class="fa-stage">
      <div class="fa-map"><canvas aria-hidden="true"></canvas><p class="fa-tip" hidden><a href="atlas.html" tabindex="-1">Atlas</a></p></div>
      <ol class="fa-bands">%s</ol>
    </div>
    <p class="invite fa-hint jsonly"><b>Point at a mark,</b> or tap it, to see which piece it belongs to.</p>
    <p class="stmore"><a href="library.html">Browse all work %s</a><a href="selected.html">The featured pieces, compared %s</a><a href="atlas.html">Open the Atlas %s</a></p>
    <p class="material">These are my own artifacts, made for my own use. They are not course materials, not official solutions, and not a substitute for the standards themselves.</p>
  </div>
</section>""" % (meridian, "{:,}".format(marks), pieces, names, go, go, go)


def audit_word(fig, wrong, flagged, products, lines, says):
    """What opens under the headline when its word "audit" is pressed: one
    figure of the page followed back in four short lines. wrong is the figure
    with its first digit changed; says is what the build prints when it meets
    such a figure, written by the check itself."""
    return f"""<div class="aw" id="aw" data-wrong="{wrong}" hidden>
      <ol>
        <li><b class="aw-fig">{fig}</b> to investigate, on {flagged} of {products} products that cost more than they sell for.</li>
        <li>Average cost less average price, each weighted by units, times the stock counted. Rounded once, at the end.</li>
        <li>From {lines} price lines in <a href="disappearing-exception.csv">a synthetic inventory file</a>. <a href="disappearing-exception.html">Read the case</a></li>
        <li class="aw-end"><span class="aw-ok">Check 65 works it out again from that file <a href="controls.html">every time this site is built</a>.</span><span class="aw-says" role="status" data-says="The build stops, and says: {says}."></span></li>
      </ol>
      <p class="aw-do"><button type="button" class="aw-turn" data-back="Put it back">Change a digit</button><button type="button" class="aw-shut">Close</button></p>
    </div>"""


def tally_of(slug, raw, flat, root):
    """What the rule over one finding is ruled with, read from that piece or
    from the data file behind it, never typed. Returns one or two lines, each
    ("t", how many ticks, which of them are inked) for things that are counted,
    or ("q", the whole length, the inked part) for an amount. None for a piece
    nothing here reads, whose rule stays plain."""
    if slug == "canadian-dcf-cca":
        # the cents the tax moves, against the share value they are measured on
        with open(os.path.join(root, "content", "valuation-output.json"), encoding="utf-8") as fh:
            a = max(json.load(fh)["anchors"], key=lambda x: x["cca_versus_book_per_share"])
        return [("q", a["value_per_share"], a["cca_versus_book_per_share"])]
    if slug == "would-you-pass":
        import journal_case as jc
        n = len(jc.dial_model()["rows"])
        return [("t", n, range(n))]
    if slug == "five-shall-paragraphs":
        # the standard's own contents table: every paragraph in its place, and
        # the ones that carry an obligation inked where they stand
        table = re.search(r"Structure of CAS 320.*?</table>", raw, re.S).group(0)
        at, on = 0, []
        for row in re.findall(r"<tr>(.*?)</tr>", table, re.S):
            cell = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            ends = [int(x) for x in re.findall(r"\d+", cell[1])] if len(cell) == 3 else []
            if not ends:
                continue
            many = ends[-1] - ends[0] + 1
            if cell[2] == "Requirement":
                on += range(at, at + many)
            at += many
        return [("t", at, on)]
    if slug == "ifrs15-judgment-trainer":
        bank = re.search(r'<script id="bank" type="application/json">(.*?)</script>', raw, re.S)
        n = len(json.loads(bank.group(1))["items"])
        return [("t", n, range(n))]
    if slug == "the-trillion-dollar-vintage":
        a, b = re.search(r"Gross revenue yield ?([\d.]+)% per year ?([\d.]+)% per year", flat).groups()
        return [("q", float(a), float(a)), ("q", float(b), float(b))]
    if slug == "brittle-network":
        n = len(set(re.findall(r"<td>(F\d+)</td>", raw)))
        return [("t", n, range(n))]
    if slug == "predictive-history":
        lines = []
        for words in ("Asserts a conclusion built on one", "Asserts a checkable predicate"):
            k, n = re.search(words + r" ?(\d+) of (\d+) resolved", flat).groups()
            lines.append(("t", int(n), range(int(k))))
        return lines
    return None


# ------------------------------------------------ skills and what shows them
# The records name each role's skills and its pieces, and say in a note that a
# piece the role names must show each skill. Which piece shows which skill is
# in the piece's own record: its title, second line and tags, and for the
# scenes above the scene's own words. Nothing here is a judgment made by hand.
_LITTLE = set("a an and the to its for in of from under against or by on as at with built".split())


def words_of(text):
    """The words of a text, small ones dropped and each cut to its stem, nine
    letters at most, so that sampling meets sampled, Canada meets Canadian and
    registered meets registration."""
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower().replace("-", "")):
        if w in _LITTLE:
            continue
        for end in ("ations", "ation", "ered", "ing", "ings", "ed", "es", "s", "ian", "a"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                w = w[:-len(end)]
                break
        out.add(w.rstrip("e")[:9])
    return out


# the languages and programs a skill may name
NAMED = {"r", "python", "sql", "tableau", "excel"}


def shows(skill, tags, said):
    """How well a record shows a skill, as the count of the skill's words it
    has; 0 when it does not show it. It does when one of its tags stands whole
    in the skill's words, or half of the skill's words, and two at least,
    stand in what the record says. A skill that names a language or a program
    is shown only by a record that names one of the same."""
    want = words_of(skill)
    have = words_of(" ".join(tags) + " " + said)
    met = want & have
    if want & NAMED and not met & NAMED:
        return 0
    tagged = any(words_of(t) and words_of(t) <= want for t in tags)
    return len(met) if tagged or (len(met) > 1 and 2 * len(met) >= len(want)) else 0


def caption(slug, lines, fig):
    """What a stroke or a length of one finding's drawing stands for, with the
    counts the drawing itself is ruled with."""
    n = [len(on) if kind == "t" else on for kind, _whole, on in lines]
    of = [whole for _kind, whole, _on in lines]
    return {
        "canadian-dcf-cca": lambda: "The whole line is a share worth $%.2f. The mark at its left is the %s." % (of[0], fig),
        "would-you-pass": lambda: "One stroke is one payment.",
        "five-shall-paragraphs": lambda: "One stroke is one of the %d paragraphs, in order. The %d stand where they stand in the standard." % (of[0], n[0]),
        "ifrs15-judgment-trainer": lambda: "One stroke is one item.",
        "the-trillion-dollar-vintage": lambda: "%.1f%% a year above, %.1f%% a year below." % (of[0], of[1]),
        "brittle-network": lambda: "One stroke is one condition.",
        "predictive-history": lambda: "One stroke is one claim. The %d that carry a conclusion are above, the %d that state a fact below." % (of[0], of[1]),
    }[slug]()


def vouch(roles, found, teams, rows, team):
    """Skills, and the finding that shows each: one ledger, and beside it the
    findings, each over a drawing of its own count. A skill nothing on record
    shows has no figure and leads nowhere, and looks it.

    roles: (id, label, [(skill, [keys])], [keys of its other findings]);
    found: key to (figure, address without a script); teams: key to the same
    for the projects; rows: the findings' own markup; team: the projects' own."""
    where = dict(found, **teams)

    def link(k, name=""):
        fig, href = where[k]
        return '<a class="sk-a" href="%s" data-to="%s">%s<b%s>%s</b></a>' % (href, k, name, "" if fig else ' class="w"', fig or "in a team")

    def line(skill, keys):
        name = '<span class="sk-n">%s</span>' % skill
        if not keys:
            return '<p class="vl">%s</p>' % name
        return '<p class="vl has">%s%s</p>' % (link(keys[0], name), "".join(link(k) for k in keys[1:]))

    def others(keys):
        if not keys:
            return ""
        return '<p class="vl has also"><span class="sk-n">Other findings</span>%s</p>' % "".join(link(k) for k in keys)
    ledger = "".join('<div data-skills="%s"><dt>%s</dt><dd>%s%s</dd></div>' % (rid, label, "".join(line(*x) for x in skills), others(more))
                     for rid, label, skills, more in roles)
    return """<section class="band vouch" id="statement" aria-labelledby="stmt-h">
  <div class="shell">
    <h2 id="stmt-h">What I can do, <em>and where it shows.</em></h2>
    <p class="invite jsonly"><b><button type="button" class="sk-go">Press a skill.</button></b> The finding that shows it answers, drawn to its own count.</p>
    <div class="vc">
      <dl class="sk-by">%s</dl>
      <div class="vc-found"><table class="results"><caption class="vh">What each piece found, with one result it records</caption>
        <thead class="vh"><tr><th scope="col">Result</th><th scope="col">What it measures, and the piece</th></tr></thead>
        <tbody>%s</tbody></table></div>
      <div class="vc-team"><h3>In a team</h3><ul class="tm">%s</ul></div>
    </div>
    <p class="vh vc-live" aria-live="polite"></p>
  </div>
</section>""" % (ledger, rows, team)


def tally(lines):
    """A finding's own count, drawn: printed faintly for the whole, and over it
    in ink what was counted. It is all inked as written; build/home/82-vouch.js
    draws the ink back and lets the scroll, or a press, carry it across. Lines that share a rule
    share a pitch, so their lengths can be compared by eye."""
    ticks = [n for kind, n, _on in lines if kind == "t"]
    wide = max(ticks) - 1 if ticks else 1000
    most = None if ticks else max(n for _kind, n, _on in lines)
    deep = 6 if len(lines) == 1 else 5
    faint, ink = [], []
    for i, (kind, n, on) in enumerate(lines):
        y = i * (deep + 3)
        if kind == "t":
            faint.append("".join("M%d %dv%d" % (x, y, deep) for x in range(n)))
            ink.append("".join("M%d %dv%d" % (x, y, deep) for x in on))
        else:
            for part, out in ((n, faint), (on, ink)):
                end = "%g" % round(wide * part / most, 2)
                if part < 0.03 * most:
                    # too short to have two ends and a line: a solid nib
                    out.append("M0 %dH%sv%dH0z" % (y, end, deep))
                else:
                    out.append("M0 %dv%dM%s %dv%dM0 %gH%s" % (y, deep, end, y, deep, y + deep / 2.0, end))
    high = len(lines) * (deep + 3) - 3
    kind = "q" if not ticks else "t dense" if max(ticks) > 100 else "t"
    return '<span class="tly %s" style="height:%dpx" aria-hidden="true">%s</span>' % (kind, high, "".join(
        '<svg class="%s" viewBox="0 0 %d %d" preserveAspectRatio="none" aria-hidden="true" focusable="false">%s</svg>'
        % (cls, wide, high, "".join('<path d="%s"%s/>' % (d, ' class="nib"' if d.endswith("z") else "") for d in paths))
        for cls, paths in (("tly-f", faint), ("tly-i", ink))))


def returns_of(line):
    """The two cases a team compared, read from the line that records it: the
    return the conservative one holds, and where the aggressive one starts and
    ends. None for a line that states no such thing."""
    m = re.search(r"sustained (\d+)% ROA against a decline from (\d+)% to (\d+)%", line)
    return tuple(int(x) for x in m.groups()) if m else None


def returns(held, start, end):
    """Those three figures as two lines, from nothing at the foot. No year is
    given for any of them and nothing between, so each line runs straight."""
    top = max(held, start, end) + 1
    y = lambda v: "%g" % round(100.0 - 100.0 * v / top, 2)
    lines = (("roa-c", "M0 %sH1000" % y(held)), ("roa-a", "M0 %sL1000 %s" % (y(start), y(end))))
    layers = "".join(
        '<svg class="%s" viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true" focusable="false">%s</svg>'
        % (layer, "".join('<path class="%s" d="%s"/>' % line for line in lines))
        for layer in ("roa-f", "roa-i"))
    # to a screen reader the plot is one picture with one sentence
    said = "Return on assets: the conservative case holds at %d%%, the aggressive case falls from %d%% to %d%%." % (held, start, end)
    return ('<figure class="roa"><div class="roa-plot" role="img" aria-label="%s"><div class="roa-lines">%s</div>'
            '<p class="roa-v roa-from" style="top:%s%%"><b>%d%%</b></p>'
            '<p class="roa-v roa-held" style="top:%s%%"><b>%d%%</b> <span>conservative</span></p>'
            '<p class="roa-v roa-to" style="top:%s%%"><b>%d%%</b> <span>aggressive</span></p></div>'
            '<figcaption>Return on assets, drawn from zero. The lines are straight, as nothing between is stated.</figcaption></figure>'
            % (said, layers, y(start), start, y(held), held, y(end), end))
