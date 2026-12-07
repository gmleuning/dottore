"""Find the German (Werke) of each English citation in entries/. Writes work/cite/align.jsonl:
{file, k (citation index), en, src, vols, a, b (German sentence span), de, page, score}"""
import glob, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import emb
from common import vols_for

S = [json.loads(l) for l in open(os.path.join(DATA, 'de_sents.jsonl'), encoding='utf-8')]
E = np.load(os.path.join(DATA, 'de_emb.npy')).astype(np.float32)
VOL = {}
for s in S: VOL.setdefault(s['v'], []).append(s['i'])

def en_sents(q):
    parts = re.split(r'(?<=[.!?;:])\s+(?=[A-Z‘“"(])', q)
    return [p for p in parts if len(p) > 3] or [q]

def best_span(sim, m):
    """sim: (m English sentences x n German sentences). Returns (a, b, f) maximizing an F-score of coverage."""
    n = sim.shape[1]; best = (0, 0, -1)
    anchors = set()
    for i in range(m):
        for p in np.argsort(-sim[i])[:8]: anchors.add(int(p))
    colmax = sim.max(0)
    for p in anchors:
        for a in range(max(0, p - m - 1), p + 1):
            for b in range(p, min(n, a + m + 3)):
                w = sim[:, a:b + 1]
                rec = w.max(1).mean(); prec = colmax[a:b + 1].mean()
                f = 2 * rec * prec / (rec + prec)
                if f > best[2]: best = (a, b, f)
    return best

def load_cites():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'entries', '*.txt'))):
        t = open(f, encoding='utf-8').read()
        if 'Citations:' not in t: continue
        lines = t.split('Citations:', 1)[1].split('\n')
        k, q = 0, None
        for l in lines:
            s = l.strip()
            if not s or s.startswith('#'): continue
            if s.startswith('— ') and q is not None:
                out.append({'file': os.path.basename(f), 'k': k, 'en': q, 'src': s[2:]}); k += 1; q = None
            elif s.startswith('DE:'): continue
            elif not l.startswith('    '): q = s
    return out

def main():
    C = load_cites()
    allq = [s for c in C for s in en_sents(c['en'])]
    QE = emb.embed(allq); full = emb.embed([c['en'] for c in C])
    pos = 0; res = []
    for j, c in enumerate(C):
        ss = en_sents(c['en']); qe = QE[pos:pos + len(ss)]; pos += len(ss)
        vols = vols_for(c['src']); idx = np.array([i for v in vols for i in VOL[v]])
        sim = qe @ E[idx].T
        a, b, f = best_span(sim, len(ss))
        de = ' '.join(S[i]['t'] for i in idx[a:b + 1])
        res.append(dict(c, vols=vols, a=int(idx[a]), b=int(idx[b]), de=de, page=S[idx[a]]['p'], v=S[idx[a]]['v'], f=round(float(f), 3)))
    DE = emb.embed([r['de'][:1500] for r in res])
    for r, d, q in zip(res, DE, full): r['score'] = round(float(d @ q), 3)
    with open(os.path.join(DATA, 'align.jsonl'), 'w', encoding='utf-8') as o:
        for r in res: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    sc = np.array([r['score'] for r in res])
    print(len(res), 'citations; score quantiles', np.quantile(sc, [.05, .1, .25, .5, .75]).round(3))

if __name__ == '__main__':
    main()
