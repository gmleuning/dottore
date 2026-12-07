"""Local re-search for new picks: best trimmed German span (1-3 sentences) within +-8 of the current one."""
import json, numpy as np, emb, trim2, spell
from common import DE_TITLE
S = [json.loads(l) for l in open('de_sents.jsonl', encoding='utf-8')]
R = [json.loads(l) for l in open('new4.jsonl', encoding='utf-8')]
PART = {'Zusatz': 'Zusatz', 'Anmerkung': 'Anmerkung'}
moved = 0
for r in R:
    if not r.get('de'): continue
    v = emb.embed([r['en']])[0]; a0 = r['a']; vol = S[a0]['v']
    spans = [(a, a + n) for a in range(a0 - 8, a0 + 9) for n in range(3)
             if 0 <= a and a + n < len(S) and S[a]['v'] == vol and S[a + n]['v'] == vol]
    texts = [' '.join(S[x]['t'] for x in range(a, b + 1)) for a, b in spans]
    cos = emb.embed([t[:1500] for t in texts]) @ v
    best = (r['score_trim'], None)
    for i in dict.fromkeys(int(x) for x in np.argsort(-cos)[:6]):
        de, sc = trim2.trim(r['en'], texts[i], v); sc -= 0.01 * (spans[i][1] - spans[i][0])
        if sc > best[0] + 0.015: best = (sc, i, de)
    if best[1] is not None:
        _, i, de = best; a, b = spans[i]; moved += 1
        r['a'], r['b'] = a, b; r['de'] = spell.fix(de)[0]; r['score_trim'] = round(best[0], 3)
        para = S[a]['s'] if r['key'] in ('enl', 'nat', 'mind', 'right', 'prop') else ''
        part = f" {PART[S[a]['z']]}" if para and S[a]['z'] in PART else ''
        pe = S[b]['p']
        r['de_src'] = f"{DE_TITLE[vol]}{', §' + para + part if para else ''}, Werke {vol}, S. {S[a]['p']}{'–' + str(pe) if pe != S[a]['p'] else ''}"
with open('new4.jsonl', 'w', encoding='utf-8') as o:
    for r in R: o.write(json.dumps(r, ensure_ascii=False) + '\n')
print('moved', moved, 'of', len(R))
