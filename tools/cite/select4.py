"""Third pass, for entries that still have no new quotation: one English pick per entry at looser thresholds
(rscore >= 0.60, sem >= 0.68, at least one head word) plus the German-only picks not shown before.
Writes sel4.jsonl (English) and gsel4.json (German) for hand review."""
import json, re, collections, sys
sys.path.insert(0, '../../tools'); import entries
from retrieve import WORK, stems
from select_new import EDIT
C = [json.loads(l) for l in open('cand_new.jsonl', encoding='utf-8')]
seen = {(x['nid'], x['en']) for f in ('sel.jsonl', 'sel2.jsonl') for x in map(json.loads, open(f, encoding='utf-8'))}
covered = {json.loads(l)['nid'] for f in ('new.jsonl', 'new2.jsonl', 'new3.jsonl') for l in open(f, encoding='utf-8')}
N = entries.nodes()
def ok(x):
    if x['nid'] in covered or x['key'] in ('hist', 'esp', 'poem') or (x['nid'], x['en']) in seen: return False
    if x['rscore'] < 0.60 or x['sem'] < 0.68: return False
    if EDIT.search(x['en']) or len(x['en']) < 70 or len(x['en']) > 600 or not x['en'][0].isupper(): return False
    name = re.sub(r'\(.*?\)', '', N[x['nid']]['name']).lower()
    words = [w for w in re.findall(r'[a-z]+', name) if len(w) > 3 and stems(w)]
    en = x['en'].lower()
    return not words or any(re.search(r'\b' + w[:max(4, len(w) - 2)], en) for w in words)
by = collections.defaultdict(list)
for x in C:
    if ok(x): by[x['nid']].append(x)
sel = [max(xs, key=lambda x: x['rscore'] + 0.1 * (x['score'] >= 0.75)) for xs in by.values()]
with open('sel4.jsonl', 'w', encoding='utf-8') as o:
    for x in sel: o.write(json.dumps(x, ensure_ascii=False) + '\n')
G = []
for l in open('gcand.jsonl', encoding='utf-8'):
    e = json.loads(l)
    if e['nid'] in covered: continue
    for p in e['picks'][1:]:
        if p['score'] >= 0.56: G.append(dict(p, nid=e['nid'], name=e['name'], g=e['g']))
json.dump(G, open('gsel4.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(sel), 'English picks;', len(G), 'German picks;', len({x['nid'] for x in sel} | {x['nid'] for x in G}), 'entries;',
      len(set(N) - covered), 'entries still without a new quotation')
