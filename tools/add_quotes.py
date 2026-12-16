"""Add quotations and phrases chosen by hand from one text, kept in a quotation sheet in tools/quotes/.

    python tools/add_quotes.py tools/quotes/wastebook.txt            # check the sheet against the texts in data/txt
    python tools/add_quotes.py tools/quotes/wastebook.txt --apply    # check, then write into entries/

A sheet is a header followed by one block per quotation (format in docs/making.md, "Adding quotations from a text by hand"):

    Title: Aphorisms from the Wastebook          the work as Texts and the English source line name it
    Translator: Klein, Roochnik and Tucker
    EN-file: data/txt/....pdf                    the translation (pdf or txt)
    DE-cite: Jenaer Schriften, Werke 2, S. {page}   the German source line
    DE-location: Werke 2, S. {page}               the location under the text's title in Texts
    DE-file: data/txt/Hegel, GWF. Werke 02 Jenaer Schriften.md
    Order: same                                  the translation keeps the German order (lets the check catch mispairings)

    ## H0609 The Truth of Enlightenment
    Page: 540
    EN: A party may be said to exist when it falls apart internally. … For in falling apart ...
    Shown: (optional) the English as the page shows it, when the translation is revised; the source line then says "rev."
    DE: Eine Partei ist dann, wenn sie in sich zerfällt. … Denn im Zerfallen ...
    Phr: (optional, repeatable) a phrase for the entry's Phr row, with its attribution in brackets
    Note: (optional) why the quotation is filed here; not written to the entry
    Title: (optional) the piece within the work, when the sheet covers several (each poem of a group, say)

    Tr: (optional) an unsourced translation of a quotation that stands in the original alone (no EN)

A block without EN is a German-only citation, and a sheet with no EN-file or Translator has only such blocks (no current translation covers it). " … " separates the parts of a cut
quotation; each part must be found in the text, in order. The check:
  * every EN part occurs in the translation, every DE part on the given page (or the next), allowing for OCR
    slips and footnotes in the source (95% of the characters must match; corrections are listed);
  * with Order: same, the quotations come in the same order in both texts, so an English sentence paired with the
    German of another aphorism shows up as out of order;
  * the entry exists, and a quotation or phrase it already has is skipped.

A sheet of commentary (Hyppolite, say) goes to the entries' Secondary field, below Hegel's passages, instead of
Citations and Texts. Its header says so and names the original's language, which then replaces DE in the field names:

    Title: Logique et existence
    Section: Secondary
    Orig: FR                                     blocks give the quotation as FR:, the header FR-file and FR-cite
    FR-file: work/txt/Hyppolite, Jean. 1953 Logique et existence.md
    FR-cite: Jean Hyppolite, Logique et existence (1953), p. {page}

    ## H0001 Logic
    Page: 3
    FR: La Logique hégélienne part d'une identification de la pensée et de la chose pensée.
    Tr: Hegel's Logic starts from an identification of thought and the thing thought.

An English commentary takes `Orig: EN` (blocks give EN:, the header EN-file and EN-cite) and needs no Tr.
A Secondary block may add `Field: Reserve` (kept in the entry file, not shown: for an entry that already shows ten (Marx gets two more)
commentators) and `Work:` (filled into a `{work}` in the cite line, for a sheet that covers several pieces in one book).
"""
import difflib, os, re, subprocess, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import entries as E  # noqa: E402

CUT = ' … '


def norm(s):
    """letters and digits only, lower case, accents kept apart from their letters removed"""
    s = unicodedata.normalize('NFKC', s).replace('ß', 'ss').replace('ſ', 's')
    s = re.sub(r'(\w)- (?=[a-zäöü])', r'\1', s)                  # a word broken across a line: "anneh- men"
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if c.isalnum() and not unicodedata.combining(c))


def read_sheet(path):
    head, blocks, cur = {}, [], None
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#') and not line.startswith('## '): continue
        if line.startswith('## '):
            cur = {'node': line[3:].split()[0], 'line': n, 'Phr': []}; blocks.append(cur); continue
        m = re.match(r'([A-Za-z-]+):\s*(.*)$', line)
        if not m: raise SystemExit(f'{path}:{n}: not a field: {line[:60]!r}')
        k, v = m.groups()
        if cur is None: head[k] = v
        elif k == 'Phr': cur['Phr'].append(v)
        else: cur[k] = v
    return head, blocks


def english(path):
    path = os.path.join(ROOT, path)
    if path.endswith('.pdf'):
        return subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True, check=True).stdout
    return open(path, encoding='utf-8').read()


OCR_DIGITS = str.maketrans('SOolIB', '500118')


def werke_pages(path):
    """page number -> text, from a file with one printed page per line ending in its number (the Werke in data/txt).
    OCR spoils some numbers ('55°', '$66', '*34') and section ends carry none, so each line takes its position plus
    the offset (number minus position) most of its neighbours agree on."""
    lines = [l.strip() for l in open(os.path.join(ROOT, path), encoding='utf-8') if l.strip()]
    raw = [int(m.group(1)) if (m := re.search(r'(\d+)\s*$', l)) else None for l in lines]
    out = {}
    for i, l in enumerate(lines):
        offs = [raw[k] - k for k in range(max(0, i - 4), min(len(raw), i + 5)) if raw[k] is not None]
        if not offs: continue
        mid = sorted(offs)[len(offs) // 2]
        best = max(set(offs), key=lambda o: (offs.count(o), -abs(o - mid)))
        if offs.count(best) < 2: continue
        own = raw[i] - i if raw[i] is not None else None
        if own is not None and abs(own - best) <= 3 and offs.count(own) >= 2:
            num = raw[i]                                # its own number, confirmed by a neighbour (a jump at a section)
        else:
            num = i + best
            tail = lines[i].split()[-1].translate(OCR_DIGITS)   # '*34', '*3S', '10/': a nearby number, garbled
            if sum(c.isdigit() for c in tail) >= 2:
                fits = [n for n in range(num - 3, num + 4) if n not in out and len(str(n)) == len(tail)
                        and all(not c.isdigit() or c == d for c, d in zip(tail, str(n)))]
                if fits: num = min(fits, key=lambda n: abs(n - num))
            if num in out: num += 1                     # a section end without a number, after its last page
        out.setdefault(num, l)
    return out


def find(part, text, start=0):
    """position of part in text (both normalized) from start, allowing 5% damage. -> (pos, end, diffs) or None;
    diffs lists what differs (quotation -> source), empty when the part occurs as it is"""
    p, t = norm(part), text
    i = t.find(p, start)
    if i >= 0: return i, i + len(p), []
    k = min(24, max(8, len(p) // 4))
    for off in sorted({0, len(p) // 3, 2 * len(p) // 3, max(0, len(p) - k)}):
        for a in re.finditer(re.escape(p[off:off + k]), t[start:]):
            i = max(start, start + a.start() - off - 40)
            window = t[i:i + int(len(p) * 1.5) + 400]
            sm = difflib.SequenceMatcher(None, p, window, autojunk=False)
            blocks = [b for b in sm.get_matching_blocks() if b.size >= 3]
            if sum(b.size for b in blocks) >= 0.95 * len(p):
                b0, b1 = blocks[0], blocks[-1]
                sm = difflib.SequenceMatcher(None, p, window[b0.b - b0.a:b1.b + b1.size + (len(p) - b1.a - b1.size)], autojunk=False)
                diffs = [f'{p[i1:i2]!r}->{sm.b[j1:j2]!r}' for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
                return i + b0.b - b0.a, i + b1.b + b1.size, diffs
    return None


def locate(quote, text):
    """every part of a cut quotation, in order. -> (first pos, all exact) or None"""
    pos, first, diffs = 0, None, []
    for part in quote.split(CUT):
        hit = find(part.strip(' …'), text, pos)
        if not hit: return None
        first = hit[0] if first is None else first
        pos = hit[1]; diffs += hit[2]
    return first, diffs


def orig(head):
    """the field name of the original-language quotation: DE, or what the header's Orig names (FR for Hyppolite)"""
    return head.get('Orig', 'DE').upper()


def check(head, blocks):
    N = E.nodes()
    O = orig(head)
    en_text = norm(english(head['EN-file'])) if head.get('EN-file') else ''
    if not os.path.exists(os.path.join(ROOT, head[f'{O}-file'])):
        raise SystemExit(f"{head[f'{O}-file']} is missing (a text kept out of the repository: see the sheet's header)")
    pages = werke_pages(head[f'{O}-file'])
    secondary = head.get('Section') == 'Secondary'
    errors, notes, order = [], [], []
    for b in blocks:
        where = f"block at line {b['line']} ({b['node']})"
        if b['node'] not in N: errors.append(f'{where}: no such entry'); continue
        if O not in b or 'Page' not in b: errors.append(f'{where}: needs Page and {O}'); continue
        if secondary and O != 'EN' and b.get('EN'): errors.append(f'{where}: a Secondary sheet takes Tr, not EN'); continue
        if b.get('Tr') and b.get('EN'): errors.append(f'{where}: Tr is for a quotation with no EN'); continue
        page = int(re.match(r'\d+', b['Page']).group())      # '422–423' for a quotation across a page break
        de_text = norm(' '.join(pages.get(p, '') for p in (page, page + 1)))
        hit = locate(b[O], de_text)
        if not hit: errors.append(f'{where}: {O} not found on page {page} of {head[f"{O}-file"]}'); continue
        if hit[1]: notes.append(f'{where}: {O} differs from the source text: ' + ', '.join(hit[1])[:300])
        de_pos = page * 10 ** 6 + hit[0]
        if b.get('EN') and O != 'EN':
            eh = locate(b['EN'], en_text)
            if not eh: errors.append(f'{where}: English not found in the translation'); continue
            if eh[1]: notes.append(f'{where}: English differs from the translation: ' + ', '.join(eh[1])[:300])
            order.append((de_pos, eh[0], where))
    if head.get('Order') == 'same':
        order.sort()
        for (d1, e1, w1), (d2, e2, w2) in zip(order, order[1:]):
            if e2 < e1: errors.append(f'{w2}: comes after {w1} in the German but before it in the English: check the pairing')
    return errors, notes


def apply(head, blocks):
    if head.get('Section') == 'Secondary': return apply_secondary(head, blocks)
    entries, changed = E.load(), set()
    title, tr = head['Title'], head.get('Translator')
    de_src = lambda p: head['DE-cite'].format(page=p)       # noqa: E731
    de_loc = lambda p: head['DE-location'].format(page=p)   # noqa: E731
    added_c = added_p = 0
    for b in blocks:
        e, nid = entries[b['node']], b['node']
        title = b.get('Title', head['Title'])
        cites = e.get('Citations', '').split('\n') if e.get('Citations') else []
        have = {norm(l[len(E.DE):] if l.startswith(E.DE) else l) for l in cites if not l.startswith(E.CITE)}
        if norm(b['DE']) not in have and norm(b.get('Shown') or b.get('EN') or '') not in have:
            if b.get('EN'):
                rev = ', rev.' if b.get('Shown') else ''
                cites += [b.get('Shown') or b['EN'], f'{E.CITE}{title} (tr. {tr}{rev})', E.DE + b['DE'], E.CITE + de_src(b['Page'])]
            else:
                cites += [b['DE'], E.CITE + de_src(b['Page'])] + ([E.TR + b['Tr']] if b.get('Tr') else [])
            e['Citations'] = '\n'.join(cites); added_c += 1; changed.add(nid)
            texts = e.get('Texts', '').split('\n') if e.get('Texts') else []
            loc = E.SUB + de_loc(b['Page'])
            if title not in texts: texts += [title, loc]
            else:
                i = texts.index(title) + 1
                while i < len(texts) and texts[i].startswith(E.SUB): i += 1
                if loc not in texts[texts.index(title):i]: texts.insert(i, loc)
            e['Texts'] = '\n'.join(texts)
        if b['Phr']:
            phr = E.to_lines('Phr', e['Phr']) if e.get('Phr') else []
            for p in b['Phr']:
                if '; ' in p: raise SystemExit(f'{nid}: a phrase cannot contain "; ": {p}')
                if norm(p) not in {norm(x) for x in phr}:
                    phr.append(p); added_p += 1; changed.add(nid)
            e['Phr'] = E.from_lines('Phr', phr)
    n = E.save(entries, only=changed)
    print(f'{added_c} citations and {added_p} phrases added; {n} entry files rewritten')


def apply_secondary(head, blocks):
    """commentary: the original, its source line and an unsourced translation, into the entry's Secondary field"""
    entries, changed, O = E.load(), set(), orig(head)
    added = 0
    for b in blocks:
        e, nid = entries[b['node']], b['node']
        field = b.get('Field', 'Secondary')                 # 'Reserve' keeps it in the entry file only, off the page
        lines = e[field].split('\n') if e.get(field) else []
        have = {norm(l) for f in ('Secondary', 'Reserve') for l in (e.get(f) or '').split('\n')
                if not l.startswith((E.CITE, E.TR, E.DE))}
        if norm(b[O]) in have: continue
        cite = head[f'{O}-cite'].format(page=b['Page'], work=b.get('Work', ''))
        lines += [b[O], E.CITE + cite] + ([E.TR + b['Tr']] if b.get('Tr') else [])
        e[field] = '\n'.join(lines); added += 1; changed.add(nid)
    n = E.save(entries, only=changed)
    print(f'{added} secondary citations added; {n} entry files rewritten')


if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    head, blocks = read_sheet(sys.argv[1])
    errors, notes = check(head, blocks)
    for x in notes: print('note:', x)
    for x in errors: print('ERROR:', x)
    print(f'{len(blocks)} blocks checked, {len(errors)} errors')
    if errors: sys.exit(1)
    if '--apply' in sys.argv: apply(head, blocks)
