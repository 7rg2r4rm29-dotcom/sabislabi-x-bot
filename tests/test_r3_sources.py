"""Collecte des actus, troisième relecture : histoires « formation » seulement pour une vraie
personne (pas une entreprise, une classe d'âge ou une plateforme), « Test … » et remises lus de
plus près, et le compte en anglais qui garde ses scores d'avant. Aucun appel réseau."""
from __future__ import annotations

from datetime import timedelta

import pytest

from bot import filters, sources
from bot.models import NewsItem
from bot.scheduler import Bot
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


def _fr(title: str, summary: str = "") -> float:
    return sources.audience_factor(_item(title, summary), french=True)


@pytest.fixture
def open_fr(settings):
    settings.post_language = "fr"
    settings.open_topics = True
    filters.configure(settings)
    return settings


# ---------------------------------------------------------------------------
# 7. Le compte en anglais : les scores d'avant le travail en français
# ---------------------------------------------------------------------------
# Titres anglais dont le score avait bougé (1,0 → 1,6) avec les formes du second pilier ; la version
# d'avant le travail en français leur donnait 1,0.
EN_OLD_SCORE = [
    "Google adds AI to Gmail: here's how to turn it off",
    "MrBeast's channel hits 400 million subscribers",
    "Twitch streamer loses 1 million followers after AI scandal",
    "Step-by-step guide to Apple Intelligence",
    "Vibe coding is here",
    "Artists lose subscribers on Spotify",
    "Teen makes $30,000 a month with AI-generated videos",
]


@pytest.mark.parametrize("title", EN_OLD_SCORE)
def test_english_account_keeps_the_old_scores(settings, title):
    filters.configure(settings)                      # compte en anglais (le défaut)
    assert sources.audience_factor(_item(title)) == pytest.approx(1.0)
    assert sources.audience_factor(_item("Something", title)) == pytest.approx(1.0)
    assert sources.audience_factor(_item(title), french=False) == pytest.approx(1.0)


def test_french_account_boosts_lesson_stories_from_english_sources(open_fr):
    title = "Teen makes $30,000 a month with AI-generated videos"
    assert sources.is_pillar(_item(title))
    assert sources.audience_factor(_item(title)) == pytest.approx(sources.WOW_BOOST)     # d'après configure()
    assert sources.audience_factor(_item(title), french=False) == pytest.approx(1.0)


def test_the_collection_knows_the_account_language(settings, state):
    lesson = "Teen makes $30,000 a month with AI-generated videos"
    stats = {"old": 0, "blocked": 0, "dupes": 0}
    en = _hub(settings, state)._finalize([(_item(lesson), 1.0)], now_local(), 36, dict(stats))
    settings.post_language = "fr"                    # sans configure() : NewsHub lit ses réglages
    fr = _hub(settings, state)._finalize([(_item(lesson), 1.0)], now_local(), 36, dict(stats))
    assert fr[0].appeal == pytest.approx(en[0].appeal * sources.WOW_BOOST)
    assert fr[0].score == pytest.approx(en[0].score * sources.WOW_BOOST, rel=1e-4)


def test_breaking_news_appeal_follows_the_account(settings, open_fr):
    lesson = _item("Teen makes $30,000 a month with AI-generated videos")
    assert Bot._appeal(lesson) == pytest.approx(sources.WOW_BOOST)
    filters.configure(None)
    assert Bot._appeal(lesson) == pytest.approx(1.0)
