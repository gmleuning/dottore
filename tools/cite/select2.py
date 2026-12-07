"""Second, looser round of English-side picks -> sel2.jsonl. German kept only where it matches (score >= 0.75)."""
import json, re, collections, sys
sys.path.insert(0, '../../tools'); import entries
from retrieve import WORK, stems
from select_new import EDIT
C = [json.loads(l) for l in open('cand_new.jsonl', encoding='utf-8')]
S1 = [json.loads(l) for l in open('sel.jsonl', encoding='utf-8')]
NEW = [json.loads(l) for l in open('new.jsonl', encoding='utf-8')]
N = entries.nodes()
seen = {(x['nid'], x['en']) for x in S1}
used_w = collections.defaultdict(set); used_t = {x['en'] for x in NEW}
for x in NEW: used_w[x['nid']].add(WORK[x['key']])
def ok(x):
    if x['key'] in ('hist', 'esp', 'poem') or (x['nid'], x['en']) in seen or x['en'] in used_t: return False
    if x['rscore'] < 0.64 or x['sem'] < 0.72: return False
    if EDIT.search(x['en']) or len(x['en']) < 70 or len(x['en']) > 600 or not x['en'][0].isupper(): return False
    name = re.sub(r'\(.*?\)', '', N[x['nid']]['name']).lower()
    words = [w for w in re.findall(r'[a-z]+', name) if len(w) > 3 and stems(w)]
    en = x['en'].lower(); hit = sum(bool(re.search(r'\b' + w[:max(4, len(w) - 2)], en)) for w in words)
    return hit >= (len(words) if len(words) <= 2 else len(words) - 1)
by = collections.defaultdict(list)
for x in C:
    if ok(x): by[x['nid']].append(x)
sel = []
for nid, xs in by.items():
    works = set(used_w[nid]); n = 0
    for x in sorted(xs, key=lambda x: -(x['rscore'] + 0.1 * (x['score'] >= 0.75))):
        if WORK[x['key']] in works or n >= 2: continue
        works.add(WORK[x['key']]); sel.append(x); n += 1
with open('sel2.jsonl', 'w', encoding='utf-8') as o:
    for x in sel: o.write(json.dumps(x, ensure_ascii=False) + '\n')
print(len(sel), 'picks,', len({x['nid'] for x in sel}), 'entries; with German', sum(x['score'] >= 0.75 for x in sel))
