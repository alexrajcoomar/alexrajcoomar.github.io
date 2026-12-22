# -*- coding: utf-8 -*-
"""Em dashes out of the prose of the pieces, by rule.

The site's rule is that no em dash stands in the prose of any page except
the six declared records (check 23). The pieces the last pass touched were
converted then; this converts the rest the same way, and prints what it
did per file so the ledger can carry it.

The rules, applied to each text node of the document in turn, never inside
script, style, pre, code or textarea, never inside a tag, and never to
a dash that stands alone as a cell or a chip (a dash inside quotation marks
is converted like any other: the quoted words do not move):

  - a dash between two digits becomes an en dash (2019–2020);
  - a pair of dashes setting off a phrase in one text node becomes a pair
    of commas, or parentheses when the phrase itself carries a comma or
    opens with a figure;
  - a single dash becomes a colon inside a heading, a table head, a
    caption or a summary, and otherwise a colon before a capital letter, a
    digit, a currency sign, a quotation mark or an opening bracket, and a
    comma before anything else;
  - a dash with nothing after it in its node is dropped with the space
    before it.

No word moves: the invariance check compares sentences with their
punctuation removed, so a converted page holds its record; a dash that was
set tight between two words becomes a comma and a space, which the word
count sees as one word more, so converted pieces are measured again.

The same rule reaches two places the first pass did not look. A dash
written as an entity (&mdash;, &#8212;, &#x2014;) in a text node is a dash
in the prose like any other. And a page's scripts write prose too: a string
literal in a script that carries a dash in its text (outside any tag it
builds, and not a dash standing alone as a nil cell) puts that dash on the
page as surely as the markup does. Those are converted by the same rules,
with one addition: a dash that ends its literal is followed by whatever the
script joins on next, so it becomes a colon and keeps its spacing. Comments
and regular expressions in scripts are not prose and are left alone.

usage: python3 build/emdash.py --dry [files...]     report only
       python3 build/emdash.py --write [files...]   convert, print a summary
       (no files: every listed piece that is not a declared record)
"""
import json, os, re, sys

from remember import remember

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASH = "—"
EN = "–"
SKIP = {"script", "style", "pre", "code", "textarea", "noscript"}
COLON_CTX = {"h1", "h2", "h3", "h4", "h5", "h6", "th", "caption", "summary", "figcaption", "dt"}
TOKEN = re.compile(r"(<script\b.*?</script\s*>|<style\b.*?</style\s*>|<textarea\b.*?</textarea\s*>|<!--.*?-->|<[^>]+>)", re.S | re.I)
OPAQUE = re.compile(r"<(script|style|textarea)\b", re.I)
TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9-]*)")
CURRENCY = "$€£¥"
OPENERS = "\"“‘'([‘"
# a dash written as an entity in markup, or as an entity or escape in a
# script's string literal
ENTITY = re.compile(r"&(?:mdash|#8212|#x2014);", re.I)
SCRIPT_DASH = re.compile(r"—|\\u2014|\\u\{2014\}|&(?:mdash|#8212|#x2014);", re.I)
SCRIPT_BLOCK = re.compile(r"(<script\b([^>]*)>)(.*?)(</script\s*>)", re.S | re.I)
DATA_TYPE = re.compile(r"""\btype\s*=\s*["']?(?!["'])(?!(?:text/javascript|module|application/javascript)\b)""", re.I)
LIT_TAG = re.compile(r"(<[^>]*>)")
REGEX_PREV = set("(,=:[!&|?{};+-*%<>~^")


def declared_records():
    try:
        d = json.load(open(os.path.join(ROOT, "content", "declared.json"), encoding="utf-8"))
        return set(d.get("records") or [])
    except Exception:
        return set()


def _inside_quote(text, i):
    """Whether position i sits inside an open quotation in this node."""
    before = text[:i]
    return (before.count("“") - before.count("”")) > 0 or (before.count('"') % 2 == 1)


def convert_text(text, ctx, stats):
    """One text node. Returns the converted text."""
    if DASH not in text:
        return text
    # a dash standing alone: a nil cell, a verdict chip, a placeholder
    if text.strip("  \t\n") == DASH:
        stats["kept alone"] += 1
        return text
    out = text
    # digits either side: an en dash
    def en(m):
        stats["en dash"] += 1
        return m.group(1) + EN + m.group(2)
    out = re.sub(r"(\d)\s?%s\s?(\d)" % DASH, en, out)
    if DASH not in out:
        return out
    # a pair setting off a phrase, when neither dash is in a quotation and no
    # sentence end lies between them
    def pair(m):
        phrase = m.group(2).strip()
        lead, trail = m.group(1), m.group(3)
        if "," in phrase or (phrase and (phrase[0].isdigit() or phrase[0] in CURRENCY)):
            stats["parentheses"] += 1
            return lead.rstrip() + " (" + phrase + ")" + (trail if trail.startswith((",", ".", ";", ":", "?", "!")) else " " + trail.lstrip())
        stats["commas"] += 1
        return lead.rstrip() + ", " + phrase + ", " + trail.lstrip()
    out = re.sub(r"([^%s]*?)\s?%s\s?([^%s.!?]+?)\s?%s\s?(.*)" % (DASH, DASH, DASH, DASH), pair, out, count=0) if out.count(DASH) >= 2 else out
    # singles
    def single(m):
        lead, rest = m.group(1), m.group(2)
        nxt = rest.lstrip()
        if not nxt:
            stats["dropped at end"] += 1
            return lead.rstrip()
        if ctx & COLON_CTX:
            stats["colon in a heading"] += 1
            return lead.rstrip() + ": " + nxt
        if nxt[0].isupper() or nxt[0].isdigit() or nxt[0] in CURRENCY or nxt[0] in OPENERS:
            stats["colon"] += 1
            return lead.rstrip() + ": " + nxt
        stats["comma"] += 1
        return lead.rstrip() + ", " + nxt
    out2 = out
    out = re.sub(r"([^%s]*?)\s?%s\s?([^%s]*)" % (DASH, DASH, DASH), single, out2)
    return out


def convert_html(raw):
    stats = {k: 0 for k in ("en dash", "commas", "parentheses", "colon", "colon in a heading", "comma",
                            "dropped at end", "kept alone", "kept in code")}
    parts = TOKEN.split(raw)
    stack = []
    in_head = False
    for i, part in enumerate(parts):
        if i % 2 == 1:
            if part.startswith("<!--"):
                continue
            if OPAQUE.match(part):
                stats["kept in code"] += part.count(DASH)
                continue
            m = TAG.match(part)
            if not m:
                continue
            closing, name = m.group(1) == "/", m.group(2).lower()
            if name == "head":
                in_head = not closing
            if closing:
                if name in stack:
                    while stack and stack.pop() != name:
                        pass
            elif not part.endswith("/>") and name not in ("br", "hr", "img", "input", "meta", "link", "wbr", "source", "col"):
                stack.append(name)
            continue
        if DASH not in part and not ENTITY.search(part):
            continue
        if in_head or (set(stack) & SKIP):
            stats["kept in code"] += part.count(DASH)
            continue
        norm = ENTITY.sub(DASH, part)
        if norm.strip("  \t\n") == DASH:
            stats["kept alone"] += 1
            continue
        parts[i] = convert_text(norm, set(stack), stats)
    return "".join(parts), stats


@remember
def prose_dashes(raw):
    """How many em dashes stand in a page's prose: in text nodes outside
    script, style, textarea, pre, code and the head, not counting a dash
    that stands alone as a cell or a chip. Returns (prose, alone, code)."""
    parts = TOKEN.split(raw)
    stack, in_head = [], False
    prose = alone = code = 0
    for i, part in enumerate(parts):
        if i % 2 == 1:
            if part.startswith("<!--"):
                continue
            if OPAQUE.match(part):
                code += part.count(DASH)
                continue
            m = TAG.match(part)
            if not m:
                continue
            closing, name = m.group(1) == "/", m.group(2).lower()
            if name == "head":
                in_head = not closing
            if closing:
                if name in stack:
                    while stack and stack.pop() != name:
                        pass
            elif not part.endswith("/>") and name not in ("br", "hr", "img", "input", "meta", "link", "wbr", "source", "col"):
                stack.append(name)
            continue
        c = part.count(DASH) + len(ENTITY.findall(part))
        if not c:
            continue
        if in_head or (set(stack) & SKIP):
            code += c
        elif ENTITY.sub(DASH, part).strip("  \t\n") == DASH:
            alone += 1
        else:
            prose += c
    return prose, alone, code


def js_literals(src):
    """The string literals of a script, as (start, end) spans of their bodies,
    with comments and regular expressions passed over. A slash opens a regular
    expression where an operand is expected: at the start, after an operator
    or an opening bracket, or after one of the keywords that take one."""
    i, n, prev, word = 0, len(src), "", ""
    while i < n:
        c = src[i]
        if c == "/" and src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == "/" and (prev == "" or prev in REGEX_PREV or word in ("return", "typeof", "case", "in", "of", "void", "yield")):
            j, cls = i + 1, False
            while j < n and src[j] != "\n":
                d = src[j]
                if d == "\\":
                    j += 2
                    continue
                if d == "[":
                    cls = True
                elif d == "]":
                    cls = False
                elif d == "/" and not cls:
                    break
                j += 1
            i, prev, word = j + 1, "r", ""
            continue
        if c in "\"'`":
            j = i + 1
            while j < n:
                d = src[j]
                if d == "\\":
                    j += 2
                    continue
                if d == c or (c != "`" and d == "\n"):
                    break
                j += 1
            yield i + 1, min(j, n)
            i, prev, word = j + 1, "s", ""
            continue
        if c.isalnum() or c in "_$":
            word = (word + c) if (prev and (prev.isalnum() or prev in "_$")) else c
            prev = c
        elif not c.isspace():
            prev, word = c, ""
        i += 1


def _script_bodies(raw):
    """(start, end) of each script body that runs: data blocks (JSON, templates
    of another type) are not code and carry no prose the rule reads."""
    for m in SCRIPT_BLOCK.finditer(raw):
        if DATA_TYPE.search(m.group(2)):
            continue
        yield m.start(3), m.end(3)


def _lit_prose(lit):
    """The text segments of a literal, between the tags it builds, that carry
    a dash in prose rather than a dash standing alone."""
    out = []
    for seg in LIT_TAG.split(lit):
        if not seg or seg.startswith("<"):
            continue
        norm = SCRIPT_DASH.sub(DASH, seg)
        if DASH not in norm or norm == DASH:
            continue
        out.append(seg)
    return out


def script_dashes(raw):
    """The dashes a page's scripts write into its prose, as the text segments
    that carry them."""
    hits = []
    for a, b in _script_bodies(raw):
        src = raw[a:b]
        for x, y in js_literals(src):
            lit = src[x:y]
            if SCRIPT_DASH.search(lit):
                hits.extend(_lit_prose(lit))
    return hits


# words a tag carries: a label a screen reader speaks, a tip a pointer opens
LABEL = re.compile(r"""\b((?:aria-[a-z]+|alt|title|placeholder|data-[\w-]+)\s*=\s*)("[^"]*"|'[^']*')""", re.I)


def _label_dash(value):
    norm = ENTITY.sub(DASH, value[1:-1])
    return norm if DASH in norm and norm.strip() != DASH else None


@remember
def label_dashes(raw):
    """How many labels and tips carry an em dash, a dash standing alone aside."""
    n = 0
    for tag in TOKEN.findall(raw):
        if DASH in tag or ENTITY.search(tag):
            if not tag.startswith("<!--") and not OPAQUE.match(tag):
                n += sum(1 for m in LABEL.finditer(tag) if _label_dash(m.group(2)))
    return n


def convert_labels(raw, stats):
    """The labels and tips by the rule for prose."""
    def one(m):
        norm = _label_dash(m.group(2))
        return m.group(0) if norm is None else m.group(1) + m.group(2)[0] + convert_text(norm, set(), stats) + m.group(2)[0]
    parts = TOKEN.split(raw)
    for i in range(1, len(parts), 2):
        if not parts[i].startswith("<!--") and not OPAQUE.match(parts[i]):
            parts[i] = LABEL.sub(one, parts[i])
    return "".join(parts)


# what a style sheet prints: the strings of a content declaration and of a
# custom property, which a content declaration may read. A dash written there
# as an escape is in no file as a dash and still reaches the reader.
CSS_ESCAPE = re.compile(r"\\([0-9a-fA-F]{1,6})[ \t\n]?")
CSS_STRING = r"""(?:"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')"""
CSS_VALUE = re.compile(r"(?<![-\w])(?:content|--[\w-]+)[ \t]*:[ \t]*((?:" + CSS_STRING
                       + r"|[\w-]+\((?:" + CSS_STRING + r"|[^()\n\"'])*\)|[\w./#%-]+|[ \t,])+)")


def css_dashes(css):
    """The strings of a style sheet that would print an em dash."""
    def char(m):
        n = int(m.group(1), 16)
        return chr(n) if 0 < n <= 0x10FFFF else m.group(0)
    out = []
    for m in CSS_VALUE.finditer(re.sub(r"/\*.*?\*/", " ", css, flags=re.S)):
        for quoted in re.findall(CSS_STRING, m.group(1)):
            if DASH in ENTITY.sub(DASH, CSS_ESCAPE.sub(char, quoted[1:-1])):
                out.append(quoted)
    return out


def _convert_lit_text(seg, stats):
    norm = SCRIPT_DASH.sub(DASH, seg)
    if DASH not in norm or norm == DASH:
        return seg
    def en(m):
        stats["en dash"] += 1
        return m.group(1) + EN + m.group(2)
    norm = re.sub(r"(\d)\s?%s\s?(\d)" % DASH, en, norm)
    # a dash that ends the literal: the script joins something on next
    def tail(m):
        stats["colon"] += 1
        return ":" + m.group(1)
    norm = re.sub(r"\s*%s(\s*)$" % DASH, tail, norm)
    if DASH in norm:
        norm = convert_text(norm, set(), stats)
    return norm


def convert_scripts(raw, stats=None):
    """Convert the dashes a page's scripts write into prose. Returns the new
    page and the stats."""
    if stats is None:
        stats = {k: 0 for k in ("en dash", "commas", "parentheses", "colon", "colon in a heading", "comma",
                                "dropped at end", "kept alone", "kept in code")}
    out, last = [], 0
    for a, b in _script_bodies(raw):
        src = raw[a:b]
        spans = [(x, y) for x, y in js_literals(src) if SCRIPT_DASH.search(src[x:y])]
        if not spans:
            continue
        pieces, at = [], 0
        for x, y in spans:
            lit = src[x:y]
            parts = LIT_TAG.split(lit)
            parts = [p if (not p or p.startswith("<")) else _convert_lit_text(p, stats) for p in parts]
            pieces.append(src[at:x]); pieces.append("".join(parts)); at = y
        pieces.append(src[at:])
        out.append(raw[last:a]); out.append("".join(pieces)); last = b
    out.append(raw[last:])
    return "".join(out), stats


def main(argv):
    write = "--write" in argv
    files = [a for i, a in enumerate(argv) if not a.startswith("--") and not (i and argv[i - 1] == "--json")]
    if not files:
        content = json.load(open(os.path.join(ROOT, "content", "pieces.json"), encoding="utf-8"))
        records = declared_records()
        files = [p["url"] for p in content["pieces"] if p["url"] not in records]
    summary = {}
    total_before = total_after = 0
    for f in files:
        path = os.path.join(ROOT, f)
        raw = open(path, encoding="utf-8").read()
        new, stats = convert_html(raw)
        new, stats = convert_scripts(new, stats)
        changed = sum(v for k, v in stats.items() if not k.startswith("kept"))
        if changed == 0 and new == raw:
            continue
        summary[f] = stats
        total_before += raw.count(DASH); total_after += new.count(DASH)
        if write and new != raw:
            open(path, "w", encoding="utf-8").write(new)
        print("%-46s replaced %3d  (%s)  kept %d" % (f, changed,
              ", ".join("%s %d" % (k, v) for k, v in stats.items() if v and not k.startswith("kept")),
              sum(v for k, v in stats.items() if k.startswith("kept"))))
    print("%d files; em dashes %d before, %d after%s" % (len(summary), total_before, total_after, "" if write else " (dry run, nothing written)"))
    if "--json" in argv:
        json.dump(summary, open(argv[argv.index("--json") + 1], "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
