"""Collecte des actus, cinquième relecture : les histoires « formation » (argent ou audience gagnés
AVEC l'IA, modes d'emploi d'un outil d'IA) lues de plus près, et les bons plans (« Test … », prix
barrés, « jusqu'à -N % ») sans toucher aux vraies actus. Aucun appel réseau."""
from __future__ import annotations

from datetime import timedelta

import pytest

from bot import filters, sources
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


def _not_lesson(title: str):
    assert not sources.is_pillar(_item(title))
    assert not sources.is_pillar(_item("Rien", title))
    assert _fr(title) == pytest.approx(_en(title))


def _lesson(title: str):
    assert sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 1. De l'argent gagné, en anglais : seulement avec l'IA dans la même phrase, et une personne
# ---------------------------------------------------------------------------
EN_MONEY_NOT_AI = [
    "Nurses earn $90,000 a year on average in California",
    "Teachers make $45,000 in Mississippi, the lowest in the US",
    "Students earn $15 an hour at Amazon warehouses",
    "She earned $40,000 on Jeopardy",
    "He made $2 million selling NFTs",
    "How she made $40,000 on Jeopardy",
]
EN_MONEY_WITH_AI = [
    "Teen makes $30,000 a month with AI-generated videos",
    "He makes $5,000 a month selling AI art",
    "He made $2.5 million with an app built by ChatGPT",
    "Using ChatGPT, this mom makes $3,000 a month",
    "A nurse earns $2,000 a month with Claude",
]


@pytest.mark.parametrize("title", EN_MONEY_NOT_AI)
def test_english_money_without_ai_is_not_a_lesson(title):
    _not_lesson(title)


@pytest.mark.parametrize("title", EN_MONEY_WITH_AI)
def test_english_money_made_with_ai_is_a_lesson(title):
    _lesson(title)
    assert _fr(title) == pytest.approx(sources.WOW_BOOST)
