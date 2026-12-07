"""Neighbour check for align4 rows: is a German sentence next to the chosen span a better match for the English?
Writes verify.json: row -> {cos_span, cos_prev, cos_next}."""
import json, numpy as np, emb
S = [json.loads(l) for l in open('de_sents.jsonl', encoding='utf-8')]
DE = np.load('de_emb.npy').astype(np.float32)
R = [json.loads(l) for l in open('align4.jsonl', encoding='utf-8')]
V = emb.embed([r['en'] for r in R])
out = []
for r, v in zip(R, V):
    a, b = r['a'], r['b']
    nb = lambda j: float(DE[j] @ v) if 0 <= j < len(S) and S[j]['v'] == S[a]['v'] else 0.0
    out.append({'prev': nb(a - 1), 'next': nb(b + 1), 'prev2': nb(a - 2), 'next2': nb(b + 2)})
json.dump(out, open('verify.json', 'w'))
print('done')
