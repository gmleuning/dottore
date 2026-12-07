"""Strict automatic selection of new citations from cand_new.jsonl -> sel.jsonl (to be read and pruned by hand)."""
import json, re, collections, sys
sys.path.insert(0, '../../tools'); import entries
from retrieve import WORK, stems
C = [json.loads(l) for l in open('cand_new.jsonl', encoding='utf-8')]
N = entries.nodes()
EDIT = re.compile(r'\b(reads|footnote|translat|edition|manuscript|Ms\.|Hotho|Griesheim|Lasson|Michelet|cf\.|ibid|p\. ?\d|pp\.|\d{3,}|Werke|W ?\d)\b|\[\d|^\(?[a-z]\)|seems to', re.I)
def ok(x):
    if x['key'] in ('hist', 'esp', 'poem'): return False
    if x['score'] < 0.80 or x['rscore'] < 0.70 or x['sem'] < 0.76: return False
    if EDIT.search(x['en']) or len(x['en']) < 70 or len(x['en']) > 600: return False
    # every head word (not merely its stem) must appear in the English: "Divining" is not "Divine"
    name = re.sub(r'\(.*?\)', '', N[x['nid']]['name']).lower()
    words = [w for w in re.findall(r'[a-z]+', name) if len(w) > 3 and stems(w)]
    en = x['en'].lower()
    return all(re.search(r'\b' + w[:max(4, len(w) - 2)], en) for w in words)
by = collections.defaultdict(list)
for x in C:
    if ok(x): by[x['nid']].append(x)
sel = []
for nid, xs in by.items():
    works = set()
    for x in sorted(xs, key=lambda x: -x['rscore']):
        if WORK[x['key']] in works or len(works) >= 2: continue
        works.add(WORK[x['key']]); sel.append(x)
with open('sel.jsonl', 'w', encoding='utf-8') as o:
    for x in sel: o.write(json.dumps(x, ensure_ascii=False) + '\n')
print(len(sel), 'picks for', len(by), 'entries;', collections.Counter(x['key'] for x in sel))
