"""Collecte des actus, sixième relecture : les cas voisins de la cinquième (« Claude » dans les titres
anglais où chaque mot prend une majuscule, prix barrés chez un magasin, « jusqu'à -N % », argent sans
lien avec l'IA, modes d'emploi qui enlèvent quelque chose, audiences qui grandissent, « Test … » qui est
une actu). Aucun appel réseau."""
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


# ---------------------------------------------------------------------------
# 3. « jusqu'à -N % » : seule une baisse juste avant « jusqu'à » (et pas celle d'un prix) est une actu
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Les prix chutent : les TV Samsung jusqu'à -50 %",
    "Facture d'énergie : les radiateurs connectés jusqu'à -40 %",
    "Pour les consommateurs, les TV Samsung jusqu'à -50 %",
    "Les prix des TV chutent jusqu'à -50 %",
    "Samsung baisse ses TV jusqu'à -50 %",
])
def test_a_discount_with_a_drop_word_elsewhere_is_still_a_deal(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")


@pytest.mark.parametrize("title", [
    "La facture d'électricité réduite jusqu'à -50 %",
    "Les émissions de CO2 chutent jusqu'à -30 %",
    "Ce frigo connecté consomme jusqu'à -40 %",
    "L'IA réduit la facture jusqu'à -30 %.",
    "La consommation d'eau des usines baisse jusqu'à -50 %",
])
def test_a_drop_that_gives_the_percentage_is_news(settings, state, title):
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert _fr(title) >= 1.0


def test_a_product_price_drop_is_at_least_penalised(settings, state):
    title = "Les prix des AirPods baissent jusqu'à -40 %"
    assert _fr(title) <= sources.SHOPPING_PENALTY + 1e-9
    assert _fr("Les prix des TV chutent jusqu'à -30 % cet hiver") == pytest.approx(sources.SHOPPING_PENALTY)


def test_a_price_forecast_from_a_study_is_news(settings, state):
    title = "Le prix des TV baisse jusqu'à -30 % en 2027 selon une étude"
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert _fr(title) >= 1.0
    assert _en(title) >= 1.0


# ---------------------------------------------------------------------------
# 4. De l'argent : seulement gagné AVEC l'IA (« avec », « grâce à », « en vendant des images IA »),
#    pas un salaire ou un prix avec l'IA citée à côté, ni « sans IA »
# ---------------------------------------------------------------------------
MONEY_AI_NEARBY = [
    "Une infirmière gagne 1 900 € par mois : l'IA va-t-elle changer son métier ?",
    "Un enseignant gagne 2 500 € net, l'IA pourrait-elle le remplacer ?",
    "Kylian Mbappé : il gagne 6 millions d'euros par mois et investit dans l'IA",
    "A nurse earns $90,000 a year, but AI could change that",
    "Grâce à l'IA, un ado de 16 ans a gagné 3 millions de dollars à la Coupe du monde de Fortnite",
    "Un ado de 14 ans gagne 250 000 $ avec ce simple stratagème, sans IA",
    "A teacher earns $60,000 a year during the AI boom",
]
MONEY_WITH_AI = [
    "Elle gagne 5 000 € par mois sur Etsy en vendant des images Midjourney",
    "Grâce aux outils d'IA, elle gagne 3 000 € par mois",
    "Avec ChatGPT, ce retraité gagne 2 000 € par mois",
    "Ce créateur gagne 10 000 € par mois grâce à ses vidéos faites par IA",
    "Un ado de 15 ans gagne 20 000 € avec son appli d'IA",
    "Il gagne 8 000 € par mois en créant des vidéos avec Sora",
    "Elle gagne 2 000 € par mois avec des livres de coloriage IA",
    "He earns $4,000 a month thanks to ChatGPT",
    "Thanks to AI, this mom earns $3,000 a month",
    "He makes $10,000 a month from AI-generated books",
    "She makes $8,000 a month with her AI art shop",
]


@pytest.mark.parametrize("title", MONEY_AI_NEARBY)
def test_money_with_ai_only_nearby_is_not_a_lesson(title):
    assert not sources.is_pillar(_item(title))
    assert not sources.is_pillar(_item("Rien", title))


@pytest.mark.parametrize("title", MONEY_WITH_AI)
def test_money_earned_with_ai_is_a_lesson(title):
    assert sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 5. Modes d'emploi : refusés seulement pour se débarrasser de l'outil lui-même, ou pour une fuite
#    de l'outil ou d'un modèle
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Comment enlever le fond d'une image avec ChatGPT, étape par étape",
    "Comment utiliser ChatGPT pour détecter une fuite d'eau chez vous",
    "How to use ChatGPT to find leaks in your budget",
    "Here's how to turn on and off ChatGPT memory",
    "Here's how to remove the background of a photo with ChatGPT",
    "Voici comment supprimer les doublons de vos photos avec l'IA",
])
def test_how_tos_that_remove_something_else_are_lessons(title):
    assert sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
    "How to get rid of Copilot in Windows 11",
    "Comment désactiver Gemini sur Android",
    "How to access the Claude Code leak",
    "Comment obtenir la fuite de GPT-6",
    "Here's how to disable AI Overviews in Google Search",
    "Here's how to remove Meta AI from WhatsApp",
    "Here's how to turn Gemini off on your phone",
    "Voici comment désactiver l'IA de Gmail",
    "Voici comment se débarrasser de Copilot dans Windows 11",
    "Voici comment lire la fuite de GPT-6 avec ChatGPT",
])
def test_how_tos_to_remove_the_tool_or_use_a_leak_are_not_lessons(title):
    assert not sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 6. Des audiences qui grandissent, et « devenu millionnaire avec l'IA »
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Cette créatrice IA vient de passer le cap du million d'abonnés",
    "Cette créatrice IA a franchi le cap des 500 000 abonnés",
    "This creator amassed 2 million followers with AI art",
    "This AI influencer boasts 3 million followers",
    "A 14-year-old girl has become a millionaire with AI",
    "This mom became a millionaire with ChatGPT",
    "Cette mère de famille est devenue millionnaire grâce à ChatGPT",
    "Cette chaîne YouTube de cuisine générée par IA atteint 2 millions d'abonnés",
])
def test_creator_success_stories_are_lessons(title):
    assert sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
    "TikTok passe le cap du milliard d'abonnés",
    "Netflix franchit le cap des 300 millions d'abonnés grâce à l'IA",
    "Un ado de 16 ans est devenu millionnaire au poker en ligne",
    "A 16-year-old became a millionaire playing Fortnite",
    "This mom became a millionaire after winning the lottery, now she uses AI",
])
def test_platforms_and_fortunes_without_ai_are_not_lessons(title):
    assert not sources.is_pillar(_item(title))


# ---------------------------------------------------------------------------
# 7. « Test X : » : bloqué seulement si le titre dit que c'est le test d'un produit grand public
# ---------------------------------------------------------------------------
TEST_NEWS_R6 = [
    "Test Ariane 6 : le lanceur européen réussit son vol",
    "Test Starship 12 : SpaceX rattrape le booster",
    "Test d'Ariane 6 : réussite totale",
    "Test du Neuralink N2 : le patient joue à Mario Kart",
    "Test Covid 19 : la HAS change ses règles",
    "Test: Starship V3 flies for the first time",
    "Test: GPT-5 passes the bar exam",
    "Test Ariane 6 : la fusée montre sa puissance",
]
TEST_REVIEWS_R6 = [
    "Test du Galaxy S26 Ultra : notre avis",
    "Test : iPhone 18 Pro, le meilleur smartphone d'Apple ?",
    "Test de la PS6 : la console qui change tout",
    "Test Xiaomi 15T Pro : un excellent rapport qualité-prix",
    "TEST Galaxy S26 Ultra : le meilleur",
    "Test Pixel 10 Pro: notre avis complet",
    # Les trois vrais tests de produits lus dans les flux.
    "Test Xiaomi Mijia Vacuum Cleaner 4 Max : un aspirateur-balai en manque de souffle",
    "Test TCL 27P2A Pro-A : un moniteur Mini-Led 1440p 320 Hz réactif et ultra lumineux",
    "Test Baseus X1 Pro : Faut-il acheter cette caméra solaire 3K sans abonnement ?",
]


@pytest.mark.parametrize("lang", ["en", "fr"])
@pytest.mark.parametrize("title", TEST_NEWS_R6)
def test_test_news_is_kept_on_both_accounts(settings, state, title, lang):
    settings.post_language = lang
    settings.open_topics = lang == "fr"
    filters.configure(settings)
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources._deal_in_title(title) is None


@pytest.mark.parametrize("title", TEST_REVIEWS_R6)
def test_product_reviews_are_still_dropped(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
