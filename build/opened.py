# -*- coding: utf-8 -*-
"""Home's drawings, opened into their own papers.

A drawing on Home is the claim of one piece. Pressing its link goes further
into that claim, so the same drawing stands in the piece, live, as the reader
left it: the cut-off where it was dragged, the ring where it was let go.

The drawing is Home's own. Its script and its styles come from build/home/ and
its markup and figures from the function that writes it for Home, so the two
can not come apart. What is here is only where it stands in a piece that was
made with a masthead of its own.

The block stands between its own marks and is chrome: the counts of the piece
leave it out, and not one word of the piece is touched. Without a script and
on paper it is what Home's is there: the figures on their stems.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "<!--__opened-->", "<!--/__opened-->"
BLOCK = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)


def _need(ok, why):
    if not ok:
        raise SystemExit("opened: " + why)


def strip(text):
    return BLOCK.sub("", text)


def part(name):
    """One of Home's parts, without the note that it is generated."""
    with open(os.path.join(ROOT, "build", "home", name), encoding="utf-8") as f:
        text = f.read().strip("\n")
    return re.sub(r"\A/\* =+\n.*?=+ \*/\n+", "", text, flags=re.S)


# Home ties its drawings to the scroll. In a piece the reader has already
# chosen one, so it stands at rest and answers the hand and nothing else.
# nothing fades by itself before the reader has scrolled, pressed or typed: the same few lines as at the head of window.hand in site.js
WAKE = """(function(r,on){function w(){r.classList.add("woken");on.forEach(function(n){removeEventListener(n,w,true)})}
on.forEach(function(n){addEventListener(n,w,{capture:true,passive:true})})})(document.documentElement,["scroll","pointerdown","keydown"]);
"""
HAND = WAKE + """window.hand={still:matchMedia("(prefers-reduced-motion:reduce)"),pace:function(){return Number},beside:function(){},
part:function(p,a,b){p=Math.max(0,Math.min(1,(p-a)/(b-a)));return p*p*(3-2*p)},
follow:function(){return{held:true,hold:function(){},give:function(){}}}};
(function(){
  var o=document.querySelector(".op"),n=null;
  /* did the reader come here by this drawing? */
  window.cameBy=function(){try{n=JSON.parse(sessionStorage.getItem("from")||"null")}catch(e){}return n&&n.to===location.pathname.split("/").pop()?n:null};
  if(o&&!document.prerendering&&window.cameBy()&&"onpagereveal" in window&&!window.hand.still.matches){o.setAttribute("data-now","");o.classList.add("came")}
})();"""

# what the reader had set on Home, for the drawing it was set in; and the
# drawing itself, taken up under the name it left Home by. A page that was made
# ready while the reader was still on Home hears of both when it is opened.
LEFT = r"""
(function(){
  var o=document.querySelector(".op");
  function take(){var n=window.cameBy();if(n&&n.set&&o&&o.take)o.take(n.set)}
  if(document.prerendering)document.addEventListener("prerenderingchange",take,{once:true});else take();
  function pic(){return o.querySelector(".wood,.rl-stage,.ps")}
  addEventListener("pagereveal",function(e){
    var n=e.viewTransition&&o&&window.cameBy(),d=n&&pic();
    if(!d||!o.marks||(d.className==="wood"&&!o.classList.contains("wooded")))return;
    window.travel(e,d,o.marks(),n.set&&n.set.marks,o.querySelector(".scene"));
  });
  /* back to Home, by the way the reader came */
  addEventListener("pageswap",function(e){
    var n=e.viewTransition&&o&&o.marks&&window.cameBy(),to=e.activation&&e.activation.entry&&e.activation.entry.url;
    if(!n||!to||!/^(index\.html)?$/.test(new URL(to).pathname.split("/").pop()))return;
    try{sessionStorage.setItem("back",JSON.stringify({at:n.at,marks:o.marks()}))}catch(x){}
    window.travel.names(pic(),o.querySelector(".scene"),"gone","said");
  });
  addEventListener("pageshow",function(e){if(e.persisted&&o&&o.marks)window.travel.names(pic(),o.querySelector(".scene"),"","")});
})();"""

# what Home's sheet says of the words round a drawing
WORDS = """
:root{--wood-sky:#dfe8f1;--wood-far:#cfdbe8;--wood-near:#c0cfdd;--wood-line:#7390b2;--wood-foot:#faf9f6}
:root[data-theme="dark"]{--wood-sky:#0a1220;--wood-far:#1b2c45;--wood-near:#05080e;--wood-line:#a9c4ee;--wood-foot:#0d0e11}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--wood-sky:#0a1220;--wood-far:#1b2c45;--wood-near:#05080e;--wood-line:#a9c4ee;--wood-foot:#0d0e11}}
.op .vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.op figure{margin:0}
.op :is(p,li){max-width:none}
.op .ex-fig{display:flex;flex-wrap:wrap;align-items:baseline;gap:.1rem .85rem;margin:0}
.op .ex-fig b{font-family:var(--serif);font-optical-sizing:auto;font-size:clamp(2.7rem,4vw,3.7rem);line-height:1;font-weight:400;letter-spacing:-.035em;color:var(--ink);font-variant-numeric:lining-nums}
.op .ex-fig span{font-size:1.02rem;line-height:1.4;color:var(--ink)}
.op figcaption{margin:1rem 0 0;font-size:.95rem;line-height:1.5;color:var(--ink-2);max-width:40rem;text-wrap:pretty}
.op .op-to{display:flex;flex-wrap:wrap;gap:0 1.6rem;margin:.6rem 0 0}
.op .op-to a{display:inline-flex;align-items:center;min-height:44px;color:var(--accent);font-size:.97rem;font-weight:560;text-decoration:none}
.op .op-to a:hover{text-decoration:underline;text-underline-offset:.25em;text-decoration-thickness:1px}
.op:not(.handy,.rl-live) .jsonly{display:none}
@media print{.op .wood{display:none!important}}
"""

FLAGGED = """
/* the masthead stands in the wood: the title in its sky, the words of the
   piece down the left and the four readings at the right, as on Home */
header.mast{padding-top:0;border-bottom:0}
/* the sky is there before the wood is, which then stands in it. A reader who
   comes with the wood from Home finds both at once */
@media screen{
  #audit.op::before{content:"";position:absolute;inset:0 auto 0 50%;width:100vw;margin-left:-50vw;background:linear-gradient(180deg,var(--paper),var(--wood-sky) 22%,var(--wood-far) 78%,var(--wood-foot) 94%);pointer-events:none}
  #audit.op.handy:not(.wooded) .wd-t::before{opacity:0}
}
@media screen and (prefers-reduced-motion:no-preference){
  @keyframes op-stand{from{opacity:0}}
  #audit.op.wooded:not(.came) .wood{animation:op-stand .4s ease-out}
}
#audit.op{position:relative;border:0;padding:clamp(1.9rem,4.4vw,3.4rem) 0 0;color:var(--ink)}
#audit .scene>*{position:relative}
#audit .standfirst{color:var(--ink);text-shadow:0 0 10px var(--wood-sky),0 0 4px var(--wood-sky)}
#audit .ex-v{margin:.7rem 0 0;font-size:1.04rem;font-weight:600;line-height:1.45;color:var(--ink)}
#audit .ex-say{margin-top:1.6rem}
#audit .ex-draw{margin-top:1.8rem}
header.mast .mast-result{margin-top:0;border-top:0;padding-top:.4rem;position:relative}
/* the strip that lists the sections comes after the page has been drawn
   (long.js); its room is kept, so the wood is not pushed down by it */
@media screen and (max-width:87.99rem){#__rb:not(:has(+ #__long-idx)){margin-bottom:45px}}
/* on a phone the line's own words stand clear of the highest number */
@media (max-width:63.99rem){#audit.handy .wd-box{margin-top:2.6rem}#audit.handy .wd-say{top:-3.4rem}}
@media (min-width:64rem){
  #audit .scene{display:grid;grid-template-columns:minmax(0,.72fr) minmax(0,1fr);grid-template-rows:auto auto 1fr;column-gap:clamp(1.5rem,3vw,3rem);align-items:start}
  #audit .ex-head{grid-column:1;grid-row:1}
  #audit .ex-say{grid-column:1;grid-row:2;padding-top:0}
  #audit .wd-ctl{grid-column:1;grid-row:3}
  #audit .ex-draw{grid-column:2;grid-row:1/4;margin-top:0;padding-top:5.4rem}
  #audit .wd-box{height:clamp(24rem,58svh,36rem)}
}
"""


def _wood(text, d):
    """The wood behind the masthead of Flagged in Hindsight."""
    m = re.search(r'(<header class="mast">)(.*?<p class="standfirst">.*?</p>)', text, re.S)
    _need(m, "flagged-in-hindsight.html has no masthead to stand the wood in")
    a = _style(part("10-forest.css") + FLAGGED) + ('<section class="op home" id="audit" aria-label="Four readings of one filing">'
                                                   '<div class="scene"><div class="ex-head">')
    b = '</div><div class="ex-say">%s</div><div class="ex-draw">%s</div></div></section>' % (d["say"], d["fig"]) + _script(part("10-forest.js"))
    text = text[:m.end(1)] + START + a + END + m.group(2) + START + b + READY + END + text[m.end():]
    return _wait(text)


DESK = """
/* the answer and its scenario down the left, and beside them the surface both
   assumptions make: every recorded value of the share at once */
.desk-open{display:grid;gap:1.6rem 3rem;min-width:0}
.desk-open>*{min-width:0}
.op.fig-vm.rl-live{margin:0}
/* here the ring goes both ways, and its arrows say so */
.op .rl-grip{cursor:grab;--four:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 30 30' fill='none' stroke='%2314509b' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9.5 12.5 7 15l2.5 2.5M20.5 12.5 23 15l-2.5 2.5M12.5 9.500 15 7l2.5 2.5M12.5 20.5 15 23l2.5-2.5M7 15h16M15 7v16'/%3E%3C/svg%3E");background-image:var(--four)}
:root[data-theme="dark"] .op .rl-grip{--four:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 30 30' fill='none' stroke='%238fb6ee' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9.5 12.5 7 15l2.5 2.5M20.5 12.5 23 15l-2.5 2.5M12.5 9.500 15 7l2.5 2.5M12.5 20.5 15 23l2.5-2.5M7 15h16M15 7v16'/%3E%3C/svg%3E")}
.op .rl-grip:active{cursor:grabbing}
/* the name of the second assumption, in the angle under its own edge */
.op .rl-axis:nth-child(11){width:6.6rem;white-space:normal;text-align:right}
.desk-open h1{scroll-margin-top:24rem}
/* the page opens on its title, so the title is not pointed out */
.desk-open h1:target{animation:none;background:none}
.desk-open .desk-ans{font-size:clamp(2.6rem,3.7vw,3.9rem);white-space:nowrap}
.desk-run{margin-top:1.9rem}
.desk-run h2{margin:0;font-family:var(--serif);font-size:1.5rem;line-height:1.15;font-weight:400;letter-spacing:-.018em}
.js .desk-run .desk-ctl{margin-top:.7rem;gap:.35rem}
/* one column: the surface comes before the controls that move it */
@media (max-width:63.99rem){
  .desk-open{display:flex;flex-direction:column;gap:0}
  .desk-say{display:contents}
  .op.fig-vm{order:1}.op.fig-vm.rl-live{margin-top:1.4rem}
  .desk-run{order:2}
}
@media (min-width:64rem){
  .desk-open{grid-template-columns:minmax(0,.68fr) minmax(0,1fr);align-items:start;padding-top:1.6rem}
  .desk-open .desk-head{padding-top:0}
  .op .rl-stage{height:clamp(27rem,64svh,42rem)}
}
"""

# the ring may stand at any recorded value, so the surface and the two sliders
# are one control: whichever is moved, the other follows
DESK_JS = """
(function(){
  var fig=document.querySelector('.op.fig-vm'),r=fig&&fig.relief,el=document.getElementById('desk-model'),tg=document.getElementById('desk-tg'),sh=document.getElementById('desk-sh');
  if(!r||!el||!tg||!sh)return;
  var m=JSON.parse(el.textContent),E=window.DeskEngine,G=m.grid,stops=G.share.concat(m.path.share).sort(function(a,b){return a-b;}),stage=fig.querySelector('.rl-stage'),grip=fig.querySelector('.rl-grip'),big=fig.querySelector('.rl-big b'),nT=G.tg.length;
  function values(s){var j=G.share.indexOf(s);return G.tg.map(function(_,k){return j<0?m.path.values[k]:G.rows[k][j];});}
  function say(k,s,v){return (G.tg[k]/10).toFixed(1)+'% terminal growth, '+s+'% growth share, '+E.money(v)+' a share';}
  function show(d){
    r.set(d.at,d.share,d.values.map(function(c){return c/100;}),d.values.map(E.money));
    big.textContent='+'+E.money(d.values[nT-1]-d.values[0]);
    grip.setAttribute('aria-valuenow',(G.tg[d.at]/10).toFixed(1));grip.setAttribute('aria-valuetext',say(d.at,d.share,d.values[d.at]));
  }
  el.addEventListener('scenario',function(e){show(e.detail);});
  function go(k,n){
    if(+tg.value===k&&+sh.value===n)return;
    tg.value=k;sh.value=n;tg.dispatchEvent(new Event('input',{bubbles:true}));
  }
  function nearest(e){
    var b=stage.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top,far=1e9,at=null;
    stops.forEach(function(s,n){values(s).forEach(function(v,k){var q=r.pose([k/(nT-1),s/100,v/100]),d=(q[0]-x)*(q[0]-x)+(q[1]-y)*(q[1]-y);if(d<far){far=d;at=[k,n,d];}});});
    return at;
  }
  var on=false;
  function down(e){
    if(e.button||(e.pointerType!=='mouse'&&!e.target.closest('.rl-grip')))return;
    var n=nearest(e);if(n[2]>1600)return;
    e.preventDefault();e.stopImmediatePropagation();on=true;stage.setPointerCapture(e.pointerId);grip.focus({preventScroll:true});go(n[0],n[1]);
  }
  stage.addEventListener('pointerdown',down,true);
  stage.addEventListener('pointermove',function(e){if(on){e.stopImmediatePropagation();var n=nearest(e);go(n[0],n[1]);}},true);
  ['pointerup','pointercancel','lostpointercapture'].forEach(function(n){stage.addEventListener(n,function(){on=false;});});
  grip.addEventListener('keydown',function(e){
    var k=+tg.value,to={ArrowRight:k+1,ArrowUp:k+1,ArrowLeft:k-1,ArrowDown:k-1,PageUp:k+5,PageDown:k-5,Home:0,End:nT-1}[e.key];
    if(to===undefined)return;e.preventDefault();e.stopImmediatePropagation();go(Math.max(0,Math.min(nT-1,to)),+sh.value);
  },true);
  /* the words walk the path, which ends at its head */
  fig.querySelector('.rl-go').addEventListener('click',function(){setTimeout(function(){tg.value=0;go(nT-1,+sh.value);},window.hand.still.matches?0:420);});
  fig.take=function(n){if(typeof n.at==='number')go(n.at,stops.indexOf(m.path.share));};
  tg.dispatchEvent(new Event('input'));
})();"""


# where the ring can go further than on Home, the line under it says so
FREE = [('class="fig fig-vm"', 'class="op fig fig-vm"'),
        ("Drag the ring along the path, or use the arrow keys.",
         "Or take the ring anywhere on the surface: across it is the growth share, along it terminal growth.")]


def _relief(text, d):
    """The surface beside the desk's answer."""
    m = re.search(r'<div class="desk-open">.*?</section>\n</div>\n(?=</div>)', text, re.S)
    _need(m, "dollarama-desk.html has no place beside its answer for the surface")
    fig = d["fig"].replace(*FREE[0], 1)
    for was, now in FREE[1:]:
        _need(was in fig, "Home no longer says how its ring is moved")
        fig = fig.replace(was, now)
    css = "\n".join(x for x in part("40-relief.css").split("\n") if "#fpa" not in x)
    text = text[:m.end()] + START + _style(css + DESK) + fig + END + text[m.end():]
    # after the desk's own scripts, which it answers to
    n = re.search(r'<script id="desk-engine">.*?</script>\n<script>.*?</script>\n', text, re.S)
    _need(n, "dollarama-desk.html has lost its scripts")
    return _wait(text[:n.end()] + START + _script(part("40-relief.js") + DESK_JS) + READY + END + text[n.end():])


STEPS = """
/* the drawing of the paragraph above it, as wide as the column */
#steps.op{margin:1.8rem 0 2.2rem;padding:0;border:0}
#steps .iv button{background:none;border-width:0;font-family:inherit;cursor:pointer}
#steps .iv .iv-p{border-top:1px solid var(--rule)}
#steps .iv .iv-p[aria-pressed="true"]{background:var(--ink)}
#steps .ex-fig{margin-bottom:1rem}
#steps .ps p,#steps .iv p{max-width:none}
"""


def _steps(text, d):
    """The price steps under the paragraph about the product they open on."""
    m = re.search(r'<h3 id="weighting-changes-who-is-on-the-list">.*?</h3>\n<p>.*?</p>\n', text, re.S)
    _need(m, "disappearing-exception.html has lost the paragraph its steps stand under")
    css = "\n".join(x for x in part("50-steps.css").split("\n") if "#data" not in x)
    was = '<div class="fig iv" id="iv">'
    _need(was in d["fig"], "Home's price steps have another shape")
    return (text[:m.end()] + START + _style(css + STEPS) + '<section class="op exhibit rl-live" id="steps" aria-label="The price steps">'
            + d["say"] + d["fig"] + "</section>" + _script(part("50-steps.js")) + END + text[m.end():])


NOUGHT = """
/* the nought opens beside the slips it hides, once the reader has marked */
#nought.op{position:relative;margin:1.6rem 0 2.6rem;padding:0;border:0;--debit:#a8371f;--serif:"SourceSerif4","Iowan Old Style",Georgia,serif}
.after:has(#nought){max-width:none}.after:has(#nought)>:not(#nought){max-width:52rem}
:root[data-theme="dark"] #nought.op{--debit:#f0997f}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) #nought.op{--debit:#f0997f}}
#nought .scene{position:relative}
#nought table{width:100%}
#nought .fig-zero{max-width:26rem;margin:1.4rem auto 0}
@media (min-width:64rem){
  #nought .scene{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:clamp(2rem,5vw,5rem);align-items:center}
  #nought .fig-zero{margin:0;max-width:29rem}
}
"""

# marked just now, it is whole for a moment, as the totals were, and opens;
# a reader who comes back finds it open
NOUGHT_JS = """
(function(){
  var root=document.documentElement,after=document.getElementById('after'),t=document.getElementById('nought-of'),fresh=false;
  if(!after||!t)return;
  document.getElementById('marks').addEventListener('click',function(){fresh=true;},true);
  function put(){
    var at=after.querySelector('.tieout');
    if(!root.hasAttribute('data-mark')||!at||document.getElementById('nought'))return;
    at.parentNode.insertBefore(t.content.cloneNode(true),at);
    nought();
    var sec=document.getElementById('nought'),pull=sec.querySelector('.z-pull'),go=sec.querySelector('.z-go'),now=fresh&&!window.hand.still.matches;
    pull.value=now?0:100;pull.dispatchEvent(new Event('input'));
    if(now)setTimeout(function(){if(+pull.value===0)go.click();},700);
    fresh=false;
  }
  new MutationObserver(put).observe(after,{childList:true});
  put();
})();"""


def _nought(text, d):
    """The nought, in the answer the reader gets for marking the file."""
    n = text.find("<!--/__case-->")
    _need(n > 0, "would-you-sign.html has lost its case")
    n += len("<!--/__case-->")
    rec = "\n".join(x for x in d["css"].split("\n") if x.startswith(".fig-rec"))
    zero = "\n".join(x for x in part("30-zero.css").split("\n") if "#tax" not in x)
    block = (_style(rec + "\n" + zero + NOUGHT)
             + '<template id="nought-of"><section class="op rl-live" id="nought" aria-label="The two errors in the difference"><div class="scene">'
             + d["slips"] + d["fig"] + "</div></section></template>"
             + _script("function nought(){\n" + part("30-zero.js") + "\n}" + NOUGHT_JS))
    return text[:n] + START + block + END + text[n:]


def _style(css):
    return "<style>" + WORDS + part("02-travel.css") + "\n" + part("00-hand.css") + "\n" + css + "</style>"


def _script(js):
    return "<script>" + HAND + "\n" + part("02-travel.js") + "\n" + js + LEFT + "</script>"


PLACE = {"flagged-in-hindsight": _wood, "dollarama-desk": _relief,
         "disappearing-exception": _steps, "would-you-sign": _nought}


# the mark the first picture of the page waits for, where a browser can wait
READY = '<i id="opened" hidden></i>'
# and the headline's face asked for at once: a piece names it only in its own style sheet, so it came a moment after the
# first picture, a heading over the drawing took a second line, and the drawing dropped by that much under the reader.
# The face of the words did the same whenever it was the later of the two
FACES = ('<link rel="preload" href="fonts/sourceserif4-chrome.woff2" as="font" type="font/woff2" crossorigin>',
         '<link rel="preload" href="InterVariable-sub.woff2" as="font" type="font/woff2" crossorigin>')


def _asks(text):
    """The faces a piece does not ask for yet."""
    return "".join(f for f in FACES if f not in text)


def _wait(text, first='<link rel="expect" href="#opened" blocking="render">'):
    k = text.find("</head>")
    _need(k > 0, "a piece has no head")
    return text[:k] + START + first + _asks(text) + END + text[k:]


# for check 80: the scene on Home, its parts, and what is said otherwise here
SCENES = {
    "flagged-in-hindsight": ("audit", ("00-hand.css", "10-forest.css", "10-forest.js"), ()),
    "dollarama-desk": ("fpa", ("00-hand.css", "40-relief.js"), FREE),
    "disappearing-exception": ("data", ("00-hand.css", "50-steps.js"), ()),
    "would-you-sign": ("tax", ("00-hand.css", "30-zero.js"), ()),
}


def put(text, slug, parts):
    """A piece with Home's drawing of its claim opened into it."""
    text = strip(text)
    if slug not in PLACE:
        return text
    text = PLACE[slug](text, parts[slug]())
    # a drawing further down keeps no first picture waiting, but its page wants the face as early
    return _wait(text, "") if _asks(text) else text
