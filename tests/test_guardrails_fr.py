"""Garde-fous du compte en français, revus le 08/12/2026 : la liste du propriétaire (« éviter
contenu sexuel, jeux d'argent, alcool, porc, drogue, astrologie, crédit à intérêt »), refusée
dans tous les cas, sujets ouverts ou non ; les promesses d'argent ; le nom des médias, dit avec la
grammaire française (« selon le Parisien », « d'après l'AFP »). Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import filters


def problem(text: str) -> str | None:
    return filters.publish_problem(text, plain=True, french_text=True, check_numbers=False)


@pytest.fixture(params=["fermés", "ouverts"])
def mode(request, settings):
    """Les deux réglages : sujets fermés (défaut des tests) et sujets ouverts (le serveur)."""
    if request.param == "ouverts":
        settings.post_language = "fr"
        settings.open_topics = True
        filters.configure(settings)
        assert filters.open_topics()
    return request.param


@pytest.fixture
def open_fr(settings):
    settings.post_language = "fr"
    settings.open_topics = True
    filters.configure(settings)
    return settings


# ---------------------------------------------------------------------------
# La liste du propriétaire : jamais, dans aucun réglage
# ---------------------------------------------------------------------------
OWNER_LIST = [
    # Contenu sexuel.
    "Une appli crée des photos dénudées avec l'IA.", "Sa petite amie virtuelle lui coûte 30 € par mois.",
    "Grok propose maintenant un mode adulte.", "Une application de rencontres teste une IA.",
    "Des deepfakes intimes de stars circulent.", "Une IA qui déshabille n'importe quelle photo.",
    # Alcool.
    "Un robot sommelier choisit votre vin.", "Cette IA brasse sa propre bière.", "Un robot barman sert des cocktails.",
    "Une IA promet d'éviter la gueule de bois.", "Une distillerie confie ses recettes à une IA.",
    # Porc.
    "Une usine de jambon pilotée par une IA.", "Ce robot découpe les saucissons.",
    "Un élevage de porcs surveillé par caméra.", "Une charcuterie confie sa caisse à un robot.",
    # Drogue.
    "Une IA repère les dealers de cannabis.", "Un drone retrouve de la cocaïne.", "Des overdoses détectées par une montre.",
    # Astrologie, voyance.
    "Votre horoscope écrit par ChatGPT.", "Une voyante remplacée par une IA.", "Une appli de numérologie cartonne.",
    "Le zodiaque revu par une IA.",
    # Crédit à intérêt.
    "Un crédit immobilier accordé par une IA.", "Payez en 4 fois sans frais avec cette appli.",
    "Klarna lance son assistant.", "Une IA calcule votre taux d'intérêt.", "Il a obtenu son prêt grâce à une IA.",
    # Jeux d'argent, paris.
    "Les paris sportifs passent à l'IA.", "Winamax teste une IA.", "Elle mise sur les matchs grâce à une IA.",
    "Les jeux à gratter passent à l'IA.", "Une IA pour gagner au loto.",
    # Les mêmes, en anglais (les articles lus par le bot sont souvent en anglais).
    "AI girlfriends are booming.", "An app that can undress any photo.", "A winery run by robots.",
    "This pork plant uses AI.", "Fentanyl seized by an AI drone.", "Psychics are being replaced by AI.",
    "AI now sets mortgage rates.", "Sports betting apps use AI.",
]


@pytest.mark.parametrize("text", OWNER_LIST)
def test_the_owner_list_is_refused_in_every_mode(mode, text):
    assert (problem(text) or "").startswith("hors ligne éditoriale"), (mode, text, problem(text))


@pytest.mark.parametrize("text", [
    "Il s'est suicidé après avoir parlé à un chatbot.", "Un viol simulé dans un jeu en ligne.",
    "Des agressions sexuelles filmées par des lunettes.", "A teen took his own life after talking to a chatbot.",
])
def test_suicide_and_sexual_violence_stay_out_even_with_open_topics(mode, text):
    assert (problem(text) or "").startswith("hors ligne éditoriale"), (mode, text)


@pytest.mark.parametrize("text", [
    "Ce robot soulève 50 kilos sans effort.", "Vous pouvez gagner du temps avec cette appli.",
    "Un cocktail de capteurs guide le robot.", "Il est ivre de joie après sa victoire.",
    "Un porc-épic robot explore la forêt.", "Le cochon d'Inde de la famille a son robot.",
    "Kevin Bacon joue un robot dans son prochain film.", "La région Champagne teste des drones agricoles.",
    "Des couleurs voyantes pour repérer le robot.", "Ce robot amortit les chocs.",
    "Le robot enchaîne les plongeons dans la piscine.",
    "Vous gagnez 2 heures par jour avec cette astuce.", "Paris teste des taxis sans chauffeur.",
    "Paris en ligne de mire pour les robots-taxis.", "OpenAI parie sur une petite équipe.",
])
def test_innocent_words_are_not_refused(mode, text):
    assert problem(text) is None, (mode, text, problem(text))


def test_a_game_title_is_not_a_suicide_story(open_fr):
    """Sujets fermés, la liste anglaise refuse tout « suicide » (comportement d'avant, gardé)."""
    assert problem("Suicide Squad : le jeu est abandonné.") is None


def test_non_breaking_spaces_and_split_accents_change_nothing(mode):
    assert (problem("Gagnez 5 000 € par mois avec l'IA.") or "").startswith("formule toute faite")
    assert (problem("Un crédit immobilier accordé par une IA.") or "").startswith("hors ligne")


# ---------------------------------------------------------------------------
# L'argent : raconter, jamais promettre
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Vous aussi, gagnez 3 000 € par mois.", "Jusqu'à 2 000 € par mois avec l'IA.",
    "Comment gagner de l'argent avec ChatGPT ?", "N'importe qui peut gagner 500 € par semaine avec cette IA.",
    "Des revenus garantis avec l'IA.", "Vous pouvez vous aussi gagner 1 000 € par mois.",
    "Il est possible de gagner 2 000 € par mois sans rien faire.", "Faites comme lui : copiez sa méthode.",
    "Lien en bio pour ma formation.", "Arrondissez vos fins de mois avec ChatGPT.",
    "L'indépendance financière grâce à l'IA.", "Sans effort, il gagne 2 000 € par mois.",
])
def test_promises_of_money_are_refused(text):
    assert (problem(text) or "").startswith("formule toute faite"), (text, problem(text))


@pytest.mark.parametrize("text", [
    "Il a gagné 3 000 € le mois dernier avec son appli, d'après lui.",
    "Elle gagne 1 200 € par mois avec ses dessins, raconte-t-elle.",
    "Son appli lui rapporte 800 € par mois, dit-il.",
])
def test_what_a_real_person_earned_can_be_told(text):
    assert problem(text) is None, (text, problem(text))


# ---------------------------------------------------------------------------
# Le nom du média : jamais, même avec un article devant
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Selon le Parisien, un lycéen a créé une appli avec ChatGPT.",
    "D'après le New York Times, un robot plie le linge dans 100 foyers.",
    "Selon la BBC, ce compte est géré par une IA.", "Selon le site Numerama, ces lunettes traduisent en direct.",
    "D'après l'AFP, OpenAI prépare un robot.", "Selon les Échos, Mistral lève des fonds.",
    "Le robot plie le linge, rapporte le Monde.", "Selon nos confrères de Frandroid, le prix baisse.",
    "« J'ai tout appris seul », a-t-il raconté à Business Insider.",
    "Dans une interview à Wired, il explique sa méthode.", "Selon un article, l'appli cartonne.",
    "Source : Numerama.", "Une info du Parisien : le métro teste une IA.",
])
def test_the_outlet_is_never_named_in_french_grammar(text):
    assert (problem(text) or "").startswith("cite un média"), (text, problem(text))


@pytest.mark.parametrize("text", [
    "L'ADN révèle ses secrets grâce à une IA.", "Le Monde de demain se dessine avec l'IA.",
    "Un Parisien a créé une appli avec ChatGPT.", "Fortune sourit aux audacieux : un robot gagne un tournoi.",
])
def test_words_that_look_like_an_outlet_pass(text):
    assert problem(text) is None, (text, problem(text))


# ---------------------------------------------------------------------------
# Sujets fermés / ouverts
# ---------------------------------------------------------------------------
OPEN_ONLY = [
    "Le gouvernement lance un plan pour l'IA.", "Le Vatican publie un guide sur l'IA.", "Un juge condamne OpenAI.",
    "Un seisme détecté par votre téléphone.", "L'armée française teste des chiens-robots.",
    "Les électeurs piégés par de fausses vidéos.",
]


@pytest.mark.parametrize("text", OPEN_ONLY)
def test_closed_topics_refuse_politics_religion_justice_army(text):
    assert (problem(text) or "").startswith("hors ligne éditoriale"), text


@pytest.mark.parametrize("text", OPEN_ONLY)
def test_open_topics_let_them_through(open_fr, text):
    assert problem(text) is None, (text, problem(text))
