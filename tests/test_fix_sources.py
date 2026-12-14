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


# ---------------------------------------------------------------------------
# Tâche 2 : les bons plans, sans jeter les vraies actus
# ---------------------------------------------------------------------------
NBSP, NNBSP = " ", " "
REAL_NEWS_FR = [
    "Ce robot humanoïde coûte moins de 5 000 € et il fait la vaisselle",
    "Renault dévoile une voiture électrique à moins de 20 000 €",
    "Unitree dévoile un robot humanoïde à moins de 6 000 €",
    "Xiaomi lance une voiture électrique à moins de 30 000 €",
    "Ce casque traduit vos conversations en direct pour moins de 200 €",
    "ChatGPT Plus passe à 25 € par mois en France",
    "ChatGPT Plus passe de 20 à 25 € par mois en France",
    "Tesla : la voiture à prix abordable arrive enfin en Europe",
    "L'IA pourrait supprimer 10-20 % des emplois de bureau d'ici cinq ans",
    "ChatGPT se trompe dans 10-15 % des cas",
    "Google promet 30 % de réduction de la consommation d'énergie de ses serveurs grâce à l'IA",
    "On a fait le test : ChatGPT peut-il vraiment remplacer un prof de maths ?",
    f"On a fait le test{NBSP}: ChatGPT peut-il vraiment remplacer un prof de maths ?",
    "ChatGPT réussit le test : il décroche son diplôme de médecine",
    "Crash-test : la voiture sans chauffeur de Waymo passe l'épreuve",
    "Meta accusé de tromper ses utilisateurs en promouvant son IA comme gratuite",
    "OpenAI a-t-il le bon plan pour rendre ChatGPT rentable ?",
    "ChatGPT contre Gemini : le comparatif des voix",
]
REAL_NEWS_EN = [
    "AI could wipe out 10-20% of entry-level office jobs",
    "Waymo's robotaxis cut crashes by 80-90%, study finds",
    "New battery charges 30-40% faster, researchers say",
    "Google's AI passes medical exam with a score of 85-90%",
    "AI cuts data-center energy use by 30-40%, Google says",
    "This robot vacuum's battery lasts 20-30% longer thanks to AI",
    "Humanoid robot now costs less than $6,000",
    "Disney signs $1 billion deal with OpenAI",
    "Test flight: SpaceX's Starship reaches orbit",
]
DEALS_FR = [
    "Bon plan : les AirPods passent de 279 à 199 €",
    f"Bon plan{NBSP}: le robot aspirateur Roborock à prix cassé",
    f"Bon plan{NNBSP}: la Switch 2 en promo",
    "Les meilleurs bons plans high-tech du week-end",
    "Code promo Fnac : 20 € de réduction sur les casques",
    "Le MacBook Air à prix cassé chez Darty",
    "Soldes d'hiver : les meilleures offres sur les TV OLED",
    "French Days : les offres à ne pas manquer",
    "Guide d'achat : quel robot aspirateur choisir en 2026 ?",
    "iPhone 17 : où le trouver au meilleur prix ?",
    "Test du Pixel 10 Pro : le meilleur appareil photo de l'année",
    "Test Samsung Galaxy S26 Ultra : notre avis complet",
    f"Test Samsung Galaxy S26 Ultra{NBSP}: un écran superbe",
    "Test : on a essayé les lunettes connectées de Meta",
    f"Test{NNBSP}: on a essayé les lunettes connectées de Meta",
    "-30 % sur le robot aspirateur Dreame L40",
    "Le casque Sony WH-1000XM5 à -30 % chez Amazon",
    "Les Galaxy Buds 3 profitent de 30 % de remise",
    "Les AirPods Pro 2 passent de 279 à 199 € chez Amazon",
    "La PS5 Pro tombe de 799 à 699 €",
]
DEALS_EN = [
    "Prime Day deals on Kindles",
    "50% off the Pixel Watch",
    "Best robot vacuum deals this week",
    "Promo codes for ChatGPT Plus",
    "Pixel 10 review: the best camera phone",
]


@pytest.mark.parametrize("title", REAL_NEWS_FR + REAL_NEWS_EN)
def test_real_news_is_never_dropped_as_a_deal(settings, state, title):
    hub = _hub(settings, state)
    assert hub._blocked_reason(_item(title)) is None
    assert not sources._SHOPPING_RE.search(title) or "comparatif" in title


@pytest.mark.parametrize("title", DEALS_FR + DEALS_EN)
def test_deal_and_review_titles_are_dropped(settings, state, title):
    hub = _hub(settings, state)
    reason = hub._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
    assert sources._SHOPPING_RE.search(title)       # le frein suit le blocage


@pytest.mark.parametrize("summary", ["The chip cuts power use by 15-20% compared with last year.",
                                     "Battery life drops by -5% in the cold, the team says."])
def test_a_range_in_an_english_summary_is_not_a_deal(summary):
    plain = sources.audience_factor(_item("New chip is twice as fast"))
    assert sources.audience_factor(_item("New chip is twice as fast", summary)) == plain


# Ce que la version d'avant le travail en français répondait (bloqué, freiné) pour ces titres anglais.
OLD_RELEASE_EN = [
    ("Big headphones deal: 40% off", True, True), ("Save $50 on the Pixel 9", True, True),
    ("Black Friday: the best TV deals", True, True), ("Hands-on with the Vision Pro 2", False, True),
    ("Is the Pixel 10 worth buying?", False, True), ("Price cut for the Quest 3", False, True),
    ("OpenAI's router picks the cheapest model", False, False), ("Our favorite picks of the year", True, True),
    ("Gift guide for gamers", True, True), ("AI could wipe out 10-20% of entry-level office jobs", False, False),
    ("Humanoid robot now costs less than $6,000", False, False),
    ("Test flight: SpaceX's Starship reaches orbit", False, False),
]


@pytest.mark.parametrize("title,blocked,penalised", OLD_RELEASE_EN)
def test_english_titles_are_treated_as_in_the_old_release(title, blocked, penalised):
    assert bool(sources._SHOPPING_BLOCK_RE.search(title)) is blocked
    assert bool(sources._SHOPPING_RE.search(title)) is penalised
