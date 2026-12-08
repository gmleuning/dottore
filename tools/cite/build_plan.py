"""align5.jsonl (+ review_existing.tsv decisions) and new.jsonl (+ review_new.tsv) -> plan.json for apply_plan.py.
review_existing.tsv: row index <TAB> ok | parallel | none | de=<German text>  (rows not listed follow the automatic rule)
review_new.tsv:      row index <TAB> drop | en=<revised English> | de=<German text>"""
from common import DE_TITLE, EN_WORK
import json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import DE_TITLE
import spell

def tidy(de):
    """OCR spelling; cut at a trailing subsection marker ("aa) ...", "b) ..."); mark a mid-sentence start."""
    de = spell.fix(de)[0].strip()
    m = re.search(r'(?<=[.!?»«*])\s+(?:[a-z]{1,2}|[αβγδ]{1,2}|ß{2}|y)\)\s', de)
    if m and m.start() > 30: de = de[:m.start()].rstrip(' ,;:-–—') + ' …'
    if de and de[0].islower(): de = '… ' + de
    return de

PART_DE = {'Addition': 'Zusatz', 'Remark': 'Anmerkung'}

def auto_ok(r):
    sc = max(r['score'], r.get('score_trim', 0), r.get('score2', 0))
    loc = r.get('loc', {})
    return sc >= 0.80 or (r['how'] == 'doc' and sc >= 0.70 and loc.get('cos', 0) >= 0.85)

def de_source(r, parallel=False):
    v = r['v']; m = re.search(r'§(\d+)(?:, (Addition|Remark))?', r['src'])
    para = f", §{m.group(1)}" + (f" {PART_DE[m.group(2)]}" if m.group(2) else '') if m and v in (7, 8, 9, 10) else ''
    p0 = r['page']; p1 = r.get('page_end', p0)
    s = f"{DE_TITLE[v]}{para}, Werke {v}, S. {p0}{'–' + str(p1) if p1 != p0 else ''}"
    return s + (' (Parallelstelle)' if parallel else '')

def read_tsv(name):
    p = os.path.join(HERE, name); out = {}
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            if l.strip() and not l.startswith('#'):
                k, v = l.rstrip('\n').split('\t', 1); out[int(k)] = v
    return out

def qkey(t): return re.sub(r'[\W\d_]+', '', t.lower())[:50]

def read_drops():
    """drop_quotes.tsv: entry id <TAB> qkey of a quote used in the wrong sense; such quotes are never written."""
    p = os.path.join(HERE, 'drop_quotes.tsv'); out = set()
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            if l.strip() and not l.startswith('#'): nid, k = l.split('\t')[:2]; out.add((nid, k))
    return out

def main():
    DROP = read_drops(); seen = collections.defaultdict(set); removed = collections.defaultdict(list)
    def skip(nid, en, de=''):
        ks = {qkey(en)} | ({qkey(de)} if de else set())
        if any((nid, k) in DROP for k in ks): stats['sense_drop'] += 1; return 'drop'
        if ks & seen[nid]: stats['duplicate'] += 1; return 'dup'
        seen[nid] |= {k for k in ks if len(k) >= 20}
    S = [json.loads(l) for l in open(os.path.join(HERE, 'de_sents.jsonl'), encoding='utf-8')]
    R = [json.loads(l) for l in open(os.path.join(HERE, 'align5.jsonl'), encoding='utf-8')]
    rev = read_tsv('review_existing.tsv')
    global FAR; FAR = {k for k, g, j in json.load(open(os.path.join(HERE, 'far.json')))}
    plan = collections.OrderedDict(); stats.clear()
    for j, r in enumerate(R):
        nid = r['file'][:5]; plan.setdefault(nid, {'cites': [], 'texts_add': []})
        r['page_end'] = S[r['b']]['p']
        sc = max(r['score'], r.get('score2', 0)); lect = r.get('loc', {}).get('key', '')[:2] in ('hb', 're') or 'History of Philosophy 1825' in r['src'] or 'Philosophy of Religion' in r['src']
        agree = j not in FAR or r['how'] == 'respan'
        auto = 'ok' if auto_ok(r) and not (lect and not agree) else 'parallel' if lect and sc >= 0.68 else 'ok' if (not lect and agree and sc >= 0.74) else 'none'
        if lect and auto == 'ok' and sc < 0.80: auto = 'parallel'
        d = rev.get(j, auto)
        if d.startswith('de='): de, ds = d[3:], de_source(r)
        elif d == 'ok': de, ds = tidy(r['de']), de_source(r)
        elif d == 'parallel': de, ds = tidy(r['de']), de_source(r, True)
        else: de, ds = '', ''
        stats[d.split('=')[0]] += 1
        if skip(nid, r['en']): continue
        plan[nid]['cites'].append([r['en'], r['src'], de, ds])
    for nn in ('new.jsonl', 'new2.jsonl', 'new3.jsonl', 'new4.jsonl', 'new6.jsonl', 'new7.jsonl', 'new8.jsonl', 'new9.jsonl', 'new10.jsonl'):
        newp = os.path.join(HERE, nn)
        if not os.path.exists(newp) or os.environ.get('NO_NEW'): continue
        revn = read_tsv('review_' + nn.replace('.jsonl', '.tsv'))
        for j, x in enumerate(json.loads(l) for l in open(newp, encoding='utf-8')):
            d = revn.get(j, 'ok')
            if d == 'drop': stats['new_drop'] += 1; continue
            en = d[3:] if d.startswith('en=') else x['en']
            de = d[3:] if d.startswith('de=') else tidy(x['de']) if x['de'] else ''
            p = plan.setdefault(x['nid'], {'cites': [], 'texts_add': []})
            src = x['src']; w, loc = x['texts']
            w = {t: EN_WORK[v] for v, t in DE_TITLE.items()}.get(w, w)
            sk = skip(x['nid'], en, x['de'])
            if sk == 'drop': removed[x['nid']].append([w, '' if loc.startswith('Werke') else loc])
            if sk: continue
            if not de and x['key'] in ('enl', 'nat', 'mind', 'right', 'prop'):   # § came from the German match: unreliable
                src = re.sub(r' §\d+(?:, (?:Addition|Remark))?', '', src); loc = ''
            p['cites'].append([en, src, de, x['de_src'] if de else ''])
            p['texts_add'].append([w, '' if loc.startswith('Werke') else loc]); stats[nn] += 1
    for nid, rm in removed.items():         # Texts a dropped quote added, unless a kept quote also gives them
        keep = {tuple(t) for t in plan[nid]['texts_add']}
        plan[nid]['texts_remove'] = [t for t in rm if tuple(t) not in keep]
    locp = os.path.join(HERE, 'locs.jsonl')        # further § / ¶ locations (locgen.py)
    if os.path.exists(locp):
        for x in (json.loads(l) for l in open(locp, encoding='utf-8')):
            if x['score'] < float(os.environ.get('MINLOC', 0.65)): continue
            plan.setdefault(x['nid'], {'cites': None, 'texts_add': []})['texts_add'].append([x['work'], x['loc']]); stats['locs'] += 1
    json.dump(plan, open(os.path.join(HERE, 'plan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(dict(stats), len(plan), 'entries')

stats = collections.Counter()

if __name__ == '__main__':
    main()
