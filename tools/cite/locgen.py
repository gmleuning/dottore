"""Further textual locations for the Texts list: § of the Encyclopaedia and the Philosophy of Right (and ¶ of the
Phenomenology, through its aligned English) where the entry's German head stands as the subject of a statement that is
close in meaning to the entry. Writes locs.jsonl: {nid, work, loc, score, de}."""
import json, os, re, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import entries, emb
from tgen import patterns, COPULA, S, DE, ES
MAXADD = int(os.environ.get('MAXADD', 3)); MINCOS = float(os.environ.get('MINCOS', 0.55))
WORK = {7: 'The Philosophy of Right', 8: 'The Encyclopaedia Logic', 9: 'The Philosophy of Nature', 10: 'The Philosophy of Mind',
        3: 'The Phenomenology of Spirit'}

def present(locs):
    """numbers already listed for a work, ranges expanded"""
    have = set()
    for l in locs:
        for a, b in re.findall(r'(\d+)(?:\s*[–-]\s*(\d+))?', l):
            have.update(range(int(a), int(b or a) + 1))
    return have

def main():
    ENT = entries.load()
    phen = {}
    p = os.path.join(DATA, 'docmap_phen.npy')
    m = np.load(p); s = np.load(os.path.join(DATA, 'docsim_phen.npy'))
    for es, de, sim in zip(m[0].tolist(), m[1].tolist(), s.tolist()):
        if sim >= 0.68 and ES[es]['n']: phen[de] = ES[es]['n']
    texts = [x['t'] for x in S]
    idx = [j for j, x in enumerate(S) if x['v'] in WORK]
    sub = [texts[j] for j in idx]
    BIG = '\n'.join(sub); starts = np.cumsum([0] + [len(t) + 1 for t in sub[:-1]])
    nids = [n for n, e in ENT.items() if e.get('G')]
    Q = dict(zip(nids, emb.embed([f"{ENT[n]['G']}: {ENT[n].get('HGloss') or ENT[n].get('Gloss', '')} {ENT[n].get('Def', '')}"[:1000] for n in nids])))
    out = []
    for nid in nids:
        e = ENT[nid]
        works = collections.defaultdict(list); cur = None
        for l in (e.get('Texts') or '').split('\n'):
            if not l.strip(): continue
            if l.startswith(entries.SUB): works[cur].append(l.strip())
            else: cur = l.strip(); works[cur]
        pats = [pt for pt, kind in patterns(e['G']) if kind == 'phrase']
        if not pats: continue
        best = {}
        for m_ in pats[0].finditer(BIG):
            k = int(np.searchsorted(starts, m_.start(), 'right')) - 1; j = idx[k]; t = texts[j]
            mm = pats[0].search(t)
            if not mm or mm.start() > 25 or not COPULA.search(t[mm.end():mm.end() + 60]): continue
            v = S[j]['v']
            num = phen.get(j) if v == 3 else S[j]['s']
            if not num or not re.fullmatch(r'\d+', str(num)): continue
            cos = float(DE[j] @ Q[nid])
            if cos < MINCOS: continue
            key = (v, int(num))
            if cos > best.get(key, (0,))[0]: best[key] = (cos, j)
        added = 0
        for (v, num), (cos, j) in sorted(best.items(), key=lambda x: -x[1][0]):
            if added >= MAXADD: break
            w = WORK[v]; sign = '¶' if v == 3 else '§'
            if num in present(works.get(w, [])): continue
            out.append({'nid': nid, 'work': w, 'loc': f'{sign}{num}', 'score': round(cos, 3), 'de': texts[j][:160]})
            works[w].append(f'{sign}{num}'); added += 1
    with open(os.path.join(DATA, 'locs.jsonl'), 'w', encoding='utf-8') as o:
        for r in out: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(out), 'locations for', len({r['nid'] for r in out}), 'entries', collections.Counter(r['work'] for r in out))

if __name__ == '__main__':
    main()
