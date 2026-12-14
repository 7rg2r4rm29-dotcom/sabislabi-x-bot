"""Corrections de la collecte des actus (compte en français) : interdits français à la collecte,
bons plans, histoires « formation », petits restes. Aucun appel réseau."""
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


def _item(title: str, summary: str = "", source: str = "Src", hours: float = 2.0, appeal: float = 1.0,
          official: bool = False) -> NewsItem:
    return NewsItem(id=title, title=title, summary=summary, url=f"https://ex.com/{abs(hash(title))}",
                    source=source, published=now_local() - timedelta(hours=hours), official=official,
                    appeal=appeal, score=appeal)


def _hub(settings, state):
    settings.news_feeds = []
    settings.x_news_accounts = []
    return NewsHub(settings, state, x=None, http_get=lambda *a, **k: (404, ""))


# ---------------------------------------------------------------------------
# Tâche 1 : les interdits français à la collecte
# ---------------------------------------------------------------------------
FR_NEVER = [
    "Un commentateur de foot décédé revient dans un jeu vidéo grâce à l'IA",
    "Le procès d'OpenAI contre le New York Times s'ouvre lundi",
    "L'armée française teste un chien robot",
    "Des soldats équipés de lunettes connectées",
    "Séisme au Japon : des robots fouillent les décombres",
    "La police teste des lunettes à reconnaissance faciale",
    "Un comédien de doublage est mort : une IA a refait sa voix",
]
EN_NEVER = [
    "A dead football commentator returns in a video game thanks to AI",
    "British army tests a robot dog",
    "Soldiers get smart glasses",
]


@pytest.mark.parametrize("title", FR_NEVER + EN_NEVER)
def test_closed_topics_drop_french_and_english_never_topics(settings, state, title):
    hub = _hub(settings, state)
    assert hub._blocked_reason(_item(title)) is not None


def test_hard_block_hit_returns_the_french_term():
    assert sources.hard_block_hit("Un comédien de doublage est mort : une IA a refait sa voix")
    assert sources.hard_block_hit("Le procès d'OpenAI s'ouvre lundi")
    assert sources.hard_block_hit("Un robot plie le linge") is None
    # les faux positifs anglais à l'intérieur d'un mot restent écartés
    assert sources.hard_block_hit("She studied robotics on a trip") is None


@pytest.fixture
def open_fr(settings):
    settings.post_language = "fr"
    settings.open_topics = True
    filters.configure(settings)
    return settings


@pytest.mark.parametrize("title", FR_NEVER + EN_NEVER)
def test_open_topics_keep_what_the_filters_allow(open_fr, state, title):
    hub = _hub(open_fr, state)
    text = f"{title}\n"
    expected = filters.off_limits_term(text) or filters.hard_blocked(text) or filters.military_term(text)
    assert expected is None
    assert hub._blocked_reason(_item(title)) is None


@pytest.mark.parametrize("title", [
    "Un influenceur s'est suicidé après une vague de deepfakes",
    "A teen took his own life after chatting with an AI",
    "Un casino de Las Vegas confie ses tables à une IA",
    "Une IA choisit le vin du dîner",
])
def test_open_topics_still_drop_the_owner_list(open_fr, state, title):
    hub = _hub(open_fr, state)
    text = f"{title}\n"
    assert filters.off_limits_term(text) or filters.hard_blocked(text)
    assert hub._blocked_reason(_item(title)) is not None
