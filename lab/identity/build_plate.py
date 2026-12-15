#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate lab/identity/index.html from the public record.

Reads mscore.py, content/valuation-output.json and the public identity
fields in content/pieces.json. Does not read the birth date. Writes
index.html and plate.json. A second run with the same inputs prints
"identity rewrote: nothing".

The site build (build/build_site.py) does not read this folder. Run
this script after changing plate.css colours or the sources above.
"""
import hashlib, html, importlib.util, io, json, os, re, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MINUS = "\u2212"
EM = "\u2014"
TOP, BOT = -1.2, -4.2
CUTS = (-1.78, -2.22)
COEF = [
    ("DSRI", 0.920, "receivables"),
    ("GMI", 0.528, "gross margin"),
    ("AQI", 0.404, "asset quality"),
    ("SGI", 0.892, "sales growth"),
    ("DEPI", 0.115, "depreciation"),
    ("SGAI", -0.172, "SG&A"),
    ("LVGI", -0.327, "leverage"),
    ("TATA", 4.679, "accruals"),
]
# Slips and books for plate 04. Fictional, planted, not a client file.
SLIPS = [("X01", 450), ("X02", 800), ("X03", 450), ("X04", 750)]
BOOKS = [("X01", 450), ("X01", 450), ("X02", 800), ("X04", 750)]
QUARTERS = [
    ("Q1", "9 May", 52.129, 83.018),
    ("Q2", "8 August", 54.875, 118.641),
    ("Q3", "14 November", 41.116, 125.516),
]


def esc(s):
    return html.escape(str(s), quote=True)


def money(n):
    return f"{n:,.2f}"


def plain_headline(raw):
    return re.sub(r"<[^>]+>", "", raw or "").strip()


def y_frac(m):
    return (TOP - m) / (TOP - BOT)


def load_mscore():
    path = os.path.join(ROOT, "mscore.py")
    spec = importlib.util.spec_from_file_location("mscore_mod", path)
    mod = importlib.util.module_from_spec(spec)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        spec.loader.exec_module(mod)
    return mod


def score_case(mod, t, p, include_sec):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        v = mod.mscore(t, p, include_sec, "plate")
    return v


def contrast_of(a, b):
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    def lum(h):
        h = h.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    L1, L2 = lum(a), lum(b)
    hi, lo = max(L1, L2), min(L1, L2)
    return (hi + 0.05) / (lo + 0.05)


def css_block(css, pattern):
    m = re.search(pattern + r"\{([^}]+)\}", css)
    if not m:
        raise SystemExit("plate.css is missing " + pattern)
    out = {}
    for name, value in re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})", m.group(1)):
        out[name] = value.lower()
    return out


def check_colours(css):
    dark = css_block(css, r":root")
    light = css_block(css, r':root\[data-theme="light"\]')
    report = {}
    for face, tok in (("dark", dark), ("light", light)):
        paper, ink = tok["--paper"], tok["--ink"]
        ratios = {
            "ink": contrast_of(ink, paper),
            "ink-2": contrast_of(tok["--ink-2"], paper),
            "ink-3": contrast_of(tok["--ink-3"], paper),
            "reversal": contrast_of(tok["--reversal"], paper),
            "edge": contrast_of(tok["--edge"], paper),
            "pressed": contrast_of(paper, ink),
        }
        for key, ratio in ratios.items():
            floor = 3.0 if key == "edge" else 4.5
            if ratio < floor:
                raise SystemExit(f"{face} {key} is {ratio:.2f}, below {floor}")
        report[face] = {k: round(v, 2) for k, v in ratios.items()}
        report[face]["paper"] = paper
        report[face]["reversal_hex"] = tok["--reversal"]
    return report


def compute():
    mod = load_mscore()
    sino10 = score_case(mod, mod.sf10, mod.sf09c, True)
    sino09 = score_case(mod, mod.sf09, mod.sf08, True)
    nortel = score_case(mod, mod.nt02, mod.nt01, False)
    expect = {"sino10": -1.929289, "sino09": -2.737383, "nortel": -3.806211}
    got = {"sino10": sino10["M"], "sino09": sino09["M"], "nortel": nortel["M"]}
    for key, target in expect.items():
        if abs(got[key] - target) > 5e-7:
            raise SystemExit(f"{key} computed {got[key]:.6f}, page records {target:.6f}")

    def flags(cut):
        return sum(1 for m in got.values() if m > cut)
    if flags(CUTS[0]) != 0 or flags(CUTS[1]) != 1:
        raise SystemExit(f"flag counts drifted: {flags(CUTS[0])} at {CUTS[0]}, {flags(CUTS[1])} at {CUTS[1]}")
    if not (sino10["M"] > CUTS[1] and sino10["M"] < CUTS[0]):
        raise SystemExit("Sino-Forest FY2010 is no longer the score between the cutoffs")

    dep = score_case(
        mod,
        mod.Y(**{**mod.sf10.__dict__, "dep": 754393}),
        mod.Y(**{**mod.sf09c.__dict__, "dep": 527090}),
        True,
    )
    if not (CUTS[1] < dep["M"] < CUTS[0]):
        raise SystemExit(f"depletion sensitivity {dep['M']:.4f} is not between the cutoffs")

    contrib = []
    for name, coef, label in COEF:
        contrib.append({
            "term": name,
            "label": label,
            "coef": coef,
            "ratio": round(sino10[name], 6),
            "value": round(coef * sino10[name], 6),
        })
    total = round(-4.84 + sum(c["value"] for c in contrib), 6)
    if abs(total - round(sino10["M"], 6)) > 5e-4:
        raise SystemExit(f"contributions sum to {total}, score is {sino10['M']:.6f}")

    quarters = []
    for name, filed, rev, ar in QUARTERS:
        exact = ar / rev * 91.25
        quarters.append({
            "name": name,
            "filed": filed,
            "revenue": rev,
            "receivable": ar,
            "days_exact": round(exact, 3),
            "days": int(round(exact)),
        })
    if [q["days"] for q in quarters] != [145, 197, 279]:
        raise SystemExit("Poseidon days no longer match the essay: " + str([q["days"] for q in quarters]))

    val = json.load(open(os.path.join(ROOT, "content", "valuation-output.json"), encoding="utf-8"))
    anchors = {a["anchor"]: a for a in val["anchors"]}
    exp, maint = anchors["Expansion reading"], anchors["Maintenance reading"]
    lattice = {r["g"]: r for r in val["lattice"]["rows"]}
    r0, r59, r100 = lattice[0], lattice[59], lattice[100]

    def d(a, b):
        return round(a - b, 2)

    spread = d(exp["value_per_share"], maint["value_per_share"])
    growth_59 = d(r59["high"], r59["low"])
    growth_0 = d(r0["high"], r0["low"])
    expansion_2 = d(r59["low"], r0["low"])
    expansion_3 = d(r59["high"], r0["high"])
    checks = {
        "anchor expansion": (exp["value_per_share"], 187.16),
        "anchor maintenance": (maint["value_per_share"], 125.14),
        "spread": (spread, 62.02),
        "growth at 59": (growth_59, 50.94),
        "growth at 0": (growth_0, 45.87),
        "expansion at 2": (expansion_2, 10.99),
        "expansion at 3": (expansion_3, 16.06),
        "lattice 0 low": (r0["low"], 125.14),
        "lattice 0 high": (r0["high"], 171.01),
        "lattice 59 low": (r59["low"], 136.13),
        "lattice 59 high": (r59["high"], 187.07),
        "lattice 100 low": (r100["low"], 143.77),
        "lattice 100 high": (r100["high"], 198.22),
        "book 0 low": (r0["low_book"], 122.87),
        "book 0 high": (r0["high_book"], 167.62),
        "book 59 low": (r59["low_book"], 134.93),
        "book 59 high": (r59["high_book"], 185.28),
        "cca vs book expansion": (exp["cca_versus_book_per_share"], 1.78),
        "cca vs book maintenance": (maint["cca_versus_book_per_share"], 2.27),
        "share price": (val["cost_of_capital"]["share_price"], 183.5),
        "terminal expansion": (round(exp["terminal_share_of_enterprise_value"], 4), 89.6153),
        "validation percent": (val["validation"]["difference_percent"], -5.5117),
    }
    for label, (got_n, want) in checks.items():
        if abs(got_n - want) > 1e-6:
            raise SystemExit(f"{label}: got {got_n}, expected {want}")
    if exp["terminal"]["growth"] != 3.0 or maint["terminal"]["growth"] != 2.0:
        raise SystemExit("anchor growth rates are not 3% and 2%")
    if abs(exp["growth_capex_share"] - 59.3488) > 1e-4:
        raise SystemExit("expansion share drifted")

    slip_sum = sum(a for _, a in SLIPS)
    book_sum = sum(a for _, a in BOOKS)
    if slip_sum != book_sum or slip_sum != 2450:
        raise SystemExit("fictional registers no longer sum to the same total")
    from collections import Counter
    extra_books = Counter(BOOKS) - Counter(SLIPS)
    extra_slips = Counter(SLIPS) - Counter(BOOKS)
    if extra_books != Counter({("X01", 450): 1}) or extra_slips != Counter({("X03", 450): 1}):
        raise SystemExit("the planted difference is no longer one duplicate and one missing slip")

    pieces = json.load(open(os.path.join(ROOT, "content", "pieces.json"), encoding="utf-8"))
    site = pieces["site"]
    if plain_headline(site.get("headline")) != "I make arguments you can audit.":
        raise SystemExit("the published headline changed; the plate quotes it")
    who = {
        "name": site["name"],
        "short": site["short"],
        "email": site["email"],
        "standing": site["standing"],
        "coop_term": site["coop_term"],
        "url": site["url"],
        "affiliation": site["affiliation"],
    }
    if "born" in who or any("born" in str(v).lower() for v in who.values()):
        raise SystemExit("identity payload picked up a birth field")

    close_pos = (val["cost_of_capital"]["share_price"] - maint["value_per_share"]) / spread * 100

    return {
        "scores": [
            {"id": "sino10", "name": "Sino-Forest FY2010", "short": "SF 2010", "m": round(sino10["M"], 6)},
            {"id": "sino09", "name": "Sino-Forest FY2009", "short": "SF 2009", "m": round(sino09["M"], 6)},
            {"id": "nortel", "name": "Nortel FY2002", "short": "Nortel 02", "m": round(nortel["M"], 6)},
        ],
        "scale": {"top": TOP, "bottom": BOT},
        "cutoffs": list(CUTS),
        "depletion": round(dep["M"], 2),
        "contributions": contrib,
        "contribution_sum": total,
        "cash_from_operations": 840085,
        "net_income": 395426,
        "quarters": quarters,
        "valuation": {
            "spread": spread,
            "close": val["cost_of_capital"]["share_price"],
            "close_pos": round(close_pos, 2),
            "expansion": exp["value_per_share"],
            "maintenance": maint["value_per_share"],
            "exact_share": exp["growth_capex_share"],
            "lattice_59_high": r59["high"],
            "growth_59": growth_59,
            "growth_0": growth_0,
            "expansion_2": expansion_2,
            "expansion_3": expansion_3,
            "r0": {"low": r0["low"], "high": r0["high"]},
            "r59": {"low": r59["low"], "high": r59["high"]},
            "r100": {"low": r100["low"], "high": r100["high"]},
            "book": {
                "0": {"low": r0["low_book"], "high": r0["high_book"]},
                "59": {"low": r59["low_book"], "high": r59["high_book"]},
            },
            "cca_expansion": exp["cca_versus_book_per_share"],
            "cca_maintenance": maint["cca_versus_book_per_share"],
            "terminal_expansion": exp["terminal_share_of_enterprise_value"],
            "terminal_maintenance": maint["terminal_share_of_enterprise_value"],
            "validation_percent": val["validation"]["difference_percent"],
        },
        "registers": {"slips": SLIPS, "books": BOOKS, "total": slip_sum},
        "who": who,
        "levers": {
            "2": {
                "figure": money(expansion_2),
                "share": round(expansion_2 / growth_59, 6),
                "label": "Expansion share, 0% to 59%. Growth held at 2%.",
            },
            "3": {
                "figure": money(expansion_3),
                "share": round(expansion_3 / growth_59, 6),
                "label": "Expansion share, 0% to 59%. Growth held at 3%.",
            },
        },
    }


def fmt_m(m):
    sign = MINUS if m < 0 else ""
    return sign + f"{abs(m):.3f}"


def fmt_cut(m):
    return (MINUS if m < 0 else "") + f"{abs(m):.2f}"


def render(data, colours, css_v, js_v):
    v = data["valuation"]
    who = data["who"]
    scores = data["scores"]
    max_abs = max(abs(c["value"]) for c in data["contributions"]) or 1
    hair = y_frac(CUTS[0]) * 100

    dots = "\n".join(
        f'<span class="dot" data-m="{s["m"]}" style="--y:{y_frac(s["m"]):.4f}"></span>'
        for s in scores
    )
    srows = "\n".join(
        f'<p class="srow" data-m="{s["m"]}" style="--y:{y_frac(s["m"]):.4f}">'
        f'<span class="long">{esc(s["name"])}</span>'
        f'<span class="short">{esc(s["short"])}</span> '
        f'<b>{fmt_m(s["m"])}</b></p>'
        for s in scores
    )
    list_items = "\n".join(
        f'<li data-m="{s["m"]}"><span class="nm">{esc(s["name"])}</span>'
        f'<span class="mv">{fmt_m(s["m"])}</span>'
        f'<span class="st">Below the line</span></li>'
        for s in scores
    )
    contrib_rows = []
    for c in data["contributions"]:
        width = abs(c["value"]) / max_abs * 50
        side = "pos" if c["value"] >= 0 else "neg"
        sign = "+" if c["value"] > 0 else MINUS
        shown = sign + f"{abs(c['value']):.3f}"
        contrib_rows.append(
            "<tr>"
            f"<th scope=\"row\">{esc(c['term'])}</th>"
            f"<td>{esc(c['label'])}</td>"
            f"<td>{shown}</td>"
            f"<td><div class=\"ctrack\" aria-hidden=\"true\">"
            f"<span class=\"cbar {side}\" style=\"width:{width:.2f}%\"></span></div></td>"
            "</tr>"
        )
    q_max = max(q["days"] for q in data["quarters"])
    q_rows = []
    for q in data["quarters"]:
        w = q["days"] / q_max * 100
        q_rows.append(
            "<li>"
            f"<span class=\"qname\">{esc(q['name'])}<span class=\"qrev\"> {esc(q['filed'])}</span></span>"
            f"<span class=\"track\"><i style=\"--w:{w:.2f}\"></i></span>"
            f"<span class=\"qdays\">{q['days']} days</span>"
            "</li>"
        )
    q_note = "; ".join(
        f"{q['name']} {q['revenue']:.3f} revenue, {q['receivable']:.3f} receivable, "
        f"{q['days_exact']:.1f} days before rounding"
        for q in data["quarters"]
    )

    def reg_rows(pairs):
        body = []
        for src, amt in pairs:
            body.append(f"<tr><td>{esc(src)}</td><td>{amt:,}</td></tr>")
        return "\n".join(body)

    js_data = {
        "scale": data["scale"],
        "cutoffs": data["cutoffs"],
        "scores": [{"id": s["id"], "name": s["name"], "m": s["m"]} for s in scores],
        "levers": data["levers"],
    }
    payload = json.dumps(js_data, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c")

    light, dark = colours["light"], colours["dark"]
    dep = data["depletion"]
    dep_txt = fmt_cut(dep) if dep < 0 else f"{dep:.2f}"

    early = (
        "<script>\n"
        "(function(){var q=null,t=null;\n"
        "try{q=new URLSearchParams(location.search).get('theme');}catch(e){}\n"
        "try{t=localStorage.getItem('theme');}catch(e){}\n"
        "var pick=(q==='light'||q==='dark')?q:t;\n"
        "document.documentElement.setAttribute('data-theme',pick==='light'?'light':'dark');\n"
        "document.documentElement.className+=' js';})();\n"
        "</script>\n"
    )

    parts = []
    parts.append(f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{esc(who['short'])} · Rule</title>
<meta name="description" content="Three company-years a fraud screen could score. None flagged at {MINUS}1.78. One flags at {MINUS}2.22. A plate for the work of {esc(who['short'])}.">
<meta name="color-scheme" content="light dark">
<meta name="author" content="{esc(who['name'])}">
<link rel="preload" href="../../InterVariable-sub.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="plate.css?v={css_v}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%2312110e'/%3E%3Cpath d='M4 15 H28' stroke='%23f3f0e6' stroke-width='2'/%3E%3C/svg%3E">
{early}</head>
<body>
<a class="skip" href="#cutoff">Skip to the cutoff</a>
<header class="bar">
  <p class="mark"><a href="#top">Rule</a></p>
  <nav class="nav" aria-label="Plates">
    <a href="#cutoff">01 Cutoff</a>
    <a href="#lever">02 Lever</a>
    <a href="#unfiled">03 Unfiled</a>
    <a href="#totals">04 Totals</a>
  </nav>
  <div class="tools">
    <a href="../../resume.html">Resume</a>
    <a href="mailto:{esc(who['email'])}">{esc(who['email'])}</a>
    <div class="themes" role="group" aria-label="Theme">
      <button type="button" data-theme-pick="dark" aria-pressed="true">Obsidian</button>
      <button type="button" data-theme-pick="light" aria-pressed="false">Archival light</button>
    </div>
  </div>
</header>
<main id="top" class="wrap">
<section class="plate" id="cutoff">
  <div class="open">
    <div class="ident">
      <div class="who">
        <h1>{esc(who['short'])}</h1>
        <p class="line">I make arguments you can <em>audit</em>.</p>
        <p>{esc(who['affiliation'][0])}, {esc(who['affiliation'][1])}. Accounting and Financial Management, Analytics stream. Standing {esc(who['standing'])}. Co-op term {esc(who['coop_term'])}.</p>
      </div>
      <p class="meta"><a href="../../resume.html#sec-experience">Tax associate, Taxwide, January to April 2026.</a> The resume records T1 preparation and reconciliation across 200+ client files.</p>
    </div>
    <div class="poster">
      <p class="kicker">01 &nbsp; The cutoff</p>
      <p class="fraction" id="fraction" aria-hidden="true"><span class="num" id="num">0</span><span class="frac-bar"></span><span class="den">3</span></p>
      <p class="unit">Company-years flagged</p>
      <p class="status" id="status" aria-live="polite">0 of 3 above the line at {MINUS}1.78. This is a published cutoff.</p>
      <p class="record" id="record">The record does not move. At the standard cutoff of {MINUS}1.78, the screen flags 0 of 3. At {MINUS}2.22 it flags Sino-Forest FY2010 and nothing else. Nortel FY2002 and Sino-Forest FY2009 are not close to either line. Poseidon never became a year the model can score.</p>
      <p class="mech">Receivables and sales growth both push the FY2010 score toward a flag. The accrual term points the other way: operating cash flow exceeded net income, because timber purchases were capitalised.</p>
    </div>
    <div class="instrument">
      <div class="staff" id="staff">
        <div class="hair" id="hair" style="top:{hair:.4f}%"></div>
        <div class="scores">{srows}</div>
        <div class="axis" role="presentation"><div class="spine"></div>{dots}</div>
        <div class="cuts">
          <p class="cut" style="--y:{y_frac(CUTS[0]):.4f}">{MINUS}1.78<span>standard</span></p>
          <p class="cut" style="--y:{y_frac(CUTS[1]):.4f}">{MINUS}2.22<span>permissive</span></p>
        </div>
      </div>
      <div class="controls js-only">
        <label class="ctl" for="cut">Cutoff</label>
        <input id="cut" type="range" min="{BOT}" max="{TOP}" step="0.01" value="{CUTS[0]}">
        <div class="choices">
          <button type="button" class="choice" data-cut="{CUTS[0]}" aria-pressed="true">{MINUS}1.78 standard</button>
          <button type="button" class="choice" data-cut="{CUTS[1]}" aria-pressed="false">{MINUS}2.22 permissive</button>
        </div>
      </div>
      <p class="legend">Filled square, above the line. Open square, below it. Solid rule, a published cutoff. Dashed rule, a cutoff you set. Drag the axis, or use the control. The record paragraph does not change.</p>
      <ul class="scorelist">
        {list_items}
        <li><span class="nm">Poseidon 2012</span><span class="mv">no score</span><span class="st"><a href="#unfiled">No annual filing</a></span></li>
      </ul>
    </div>
  </div>
  <table class="contrib">
    <caption>Weighted contributions, Sino-Forest FY2010. Each figure is the ratio times its coefficient. With the constant {MINUS}4.84 they sum to {fmt_m(scores[0]['m'])}.</caption>
    <thead><tr><th scope="col">Term</th><th scope="col">What it measures</th><th scope="col">Contribution</th><th scope="col">From zero</th></tr></thead>
    <tbody>
    {''.join(contrib_rows)}
    </tbody>
  </table>
  <p class="source">Inputs are US$ thousands as transcribed in <a href="../../flagged-in-hindsight.html">Flagged in Hindsight</a>: cash from operations {data['cash_from_operations']:,}, net income {data['net_income']:,}. Replacing depreciation with timber depletion, the sensitivity in that essay, moves this score to {dep_txt}. It stays between the two published cutoffs. Scores are computed by <code>mscore.py</code> from the same specification the essay states. Beneish, Financial Analysts Journal, 1999, was not obtained; the coefficients are the three-way reproduction the essay records. Selected known cases cannot support a detection rate.</p>
</section>
""")
    parts.append(f"""<section class="plate" id="lever">
  <p class="kicker">02 &nbsp; The larger lever</p>
  <h2>The $62.02 is not one assumption.</h2>
  <p class="record">Dollarama, per share. The expansion anchor is ${money(v['expansion'])} and the maintenance anchor is ${money(v['maintenance'])}. The difference is ${money(v['spread'])}. The two cases change both terminal growth and how much of the capital programme is treated as expansion. Holding one lever still shows which difference is larger.</p>
  <div class="lockup" aria-hidden="true">
    <p class="lever" id="lev-exp" style="--share:{data['levers']['2']['share']}">
      <span class="lv"><small>$</small><span id="lev-exp-n">{data['levers']['2']['figure']}</span></span>
      <span class="ll" id="lev-exp-l">{esc(data['levers']['2']['label'])}</span>
    </p>
    <p class="lever" style="--share:1">
      <span class="lv"><small>$</small>{money(v['growth_59'])}</span>
      <span class="ll">Terminal growth, 2% to 3%. Expansion held at 59%.</span>
    </p>
  </div>
  <div class="controls js-only">
    <div class="choices" role="group" aria-label="Which growth rate is held fixed">
      <button type="button" class="choice" data-hold-btn="2" aria-pressed="true">Hold growth at 2%</button>
      <button type="button" class="choice" data-hold-btn="3" aria-pressed="false">Hold growth at 3%</button>
    </div>
  </div>
  <p class="legend">Type size is the per-share effect. The growth switch is the same number in both readings. The expansion effect is the number that moves, and it stays smaller. Held at 3%, expansion from 0% to 59% is ${money(v['expansion_3'])} against the same ${money(v['growth_59'])}.</p>
  <table class="grid-table">
    <caption class="source">Lattice cells with the tax shield on capital cost allowance. The recorded expansion case, growth share {v['exact_share']}%, is ${money(v['expansion'])}, not the 59% cell at ${money(v['lattice_59_high'])}.</caption>
    <thead><tr><th scope="col">Expansion share</th><th scope="col">Growth 2%</th><th scope="col">Growth 3%</th><th scope="col">Growth switch</th></tr></thead>
    <tbody>
      <tr><th scope="row">0%</th><td>{money(v['r0']['low'])}</td><td>{money(v['r0']['high'])}</td><td>{money(v['growth_0'])}</td></tr>
      <tr><th scope="row">59%</th><td>{money(v['r59']['low'])}</td><td>{money(v['r59']['high'])}</td><td class="on" data-hold="growth">{money(v['growth_59'])}</td></tr>
      <tr><th scope="row">0% to 59%</th><td class="on" data-hold="2">{money(v['expansion_2'])}</td><td data-hold="3">{money(v['expansion_3'])}</td><td></td></tr>
    </tbody>
  </table>
  <div class="ruler" aria-hidden="true">
    <span class="ruler-close" style="left:{v['close_pos']}%">${money(v['close'])} close</span>
    <span class="ruler-tick" style="left:{v['close_pos']}%"></span>
    <span class="ruler-line"></span>
    <span class="ruler-end a">${money(v['maintenance'])} maintenance</span>
    <span class="ruler-end b">${money(v['expansion'])} expansion</span>
  </div>
  <p class="record">The close of ${money(v['close'])} sits between the anchors, nearer the expansion case. It does not say which lever the price is paying for. At 100% expansion the lattice reads ${money(v['r100']['low'])} and ${money(v['r100']['high'])}. Substituting book depreciation for capital cost allowance moves the anchor cases by ${money(v['cca_maintenance'])} and ${money(v['cca_expansion'])} a share. Those deltas are not on the type scale: at the size of the growth figure they would be too small to read, which is the comparison.</p>
  <p class="source">Read from <code>content/valuation-output.json</code>. This plate does not re-run the model. In the expansion case, terminal value is {v['terminal_expansion']:.1f}% of enterprise value; in the maintenance case, {v['terminal_maintenance']:.1f}%. The recorded current-tax check is {abs(v['validation_percent']):.2f}% below the disclosed tax on the Canadian base. The issuer does not disclose the pools. The reconstruction is the subject of <a href="../../canadian-dcf-cca.html">the tax base nobody discloses</a>.</p>
</section>
""")
    parts.append(f"""<section class="plate" id="unfiled">
  <p class="kicker">03 &nbsp; The year that was not filed</p>
  <h2>The signal was in the quarters. The model only scores a year.</h2>
  <p class="record">Poseidon Concepts, 2012. Receivables against that quarter's revenue, times 91.25, rounded. Revenue does not rise with them. The fourth position is not a longer bar. A year and a day-count are different units, so the missing filing is drawn as an empty frame, not as a fourth reading on this scale.</p>
  <ul class="quarters">
    {''.join(q_rows)}
  </ul>
  <div class="missing">
    <div class="frame" role="img" aria-label="Empty frame. The fiscal 2012 annual filing was never made."></div>
    <p>Fiscal 2012 annual statements. Never filed. The M-score compares a year with the year before it. There is no year, so Poseidon is outside the 3.</p>
  </div>
  <p class="source">Days computed here from the quarterly figures in Flagged in Hindsight, which cites Re MacKenzie, 2016 ABASC 161, paragraph 20. The filings are 9 May, 8 August and 14 November 2012. {esc(q_note)}. On 14 February 2013 the company said about $95 million to $106 million of the $148.1 million nine-month revenue should not have been recorded. That sentence is not in the November filing. The essay separates it from the 2016 settlement.</p>
</section>
""")
    parts.append(f"""<section class="plate" id="totals">
  <p class="fiction">Fictional. North Slip is not a client, not Taxwide, and not a filing. The rows were written by the generator in this folder so a sum can match while the set does not.</p>
  <p class="kicker">04 &nbsp; The totals that match</p>
  <h2>Two registers, one total, not one set.</h2>
  <div class="sums">
    <p class="sum"><span>Slips issued</span><b>2,450</b><span>four sources</span></p>
    <p class="sum"><span>On the books</span><b>2,450</b><span>four rows</span></p>
  </div>
  <p class="record">A sum-only review sees two equal totals and would sign. X01 appears twice on the books and X03 is missing. Both amounts are 450. Replacing the extra X01 with X03 restores one row per source and changes neither total.</p>
  <div class="view-sum">
    <table class="reg">
      <caption>Each register in the order it was written.</caption>
      <thead><tr><th scope="col">Slips</th><th scope="col">Amount</th><th scope="col">Books</th><th scope="col">Amount</th></tr></thead>
      <tbody>
        <tr><td>X01</td><td>450</td><td>X01</td><td>450</td></tr>
        <tr><td>X02</td><td>800</td><td>X01</td><td>450</td></tr>
        <tr><td>X03</td><td>450</td><td>X02</td><td>800</td></tr>
        <tr><td>X04</td><td>750</td><td>X04</td><td>750</td></tr>
      </tbody>
      <tfoot><tr><th scope="row">Total</th><td>2,450</td><th scope="row">Total</th><td>2,450</td></tr></tfoot>
    </table>
  </div>
  <div class="view-align">
    <table class="reg">
      <caption>Paired by source ID. The two unmatched rows are the same amount with opposite errors.</caption>
      <thead><tr><th scope="col">Source</th><th scope="col">Slips</th><th scope="col">Books</th><th scope="col">Reading</th></tr></thead>
      <tbody>
        <tr><td>X03</td><td>450</td><td class="gap">absent</td><td>On the slips, not on the books</td></tr>
        <tr><td>X01</td><td class="gap">absent</td><td><span class="struck">450</span></td><td>Second book row, no second slip</td></tr>
        <tr><td>X01</td><td>450</td><td>450</td><td>Matches</td></tr>
        <tr><td>X02</td><td>800</td><td>800</td><td>Matches</td></tr>
        <tr><td>X04</td><td>750</td><td>750</td><td>Matches</td></tr>
      </tbody>
      <tfoot><tr><th scope="row">Total</th><td>2,450</td><td>2,450</td><td>Unchanged</td></tr></tfoot>
    </table>
  </div>
  <div class="controls js-only">
    <button type="button" class="choice" id="pair" aria-pressed="false">Pair by source ID</button>
  </div>
</section>
""")
    parts.append(f"""<section class="plate colo" id="colophon">
  <p class="kicker">Colophon</p>
  <h2>What the marks mean</h2>
  <dl>
    <dt>Colour</dt>
    <dd><span class="swatch" aria-hidden="true"></span>Reversal is the only chromatic colour. It means a recorded score is above the line, and it means nothing else. Obsidian ink on paper measures {dark['ink']}:1, reversal {dark['reversal']}:1, the smallest text {dark['ink-3']}:1, a control edge {dark['edge']}:1. Archival light measures {light['ink']}:1, {light['reversal']}:1, {light['ink-3']}:1 and {light['edge']}:1. Text is held to 4.5:1 and a control edge to 3:1. Pressed buttons reverse paper and ink.</dd>
    <dt>Type</dt>
    <dd>One family, the site's Inter subset, on a scale that is either a reading size or a number whose size is an effect. The Dollarama lockup sets the growth switch at full size and the expansion effect at its share of that size. No second face, no italic except the verb in the sentence the homepage already prints.</dd>
    <dt>The rule</dt>
    <dd>A compositor's rule is the metal strip that prints a line. Here the line is a cutoff. Solid, it is one of the two values the essay publishes. Dashed, it is a value a reader has set, and the page says so. The opening is a 12-column grid: the finding in the first five, the staff in the last seven. The columns are not numbered. A number that does not locate anything is not a mark.</dd>
    <dt>The sphere</dt>
    <dd>Replaced on this plate. The sphere places sections of documents. This plate places a conclusion relative to a line. Remembering the sphere and not the finding is the failure this study is built against. The archive is unchanged: <a href="../../atlas.html">the atlas</a> and <a href="../../index.html">the homepage</a> still carry it.</dd>
    <dt>Motion</dt>
    <dd>The cutoff rule moves when the reader moves it, 240ms when a control sets it, and with no easing while a pointer drags. The numerator changes in the same frame as a crossing. Pairing the registers is a cut between two true pictures, not a glide. Nothing moves at rest. Reduced motion removes the 240ms. The instruments still show the same states.</dd>
    <dt>What this page is</dt>
    <dd>A study, assembled with AI assistance from <code>mscore.py</code>, the essay, and <code>content/valuation-output.json</code>. It does not add a claim about which transcriptions were checked by hand. That account stays in the essay. {esc(who['short'])} directs the tools and checks what ships.</dd>
  </dl>
</section>
<section class="plate" id="against">
  <p class="kicker">The case against this plate</p>
  <h2>A reader may remember the line and not the work.</h2>
  <p>Ten seconds on this page can produce a zero, a rule and a name, and still leave Taxwide as a line of type. The employment is one sentence so the finding keeps the poster. If the sentence is too small, the identity has failed the test it names, and the zero should move down. The other loss is narrower: a continuous cutoff invites the tuning the essay warns about. The dashed rule and the sentence that does not move are the defence. They are type, and a hurried reader can miss them.</p>
  <p class="source"><a href="../../flagged-in-hindsight.html">Flagged in Hindsight</a> · <a href="../../canadian-dcf-cca.html">The tax base nobody discloses</a> · <a href="../../resume.html">Resume</a> · <a href="../../index.html">Homepage</a></p>
</section>
</main>
<script type="application/json" id="plate-data">{payload}</script>
<script src="plate.js?v={js_v}"></script>
</body>
</html>
""")
    page = "".join(parts)
    if EM in page:
        raise SystemExit("an em dash got into the plate")
    if "born" in page.lower():
        raise SystemExit("the plate mentions birth")
    for href in re.findall(r'(?:href|src)="([^"]+)"', page):
        if href.startswith(("mailto:", "#", "data:")):
            continue
        path = href.split("?")[0].split("#")[0]
        target = os.path.normpath(os.path.join(HERE, path))
        if not os.path.exists(target):
            raise SystemExit("missing " + target)
    return page


def write_if_changed(path, text):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def main():
    css_path = os.path.join(HERE, "plate.css")
    js_path = os.path.join(HERE, "plate.js")
    css = open(css_path, encoding="utf-8").read()
    js = open(js_path, encoding="utf-8").read()
    colours = check_colours(css)
    data = compute()
    data["contrast"] = {
        face: {k: v for k, v in ratios.items() if k != "paper"}
        for face, ratios in colours.items()
    }
    css_v = hashlib.sha256(css.encode("utf-8")).hexdigest()[:8]
    js_v = hashlib.sha256(js.encode("utf-8")).hexdigest()[:8]
    page = render(data, colours, css_v, js_v)
    record = json.dumps(data, ensure_ascii=True, sort_keys=True, indent=1) + "\n"
    changed = []
    if write_if_changed(os.path.join(HERE, "index.html"), page):
        changed.append("index.html")
    if write_if_changed(os.path.join(HERE, "plate.json"), record):
        changed.append("plate.json")
    if changed:
        print("identity rewrote: " + ", ".join(changed))
    else:
        print("identity rewrote: nothing")


if __name__ == "__main__":
    main()
