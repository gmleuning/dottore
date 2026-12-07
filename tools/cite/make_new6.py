"""Round 6: the term-anchored candidates (tgen.py -> tcand.jsonl) kept in review (keep6.txt) -> new6.jsonl.
Paired rows get the English repairs of the earlier rounds; German-only rows get make_new3's tidying."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import spell
from make_new4 import fix2
from make_new3 import tidy

REP6 = [('one� ', 'one'), ('� ', ''), ('�', ''), ('constn1ctive', 'constructive'), ('­ ', ''), (' ,vith', ' with'),
        ('mittlern', 'mittlern'), ('Su bstance', 'Substance'), ('iat the', 'is that the'), ('tbtat', 'that'), ('shlce', 'since')]
R = [json.loads(l) for l in open('tcand.jsonl', encoding='utf-8')]
keep = sorted({int(x) for x in open('keep6.txt').read().split()})
out = []
for i in keep:
    r = dict(R[i]); r['tcand'] = i
    if r['de']:
        en = r['en']
        for a, b in REP6: en = en.replace(a, b)
        r['en'] = fix2(re.sub(r'\s+', ' ', en)).strip()
        r['de'] = spell.fix(r['de'])[0]
    else:
        r['en'] = tidy(r['en'])
    out.append(r)
with open('new6.jsonl', 'w', encoding='utf-8') as o:
    for r in out: o.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(out), 'rows;', sum(bool(r['de']) for r in out), 'with English;', len({r['nid'] for r in out}), 'entries')
