import json, numpy as np, sys, time
sys.path.insert(0, '.'); import emb
S = [json.loads(l)['t'] for l in open('en_sents.jsonl')]
out = np.zeros((len(S), 768), np.float16); t = time.time(); B = 4096
for k in range(0, len(S), B):
    out[k:k+B] = emb.embed([s[:1500] for s in S[k:k+B]], bs=32)
    print(k + B, len(S), round(time.time() - t), flush=True)
np.save('en_emb.npy', out)
print('done')
