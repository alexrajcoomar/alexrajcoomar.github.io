# -*- coding: utf-8 -*-
"""The shell three computed pieces share: potter-ledger.html, chip-ledger.html
and disappearing-exception.html.

Each piece has its own module, which computes every figure from its file in
content/ and returns a region of markup. This module holds what they share:
the stylesheet, the page around the region, the writer that replaces only the
region, and the comparison checks 63, 64 and 65 ask for. The build writes its
own blocks around the region, so the two can run in either order.
"""
import html as H
import heads
import opened
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "<!--__case-->", "<!--/__case-->"
CSS_START, CSS_END = "<style id=\"case-page\">", "</style>"

CSS = r"""
.cp-note{margin:1.6rem 0 0;padding:1rem 0 0;border-top:1px solid var(--rule-strong);font-size:1rem;line-height:1.6;color:var(--ink-2);max-width:44rem}
.cp-note b{color:var(--ink);font-weight:600}
.cm-mast + .cm-sec{border-top:0;padding-top:.5rem}
.cp-skip{position:absolute;left:-9999px}
.cp-skip:focus{left:12px;top:12px;background:var(--paper);color:var(--ink);padding:8px 14px;border:2px solid var(--accent);z-index:9}
a:focus-visible,button:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.cp-fig{margin:1.5rem 0;max-width:29rem}
.cp-fig svg{display:block;width:100%;height:auto}
.cp-fig figcaption{font-size:.88rem;color:var(--ink-2);margin-top:.5rem;line-height:1.5}
.cp-fig .t{fill:var(--ink);font-size:13px;font-variant-numeric:tabular-nums}
.cp-fig .l{fill:var(--ink-2);font-size:12px}
.cp-fig .ax{stroke:var(--rule-strong);stroke-width:1}
.cp-fig .zero{stroke:var(--ink-3);stroke-width:1}
.cp-fig .bar{fill:var(--ink-3)}
.cp-fig .hot{fill:var(--accent)}
.cp-fig .ln{fill:none;stroke:var(--accent);stroke-width:2}
.cp-cards{display:grid;gap:0 clamp(1.5rem,3.4vw,3rem);grid-template-columns:minmax(0,1fr);margin-top:1.25rem}
@media (min-width:68.75rem){.cp-cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
.cp-card{border-top:1px solid var(--rule-strong);padding:1.1rem 0 2rem;min-width:0}
.cp-card h3{margin:0 0 .6rem}
.cp-card p{margin:0 0 .75rem;font-size:.97rem;line-height:1.55}
.cp-try{border-top:1px solid var(--rule);padding-top:.75rem}
.cp-try summary{cursor:pointer;color:var(--accent);min-height:44px;display:flex;align-items:center;font-size:.95rem}
.cp-card .why{color:var(--ink-2)}
.cp-v{display:inline-block;font-weight:600;font-size:.9rem;margin:0 0 .4rem}
.cp-v.ok{color:var(--ink)}
.cp-v.part{color:var(--ref)}
.cp-v.no{color:var(--accent)}
.cp-src{padding-left:1.4rem}
.cp-src li{margin:0 0 .5rem;overflow-wrap:anywhere;max-width:var(--measure)}
.cm-tblwrap td.num,.cm-tblwrap th.num{text-align:right;padding-right:.9rem;white-space:nowrap}
.cm-tblwrap tbody th,.cm-tblwrap tfoot th{font-size:.92rem;color:var(--ink);font-weight:560;border-bottom:1px solid var(--rule);padding:.5rem .9rem .5rem 0;vertical-align:top}
.cm-tblwrap tfoot td,.cm-tblwrap tfoot th{font-weight:600;color:var(--ink)}
.cm-sec ul{max-width:var(--measure);padding-left:1.2rem}
.cm-sec li{margin:0 0 .5rem}
.cp-more{margin:1.1rem 0}
.cp-more summary{cursor:pointer;color:var(--accent);min-height:44px;display:flex;align-items:center}
.cp-set{display:flex;flex-wrap:wrap;gap:.9rem 1.75rem;margin:0 0 1.1rem}
.cp-set[hidden]{display:none}
.cp-set fieldset{border:0;padding:0;margin:0;min-width:0}
.cp-set legend{font-size:.9rem;color:var(--ink-2);padding:0 0 .4rem}
.cp-set button{font:inherit;font-size:.92rem;min-height:44px;padding:.5rem 1rem;margin:0 .5rem .4rem 0;border:1px solid var(--edge);border-radius:0;background:var(--paper);color:var(--ink);cursor:pointer}
.cp-set button[aria-pressed="true"]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.cp-res[hidden]{display:none}
.cp-res h3{margin-top:0}
.cp-big{font-family:var(--serif);font-weight:400;font-size:clamp(3rem,7vw,4.6rem);line-height:1;letter-spacing:-.03em;margin:.25rem 0 .6rem}
@media (max-width:40rem){
.cm-tblwrap th,.cm-tblwrap tbody th,.cm-tblwrap tfoot th,.cm-tblwrap td,.cm-tblwrap td.num,.cm-tblwrap th.num{padding-right:.5rem;font-size:.8125rem}
.cm-tblwrap thead th{font-size:.75rem}
.cm-tblwrap table tr > :last-child{padding-right:0}
}
@media print{.cp-set{display:none}.cp-card{break-inside:avoid}}
"""


def esc(s):
    return H.escape(str(s), quote=True)


def num(x, dp=0):
    """A number as the pages print it: grouped, trailing zeros dropped, and a
    true minus sign."""
    s = format(round(abs(x), dp), ",.%df" % dp)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return ("\u2212" if x < 0 and s != "0" else "") + s


def fixed(x, dp):
    s = format(abs(x), ",.%df" % dp)
    return ("\u2212" if x < 0 and float(s.replace(",", "")) else "") + s


def money(x, cur="$", unit="m", dp=2):
    s = num(x, dp)
    return ("\u2212" + cur + s[1:] if s.startswith("\u2212") else cur + s) + unit


class Sources(object):
    """The page's numbered sources. A key cited and not listed, or listed and
    never cited, stops the module."""

    def __init__(self, rows, who):
        self.rows, self.who, self.used = rows, who, set()
        self.at = {r["id"]: i for i, r in enumerate(rows, 1)}

    def cite(self, *keys):
        out = []
        for k in keys:
            if k not in self.at:
                raise SystemExit("%s: cites the source %s, which the page does not list" % (self.who, k))
            self.used.add(k)
            out.append('<a href="#src-%s" aria-label="Source %d">[%d]</a>' % (k, self.at[k], self.at[k]))
        return " ".join(out)

    def listing(self):
        idle = [r["id"] for r in self.rows if r["id"] not in self.used]
        if idle:
            raise SystemExit("%s: lists the source %s and never cites it" % (self.who, idle[0]))
        return '<ol class="cp-src">%s</ol>' % "".join(
            '<li id="src-%s"><a href="%s">%s</a></li>' % (r["id"], esc(r["url"]), esc(r["title"])) for r in self.rows)


def section(n, rail, hid, title, body):
    return ('\n<section class="cm-sec" aria-labelledby="%s"><div class="cm-grid"><div class="cm-rail"><b>%02d</b>%s</div><div>'
            '\n<h2 id="%s">%s</h2>\n%s\n</div></div></section>' % (hid, n, esc(rail), hid, title, body))


def _anchors(s):
    """Give every sub-heading its own anchor. The build adds one to a heading
    that has none, so a region without them would never match its page."""
    seen = {}

    def one(m):
        words = H.unescape(re.sub(r"<[^>]+>", "", m.group(1))).lower().replace("\u2019", "")
        k = re.sub(r"[^a-z0-9]+", "-", words).strip("-")[:48].strip("-")
        seen[k] = seen.get(k, 0) + 1
        return '<h3 id="%s">%s</h3>' % (k if seen[k] == 1 else "%s-%d" % (k, seen[k]), m.group(1))
    return re.sub(r"<h3>(.*?)</h3>", one, s)


def region(kicker, title, stand, note, after, sections):
    return (START + '\n<a class="cp-skip" href="#main">Skip to content</a>\n<main class="cm-wrap" id="main">\n<header class="cm-mast">'
            '\n<p class="cm-kicker">%s</p>\n<h1>%s</h1>\n<p class="cm-standfirst">%s</p>\n<p class="cp-note">%s</p>\n%s</header>%s\n</main>\n'
            % ("".join("<span>%s</span>" % esc(k) for k in kicker), title, stand, note, after, _anchors("".join(sections))) + END)


def page(title, reg):
    return ('<!doctype html>\n<html lang="en-CA">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>%s</title>\n'
            '<link rel="stylesheet" href="case-method.css">\n%s%s%s\n</head>\n<body>\n%s\n</body>\n</html>\n'
            % (esc(title), CSS_START, CSS, CSS_END, reg))


def _cut(s, a, b):
    i = s.find(a)
    j = s.find(b, i + len(a)) if i >= 0 else -1
    return (i, j + len(b)) if i >= 0 and j >= 0 else None


def write(name, title, reg):
    """Replace the region and the stylesheet, or write the page whole if it is
    new. True when the file changed."""
    path = os.path.join(ROOT, name)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old is None:
        new = page(title, reg)
    else:
        new = old
        for a, b, text in ((START, END, reg), (CSS_START, CSS_END, CSS_START + CSS + CSS_END)):
            at = _cut(new, a, b)
            if not at:
                raise SystemExit("case_page: %s has lost its %s block" % (name, a))
            new = new[:at[0]] + text + new[at[1]:]
    if new != old:
        open(path, "w", encoding="utf-8").write(new)
        return True
    return False


def stale(name, reg, how):
    """Why the published page is not what its content computes, or nothing."""
    path = os.path.join(ROOT, name)
    if not os.path.exists(path):
        return "the page does not exist"
    # the drawing in the page's head is the build's (build/heads.py)
    s = opened.strip(heads.strip(open(path, encoding="utf-8").read()))
    at = _cut(s, START, END)
    if not at:
        return "the page has lost its generated region"
    if s[at[0]:at[1]] != reg:
        return "the page differs from what its content computes; run python3 " + how
    if CSS_START + CSS + CSS_END not in s:
        return "the page's stylesheet differs from build/case_page.py"
    return ""
