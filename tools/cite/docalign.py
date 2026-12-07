"""Monotone sentence alignment of each English translation to its German Werke volumes.
Writes docmap_<key>.npy: for every English sentence of the text (in order), the German sentence index it maps to,
and docsim_<key>.npy: the similarity of that pair."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
from common import EN_FOR_VOL

TEXT_VOLS = {'phen': [3], 'prop': [4], 'sol': [5, 6], 'enl': [8], 'nat': [9], 'mind': [10], 'right': [7], 'hist': [12],
             'aes1': [13, 14], 'aes2': [14, 15], 'rel1': [16], 'rel2': [16, 17], 'rel3': [17],
             'hb1': [18], 'hb2': [18, 19], 'hb3': [19, 20], 'hp1': [18], 'diff': [2], 'waste': [2], 'esp': [1], 'poem': [1], 'hp2': [18, 19], 'hp3': [19, 20]}
JUMP = 0.004       # cost per skipped German sentence
BASE = 0.45        # similarity of an unrelated pair, roughly

def align(en_E, de_E):
    n, m = len(en_E), len(de_E)
    back = np.zeros((n, m), np.int32)
    ar = np.arange(m, dtype=np.float32)
    f = (en_E[0] @ de_E.T).astype(np.float32) - BASE
    back[0] = -1
    for i in range(1, n):
        s = (en_E[i] @ de_E.T).astype(np.float32) - BASE
        g = f + JUMP * ar                                  # best earlier j' with jump penalty JUMP*(j-j'-1)
        cm = np.maximum.accumulate(g); arg = np.zeros(m, np.int64)
        # position of the running max
        isnew = np.r_[True, g[1:] > cm[:-1]]
        arg = np.maximum.accumulate(np.where(isnew, np.arange(m), 0))
        prev = np.full(m, -np.inf, np.float32); prev[1:] = cm[:-1] - JUMP * ar[1:] + JUMP
        parg = np.zeros(m, np.int64); parg[1:] = arg[:-1]
        stay = f
        take_stay = stay >= prev
        f = s + np.where(take_stay, stay, prev)
        back[i] = np.where(take_stay, np.arange(m), parg)
    path = np.zeros(n, np.int64); path[-1] = int(np.argmax(f))
    for i in range(n - 1, 0, -1): path[i - 1] = back[i, path[i]]
    return path

def main(keys):
    S = [json.loads(l) for l in open(os.path.join(DATA, 'de_sents.jsonl'), encoding='utf-8')]
    DE = np.load(os.path.join(DATA, 'de_emb.npy'))
    EN = np.load(os.path.join(DATA, 'en_emb.npy'))
    ES = [json.loads(l) for l in open(os.path.join(DATA, 'en_sents.jsonl'), encoding='utf-8')]
    for key in keys:
        idx_en = np.array([s['i'] for s in ES if s['k'] == key and s['i'] < len(EN)])
        idx_de = np.array([s['i'] for s in S if s['v'] in TEXT_VOLS[key]])
        if not len(idx_en): print(key, 'no embeddings yet'); continue
        path = align(EN[idx_en].astype(np.float32), DE[idx_de].astype(np.float32))
        gde = idx_de[path]
        sim = np.einsum('ij,ij->i', EN[idx_en].astype(np.float32), DE[gde].astype(np.float32))
        np.save(os.path.join(DATA, f'docmap_{key}.npy'), np.stack([idx_en, gde]))
        np.save(os.path.join(DATA, f'docsim_{key}.npy'), sim)
        print(key, len(idx_en), 'x', len(idx_de), 'mean sim', round(float(sim.mean()), 3), 'share >0.7', round(float((sim > 0.7).mean()), 3), flush=True)

if __name__ == '__main__':
    main(sys.argv[1:] or list(TEXT_VOLS))
