"""align3.jsonl (+ review_existing.tsv decisions) and new.jsonl (+ review_new.tsv) -> plan.json for apply_plan.py.
review_existing.tsv: row index <TAB> ok | parallel | none | de=<German text>  (rows not listed follow the automatic rule)
review_new.tsv:      row index <TAB> drop | en=<revised English> | de=<German text>"""
import json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
from common import DE_TITLE

PART_DE = {'Addition': 'Zusatz', 'Remark': 'Anmerkung'}

def auto_ok(r):
    sc = max(r['score'], r.get('score_trim', 0))
    loc = r.get('loc', {})
    return sc >= 0.80 or (r['how'] == 'doc' and sc >= 0.70 and loc.get('cos', 0) >= 0.85)

def de_source(r, parallel=False):
    v = r['v']; m = re.search(r'§(\d+)(?:, (Addition|Remark))?', r['src'])
    para = f", §{m.group(1)}" + (f" {PART_DE[m.group(2)]}" if m.group(2) else '') if m and v in (7, 8, 9, 10) else ''
    p0 = r['page']; p1 = r.get('page_end', p0)
    s = f"{DE_TITLE[v]}{para}, Werke {v}, S. {p0}{'–' + str(p1) if p1 != p0 else ''}"
    return s + (' (Parallelstelle)' if parallel else '')

def read_tsv(name):
    p = os.path.join(DATA, name); out = {}
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            if l.strip() and not l.startswith('#'):
                k, v = l.rstrip('\n').split('\t', 1); out[int(k)] = v
    return out

def main():
    S = [json.loads(l) for l in open(os.path.join(DATA, 'de_sents.jsonl'), encoding='utf-8')]
    R = [json.loads(l) for l in open(os.path.join(DATA, 'align3.jsonl'), encoding='utf-8')]
    rev = read_tsv('review_existing.tsv')
    plan = collections.OrderedDict(); stats = collections.Counter()
    for j, r in enumerate(R):
        nid = r['file'][:5]; plan.setdefault(nid, {'cites': [], 'texts_add': []})
        r['page_end'] = S[r['b']]['p']
        d = rev.get(j, 'ok' if auto_ok(r) else 'none')
        if d.startswith('de='): de, ds = d[3:], de_source(r)
        elif d == 'ok': de, ds = r['de'], de_source(r)
        elif d == 'parallel': de, ds = r['de'], de_source(r, True)
        else: de, ds = '', ''
        stats[d.split('=')[0]] += 1
        plan[nid]['cites'].append([r['en'], r['src'], de, ds])
    newp = os.path.join(DATA, 'new.jsonl')
    if os.path.exists(newp):
        revn = read_tsv('review_new.tsv')
        for j, x in enumerate(json.loads(l) for l in open(newp, encoding='utf-8')):
            d = revn.get(j, 'ok')
            if d == 'drop': stats['new_drop'] += 1; continue
            en = d[3:] if d.startswith('en=') else x['en']
            de = d[3:] if d.startswith('de=') else x['de']
            p = plan.setdefault(x['nid'], {'cites': [], 'texts_add': []})
            p['cites'].append([en, x['src'], de, x['de_src']]); p['texts_add'].append(x['texts']); stats['new'] += 1
    json.dump(plan, open(os.path.join(DATA, 'plan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(dict(stats), len(plan), 'entries')

if __name__ == '__main__':
    main()
