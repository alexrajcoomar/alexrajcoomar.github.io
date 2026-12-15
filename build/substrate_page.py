# -*- coding: utf-8 -*-
"""Write substrate.html from the substrate.

The page is a projection. It does not recompute a model. The sweeps it draws
were produced by substrate/engine.py from the records, and check 43 refuses
the build if a fresh run disagrees with them.
"""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

OUT = os.path.join(ROOT, "substrate.html")
SITE = "https://alexrajcoomar.net"

SHORT = {
    "work.flagged-in-hindsight": "Fraud screen",
    "work.heartbeat-budget": "Heartbeat",
    "work.dollarama-cca": "Dollarama",
}


def esc(value):
    return html.escape(str(value), quote=True)


def _fmt(value):
    if value is None:
        return "follows"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        text = ("%.6f" % value).rstrip("0").rstrip(".")
        return text
    return str(value)


def _rows(point, order):
    rows = []
    claims = point["claims"]
    for ident in order:
        claim = claims.get(ident)
        if not claim:
            continue
        state = "holds" if claim["holds"] else "does not hold"
        rows.append(
            "<tr class=\"%s\"><th scope=\"row\">%s</th><td class=\"n\">%s</td><td>%s</td></tr>"
            % ("ok" if claim["holds"] else "no", esc(claim["short"]), esc(_fmt(claim["actual"])), state)
        )
    return "".join(rows)


def _baseline(sweep):
    return next(point for point in sweep["points"] if point["baseline"])


def render(report):
    bundle = report["bundle"]
    graph = report["graph"]
    sweeps = report["sweeps"]
    order = [row["id"] for row in bundle["claims"]]
    series = graph["series"]
    maximum = max(row["nodes"] for row in series) or 1
    works = {row["id"]: row for row in bundle["works"]}
    models = {row["work"]: row for row in bundle["models"]}
    claim_count = {}
    for claim in bundle["claims"]:
        claim_count[claim["work"]] = claim_count.get(claim["work"], 0) + 1

    bars = []
    counts = []
    cards = []
    for row in series:
        work = works[row["through"]]
        label = SHORT.get(row["through"], work["title"])
        height = max(8, round(100 * row["nodes"] / maximum))
        bars.append(
            "<div class=\"bar\"><span style=\"height:%d%%\"></span><b>%d</b><small>%s</small></div>"
            % (height, row["nodes"], esc(label))
        )
        counts.append(
            "<p class=\"count c%d\">%d %s, %d nodes, %d edges. The shared method connects %d.</p>"
            % (
                row["sequence"],
                row["works"],
                "work" if row["works"] == 1 else "works",
                row["nodes"],
                row["edges"],
                row["shared_degree"],
            )
        )
    for work in sorted(bundle["works"], key=lambda item: item["sequence"]):
        model = models[work["id"]]
        cards.append(
            "<li class=\"seq-%d\"><h3><a href=\"%s\">%s</a></h3>"
            "<p class=\"meta\">%s · directed · personal contribution uncertain · %d claims</p>"
            "<p>%s</p><p class=\"meta\">Model <code>%s</code></p></li>"
            % (
                work["sequence"],
                esc(work["url"]),
                esc(work["title"]),
                esc(work["date"]["value"]),
                claim_count[work["id"]],
                esc(work["summary"]),
                esc(model["script"]),
            )
        )

    choices = []
    for index, work in enumerate(sorted(bundle["works"], key=lambda item: item["sequence"]), start=1):
        checked = " checked" if index == len(bundle["works"]) else ""
        choices.append(
            "<input type=\"radio\" name=\"asof\" id=\"asof-%d\"%s>"
            "<label for=\"asof-%d\">%s</label>"
            % (index, checked, index, esc(SHORT.get(work["id"], work["title"])))
        )

    options = []
    first = bundle["challenges"][0]
    for challenge in bundle["challenges"]:
        options.append(
            "<option value=\"%s\">%s</option>" % (esc(challenge["id"]), esc(challenge["title"]))
        )
    opening = sweeps[first["id"]]
    base = _baseline(opening)
    base_index = next(i for i, point in enumerate(opening["points"]) if point["baseline"])
    readout = "%s. %s." % (first["question"], base["summary"])

    questions = []
    for question in bundle["questions"]:
        questions.append("<li><p>%s</p><p class=\"meta\">%s</p></li>" % (
            esc(question["prompt"]), esc(question["why"])))

    synthetic = report["tally"]["synthetic"]
    if synthetic:
        fiction = "%d records are synthetic demonstrations, and each is marked synthetic." % synthetic
    else:
        fiction = "No record on this page is a synthetic demonstration."

    payload = json.dumps({"order": order, "sweeps": sweeps}, separators=(",", ":"), sort_keys=True)
    payload = payload.replace("<", "\\u003c")

    return """<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="description" content="The works, claims, evidence and models underneath alexrajcoomar.net, with a challenge that reruns the recorded assumptions.">
<title>Substrate</title>
<link rel="canonical" href="%(site)s/substrate.html">
<link rel="icon" href="apple-touch-icon.png">
<link rel="stylesheet" href="site.css">
<style>
.sub{padding-bottom:4rem}
.sub .top{display:flex;justify-content:space-between;align-items:center;gap:1rem;padding-top:1.25rem}
.sub .top a{text-decoration:none}
.sub h1{font-size:clamp(2.1rem,5vw,3.5rem);margin:1.4rem 0 .6rem}
.sub .lede{max-width:38rem}
.sub button,.sub select,.sub input[type=range]{font:inherit;color:inherit;background:var(--paper);border:1px solid var(--ink);border-radius:0}
.sub button,.sub select{padding:.45rem .7rem}
.sub fieldset{border:0;padding:0;margin:0 0 1.5rem}
.sub legend{font-weight:640;margin:0 0 .7rem}
.sub .asof input{margin-right:.35rem}
.sub .asof label{display:inline-flex;align-items:center;margin:0 1rem .55rem 0}
.sub .hub{border-top:1px solid var(--ink);padding-top:.8rem}
.sub .method{font-weight:640;margin:0 0 .4rem}
.sub .bars{display:flex;align-items:flex-end;gap:.8rem;height:9rem;margin:1rem 0 .4rem}
.sub .bar{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:stretch;min-width:0;height:100%%}
.sub .bar span{display:block;background:var(--ink);min-height:4px}
.sub .bar b{font-variant-numeric:tabular-nums;margin-top:.35rem}
.sub .bar small{color:var(--ink-2);line-height:1.3}
.sub .work{list-style:none;margin:0;padding:0}
.sub .work li{border-top:1px solid var(--rule);padding:.9rem 0 .2rem 1rem;border-left:1px solid var(--ink)}
.sub .meta{color:var(--ink-2);font-size:.92rem}
.sub .dial{display:grid;gap:.7rem;margin:1rem 0;min-width:0;max-width:100%%}
.sub .dial label{display:grid;gap:.3rem;min-width:0;max-width:100%%}
.sub select,.sub input[type=range]{width:100%%;min-width:0;max-width:100%%;box-sizing:border-box}
.sub .readout{font-variant-numeric:tabular-nums}
.sub table.st{width:100%%}
.sub table.st th,.sub table.st td{border-bottom:1px solid var(--rule);vertical-align:top;padding:.45rem .5rem .45rem 0}
.sub table.st td.n{font-variant-numeric:tabular-nums;white-space:nowrap}
.sub tr.no th,.sub tr.no td:last-child{font-weight:650}
.sub .ask{padding-left:1.1rem}
.sub .ask li{margin:0 0 .9rem}
#asof-1:checked ~ .stage .seq-2,
#asof-1:checked ~ .stage .seq-3,
#asof-2:checked ~ .stage .seq-3{display:none}
#asof-1:checked ~ .stage .count:not(.c1),
#asof-2:checked ~ .stage .count:not(.c2),
#asof-3:checked ~ .stage .count:not(.c3),
#asof-1:checked ~ .stage .bar:nth-child(2),
#asof-1:checked ~ .stage .bar:nth-child(3),
#asof-2:checked ~ .stage .bar:nth-child(3){display:none}
@media (max-width:40rem){
  .sub .bars{height:7.5rem}
  .sub .top{align-items:flex-start}
}
</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="sub">
<header class="shell top">
<a href="index.html">Alex Rajcoomar</a>
<button type="button" id="theme">Dark</button>
</header>
<main id="main" class="shell">
<h1>Substrate</h1>
<p class="lede">The part of this site a later interface can inherit: the works, the claims, the evidence, and the models that recompute the numbers. The page does not redo the arithmetic. It reads a sweep the models produced when the site was built.</p>
<p class="meta">%(fiction)s Uncertain items are marked, and the open questions are listed below.</p>

<h2>How it grows</h2>
<p class="lede">Three investigations use one method: state a model, compute what it predicts, and set a measurement beside it. Adding a project adds a spoke. The counts are the graph, not a drawing of a graph.</p>
<fieldset class="asof">
<legend>Show the record as of</legend>
%(choices)s
<div class="stage">
<p class="method">Prediction against a measurement</p>
<div class="bars">%(bars)s</div>
%(counts)s
<div class="hub">
<ol class="work">
%(cards)s
</ol>
</div>
</div>
</fieldset>

<h2>Change one assumption</h2>
<p class="lede">Each challenge reruns the model named in the record and re-evaluates every claim bound to it. A claim about a measurement that the model does not produce is not touched. The starting position is the recorded assumption, and at that position the recorded conclusions hold.</p>
<div class="dial">
<label>Challenge
<select id="which">%(options)s</select>
</label>
<label>Assumption <span id="assume"></span>
<input id="dial" type="range" min="0" max="%(max)d" step="1" value="%(index)d">
</label>
</div>
<p class="readout" id="readout">%(readout)s</p>
<div class="tw"><table class="st">
<caption id="caption">Claims this challenge can touch</caption>
<thead><tr><th scope="col">Claim</th><th scope="col" class="n">Value</th><th scope="col">At this assumption</th></tr></thead>
<tbody id="body">%(rows)s</tbody>
</table></div>
<p class="meta">Scripts: <a href="mscore.py">mscore.py</a>, <a href="build/valuation.py">build/valuation.py</a>, and the years identity in <a href="heartbeat-budget.html">the heartbeat essay</a>. Inputs: <a href="inputs-as-filed.csv">inputs-as-filed.csv</a>, <a href="content/valuation-inputs.json">the Dollarama harvest</a>, <a href="content/market-data.json">the cached weekly closes</a>.</p>

<h2>Question for Alex</h2>
<p class="lede">These are the joints this pass could not close. Nothing above invents an answer to them.</p>
<ol class="ask">
%(questions)s
</ol>
<p>The contract for a later model is <a href="INHERIT.md">INHERIT.md</a>.</p>
</main>
</div>
<script type="application/json" id="sweeps">%(payload)s</script>
<script>
(function () {
  var data = JSON.parse(document.getElementById("sweeps").textContent);
  var which = document.getElementById("which");
  var dial = document.getElementById("dial");
  var body = document.getElementById("body");
  var readout = document.getElementById("readout");
  var assume = document.getElementById("assume");
  var theme = document.getElementById("theme");
  function text(value) {
    return String(value).replace(/[&<>]/g, function (ch) {
      return {"&": "&amp;", "<": "&lt;", ">": "&gt;"}[ch];
    });
  }
  function show(value) {
    if (value === null || value === undefined) return "follows";
    if (value === true) return "yes";
    if (value === false) return "no";
    return String(value);
  }
  function point() {
    var sweep = data.sweeps[which.value];
    return sweep.points[Number(dial.value)];
  }
  function draw() {
    var sweep = data.sweeps[which.value];
    var row = point();
    var html = "";
    data.order.forEach(function (id) {
      var claim = row.claims[id];
      if (!claim) return;
      html += "<tr class=\\"" + (claim.holds ? "ok" : "no") + "\\"><th scope=\\"row\\">" + text(claim.short) +
        "</th><td class=\\"n\\">" + text(show(claim.actual)) + "</td><td>" +
        (claim.holds ? "holds" : "does not hold") + "</td></tr>";
    });
    body.innerHTML = html;
    assume.textContent = String(row.value) + (sweep.unit ? " " + sweep.unit : "");
    readout.textContent = sweep.question + ". " + row.summary + ".";
    dial.setAttribute("aria-valuetext", assume.textContent);
  }
  which.addEventListener("change", function () {
    var sweep = data.sweeps[which.value];
    dial.max = String(sweep.points.length - 1);
    var at = 0;
    sweep.points.forEach(function (item, index) { if (item.baseline) at = index; });
    dial.value = String(at);
    draw();
  });
  dial.addEventListener("input", draw);
  var asked = new URLSearchParams(location.search).get("theme");
  if (asked === "dark" || asked === "light") document.documentElement.setAttribute("data-theme", asked);
  function dark() {
    var mode = document.documentElement.getAttribute("data-theme");
    if (mode === "dark") return true;
    if (mode === "light") return false;
    return window.matchMedia("(prefers-color-scheme: dark)").matches;
  }
  function label() { theme.textContent = dark() ? "Light" : "Dark"; }
  label();
  theme.addEventListener("click", function () {
    document.documentElement.setAttribute("data-theme", dark() ? "light" : "dark");
    label();
  });
  draw();
})();
</script>
</body>
</html>
""" % {
        "site": SITE,
        "fiction": fiction,
        "choices": "\n".join(choices),
        "bars": "".join(bars),
        "counts": "".join(counts),
        "cards": "".join(cards),
        "options": "".join(options),
        "max": len(opening["points"]) - 1,
        "index": base_index,
        "readout": esc(readout),
        "rows": _rows(base, order),
        "questions": "".join(questions),
        "payload": payload,
    }


def publish():
    from substrate.verify import publish as compile_records
    report = compile_records(write=True)
    changed = []
    if report["problems"] or not report["graph"] or not report["sweeps"]:
        return changed
    text = render(report)
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if old != text:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write(text)
        changed.append("substrate.html")
    return changed


if __name__ == "__main__":
    wrote = publish()
    print("substrate page: " + (", ".join(wrote) if wrote else "unchanged"))
