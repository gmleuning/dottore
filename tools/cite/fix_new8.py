"""Round 8 slips found in QA, by pick id: heading text at the head of German lines, footnote numbers,
OCR spacing, mismatched German (dropped), Inwood's commentary (dropped). Idempotent; rewrites new8.jsonl."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
HEAD = {'e120': 'Die Quantität', 'e144': 'Das Maß', 'e182': 'Der Unterschied überhaupt', 't368': 'Das Verhältnis der Kraft',
        'e257': 'Die Wirklichkeit ist formell', 'e260': 'Die Wirklichkeit und', 'e407': 'Die absolute Idee', 't230': 'Das Wesen kommt'}
EN_HEAD = {'t237': 'Der Schein ist', 't1839': 'Fichtesche Philosophie', 't1395': 'Punishment, or'}
NO_DE = {'e174', 'e214'}                    # German found nearby is not the passage
DROP = {'e667', 'e816', 'e853', 't1377'}     # Inwood's commentary; garbled OCR
SUB = [(r'\bnnd\b', 'und'), (r'\bsieb betätigende', 'sich betätigende'), (r'over steps', 'oversteps'), (r'Gewißheit\^ ', 'Gewißheit, '), (r' (?:115|16|333) (?=[a-zA-Z])', ' '),
       (r'\bi s\b', 'is'), (r'\bi n\b', 'in'), (r'\bn o\b', 'no'), (r'\bo f\b', 'of')]
R = [json.loads(l) for l in open(os.path.join(DATA, 'new8.jsonl'), encoding='utf-8')]
out = []
for r in R:
    p = r['pick']
    if p in DROP: continue
    if p in HEAD and HEAD[p] in r['de']: r['de'] = r['de'][r['de'].index(HEAD[p]):]
    if p in EN_HEAD and EN_HEAD[p] in r['en']: r['en'] = r['en'][r['en'].index(EN_HEAD[p]):]
    if p in NO_DE: r['de'] = r['de_src'] = ''
    for a, b in SUB:
        r['en'] = re.sub(a, b, r['en']); r['de'] = re.sub(a, b, r['de'] or '')
    out.append(r)
with open(os.path.join(DATA, 'new8.jsonl'), 'w', encoding='utf-8') as o:
    for r in out: o.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(out), 'rows')
