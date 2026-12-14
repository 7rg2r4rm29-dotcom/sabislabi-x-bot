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


# ---------------------------------------------------------------------------
# 2. Les remises françaises : bloquées, ou au moins freinées
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "30 % de réduction sur les AirPods Pro 3",
    f"30{NNBSP}% de réduction sur les AirPods Pro 3",
    "Jusqu'à 50 % de réduction sur les TV Samsung",
    "Les TV Samsung jusqu'à -50 %",
    "Les TV Samsung jusqu’à −50 %",
])
def test_french_discounts_are_dropped(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
    assert sources.audience_factor(_item(title)) < 1.0


@pytest.mark.parametrize("title", [
    "Le Galaxy S26 à 699 € au lieu de 899 €",
    f"Le Galaxy S26 à 699{NBSP}€ au lieu de 899{NBSP}€",
])
def test_was_price_is_penalised(title):
    plain = sources.audience_factor(_item("Le Galaxy S26 arrive en France"))
    assert sources.audience_factor(_item(title)) == pytest.approx(plain * sources.SHOPPING_PENALTY)


@pytest.mark.parametrize("title", [
    "Une réduction de 30 % des émissions grâce à l'IA",
    "Google promet 30 % de réduction de la consommation d'énergie de ses serveurs grâce à l'IA",
    "L'IA réduit les délais de -50 % dans les usines de Lyon",
    "ChatGPT Plus coûtera 25 € au lieu de 20 €",
    "ChatGPT Plus passera à 25 € au lieu de 20 € en janvier",
])
def test_reductions_in_the_news_are_kept(settings, state, title):
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources.audience_factor(_item(title)) >= 1.0


# ---------------------------------------------------------------------------
# 3. Une hausse de prix et les « Test … » qui sont des actus restent
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Le Game Pass passe de 17,99 à 26,99 € chez Microsoft",
    "Le prix de la Switch 2 passe de 449 à 499 € chez Nintendo",
    "Les abonnements passent de 9 à 12 € chez Disney+",
    "Test de Turing : une IA a trompé 73 % des participants",
    "Test réussi pour Starship : la fusée revient se poser",
    "Test des robotaxis à Paris : ce qu'il faut savoir",
    "Test du moteur fusée : SpaceX réussit son vol",
    "Test du vaccin contre la grippe créé avec l'IA",
])
def test_real_news_with_price_or_test_words_is_kept(settings, state, title):
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources.audience_factor(_item(title)) >= 1.0


@pytest.mark.parametrize("title", [
    "Les AirPods Pro 3 passent de 279 à 199 € chez Amazon",
    f"Les AirPods Pro 3 passent de 279{NBSP}€ à 199{NBSP}€ chez Amazon",
    "Le Pixel 10 tombe de 899 à 649 €",
    "Le MacBook Air chute de 1 299 à 999 €",
    "Test du Pixel 10 Pro : le meilleur Android ?",
    "Test Samsung Galaxy S26 Ultra : notre avis complet",
    "Test de la Nintendo Switch 2 : une vraie réussite",
    "Test de l'iPhone 17 Air",
    "Test : le Galaxy Z Fold 8 est-il le meilleur pliable ?",
    "TEST : Pixel 10",
    "Test – Galaxy S26 : notre verdict",
    "Test des Meta Ray-Ban : faut-il craquer ?",
    "Test du casque Sony : vaut-il son prix ?",
])
def test_price_drops_and_product_reviews_are_dropped(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
    assert sources.audience_factor(_item(title)) < 1.0


# ---------------------------------------------------------------------------
# 4. Les levées de fonds françaises gardent leur frein ; l'anglais ne bouge pas
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Une start-up française lève 100 M€",
    f"Mistral lève 600{NBSP}M€",
    "Cette société lève 1,7 Md€ pour ses puces",
    "Une société de Lyon lève 25 millions d'euros",
    "La start-up de Xavier Niel ouvre un bureau à Lyon",
])
def test_french_funding_titles_are_insider_news(title):
    assert sources.audience_factor(_item(title)) == pytest.approx(sources.INSIDER_PENALTY)


@pytest.mark.parametrize("title,summary,factor", [
    ("Humanoid robots are learning to fold laundry, and a start-up in Shenzhen says it can ship them", "", 1.6),
    ("Pentagon picks an AI start-up for its new contract", "", 1.0),
    ("New chip is twice as fast", "A start-up in Austin built it.", 1.0),
])
def test_english_start_up_scores_do_not_move(title, summary, factor):
    assert sources.audience_factor(_item(title, summary)) == pytest.approx(factor)


# ---------------------------------------------------------------------------
# 5. Le coup de pouce : les mêmes formes resserrées
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Une garantie de 5 ans pour les batteries de la Renault 5",
    "OpenAI et Microsoft signent un contrat de 10 ans",
    "Netflix revendique 300 millions d'abonnés",
    "Free dépasse les 15 millions d'abonnés à la fibre",
    "Microsoft a gagné 30 milliards de dollars au dernier trimestre",
    "Google a gagné la bataille des navigateurs",
    "La majorité numérique à 15 ans votée",
    "Netflix gains 9 million subscribers",
    "Elon Musk loses 2 million followers on X",
])
def test_no_boost_for_ordinary_ages_audiences_and_earnings(title):
    assert sources.audience_factor(_item(title)) == pytest.approx(1.0)


@pytest.mark.parametrize("title", [
    "Un ado de 14 ans a fait fortune avec une appli codée par ChatGPT",
    "À 17 ans, elle crée une appli qui cartonne",
    "Ce créateur a 3 millions d'abonnés sur TikTok",
    "Elle gagne 3 000 € par mois avec ses vidéos IA",
    "Elle a gagné 120 000 € en vendant des coloriages générés par l'IA",
    "Une lycéenne âgée de 16 ans a créé un capteur avec l'IA",
    "This AI influencer has 3 million followers on Instagram",
])
def test_boost_for_a_person_and_a_creator(title):
    assert sources.audience_factor(_item(title), french=True) == pytest.approx(sources.WOW_BOOST)
