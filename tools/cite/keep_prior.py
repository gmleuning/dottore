"""After apply_plan: a citation the entry already had (same English, or same German) keeps the text it had before,
so hand corrections made in entries/ are not undone by a rebuild. Usage: keep_prior.py <old entries dir>"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import entries

def blocks(c):
    out = []
    for l in (c or '').split('\n'):
        if not l.strip(): continue
        if l.startswith(('— ', 'DE: ')) and out: out[-1].append(l)
        else: out.append([l])
    return out

def key(t): return re.sub(r'[\W\d_]+', '', t.lower())[:50]

def main(old_dir):
    E = entries.load()
    saved = entries.DIR; entries.DIR = old_dir; O = entries.load(); entries.DIR = saved
    changed = []; n = 0
    for nid, e in E.items():
        if nid not in O: continue
        old = blocks(O[nid].get('Citations')); idx = {}
        for b in old:
            idx[key(b[0])] = b
            for l in b[1:]:
                if l.startswith('DE: '): idx[key(l[4:])] = b
        new = blocks(e.get('Citations')); out = []; hit = False
        for b in new:
            ks = [key(b[0])] + [key(l[4:]) for l in b[1:] if l.startswith('DE: ')]
            ob = next((idx[k] for k in ks if k in idx and len(k) >= 20), None)
            if ob is not None and ob != b: hit = True; n += 1; out.append(ob)
            else: out.append(b)
        if hit:
            e['Citations'] = '\n'.join(l for b in out for l in b); changed.append(nid)
    print(n, 'citations restored to their earlier text;', entries.save(E, only=changed), 'files')

if __name__ == '__main__':
    main(sys.argv[1])
