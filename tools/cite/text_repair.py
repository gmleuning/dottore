"""Repair OCR and typesetting debris in the quotations. Four passes, each conservative:

  ocr       German words the OCR misread. A word is corrected when it is unknown (not in wordfreq's German, at most
            twice in the whole Werke text) and one letter, changed in a way OCR typically confuses (h/b, n/u, e/c, f/t,
            j/f, i/l, r/t, T/I, a lost umlaut), gives a word the Werke uses ten times or more: Zuknnft -> Zukunft,
            Wirkliehe -> Wirkliche, Selbstgefuhl -> Selbstgefühl. Inflections (Kröpfen, eitlem) are not one-letter
            OCR confusions and are left alone. Applies to German lines, German-only quotations and bracketed German
            inside English ([fgeistig]).
  headings  section numbers and headings the Werke text runs into a German line ('… ist Verschiedenheit. 2. Die
            Verschiedenheit 1. Die Identität zerfällt …'). The German is re-trimmed to the part the English renders
            (trim2, heading-aware); where a numbered heading is still inside, the line is split there and the side that
            renders the English is kept. The result is always a piece of the old German, and is kept only if it
            renders the English at least as well (within 0.02).
  cut       German lines cut off after an abbreviation ('… mit dem Inhalt der Einzelheit, d.'): completed from the
            Werke text to the end of the sentence; a section letter left dangling after the last full stop ('… dem
            Eins. a.') is removed.
  notes     footnote numbers left in an English quotation ('under the heading of “difference.”28').

Writes text_repair.tsv (every change); with --apply rewrites the entries. Run from work/cite:
    python text_repair.py [--apply]"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import entries

WORD = re.compile(r"[A-Za-zÄÖÜäöüß]+")
CONF = {('h', 'b'), ('b', 'h'), ('n', 'u'), ('u', 'n'), ('e', 'c'), ('c', 'e'), ('f', 't'), ('t', 'f'), ('j', 'f'),
        ('i', 'l'), ('l', 'i'), ('r', 't'), ('t', 'r'), ('T', 'I'), ('F', 'r'), ('a', 'ä'), ('o', 'ö'), ('u', 'ü'),
        ('ö', 'ä'), ('A', 'Ä'), ('O', 'Ö'), ('U', 'Ü'), ('i', 't'), ('c', 'o')}
MARK = re.compile(r'(?:(?<=^)|(?<=[.:;!?]\s))(?:\d|[IVX]+|[a-zα-ω])[.)]\s+(?=[A-ZÄÖÜ])')
ENDABBR = re.compile(r'(?:\b[a-z]|\b[IVX]+|\bvgl|\bbzw|\bebd|\bBd|\bO)\.$')   # d. i., II., vgl.
ABBR = re.compile(r'(?<![.!?])\s(?:d|z|vgl|bzw|ebd|resp|u)\.$')   # an abbreviation the line was cut after
LETTER = re.compile(r'(?<=[.!?])\s+(?:[a-e]|[α-ε]|[IVX]+|\d)\.$')   # a dangling section letter after a full stop

def load_corpus():
    S = [json.loads(l) for l in open(os.path.join(HERE, 'de_sents.jsonl'), encoding='utf-8')]
    C = collections.Counter(t for s in S for t in WORD.findall(s['t']))
    return S, C

def ocr_fix(text, C, zf, log):
    def fix(m):
        w = m.group()
        if len(w) < 4 or C[w] > 2 or zf(w.lower(), 'de') > 0: return w
        best = None
        for i, ch in enumerate(w):
            for a, b in CONF:
                if a != ch: continue
                v = w[:i] + b + w[i + 1:]
                if C[v] >= 10 and (best is None or C[v] > C[best]): best = v
        if best: log.append((w, best)); return best
        return w
    return WORD.sub(fix, text)

def plain(t): return re.sub(r'\s*…\s*', ' ', t).strip()

def heading_fix(en, de, emb, trim):
    ev, dv = emb.embed([plain(en), plain(de)]); s0 = float(ev @ dv)
    w, s1 = trim(plain(en), de, ev)
    cand = [(s1, w)]
    m = MARK.search(plain(w)[1:])
    if m:                                           # a numbered heading still inside: keep the side that renders the English
        p = plain(w); k = m.start() + 1
        sides = [p[:k].strip(), re.sub(r'^\S+\s+', '', p[k:]).strip()]
        sides = [s for s in sides if len(s) > 25]
        if sides:
            V = emb.embed(sides)
            for s, v in zip(sides, V): cand.append((float(v @ ev), s))
    s, new = max(cand)
    new = LETTER.sub('', new.rstrip())              # a section letter left dangling at the end
    if plain(new).replace(' ', '') not in plain(de).replace(' ', '') or s < s0 - 0.02: return None
    if plain(new) == plain(de): return None
    body = new.lstrip('… ')
    if re.match(r'[a-zäöü(]|[A-ZÄÖÜ][a-z]{0,2}\.,?\s', body) and not re.match(r'[a-zäöü(]|[A-ZÄÖÜ][a-z]{0,2}\.,?\s', re.sub(r'^(?:[a-zα-ω]|\d|[IVX]+)[.)]\s+', '', de.lstrip('… '))):
        return None                                  # would start inside a sentence or an abbreviation (a. a. O., Bd.)
    if ENDABBR.search(new.rstrip(' …')) and not ENDABBR.search(de.rstrip(' …')):
        return None                                  # would end on an abbreviation or an enumeration (d. i., II.)
    if not new.startswith('…') and re.match(r'[a-zäöü]', new): new = '… ' + new        # begins inside a sentence
    if not re.search(r'[.!?»«"“”)…]$', new.rstrip()): new = new.rstrip(' ,;:') + ' …'   # ends inside one
    return new, round(s0, 3), round(s, 3)

def complete(de, S):
    """finish a German line cut after an abbreviation from the Werke text"""
    tail = plain(de)[-40:]
    for s in S:
        k = s['t'].find(tail)
        if k < 0: continue
        rest = s['t'][k + len(tail):]
        m = re.search(r'(?<![A-ZÄÖÜ]\.)(?<!\b[a-zäöü]\.)[.!?](?=\s+[A-ZÄÖÜ„»-]|\s*$)', rest)
        if m and m.end() < 300: return de.rstrip() + rest[:m.end()]
        return None
    return None

NOTE = re.compile(r'(?<=[a-z][.,;:!?][”’"])\d{1,3}(?=[\s…]|$)|(?<=[a-z][”’"])\d{1,3}(?=[\s…]|$)|(?<=[a-z][.,;:])\d{1,3}(?=\s+[A-Z“‘]|\s*…|$)')

def main(apply):
    from wordfreq import zipf_frequency as zf
    import emb
    from trim2 import trim
    S, C = load_corpus()
    E = entries.load(); rows = []; changed = set(); n = collections.Counter()
    for nid, e in E.items():
        if not e.get('Citations'): continue
        L = e['Citations'].split('\n'); last = None
        for i, l in enumerate(L):
            kind = 'de' if l.startswith('DE: ') else 'src' if l.startswith('— ') else 'q'
            if kind == 'src': continue
            new = l
            german_q = kind == 'q' and i + 1 < len(L) and 'Werke' in L[i + 1] and not (i + 2 < len(L) and L[i + 2].startswith('DE: '))
            if kind == 'de' or german_q:
                log = []; new = ocr_fix(new, C, zf, log)
                for a, b in log: rows.append(('ocr', nid, a, b)); n['ocr'] += 1
                if german_q: last = None
            elif kind == 'q':                       # bracketed German inside an English quotation
                log = []; new = re.sub(r'\[[^\]]+\]', lambda m: ocr_fix(m.group(), C, zf, log), new)
                for a, b in log: rows.append(('ocr', nid, a, b)); n['ocr'] += 1
                m = NOTE.search(new)
                if m and '§' not in new[max(0, m.start() - 3):m.start()]:
                    rows.append(('notes', nid, new[max(0, m.start() - 25):m.end()], '')); n['notes'] += 1
                    new = NOTE.sub('', new)
                last = new
            if kind == 'de' and last and MARK.search(plain(new)) and not re.search(r'\b1\. [a-zäöü]', new):   # not Hegel's own numbered list
                r = heading_fix(last, new[4:], emb, trim)
                if r:
                    rows.append(('headings', nid, new[4:200], f'{r[0][:200]}  [{r[1]} -> {r[2]}]')); n['headings'] += 1
                    new = 'DE: ' + r[0]
            if kind == 'de' and LETTER.search(new):
                rows.append(('cut', nid, new[-60:], LETTER.sub('', new)[-60:])); n['cut'] += 1; new = LETTER.sub('', new)
            if kind == 'de' and ABBR.search(new):
                done = complete(new, S)
                if done:
                    rows.append(('cut', nid, new[-60:], done[-120:])); n['cut'] += 1; new = done
            if new != l: L[i] = new; changed.add(nid)
        if nid in changed: e['Citations'] = '\n'.join(L)
    with open(os.path.join(HERE, 'text_repair.tsv'), 'w', encoding='utf-8') as o:
        o.write('pass\tnid\told\tnew\n')
        for r in rows: o.write('\t'.join(r) + '\n')
    print(dict(n), len(changed), 'entries')
    if apply:
        bad = entries.check({k: E[k] for k in changed})
        if bad: sys.exit(f'would not round-trip: {bad[:10]}')
        print(entries.save(E, only=changed), 'files changed')

if __name__ == '__main__':
    main('--apply' in sys.argv)
