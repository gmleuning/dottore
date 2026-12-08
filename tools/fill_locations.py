"""Give a location to every work that an entry's Texts list names without one.

A work listed in Texts with no location under it (H0099: 'Nuremberg and Heidelberg Writings') tells the reader
nothing they can look up. Where the entry quotes that work, the quotation supplies the location: the English source's
own location if it has one (a § or ¶, or a section path such as 'Unconscious Symbolism › Symbolism Proper'),
otherwise the page of the German in the Suhrkamp Werke, the standard reference ('Werke 4, S. 117'). A work the entry
does not quote is left as it is and listed, since no location can be read off. At most four locations per work.

Usage: python tools/fill_locations.py [--apply]   (without --apply: report only)"""
import re, sys, collections
import entries

EN_WORK = {1: 'Early Writings', 2: 'Jena Writings', 3: 'The Phenomenology of Spirit', 4: 'Nuremberg and Heidelberg Writings',
           5: 'The Science of Logic', 6: 'The Science of Logic', 7: 'The Philosophy of Right', 8: 'The Encyclopaedia Logic',
           9: 'The Philosophy of Nature', 10: 'The Philosophy of Mind', 11: 'Berlin Writings', 12: 'The Philosophy of History',
           13: 'Aesthetics', 14: 'Aesthetics', 15: 'Aesthetics', 16: 'Lectures on the Philosophy of Religion',
           17: 'Lectures on the Philosophy of Religion', 18: 'Lectures on the History of Philosophy',
           19: 'Lectures on the History of Philosophy', 20: 'Lectures on the History of Philosophy'}
SUB = entries.SUB

def cites(text):
    """[(english source or None, german source or None)] per quotation"""
    out, last = [], None
    for l in text.split('\n'):
        if l.startswith('DE: '): last = 'de'
        elif l.startswith('— '):
            if last == 'de': out[-1][1] = l[2:]
            else: out[-1][0] = l[2:]
        else: out.append([None, None]); last = 'en'
    for c in out:                                  # a German-only quotation: its one source is the Werke
        if c[0] and 'Werke' in c[0] and c[1] is None: c[0], c[1] = None, c[0]
    return out

def en_location(src, work):
    """the location in an English source line, if it has one: 'Aesthetics, A › B (tr. Knox)' -> 'A › B'"""
    s = re.sub(r'\s*\(tr\.[^)]*\)\s*$', '', src)
    rest = s[len(work):] if s.startswith(work) else ''
    rest = re.sub(r'^\s*\d{4}[–-]\d+', '', rest).strip(' ,')        # the lecture year (1825–6) is not a location
    return rest if re.search(r'[§¶›]|\d', rest) else ''

def de_location(src):
    m = re.search(r'(§\s?\d+[^,]*), Werke', src)
    if m: return m.group(1)
    m = re.search(r'Werke (\d+), S\. (\d+)', src)
    return f'Werke {m.group(1)}, S. {m.group(2)}' if m else ''

def locations(work, cs):
    out = []
    for en, de in cs:
        vol = re.search(r'Werke (\d+)', de or '')
        mine = (en and re.sub(r'\s*\(tr\..*', '', en).startswith(work)) or \
               (not en and vol and EN_WORK.get(int(vol.group(1))) == work)
        if not mine: continue
        loc = (en_location(en, work) if en else '') or (de_location(de) if de else '')
        if loc and loc not in out: out.append(loc)
    return out[:4]

def main(apply):
    E = entries.load(); changed, filled, left = [], collections.Counter(), collections.Counter()
    for nid, e in E.items():
        if not e.get('Texts'): continue
        T = e['Texts'].split('\n'); cs = cites(e.get('Citations', '')); out = []; hit = False
        for i, t in enumerate(T):
            out.append(t)
            if t.startswith(SUB) or (i + 1 < len(T) and T[i + 1].startswith(SUB)): continue
            locs = locations(t, cs)
            if locs:
                out += [SUB + l for l in locs]; hit = True; filled[t] += 1
                print(f'{nid} {t}: ' + ' | '.join(locs))
            else: left[t] += 1
        if hit: e['Texts'] = '\n'.join(out); changed.append(nid)
    print(sum(filled.values()), 'works given locations in', len(changed), 'entries;', sum(left.values()),
          'still without (not quoted in the entry):', dict(left.most_common(8)))
    if apply:
        bad = entries.check({k: E[k] for k in changed})
        if bad: sys.exit(f'would not round-trip: {bad[:10]}')
        print(entries.save(E, only=changed), 'files changed')

if __name__ == '__main__':
    main('--apply' in sys.argv)
