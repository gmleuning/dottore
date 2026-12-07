"""Round 2: reviewed picks (keep2.json) from sel2.jsonl -> new2.jsonl. German only where it matches (>= 0.75)."""
import json, re, emb, trim2, spell
from make_new import fix_en
S = [json.loads(l) for l in open('sel2.jsonl', encoding='utf-8')]
keep = json.load(open('keep2.json'))
EN = {
 29: 'The other, as opposed to the something, is itself a something and accordingly we call it "something else".',
 36: 'In being-there the determinacy is one with being and is at the same time posited as negation; this determinacy is limit, restriction. Thus, otherness is not something indifferent outside it, but its own moment.',
 556: "Thus, it likewise makes a difference to the objective side of crime whether the will's existence and determinacy in general is infringed throughout its entire extent, and hence in the infinity which corresponds to its concept (as in murder, slavery, religious coercion, etc.) or only in one part, and if so, in which of its qualitative determinations.",
 690: 'In this way, philosophy shows itself as a circle that goes back into itself; it does not have a beginning in the same sense as the other sciences, so that the beginning only has a relation to the subject who takes the decision to philosophise, but not to the science as such.',
}
REP2 = [('aetermines', 'determines'), ('u niversal', 'universal'), ('All ness', 'Allness'), ('con-cluding', 'concluding'),
        ('inunediate', 'immediate'), ('mainfoldness', 'manifoldness'), ('[bei siehl and', '[bei sich] and'),
        ('here.i In', 'here. In'), ('procurenlent', 'procurement'), ('ofmearls', 'of means'), ('satisfY', 'satisfy'),
        ('[Daseill]', '[Dasein]'), ('fomlalism', 'formalism'), ('fomi/y', 'family'), ('(/3)', '(β)'), ('(y)', '(γ)'),
        ('itselfi.e.', 'itself—i.e.'), ('[Sad ze]', '[Sache]'), ('[der Einzehzen]', '[der Einzelnen]'), ('husband/', 'husband'),
        ('splendorfomiliae', 'splendor familiae'), ('ch ildren', 'children'), ('o b ey', 'obey'), ('h on our', 'honour'),
        ('considera tion', 'consideration'), ('emotionsemotions', 'emotions—emotions'), ('pre eminent', 'pre-eminent'),
        ('Willkiir', 'Willkür'), ('[das Gewisse], I and', '[das Gewisse], and'), ('rIght act, m so far', 'right act, in so far'),
        ('realizes-Itself', 'realizes itself'), ('[Dasehl]', '[Dasein]'), ('rational. 6 This', 'rational. This'),
        ('customconstitutes', 'custom—constitutes'), ('aaion', 'action'), ('minute ly', 'minutely'), ('SophistslO', 'Sophists'),
        ('caIled', 'called'), (', IIO and', ', and'), ('qUite', 'quite'), ('given ness', 'givenness'), ('variouspredicates', 'various predicates'),
        ('behalfofall', 'behalf of all'), ('Statique chimique', 'Statique chimique'), ('selfcontradicting', 'self-contradicting'),
        ('whQ', 'who'), ('thing hood', 'thinghood'), ('connected ness', 'connectedness'), ('natural ness', 'naturalness')]
HEAD = re.compile(r'^(?:Philosophy of Right|Ethical Life|Abstract Right|Morality|World History)\s+(?:§\s?\S+\s+)?(?=[A-Z])')
def fix2(t):
    for a, b in REP2: t = t.replace(a, b)
    t = HEAD.sub('', fix_en(t)).strip()
    if t.startswith('itself is made responsible for them. - '): t = t.split(' - ', 1)[1]
    if not re.search(r'[.!?"”’\')\]…]$', t):
        cut = max(t.rfind('. '), t.rfind('? '), t.rfind('! '))
        t = t[:cut + 1] if cut > 60 else t.rstrip(' ,;:-–—') + ' …'
    return t
rows = []
for i in keep:
    x = dict(S[i]); x['en'] = fix2(EN.get(i, x['en'])); x['sel2'] = i
    if x['score'] >= 0.75:
        v = emb.embed([x['en']])[0]; de, sc = trim2.trim(x['en'], x['de'], v)
        x['de'] = spell.fix(de)[0]; x['score_trim'] = round(sc, 3)
    else:
        x['de'] = ''; x['de_src'] = ''; x['score_trim'] = 0
    rows.append(x)
with open('new2.jsonl', 'w', encoding='utf-8') as o:
    for x in rows: o.write(json.dumps(x, ensure_ascii=False) + '\n')
print(len(rows), 'rows;', sum(1 for x in rows if x['de']), 'with German')
