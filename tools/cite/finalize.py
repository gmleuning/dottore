"""align3.jsonl -> align4.jsonl: German trimmed with trim2 (clause/heading aware)."""
import json, sys
sys.path.insert(0, '.')
import emb, trim2
R = [json.loads(l) for l in open('align3.jsonl', encoding='utf-8')]
V = emb.embed([r['en'] for r in R])
with open('align4.jsonl', 'w', encoding='utf-8') as o:
    for r, v in zip(R, V):
        r['de'], r['score2'] = trim2.trim(r['en'], r['de_full'], v)
        r['score2'] = round(r['score2'], 3)
        o.write(json.dumps(r, ensure_ascii=False) + '\n')
print('done')
