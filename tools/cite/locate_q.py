"""Third pass: find each quotation in the English translation it was taken from, read its German off the document
alignment (docalign), refine locally, and keep the better of this and align2. Writes align3.jsonl."""
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import emb
from align import S, E, en_sents, best_span
from align2 import trim
from common import vols_for

ES = [json.loads(l) for l in open(os.path.join(DATA, 'en_sents.jsonl'), encoding='utf-8')]
EN = np.load(os.path.join(DATA, 'en_emb.npy')).astype(np.float32)

def keys_for(src):
    v = vols_for(src)
    if '¶' in src and 'Phenomenology' in src: return ['phen']
    if 'Science of Logic' in src: return ['sol']
    if 'Aesthetics' in src: return ['aes1', 'aes2']
    if 'History of Philosophy' in src: return ['hb1', 'hb2', 'hb3']
    if 'Philosophy of Religion' in src: return ['rel1', 'rel2', 'rel3']
    if 'Philosophy of History' in src: return ['hist']
    if 'Philosophy of Right' in src: return ['right']
    if v == [8]: return ['enl']
    if v == [9]: return ['nat']
    if v == [10]: return ['mind']
    return []

def norm(t): return re.sub(r'[^a-z]+', ' ', t.lower()).strip()
TXT = {}
def text_index(key):
    """normalized text of a translation and the English sentence index at each character"""
    if key not in TXT:
        parts, owners, pos = [], [], 0
        for s in ES:
            if s['k'] != key: continue
            n = norm(s['t']) + ' '; parts.append(n); owners.append((pos, s['i'])); pos += len(n)
        TXT[key] = (''.join(parts), owners)
    return TXT[key]

def find_text(key, quote):
    t, owners = text_index(key); q = norm(quote).split()
    for a, b in [(0, 8), (len(q) // 2 - 4, len(q) // 2 + 4), (-8, None)]:
        frag = ' '.join(q[max(0, a) if a >= 0 else a:b])
        if len(frag) < 25: continue
        k = t.find(frag)
        if k >= 0:
            import bisect
            j = bisect.bisect_right([o[0] for o in owners], k) - 1
            k2 = t.find(' '.join(q[-6:]), k)
            j2 = bisect.bisect_right([o[0] for o in owners], k2) - 1 if k2 >= 0 and k2 - k < 3 * len(quote) else j
            return owners[j][1], owners[max(j, j2)][1]
    return None

MAPS = {}
def docmap(key):
    if key not in MAPS:
        p = os.path.join(DATA, f'docmap_{key}.npy')
        if not os.path.exists(p): MAPS[key] = None
        else:
            m = np.load(p); MAPS[key] = (m[0], m[1], np.load(os.path.join(DATA, f'docsim_{key}.npy')))
    return MAPS[key]

def main():
    R = [json.loads(l) for l in open(os.path.join(DATA, 'align2.jsonl'), encoding='utf-8')]
    full = emb.embed([r['en'] for r in R])
    out = []
    for j, r in enumerate(R):
        r = dict(r); r['how'] = 'align2'
        ss = en_sents(r['en']); qe = emb.embed(ss)
        best = None
        for key in keys_for(r['src']):
            dm = docmap(key)
            if dm is None: continue
            ien, gde, dsim = dm
            sim = qe @ EN[ien].T
            pos = sim.argmax(1); top = sim.max(1)
            if top.max() < 0.8:
                hit = find_text(key, r['en'])
                if not hit: continue
                where = {int(x): k for k, x in enumerate(ien)}
                if hit[0] not in where: continue
                lo, hi = where[hit[0]], where.get(hit[1], where[hit[0]])
                if best is None or 0.95 > best[0]: best = (0.95, key, lo, hi, gde, dsim)
                continue
            good = pos[top >= max(0.8, top.max() - 0.1)]
            lo, hi = int(good.min()), int(good.max())
            if hi - lo > 3 * len(ss) + 5: lo = hi = int(pos[top.argmax()])
            if best is None or top.max() > best[0]: best = (float(top.max()), key, lo, hi, gde, dsim)
        if best:
            cos, key, lo, hi, gde, dsim = best
            js = gde[max(0, lo - 1):hi + 2]
            a0, b0 = int(js.min()) - 3, int(js.max()) + 3
            vols = {S[int(x)]['v'] for x in js}
            idx = np.array([i for i in range(max(0, a0), min(len(S), b0 + 1)) if S[i]['v'] in vols])
            a, b, f = best_span(qe @ E[idx].T, len(ss))
            de = ' '.join(S[i]['t'] for i in idx[a:b + 1])
            sc = float(emb.embed([de[:1500]])[0] @ full[j])
            r['loc'] = {'key': key, 'cos': round(cos, 3), 'en_i': int(lo), 'map_sim': round(float(dsim[lo:hi + 1].mean()), 3)}
            if sc >= r['score'] - 0.05 or r['a'] == int(idx[a]):
                r.update(a=int(idx[a]), b=int(idx[b]), de_full=de, page=S[idx[a]]['p'], v=S[idx[a]]['v'], score=round(sc, 3), how='doc')
                r['de'], r['trimmed'] = trim(r['en'], de, full[j])
                r.pop('score_trim', None)
                if r['trimmed']: r['score_trim'] = round(float(emb.embed([r['de']])[0] @ full[j]), 3)
                r['para'] = S[r['a']]['s']; r['part'] = S[r['a']]['z']
        out.append(r)
    with open(os.path.join(DATA, 'align3.jsonl'), 'w', encoding='utf-8') as o:
        for r in out: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    sc = np.array([max(r['score'], r.get('score_trim', 0)) for r in out])
    print(len(out), 'quantiles', np.quantile(sc, [.05, .1, .25, .5]).round(3), 'located', sum('loc' in r for r in out),
          'by doc', sum(r['how'] == 'doc' for r in out))

if __name__ == '__main__':
    main()
