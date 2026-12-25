"""Regenerate the static claim matrices and cockpit index from the authored runs."""
from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MARKS = {"HELD": "+", "NARROWED": "/", "CONTESTED": "?", "UNDETERMINED": "·", "KILLED": "×"}
ROLES = {"LOAD-BEARING": "solid", "SUPPORTING": "open", "COLOR": "cross"}


def records(page, add_up=True):
    """The claims a run page files and the ones its verdict rests on. With
    add_up, a page whose cards disagree with its own totals is refused; the
    home page reads the cards without it, so that the disagreement is named
    by check 55 instead of stopping the build before its checks."""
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
    if add_up and len(claims) != int(meta['claims filed']):
        raise ValueError("Incomplete docket")
    for column, field in enumerate(('verdicts', 'evidence tiers')):
        expected = {name: int(n) for n, name in re.findall(r'(\d+) ([A-Z0-9]+)', meta[field])}
        if add_up and Counter(row[column] for row in claims.values()) != Counter(expected):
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


def runs(root=ROOT):
    """The cockpit and the run pages its table links, in the table's order."""
    page = (root / "crucible-cockpit.html").read_text()
    table = page.split('<tbody>', 1)[1].split('</tbody>', 1)[0]
    return ["crucible-cockpit.html"] + re.findall(r'href="(crucible-run-\w.html)"', table)


def render(root=ROOT):
    """Every page the matrices and strips live in, as the claim cards produce
    them, with a tally. Raises ValueError, naming the page, when a run's cards
    disagree with its own totals or with the cockpit."""
    cockpit = root / "crucible-cockpit.html"
    page = cockpit.read_text()
    table = page.split('<tbody>', 1)[1].split('</tbody>', 1)[0]
    updates = {}
    tally = {"runs": 0, "claims": 0, "basis": 0}
    for row in re.findall('<tr>(.*?)</tr>', table):
        link, _, _, total, verdicts, _ = re.findall(r'<td[^>]*>(.*?)</td>', row)
        url = re.search(r'href="(crucible-run-\w.html)"', link)[1]
        path = root / url
        run = path.read_text()
        try:
            claims, rests = records(run)
        except ValueError as e:
            raise ValueError(f"{url}: {e}") from None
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
        tally["runs"] += 1
        tally["claims"] += len(claims)
        tally["basis"] += len(rests)
    # the strips' key, in the words the run pages set beside their own totals
    names = ''.join(f'<span data-fate="{fate}"><i></i>{fate.capitalize()}</span>' for fate in MARKS)
    page = re.sub(r'(?:<!--__key-->.*?<!--/__key-->\n)?(<div class="cm-tblwrap run-index">)',
                  lambda m: f'<!--__key--><p class="strip-key">{names}</p><!--/__key-->\n{m[1]}', page, count=1, flags=re.S)
    updates[cockpit] = page
    return updates, tally


def stale(root=ROOT):
    """What check 55 asks: do the pages carry what their claim cards produce?
    Returns the problems, each opening with the page it names, and the tally."""
    try:
        updates, tally = render(root)
    except ValueError as e:
        return [str(e)], {}
    return [f"{path.name}: its claim matrix or strips differ from what the claim cards produce; "
            "run python3 build/crucible_figures.py"
            for path, result in updates.items() if path.read_text() != result], tally


def main():
    updates, _ = render()
    for path, result in updates.items():
        if path.read_text() != result:
            path.write_text(result)


if __name__ == "__main__":
    main()
