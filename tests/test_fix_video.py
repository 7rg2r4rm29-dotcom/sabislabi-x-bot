"""Vidéos en français : montants et ponctuation jamais coupés d'une ligne à l'autre, citation sans
double paire de guillemets, et ce que dit la voix française (sans le modèle de voix)."""
from __future__ import annotations

import copy
import re

import pytest

from bot import explainer as ex
from bot import voice as vmod


# ---------------------------------------------------------------------------
# Coupure des lignes
# ---------------------------------------------------------------------------
def _old_wrap(text, fnt, max_w):
    """La coupure d'avant (commit 87ef548), recopiée telle quelle : l'anglais ne doit pas bouger."""
    lines = []
    cur = ""
    for word in " ".join(str(text or "").split()).split():
        if fnt.getlength(word) > max_w:
            return None
        trial = f"{cur} {word}".strip()
        if fnt.getlength(trial) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


ENGLISH = [
    "How does a car know you're not watching the road?",
    "At 17, he made $250,000 with an app built with ChatGPT.",
    "In 2024 300 robots joined the line : sales up 25 % in six months!",
    "The robot costs $24,000 and will reach 100 homes next year.",
    "Look away too long: the car warns you. « Really » he said ?",
]


@pytest.mark.parametrize("text", ENGLISH)
def test_english_lines_are_cut_exactly_as_before(text):
    for size in (20, 28, 40, 54):
        fnt = ex.font(size)
        for width in range(120, 700, 23):
            assert ex.wrap(text, fnt, width) == _old_wrap(text, fnt, width)


FRENCH = [
    "Comment ce lycéen a-t-il gagné 250 000 dollars avec une appli ?",
    "À 17 ans, il a gagné 250 000 $ avec une appli créée grâce à ChatGPT.",
    "Le robot coûte 24 000 $ et arrivera dans 100 foyers l'an prochain.",
    "Les ventes ont grimpé de 25 % en six mois, d'après l'entreprise.",
    "L'appli a été téléchargée 3 000 000 fois en trois semaines seulement !",
    "Son appli lui rapporte environ 12 000 € par mois, selon ses propres chiffres.",
    "Sa méthode, étape par étape : ce qu'il a demandé à l'IA ; puis le reste.",
    "Votre téléphone peut-il traduire une conversation en direct ?",
    "Il le dit lui-même : « Je n'avais jamais écrit une ligne de code. »",
    "Ce robot sait-il déjà écrire une appli entière ?",
]

_BAD_START = re.compile(r"^[?!:;»%€$]")
_GROUP = re.compile(r"^\d{3}(?!\d)")


def _cut(prev: str, line: str) -> bool:
    """La ligne commence par un signe qui va avec le mot d'avant, ou par la suite d'un nombre."""
    return bool(_BAD_START.match(line) or (prev[-1:].isdigit() and _GROUP.match(line)))


def _check(lines):
    for i, line in enumerate(lines):
        assert "\u00a0" not in line and "\u202f" not in line, line
        assert not line.endswith("«"), lines
        if i:
            assert not _cut(lines[i - 1], line), lines


@pytest.mark.parametrize("text", FRENCH)
def test_french_amounts_and_punctuation_stay_with_their_word(text):
    for size in (20, 28, 40, 54):
        fnt = ex.font(size)
        for width in range(150, 800, 11):
            lines = ex.wrap(text, fnt, width, lang="fr")
            if lines is None:
                continue
            _check(lines)
            assert " ".join(lines) == " ".join(text.split())


def test_the_cases_seen_by_the_review_are_no_longer_cut():
    fnt = ex.font(40)
    # Sans la colle, ces largeurs coupaient « 250 » / « 000 $ » ou laissaient « ? » seul.
    seen = 0
    for text in FRENCH:
        for width in range(150, 800, 7):
            old = _old_wrap(text, fnt, width)
            if old and any(_cut(old[i - 1], old[i]) for i in range(1, len(old))):
                seen += 1
                new = ex.wrap(text, fnt, width, lang="fr")
                if new is not None:          # trop étroit : `fit` prend alors une police plus petite
                    _check(new)
    assert seen > 0                       # le défaut existait bien avec l'ancienne coupure


def test_non_breaking_spaces_typed_by_the_model_are_drawn_as_spaces():
    fnt = ex.font(40)
    text = "Il a gagné 250\u00a0000\u202f$ avec une appli\u00a0?"
    for width in range(150, 800, 13):
        lines = ex.wrap(text, fnt, width, lang="fr")
        if lines:
            _check(lines)


FR_PLAN = {
    "lang": "fr",
    "title": "Comment ce lycéen a-t-il gagné 250 000 dollars avec une appli ?",
    "scenes": [
        {"kind": "fact", "text": "À 17 ans, il a gagné 250 000 $ avec une appli créée grâce à ChatGPT.",
         "big": "250 000 $"},
        {"kind": "steps", "text": "Sa méthode, étape par étape :",
         "items": ["Il a décrit son idée à l'IA ?", "Les ventes ont grimpé de 25 %", "Puis 3 000 000 de vues !"]},
        {"kind": "compare", "text": "Ce qui change :", "left": "Avant : 12 000 € par an",
         "right": "Maintenant : 250 000 $ par an"},
        {"kind": "quote", "text": "« Je n'avais jamais écrit une ligne de code. »", "who": "Le lycéen"},
    ],
    "ending": "Et vous, que feriez-vous avec une appli comme celle-là ?",
}


def test_french_screens_are_laid_out_without_cut_amounts(monkeypatch):
    seen: list[list[str]] = []
    real = ex.text_block

    def spy(lines, *a, **k):
        seen.append(list(lines))
        return real(lines, *a, **k)

    monkeypatch.setattr(ex, "text_block", spy)
    for size in ((1080, 1350), (540, 675), (360, 450)):
        lay = ex.Layout(*size)
        for sc in ex.scenes_of(copy.deepcopy(FR_PLAN)):
            lay.elements(sc)
    assert seen
    for lines in seen:
        _check(lines)


def test_a_french_quote_between_guillemets_gets_no_second_pair():
    scenes = ex.scenes_of(copy.deepcopy(FR_PLAN))
    quote = next(sc for sc in scenes if sc.kind == "quote")
    assert quote.text == "Je n'avais jamais écrit une ligne de code."
    p = copy.deepcopy(FR_PLAN)
    p["scenes"][3]["text"] = "« Elle ne se fatigue jamais »."
    quote = next(sc for sc in ex.scenes_of(p) if sc.kind == "quote")
    assert quote.text == "Elle ne se fatigue jamais."
    assert ex.narration(quote) == ["Comme le dit Le lycéen : Elle ne se fatigue jamais."]


def test_an_english_quote_is_left_as_it_was():
    p = copy.deepcopy(FR_PLAN)
    p["lang"] = "en"
    quote = next(sc for sc in ex.scenes_of(p) if sc.kind == "quote")
    assert quote.text == "« Je n'avais jamais écrit une ligne de code. »"


# ---------------------------------------------------------------------------
# La voix française
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("written, said", [
    ("J'AI TOUT FAIT DEPUIS MA CHAMBRE", "J'AI TOUT FAIT DEPUIS MA CHAMBRE"),
    ("J’AI TESTÉ CHATGPT", "J’AI TESTÉ CHATGPT"),
    ("JE L'AI FAIT, JE N'AI RIEN PAYÉ, JE T'AI DIT", "JE L'AI FAIT, JE N'AI RIEN PAYÉ, JE T'AI DIT"),
    ("AI-JE RAISON ?", "AI-JE RAISON ?"),
    ("MAIS L'AIDE ET L'AIR, IAM ET AIMER", "MAIS L'AIDE ET L'AIR, IAM ET AIMER"),
    ("Une AI qui code", "Une A I qui code"),
    ("L'IA de ChatGPT", "L'I A de Tchat G P T"),
    ("GTA V sort enfin sur PC.", "G T A 5 sort enfin sur PC."),
    ("GTA VI arrive.", "G T A 6 arrive."),
    ("Il fait 40 °F dehors.", "Il fait 40 degrés Fahrenheit dehors."),
    ("Il fait 40°F dehors.", "Il fait 40 degrés Fahrenheit dehors."),
    ("Il fait 20 °C, puis 25°.", "Il fait 20 degrés, puis 25 degrés."),
])
def test_what_the_french_voice_says_now(written, said):
    assert vmod.spoken_fr(written) == said


def test_the_english_voice_is_unchanged():
    assert vmod.spoken("GTA V and an AI at 40 °F") == "GTA 5 and an AI at 40 degrees Fahrenheit"


# --- Après la relecture : deux citations, montants abrégés, degrés suivis d'un mot ---------------

def test_two_quoted_fragments_keep_their_guillemets():
    from bot.explainer import _unquoted_fr
    for text in ("« C'est magique », « c'est terrifiant »", "« Oui » ou « non » ?",
                 "« Je n'ai pas codé » ; « l'IA a tout fait »", "« »", "«  ».", "« »."):
        assert _unquoted_fr(text) == text, text
    assert _unquoted_fr("« Je n'ai rien codé. »") == "Je n'ai rien codé."
    assert _unquoted_fr("« Ça change tout »!") == "Ça change tout!"


def test_abbreviated_amounts_stay_on_one_line():
    from bot.explainer import _glue_fr
    for text, kept in (("Il a gagné 2,5 M$ en un an", "2,5 M$"), ("Une levée de 1,2 Md€ hier", "1,2 Md€"),
                       ("Soit 50 k€ par mois", "50 k€"), ("Puis 3 Mds$ de plus", "3 Mds$")):
        assert kept in _glue_fr(text), text
    assert _glue_fr("Le modèle M3 et 12 Mo") == "Le modèle M3 et 12 Mo"     # rien à coller


def test_degrees_followed_by_a_word():
    from bot.voice import spoken_fr
    assert spoken_fr("5 °Fahrenheit") == "5 degrés Fahrenheit"
    assert spoken_fr("38 °Celsius") == "38 degrés Celsius"
    assert spoken_fr("40 °F") == "40 degrés Fahrenheit"
    assert spoken_fr("Il fait 38 °C.") == "Il fait 38 degrés."
    assert spoken_fr("Il fait 20°.") == "Il fait 20 degrés."
