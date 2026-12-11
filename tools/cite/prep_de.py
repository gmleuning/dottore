"""Werke 1-20 (Suhrkamp, one page per line ending in its page number) -> sentences with volume, page, § and part.
Writes work/cite/de_sents.jsonl."""
import glob, json, os, re, statistics, collections
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.path.join(ROOT, 'work', 'cite', 'de_sents.jsonl')

OCRDIG = str.maketrans({'I': '1', 'l': '1', 'i': '1', 'O': '0', 'o': '0', 'J': '5', 'j': '5', 'y': '7', 'Y': '7',
                        't': '1', 's': '5', 'S': '5', 'f': '5', '/': '7', '*': '2', 'z': '2', 'Z': '2', 'g': '9', 'q': '9'})

def pnum(tok):
    if not 1 <= len(tok) <= 4: return None
    t = tok.translate(OCRDIG)
    return int(t) if t.isdigit() and any(c.isdigit() for c in tok) else None

ABBR = set('''d h z B u s f usf usw vgl S s Bd Bde Kap Anm ebd a O Nr etc ca bzw Hr Dr St i e g cf p pp ed lib cap v Chr n Jh
Jahrh Fr resp sc dgl ff Abs Aufl Ausg Hg hg Hrsg vol Vol sq sqq Th Tl Tom tom Aph Prop Def Lehrs Buch Erl Not Cap Sect Bdchn
Mt Mk Lk Joh Röm Kor Gal Eph Mos Ps Jes Jer Dan Gen Ex Lev Num Dtn Sam Kön Chron Spr Pred Weish Sir Matth Luc Marc
Diog Laert Plut Arist Met Phys Polit Eth Nic Cic Sext Emp Adv Math Pyrrh Hyp Simpl Procl Theol Plat Tim Phaedr Rep Parm
Soph Theaet Euthyd Gorg Prot Symp Leg Ep Herod Thuk Xen Mem Hom Il Od Hes Theog Op Aristoph Ran Nub Eurip Soph Ant
Oed Aesch Pers Eum Agam Pind Ol Pyth Virg Aen Georg Hor Ov Met Liv Tac Germ Ann Sen Lucr Plin Hist Nat Strab Paus Athen
Stob Ecl Clem Alex Strom Euseb Praep Ev Orig Aug Civ Tert Iren Thom Summ Cartes Spin Leibn Kant Krit Fichte Wiss Schell
Jac Hum Locke Ess Bacon Org Hobb Leviath Rousseau Contr Montesq Esp Volt Gibb Joh Müll Gesch Allg Litt Zeit Jen Abh Bl
Ztg Jhrg Jg Jahrg al Ders ders Sp Kol Zl Z'''.split())
ROMAN = re.compile(r'^[IVXLC]+$')
SPLIT = re.compile(r'([.!?][»«"\'’)\]]*)\s+(?=[A-ZÄÖÜ»„"(\[§])')
PARA = re.compile(r'§\s?(\d{1,3})(?=°?\s+(?!Anm|S\.|und|bis|u\.)[^\s),;\]])')
GLUED = re.compile(r'(?<=[a-zäöüßA-ZÄÖÜ.,;:»«)\]!?])(\d{1,2})(?=[\s,.;:)»«]|$)')

def sentences(text):
    parts, last = [], 0
    for m in SPLIT.finditer(text):
        end = m.end(1)
        before = text[last:m.start()].rstrip('.!?»«"\'’)]')
        w = re.split(r'[\s(\[„»"]', before)[-1] if before else ''
        if m.group(1).startswith('.') and (w in ABBR or len(w) == 1 or ROMAN.match(w) or w.isdigit()):
            continue
        parts.append((last, end)); last = m.end()
    parts.append((last, len(text)))
    return parts

def pages_of(path):
    """Each line's page number, read from its own end where legible, else from its neighbours. The local median over
    a window of lines (each neighbour's number minus its distance) outvotes a garbled or missing number; a single
    offset for the whole volume would drift wherever the file skips or merges a page."""
    pages = [l.strip() for l in open(path, encoding='utf-8').read().split('\n') if l.strip()]
    nums = [pnum(p.split()[-1]) for p in pages]
    out = []
    for i in range(len(pages)):
        est = [nums[j] - (j - i) for j in range(max(0, i - 6), min(len(pages), i + 7)) if nums[j] is not None]
        out.append(int(statistics.median(est)) if est else (out[-1] + 1 if out else 1))
    return pages, out

def strip_page(p):
    toks = p.split(' ')
    if toks and len(toks[-1]) <= 5: toks = toks[:-1]
    body = ' '.join(toks)
    marks = [m for m in GLUED.finditer(body) if 0 < int(m.group(1)) < 40]
    if marks:
        lo = min(int(m.group(1)) for m in marks)
        lastpos = max(m.end() for m in marks if int(m.group(1)) == lo)
        f = re.search(r'\s%d\s+(?=\S)' % lo, body[lastpos:])
        if f and len(body) - (lastpos + f.start()) < 0.7 * len(body):
            body = body[:lastpos + f.start()]
    return GLUED.sub('', body)

def main():
    vocab = collections.Counter()
    vols = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'txt', 'Hegel, GWF. Werke *.md'))):
        v = int(re.search(r'Werke (\d+)', f).group(1))
        pages, pno = pages_of(f)
        text, pmap = '', []
        for p, n in zip(pages, pno):
            b = strip_page(p)
            if text.endswith('-') and b[:1].islower(): text = text[:-1]
            elif text: text += ' '
            pmap.append((len(text), n)); text += b
        text = re.sub(r'(\w)- (?!und\b|oder\b|bis\b|als\b|wie\b|noch\b|sowie\b)([a-zäöüß])', r'\1\2', text)
        text = re.sub(r'\s+', ' ', text)
        vols[v] = (text, pmap, os.path.basename(f)[:-3])
        vocab.update(re.findall(r'[A-Za-zÄÖÜäöüß]+', text))
    def fixy(m):
        w = m.group(1)
        return w + ',' if vocab[w] > 20 and vocab[w + 'y'] < 3 else m.group(0)
    n = 0
    with open(OUT, 'w', encoding='utf-8') as out:
        for v, (text, pmap, name) in sorted(vols.items()):
            text = re.sub(r'\b([A-Za-zÄÖÜäöüß]{2,})y(?= )', fixy, text)
            starts = [s for s, _ in pmap]; import bisect
            para, part = '', ''
            spans = sentences(text)
            marks = {}
            if v in (7, 8, 9, 10):
                cand = [(m.start(), int(m.group(1))) for m in PARA.finditer(text)
                        if not re.search(r'(zu|vgl\.|s\.|S\.|in|nach|im|siehe|und|bis|§|Nr\.)\s*$', text[max(0, m.start() - 8):m.start()])]
                import bisect as B
                tails, prev, idx = [], [-1] * len(cand), []
                for k, (pos, num) in enumerate(cand):          # longest strictly increasing run of § numbers
                    j = B.bisect_left([cand[t][1] for t in idx], num)
                    if j > 0: prev[k] = idx[j - 1]
                    if j == len(idx): idx.append(k)
                    else: idx[j] = k
                k = idx[-1] if idx else -1
                while k >= 0: marks[cand[k][0]] = cand[k][1]; k = prev[k]
                cut = []
                for a, b in spans:
                    pts = [a] + sorted(p for p in marks if a < p < b)
                    cut += list(zip(pts, pts[1:] + [b]))
                spans = cut
            for a, b in spans:
                s = text[a:b].strip()
                if not s: continue
                lead = a + len(text[a:b]) - len(text[a:b].lstrip())
                if lead in marks: para, part = str(marks[lead]), ''
                if re.match(r'(Zusatz|Anmerkung)\b', s) and para: part = s.split()[0].rstrip('.')
                pg = pmap[max(0, bisect.bisect_right(starts, a) - 1)][1]
                out.write(json.dumps({'v': v, 'i': n, 'p': pg, 's': para, 'z': part, 't': s}, ensure_ascii=False) + '\n'); n += 1
    print(n, 'sentences ->', OUT)

if __name__ == '__main__':
    main()
