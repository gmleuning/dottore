"""Round 9 slips found in QA (OCR, a trailing footnote number). Idempotent; rewrites new9.jsonl."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
SUB = [(r'\ban sieb\b', 'an sich'), (r'\bwild als\b', 'wird als'), (r'itself\. 387\.$', 'itself.'), (r'subject ion', 'subjection')]
p = os.path.join(DATA, 'new9.jsonl')
R = [json.loads(l) for l in open(p, encoding='utf-8')]
for r in R:
    for a, b in SUB:
        r['en'] = re.sub(a, b, r['en']); r['de'] = re.sub(a, b, r['de'] or '')
with open(p, 'w', encoding='utf-8') as o:
    for r in R: o.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(R), 'rows')
