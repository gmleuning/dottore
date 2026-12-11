# To check

Open questions about the tree, kept here until they are settled. Each says what is wrong or doubtful, what the
sources say, and what the options are. Entry numbers are current as of the last edit of this list.

## Phenomenology

### 1. Freedom of Self-Consciousness (530) is nested under Recognitive Self-Consciousness (519)

Stoicism, Skepticism and the Unhappy Consciousness (531–533) sit as the third moment of b. Recognitive
Self-Consciousness, after the Struggle for Recognition (520) and Mastery and Servitude (526).

- **1807:** the chapter has two headed parts. A is lordship and bondage, B is the freedom of self-consciousness, and
  the two are coordinate. Harris (*Hegel's Ladder* I, chs. 7–9) reads the chapter as concept, judgment and
  syllogism: the introduction (life and desire) is the Concept of Self-Consciousness, A is its Judgment, and B, ending
  in the unhappy consciousness and its mediator (¶¶227–230; entry 533), is its Syllogism. On that reading 530 is
  the closing third moment of the whole chapter, not a sub-moment of recognition.
- **Encyclopaedia (§§424–437):** desire, recognitive self-consciousness and universal self-consciousness. Stoicism,
  Skepticism and the Unhappy Consciousness do not appear at all; §435 passes straight from the bondsman's work and
  fear (the beginning of wisdom) to universal self-consciousness.
- **Options:**
  - Keep as is. The Encyclopaedia, which the tree now prefers for articulation, gives no place of its own to the
    1807 B, and the triad under 519 then runs struggle, mastery, freedom.
  - Promote 530 to a fourth division of α. Self-Consciousness, beside desire, recognition and universal
    self-consciousness. This is faithful to 1807 but breaks the triad.
  - Move 530 to the head of c. Universal Self-Consciousness (534), as the 1807 shapes in which the bondsman's freedom
    is first universal in thought. This follows §435's transition, but no text places it there.

### 2. Reason's Certainty of Being All Reality (540) and the twelve entries under it (541–552)

This is the weakest block in the Phenomenology.

- **The structure is invented.** The twelve entries are three triads: Certainty (Subjective Reason), Substantial
  Knowledge (Objective Reason) and Spirit and Truth (Conceptual Reason). They are built almost entirely from
  Enz §439 and its Zusatz (the Berlin lectures), and their headings are not Hegel's.
- **They sit under the wrong text.** The heading above them stands for PhG ¶¶231–239, the opening of chapter V, which
  has a different articulation. Harris's moments for ¶¶231–239 are idealism's assertion ("I am all reality"),
  the category, the many categories, and empty idealism as absolute empiricism.
- **Duplication.** 539 (The Certainty and Truth of Reason) and 540 (Reason's Certainty of Being All Reality) say the
  same thing at two levels.
- **The risk.** These entries hold some of the thesaurus's largest general word lists: Knowledge (544),
  Cognition (548) and Truth (552). Any restructure has to rehome the words, not just the definitions.
- **Encyclopaedia (§§438–439):** Reason is one short section, the unity of consciousness and self-consciousness, and
  the truth that is in and for itself. Under the preference for the Encyclopaedia, the §439 material has a better
  claim than the 1807 headings, but only for one or two entries, not twelve.
- **Options:**
  - Rebuild 540 on ¶¶231–239 with Harris's four moments, and move the §439 material to one entry for the
    Encyclopaedia's Reason.
  - Keep the triads but relabel them as the Berlin lectures' articulation and merge 539 with 540.
  - In either case, decide first where Knowledge, Cognition and Truth belong. The Concept's Idea of Cognition
    (Logic) and Absolute Knowing are the obvious candidates.

## Logic

### 3. The Encyclopaedia's order is not preferred in the Logic of Essence

The preference for the Encyclopaedia's articulation was made for the Philosophy of Spirit. It should
not be carried over to the Logic without a check. The tree follows the Science of Logic there, and Henrich gives a
reason to keep it so, at least for the Doctrine of Essence.

- **The difference:** the Science of Logic opens Essence with Shine (*Schein*) and the three reflections: positing,
  external and determining (entries 90–96). Only then come the determinations of reflection, beginning with
  identity. The Encyclopaedia (§§112–115) starts straight from identity.
- **Henrich ("Hegels Logik der Reflexion", *Hegel im Kontext*):** he answers McTaggart's proposal to begin Essence
  with identity, as the Encyclopaedia does. The Encyclopaedia, he argues, is an outline and only the large Logic
  argues the transition. Without the reflection chapter, the shift from the immediacy of being to immediacy as the
  self-relation of negation is never made, and the determinations of reflection have nothing to come from.
- **His caution about 1831:** he notes that the reflection vocabulary in Being-for-self (entries 34–35) was largely
  added in the 1831 revision of the Doctrine of Being. Quotations there come from the revised text, so they read
  Essence back into Being.
- **Proposal:** keep the Science of Logic's order in the Logic. Leave this item open only in case the Encyclopaedia's
  order is wanted for the Logic too.

### 4. Alteration of Quantum (60): where Hegel's derivation is thin

Houlgate (pp. 152–7) argues that Hegel moves too quickly from the degree, which has its determinacy in other quanta,
to the claim that quantum must alter, and grounds the alteration instead in the quantum that is both extensive and
intensive. He admits Hegel's text does not say this. The definition of 60 follows Hegel's own sentence ("Ein Quantum
ist also seiner Qualität nach in absoluter Kontinuität mit seiner Äußerlichkeit", S. 259) and should stay as it is.
Recorded so that nobody imports Houlgate's reconstruction as Hegel's.

## Citations

### 5. Werke page numbers that could not be settled

`tools/cite/check_pages.py` checks the Werke page of every German quotation against the Werke text, and corrects
it where the printed page numbers are legible. The first run corrected 1,394 pages. The cause was
`prep_de.pages_of`, which gave each page as line index plus one median offset for the whole volume, so the numbers
drifted wherever a volume's file skipped or merged a page. The checker leaves two groups alone:

- **Garbled page numbers:** in each of these, the quotation sits on a stretch of garbled page numbers and the cited
  page is more than two pages from the estimate. Check each against a printed Werke.
  - 137, Werke 2, S. 29 (S. 25?)
  - 768, Werke 14, S. 88 (S. 91?)
  - 842 and 851, Werke 13, S. 11 (S. 14?)
  - 847, Werke 13, S. 182 (S. 186?)
  - 916, Werke 13, S. 107 and 108 (S. 110 and 111?)
  - 1047, Werke 15, S. 124 (S. 127?)
  - 1069, Werke 13, S. 120 (S. 123?)
  - 1267 and 1268, Werke 19, S. 12 (S. 52?)
  - 1317, Werke 2, S. 115 (S. 111?)
- **Not found:** 20 quotations could not be found exactly once in the Werke file, either because their wording
  departs from it or because they occur twice. Run the checker to list them.
