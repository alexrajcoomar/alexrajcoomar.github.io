# -*- coding: utf-8 -*-
"""Write potter-ledger.html from content/potter-ledger.json.

Reported figures about HBO's Harry Potter series and the businesses around it,
each with a numbered source, beside worked questions whose numbers are made
up. No answer is typed: each is computed here from the inputs, and the module
refuses inputs under which a card would no longer say something true (the two
years of spending add to the reported total, the support costs are fully
passed on, the expansion lowers one measure and raises the other). A source
cited and not listed, or listed and not cited, is refused too.

Check 63 in build/build_site.py renders the region again and refuses the build
when the page differs.

Run:  python3 build/potter_ledger.py
"""
import json, math, os
import case_page as cp
from case_page import esc, fixed, money, num

PAGE = "potter-ledger.html"
TITLE = "The Potter Ledger"
DATA = os.path.join(cp.ROOT, "content", "potter-ledger.json")
WHO = "potter_ledger"

STYLE = """<style>
.pl-keys{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:22px 0 8px}
@media (max-width:800px){.pl-keys{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:480px){.pl-keys{grid-template-columns:minmax(0,1fr)}}
.pl-key{border-top:3px solid var(--ink);padding:10px 0 0}
.pl-key p{margin:4px 0 0;font-size:.9rem;color:var(--ink-2);line-height:1.45}
.pl-where{font-size:.82rem;color:var(--accent);font-weight:640;margin:0 0 8px;letter-spacing:.01em}
.pl-how{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:18px 0 0;padding:0;list-style:none}
@media (max-width:800px){.pl-how{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:480px){.pl-how{grid-template-columns:minmax(0,1fr)}}
.pl-how li{border-top:1px solid var(--rule);padding-top:8px;font-size:.92rem;color:var(--ink-2)}
.pl-how b{display:block;color:var(--ink);font-size:.98rem;margin-bottom:2px}
.pl-mark{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0 4px}
.pl-mark input[type=text]{font:inherit;min-height:44px;padding:6px 10px;border:1px solid var(--rule-strong);background:var(--paper);color:var(--ink);width:8.5rem}
.pl-mark button{font:inherit;min-height:44px;padding:8px 14px;border:1px solid var(--rule-strong);background:var(--paper);color:var(--ink);cursor:pointer}
.pl-done{display:flex;align-items:center;gap:8px;min-height:44px;font-weight:600;cursor:pointer;margin-top:8px}
.pl-ok{color:var(--tool);font-weight:640}
.pl-no{color:var(--accent);font-weight:640}
.pl-prog{margin:10px 0 0;font-variant-numeric:tabular-nums;color:var(--ink-2)}
</style>
"""

SCRIPT = r"""<script>
(function(){
var KEY='potter-ledger-done';
var done={};try{done=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
var cards=[].slice.call(document.querySelectorAll('.cp-card[data-k]'));
var prog=document.getElementById('pl-prog');
function paint(){
  var c=0;
  cards.forEach(function(card){
    var box=card.querySelector('.pl-done input');
    if(!box) return;
    box.checked=!!done[card.getAttribute('data-k')];
    if(box.checked) c++;
  });
  if(prog) prog.textContent=c+' of '+cards.length+' done';
}
cards.forEach(function(card){
  var box=card.querySelector('.pl-done input');
  if(box) box.addEventListener('change',function(){
    done[card.getAttribute('data-k')]=box.checked;
    try{localStorage.setItem(KEY,JSON.stringify(done))}catch(e){}
    paint();
  });
  var btn=card.querySelector('.pl-mark button');
  if(!btn) return;
  btn.addEventListener('click',function(){
    var inp=card.querySelector('.pl-mark input');
    var out=card.querySelector('.pl-mark-out');
    var want=parseFloat(inp.getAttribute('data-ans'));
    var tol=parseFloat(inp.getAttribute('data-tol')||'0.05');
    var got=parseFloat(String(inp.value).replace(/[^0-9.\-]/g,''));
    if(!isFinite(got)){out.className='pl-mark-out pl-no';out.textContent='Enter a number.';return;}
    if(Math.abs(got-want)<=tol){out.className='pl-mark-out pl-ok';out.textContent='Matches the computed answer.';}
    else{out.className='pl-mark-out pl-no';out.textContent='Not yet. Open the answer and check the trap.';}
  });
});
paint();
})();
</script>
"""


def load():
    return json.load(open(DATA, encoding="utf-8"))


def gbp(x, dp=2):
    return money(x, "\u00a3", "m", dp)


def usd(x, dp=1):
    return money(x, "$", "m", dp)


def _hold(ok, why):
    if not ok:
        raise SystemExit("%s: %s" % (WHO, why))


def facts(d=None):
    d = d or load()
    r, p = d["reported"], d["practice"]
    f = {"d": d, "r": r, "p": p}
    _hold(abs(r["spend_2024"] + r["spend_2025"] - r["spend_total"]) < 0.05,
          "the two years of spending no longer add to the reported total")
    _hold(abs(r["prince_gross_usd"] / 1e6 - r["prince_gross"]) < 0.05,
          "the Half-Blood Prince all-releases total no longer rounds to the printed gross")
    _hold(abs(r["prince_gross_2009_usd"] / 1e6 - r["prince_gross_2009"]) < 0.0005,
          "the Half-Blood Prince original-run dollars no longer match the millions figure")
    f["thrones"] = r["thrones_episode"] * r["thrones_episodes"]
    f["dumbledore_x"] = r["dumbledore_gross"] / r["dumbledore_budget"]
    f["prince_x"] = r["prince_gross"] / r["prince_budget"]
    f["prince_x_2019"] = r["prince_gross_2019"] / r["prince_budget"]
    f["tour_margin"] = 100.0 * r["tour_profit_2024"] / r["tour_turnover_2024"]
    f["tour_margin_2018"] = 100.0 * r["tour_profit_2018"] / r["tour_rev_2018"]
    f["tour_growth"] = 100.0 * (r["tour_profit_2024"] / r["tour_profit_2023"] - 1)
    f["spend_ramp"] = r["spend_2025"] / r["spend_2024"]
    f["amort"] = r["amort_individual"] + r["amort_group"]
    f["amort_bn"] = f["amort"] / 1000.0
    f["game_bn"] = r["game_sales_usd"] / 1000.0

    e = p["episode"]
    f["episode"] = e["direct"] + e["overhead"]

    (x0, y0), (x1, y1) = p["seasons"]["low"], p["seasons"]["high"]
    f["per_ep"] = (y1 - y0) / float(x1 - x0)
    f["fixed"] = y1 - f["per_ep"] * x1
    _hold(abs(f["fixed"] + f["per_ep"] * x0 - y0) < 1e-9, "the two seasons do not sit on one cost line")

    g = p["learning"]
    avg = lambda n: g["first"] * (g["rate"] / 100.0) ** math.log(n, 2)
    f["avg_a"], f["avg_b"] = avg(g["from"]), avg(g["to"])
    f["tot_a"], f["tot_b"] = f["avg_a"] * g["from"], f["avg_b"] * g["to"]
    f["sets"] = f["tot_b"] - f["tot_a"]
    f["sets_wrong"] = (g["to"] - g["from"]) * f["avg_b"]
    f["lc_b"] = math.log(g["rate"] / 100.0) / math.log(2)

    o = p["overhead"]
    f["day_rate"] = o["budget"] * 1e6 / o["days"]
    f["charged"] = f["day_rate"] * o["season_days"] / 1e6
    f["under"] = o["actual"] - o["budget"]

    b = p["builds"]
    f["build_rate"] = b["cost"] / float(b["builds"])
    f["build_share"] = f["build_rate"] * b["season"]

    s = p["support"]
    a, c = s["security_to"]["power"] / 100.0, s["power_to"]["security"] / 100.0
    f["P"] = (s["power"] + a * s["security"]) / (1 - a * c)
    f["S"] = s["security"] + c * f["P"]
    for k in ("stages", "tour"):
        f["sup_" + k] = (s["power_to"][k] * f["P"] + s["security_to"][k] * f["S"]) / 100.0
        f["dir_" + k] = (s["power"] * s["power_to"][k] / float(100 - s["power_to"]["security"])
                         + s["security"] * s["security_to"][k] / float(100 - s["security_to"]["power"]))
    f["pool"] = s["power"] + s["security"]
    _hold(abs(f["sup_stages"] + f["sup_tour"] - f["pool"]) < 1e-9
          and abs(f["dir_stages"] + f["dir_tour"] - f["pool"]) < 1e-9, "the support costs are not fully passed on")

    j = p["joint"]
    f["jt_series"] = j["cost"] * j["series"] / float(j["series"] + j["tour"])
    f["jt_tour"] = j["cost"] - f["jt_series"]
    f["refurb"] = j["tour_after"] - j["tour"] - j["refurbish"]
    _hold(f["refurb"] > 0, "refurbishing no longer adds value, and the card says to do it")

    v = p["game"]
    f["price"] = r["game_sales_usd"] / float(r["game_units"])
    f["cm"] = f["price"] * (100 - v["variable"]) / 100.0
    f["be"] = v["fixed"] / f["cm"]
    cm_all = f["cm"] * r["game_units"]
    f["game_profit"] = cm_all - v["fixed"]
    f["game_cm"] = cm_all
    f["game_dol"] = cm_all / f["game_profit"]
    f["game_mos"] = 100.0 * (r["game_units"] - f["be"]) / r["game_units"]
    f["game_fall"] = v["fall"] * cm_all / f["game_profit"]

    m = p["film"]
    f["film_share"] = m["gross"] * m["share"] / 100.0
    f["film_cost"] = m["make"] + m["market"]
    f["film_loss"] = f["film_cost"] - f["film_share"]
    f["film_be"] = f["film_cost"] * 100.0 / m["share"]
    _hold(f["film_loss"] > 0, "the fourth film no longer loses money, and the card says not to make it")

    w = p["wait"]
    _hold(sum(x[1] for x in w["outcomes"]) == 100, "the chances do not add to 100%")
    f["ev"] = sum(x[1] * x[2] for x in w["outcomes"]) / 100.0
    f["ev_now"] = f["ev"] - w["cost"]
    f["ev_info"] = sum(x[1] * max(x[2] - w["cost"], 0) for x in w["outcomes"]) / 100.0
    f["evpi"] = f["ev_info"] - max(f["ev_now"], 0)

    n = p["rebuild"]
    q = n["rate"] / 100.0
    f["af"] = (1 - (1 + q) ** -n["years"]) / q
    f["pv"] = f["af"] * n["yearly"]
    f["npv"] = f["pv"] - n["cost"]
    f["payback"] = n["cost"] / float(n["yearly"])

    x = p["flex"]
    f["static"] = f["fixed"] + f["per_ep"] * x["planned"]
    f["flexed"] = f["fixed"] + f["per_ep"] * x["ran"]
    f["gap"] = x["actual"] - f["static"]
    f["volume"], f["spend_var"] = f["flexed"] - f["static"], x["actual"] - f["flexed"]
    _hold(f["volume"] > 0 and f["spend_var"] > 0, "the overrun no longer has both parts the card explains")

    t = p["tour"]
    inc = r["tour_profit_2024"]
    f["roi0"] = 100.0 * inc / t["assets"]
    f["roi1"] = 100.0 * (inc + t["earns"]) / (t["assets"] + t["expansion"])
    f["ri0"] = inc - t["required"] * t["assets"] / 100.0
    f["ri1"] = inc + t["earns"] - t["required"] * (t["assets"] + t["expansion"]) / 100.0
    _hold(f["roi1"] < f["roi0"] and f["ri1"] > f["ri0"], "the expansion no longer moves the two measures apart")

    k = p["credit"]
    _hold(abs(r["credit_rate"] * (100 - k["tax"]) / 100.0 - r["credit_net"]) < 1e-9,
          "the credit after tax does not agree with the reported net rate")
    f["qualifying"] = k["core"] * r["credit_cap"] / 100.0
    f["credit"] = f["qualifying"] * r["credit_rate"] / 100.0
    f["credit_tax"] = f["credit"] * k["tax"] / 100.0
    f["kept"] = f["credit"] - f["credit_tax"]
    f["net_asset"] = k["core"] - f["credit"]
    f["release"] = f["credit"] / k["years"]

    cash = p["cash"]
    f["cash_credit"] = cash["qualifying"] * r["credit_rate"] / 100.0
    f["cash_credit_tax"] = f["cash_credit"] * k["tax"] / 100.0
    f["cash_credit_net"] = f["cash_credit"] - f["cash_credit_tax"]
    f["cash_end"] = cash["begin"] + cash["other_receipts"] - cash["qualifying"] - cash["other_payments"]
    f["cash_need"] = cash["minimum"] - f["cash_end"]
    _hold(f["cash_need"] > 0, "the cash budget no longer needs funding before the credit arrives")

    h = p["shares"]["count"]
    f["sh0"], f["sh1"] = h * r["offer_first"], h * r["offer_final"]

    z = p["stage"]
    f["interest"] = z["loan"] * z["loan_rate"] / 100.0 * z["months"] / 12.0
    f["stage"] = z["construction"] + z["architects"] + z["permits"] + f["interest"]
    f["stage_exp"] = z["opening"] + z["training"]
    f["stage_cap"] = z["construction"] + z["architects"] + z["permits"]

    u = p["unit"]
    f["carrying"] = u["goodwill"] + u["content"] + u["studio"]
    f["loss"] = f["carrying"] - u["recoverable"]
    f["rest"] = f["loss"] - u["goodwill"]
    _hold(f["rest"] > 0, "goodwill absorbs the whole loss, and the card splits a remainder")
    f["rest_content"] = f["rest"] * u["content"] / float(u["content"] + u["studio"])
    f["rest_studio"] = f["rest"] - f["rest_content"]
    return f


def _mark(prompt, ans, tol=0.05):
    return (prompt, ans, tol)


def _cards(f, S):
    r, p = f["r"], f["p"]
    c = S.cite
    pl, se, le, ov, bu, su, jo, ga, fi, wa, re_, fl, to, cr, st, co, un = (p[k] for k in (
        "episode", "seasons", "learning", "overhead", "builds", "support", "joint", "game", "film", "wait", "rebuild",
        "flex", "tour", "credit", "stage", "content", "unit"))
    cash, invp = p["cash"], p["invest"]
    hit, solid, flop = wa["outcomes"]
    sp, ss = su["power_to"], su["security_to"]
    return [
     ("Cost", "cost", "What does an episode cost?",
      "Filming is one part of it. The harder part is deciding which shared costs belong to which episode.", [
       ("ep", "S02, sheet A, compilation p. 27",
        "A season is a product, and its marketing is not",
        f"Plum Jam Productions, the UK company behind the series, spent about {gbp(r['spend_2024'])} in 2024 and {gbp(r['spend_2025'])} in 2025, or {gbp(r['spend_total'])} in all. The accounts do not split this by episode, and the company has housed other productions. {c('cbm', 'yahoo')}",
        "Product cost sits in an asset until the episodes earn revenue. Period cost, including marketing and head office, is expensed when incurred. Direct versus indirect is about tracing to the episode, not about behaviour. Selling costs never enter the cost of what was made.",
        f"One episode needs {gbp(pl['direct'])} of cast and crew, {gbp(pl['overhead'])} of studio overhead and a {gbp(pl['trailer'])} trailer campaign. What does the episode cost?",
        f"{gbp(f['episode'])}: {gbp(pl['direct'])} direct plus {gbp(pl['overhead'])} of production overhead. The {gbp(pl['trailer'])} of marketing is expensed now.",
        _mark("Episode cost, in millions of pounds", f["episode"])),
       ("hl", "S03, sheet B, compilation p. 79",
        "Sets built once make a season mostly fixed",
        f"The sets at Leavesden are expected to serve all {num(r['seasons'])} seasons. Deadline&#8217;s rough estimate for season 1 is about {gbp(r['episode_estimate'])} an episode. {c('yahoo')}",
        "High-low: Y = a + bX, where X is the number of episodes. Use the highest and lowest activity, not the highest and lowest cost. Then b = (Y high minus Y low) divided by (X high minus X low), and a = Y high minus b times X high. Regression output reads the same way: intercept = a, slope = b.",
        f"An {se['low'][0]}-episode season costs {gbp(se['low'][1])} and a {se['high'][0]}-episode season costs {gbp(se['high'][1])}. Find the fixed cost and the cost of one more episode.",
        f"One more episode costs ({se['high'][1]} &#8722; {se['low'][1]}) &#247; ({se['high'][0]} &#8722; {se['low'][0]}) = {gbp(f['per_ep'])}. The fixed part is {se['high'][1]} &#8722; {se['high'][0]} &#215; {num(f['per_ep'])} = {gbp(f['fixed'])}. Per episode, that is {gbp(se['low'][1] / se['low'][0])} at {se['low'][0]} episodes and {gbp(se['high'][1] / se['high'][0])} at {se['high'][0]}.",
        _mark("Fixed cost per season, in millions of pounds", f["fixed"])),
       ("lc", "S04, sheet C, compilation p. 109",
        "Later sets go up faster than the first",
        f"One season is planned for each of the {num(r['seasons'])} books, on the same lot. {c('yahoo')}",
        "Cumulative average-time learning: each time cumulative output doubles, the average time per unit falls to L of what it was. b = ln L divided by ln 2. Hours for a later batch = total(n) minus total(m), never a count times one average.",
        f"The first large set takes {num(le['first'])} crew-days and the curve is {le['rate']}%. How long do sets {le['from'] + 1} to {le['to']} take?",
        f"b = ln {fixed(le['rate'] / 100.0, 2)} divided by ln 2 = {fixed(f['lc_b'], 4)}. The first {le['from']} sets average {num(f['avg_a'])} days, {num(f['tot_a'])} in total. All {le['to']} average {num(f['avg_b'])}, or {num(f['tot_b'])} in total. Sets {le['from'] + 1} to {le['to']} take {num(f['tot_b'])} &#8722; {num(f['tot_a'])} = {num(f['sets'])} crew-days. Using {le['to'] - le['from']} &#215; {num(f['avg_b'])} gives {num(f['sets_wrong'])}, which is wrong because it prices the later sets at the average of all {le['to']}.",
        _mark("Crew-days for the later sets", f["sets"], 0.5)),
       ("oh", "S08, sheet F, compilation p. 207",
        "Studio overhead follows the stage-days",
        f"Warner Bros. completed its purchase of the Leavesden studios in 2010 and announced plans to invest more than {gbp(r['studio_pledge'])} there. {c('leav')}",
        "Set a predetermined overhead rate before the year starts: budgeted overhead divided by budgeted stage-days. Charge each production for the days it uses, then settle the difference at year-end. Write a small difference to cost of goods sold, or prorate it.",
        f"Budget: {gbp(ov['budget'])} over {num(ov['days'])} stage-days. Season 1 uses {num(ov['season_days'])}. Actual overhead is {gbp(ov['actual'])}, on the budgeted days. What is season 1 charged, and what is left over?",
        f"The rate is &#163;{num(f['day_rate'])} a day, so season 1 is charged {gbp(f['charged'])}. The studio applied {gbp(ov['budget'])} against {gbp(ov['actual'])} spent, so {gbp(f['under'])} is under-applied.",
        _mark("Season 1 overhead charged, in millions of pounds", f["charged"])),
       ("abc", "S14, sheet H, compilation p. 360",
        "A set build is a batch cost",
        f"The standing sets are built once and reused across seasons, which is why later episodes are expected to cost less. {c('yahoo')}",
        "Activity-based costing uses the cost hierarchy: unit level follows shooting days, batch level follows each set build, product level follows the season, and facility level is usually left unallocated. Charging every pool per day hides what caused the cost.",
        f"Set construction costs {gbp(bu['cost'])} for {bu['builds']} builds. Season 1 needs {bu['season']}. What is its share?",
        f"{gbp(f['build_rate'])} a build &#215; {bu['season']} = {gbp(f['build_share'])}. Spreading the pool by shooting day would overcharge a later season that reuses old sets.",
        _mark("Season 1 set-build share, in millions of pounds", f["build_share"])),
       ("sd", "S15 to S16, sheet J, compilation p. 402",
        "The power plant and the security desk serve each other",
        f"Leavesden hosts film production and a studio tour. The tour business alone made a pre-tax profit of {gbp(r['tour_profit_2024'])} in 2024. {c('t24', 'leav')}",
        "Direct method ignores services between support departments. Step-down handles one direction. Reciprocal solves both at once with simultaneous equations, then passes the totals on.",
        f"Power costs {gbp(su['power'])}: {sp['security']}% goes to Security, {sp['stages']}% to the stages, {sp['tour']}% to the tour. Security costs {gbp(su['security'])}: {ss['power']}% goes to Power, {ss['stages']}% to the stages, {ss['tour']}% to the tour. Split the {gbp(f['pool'])}.",
        f"P = {su['power']} + {ss['power'] / 100.0:.2f}S and S = {su['security']} + {sp['security'] / 100.0:.2f}P give P = {gbp(f['P'])} and S = {gbp(f['S'])}. The stages pay {gbp(f['sup_stages'])} and the tour {gbp(f['sup_tour'])}. Ignoring the mutual service gives {gbp(f['dir_stages'])} and {gbp(f['dir_tour'])}.",
        _mark("Stages share after reciprocal allocation, in millions of pounds", f["sup_stages"])),
       ("jt", "S17, sheet K, compilation p. 441",
        "One set, two products",
        f"The tour is built around the making of the films, so one set can serve production and later draw visitors. In 2018 the tour made {gbp(r['tour_rev_2018'])} of revenue and {gbp(r['tour_profit_2018'])} of profit, a margin of {fixed(f['tour_margin_2018'], 1)}%. {c('t24', 't18')}",
        "A joint cost is spent before the products separate. Split it by sales value at split-off, physical measure, net realizable value or constant gross margin. The decision to process further uses only incremental revenue and incremental cost. The joint cost is already spent either way.",
        f"A set costs {gbp(jo['cost'])}. It is worth {gbp(jo['series'])} to the series and {gbp(jo['tour'])} as an exhibit. Spending {gbp(jo['refurbish'])} more would lift the exhibit to {gbp(jo['tour_after'])}. Split the {gbp(jo['cost'])}, then decide.",
        f"Split by value: {gbp(f['jt_series'])} to the series, {gbp(f['jt_tour'])} to the tour. Refurbishing adds {jo['tour_after']} &#8722; {jo['tour']} &#8722; {jo['refurbish']} = {gbp(f['refurb'])}, so do it. The {gbp(jo['cost'])} is already spent either way.",
        _mark("Series share of the joint cost, in millions of pounds", f["jt_series"])),
      ]),
     ("Decide", "decide", "Should they go ahead?", "Each decision turns on what changes from here.", [
       ("cvp", "S05, sheet D, compilation p. 140",
        "A game is nearly all fixed cost",
        f"Hogwarts Legacy passed $1bn in retail sales and {r['game_units']} million units by May 2023, about ${fixed(f['price'], 2)} each. It passed {r['game_units_later']} million units by December 2025. {c('vgc', 'gem')}",
        "Contribution margin is the price less the costs that rise with each sale. Break-even is fixed cost divided by contribution margin. Degree of operating leverage is contribution margin divided by operating income. Margin of safety is sales minus break-even sales.",
        f"Suppose platforms, shops and royalties take {ga['variable']}% of each sale, and development and marketing cost {usd(ga['fixed'])}. Find the break-even point, and the effect of a {ga['fall']}% fall from {r['game_units']} million units.",
        f"Margin is {fixed(f['price'], 2)} &#215; {(100 - ga['variable']) / 100.0:.2f} = ${fixed(f['cm'], 2)} a unit, so break-even is {fixed(f['be'], 2)} million units. At {r['game_units']} million, contribution is {usd(f['game_cm'], 0)}, profit is {usd(f['game_profit'], 0)}, degree of operating leverage is {fixed(f['game_dol'], 2)}, and margin of safety is {fixed(f['game_mos'], 1)}%. A {ga['fall']}% fall in units cuts profit by about {fixed(f['game_fall'], 1)}%.",
        _mark("Break-even, in millions of units", f["be"], 0.02)),
       ("rc", "S06, sheet E, compilation p. 160",
        "Money already spent gets no vote",
        f"The Secrets of Dumbledore cost about {usd(r['dumbledore_budget'])} and took in {usd(r['dumbledore_gross'])} worldwide, about {fixed(f['dumbledore_x'], 2)} times its budget. Half-Blood Prince took in {usd(r['prince_gross'])} worldwide across all releases, on an estimated {usd(r['prince_budget'])}, about {fixed(f['prince_x'], 2)} times. Box Office Mojo reports ${num(r['prince_gross_usd'])} for all releases. The original 2009 theatrical run closed at ${fixed(r['prince_gross_2009'], 1)}m (${num(r['prince_gross_2009_usd'])}). An older Box Office Mojo all-time chart, archived on 1 April 2019, listed the film at {usd(r['prince_gross_2019'])}, which is the figure the 8 December study checks used, about {fixed(f['prince_x_2019'], 2)} times the budget. Wikipedia&#8217;s infobox now prints {usd(r['prince_gross'])}. This page uses the current all-releases total. {c('fb', 'fbm', 'hbp', 'hbpm', 'hbp09', 'hbp19')}",
        "Relevant costs are future costs that differ between the options. Money already spent is sunk. A studio keeps only part of the box-office gross, and marketing comes on top of the budget.",
        f"A fourth film has used {usd(fi['sunk'])} already. It needs {usd(fi['make'])} to make and {usd(fi['market'])} to market, should gross {usd(fi['gross'])}, and the studio keeps {fi['share']}%. Make it?",
        f"No. The studio&#8217;s share is {usd(f['film_share'])} against {usd(f['film_cost'])} still to spend, a {usd(f['film_loss'])} loss. The {usd(fi['sunk'])} is gone either way. It would need a {usd(f['film_be'])} gross to break even.",
        _mark("Studio share of the expected gross, in millions of dollars", f["film_share"])),
       ("ev", "S12, sheet I, compilation p. 318",
        "What is it worth to wait for the ratings?",
        f"HBO plans {num(r['seasons'])} seasons, one for each book. {c('yahoo')}",
        "Expected value weights each outcome by its probability. The expected value of perfect information is the most you should pay, or wait, to learn the outcome first.",
        f"Season 2 costs {gbp(wa['cost'])}. It creates {gbp(hit[2])} if it is {hit[0]} ({hit[1]}%), {gbp(solid[2])} if {solid[0]} ({solid[1]}%) and {gbp(flop[2])} if it is {flop[0]} ({flop[1]}%). What is perfect information worth?",
        f"Going ahead now is worth {num(f['ev'])} &#8722; {wa['cost']} = {gbp(f['ev_now'])}. Knowing first, you skip the flop and expect {gbp(f['ev_info'])}. Waiting is worth at most {gbp(f['evpi'])}, so a delay that costs more than that is a bad trade.",
        _mark("Value of perfect information, in millions of pounds", f["evpi"])),
       ("npv", "S21, sheet P, compilation p. 603",
        "Would the studio rebuild pay back?",
        f"Warner Bros. announced more than {gbp(r['studio_pledge'])} of investment in Leavesden. The tour business reported pre-tax profit of {gbp(r['tour_profit_2023'])} for 2023 and {gbp(r['tour_profit_2024'])} for 2024, growth of {fixed(f['tour_growth'], 1)}%. {c('leav', 't23', 't24')}",
        "Payback ignores when the cash arrives and everything after it. Net present value discounts every cash flow. The annuity factor is [1 minus (1+r) to the power of minus n] divided by r. Accept a project when net present value is at least zero.",
        f"Treat the rebuild as {gbp(re_['cost'])} today, earning {gbp(re_['yearly'])} a year for {re_['years']} years, at {re_['rate']}%. Find the net present value and the payback.",
        f"The annuity factor is {fixed(f['af'], 4)}, so the cash is worth {gbp(f['pv'], 1)} and the net present value is {gbp(f['npv'], 1)}. Payback takes {fixed(f['payback'], 2)} years.",
        _mark("Net present value, in millions of pounds", f["npv"], 0.05)),
      ]),
     ("Track", "track", "Are they on plan?", "Compare the spending with a budget for the work that was really done.", [
       ("fb", "S19 to S20, sheets M to O, compilation p. 520",
        "An overrun, or just more episodes?",
        f"The latest accounts stop partway through filming, so nobody outside can compare the season with a budget yet. {c('cbm')}",
        "Flex the budget to the actual activity first. Static versus flexible is the activity effect. Flexible versus actual is spending, which price, efficiency, mix and yield variances then split further.",
        f"The budget was {gbp(f['fixed'])} plus {gbp(f['per_ep'])} an episode, for {fl['planned']} episodes. The season ran {fl['ran']} and cost {gbp(fl['actual'])}. Explain the {gbp(f['gap'])}.",
        f"The original budget was {gbp(f['static'])}. For {fl['ran']} episodes it would be {gbp(f['flexed'])}. So {gbp(f['volume'])} is the extra episode, which was a decision, and {gbp(f['spend_var'])} is the real overrun.",
        _mark("Spending variance, in millions of pounds", f["spend_var"])),
       ("cash", "S18, sheet L, compilation p. 487",
        "Spending runs a year ahead of the cash coming back",
        f"Plum Jam&#8217;s spending went from {gbp(r['spend_2024'])} in 2024 to {gbp(r['spend_2025'])} in 2025, about {fixed(f['spend_ramp'], 1)} times in a year. The UK Audio-Visual Expenditure Credit pays {r['credit_rate']}% of qualifying spend. It is taxable, so worth about {num(r['credit_net'], 1)}% at a {cr['tax']}% tax rate, and it is claimed after the spend. {c('cbm', 'gov', 'bfi')}",
        "Cash budget: beginning cash + receipts minus payments minus the minimum balance = surplus or deficit, then borrow or repay. Timing matters as much as the amounts. Depreciation is not cash.",
        f"Illustrative: beginning cash {gbp(cash['begin'])}, other receipts {gbp(cash['other_receipts'])}, qualifying spend {gbp(cash['qualifying'])}, other payments {gbp(cash['other_payments'])}, minimum balance {gbp(cash['minimum'])}. The credit arrives after the claim. What is the credit, net of tax, and how much cash must be found to hold the minimum?",
        f"The credit is {gbp(f['cash_credit'])}, taxable, so {gbp(f['cash_credit_net'], 1)} net. Ending cash before the credit is {gbp(cash['begin'])} + {gbp(cash['other_receipts'])} minus {gbp(cash['qualifying'])} minus {gbp(cash['other_payments'])} = {gbp(f['cash_end'])}. Holding the {gbp(cash['minimum'])} minimum needs {gbp(f['cash_need'])} from borrowing or the parent. The credit is a later receipt.",
        _mark("Cash still to be found, in millions of pounds", f["cash_need"])),
       ("roi", "S22, sheet Q, compilation p. 629",
        "A good project that lowers the score",
        f"The tour business made {gbp(r['tour_profit_2024'])} before tax on turnover of {gbp(r['tour_turnover_2024'])} in 2024, a margin of {fixed(f['tour_margin'], 0)}%. {c('t24')}",
        "Return on investment is income divided by investment, a percentage, so a manager judged on it may turn down work that adds value. Residual income is income minus the required return times investment.",
        f"Say the tour uses {gbp(to['assets'])} of assets and must earn {to['required']}%. A {gbp(to['expansion'])} expansion would earn {gbp(to['earns'])} a year. What happens to each measure?",
        f"Return on investment falls from {fixed(f['roi0'], 2)}% to {fixed(f['roi1'], 2)}%. Residual income rises from {gbp(f['ri0'])} to {gbp(f['ri1'])}. Judged on the first, a manager says no. Judged on the second, yes.",
        _mark("Residual income after the expansion, in millions of pounds", f["ri1"])),
       ("esg", "S23, sheet R, compilation p. 651",
        "The takeover came with stakeholder conditions attached",
        f"Paramount closed its acquisition of Warner Bros. Discovery on 6 October {r['esg_close_year']}, after a settlement with {r['esg_ags']} state attorneys general. The consent decree requires {usd(r['esg_spend'], 0)} of additional US production spending over {r['esg_years']} years, at least {r['esg_films_early']} theatrical films a year in the first two years and {r['esg_films_late']} a year in the following three, and an independent editorial board over CBS News and CNN. {c('hill', 'forbes')}",
        "ESG and stakeholder measures sit beside financial ones. Name the observation, the measure, what it can show, and who verifies it. A social commitment and a governance safeguard are both non-financial measures.",
        "Short answer: name one social and one governance element in those terms, and one measure you would track for each.",
        f"Social: US production jobs and spending, tracked as the {usd(r['esg_spend'], 0)} commitment against plan each year, and the theatrical minima of {r['esg_films_early']} then {r['esg_films_late']} films. Governance: the independent editorial board, tracked through independence disclosures and reports. Both sit beside profit.",
        None),
      ]),
     ("Credit", "credit", "What is the UK film credit worth?",
      f"The headline rate is {r['credit_rate']}%. A producer keeps much less than that.", [
       ("cr", "S18 and the UK credit rules",
        f"{r['credit_rate']}% is not {r['credit_rate']}%",
        f"High-end television made in the UK can claim an Audio-Visual Expenditure Credit of {r['credit_rate']}%. The credit is itself taxed, so it is worth {num(r['credit_net'], 1)}% of qualifying cost. Qualifying cost is the lower of UK core cost and {r['credit_cap']}% of total core cost. Visual effects have their own rate and are outside that cap. {c('gov', 'bfi')}",
        "Apply the limits in order: find the qualifying cost, then the credit, then the tax on it. The headline rate is not the cash the producer keeps.",
        f"A season has {gbp(cr['core'])} of core costs, all spent in the UK and none on visual effects. What does the producer keep, at a {cr['tax']}% tax rate?",
        f"Only {gbp(f['qualifying'])} qualifies. The credit is {gbp(f['credit'])}, the tax on it is {gbp(f['credit_tax'])}, and {gbp(f['kept'])} is left. That is {num(100.0 * f['kept'] / cr['core'], 1)}% of the spending. The credit is claimed after the money is spent, so the cash budget still has to fund the full {gbp(cr['core'])} first.",
        _mark("Credit kept after tax, in millions of pounds", f["kept"])),
       ("gr", "AFM 291, guidance K1 to K2, IAS 20",
        "Where the credit goes in the accounts",
        f"The credit is first used to pay the company&#8217;s corporation tax. {c('gov')}",
        "Recognize a grant only with reasonable assurance that the conditions will be met and it will be received. Present it matched to the costs it helps to pay for, never in equity. An above-the-line credit like this one is generally treated as a government grant under IAS 20.",
        f"Using the same {gbp(cr['core'])} season, capitalized and written off over {cr['years']} years, how is the {gbp(f['credit'])} credit shown?",
        f"Either the asset is carried at {gbp(f['net_asset'])}, or {gbp(f['release'])} a year is released to income beside the write-off. It is not credited straight to equity, and it is not all income on day one.",
        _mark("Asset carrying amount net of the grant, in millions of pounds", f["net_asset"])),
      ]),
     ("Report", "report", "What do the accounts show?",
      "The same spending, seen by an investor or a lender. The answers use IFRS. Warner Bros. Discovery itself reports under US rules.", [
       ("sh", "AFM 291, guidance H1 to H4",
        "From a share price to control",
        f"Paramount offered ${r['offer_first']} a share in cash for Warner Bros. Discovery, then raised it to ${r['offer_final']}. {c('cnbc')}",
        "Shares are a financial asset. Significant influence, often 20% or more or a board seat, means the equity method. Other shares are at fair value through profit or loss, or through OCI if elected on day one and not held for trading. Above 50% is control and consolidation.",
        f"An investor buys {p['shares']['count']} million shares at ${r['offer_first']} to trade, and they end the year at ${r['offer_final']}. What is recorded? What if it held a quarter of the company with two board seats, or a majority?",
        f"The holding moves from {usd(f['sh0'])} to {usd(f['sh1'])}, with a {usd(f['sh1'] - f['sh0'])} gain in net income. At a quarter with board seats, use the equity method. With a majority, consolidate.",
        _mark("Fair-value gain, in millions of dollars", f["sh1"] - f["sh0"])),
       ("ppe", "AFM 291, guidance I2 to I4, IAS 16",
        "What goes into the cost of a sound stage?",
        f"Warner Bros. announced more than {gbp(r['studio_pledge'])} of investment at Leavesden. {c('leav')}",
        "Capitalize only costs needed to get the asset to its location and condition for use. Capitalize borrowing costs on a qualifying asset that takes substantial time to build. Parts with different lives are separate components.",
        f"Construction {gbp(st['construction'])}, architects {gbp(st['architects'])}, permits {gbp(st['permits'])}, opening event {gbp(st['opening'])}, training {gbp(st['training'])}. A {gbp(st['loan'])} loan at {st['loan_rate']}% runs for the {st['months']}-month build. What is the cost?",
        f"{gbp(st['construction'])} + {gbp(st['architects'])} + {gbp(st['permits'])} + {gbp(f['interest'])} of interest = {gbp(f['stage'])}. The opening event and the training, {gbp(f['stage_exp'])}, are expensed.",
        _mark("Capitalized cost of the stage, in millions of pounds", f["stage"])),
       ("ias40", "AFM 291, guidance J1 to J4, IAS 40",
        "Is a rented stage an investment property?",
        f"Leavesden is a working studio that hosts productions and runs the studio tour, owned by Warner Bros. since 2010. {c('leav', 't24')}",
        "Property held to earn rent is investment property, unless the owner also provides significant services such as crews, power and security. Then it is owner-occupied property, plant and equipment. Under the fair value model, investment-property changes go to net income. A revaluation increase on property, plant and equipment goes to OCI unless it reverses an earlier loss on that asset.",
        f"Classify: (a) stages rented to an outside production with crew, power and security; (b) a car park leased long-term to a third party, no services; (c) a property, plant and equipment building revalued up {gbp(invp['reval'])}, no earlier loss.",
        f"(a) Property, plant and equipment, because the services are significant. (b) Investment property; under the fair value model, changes go to net income. (c) The {gbp(invp['reval'])} goes to OCI, the revaluation surplus.",
        None),
       ("ia", "AFM 291, guidance L1 to L5, IAS 38",
        "The series is an intangible asset",
        f"Warner Bros. Discovery amortized {usd(f['amort'])} of content in 2023: {usd(r['amort_individual'])} for titles that earn on their own and {usd(r['amort_group'])} for titles that earn as a group. {c('k23')}",
        "An intangible is identifiable, controlled, and without physical substance. Bought rights are recorded at cost. Research is expensed. Development is capitalized once the project is feasible, funded and likely to pay off. Brands built in-house are never capitalized.",
        f"Classify: {gbp(co['explore'])} exploring whether to adapt the books, {gbp(co['scripts'])} of scripts after the go-ahead, {gbp(co['rights'])} for the rights, {gbp(co['brand'])} building the brand.",
        f"Expense the {gbp(co['explore'])} and the {gbp(co['brand'])}. Capitalize the {gbp(co['scripts'])} and the {gbp(co['rights'])}.",
        None),
       ("imp", "AFM 291, guidance M1 to M6, IAS 36",
        "When content is written down",
        f"Warner Bros. Discovery recorded {usd(r['impairment_2022'])} of content impairments in 2022. Of that, {usd(r['impairment_strategy'])} came from rethinking its content after the merger. {c('k22')}",
        "The recoverable amount is the higher of fair value less costs of disposal and value in use. Test at the cash-generating unit when an asset has no cash flows of its own. A loss comes off goodwill first, then the other assets in proportion. Goodwill write-downs are never reversed.",
        f"A franchise carries goodwill of {gbp(un['goodwill'])}, content of {gbp(un['content'])} and studio assets of {gbp(un['studio'])}. It can recover {gbp(un['recoverable'])}. Split the loss.",
        f"The loss is {gbp(f['loss'])}. Goodwill takes {gbp(un['goodwill'])}. The other {gbp(f['rest'])} splits into {gbp(f['rest_content'])} for content and {gbp(f['rest_studio'])} for the studio. A goodwill write-down is never reversed.",
        _mark("Impairment loss, in millions of pounds", f["loss"])),
      ]),
    ]


def _figure(f, S):
    r = f["r"]
    rows = [("Half-Blood Prince, the costliest film", r["prince_budget"], 0),
            ("The Secrets of Dumbledore", r["dumbledore_budget"], 0),
            ("HBO season 1, to the end of 2025", r["spend_usd"], 1),
            ("Game of Thrones, final season", f["thrones"], 0)]
    top = float(max(x[1] for x in rows))
    out, says = [], []
    for i, (name, v, hot) in enumerate(rows):
        y, w = i * 48, 340 * v / top
        out.append('<text class="l" x="0" y="%d">%s</text><rect class="%s" x="0" y="%d" width="%.1f" height="16"/>'
                   '<text class="t" x="%.1f" y="%d">%s</text>' % (y + 13, esc(name), "hot" if hot else "bar", y + 20, w, w + 8, y + 33, usd(v)))
        says.append("%s %s" % (name, usd(v)))
    return ('<figure class="cp-fig"><svg viewBox="0 0 420 %d" role="img" aria-label="Reported production cost in US dollars: %s">%s</svg>'
            '<figcaption>Reported production cost in US dollars. Season 1 is spending to date only, converted by the source. '
            'The Game of Thrones figure is the widely reported %s an episode, for %d episodes. %s</figcaption></figure>\n'
            % (len(rows) * 48 - 8, esc(", ".join(says)), "".join(out), usd(r["thrones_episode"]), r["thrones_episodes"],
               S.cite("cbm", "yahoo", "hbp", "fb")))


def _tiles(f, S):
    r = f["r"]
    tiles = [
        (gbp(r["tour_profit_2024"]),
         "Studio tour pre-tax profit, 2024, up %s%% on 2023. The same lot where the series films. %s"
         % (fixed(f["tour_growth"], 1), S.cite("t24", "t23"))),
        ("$%sbn" % num(f["game_bn"]),
         "Hogwarts Legacy retail sales by May 2023, %s million units, about $%s each. %s"
         % (r["game_units"], fixed(f["price"], 2), S.cite("vgc"))),
        ("$%s" % num(r["offer_final"]),
         "Per Warner Bros. Discovery share, cash, the raised Paramount offer. %s" % S.cite("cnbc")),
        ("$%sbn" % fixed(f["amort_bn"], 1),
         "Content amortized by Warner Bros. Discovery in 2023: the cost of shows and films expensed as they earn. %s"
         % S.cite("k23")),
    ]
    body = "".join('<div class="pl-key"><p class="cp-big">%s</p><p>%s</p></div>' % (a, b) for a, b in tiles)
    return '<div class="pl-keys" aria-label="Key figures">%s</div>\n' % body


def _how(n):
    return (
        '<ol class="pl-how">'
        '<li><b>Read the reported figure</b>Each card starts with a sourced number.</li>'
        '<li><b>Name the course method</b>The session, the v4 sheet block, and the compilation page or IFRS heading.</li>'
        '<li><b>Try it, then check</b>Practice numbers are made up. Enter the key figure, then open the worked answer.</li>'
        '<li><b>Tick the card done</b>The ticks stay in this browser. %d cards in all.</li>'
        '</ol>\n<p class="pl-prog" id="pl-prog">0 of %d done</p>\n' % (n, n)
    )


def count(f=None):
    f = f or facts()
    return sum(len(g[4]) for g in _cards(f, cp.Sources(f["d"]["sources"], WHO)))


def region(d=None):
    """The generated region of the page, exactly as check 63 expects it."""
    f = facts(d)
    r = f["r"]
    S = cp.Sources(f["d"]["sources"], WHO)
    groups = _cards(f, S)
    n = sum(len(g[4]) for g in groups)
    fig = _figure(f, S) + _tiles(f, S) + _how(n)
    secs = []
    for i, (rail, hid, title, lede, cards) in enumerate(groups, 1):
        body = '<p class="cm-lede">%s</p>\n<div class="cp-cards">\n' % lede
        for key, where, t, rep, idea, ask, ans, mark in cards:
            extra = ""
            if mark:
                prompt, target, tol = mark
                extra = ('<div class="pl-mark"><label>%s <input type="text" inputmode="decimal" data-ans="%s" data-tol="%s" '
                         'aria-label="%s"></label><button type="button">Check</button>'
                         '<span class="pl-mark-out" aria-live="polite"></span></div>\n'
                         % (esc(prompt), ("%.10g" % target), ("%.10g" % tol), esc(prompt)))
            body += ('<article class="cp-card" data-k="%s"><p class="pl-where">%s</p><h3>%s</h3>\n'
                     '<p><b>Reported.</b> %s</p>\n<p><b>The idea.</b> %s</p>\n'
                     '<div class="cp-try"><p><b>Try it.</b> %s</p>%s'
                     '<details><summary>Show the answer</summary><p>%s</p></details></div>'
                     '<label class="pl-done"><input type="checkbox"> Done</label></article>\n'
                     % (esc(key), where, t, rep, idea, ask, extra, ans))
        secs.append(cp.section(i, rail, hid, title, body + "</div>"))
    secs.append(cp.section(len(groups) + 1, "Sources", "sources", "Sources",
                           "<p>Opened and checked against the cards on 21 December 2026. HBO has not published a budget for the series. "
                           "Half-Blood Prince worldwide gross is the Box Office Mojo all-releases total of $941,072,854, printed here as $941.1m.</p>\n"
                           + S.listing()))
    html = cp.region(
        ["Costs, decisions and reporting", "%d worked cards" % n], TITLE,
        f"HBO&#8217;s Harry Potter series had spent {gbp(r['spend_total'])}, about {usd(r['spend_usd'])}, by the end of 2025, with filming still running. "
        f"These {n} cards use reported figures like that one to work through costing, decisions, a tax credit and the accounts.",
        "<b>What is real, and who did what.</b> Figures under &#8220;Reported&#8221; come from the numbered sources. The numbers under "
        "&#8220;Try it&#8221; are made up and describe no company. The research and the questions are Alex&#8217;s. An AI agent helped write the "
        "practice cases, the code that computes every answer, and this page. It is unofficial and not affiliated with HBO or Warner Bros.",
        fig, secs)
    # keep the shared shell, then add this page's tiles, method notes and marking
    return html.replace(cp.START, cp.START + "\n" + STYLE, 1).replace(cp.END, SCRIPT + cp.END, 1)


def stale():
    return cp.stale(PAGE, region(), "build/potter_ledger.py")


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if cp.write(PAGE, TITLE, region()) else "already current"))
