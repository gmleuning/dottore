"""German-only candidates: Werke sentences with no English counterpart (no translation sentence maps to them at
>= 0.70), containing the entry's German head terms, ranked by LaBSE similarity to the entry. Writes gcand.jsonl."""
import json, math, re, sys, collections, numpy as np, snowballstemmer
sys.path.insert(0, '../../tools'); import entries, emb
from common import DE_TITLE
ST = snowballstemmer.stemmer('german')
STOP = set('''der die das den dem des ein eine einer eines einem einen und oder als im in an am auf aus bei mit nach von vom
zu zum zur über unter für durch gegen ohne um sich seine ihre sein ihr als wie so nicht nur auch selbst überhaupt solche
solcher solches als erste zweite dritte'''.split())
EDIT = re.compile(r'\b(Hrsg|hrsg|vgl|Vgl|Anm|Redaktion|Ausgabe|Ausg|Bd|Bde|Hg|Nachschrift|Manuskript|Kollegheft|Fußnote)\b|\b1[78]\d\d\b|S\. \d|\[\d|\*\)')
def stems(t): return [ST.stemWord(w) for w in re.findall(r'[a-zäöüß]+', t.lower()) if w not in STOP and len(w) > 2]
S = [json.loads(l) for l in open('de_sents.jsonl', encoding='utf-8')]
DE = np.load('de_emb.npy').astype(np.float32); cov = np.load('de_covered.npy')
keep = np.array([not cov[i] and 60 <= len(s['t']) <= 650 and not EDIT.search(s['t']) and s['t'][0].isupper() for i, s in enumerate(S)])
toks = [set(stems(s['t'])) if keep[i] else set() for i, s in enumerate(S)]
inv = collections.defaultdict(list)
for i, t in enumerate(toks):
    for w in t: inv[w].append(i)
N = entries.nodes(); E = entries.load(); ids = sorted(E)
Q = emb.embed([f"{N[n]['name']}: {E[n].get('Def') or E[n].get('HGloss') or ''}"[:1200] for n in ids])
QG = emb.embed([E[n].get('G') or N[n]['name'] for n in ids])
out = open('gcand.jsonl', 'w', encoding='utf-8')
for j, nid in enumerate(ids):
    g = re.sub(r'\(.*?\)', '', E[nid].get('G') or '')
    hs = [w for w in dict.fromkeys(stems(g)) if w in inv]
    if not hs: continue
    need = len(hs) if len(hs) <= 2 else math.ceil(len(hs) * 2 / 3)
    cnt = collections.Counter(i for w in hs for i in inv[w])
    cand = np.array([i for i, c in cnt.items() if c >= need])
    if not len(cand): continue
    score = 0.65 * (DE[cand] @ Q[j]) + 0.35 * (DE[cand] @ QG[j])
    picks, vols = [], set()
    for k in np.argsort(-score)[:40]:
        i = int(cand[k]); v = S[i]['v']
        if v in vols: continue
        vols.add(v); picks.append({'i': i, 'v': v, 'p': S[i]['p'], 's': S[i]['s'], 'z': S[i]['z'], 'score': round(float(score[k]), 3), 't': S[i]['t']})
        if len(picks) >= 3: break
    out.write(json.dumps({'nid': nid, 'name': N[nid]['name'], 'g': g, 'picks': picks}, ensure_ascii=False) + '\n')
print('done')
