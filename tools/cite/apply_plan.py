"""Write a citation plan into entries/.
plan.json: {nid: {"cites": [[en, src, de, de_src], ...], "texts_add": [[work, location], ...]}}
"cites" replaces the entry's Citations (in that order); de/de_src may be "". texts_add is merged into Texts."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import entries
from entries import CITE, DE, SUB

def cites_field(cites):
    out = []
    for en, src, de, dsrc in cites:
        out.append(en.strip())
        if src: out.append(CITE + src.strip())
        if de:
            out.append(DE + de.strip())
            if dsrc: out.append(CITE + dsrc.strip())
    return '\n'.join(out)

def merge_texts(texts, add):
    works = []                      # [[title, [locs]]]
    for l in (texts or '').split('\n'):
        if not l.strip(): continue
        if l.startswith(SUB) and works: works[-1][1].append(l[len(SUB):])
        else: works.append([l.strip(), []])
    for w, loc in add:
        for ww in works:
            if ww[0] == w:
                if loc and loc not in ww[1]: ww[1].append(loc)
                break
        else: works.append([w, [loc] if loc else []])
    for ww in works:                # a list of bare § or ¶ numbers is kept in order
        if ww[1] and all(re.match(r'^[§¶]+\s?\d+', l) for l in ww[1]):
            ww[1].sort(key=lambda l: int(re.search(r'\d+', l).group()))
    return '\n'.join(x for w, ls in works for x in [w] + [SUB + l for l in ls])

def remove_texts(texts, rm, cites):
    """Drop locations a removed quote had added; a work left with no location goes too, unless a kept citation names it."""
    works = []
    for l in (texts or '').split('\n'):
        if not l.strip(): continue
        if l.startswith(SUB) and works: works[-1][1].append(l[len(SUB):])
        else: works.append([l.strip(), []])
    cited = ' '.join(c[1] for c in cites or [])
    for w, loc in rm:
        for ww in works:
            if ww[0] == w and loc and loc in ww[1] and loc not in cited: ww[1].remove(loc)
    gone = {w for w, loc in rm}
    works = [ww for ww in works if ww[1] or ww[0] not in gone or ww[0].split(' (')[0] in cited]
    return '\n'.join(x for w, ls in works for x in [w] + [SUB + l for l in ls])

def main(path):
    plan = json.load(open(path, encoding='utf-8'))
    E = entries.load(); changed = []
    for nid, p in plan.items():
        e = E[nid]
        if p.get('cites') is not None: e['Citations'] = cites_field(p['cites'])
        if p.get('texts_add'): e['Texts'] = merge_texts(e.get('Texts', ''), p['texts_add'])
        if p.get('texts_remove'): e['Texts'] = remove_texts(e.get('Texts', ''), p['texts_remove'], p.get('cites'))
        changed.append(nid)
    bad = entries.check({n: E[n] for n in changed})
    if bad: sys.exit(f'would not round-trip: {bad[:10]}')
    print(entries.save(E, only=changed), 'files changed')

if __name__ == '__main__':
    main(sys.argv[1])
