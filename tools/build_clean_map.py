"""Write the map as Markdown: the whole system as a nested list, each entry with its name and entry number.
Run from the project root:  python tools/build_map.py
Output: work/text/dottore_clean_map.md (text, not published).
"""
import csv, os, re
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join('work', 'text', 'dottore_clean_map.md')


def trim(s):
    """Head without parentheticals, [Tetrad] tags or quotation marks."""
    s = s.split(';')[0]
    s = re.sub(r'\s*[(\[][^)\]]*[)\]]', '', s).replace('"', '')
    return re.sub(r'\s+', ' ', s).strip()


def main():
    rows = list(csv.DictReader(open('data/dottore.csv', encoding='utf-8-sig')))
    nodes = {r['node_id']: r for r in csv.DictReader(open('data/hegel_nodes.csv', encoding='utf-8-sig'))}

    seen = {}
    for r in rows:
        seen.setdefault((trim(r['Head (German)']), trim(r['Head'])), []).append(r['node_id'])
    clash = {n for v in seen.values() if len(v) > 1 for n in v}

    en, de = {}, {}
    for r in rows:
        n = r['node_id']
        en[n] = r['Head'] if n in clash else trim(r['Head'])
        de[n] = r['Head (German)'].split(';')[0].strip() if n in clash else trim(r['Head (German)'])
        if n in clash:
            de[n] = re.sub(r'\s*\(Gotama.*', '', de[n])

    kids = {}
    roots = []
    for nid, nd in nodes.items():
        pid = (nd.get('parent_id') or '').strip()
        if not pid or pid not in nodes:
            roots.append(nid)
        else:
            kids.setdefault(pid, []).append(nid)

    md = []

    def walk(nid, level):
        if nid not in en:
            return
        ind = '  ' * level
        md.append(f'{ind}- {en[nid]} · {de[nid]} · {int(nid[1:])}')
        for k in kids.get(nid, []):
            walk(k, level + 1)

    for top in roots:
        walk(top, 0)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md).rstrip() + '\n')
    print(f'{len(md)} entries -> {OUT}')


if __name__ == '__main__':
    main()