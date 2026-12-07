import json, numpy as np, sys, time
sys.path.insert(0, '.'); import emb
S = [json.loads(l)['t'] for l in open('en_sents.jsonl')]
old = np.load('en_emb.npy'); n0 = len(old)
print('embedding', len(S) - n0, 'new sentences', flush=True)
new = emb.embed([s[:1500] for s in S[n0:]], bs=32).astype(np.float16)
np.save('en_emb.npy', np.concatenate([old, new])); print('done', len(S), flush=True)
