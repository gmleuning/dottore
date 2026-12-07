"""Texts lists name works in English: a German Werke title (from a German-only citation) becomes its English title,
merged with that work's locations if it is already listed."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import entries
from common import DE_TITLE, EN_WORK
from apply_plan import merge_texts
TR = {t: EN_WORK[v] for v, t in DE_TITLE.items()}
E = entries.load(); changed = []
for nid, e in E.items():
    t = e.get('Texts') or ''
    if not any(l.strip() in TR for l in t.split('\n') if not l.startswith(entries.SUB)): continue
    add = []; cur = None
    for l in t.split('\n'):
        if not l.strip(): continue
        if l.startswith(entries.SUB): add.append([cur, l[len(entries.SUB):]])
        else: cur = TR.get(l.strip(), l.strip()); add.append([cur, ''])
    e['Texts'] = merge_texts('', add); changed.append(nid)
print(entries.save(E, only=changed), 'files')
