"""Collecte des actus, septième relecture : les cas voisins de la sixième (« jusqu'à -N % » après une
baisse, « Test X : » qui est une actu, magasins dans le seul titre, comptes d'institutions, argent de la
bourse, « menacé par l'IA », « Claude » dans les titres anglais). Aucun appel réseau."""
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


def _both(settings):
    """Les deux comptes : en français (sujets ouverts) et en anglais."""
    for lang in ("fr", "en"):
        settings.post_language = lang
        settings.open_topics = lang == "fr"
        filters.configure(settings)
        yield lang


# ---------------------------------------------------------------------------
# 1. « jusqu'à -N % » : une baisse suivie de n'importe quel complément court est une actu
# ---------------------------------------------------------------------------
DROP_NEWS = [
    "L'IA réduit le temps de diagnostic jusqu'à -60 %",
    "L'IA réduit les erreurs médicales jusqu'à -40 %",
    "Grâce à l'IA, Google réduit la consommation de ses data centers jusqu'à -40 %",
    "L'IA permet de réduire la consommation d'eau des data centers jusqu'à -40 %",
    "Ce robot réduit la facture énergétique des usines jusqu'à -30 %",
    "Réduction des émissions jusqu'à -30 %",
    "L'IA réduit les émissions de CO2 jusqu'à -30 %",
]
DROP_DEALS = [
    "Les prix chutent : les TV Samsung jusqu'à -50 %",
    "Facture d'énergie : les radiateurs connectés jusqu'à -40 %",
    "Pour les consommateurs, les TV Samsung jusqu'à -50 %",
    "Samsung baisse le prix de ses TV jusqu'à -50 %",
    "Amazon réduit ses écouteurs Sony jusqu'à -40 %",
]


@pytest.mark.parametrize("title", DROP_NEWS)
def test_a_drop_verb_with_any_short_object_is_news(settings, state, title):
    for _ in _both(settings):
        assert _hub(settings, state)._blocked_reason(_item(title)) is None
    # Pas freiné comme un bon plan (« data centers » reste un mot d'initiés, freiné à part).
    assert sources._deal_hit(sources._SHOPPING_RE, title) is None


@pytest.mark.parametrize("title", DROP_DEALS)
def test_a_drop_on_a_product_brand_or_price_is_still_a_deal(settings, state, title):
    for _ in _both(settings):
        reason = _hub(settings, state)._blocked_reason(_item(title))
        assert reason and reason.startswith("bon plan")


def test_airpods_price_drop_stays_blocked_or_penalised(settings, state):
    title = "Les prix des AirPods baissent jusqu'à -40 %"
    assert _hub(settings, state)._blocked_reason(_item(title)) or _fr(title) <= sources.SHOPPING_PENALTY + 1e-9


# ---------------------------------------------------------------------------
# 2. « Test X : » : la marque ou la sorte d'appareil seulement dans le nom du produit, ou juste après
#    les deux-points ; « avis » seulement « notre avis », « avis complet »…
# ---------------------------------------------------------------------------
TEST_NEWS_R7 = [
    "Test Starship 12 : les caméras filment le retour du booster",
    "Test Starship 12 : SpaceX rattrape le booster sous l'œil des caméras",
    "Test Neuralink N2 : le patient joue sur PC",
    "Test du Neuralink N2 : le patient joue à Mario Kart sur Switch",
    "Test Ariane 6 : la commission rend un avis favorable",
    "Test Moderna ARNm-1283 : avis favorable de l'EMA",
]
TEST_REVIEWS_R7 = [
    "Test Xiaomi Mijia Vacuum Cleaner 4 Max : un aspirateur-balai en manque de souffle",
    "Test TCL 27P2A Pro-A : un moniteur Mini-Led 1440p 320 Hz réactif et ultra lumineux",
    "Test Baseus X1 Pro : Faut-il acheter cette caméra solaire 3K sans abonnement ?",
    "Test du Galaxy S26 Ultra : notre avis",
    "Test : iPhone 18 Pro, le meilleur smartphone d'Apple ?",
    "Test de la PS6 : la console qui change tout",
    "Test Fairphone 6 : le plus réparable",
    "Test Kindle Colorsoft 2 : la liseuse couleur",
    "Test OnePlus 15 : prise en main",
    "Test Nothing Phone 3 : l'avis de la rédaction",
]


@pytest.mark.parametrize("title", TEST_NEWS_R7)
def test_test_news_with_incidental_words_is_kept(settings, state, title):
    for _ in _both(settings):
        assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources._deal_in_title(title) is None


@pytest.mark.parametrize("title", TEST_REVIEWS_R7)
def test_real_reviews_are_still_dropped(settings, state, title):
    for _ in _both(settings):
        reason = _hub(settings, state)._blocked_reason(_item(title))
        assert reason and reason.startswith("bon plan")


# ---------------------------------------------------------------------------
# 3. Prix barré : le magasin ou la promo dans le TITRE, et le magasin seulement comme magasin
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title,summary", [
    ("Une promotion d'ingénieurs a construit un satellite pour 5 000 € au lieu de 500 000 €", ""),
    ("Ce robot coûte 20 000 € au lieu de 100 000 €", "Une start-up soutenue par Amazon."),
    ("Grâce à l'IA, Amazon livre ses colis pour 2 € au lieu de 5 €", ""),
])
def test_a_cohort_or_a_shop_outside_a_shop_form_is_not_a_deal(title, summary):
    base = sources.audience_factor(_item(title), french=True)
    assert _fr(title, summary) == pytest.approx(base) and base >= 1.0
    assert _en(title, summary) >= 1.0


@pytest.mark.parametrize("title", [
    "Les AirPods Pro 3 pour 199 € au lieu de 279 € chez Amazon",
    "Promo : la PS5 Pro coûte 599 € au lieu de 799 € chez Fnac",
    "Amazon brade les AirPods Pro 3 pour 199 € au lieu de 279 €",
    "Les AirPods Pro 3 pour 199 € au lieu de 279 € sur Cdiscount",
])
def test_a_shop_or_a_promo_in_the_title_keeps_the_penalty(title):
    assert _fr(title) == pytest.approx(sources.SHOPPING_PENALTY)
    assert _en(title) == pytest.approx(sources.SHOPPING_PENALTY)


# ---------------------------------------------------------------------------
# 4. Le compte d'une institution ou d'une marque n'est pas une histoire « formation »
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Cette chaîne YouTube de la NASA, qui utilise l'IA pour ses vidéos, a passé le cap du million d'abonnés",
    "Ce compte X de Tesla, qui parle souvent d'IA, franchit le cap des 200 millions d'abonnés",
])
def test_institution_accounts_are_not_lessons(title):
    assert not sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
    "Cette chaîne YouTube de cuisine générée par IA atteint 2 millions d'abonnés",
    "Ce compte TikTok des Pays-Bas créé par IA a 3 millions d'abonnés",
])
def test_topic_accounts_made_with_ai_stay_lessons(title):
    assert sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 5. L'argent de la bourse, d'une bulle ou d'un placement n'est jamais une histoire « formation »
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Il est devenu millionnaire grâce aux actions de sociétés d'IA",
    "Il est devenu millionnaire grâce à la bulle de l'IA",
    "This dad became a millionaire thanks to the AI stock boom",
    "Il gagne 5 000 € par mois grâce aux actions Nvidia, portées par l'IA",
    "Grâce aux actions d'IA, il gagne 5 000 € par mois",
    "He makes $5,000 a month investing in AI stocks",
    "Elle gagne 3 000 € par mois avec le trading par IA",
])
def test_stock_and_bubble_money_is_never_a_lesson(title):
    assert not sources.is_pillar(_item(title))
    assert _fr(title) <= 1.0


# ---------------------------------------------------------------------------
# 6. « menacé par l'IA » n'est pas gagner de l'argent avec l'IA ; un prix de compétition non plus
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "A nurse earns $90,000 a year, now threatened by AI",
    "Un développeur de 25 ans gagne 6 000 € par mois, menacé par l'IA",
    "Un ado de 14 ans gagne 250 000 $ par an, remplacé par une IA",
    "Grâce à l'IA, un ado de 16 ans a gagné 3 millions de dollars lors d'une compétition de Fortnite",
])
def test_threatened_by_ai_or_a_prize_is_not_a_lesson(title):
    assert not sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
    "Il gagne 3 000 € par mois avec des vidéos créées par l'IA",
    "Ce créateur gagne 10 000 € par mois grâce à ses vidéos faites par IA",
    "He makes $10,000 a month from books written by AI",
])
def test_money_made_by_ai_work_stays_a_lesson(title):
    assert sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 7. « Claude » suivi d'un petit mot d'un titre anglais en majuscules reste l'outil d'IA
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "How To Use Claude Like A Pro In 2026",
    "How To Get Started With Claude Today",
    "How I Use Claude Every Day To Save Hours",
    "Here's How To Use Claude Instead Of Google",
])
def test_claude_before_title_case_words_is_the_ai_tool(title):
    assert sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
    "Claude Lelouch : voici comment il a tourné son dernier film",
    "Jean-Claude Van Damme : voici comment il garde la forme à 66 ans",
    "Comment faire une raclette parfaite selon Claude, chef étoilé",
    "Claude Debussy : voici comment il a composé La Mer",
    "Claude François : voici comment il a créé ses Claudettes",
    "Claude Monet : voici comment il a peint les Nymphéas",
])
def test_claude_namesakes_stay_non_lessons(title):
    assert not sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 8. Le prix de l'électricité, de l'essence ou des batteries qui baisse est une actu
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Les prix de l'électricité baissent jusqu'à -15 %",
    "Le prix des batteries chute jusqu'à -30 %",
    "Le prix des panneaux solaires baisse jusqu'à -30 %",
    "Le prix de l'essence baisse jusqu'à -10 %",
])
def test_an_energy_price_drop_is_news(settings, state, title):
    for _ in _both(settings):
        assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert _fr(title) >= 1.0


@pytest.mark.parametrize("title", [
    "Le prix des batteries Anker chute jusqu'à -30 %",
    "Le prix de l'électricité baisse chez TotalEnergies jusqu'à -15 %",
    "Le prix des batteries pour smartphones chute jusqu'à -30 %",
    "Les prix des TV chutent jusqu'à -50 %",
])
def test_an_energy_price_with_a_brand_shop_or_device_is_still_a_deal(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
