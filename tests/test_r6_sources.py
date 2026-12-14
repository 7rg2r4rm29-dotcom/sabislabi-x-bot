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
