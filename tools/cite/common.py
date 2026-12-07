"""Shared tables for the citation work."""
import re

DE_TITLE = {1: 'Frühe Schriften', 2: 'Jenaer Schriften', 3: 'Phänomenologie des Geistes',
            4: 'Nürnberger und Heidelberger Schriften', 5: 'Wissenschaft der Logik I', 6: 'Wissenschaft der Logik II',
            7: 'Grundlinien der Philosophie des Rechts', 8: 'Enzyklopädie I: Die Wissenschaft der Logik',
            9: 'Enzyklopädie II: Die Naturphilosophie', 10: 'Enzyklopädie III: Die Philosophie des Geistes',
            11: 'Berliner Schriften', 12: 'Vorlesungen über die Philosophie der Geschichte',
            13: 'Vorlesungen über die Ästhetik I', 14: 'Vorlesungen über die Ästhetik II', 15: 'Vorlesungen über die Ästhetik III',
            16: 'Vorlesungen über die Philosophie der Religion I', 17: 'Vorlesungen über die Philosophie der Religion II',
            18: 'Vorlesungen über die Geschichte der Philosophie I', 19: 'Vorlesungen über die Geschichte der Philosophie II',
            20: 'Vorlesungen über die Geschichte der Philosophie III'}

# the work as the panel's Texts list names it, by Werke volume
EN_WORK = {1: 'Early Writings', 2: 'Jena Writings', 3: 'The Phenomenology of Spirit', 4: 'Nuremberg and Heidelberg Writings',
           5: 'The Science of Logic', 6: 'The Science of Logic', 7: 'The Philosophy of Right', 8: 'The Encyclopaedia Logic',
           9: 'The Philosophy of Nature', 10: 'The Philosophy of Mind', 11: 'Berlin Writings', 12: 'The Philosophy of History',
           13: 'Aesthetics', 14: 'Aesthetics', 15: 'Aesthetics', 16: 'Lectures on the Philosophy of Religion',
           17: 'Lectures on the Philosophy of Religion', 18: 'Lectures on the History of Philosophy',
           19: 'Lectures on the History of Philosophy', 20: 'Lectures on the History of Philosophy'}

# English texts available per volume (keys of prep_en.TEXTS)
EN_FOR_VOL = {1: ['esp', 'poem'], 2: ['waste', 'diff'], 3: ['phen'], 4: ['prop'], 5: ['sol'], 6: ['sol'], 7: ['right'], 8: ['enl'], 9: ['nat'], 10: ['mind'], 12: ['hist'],
              13: ['aes1'], 14: ['aes1', 'aes2'], 15: ['aes2'], 16: ['rel1', 'rel2'], 17: ['rel2', 'rel3'], 18: ['hb1', 'hb2', 'hp1', 'hp2'], 19: ['hb2', 'hb3', 'hp2', 'hp3'], 20: ['hb3', 'hp3']}
MODERN = {'hb1', 'hb2', 'hb3', 'esp', 'poem', 'waste', 'diff', 'phen', 'prop', 'sol', 'enl', 'nat', 'mind', 'right', 'aes1', 'aes2', 'rel1', 'rel2', 'rel3'}
TRANSLATOR = {'hb1': 'Brown', 'hb2': 'Brown', 'hb3': 'Brown', 'waste': 'Klein, Roochnik and Tucker', 'diff': 'Harris and Cerf', 'esp': 'ESP-TR', 'poem': 'POEM-TR', 'phen': 'Pinkard', 'prop': 'Miller', 'rel2': 'Brown, Hodgson and Stewart', 'rel3': 'Brown, Hodgson and Stewart', 'sol': 'di Giovanni', 'enl': 'Geraets, Suchting and Harris', 'nat': 'Miller',
              'mind': 'Wallace and Miller, rev. Inwood', 'right': 'Nisbet', 'aes1': 'Knox', 'aes2': 'Knox',
              'rel1': 'Brown, Hodgson and Stewart', 'hist': 'Sibree', 'hp1': 'Haldane', 'hp2': 'Haldane and Simson',
              'hp3': 'Haldane and Simson'}

def vols_for(src):
    m = re.search(r'Encyclop\w+ §(\d+)', src)
    if m:
        n = int(m.group(1)); return [8] if n <= 244 else [9] if n <= 376 else [10]
    for key, v in [('Science of Logic', [5, 6]), ('Encyclopaedia Logic', [8]), ('Phenomenology of Spirit', [3]),
                   ('Berlin Phenomenology', [10]), ('Philosophy of Right', [7]), ('Aesthetics', [13, 14, 15]),
                   ('History of Philosophy', [18, 19, 20]), ('Geschichte der Philosophie', [18, 19, 20]),
                   ('Philosophy of Religion', [16, 17]), ('Philosophy of History', [12]), ('Philosophy of Nature', [9]),
                   ('Philosophy of Mind', [10]), ('Encyclop', [8, 9, 10]), ('Early Writings', [1]), ('Jena', [2]),
                   ('Nuremberg', [4]), ('Berlin Writings', [11])]:
        if key in src: return v
    return list(range(1, 21))

def de_source(v, page, para=''):
    t = DE_TITLE[v]
    return f"{t}{', §' + para if para else ''}, Werke {v}, S. {page}"
