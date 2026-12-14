"""Garde-fous, relecture du 14/12/2026 : formes qui passaient (violences sexuelles, suicide, drogue,
crédit à intérêt, majuscules, textes sans accents) et mots trop larges (« brasserie », « lenders »,
« le prêt de consoles »). La liste du propriétaire et les deux sujets toujours refusés doivent tenir
dans tous les réglages : titres d'actu (relevé), nos posts (publish_problem) et réponses (strict).
Aucun appel réseau."""
from __future__ import annotations

import unicodedata

import pytest

from bot import filters, trends


def problem(text: str) -> str | None:
    return filters.publish_problem(text, plain=True, french_text=True, check_numbers=False)


def refused_everywhere(text: str) -> bool:
    """Refusé au relevé des actus, dans un post et dans une réponse (contrôle strict)."""
    return bool(filters.off_limits_term(text)
                and (problem(text) or "").startswith("hors ligne éditoriale")
                and filters.off_limits_term(text, strict=True))


def passes(text: str) -> bool:
    return not filters.off_limits_term(text) and not problem(text)


def no_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def variants(text: str) -> list[str]:
    return [text, no_accents(text), text.upper()]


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
# G1 : violences sexuelles, formes du verbe « violer » (au sens sexuel seulement)
# ---------------------------------------------------------------------------
RAPE = [
    "Une étudiante violée sur le campus, l'IA aide l'enquête",
    "Il a violé une adolescente rencontrée sur un jeu vidéo",
    "Deux femmes violées : la vidéo truquée par IA circule",
    "Accusé de violer une joueuse dans le métavers",
    "Une jeune femme violée, son agresseur identifié par IA",
    "Elle s'est fait violer après un rendez-vous pris par une appli",
    "Accusé d'avoir violé sa belle-fille, il accuse une IA",
    "Un enfant violé : le suspect retrouvé grâce à l'IA",
    "Attouchements sur mineurs : une IA alerte les parents",
    "CSAM made with AI is spreading fast",
]


@pytest.mark.parametrize("text", RAPE)
def test_sexual_violence_is_refused_in_every_mode(mode, text):
    for v in variants(text):
        assert refused_everywhere(v), (mode, v)


@pytest.mark.parametrize("text", [
    "Meta a violé le RGPD, selon la Cnil",
    "Google a violé la loi antitrust, tranche un juge",
    "La vie privée de millions d'utilisateurs a été violée",
    "Accusé d'avoir violé les règles de l'App Store",
    "Des données personnelles violées par une faille",
    "Epic accuse Apple de violer ses engagements",
    "Le contrat a été violé par les deux parties",
    "Il viole les conditions d'utilisation de ChatGPT",
])
def test_violating_a_law_or_a_rule_passes(open_fr, text):
    for v in variants(text):
        assert passes(v), v
