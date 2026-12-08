"""Per-entry quotation targets, by how much the texts say about the concept: the number of Werke sentences in which the
German head is the subject of a statement close in meaning to the entry (cosine >= 0.55), plus the same over the
English translations. Rich concepts (Begriff, Geist) get up to 10; thin ones keep 2-3. Writes targets.json."""
import json, os, re, sys, csv, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import entries, emb
from tgen import patterns, COPULA, S, DE, ES, EN
from egen import pattern as epattern, COP, ok as eok
from common import MODERN
ENT = entries.load()
names = {r['node_id']: r['name'] for r in csv.DictReader(open(os.path.join(HERE, '..', '..', 'data', 'hegel_nodes.csv'), encoding='utf-8-sig'))}
texts = [x['t'] for x in S]; BIG = '\n'.join(texts); starts = np.cumsum([0] + [len(t) + 1 for t in texts[:-1]])
eidx = [i for i, x in enumerate(ES) if x['k'] in MODERN and x['k'] not in ('esp', 'poem') and eok(x['t'])]
nids = list(ENT)
Q = dict(zip(nids, emb.embed([f"{names.get(n, '')} ({ENT[n].get('G', '')}): {ENT[n].get('HGloss') or ENT[n].get('Gloss', '')} {ENT[n].get('Def', '')}"[:1000] for n in nids])))
out = {}
for n in nids:
    g = 0
    pats = [p for p, k in patterns(ENT[n].get('G', '')) if k == 'phrase']
    if pats:
        js = {int(np.searchsorted(starts, m.start(), 'right')) - 1 for m in pats[0].finditer(BIG)}
        for j in js:
            t = texts[j]; mm = pats[0].search(t)
            if mm and mm.start() <= 25 and COPULA.search(t[mm.end():mm.end() + 60]) and float(DE[j] @ Q[n]) >= 0.55: g += 1
    e = 0; ep = epattern(names.get(n, ''))
    if ep:
        for i in eidx:
            mm = ep.match(ES[i]['t'])
            if mm and COP.search(ES[i]['t'][mm.end():mm.end() + 40]) and float(EN[i] @ Q[n]) >= 0.55: e += 1
    out[n] = {'g': g, 'e': e}
json.dump(out, open(os.path.join(DATA, 'richness.json'), 'w'))
print('done', sum(1 for v in out.values() if v['g'] + v['e'] == 0), 'entries with no hits')
