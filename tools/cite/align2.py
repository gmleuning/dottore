"""Second pass over align.jsonl: constrain each quotation's German by its § (Encyclopedia, Right), by ¶ interpolation
(Phenomenology) or by the order of the system (lecture series, Logic), then trim long German to the clauses quoted.
Writes align2.jsonl."""
import json, os, re, sys, bisect
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import emb
from align import S, E, VOL, en_sents, best_span

CONF = 0.80

def kind(src):
    if re.match(r'(Encyclop\w+|The Philosophy of Right|The Berlin Phenomenology) §\d+', src): return 'para'
    if 'Phenomenology of Spirit ¶' in src: return 'phen'
    return 'order'

def clauses(text):
    parts = re.split(r'(?<=[;:])\s+|\s+[–-]\s+|(?<=,)\s+(?=(?:und|aber|denn|so|indem|weil|daß|dass|wenn|als|da|welche[rsnm]?|der|die|das|wie|wo|ob|sondern|oder|nicht|doch)\b)', text)
    return [p for p in parts if p.strip()]

def trim(en, de, en_vec):
    if len(de) <= 1.7 * len(en) + 60: return de, False
    cl = clauses(de)
    if len(cl) < 2: return de, False
    wins = []
    for a in range(len(cl)):
        for b in range(a, min(len(cl), a + 8)):
            w = ' '.join(cl[a:b + 1])
            if len(w) < 0.6 * len(en): continue
            if len(w) > 2.2 * len(en) + 80: break
            wins.append((a, b, w))
    if not wins: return de, False
    V = emb.embed([w for _, _, w in wins])
    full = float(emb.embed([de[:1500]])[0] @ en_vec)
    sc = V @ en_vec; k = int(np.argmax(sc))
    if sc[k] < full + 0.01: return de, False
    a, b, w = wins[k]
    w = w.rstrip(',;:')
    if a > 0: w = '… ' + w
    if b < len(cl) - 1: w = w + ' …'
    return w, True

def main():
    R = [json.loads(l) for l in open(os.path.join(DATA, 'align.jsonl'), encoding='utf-8')]
    pos = {s['i']: s for s in S}
    # ¶ -> German index, from confident Phenomenology matches
    ph = sorted((int(re.search(r'¶(\d+)', r['src']).group(1)), r['a']) for r in R if kind(r['src']) == 'phen' and r['score'] >= CONF)
    # order within each work, by entry and citation order
    order = {}
    for j, r in enumerate(R): order.setdefault(r['src'].split(',')[0].split(' §')[0].split(' ¶')[0], []).append(j)
    full = emb.embed([r['en'] for r in R])
    qcache = {}
    out = []
    for j, r in enumerate(R):
        allowed = None; kd = kind(r['src'])
        if kd == 'para':
            n = int(re.search(r'§(\d+)', r['src']).group(1))
            allowed = [i for v in r['vols'] for i in VOL[v] if S[i]['s'] and n - 2 <= int(S[i]['s']) <= n]
        elif kd == 'phen' and len(ph) > 5:
            n = int(re.search(r'¶(\d+)', r['src']).group(1))
            xs = [p for p, _ in ph]; k = bisect.bisect_left(xs, n)
            lo = ph[max(0, k - 1)][1]; hi = ph[min(len(ph) - 1, k)][1]
            if lo > hi: lo, hi = hi, lo
            allowed = [i for i in VOL[3] if lo - 40 <= i <= hi + 40]
        else:
            seq = order[r['src'].split(',')[0].split(' §')[0].split(' ¶')[0]]; k = seq.index(j)
            prev = [R[x]['a'] for x in seq[:k] if R[x]['score'] >= CONF][-1:]
            nxt = [R[x]['a'] for x in seq[k + 1:] if R[x]['score'] >= CONF][:1]
            if prev and nxt and prev[0] <= nxt[0]:
                allowed = [i for v in r['vols'] for i in VOL[v] if prev[0] - 400 <= i <= nxt[0] + 400]
        r = dict(r); r['region'] = 'global'
        if allowed:
            ss = en_sents(r['en'])
            if r['en'] not in qcache: qcache[r['en']] = emb.embed(ss)
            idx = np.array(sorted(allowed)); sim = qcache[r['en']] @ E[idx].T
            a, b, f = best_span(sim, len(ss))
            de = ' '.join(S[i]['t'] for i in idx[a:b + 1])
            sc = float(emb.embed([de[:1500]])[0] @ full[j])
            inside = r['a'] in set(idx.tolist())
            if sc >= r['score'] - 0.02 or not inside:
                r.update(a=int(idx[a]), b=int(idx[b]), de=de, page=S[idx[a]]['p'], v=S[idx[a]]['v'], score=round(sc, 3), region=kd)
        r['de_full'] = r['de']
        r['de'], r['trimmed'] = trim(r['en'], r['de'], full[j])
        if r['trimmed']: r['score_trim'] = round(float(emb.embed([r['de']])[0] @ full[j]), 3)
        r['para'] = S[r['a']]['s']; r['part'] = S[r['a']]['z']
        out.append(r)
    with open(os.path.join(DATA, 'align2.jsonl'), 'w', encoding='utf-8') as o:
        for r in out: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    sc = np.array([max(r['score'], r.get('score_trim', 0)) for r in out])
    print(len(out), 'quantiles', np.quantile(sc, [.05, .1, .25, .5]).round(3), 'changed span',
          sum(1 for r, o in zip(out, R) if r['a'] != o['a']), 'trimmed', sum(r['trimmed'] for r in out))

if __name__ == '__main__':
    main()
