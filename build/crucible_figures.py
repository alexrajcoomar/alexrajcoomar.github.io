"""Regenerate the static claim matrices and cockpit index from the authored runs."""
from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MARKS = {"HELD": "+", "NARROWED": "/", "CONTESTED": "?", "UNDETERMINED": "·", "KILLED": "×"}
ROLES = {"LOAD-BEARING": "solid", "SUPPORTING": "open", "COLOR": "cross"}


def records(page):
    claims = {}
    for header, body in re.findall(r'<article class="claim ([^>]*)>(.*?)</article>', page, re.S):
        key = re.search(r'id="(C-\d+)"', header)[1]
        head = body.split('</div>', 1)[0]
        label, fate, tier, role = re.findall(r'>([^<>]+)</span>', head)
        if (key in claims or label != key or f'data-verdict="{fate}"' not in header
                or fate not in MARKS or role not in ROLES or not re.fullmatch(r'E[0-3]', tier)):
            raise ValueError(f"Invalid claim header for {key}")
        claims[key] = fate, tier, role

    meta = dict(re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', page))
    if len(claims) != int(meta['claims filed']):
        raise ValueError("Incomplete docket")
    for column, field in enumerate(('verdicts', 'evidence tiers')):
        expected = {name: int(n) for n, name in re.findall(r'(\d+) ([A-Z0-9]+)', meta[field])}
        if Counter(row[column] for row in claims.values()) != Counter(expected):
            raise ValueError(f"Claims disagree with {field}")
    rests = set(re.findall(r'C-\d+', re.search(r'verdict rests on (.*?)</p>', page)[1]))
    if not rests or rests - claims.keys():
        raise ValueError("Missing basis for the verdict")
    return claims, rests


def matrix(claims, rests):
    counts = Counter(row[0] for row in claims.values())
    out = ['<nav id="matrix" aria-label="Claim matrix">',
           '<div class="register"><a href="#claims">Claim docket</a>'
           '<a href="#graveyard">Graveyard</a></div>', '<div class="tallies">']
    for fate, mark in MARKS.items():
        out.append(f'<span data-fate="{fate}"><b><i aria-hidden="true">{mark}</i> '
                   f'{counts[fate]}</b>{fate.title()}</span>')
    out.extend(['</div>', '<div class="tiles">'])
    for key, (fate, tier, role) in claims.items():
        basis = ' class="basis"' if key in rests else ''
        label = f'{key}, {fate}, {tier}, {role}' + (', verdict basis' if basis else '')
        out.append(f'<a href="#{key}" data-fate="{fate}"{basis} aria-label="{label}" title="{label}">'
                   f'<b><i>{MARKS[fate]}</i> {key}</b><span><em class="{ROLES[role]}"></em> {tier}</span></a>')
    out.extend(['</div>', '<div class="key">'])
    for role, style in ROLES.items():
        if any(row[2] == role for row in claims.values()):
            out.append(f'<span><em class="{style}"></em> {role.capitalize()}</span>')
    out.extend(['<span class="basis">Verdict basis</span><a href="#method">Evidence tiers</a>',
                '</div>', '</nav>'])
    return '\n'.join(out)


def insert(page, name, output):
    start, end = f'<!-- {name} -->', f'<!-- /{name} -->'
    before, middle = page.split(start)
    _, after = middle.split(end)
    return before + start + '\n' + output + '\n' + end + after


def main():
    cockpit = ROOT / "crucible-cockpit.html"
    page = cockpit.read_text()
    table = page.split('<tbody>', 1)[1].split('</tbody>', 1)[0]
    updates = {}
    for row in re.findall('<tr>(.*?)</tr>', table):
        link, _, _, total, verdicts, _ = re.findall(r'<td[^>]*>(.*?)</td>', row)
        url = re.search(r'href="(crucible-run-\w.html)"', link)[1]
        path = ROOT / url
        run = path.read_text()
        claims, rests = records(run)
        counts = Counter(fate.lower() for fate, _, _ in claims.values())
        for n, fate in re.findall(r'(\d+) (\w+)', verdicts.split('<!-- strip -->')[0]):
            if counts[fate] != int(n):
                raise ValueError(f"{url} disagrees with cockpit on {fate}")
        if len(claims) != int(total):
            raise ValueError(f"{url} disagrees with cockpit on total")
        updates[path] = insert(run, 'matrix', matrix(claims, rests))
        bars = ''.join(f'<i data-fate="{fate}" title="{key} {fate}"></i>'
                       for key, (fate, _, _) in claims.items())
        strip = f'<span class="strip" aria-hidden="true">{bars}</span>'
        page = page.replace(row, insert(row, 'strip', strip).replace('\n', ''))
    updates[cockpit] = page
    for path, result in updates.items():
        if path.read_text() != result:
            path.write_text(result)


if __name__ == "__main__":
    main()
