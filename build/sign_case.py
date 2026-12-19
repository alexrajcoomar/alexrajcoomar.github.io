# -*- coding: utf-8 -*-
"""Write would-you-sign.html, the Tax lens case, from content/sign-case.json.

A fictional client's slip envelope and the rows keyed into the return. The
two totals agree, and the reader marks the file (sign, withhold or request)
before any test or consequence is shown. Only the outcome of the mark the
reader chose is ever put on the page.

No figure is typed here. Every total, every test, every line effect is
computed from the rows in content/sign-case.json, and the module refuses to
write a page whose arithmetic does not hold the shape the case depends on:
the totals tie, the sorted amounts tie, and the slips do not, by two
differences of the same size on two different lines.

The page is generated between <!--__case--> and <!--/__case-->. The build
writes its own blocks (the head metadata, the bar, the pill) around that
region, so this module rewrites only the region when the page exists, and
the two can run in either order. Check 47 in build/build_site.py renders
the region again and refuses the build when the page differs from it.

Every form, box and line the page names is cited on the page to the CRA
page that says so (content/sign-case.json, sources). The structure is
adapted from Grok's study "The file" (branch grok/explore-investigation,
file 01), first built in PR 36 (claude/tax-door-on-main) and rebuilt here
on main.

Run:  python3 build/sign_case.py
"""
import html as H
import json, os, re
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "would-you-sign.html"
OUT = os.path.join(ROOT, PAGE)
DATA = os.path.join(ROOT, "content", "sign-case.json")
RESUME = os.path.join(ROOT, "content", "resume.json")
STORE = "sign-case.mark"
START, END = "<!--__case-->", "<!--/__case-->"
# the résumé sentence the tie line quotes; if the résumé stops saying it,
# the page must stop claiming it
RESUME_SAYS = "Reconciled each return to its source slips before it went out for signature"


def esc(s):
    return H.escape(str(s), quote=True)


def money(cents, signed=False):
    sign = ""
    if cents < 0:
        sign = "−"
    elif signed and cents > 0:
        sign = "+"
    whole, part = divmod(abs(int(cents)), 100)
    return "%s$%s.%02d" % (sign, format(whole, ","), part)


def load():
    return json.load(open(DATA, encoding="utf-8"))


def employer():
    """The employer and the sentence the tie line rests on, from the résumé."""
    r = json.load(open(RESUME, encoding="utf-8"))
    for e in r.get("experience") or []:
        for line in e.get("lines") or []:
            if RESUME_SAYS in line:
                return re.sub(r"\s+(Inc|Ltd|LLP|Corp)\.?$", "", e.get("employer") or "").strip()
    raise SystemExit("sign_case: the résumé no longer says %r" % RESUME_SAYS)


def facts(d=None):
    d = d or load()
    env, key = d["envelope"], d["keyed"]
    slip = lambda r: (r["form"], r["issuer"])
    env_sum = sum(r["cents"] for r in env)
    key_sum = sum(r["cents"] for r in key)
    env_amts = sorted(r["cents"] for r in env)
    key_amts = sorted(r["cents"] for r in key)

    # the slip test: align on form and issuer, in the envelope's order
    order = list(OrderedDict.fromkeys([slip(r) for r in env] + [slip(r) for r in key]))
    env_by = Counter(); key_by = Counter(); env_n = Counter(); key_n = Counter(); line_of = {}
    for r in env:
        env_by[slip(r)] += r["cents"]; env_n[slip(r)] += 1; line_of[slip(r)] = r["line"]
    for r in key:
        key_by[slip(r)] += r["cents"]; key_n[slip(r)] += 1; line_of.setdefault(slip(r), r["line"])
    rows = [{"form": f, "issuer": i, "line": line_of[(f, i)],
             "env": env_by[(f, i)], "key": key_by[(f, i)],
             "env_n": env_n[(f, i)], "key_n": key_n[(f, i)],
             "diff": key_by[(f, i)] - env_by[(f, i)]} for f, i in order]
    open_rows = [r for r in rows if r["diff"]]

    # the return, line by line
    lines = []
    for ln in sorted(d["lines"]):
        e = sum(r["cents"] for r in env if r["line"] == ln)
        k = sum(r["cents"] for r in key if r["line"] == ln)
        meta = d["lines"][ln]
        lines.append({"line": ln, "name": meta["name"], "box": meta["box"], "src": meta["src"],
                      "env": e, "key": k, "diff": k - e})

    # every slip keyed or in the envelope falls on a line the case names, and
    # every line and the total cite a source the page lists
    srcs = {x["id"]: x for x in d.get("sources") or []}
    for r in env + key:
        if r["line"] not in d["lines"]:
            raise SystemExit("sign_case: a %s slip falls on line %s, which the case does not name" % (r["form"], r["line"]))
        if not d["lines"][r["line"]]["box"].startswith(r["form"] + " "):
            raise SystemExit("sign_case: a %s slip falls on line %s, which the case reads from %s"
                             % (r["form"], r["line"], d["lines"][r["line"]]["box"]))
    for want in [x["src"] for x in lines] + [d["total_line"]["src"], "cra-change"]:
        if want not in srcs:
            raise SystemExit("sign_case: the page cites %s, which content/sign-case.json does not list" % want)

    # the shape the case depends on; a data edit that breaks it is refused
    if env_sum != key_sum:
        raise SystemExit("sign_case: the two totals no longer tie")
    if env_amts != key_amts:
        raise SystemExit("sign_case: the sorted amounts no longer tie")
    if len(open_rows) != 2:
        raise SystemExit("sign_case: the slip test should leave exactly two slips open")
    over = next((r for r in open_rows if r["diff"] > 0), None)
    short = next((r for r in open_rows if r["diff"] < 0), None)
    if not over or not short or over["diff"] != -short["diff"]:
        raise SystemExit("sign_case: the two open slips should be the same size, one over and one short")
    if over["line"] == short["line"]:
        raise SystemExit("sign_case: the two open slips should fall on different lines")
    if over["key_n"] != 2 or over["env_n"] != 1 or short["key_n"] != 0:
        raise SystemExit("sign_case: expected one slip keyed twice and one never keyed")
    if sum(x["diff"] for x in lines) != 0:
        raise SystemExit("sign_case: the line differences do not cancel")

    by_line = {x["line"]: x for x in lines}
    return {"env": env, "key": key, "env_sum": env_sum, "key_sum": key_sum,
            "amts": env_amts, "rows": rows, "over": over, "short": short,
            "lines": lines, "over_line": by_line[over["line"]], "short_line": by_line[short["line"]],
            "gap": over["diff"], "employer": employer(), "year": int(d["year"]),
            "total": d["total_line"], "sources": d["sources"], "srcn": {x["id"]: i for i, x in enumerate(d["sources"], 1)},
            "practice": (d.get("from_practice") or "").strip()}


def _cite(f, sid):
    """A numbered reference to one of the page's sources."""
    n = f["srcn"][sid]
    return '<a class="cite" href="#src-%d" aria-label="source %d">[%d]</a>' % (n, n, n)


def _sources(f):
    items = "".join(
        f'<li id="src-{i}"><a href="{esc(x["url"])}">{esc(x["title"])}</a>, {esc(x["who"])}. '
        f'<span class="says">{esc(x["says"])}</span></li>'
        for i, x in enumerate(f["sources"], 1))
    return (f'<section class="sources" aria-labelledby="src-h"><h2 id="src-h">Sources</h2>'
            f'<p class="src-note">The forms, boxes and lines are those of the {f["year"]} return.</p>'
            f'<ol>{items}</ol></section>')


def _slipname(r):
    return "%s · %s" % (r["form"], r["issuer"])


def _papers(f):
    env_rows = "".join(
        '<tr><td data-h="Slip">%s</td><td data-h="Line">%s</td><td class="num" data-h="Amount">%s</td></tr>'
        % (esc(_slipname(r)), esc(r["line"]), money(r["cents"])) for r in f["env"])
    boxes = "; ".join(
        "%s to line %s %s" % (esc(x["box"]), esc(x["line"]), _cite(f, x["src"])) for x in f["lines"])
    key_rows = "".join(
        '<tr><td class="num" data-h="Row">%d</td><td data-h="Slip">%s</td><td class="num" data-h="Amount">%s</td></tr>'
        % (i, esc(_slipname(r)), money(r["cents"])) for i, r in enumerate(f["key"], 1))
    return f'''<details class="papers" id="papers">
  <summary>The papers: {len(f["env"])} slips, {len(f["key"])} keyed rows</summary>
  <div class="papers-two">
    <table class="t t-env"><caption>The envelope: slips the client brought</caption>
      <thead><tr><th scope="col">Slip</th><th scope="col">Line</th><th scope="col" class="num">Amount</th></tr></thead>
      <tbody>{env_rows}</tbody>
      <tfoot><tr><th scope="row" colspan="2">Total</th><td class="num" data-h="Total">{money(f["env_sum"])}</td></tr></tfoot>
    </table>
    <table class="t t-key"><caption>The return: rows keyed, in keying order</caption>
      <thead><tr><th scope="col" class="num">Row</th><th scope="col">Slip</th><th scope="col" class="num">Amount</th></tr></thead>
      <tbody>{key_rows}</tbody>
      <tfoot><tr><th scope="row" colspan="2">Total</th><td class="num" data-h="Total">{money(f["key_sum"])}</td></tr></tfoot>
    </table>
  </div>
  <p class="boxes">Where each slip goes on the {f["year"]} return: {boxes}.</p>
</details>'''


def _outcomes(f):
    o, s = f["over"], f["short"]
    ol, sl = f["over_line"], f["short_line"]
    total = money(f["env_sum"])
    return {
        "sign": (
            "You signed",
            f"The return goes out reporting {money(ol['key'])} on line {ol['line']}, where the slips support "
            f"{money(ol['env'])}, and {money(sl['key'])} on line {sl['line']}, where {esc(s['issuer'])}&#8217;s "
            f"{esc(s['form'])} reports {money(s['env'])}. Total income is {total} and right, but only because "
            f"the two errors are the same size. Once it is filed, the fix is a request to the CRA to change "
            f"the return after the notice of assessment: Change my return or ReFILE online, or Form T1-ADJ on "
            f"paper {_cite(f, 'cra-change')}."),
        "withhold": (
            "You withheld",
            f"A wrong return did not go out. But a hold with no question leaves the file where it was: "
            f"{esc(o['issuer'])}&#8217;s {esc(o['form'])} is still keyed twice, {esc(s['issuer'])}&#8217;s "
            f"{esc(s['form'])} is still not keyed, and the client is still waiting."),
        "request": (
            "You sent it back with a question",
            f"The papers back you. {esc(o['issuer'])}&#8217;s {esc(o['form'])} is keyed twice, and "
            f"{esc(s['issuer'])}&#8217;s {esc(s['form'])} is in the envelope but was never keyed. Delete the "
            f"second row and key the {esc(s['form'])}: line {ol['line']} falls to {money(ol['env'])}, line "
            f"{sl['line']} rises to {money(sl['env'])}, and the total stays at {total}."),
    }


def _tests(f):
    amts = ", ".join(money(a) for a in f["amts"])
    rows = []
    for r in f["rows"]:
        note = ""
        if r["key_n"] > r["env_n"]:
            note = " <span class=\"why\">keyed %s</span>" % ("twice" if r["key_n"] == 2 else "%d times" % r["key_n"])
        elif r["key_n"] == 0:
            note = ' <span class="why">not keyed</span>'
        cls = ' class="open"' if r["diff"] else ""
        rows.append(
            f'<tr{cls}><th scope="row" data-h="Slip">{esc(_slipname(r))}</th>'
            f'<td class="num" data-h="Envelope">{money(r["env"])}</td>'
            f'<td class="num" data-h="Keyed">{money(r["key"])}{note}</td>'
            f'<td class="num" data-h="Difference">{money(r["diff"], signed=True)}</td></tr>')
    lrows = []
    for x in f["lines"]:
        cls = ' class="open"' if x["diff"] else ""
        lrows.append(
            f'<tr{cls}><th scope="row" data-h="Line">{esc(x["line"])} {_cite(f, x["src"])} <span class="why">{esc(x["name"])}</span></th>'
            f'<td class="num" data-h="Slips support">{money(x["env"])}</td>'
            f'<td class="num" data-h="Return reports">{money(x["key"])}</td>'
            f'<td class="num" data-h="Difference">{money(x["diff"], signed=True)}</td></tr>')
    return f'''<ol class="tests">
      <li class="pass"><p><b>Sum</b> <span class="verdict">passes</span></p><p>Both sides total {money(f["env_sum"])}.</p></li>
      <li class="pass"><p><b>Amounts</b> <span class="verdict">passes</span></p><p>Sorted, both sides read {amts}.</p></li>
      <li class="fail"><p><b>Slips</b> <span class="verdict">fails</span></p><p>Matched by form and issuer, two slips are open by {money(f["gap"])} each, in opposite directions.</p>
        <table class="t t-slips"><caption>Slip test, aligned on form and issuer</caption>
          <thead><tr><th scope="col">Slip</th><th scope="col" class="num">Envelope</th><th scope="col" class="num">Keyed</th><th scope="col" class="num">Difference</th></tr></thead>
          <tbody>{"".join(rows)}</tbody>
        </table>
      </li>
    </ol>
    <table class="t t-lines"><caption>What the return reports, line by line</caption>
      <thead><tr><th scope="col">Line</th><th scope="col" class="num">Slips support</th><th scope="col" class="num">Return reports</th><th scope="col" class="num">Difference</th></tr></thead>
      <tbody>{"".join(lrows)}</tbody>
      <tfoot><tr><th scope="row">{esc(f["total"]["line"])} {_cite(f, f["total"]["src"])} <span class="why">{esc(f["total"]["name"])}</span></th><td class="num" data-h="Slips support">{money(f["env_sum"])}</td><td class="num" data-h="Return reports">{money(f["key_sum"])}</td><td class="num" data-h="Difference">{money(f["key_sum"] - f["env_sum"], signed=True)}</td></tr></tfoot>
    </table>'''


def region(d=None):
    """The generated region of the page, exactly as check 47 expects it."""
    f = facts(d)
    outs = _outcomes(f)
    tpl = "".join(
        f'\n<template id="out-{k}"><h2 class="out-h" id="outcome" tabindex="-1">{esc(h)}</h2><p class="out-p">{p}</p></template>'
        for k, (h, p) in outs.items())
    n_env, n_key = len(f["env"]), len(f["key"])
    return f'''{START}
<main id="main" class="case">
  <div class="first">
    <header class="lead">
      <p class="kicker">Tax case · {f["year"]} T1 return · a fictional slip file</p>
      <h1>Would you sign?</h1>
      <p class="tie">At {esc(f["employer"])}, Alex reconciled each T1 return to its source slips before it went out for signature. This file stages that check. The client, the issuers and every amount on this page are fictional.</p>{('<p class="practice">' + esc(f["practice"]) + '</p>') if f["practice"] else ""}
    </header>
    <section class="totals" aria-label="The two totals">
      <p><span class="tl">Slips in the envelope</span><strong>{money(f["env_sum"])}</strong><span class="tn">{n_env} slips</span></p>
      <p><span class="tl">Keyed into the return</span><strong>{money(f["key_sum"])}</strong><span class="tn">{n_key} rows</span></p>
      <p class="prep">The preparer tied the two totals and recommends a signature.</p>
    </section>
    <section class="marking" id="mark" aria-labelledby="mark-h">
      <h2 id="mark-h">Mark the file</h2>
      <p class="ask">No test runs until you choose.</p>
      <div class="marks" id="marks" role="group" aria-labelledby="mark-h" hidden>
        <button type="button" data-mark="sign"><b>Sign</b><span>The totals tie.</span></button>
        <button type="button" data-mark="withhold"><b>Withhold</b><span>Hold it for now.</span></button>
        <button type="button" data-mark="request"><b>Request</b><span>Send it back with a question.</span></button>
      </div>
      <p class="kept" id="kept" hidden></p>
      <p class="kept-do" id="kept-do" hidden><button type="button" id="clear">Clear my mark</button></p>
      <noscript><p class="ask">Marking needs a browser that runs scripts. The papers below are all there is to go on.</p></noscript>
    </section>
  </div>
  {_papers(f)}
  <section class="after" id="after" aria-live="polite"></section>
  {_sources(f)}
  <p class="src">Every amount on this page is computed by <code>build/sign_case.py</code> from the rows in <code>content/sign-case.json</code>. Your mark is kept in this browser only.</p>
</main>{tpl}
<template id="tests"><h2 class="tests-h">Three tests</h2>
    {_tests(f)}</template>
<script>
(function(){{
  var K="{STORE}", names={{sign:"Sign",withhold:"Withhold",request:"Request"}};
  var marks=document.getElementById("marks"), kept=document.getElementById("kept"),
      keptDo=document.getElementById("kept-do"), after=document.getElementById("after");
  function read(){{ try{{ var v=JSON.parse(localStorage.getItem(K)||"null"); return v&&names[v.m]?v:null; }}catch(e){{ return null; }} }}
  function when(t){{ try{{ return new Date(t).toLocaleString("en-CA",{{dateStyle:"long",timeStyle:"short"}}).replace(/\\.$/,""); }}catch(e){{ return ""; }} }}
  function show(v, fresh){{
    after.innerHTML="";
    if(!v){{ marks.hidden=false; kept.hidden=true; keptDo.hidden=true; document.documentElement.removeAttribute("data-mark"); return; }}
    document.documentElement.setAttribute("data-mark", v.m);
    marks.hidden=true; kept.hidden=false; keptDo.hidden=false;
    var w=when(v.t);
    kept.innerHTML=(fresh?"You marked this file ":"Welcome back. You marked this file ")+"<b>"+names[v.m]+"</b>"+(w?" on "+w:"")+".";
    after.appendChild(document.getElementById("out-"+v.m).content.cloneNode(true));
    after.appendChild(document.getElementById("tests").content.cloneNode(true));
    if(fresh){{ var h=document.getElementById("outcome"); if(h) h.focus(); }}
  }}
  marks.addEventListener("click",function(e){{
    var b=e.target.closest("button[data-mark]"); if(!b) return;
    var v={{m:b.getAttribute("data-mark"),t:Date.now()}};
    try{{ localStorage.setItem(K,JSON.stringify(v)); }}catch(err){{}}
    show(v,true);
  }});
  document.getElementById("clear").addEventListener("click",function(){{
    try{{ localStorage.removeItem(K); }}catch(err){{}}
    show(null,false);
    var first=marks.querySelector("button"); if(first) first.focus();
  }});
  show(read(),false);
}})();
</script>
{END}'''


CSS = r"""
@font-face{font-family:"InterVar";font-style:normal;font-weight:100 900;font-display:swap;src:url("InterVariable-sub.woff2") format("woff2")}
:root{
  color-scheme:light;
  --paper:#faf9f6;--panel:#f2f0e9;--panel-2:#ebe8df;
  --ink:#16150f;--ink-2:#55524a;--ink-3:#66635a;
  --rule:#ddd9cf;--rule-strong:#bfb9aa;--edge:#8a847c;
  --accent:#14509b;--tuned:#b3362a;--pass:#1f6b3a;
  --meta-size:.72rem;--meta-track:.08em;--meta-weight:560;
}
@media (prefers-color-scheme:dark){
  :root:where(:not([data-theme="light"])){
    color-scheme:dark;
    --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
    --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
    --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
    --accent:#8fb6ee;--tuned:#e66767;--pass:#5fb37f;
  }
}
:root[data-theme="dark"]{
  color-scheme:dark;
  --paper:#0d0e11;--panel:#15161a;--panel-2:#1c1d22;
  --ink:#f3f3f0;--ink-2:#b9bbc1;--ink-3:#8f929a;
  --rule:#26282d;--rule-strong:#3c3e45;--edge:#6f727b;
  --accent:#8fb6ee;--tuned:#e66767;--pass:#5fb37f;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);
  font:400 1rem/1.55 InterVar,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  font-feature-settings:"cv11","ss01";-webkit-font-smoothing:antialiased}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
a{color:var(--accent)}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.88em}
.case{max-width:76rem;margin:0 auto;padding:clamp(1.25rem,4vw,3rem) clamp(1rem,4vw,3rem) 4rem}
.first{display:grid;gap:1.15rem 0;min-width:0}
.kicker,.tl,.tn,.ask,caption,.verdict,.papers summary{font-size:var(--meta-size);letter-spacing:var(--meta-track);
  text-transform:uppercase;font-weight:var(--meta-weight);color:var(--ink-3)}
.kicker{margin:0}
h1{margin:.35rem 0 0;font-size:clamp(2.3rem,6.4vw,4.6rem);line-height:.95;letter-spacing:-.045em;font-weight:680}
.tie{margin:1rem 0 0;max-width:36rem;font-size:1.02rem;line-height:1.5;color:var(--ink-2)}
/* the two totals sit side by side until the wide layout gives them a
   column of their own, so on a phone the marks are on the first screen */
.totals{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.1rem 1rem;min-width:0;margin:0}
.totals .prep{grid-column:1 / -1}
.totals p{margin:0;display:grid;gap:.15rem;padding-top:.6rem;border-top:1px solid var(--rule)}
.totals strong{font-size:clamp(1.3rem,7vw,3.4rem);line-height:.95;letter-spacing:-.045em;font-weight:640;
  font-variant-numeric:tabular-nums;color:var(--ink);white-space:nowrap}
.totals .prep{border-top:0;padding-top:0;font-size:1.06rem;font-weight:560;color:var(--ink)}
.marking h2{margin:0;font-size:1.12rem;font-weight:640;letter-spacing:-.01em}
.ask{margin:.3rem 0 0}
.marks{display:grid;grid-template-columns:minmax(0,1fr);gap:.55rem;margin-top:.9rem;max-width:36rem}
.marks button{display:grid;grid-template-columns:6.2rem minmax(0,1fr);align-items:baseline;gap:.6rem;
  min-height:48px;padding:.65rem .9rem;text-align:left;cursor:pointer;
  font:inherit;color:var(--ink);background:transparent;border:1px solid var(--edge);border-radius:0}
.marks button b{font-size:1.02rem;font-weight:660}
.marks button span{color:var(--ink-2);font-size:.92rem}
.marks button:hover{background:var(--panel)}
.marks[hidden],.kept[hidden],.kept-do[hidden]{display:none}
.kept{margin:.9rem 0 0;max-width:36rem;padding:.7rem .9rem;border-left:3px solid var(--ink);background:var(--panel);font-size:1rem}
.kept-do{margin:.55rem 0 0}
.kept-do button{min-height:44px;padding:0 .85rem;font:inherit;font-size:.88rem;color:var(--ink);
  background:transparent;border:1px solid var(--edge);border-radius:0;cursor:pointer}
.papers{margin:2.2rem 0 0;border-top:1px solid var(--rule);padding-top:.4rem}
.papers summary{cursor:pointer;min-height:44px;display:flex;align-items:center;color:var(--ink-2)}
.papers summary::before{content:"";width:.42em;height:.42em;margin:0 .7em 0 .1em;border:solid currentColor;
  border-width:0 2px 2px 0;transform:rotate(-45deg);flex:none}
.papers[open] summary::before{transform:rotate(45deg)}
.papers summary:hover{color:var(--ink)}
.papers-two{display:grid;grid-template-columns:minmax(0,1fr);gap:1.4rem;margin-top:.6rem}
.t{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:.95rem}
.t caption{text-align:left;padding:0 0 .45rem}
.t th,.t td{padding:.45rem .5rem .45rem 0;border-top:1px solid var(--rule);text-align:left;vertical-align:baseline}
.t thead th{font-size:.8rem;font-weight:620;color:var(--ink-2);border-top:0;border-bottom:1px solid var(--ink)}
.t tbody th{font-weight:560}
.t tfoot th,.t tfoot td{border-top:1px solid var(--ink);font-weight:640}
.t .num{text-align:right;white-space:nowrap}
.why{display:block;font-size:.8rem;font-weight:500;color:var(--ink-3)}
.t td .why{color:var(--tuned)}
.t tr.open th,.t tr.open td:last-child{color:var(--tuned)}
.after:empty{display:none}
.after{margin-top:2rem;border-top:2px solid var(--ink);padding-top:1.1rem;display:grid;gap:1rem;max-width:52rem}
.out-h{margin:0;font-size:clamp(1.4rem,3vw,1.9rem);letter-spacing:-.02em;font-weight:660}
.out-p{margin:0;max-width:40rem;font-size:1.06rem;line-height:1.55}
[data-mark="sign"] .out-h{color:var(--tuned)}
.tests-h{margin:1rem 0 0;font-size:1.12rem;font-weight:640}
.tests{list-style:none;margin:0;padding:0;display:grid;gap:.9rem}
.tests li{border-top:1px solid var(--rule);padding-top:.55rem}
.tests li p{margin:0 0 .2rem}
.tests li p:first-child{display:flex;gap:.7rem;align-items:baseline}
.tests b{font-weight:660}
.pass .verdict{color:var(--pass)}
.fail .verdict{color:var(--tuned)}
.t-slips{margin-top:.6rem}
.src{margin:1.4rem 0 0;max-width:40rem;font-size:.88rem;color:var(--ink-2)}
.cite{font-size:.78em;font-weight:560;text-decoration:none;white-space:nowrap}
.cite:hover{text-decoration:underline}
.boxes{margin:1rem 0 0;max-width:44rem;font-size:.92rem;color:var(--ink-2)}
.practice{margin:.8rem 0 0;max-width:36rem;font-size:1rem;color:var(--ink)}
.sources{margin:2.4rem 0 0;max-width:48rem;border-top:1px solid var(--rule);padding-top:.8rem}
.sources h2{margin:0;font-size:1rem;font-weight:640}
.src-note{margin:.3rem 0 0;font-size:.88rem;color:var(--ink-2)}
.sources ol{margin:.6rem 0 0;padding-left:1.4rem;display:grid;gap:.55rem;font-size:.9rem}
.sources li{overflow-wrap:anywhere}
.says{display:block;color:var(--ink-2)}
@media (min-width:48rem){
  .first{row-gap:1.6rem}
  .papers-two{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:2.5rem}
  .marks{grid-template-columns:repeat(3,minmax(0,1fr))}
  .marks button{grid-template-columns:minmax(0,1fr);gap:.15rem}
}
@media (min-width:64rem){
  .first{grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);column-gap:clamp(2.5rem,5vw,5rem);align-items:start}
  .lead{grid-column:1;grid-row:1}
  .marking{grid-column:1;grid-row:2}
  .totals{grid-column:2;grid-row:1 / span 2;align-self:start;margin-top:1.6rem;grid-template-columns:minmax(0,1fr)}
  .totals strong{font-size:clamp(2.3rem,4.4vw,4.4rem)}
}
/* below 34rem the wide tables stack: the slip on its own line, then each
   figure under its own label */
@media (max-width:34rem){
  .t-slips thead,.t-lines thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
  .t-slips tr,.t-lines tr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));column-gap:.5rem;
    border-top:1px solid var(--rule);padding:.45rem 0}
  .t-slips th,.t-slips td,.t-lines th,.t-lines td{border:0;padding:.1rem 0}
  .t-slips tbody th,.t-lines tbody th,.t-lines tfoot th{grid-column:1 / -1}
  .t-slips td::before,.t-lines td::before{content:attr(data-h);display:block;font-size:.7rem;
    letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);font-weight:560;white-space:normal}
  .t-lines tfoot tr{border-top:1px solid var(--ink)}
  .t-lines tfoot th,.t-lines tfoot td{border:0;padding:.1rem 0}
  .t-slips .num,.t-lines .num{text-align:left}
}
@media print{.marks,.kept-do,.papers summary{display:none}.papers{display:block}}
"""


def page(d=None):
    return f'''<!DOCTYPE html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Would you sign?</title>
<style>{CSS}</style>
</head>
<body>
{region(d)}
</body>
</html>
'''


def write():
    """Rewrite the region in place, or write the page whole if it is new.
    Returns True when the file changed."""
    new_region = region()
    if os.path.exists(OUT):
        s = open(OUT, encoding="utf-8").read()
        i, j = s.find(START), s.find(END)
        if i < 0 or j < 0:
            raise SystemExit("sign_case: %s has lost its %s markers" % (PAGE, START))
        out = s[:i] + new_region + s[j + len(END):]
        # the stylesheet is the module's too
        out = re.sub(r"<style>\n@font-face\{font-family:\"InterVar\".*?</style>", lambda m: "<style>" + CSS + "</style>", out, count=1, flags=re.S)
    else:
        s, out = None, page()
    if out != s:
        open(OUT, "w", encoding="utf-8").write(out)
        return True
    return False


def stale():
    """What check 47 asks: is the page's region the one these rows produce?"""
    if not os.path.exists(OUT):
        return "the page does not exist"
    s = open(OUT, encoding="utf-8").read()
    i, j = s.find(START), s.find(END)
    if i < 0 or j < 0:
        return "the page has lost its generated region"
    if s[i:j + len(END)] != region():
        return "the page differs from what content/sign-case.json computes; run python3 build/sign_case.py"
    if ("<style>" + CSS + "</style>") not in s:
        return "the page's stylesheet differs from build/sign_case.py"
    return ""


if __name__ == "__main__":
    print("%s: %s" % (PAGE, "written" if write() else "already current"))
