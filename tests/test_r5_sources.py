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


# ---------------------------------------------------------------------------
# 2. De l'argent, en français : un montant seulement après un verbe de gain, et l'IA dans le titre ;
#    une perte, une arnaque, un vol ou une réclamation ne comptent jamais
# ---------------------------------------------------------------------------
FR_MONEY_NOT_AI = [
    "Une infirmière gagne 1 900 € : la grille des salaires 2027",
    "Un enseignant gagne 2 500 € net après 10 ans de carrière",
    "Kylian Mbappé : il gagne 6 millions d'euros par mois au Real Madrid",
    "Le patron de Stellantis : il a gagné 36 millions d'euros en 2025",
    "Un ado de 16 ans a gagné 3 millions de dollars à la Coupe du monde de Fortnite",
    "Un ado de 17 ans arnaqué de 5 000 € par une fausse IA",
    "Une retraitée de 80 ans perd 40 000 € dans une arnaque au faux conseiller",
    "Un ado de 15 ans a été piraté : ses 2 000 € volés",
    "Une étudiante de 22 ans réclame 3 000 € à son école",
    "Un ado de 14 ans a fait fortune avec une appli",
    "Un ado de 16 ans devenu millionnaire au poker en ligne",
    "Elle gagne 3 000 € par mois avec ses vidéos",
    "Un ado de 15 ans arnaqué par un faux site fait avec l'IA",
    "Une créatrice de 25 ans a perdu 3 000 € à cause de ChatGPT",
]
FR_MONEY_WITH_AI = [
    "Un ado de 14 ans a gagné 250 000 $ avec Claude",
    "Un ado de 14 ans a fait 250 000 $ avec Claude",
    "Un ado de 17 ans empoche 10 000 € par mois avec une appli créée avec l'IA",
    "Une étudiante de 20 ans touche 2 000 € par mois grâce à ChatGPT",
    "Grâce à ChatGPT, elle gagne 3 000 € par mois",
    "Il a gagné 12.000 € avec une appli codée par Claude",
    "Un ado de 14 ans a fait fortune avec une appli codée par ChatGPT",
    "Millionnaire grâce à l'IA, un ado de 16 ans raconte sa méthode",
    "Après avoir perdu son emploi, elle gagne 4 000 € par mois avec l'IA",
]


@pytest.mark.parametrize("title", FR_MONEY_NOT_AI)
def test_french_money_without_ai_or_lost_is_not_a_lesson(title):
    _not_lesson(title)


@pytest.mark.parametrize("title", FR_MONEY_WITH_AI)
def test_french_money_earned_with_ai_is_a_lesson(title):
    _lesson(title)
    assert _fr(title) == pytest.approx(sources.WOW_BOOST)


# ---------------------------------------------------------------------------
# 3. Une audience : celle d'un créateur qui GRANDIT ; pas une institution ni une marque, pas une
#    perte, une condamnation ou un scandale
# ---------------------------------------------------------------------------
AUDIENCE_NOT_LESSON = [
    "Cette chaîne YouTube de la NASA atteint 20 millions d'abonnés",
    "Ce compte TikTok de McDonald's a 10 millions d'abonnés",
    "Ce compte TikTok d’un ministre a 2 millions d'abonnés",
    "Une créatrice de 25 ans victime de harcèlement perd 100 000 abonnés",
    "Un youtubeur condamné pour arnaque à ses 500 000 abonnés",
    "Un streameur banni de Twitch : ses 3 millions d'abonnés furieux",
    "Elle a perdu 2 millions d'abonnés après un scandale lié à l'IA",
    "His YouTube channel lost 2 million subscribers after the scandal",
    "The streamer was banned from Twitch, his 5 million followers react",
    "Ce youtubeur condamné compte 2 millions d'abonnés",
    "Il a perdu 2 millions d'abonnés sur sa chaîne",
    "Banni de TikTok, ce créateur avait 3 millions d'abonnés",
    "Ce créateur insulte ses 2 millions d'abonnés",
    "This creator was sued by his 2 million subscribers",
]
AUDIENCE_LESSON = [
    "Cette chaîne YouTube faite avec l'IA atteint 1 million d'abonnés",
    "Ce compte TikTok 100 % IA réunit 2 millions d'abonnés",
    "Ce créateur dépasse 2 millions d'abonnés grâce à ses vidéos IA",
    "Un lycéen de 17 ans compte 2 millions d'abonnés",
    "This AI creator hits 1 million subscribers",
    "Her AI cartoon channel reached 3 million subscribers",
]


@pytest.mark.parametrize("title", AUDIENCE_NOT_LESSON)
def test_institution_brand_and_lost_audiences_are_not_lessons(title):
    _not_lesson(title)


@pytest.mark.parametrize("title", AUDIENCE_LESSON)
def test_a_creator_s_growing_audience_is_a_lesson(title):
    _lesson(title)
    assert _fr(title) == pytest.approx(sources.WOW_BOOST)


# ---------------------------------------------------------------------------
# 4. Un âge, en anglais : la personne réussit quelque chose (« made », « built », « has 2 million
#    followers »), pas « has gone missing », « is suing », « went to court »
# ---------------------------------------------------------------------------
EN_AGE_NOT_LESSON = [
    "A 9-year-old has gone missing after chatting with ChatGPT",
    "A 15-year-old is suing the makers of ChatGPT",
    "A 14-year-old went to hospital after using ChatGPT",
    "A 16-year-old made $3 million at the Fortnite World Cup",
    "A 13-year-old became a millionaire selling sneakers",
    "A 12-year-old has been talking to Claude every night",
]
EN_AGE_LESSON = [
    "A 15-year-old has 2 million followers for his AI cartoons",
    "This 16-year-old's app built with ChatGPT makes $5,000 a month",
    "A 17-year-old built an app with ChatGPT and makes $10,000 a month",
    "A 14-year-old made $250,000 using Claude",
    "A 16-year-old coded a video game with AI",
    "A 12-year-old sold drawings made with Midjourney",
    "A 15-year-old gained 1 million followers on TikTok",
]


@pytest.mark.parametrize("title", EN_AGE_NOT_LESSON)
def test_an_english_age_without_a_success_is_not_a_lesson(title):
    _not_lesson(title)


@pytest.mark.parametrize("title", EN_AGE_LESSON)
def test_an_english_age_with_a_success_is_a_lesson(title):
    _lesson(title)


# ---------------------------------------------------------------------------
# 5. « Test X » tout court : une espace avant les deux-points (à la française), sinon une actu ;
#    les titres anglais restent bloqués comme avant le travail en français
# ---------------------------------------------------------------------------
TEST_HEADLINES_KEPT = [
    "Test Flight 12: SpaceX catches Starship booster again",
    "Test GPT-5: OpenAI's model aces the bar exam",
    "Test Starship V3: SpaceX's rocket explodes on the pad",
    "Test 2: Neuralink's second patient plays Mario Kart",
    "Test Pilot 2 - Boeing's Starliner returns",
    "Test Xbox Series X2 – Microsoft dévoile la console",
    "Test COVID-19 : la HAS change ses règles",
    "Test Covid-19 : la HAS change ses règles",
    "Test H5N1 : les éleveurs dépistés dès lundi",
    "Test Samsung Galaxy S26 Ultra: our verdict",
]
TEST_REVIEWS_STILL = [
    "Test Samsung Galaxy S26 Ultra : un écran superbe",
    "Test Xiaomi 15T Pro : le meilleur rapport qualité-prix",
    "Test Pixel 10 Pro – notre avis complet",
    "Test du Pixel 10 Pro – le meilleur Android ?",
    "Test de l'iPhone 17 Air",
]


@pytest.mark.parametrize("lang", ["en", "fr"])
@pytest.mark.parametrize("title", TEST_HEADLINES_KEPT)
def test_test_headlines_are_kept_on_both_accounts(settings, state, title, lang):
    settings.post_language = lang
    settings.open_topics = lang == "fr"
    filters.configure(settings)
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources._deal_in_title(title) is None


@pytest.mark.parametrize("title", TEST_REVIEWS_STILL)
def test_test_reviews_are_still_dropped(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")


# ---------------------------------------------------------------------------
# 6. Un prix barré : après « à », « : », en début de titre ou avec un magasin ; jamais une économie
#    racontée par l'actu (« coûte 20 000 € au lieu de 100 000 € »)
# ---------------------------------------------------------------------------
COST_NEWS = [
    "Ce robot coûte 20 000 € au lieu de 100 000 € pour un humanoïde classique",
    "Grâce à l'IA, ce cancer est détecté pour 50 € au lieu de 500 €",
    "Ce bras robotique fabriqué pour 300 € au lieu de 3 000 €",
    "La batterie revient à 80 € au lieu de 120 € par voiture",
    "Chez Renault, la batterie coûtera 5 000 € au lieu de 8 000 €",
    "Ce test sanguin coûtait 900 € au lieu de 90 € il y a dix ans",
]
WAS_PRICE_DEALS = [
    "699 € au lieu de 899 € : le Galaxy S26 baisse enfin",
    "Le Galaxy S26 699 € au lieu de 899 € chez Amazon",
    "Promo Fnac, le casque Sony WH-1000XM6 299 € au lieu de 399 €",
    "Les AirPods Pro 199 € au lieu de 279 € chez Darty",
    "Le Galaxy S26 est à 699 € (au lieu de 899 €)",
]


@pytest.mark.parametrize("title", COST_NEWS)
def test_a_cost_in_the_news_is_not_a_deal(title):
    assert sources._deal_hit(sources._SHOPPING_RE, title) is None


def test_cost_news_keeps_its_score():
    assert _fr(COST_NEWS[0]) == pytest.approx(sources.WOW_BOOST)
    assert _fr(COST_NEWS[1]) == pytest.approx(1.0)


@pytest.mark.parametrize("title", WAS_PRICE_DEALS)
def test_a_was_price_in_a_deal_is_penalised(title):
    assert sources._deal_hit(sources._SHOPPING_RE, title)


# ---------------------------------------------------------------------------
# 7. Les mots du second pilier ne donnent plus le coup de pouce tout seuls (« voici comment »,
#    « astuces », « généré par l'IA ») : sur le compte en français, il vient des histoires « formation »
# ---------------------------------------------------------------------------
PILLAR_WORDS_ALONE = [
    "SNCF : une panne bloque les réservations de TER, voici comment acheter votre billet",
    "Salaire : votre bulletin de paie va beaucoup changer dès le 1er janvier 2027, voici comment",
    "Sur LinkedIn, 42 % des publications seraient générées par l’IA",
    "Cinq astuces pour réussir vos crêpes",
    "Déclarer ses impôts en ligne, étape par étape",
    "Comment utiliser le nouveau pass Navigo",
    "Ces images créées avec l'IA inondent Facebook",
]


@pytest.mark.parametrize("title", PILLAR_WORDS_ALONE)
def test_pillar_words_alone_get_no_boost(title):
    assert _fr(title) == pytest.approx(1.0)
    assert _en(title) == pytest.approx(1.0)


def test_a_real_how_to_keeps_its_boost_on_the_french_account():
    title = "Voici comment utiliser ChatGPT pour faire vos courses"
    assert _fr(title) == pytest.approx(sources.WOW_BOOST)


# ---------------------------------------------------------------------------
# 8. « jusqu'à -N % » : une baisse racontée par l'actu (facture, émissions, consommation) n'est pas
#    une remise ; une baisse de prix d'un produit reste au moins freinée
# ---------------------------------------------------------------------------
SAVINGS_KEPT = [
    "La facture d'électricité réduite jusqu'à -50 %",
    "Les émissions de CO2 chutent jusqu'à -30 %",
    "Ce frigo connecté consomme jusqu'à -40 %",
    "L'État accorde 30 % de réduction sur les abonnements de transport",
]


@pytest.mark.parametrize("title", SAVINGS_KEPT)
def test_savings_in_the_news_are_not_deals(settings, state, title):
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources.audience_factor(_item(title)) >= 1.0


def test_a_product_price_drop_is_at_least_penalised():
    title = "Les prix des AirPods baissent jusqu'à -40 %"
    assert sources.audience_factor(_item(title)) == pytest.approx(sources.SHOPPING_PENALTY)


def test_a_subscription_discount_is_still_a_deal(settings, state):
    reason = _hub(settings, state)._blocked_reason(_item("30 % de réduction sur les abonnements Netflix"))
    assert reason and reason.startswith("bon plan")


# ---------------------------------------------------------------------------
# 9. Modes d'emploi : pas un homonyme de Claude, pas « comment s'en débarrasser », pas une fuite
# ---------------------------------------------------------------------------
HOWTO_NOT_LESSON = [
    "Claude Lelouch : voici comment il a tourné son dernier film",
    "Jean-Claude Van Damme : voici comment il garde la forme à 66 ans",
    "Comment faire une raclette parfaite selon Claude, chef étoilé",
    "How to get rid of Copilot in Windows 11",
    "How to access the Claude Code leak",
    "Google adds AI to Gmail: here's how to turn it off",
    "Here's how to disable Gemini on your Android phone",
    "How to uninstall Copilot from your PC",
    "Copilot : voici comment le désactiver",
    "Claude Code leak: here's how to access it",
    "Comment utiliser la fuite du code de Claude",
    "Kylian Mbappé : voici comment il a marqué 50 buts cette saison",
    "Claude François : comment il a écrit Comme d'habitude",
]
HOWTO_LESSON = [
    "How to get ChatGPT Wrapped 2026 and see your chats with AI bot",
    "How to use Claude Code to build a website",
    "Comment utiliser Claude pour écrire un CV",
    "Voici comment utiliser Claude Opus pour préparer un entretien",
    "Claude AI: here's how to use it",
    "How to use ChatGPT to remove the background of a photo",
    "How to use ChatGPT to spot scams",
    "Comment utiliser ChatGPT pour repérer une arnaque",
    "Comment ce retraité utilise l'IA pour écrire ses mémoires",
    "Grâce à Claude, voici comment elle a lancé sa boutique",
]


@pytest.mark.parametrize("title", HOWTO_NOT_LESSON)
def test_name_collisions_removals_and_leaks_are_not_how_tos(title):
    _not_lesson(title)


@pytest.mark.parametrize("title", HOWTO_LESSON)
def test_real_how_tos_on_an_ai_tool_are_lessons(title):
    _lesson(title)
