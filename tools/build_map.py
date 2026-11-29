"""Write the map as a nested outline of numbered English and German entry names.
Run from the project root:  python tools/build_map.py
Output: work/text/dottore_map.md (text, not published). Follows the map on the page (tools/dottore_page.html, #map):
the same tree (data/hegel_nodes.csv) and names (data/dottore.csv).
"""
import csv, os, re
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # run from the project root
OUT = os.path.join('work', 'text', 'dottore_map.md')


def trim(s):
    """Head without parentheticals, [Tetrad] tags or quotation marks (build_dottore.trim)."""
    s = s.split(';')[0]
    s = re.sub(r'\s*[(\[][^)\]]*[)\]]', '', s).replace('"', '')
    return re.sub(r'\s+', ' ', s).strip()


def main():
    rows = list(csv.DictReader(open('data/dottore.csv', encoding='utf-8-sig')))
    nodes = {r['node_id']: r for r in csv.DictReader(open('data/hegel_nodes.csv', encoding='utf-8-sig'))}

    # head names as on the page: trimmed, unless trimming would make two heads identical
    seen = {}
    for r in rows: seen.setdefault((trim(r['Head (German)']), trim(r['Head'])), []).append(r['node_id'])
    clash = {n for v in seen.values() if len(v) > 1 for n in v}
    en, de = {}, {}
    for r in rows:
        n = r['node_id']
        en[n] = r['Head'] if n in clash else trim(r['Head'])
        de[n] = r['Head (German)'].split(';')[0].strip() if n in clash else trim(r['Head (German)'])
        if n in clash: de[n] = re.sub(r'\s*\(Gotama.*', '', de[n])

    kids = {}
    for nid, nd in nodes.items(): kids.setdefault(nd['parent_id'], []).append(nid)

    md = []

    def walk(nid, level):
        ind = '  ' * level
        md.append(f"{ind}{int(nid[1:])}. {en[nid]} · {de[nid]}")
        for k in kids.get(nid, []): walk(k, level + 1)

    for top in kids.get('', []): walk(top, 0)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md) + '\n')
    print(f'{len(nodes)} entries -> {OUT}')


if __name__ == '__main__':
    main()
