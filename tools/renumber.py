"""Reorder the nodes of data/hegel_nodes.csv, or insert new ones, and renumber everything that points at them.

A node's id is its position (H0957 is the 957th node, and the page shows it as 957), so moving or inserting a node
shifts the ids of every node after it. This module does the whole shift in one pass:

  - hegel_nodes.csv is rewritten in the new order with ids H0001, H0002, ... ; parent ids, depths and paths are
    recomputed from the new tree;
  - every entry file is renamed to its new id, and every id token (H0123) inside it, such as the cross-references
    '&c (becoming) H0007', is mapped to the new id; headers are refreshed;
  - the id tokens in the tool data files and docstrings listed in OTHER are mapped the same way.

Use it from a short script:

    import renumber
    rows = renumber.rows()                       # the current nodes, in order, as dicts
    i = renumber.index(rows, 'H0763')
    rows.insert(i + 1, renumber.new('NEW1', '1.', 'Wealth', parent='H0763'))
    renumber.apply(rows, entries={'NEW1': {'G': 'Reichtum', 'HGloss': '...'}})

Each row keeps its old id in node_id (or a placeholder such as NEW1 for a new node); parent_id may name an old id
or a placeholder. Labels are not renumbered: set them on the rows. data/dottore.csv is rebuilt by the build, and
numbers written out in prose (the README's '957 is Comedy') are left for you to fix."""
import csv, glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import entries as E

CSV = os.path.join(ROOT, 'data', 'hegel_nodes.csv')
COLS = ['node_id', 'label', 'name', 'parent_id', 'depth', 'path']
OTHER = ['tools/term_edits.tsv', 'tools/instances.tsv', 'tools/cite/drop_quotes.tsv', 'tools/slang.py',
         'tools/convert.py', 'tools/fill_locations.py', 'tools/term_edits.py', 'tools/build_dottore.py', 'docs/making.md']
ID = re.compile(r'\bH\d{4}\b')


def rows():
    return list(csv.DictReader(open(CSV, encoding='utf-8-sig')))


def index(rs, nid):
    return next(i for i, r in enumerate(rs) if r['node_id'] == nid)


def new(key, label, name, parent):
    return {'node_id': key, 'label': label, 'name': name, 'parent_id': parent}


def subtree(rs, nid):
    """The slice [i, j) of rs holding nid and its descendants (rs must be in tree order)."""
    i = index(rs, nid)
    ids = {nid}
    j = i + 1
    while j < len(rs) and rs[j]['parent_id'] in ids:
        ids.add(rs[j]['node_id']); j += 1
    return i, j


def apply(rs, entries=None):
    """rs: every node, in the new order. entries: placeholder -> entry dict for the new nodes."""
    entries = entries or {}
    old = rows()
    old_ids = {r['node_id'] for r in old}
    keys = [r['node_id'] for r in rs]
    if len(set(keys)) != len(keys): raise SystemExit('a node appears twice')
    missing = old_ids - set(keys)
    if missing: raise SystemExit(f'nodes left out: {sorted(missing)[:10]}')
    m = {k: f'H{i + 1:04d}' for i, k in enumerate(keys)}
    # the new table
    out, pos = [], {}
    for r in rs:
        p = r['parent_id']
        if p and (p not in pos): raise SystemExit(f"{r['node_id']}: parent {p} does not come before it")
        seg = f"{r['label']} {r['name']}".strip()
        q = out[pos[p]] if p else None
        row = {'node_id': m[r['node_id']], 'label': r['label'], 'name': r['name'], 'parent_id': m[p] if p else '',
               'depth': str(int(q['depth']) + 1) if q else '0', 'path': f"{q['path']} › {seg}" if q else seg}
        pos[r['node_id']] = len(out); out.append(row)
    changed = {k: v for k, v in m.items() if k != v}
    sub = lambda s: ID.sub(lambda x: changed.get(x.group(0), x.group(0)), s)
    # entry files: read everything, then write under the new names
    have = E.files()
    texts = {m[nid]: (os.path.basename(p)[6:], sub(open(p, encoding='utf-8').read())) for nid, p in have.items()}
    names_old = {r['node_id']: r['name'] for r in old}
    for nid, p in have.items(): os.remove(p)
    for r in rs:
        k = r['node_id']
        if k in have and r['name'] != names_old[k]:   # renamed node: new slug
            texts[m[k]] = (E.slug(r['name']) + '.txt', texts[m[k]][1])
    with open(CSV, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, COLS, lineterminator='\n'); w.writeheader(); w.writerows(out)
    for nid, (tail, text) in texts.items():
        with open(os.path.join(E.DIR, f'{nid}_{tail}'), 'w', encoding='utf-8', newline='\n') as f: f.write(text)
    N = E.nodes()
    for k, e in entries.items():
        with open(E.path_for(m[k], N), 'w', encoding='utf-8', newline='\n') as f:
            f.write(E.render(m[k], {x: sub(y) for x, y in e.items()}, N))
    E.save(E.load())   # refresh every header
    for rel in OTHER:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p): continue
        s = open(p, encoding='utf-8').read(); t = sub(s)
        if t != s:
            with open(p, 'w', encoding='utf-8', newline='') as f: f.write(t)
    return m
