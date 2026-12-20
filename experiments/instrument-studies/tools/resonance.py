"""Extract a deterministic playable concordance from the 59f35ed staging snapshot.

python tools/resonance.py /path/to/unpacked/snapshot
Requires Python 3 and lxml. This imports the snapshot's build/atlas.py helper.
"""
import json, re, sys
from pathlib import Path
from lxml import html

sys.dont_write_bytecode = True
source = Path(sys.argv[1])
sys.path.insert(0, str(source/'build'))
import atlas
output = Path(__file__).resolve().parents[1]/'dist/echo/words.js'
terms = ['evidence', 'claim', 'model', 'risk', 'cost', 'test']
works = [
    ('the-delayed-test', 'Learning', 'B4', 71),
    ('brittle-network', 'Bronze Age', 'A4', 69),
    ('predictive-history', 'Forecasts', 'F♯4', 66),
    ('the-trillion-dollar-vintage', 'AI capital', 'E4', 64),
    ('five-shall-paragraphs', 'Auditing', 'D4', 62),
    ('canadian-dcf-cca', 'Tax base', 'B3', 59),
    ('whose-losses-count', 'Ethics', 'A3', 57)
]
pieces = {p['slug']: p for p in json.loads((source/'content/pieces.json').read_text())['pieces']}

def extract(work):
    slug, label, pitch, midi = work
    meta = pieces[slug]
    raw = (source/meta['url']).read_text()
    doc = html.fromstring(atlas._readable(raw))
    paragraphs, count = [], 0
    for p in doc.xpath('//p'):
        if p.xpath('ancestor::svg | ancestor::template | ancestor::button | ancestor::noscript'):
            continue
        # Keep literal text nodes, normalize whitespace and ignore short labels.
        s = ' '.join(p.text_content().split())
        if len(s.split()) < 10:
            continue
        ids = p.xpath('preceding::*[self::h1 or self::h2 or self::h3 or self::h4 or self::h5 or self::h6][@id][1]/@id')
        ident = ids[0] if ids else ''
        if ident:
            assert len(doc.xpath('//*[@id=$ident]',ident=ident)) == 1, ident
        paragraphs.append((s, ident, count))
        count += len(s) + 1
    count -= 1
    occurrences = {}
    for term in terms:
        matches = []
        for i, (s, ident, offset) in enumerate(paragraphs):
            for m in re.finditer(r'\b' + term + r'\b', s, re.I):
                left = max(0, m.start()-82)
                right = min(len(s),m.end()+102)
                if left:
                    left = s.index(' ',left,m.start())+1 if ' ' in s[left:m.start()] else left
                if right < len(s):
                    right = max(m.end(),s.rfind(' ',m.end(),right))
                # Prefer natural sentence boundaries when the excerpt still has context.
                # Sentence punctuation retained at one edge removes the need for an ellipsis.
                edges = [v.end() for v in re.finditer(r'[.!?](?= [A-Z])', s)]
                l_complete, r_complete = left == 0, right == len(s)
                if left:
                    starts = [v+1 for v in edges if left <= v+1 <= m.start()-22]
                    if starts:
                        left, l_complete = starts[0], True
                endings = [v for v in edges if m.end() < v <= right and v-left >= 54]
                if endings:
                    right, r_complete = endings[0], True
                before = ('' if l_complete else '…')+s[left:m.start()]
                after = s[m.end():right]+('' if r_complete else '…')
                assert s[left:right] == before[int(not l_complete):] + m.group() + (after if r_complete else after[:-1])
                matches.append([offset+m.start(), i+1, ident, before,m.group(),after])
        assert len(matches)==len(re.findall(r'\b'+term+r'\b',' '.join(p[0] for p in paragraphs),re.I))
        occurrences[term] = matches
    return dict(title=meta['t'],url=meta['url'],label=label,pitch=pitch,midi=midi,n=count,hits=occurrences)

data = list(map(extract, works))
print('Paragraph characters', sum(d['n'] for d in data))
for term in terms:
    counts = [len(d['hits'][term]) for d in data]
    print(term,counts,sum(counts))
output.write_text('const resonanceWorks = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
