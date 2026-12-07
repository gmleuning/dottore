"""Find the English of a German Werke span in the translations (en_sents.jsonl / en_emb.npy)."""
import json, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
from common import EN_FOR_VOL

_S = _E = _BY = None
def load():
    global _S, _E, _BY
    if _S is None:
        _S = [json.loads(l) for l in open(os.path.join(DATA, 'en_sents.jsonl'), encoding='utf-8')]
        _E = np.load(os.path.join(DATA, 'en_emb.npy')).astype(np.float32)
        _BY = {}
        for s in _S: _BY.setdefault(s['k'], []).append(s['i'])
        _BY = {k: np.array(v) for k, v in _BY.items()}
    return _S, _E, _BY

def best_span(sim, extra=3):
    """sim: (m source sentences x n target sentences) -> (a, b, f)"""
    m, n = sim.shape; best = (0, 0, -1.0)
    colmax = sim.max(0); anchors = set()
    for i in range(m):
        for p in np.argsort(-sim[i])[:6]: anchors.add(int(p))
    for p in anchors:
        for a in range(max(0, p - m - 2), p + 1):
            for b in range(p, min(n, a + m + extra)):
                rec = sim[:, a:b + 1].max(1).mean(); prec = colmax[a:b + 1].mean()
                f = 2 * rec * prec / (rec + prec)
                if f > best[2]: best = (a, b, float(f))
    return best

def english_for(v, de_embs):
    """de_embs: embeddings of the German sentences of the span. -> dict(key, a, b, f, text, n, q) or None"""
    S, E, BY = load()
    best = None
    for key in EN_FOR_VOL.get(v, []):
        idx = BY[key]
        sim = de_embs @ E[idx].T
        a, b, f = best_span(sim)
        if best is None or f > best['f']:
            ii = idx[a:b + 1]
            best = {'key': key, 'a': int(ii[0]), 'b': int(ii[-1]), 'f': round(f, 3),
                    'text': ' '.join(S[i]['t'] for i in ii), 'n': S[ii[0]]['n'], 'q': min(S[i]['q'] for i in ii)}
    return best

PD_FIX = [(r'\bNotions?\b', lambda m: 'Concepts' if m.group(0).endswith('s') else 'Concept'),
          (r'\bshewn\b', 'shown'), (r'\bshews\b', 'shows'), (r'\bshew\b', 'show'), (r'\bshewed\b', 'showed'),
          (r'\bconnexion', 'connection'), (r'\bhath\b', 'has'), (r'\bdoth\b', 'does'), (r'\bthou\b', 'you'),
          (r'\bwhilst\b', 'while'), (r'\bamongst\b', 'among')]

def modernize(t):
    for a, b in PD_FIX: t = re.sub(a, b, t)
    return t
