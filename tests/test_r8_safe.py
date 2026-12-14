"""Deux règles qui ne peuvent qu'enlever (14/12/2026), après sept tours de corrections sur les
règles des sources : aucun bonus « formation » pour la bourse, le trading ou la crypto (limite dite au
propriétaire), et « Test X : » n'écarte une actu que si le titre parle vraiment d'un produit. Sur les
1 148 vrais titres du 14/12 et les 38 posts publiés : aucune différence avec la version installée."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from bot import filters, sources
from bot.models import NewsItem


def _item(title: str, summary: str = "") -> NewsItem:
    return NewsItem(id="u", title=title, summary=summary, url="https://example.com/a", source="x", published=None)


@pytest.fixture(params=[("fr", True), ("en", False)], ids=["fr-ouvert", "en"])
def hub(request):
    lang, open_ = request.param
    st = SimpleNamespace(post_language=lang, open_topics=open_, blacklist_keywords=[], news_feeds=[], x_news_accounts=[])
    filters.configure(st)
    yield sources.NewsHub(st, None, x=None, http_get=lambda *a, **k: (404, ""))
    filters.configure(None)


@pytest.mark.parametrize("title", [
 "Il est devenu millionnaire en tradant avec ChatGPT",
 "Elle est devenue millionnaire grâce à l'IA en spéculant sur Nvidia",
 "Elle est devenue millionnaire grâce à ChatGPT en misant sur les memecoins",
 "Il est devenu millionnaire grâce à l'IA en achetant des ETF",
 "He became a millionaire using ChatGPT to buy Nvidia",
 "This teen became a millionaire using ChatGPT to trade options",
 "This 22-year-old became a millionaire with AI memecoins",
 "Un ado de 15 ans gagne 2 000 € par mois en tradant avec l'IA",
 "Un ado de 14 ans gagne 10 000 € en tradant avec ChatGPT",
 "Grâce à ChatGPT, il a gagné 50 000 € en spéculant sur le Nasdaq",
 "Grâce à ChatGPT, il gagne 2 000 € par mois sur les marchés financiers",
 "She earns $3,000 a month using AI to trade forex",
 "Il gagne 3 000 € par mois avec l'IA grâce à ses dividendes",
 "Il gagne 10 000 € par mois grâce à l'IA avec des NFT",
 "Il est devenu millionnaire grâce aux actions de sociétés d'IA",
 "Il est devenu millionnaire grâce à la bulle de l'IA",
 "This dad became a millionaire thanks to the AI stock boom",
 "Il gagne 5 000 € par mois grâce aux actions Nvidia, portées par l'IA",
 "He made $2 million trading stocks with AI",
 "Comment utiliser ChatGPT pour investir en bourse",
 "How to use ChatGPT for crypto trading",
])
def test_market_money_is_never_a_lesson(title, hub):
    assert not sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
 "Il gagne 5 000 € par mois grâce à ChatGPT",
 "She shares how she makes $10,000 a month with ChatGPT",
 "She earns $8,000 a month using AI, then invests in her kids' education",
 "Il gagne 4 000 € par mois avec l'IA ; il investit tout dans sa formation",
 "Il gagne 3 000 € par mois avec l'IA en vendant des actions de formation",
 "How to get ChatGPT Wrapped 2026 and see your chats with AI bot",
 "Comment traduire un document avec ChatGPT, étape par étape",
 "Un ado de 14 ans a fait 250 000 $ avec Claude",
 "Ce compte TikTok 100 % généré et géré par IA a 3 millions d'abonnés",
 "How I make $2,000 a month grading trading cards with AI",
])
def test_real_lessons_keep_their_bonus(title, hub):
    assert sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
 "Test Ariane 6 : le lanceur européen réussit son vol",
 "Test Starship 12 : SpaceX rattrape le booster",
 "Test d'Ariane 6 : réussite totale",
 "Test du Neuralink N2 : le patient joue à Mario Kart",
 "Test Covid 19 : la HAS change ses règles",
 "Test: Starship V3 flies for the first time",
 "Test: GPT-5 passes the bar exam",
 "Test Starship 12 : les caméras filment le retour du booster",
 "Test Neuralink N2 : le patient joue sur PC",
 "Test Ariane 6 : la commission rend un avis favorable",
 "Test Moderna ARNm-1283 : avis favorable de l'EMA",
])
def test_news_starting_with_test_is_not_a_deal(title, hub):
    assert "bon plan" not in (hub._blocked_reason(_item(title)) or "")


@pytest.mark.parametrize("title", [
 "Test du Galaxy S26 Ultra : notre avis",
 "Test : iPhone 18 Pro, le meilleur smartphone d'Apple ?",
 "Test de la PS6 : la console qui change tout",
 "Test du MacBook Air M5 : le portable parfait ?",
 "Test Xiaomi 15T Pro : un excellent rapport qualité-prix",
 "Test du Pixel 11 Pro : la photo avant tout",
 "Test Sony WH-1000XM7 : le casque roi",
 "TEST : Pixel 10",
 "Test Xiaomi Mijia Vacuum Cleaner 4 Max : un aspirateur-balai",
 "Test TCL 27P2A Pro-A : un moniteur Mini-Led 1440p 320 Hz",
 "Test Baseus X1 Pro : Faut-il acheter cette caméra solaire 3K ?",
])
def test_product_reviews_stay_blocked(title, hub):
    assert "bon plan" in (hub._blocked_reason(_item(title)) or "")
