"""Which English sentences are Hegel's text (not introductions, commentary, notes)."""
import json, os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
MARK = re.compile(r"\bHegel\b|\bHegel's\b|\bW[12]\b|\bW\.\s?[ivxl]+|\btrans\.|\btr\.|\bed\.|\beds\.|\bMs\.|\bpp?\.\s?\d|\bcf\.|\bibid|\bop\. cit|\bvol\.|\bVol\.|\bsee (?:above|below|n\.)|\bn\.\s?\d|\b(?:18|19|20)\d\d\b|\bGW\b|\bTWA?\b|\bSW\b|\bL\s?:|\b(?:An|Gr|Hu|Pn|Kö|Lö|Hö|Ho|Du|Pi)\s?:|\[Ed\.|editor|translator|lecture manuscript|transcript")
def hegel_mask(ES, keys, win=51, thr=0.64):
    ok = np.zeros(len(ES), bool)
    for key in keys:
        p = os.path.join(DATA, f'docmap_{key}.npy')
        if not os.path.exists(p): continue
        ien = np.load(p)[0]; sim = np.load(os.path.join(DATA, f'docsim_{key}.npy'))
        avg = np.convolve(sim, np.ones(win) / win, mode='same')
        good = (avg >= thr) & (sim >= 0.55)
        for i, g in zip(ien, good):
            if g and not MARK.search(ES[i]['t']): ok[i] = True
    return ok
if __name__ == '__main__':
    ES = [json.loads(l) for l in open(os.path.join(DATA, 'en_sents.jsonl'), encoding='utf-8')]
    keys = sorted({s['k'] for s in ES})
    m = hegel_mask(ES, keys)
    import collections
    tot = collections.Counter(s['k'] for s in ES); kept = collections.Counter(ES[i]['k'] for i in np.where(m)[0])
    print({k: f"{kept[k]}/{tot[k]}" for k in keys})
    for frag in ['Romantic art, like symbolic art','So art, romantic an','concrete artistic efforts confirm','The Romantics of Jena took','W2 : not abstract being','The version involving the horse','It is not nothing in the sense of not being','It is true that the soul presupposes','The activity of separating is the force','Bardili speaks of thinking','In its consciousness, this insight does not take']:
        for s in ES:
            if s['t'].startswith(frag): print(m[s['i']], s['k'], frag); break
