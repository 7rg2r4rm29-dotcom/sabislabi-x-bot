"""Collecte des actus, suite de la relecture : histoires « formation » mieux reconnues, bons plans
français, vraies actus qui ne tombent plus pour un mot, frein des levées de fonds. Aucun appel réseau."""
from __future__ import annotations

from datetime import timedelta

import pytest

from bot import sources
from bot.models import NewsItem
from bot.sources import NewsHub
from bot.utils import now_local

NBSP, NNBSP = " ", " "


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


def _item(title: str, summary: str = "") -> NewsItem:
    return NewsItem(id=title, title=title, summary=summary, url=f"https://ex.com/{abs(hash(title))}",
                    source="Src", published=now_local() - timedelta(hours=2))


def _hub(settings, state):
    settings.news_feeds = []
    settings.x_news_accounts = []
    return NewsHub(settings, state, x=None, http_get=lambda *a, **k: (404, ""))


# ---------------------------------------------------------------------------
# 1. Le second pilier : seulement une personne, son argent, son audience, ses modes d'emploi
# ---------------------------------------------------------------------------
PILLAR_NOT = [
    "OpenAI et Microsoft signent un contrat de 10 ans",
    "Une garantie de 5 ans pour les batteries de la Tesla Model 2",
    "Après une attente de 12 ans, GTA 6 sort enfin",
    "Netflix revendique 300 millions d'abonnés",
    "Free dépasse les 15 millions d'abonnés à la fibre",
    "Canal+ perd 1 million d'abonnés",
    "Netflix compte 300 millions d'abonnés dans le monde",
    "Google a gagné la bataille des navigateurs",
    "Microsoft a gagné 30 milliards de dollars au dernier trimestre",
    "Microsoft a gagné 30 milliards $ au dernier trimestre",
    "Qualcomm gagne 2 000 € par action",
    "La majorité numérique à 15 ans votée",
    "Le cerveau humain arrête de se développer à 25 ans",
    "Le robot a été conçu avec l'IA de Nvidia",
    "Apple just changed iOS 27: here's how",
    "Netflix gains 9 million subscribers",
    "Elon Musk loses 2 million followers on X",
    "Elon Musk perd 2 millions d'abonnés sur X",
]
PILLAR_STILL = [
    "Elle a créé une appli avec ChatGPT sans savoir coder",
    "Un ado de 14 ans a gagné 250 000 $ avec Claude",
    f"À 17{NBSP}ans, il gagne 3{NNBSP}000{NBSP}€ par mois avec des vidéos IA",
    "Un étudiant de 19 ans gagne 40 000 $ grâce à des applis faites avec Claude",
    "Elle a gagné 120 000 € en vendant des coloriages générés par l'IA",
    "Ils gagnent 5 000 euros par mois avec des livres écrits par l'IA",
    "Son compte Instagram 100% IA a 2,5M d'abonnés",
    "Sa chaîne YouTube faite avec l'IA dépasse 2 millions d'abonnés",
    "Une chanteuse créée par l'IA signe un contrat à 3 millions de dollars",
    "Il a lancé une boutique créée avec l'IA et gagne 8 000 € par mois",
    "Comment ce retraité utilise l'IA pour écrire ses mémoires",
    "How to use Claude to write a cover letter",
    "ChatGPT can now plan your trip: here's how",
    "This AI influencer has 3 million followers on Instagram",
    "Teen makes $30,000 a month with AI-generated YouTube videos",
]


@pytest.mark.parametrize("title", PILLAR_NOT)
def test_ordinary_news_is_not_a_lesson_story(title):
    assert not sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", PILLAR_STILL)
def test_lesson_stories_are_still_found(title):
    assert sources.is_pillar(_item(title))


def test_an_english_how_to_needs_an_ai_tool_in_the_title_not_in_the_summary():
    assert not sources.is_pillar(_item("Apple just changed iOS 27: here's how", "Apple added AI to Siri."))


