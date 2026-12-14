"""Collecte des actus, sixième relecture : les cas voisins de la cinquième (« Claude » dans les titres
anglais où chaque mot prend une majuscule, prix barrés chez un magasin, « jusqu'à -N % », argent sans
lien avec l'IA, modes d'emploi qui enlèvent quelque chose, audiences qui grandissent, « Test … » qui est
une actu). Aucun appel réseau."""
from __future__ import annotations

from datetime import timedelta

import pytest

from bot import sources
from bot.models import NewsItem
from bot.sources import NewsHub
from bot.utils import now_local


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


def _fr(title: str, summary: str = "") -> float:
    return sources.audience_factor(_item(title, summary), french=True)


def _en(title: str, summary: str = "") -> float:
    return sources.audience_factor(_item(title, summary), french=False)


# ---------------------------------------------------------------------------
# 1. « Claude » dans un titre anglais où chaque mot prend une majuscule, et « Claude Ultra »
# ---------------------------------------------------------------------------
CLAUDE_LESSONS = [
    "How To Use Claude For Free In 2026",
    "Here's How To Use Claude To Plan Your Week",
    "This Teen Built An App With Claude In A Weekend",
    "A 15-Year-Old Built A Game With Claude And Sold It",
    "How I Made $10,000 In One Month Using Claude To Write Ebooks",
    "She's Been Using Claude To Run Her Bakery",
    "How to use Claude Ultra to write your novel",
    "Comment utiliser Claude Ultra pour écrire un roman",
]
CLAUDE_NAMESAKES = [
    "Claude Lelouch : voici comment il a tourné son dernier film",
    "Jean-Claude Van Damme : voici comment il garde la forme à 66 ans",
    "Comment faire une raclette parfaite selon Claude, chef étoilé",
]


@pytest.mark.parametrize("title", CLAUDE_LESSONS)
def test_claude_in_title_case_is_still_the_ai_tool(title):
    assert sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", CLAUDE_NAMESAKES)
def test_claude_namesakes_are_still_not_lessons(title):
    assert not sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 2. Prix barré : un magasin ou une promo nommés passent devant « pour » et « coûte » ;
#    « chez » seulement devant un nom propre
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Les AirPods Pro 3 pour 199 € au lieu de 279 € chez Amazon",
    "Promo : la PS5 Pro coûte 599 € au lieu de 799 € chez Fnac",
    "Galaxy S26 : 699 € au lieu de 899 € chez Amazon",
    "Le Galaxy S26 à 699 € au lieu de 899 €",
    "Le Galaxy S26 désormais à 699 € au lieu de 899 €",
    "Les AirPods 199 € au lieu de 279 € chez Leclerc",
])
def test_was_price_with_a_shop_keeps_the_penalty(title):
    assert _fr(title) == pytest.approx(sources.SHOPPING_PENALTY)
    assert _en(title) == pytest.approx(sources.SHOPPING_PENALTY)


@pytest.mark.parametrize("title", [
    "Le dépistage chez les patients revient désormais à 50 € au lieu de 500 €",
    "Le dépistage revient à 50 € au lieu de 500 €",
    "Ce robot coûte 20 000 € au lieu de 100 000 € pour un humanoïde classique",
    "Grâce à l'IA, ce cancer est détecté pour 50 € au lieu de 500 €",
    "Netflix passe à 12,99 € au lieu de 9,99 €",
])
def test_a_cost_told_by_the_news_is_not_a_deal(title):
    assert _fr(title) >= 1.0
    assert _en(title) >= 1.0
