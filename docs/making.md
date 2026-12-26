# Making Dottore: the corpus, the build and the tools

How the book is edited and built. The project README describes the book itself. The book is **Dottore**. Tools can be run from anywhere (they `chdir` to the project folder themselves). The project is a
git repository: commit after each round of edits.

Two kinds of folder: the book's source and what builds it are in the repository; everything preparatory
lives in `work/`, which is git-ignored and never uploaded.

```text
dottore/
├── entries/       THE BOOK: one plain-text file per entry (H0393_the-feeling-soul.txt), glosses included. Edit here.
├── data/          what the build reads besides entries/: hegel_nodes.csv (the system's structure: numbering,
│                  names, parents), native_scripts/ (original scripts for foreign words); dottore.csv is
│                  built from entries/, never edit it
├── tools/         the build: build_dottore.py, build_thesaurus.py, build_play.py, entries.py, convert.py, native_script.py, publish_site.py, sitepath.py and
│                  the page's interface source dottore_page.html
├── docs/          this file
└── work/          LOCAL ONLY (git-ignored): preparatory and superseded work
    ├── text/      dottore.md and dottore_map.md, text copies of the page
    ├── work/review/    proposal sheets, applied/ (every sheet already merged), raid/ (the Roget raid's tables)
    ├── sources/   outside texts the book was made from: rogets1911.txt, the outlines, roget/ tables and placements
    ├── tools/     generators and research scripts (raid, WordNet, frequency, review application)
    ├── design/    logo drafts and reference images
    ├── docs/      the Project Description
    └── archive/   superseded files and old pipelines
```

The built page is not kept here. Its one home is `pages/` in the `site-workbench` repository, which publishes it.

In short: you write in `entries/`; generators write into `work/review/` for you to vet; the page and
`data/dottore.csv` are rebuilt.

## Editing the corpus

Open the entry's file in `entries/` and edit it. The format (see `tools/entries.py`):

```text
# 393 The Feeling Soul
# Spirit › 1. Subjective Spirit › I. Soul (Anthropology)
G: Die fühlende Seele
Gloss: The soul that feels itself as a whole, before it thinks.
HGloss: The soul that feels itself as an individual totality, the sentient individual which is only the formal self, still in its nature.

N:
  the feeling soul; feeling, affect, affectivity, emotional life
  sensitiveness, impressibility, susceptibility
F:
  German: Gefühl, Stimmung
Phr:
  the heart has its reasons which reason knows not of [Pascal]
```

`Gloss` is the plain working gloss the entry was built from; it is kept for revision but never shown. `HGloss` is
the Hegelian gloss, grounded in the texts, and is the one the page shows. One sense-group per indented line under N, V, Adj, Adv; one language per line under F; one phrase per line under Phr.
`#` lines are comments; the two header lines are refreshed from `data/hegel_nodes.csv` whenever a tool saves the file.
`python tools/entries.py check` parses every file and reports mistakes; `python tools/entries.py tidy` rewrites them
all in canonical form.

An entry may end with its Hegel side entry (the panel the page opens beside it): `Def`, one paragraph (a copy of
`HGloss` until a fuller definition is written); `Texts`, each work's title with its locations indented under it; and
`Citations`, each quotation with its source on a deeper line starting `— `, then (optionally) its German original on a
line starting `DE: ` with the German's own `— ` source line after it. The page shows them in that order; the German
opens beneath its quotation when the English is clicked.

```text
# ---- Hegel ----
Def: The unequal recognition of master and servant, in which the servant's fear and labour turn out to be the way to freedom.
Texts:
  The Phenomenology of Spirit
    ¶¶178–196
Citations:
```

Skeletons give one location each, from the first of these translations that treats the concept: di Giovanni (*Science of
Logic*), Pinkard (*Phenomenology*), Inwood, Miller, then Petry. A location is a § or ¶ number where the work has them
(the *Phenomenology* in Pinkard's numbering, the *Philosophy of Nature* in Miller's); otherwise it is the path of section
headings, with no page numbers. Begriff is "Concept", never "notion". The locations live in the sheets in
`work/review/hegel/`:

```bash
python work/tools/check_hegel.py    # every heading and number must occur in the PDFs in work/Hegel
python work/tools/apply_hegel.py    # write them into entries/ (side entries with citations or their own Def are left alone)
```

Once an entry has citations or its own definition, edit it in `entries/`; its sheet line no longer applies.

```text
Citations:
  Becoming is a ceaseless unrest that collapses into a quiescent result.
    — The Science of Logic, Becoming › Sublation of becoming (tr. di Giovanni)
    DE: Das Werden ist eine haltungslose Unruhe, die in ein ruhiges Resultat zusammensinkt.
    — Wissenschaft der Logik I, Werke 5, S. 113
```

The German comes from the Suhrkamp *Werke* in twenty volumes (`data/txt/Hegel, GWF. Werke NN ….md`, one printed page per
line, ending in its page number), cited by volume and page (and § where the work has them). The *Werke* texts of the
lectures (Aesthetics, Religion, History of Philosophy, World History) are the students' editions of the 1830s–40s, which
merge several lecture series; where a citation is from a modern edition of a single series (Brown/Hodgson), its German
is the corresponding *Werke* passage, which can differ in wording. A quotation whose English is marked `(tr. placeholder)`
was translated from the German for the book, or revised from a nineteenth-century translation (Haldane, Sibree), and
waits to be checked against a current edition: `grep -l "tr. placeholder" entries/*` lists them. A citation from a
passage that no current translation covers (above all the *Philosophy of History*, whose only English in `data/txt` is Sibree's) stands
in German alone: the German is the quotation line, with its *Werke* source and no `DE:` line. The Zusätze (Additions) of
the *Encyclopaedia* and the *Philosophy of Right* count as Hegel's own text here, like the paragraphs and Remarks; their
label is kept in the source only as a location (`§396, Addition`; `§406 Zusatz`).

The tools that matched quotations to the German and found further passages are in `tools/cite/`: they embed every
sentence of the *Werke* and of the English translations in `data/txt` with a multilingual sentence model (LaBSE) and
align them. Their data (the model, sentence files, embeddings and alignments, about 500 MB) is not committed: it lives
in `work/cite/`, or wherever `DOTTORE_CITE_DATA` points, and is rebuilt in this order: `prep_de`, `prep_en`,
`embed_de`, `embed_en`, `docalign`, `locate_q`, `finalize` (existing citations); `retrieve`, `assemble` (new ones);
then `build_plan` and `apply_plan`, and `keep_prior` (given a copy of `entries/` from before the apply, it keeps the earlier
text of every citation that was already there, so corrections made by hand in `entries/` survive a rebuild). The later
rounds of new quotations were hand-reviewed from candidate lists: `select_new`/`make_new` (round 1), `select2`/`make_new2`,
`make_new3` (German alone), `select4`/`make_new4`, and `tgen`/`make_new6`, which takes *Werke* sentences in which the
entry's German head is the subject of a statement ("Das Dasein ist …"); `egen` does the same over the English
translations (`make_new7`). Round 8 (`make_new8`, slips fixed by `fix_new8`) runs both with per-entry targets:
`targets.py` counts, for each entry, the passages in which its head is the subject of a statement, and gives an entry a
target of 2 to 10 quotations by that count (a concept Hegel treats at length gets many, a passing term few); the
generators then look only for what each entry still lacks. Rounds 9 and 10 rerun `make_new8` with `ROUND=9` / `ROUND=10`
(reading `tcand9`/`ecand9`/`keep9`, writing `new9`, and so on; round 10 had no English-anchored pass), with slips fixed by
`fix_new9` and `fix_new10`. Round 10 loosened the term-anchored search (the head need not be the grammatical subject), so
its review also dropped rows that used the head in another sense than the entry's: the Logic's *bestimmter Inhalt* under the
artist's theme, Leibniz's harmony under the harmony of abstract form, chemistry under the sculptor's gold. `locgen` adds further § and ¶ locations to `Texts` where the head is the subject of a statement close in
meaning to the entry (only those scoring 0.65 or more are applied). `spell.py` repairs OCR misreadings in the German.

The obsolete mark (†) was re-judged by `tools/obsolete.py`. In the source text the dagger merged three marks: Roget's
own for words obsolete in 1911, MICRA's 1991 `|!`, and its spell-checker flag `[obs3]` (which made *Allah* obsolete and
left *Jahweh* alone); the tag `[Obs.]` came the same way. Today is the bar, and a mark changes only on positive modern
evidence: Wiktionary's sense labels (the kaikki.org extract, filtered to Dottore's words by `work/obs/filt.py`) and
frequency in modern English (`wordfreq`). A mark is removed when the word has a current sense and is measurably in use,
or is in Hegel's vocabulary (a noun or adjective used four or more times in the modern translations); it is added when
every sense is labelled obsolete or archaic, the two treated as one set, and the word is not common today (Zipf below 4:
*verily* and *asunder* are marked). Where neither source says anything (many rare words
that Wiktionary lists without a label), the mark is left as it was. Sense-by-sense matching proved too unreliable to add
marks with (it proposed *trill* = 'to twirl' under Melody), and the extract's tags can leak between nested senses
(*extenuate*, *caucus*, *scot-free*), so additions were read by hand and such slips listed as current; two archaic words
the extract lacks or leaves unlabelled (*Jahweh*, *welkin*) are listed by hand. `work/obs/review.tsv` lists every change
and why.

A review of the automated rounds (December 2026) read every quotation they had added against its entry's gloss and dropped
193 that used the head in another sense: *Einheit* in general under the unity of thought and being, the theatre under
Drama Proper (*Schauspiel*), the plant's stem under Kinship Group (*Stamm*), the Logic's identity under the identity of
extensive and intensive magnitude. Similarity scores did not separate these from good quotations, so the reading was by
hand. The drops are listed in `work/cite/drop_quotes.tsv`, which `build_plan` honours on every rebuild, removing the
`Texts` locations such a quotation had added; the same pass skips a quotation an entry already has. `tools/dedupe.py`
removes a word listed twice in the same part of speech of one entry, keeping the first place and any cross-reference.

A second spot check (entries 15, 99, 303, 402, 555, 690, 888, 971, 1000, 1200) found three faults common enough to need
routines. **Wrong-sense words**: the frequency, WordNet and coverage generators placed words by a homonym or into the
wrong category (poker and lotto under the athlete, furniture under the house,
a dreidel and a seatbelt under clothing, *widow* and *mouse* as verbs of motion). Neither the sentence model nor
Wiktionary's labels separated these from good words, so they were read by hand; `tools/term_edits.tsv` lists every drop
or correction with its reason and `tools/term_edits.py` applies it (449 words dropped, 4 corrected in the first pass;
words that are only generic for a narrow head were left). A second pass covered the whole project: every word not
found in Roget's 1911 text (about 37,000, in 5,200 lines) was read entry by entry, and 1,355 more were dropped from
311 entries — unrelated senses (aphids under world history, taxes under the Roman arch, sex toys under *toy*),
shape and medical terms carried in by a shared suffix, misplaced Roget heads (brothels under the family, dances under
comedy), garbled tokens and stray headings. A WordNet relatedness score was tried first and abandoned: it caught 2 of the
88 known drops while flagging 99 good words. The pass reads only words outside Roget, so a whole Roget group placed
under the wrong head (concealment under War) is still to be reviewed. **OCR and typesetting debris** in the quotations:
`work/cite/text_repair.py` (copy in `tools/cite/`) corrects one-letter OCR confusions in German (*Zuknnft*,
*Wirkliehe*) against the Werke's own vocabulary, trims section numbers and headings run into a German line (keeping the
part the English renders), completes German cut off after an abbreviation, removes dangling section letters and
footnote numbers. **Works without a location** in `Texts`: `tools/fill_locations.py` gives each the location of the
entry's quotations from it, the English source's own location where it has one, otherwise the Suhrkamp Werke page
(551 works; 59 works the entry does not quote are left as they are). A German line that renders the wrong sentence,
but has no debris, is not caught by any of these: the sentence model scores a neighbouring sentence almost as high as
the right one, so such cases are fixed by hand when found.

**Register tags.** `tools/slang.py` drops [Coll.] and the places on slang tags ([Brit. Slang], [U.S. Slang] become [Slang]; a bare [U.S.] or [Brit.] goes, since many marked plain regional words such as *pram*). It marks unmarked words [Slang] or [Vulg.] where Wiktionary labels every sense it has in that part of speech slang or vulgar (132 words, after reading the candidates and keeping out those meant in another sense: *crickets*, *trillion*), and a hand-read list of 120 words that also have an ordinary sense but are used here in their slang one (*smashed* under intoxication, *slammer* under punishment). An entry with more than five slang or vulgar words gets a Slang row after Adv.: they move there without tags (39 entries, 783 words). Slang phrases stay in Phr. Slang that Wiktionary does not list, or lists only with an ordinary sense, stays unmarked unless read by hand.

**Instances.** The generators also left lines of assorted things (foods, household objects, jobs, months and festivals, buildings, garments). `tools/instances.py` moves them out of N. into an Instances row after Sl., whole and in order; nothing in them is dropped. `tools/instances.tsv` names the lines: 89 first, read by hand in the 65 entries of more than 250 words (noun lines of more than fifteen words), then 16 more of five words or more found in entries of any length by a WordNet screen (lines whose words are mostly concrete and fall in three or more WordNet categories), each read by hand. A line moves only when it is a true assortment, with no order or single kind to it (laser, radar, bulb and headlights under Light; doc, vet, refill and contraceptive under Therapy). Roget's own lists of one kind (swords, boats, dog breeds, bones, instruments) stay in N., and so do lines where examples are mixed with words for the concept. The computer vocabulary under Mechanical Memory (*data*, *software*, *download*, *online*: memory in the machine sense, which the wrong-sense passes had dropped) was put back there by hand as Instances, nouns, verbs and adjectives alike. The 41-word heap of hoofed animals under Animals with Hoofs (*horse, sheep, cattle, deer, elephant* ...), one kind of thing but unordered, from the generators, was moved too, by decision. In all, 41 entries have an Instances row (114 lines, 4,246 words); some of the lines have since moved with their words to other entries.

The system's structure (names, numbering, which entry sits under which) stays in `data/hegel_nodes.csv`.

## Adding quotations from a text by hand

Quotations chosen by hand from a text (the Wastebook aphorisms, the Frankfurt poems, *Werke* 1 and 2)
are written as a quotation sheet in `tools/quotes/`, one per text, checked against `data/txt`, and then applied to
`entries/`. The sheet records what was taken and why it was filed where it is; `entries/` stays the book.

```bash
python tools/add_quotes.py tools/quotes/wastebook.txt            # check only
python tools/add_quotes.py tools/quotes/wastebook.txt --apply    # check, then add to entries/
```

A sheet starts with a header naming the text (`Title`, as `Texts` and the English source line give it), its translator,
the translation's file, the German file in `data/txt`, `DE-cite` and `DE-location` (the German source line and the
`Texts` location, with `{page}` for the page: `Jenaer Schriften, Werke 2, S. {page}`, or `Rosenkranz, Hegels Leben
(1844), S. {page}` for German printed there), and `Order: same` when the translation keeps the German order. Then one
block per quotation, headed `## H0123 Entry name`, with `Page` (where the German starts, or a range such as `422–423` for the source line), `EN` (the translation, word
for word), `DE`, and optionally `Title` (the piece, when a sheet covers several), `Shown` (the English as the page
shows it, when the translation is revised: the source line then reads `tr. …, rev.`), any number of `Phr` lines
(phrases for the entry's Phr row, with their attribution in brackets) and a `Note` (why it is filed here, what was
revised; never written to the entry). A block without `EN` is a German-only citation; a sheet of only such blocks leaves out the translator and translation file. ` … ` marks a cut; each part is
looked for in order. A German file other than the *Werke* is kept in `data/txt` in the same one-page-per-line form.

The check finds every part of the English in the translation and of the German on its page or the next, listing what
differs (OCR slips corrected in the sheet, page numbers and footnotes the quotation skips); more than 5% difference is
an error. With `Order: same` it also checks that the quotations come in the same order in both texts, which catches an
English sentence paired with the German of another passage. The apply skips a quotation or phrase an entry already
has and adds the text and page to the entry's `Texts`. File a quotation under the entry whose sense it fits, judged
from Hegel's sentence, not from a shared word.

### Secondary quotations (commentators)

Quotations from commentators (so far Hyppolite's *Logique et existence*) go to an entry's `Secondary` field, which
the page shows below Hegel's citations under its own heading, set apart by a grey rule instead of the accent colour.
They clarify Hegel's text and never replace it: `Def` stays Hegel's own view, and only the commentator's own sentences
are taken, not his renderings of Hegel. The sheet's header carries `Section: Secondary` and `Orig: FR` (the
original's language, which then names the fields: `FR-file`, `FR-cite`, and `FR:` in each block; `Orig: EN` for an English commentary such as Houlgate, which needs no translation); each block gives the
original and, where no published translation is at hand, a `Tr:` line, shown as an unsourced translation. The apply
writes the original, its source line and the translation, and leaves `Texts` alone. A commentary text in copyright is
kept out of the repository in `work/txt/` (the sheet's header says where to restore it from).

## Build

```bash
python tools/build_dottore.py                 # entries/ -> table, page, play page (+ work/text/dottore.md)
python tools/publish_site.py                  # commit it there and push: the live page updates
```

`dottore.html` and `dialectica.html` are built from one interface source and load their entries (`dottore_data.js`) and logos from beside them. There are two characters,
each with a light and a dark image: il Dottore (`dottore_watercolour.png`, the watercolour cut out of its paper, and
`dottore_lines_white.png`, its ink lines in white) and Dialectica (`dottore_logo.svg` in black, `dottore_logo_white.svg`
in white). By default light mode shows il Dottore and dark mode Dialectica; settings let the reader choose either
character for either mode, and the name beside the logo follows. The logo is a bookplate in the left margin when the
window (less any open side pane) is wide enough, and sits in the search bar when it is not. When the bookplate scrolls away, a small
head stays in the margin. `dottore_logo.svg` is also
the tab icon. The two PNGs are made by `work/design/make_logo_cutouts.py` from the original scan. The page is published
on the personal site at <https://gmleuning.github.io/dottore.html>. The builds write into the folder named in
`tools/sitepath.py` (set `DOTTORE_SITE` if it moves).
The page's interface is `tools/dottore_page.html`: gloss reveal on headword click,
settings panel (stored per browser), double-click Wiktionary panel with etymology, IPA and audio (Wiktionary's public
REST API, so any static host works).

The play at the end of the README, *Doctor Ten-Times*, also has a page of its own, `ten_times_doctor.html`, opened by clicking il Dottore's figure. It is built from the README, so the two never differ: edit the play there, then run the build (template `tools/play_page.html`). The page reads the book's saved settings (theme, accent, typeface, size, spacing) from the same browser.

Dialectica's counterpart is her own book: Martianus Capella's Book IV, *De Arte Dialectica*, on `dialectic.html`, opened by clicking her figure on her main page (`dialectica.html`; on Dottore's page her figure still leads to her main page). The text is `data/dialectic/martianus_capella_iv.md`; `tools/build_dialectic.py` (run by the build) makes the page from it with the template `tools/dialectic_page.html`, drawing the square of opposition (§ 401) as a figure.

Original scripts for foreign words: Sanskrit and Pali are converted from IAST by `tools/native_script.py`; the other
languages come from `data/native_scripts/<Language>.tsv` (romanization, original, optional display romanization such
as tone-marked pinyin), which can be corrected by hand.

## Adding words in bulk

The generators live in `work/` and are not published. They write proposal sheets; you edit a sheet, apply it once, check the diff, and commit:

```bash
python work/tools/apply_review.py work/review/my_sheet.md --dry-run   # count what would change
python work/tools/apply_review.py work/review/my_sheet.md             # merge into entries/ (only changed files are rewritten)
git diff --stat
git commit -am "Add ..."
mv work/review/my_sheet.md work/review/applied/
```

Sheet format: `## Add` lines `H0123 | N: a, b | V: c | F: German: d; Latin: e | Phr: x; y` (each part becomes a new
sense-group), then `## Remove` lines `H0123 | word | reason`. Words an entry already has are skipped. Additions tables
(`.tsv` with node_id, field, target_para, words) are applied the same way. Applying a sheet a second time is not
entirely harmless: it can restore words a later sheet removed, which is why applied sheets move to `work/review/applied/`.

Word generators (need `pip install wn wordfreq` and `python -c "import wn; wn.download('oewn:2024')"`,
Open English WordNet 2024, CC BY 4.0):

```bash
python work/tools/raid_unused_heads.py          # Roget heads the first raid never used -> work/review/raid/additions_unused_heads.tsv
python work/tools/wordnet_harvest.py       # WordNet kinds under work/tools/wordnet_seeds.tsv -> work/review/wordnet.md
python work/tools/frequency_gaps.py     # gaps among the 30,000 commonest words -> work/review/frequency.md (+ _unplaced.tsv)
python work/tools/coverage_probe.py    # domain spot-check of everyday vocabulary
```

`work/review/frequency_unplaced.tsv` lists about 10,000 common words not yet in the book, for hand placement.
`work/tools/frequency_exclude.txt` keeps names and misplacements out of the frequency generator.
