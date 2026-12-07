"""For rows whose span disagrees with the document map: search 1-3 sentence spans within +-6 of the mapped German
sentence; if one fits the English better, take it (trimmed with trim2). Writes align5.jsonl."""
import json, numpy as np, emb, trim2
S = [json.loads(l) for l in open('de_sents.jsonl', encoding='utf-8')]
R = [json.loads(l) for l in open('align4.jsonl', encoding='utf-8')]
far = json.load(open('far.json'))
changed = 0
for k, g, j in far:
    r = R[k]; v = emb.embed([r['en']])[0]; vol = S[j]['v']
    spans = [(a, a + n) for a in range(j - 6, j + 7) for n in range(3)
             if 0 <= a and a + n < len(S) and S[a]['v'] == vol and S[a + n]['v'] == vol]
    texts = [' '.join(S[x]['t'] for x in range(a, b + 1)) for a, b in spans]
    cos = emb.embed([t[:1500] for t in texts]) @ v
    cur = max(r['score'], r['score2'])
    order = list(np.argsort(-cos)[:5]) + [i for i, (a, b) in enumerate(spans) if a == b and abs(a - j) <= 1]
    best = (cur, None)
    for i in dict.fromkeys(int(x) for x in order):
        de, sc = trim2.trim(r['en'], texts[i], v)
        sc = max(sc, float(cos[i])) - 0.01 * (spans[i][1] - spans[i][0])
        if sc > best[0] + 0.015: best = (sc, i, de)
    r['respan'] = {'best': round(best[0], 3), 'cur': cur}
    if best[1] is not None:
        _, i, de = best; a, b = spans[i]
        r.update(a=a, b=b, de_full=texts[i], de=de, score2=round(best[0], 3), page=S[a]['p'], v=vol,
                 score=round(float(cos[i]), 3), how='respan')
        changed += 1
with open('align5.jsonl', 'w', encoding='utf-8') as o:
    for r in R: o.write(json.dumps(r, ensure_ascii=False) + '\n')
print('changed', changed, 'of', len(far))
