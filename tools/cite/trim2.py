"""Trim a German span to the part an English quotation renders: clause- and heading-aware windows, length-penalized."""
import math, re
import numpy as np
import emb

END = '.!?'
CAP = re.compile(r'[A-ZÄÖÜ„»]')

def units(text):
    """(start, end) character spans of clauses."""
    cuts = [0]
    for m in re.finditer(r'(?<=[.;:!?,])\s+|\s+[–—-]\s+|\s+(?=§\s?\d)', text):
        cuts.append(m.end())
    cuts.append(len(text))
    return [(a, b) for a, b in zip(cuts, cuts[1:]) if text[a:b].strip()]

def starts_in(text, a, b, n=12):
    """extra start points inside a clause: capitalized words after an unpunctuated run (headings)"""
    out = []
    for k, m in enumerate(re.finditer(r'\S+', text[a:b])):
        if k == 0: continue
        if k > n: break
        if CAP.match(m.group()) and not re.search(r'[,;:]$', text[a:a + m.start()].rstrip()):
            out.append(a + m.start())
    return out

FUNC = r'(?:Der|Die|Das|Den|Dem|Des|Ein|Eine|Einer|Es|Er|Sie|Dies|Diese|Dieser|Dieses|In|Im|Wenn|Indem|So|Aber|Denn|Was|Wie|Man|Wir|Ich|Hier|Daß|Dass|Als|Mit|Auf|Nach|Bei|Durch)'
def boundaries(text):
    """capitalized function words after an unpunctuated word: a heading (or § number) ends there"""
    out = [m.start(2) for m in re.finditer(r'(\S+)\s+(' + FUNC + r')\b', text) if not re.search(r'[.!?:;,»«"“”)\]]$', m.group(1))]
    # a heading whose last word opens the sentence: "B. Nichts Nichts, das reine ..." / "Das Dasein Dasein ist ..."
    out += [m.start(2) for m in re.finditer(r'\b([A-ZÄÖÜ][a-zäöüß]+)\s+(\1)\b', text)]
    # "Anmerkung 1 Nichts pflegt ..." / "Zusatz. Die ..." : the remark's text starts after the label
    out += [m.end() for m in re.finditer(r'\b(?:Anmerkung|Zusatz)(?:\s+(?:\d+|[il]))?[.:]?\s+(?=[A-ZÄÖÜ„»])', text)]
    return sorted(set(out))

def clean(w):
    w = re.sub(r'^§\s?\d+\S*\s+', '', w).strip()
    w = re.sub(r'^(?:[A-Ea-e]|[IVX]+)[.)]\s+', '', w)
    return w.rstrip(',;:–— ')

def trim(en, de, en_vec):
    de = de.strip()
    L = len(en); us = units(de)
    bd = boundaries(de)
    starts = [(x, True) for x in bd]
    for a, b in us: starts.append((a, False))   # (capitalized-word starts dropped: German nouns are capitalized)
    ends = [b for a, b in us]
    wins = []
    for s, heading in starts:
        for e in ends:
            if e <= s: continue
            if any(s < x < e for x in bd): continue
            w = clean(de[s:e])
            if len(w) < 0.7 * L: continue
            if len(w) > 2.0 * L + 30: break
            wins.append((s, e, heading, w))
    if not wins: return de, float(emb.embed([de[:1500]])[0] @ en_vec)
    wins = wins[:400]
    V = emb.embed([w for *_, w in wins])
    cos = V @ en_vec
    pen = np.array([abs(math.log(len(w) / (1.12 * L))) for *_, w in wins])
    k = int(np.argmax(cos - 0.2 * pen))
    s, e, heading, w = wins[k]
    pre = de[:s].rstrip(' "»„«')
    if s > 0 and not heading and pre and pre[-1] not in END: w = '… ' + w
    if e < len(de) and w[-1] not in END + '»«"': w = w + ' …'
    return w, float(cos[k])
