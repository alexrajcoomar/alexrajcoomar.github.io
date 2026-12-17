# -*- coding: utf-8 -*-
"""Decide whether anything needs measuring before the site is rebuilt.

Measuring means opening every piece in a real browser and counting its words,
figures and tables after its scripts have run. That is slow, so it only
happens when a piece's file has actually changed. This script compares each
file's fingerprint against the last recorded one and reports how many pages
are stale, which lets the workflow skip installing a browser on the common
case: an edit to a title or a reordering, where no piece file changed at all.
"""
import hashlib, json, os, re, sys

ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = {"index.html", "library.html", "about.html", "404.html", "research.html",
         "coursework.html", "tools.html", "reader.html", "colophon.html", "admin.html",
         "atlas.html",
         # the Search Console token, not a piece
         "googlec5e9495193e427b6.html"}

def load(name, default):
    path = os.path.join(ROOT, "content", name)
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default

# The build adds a return bar and a mobile stylesheet to each piece, and an
# earlier version of the build added the same bar in a slightly different
# shape. All of it is stripped before hashing, and the remaining whitespace is
# collapsed, so the build's own edits never make a page look changed and send
# it back to be measured again.
_INJECTED = re.compile(
    r"<!--__rb-->.*?<!--/__rb-->"
    r"|<!--__rbp-->.*?<!--/__rbp-->"
    r"|<!--__hire-->.*?<!--/__hire-->"
    r"|<!--__meta-->.*?<!--/__meta-->"
    r"|<!-- injected by the site build.*?-->"
    r'|<style id="__rb-style">.*?</style>'
    r'|<div id="__rb">.*?</div>'
    r'|<a id="__rb-pill"[^>]*>.*?</a>'
    r"|<script>\s*\(function\(\)\{\s*var p=document\.getElementById\('__rb-pill'\).*?</script>"
    r'|<style id="__mobile_fit">.*?</style>', re.S)

def fingerprint(text):
    return hashlib.sha1(
        re.sub(r"\s+", " ", _INJECTED.sub("", text)).strip().encode("utf-8")).hexdigest()

def fingerprints():
    out = {}
    for f in sorted(os.listdir(ROOT)):
        if not f.endswith(".html") or f in SHELL:
            continue
        out[f] = fingerprint(open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read())
    return out

def stale():
    now  = fingerprints()
    old  = load("fingerprints.json", {})
    seen = load("metrics.json", {})
    return [f for f, h in now.items()
            if old.get(f) != h or f[:-5] not in seen]

def cards_stale():
    """The link-preview cards are drawn from the text in content/pieces.json,
    not from the piece files, so they go stale on a title edit that changes no
    file at all. They are fingerprinted separately for that reason."""
    content = load("pieces.json", {"site": {}, "pieces": []})
    site = content.get("site", {})
    old  = load("cards.json", {})
    want = []
    for p in content.get("pieces", []):
        # separators must match JSON.stringify in build/cards.js exactly, or
        # the two sides disagree about what is stale and the browser opens on
        # every build for nothing
        key = hashlib.sha1(json.dumps(
            [p.get("t"), p.get("s"), p.get("k"), p.get("c"), p.get("d"),
             site.get("short"), "v2"],
            separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
        card = os.path.join(ROOT, "cards", p["slug"] + ".png")
        if old.get(p["slug"]) != key or not os.path.exists(card):
            want.append(p["slug"])
    if not os.path.exists(os.path.join(ROOT, "og-card.png")) or "__site" not in old:
        want.append("__site")
    return want


def audit_stale():
    """Pages the browser audit has no current record for, and whether the
    worker's record is current, from build/claims.py so the plan and the
    audit agree on what current means."""
    import subprocess
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "build", "claims.py"), "--stale"],
                           capture_output=True, text=True, check=True)
        d = json.loads(r.stdout)
        return d.get("pages", 0), bool(d.get("offline"))
    except Exception:
        return 1, True


def negatives_stale():
    """Whether the tests of controls need running: the record is missing, or
    was taken against other code, or lacks a case. From build/negatives.py."""
    import subprocess
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "build", "negatives.py"), "--stale"],
                           capture_output=True, text=True, check=True)
        return bool(json.loads(r.stdout).get("stale"))
    except Exception:
        return True


if __name__ == "__main__":
    todo, cards = stale(), cards_stale()
    audit_pages, audit_offline = audit_stale()
    audit = audit_pages > 0 or audit_offline
    negatives = negatives_stale()
    out = os.environ.get("GITHUB_OUTPUT")
    line = (f"measure={'1' if todo else '0'}\n"
            f"cards={'1' if cards else '0'}\n"
            f"audit={'1' if audit else '0'}\n"
            f"negatives={'1' if negatives else '0'}\n"
            f"needs={'1' if (todo or cards or audit) else '0'}\n"
            f"count={len(todo)}\n")
    if out:
        open(out, "a", encoding="utf-8").write(line)
    sys.stderr.write(f"{len(todo)} page(s) need measuring, "
                     f"{len(cards)} card(s) need drawing, "
                     f"{audit_pages} page(s) need auditing"
                     f"{', the worker too' if audit_offline else ''}; "
                     f"the tests of controls are {'stale' if negatives else 'current'}\n")
    print(line, end="")
