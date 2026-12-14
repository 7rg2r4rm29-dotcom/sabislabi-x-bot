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


# ---------------------------------------------------------------------------
# 1. De l'argent gagné : par une personne, jamais par une marque ou une entreprise
# ---------------------------------------------------------------------------
COMPANY_EARNINGS = [
    "OpenAI gagne 500 millions de dollars par mois avec ChatGPT",
    "Ubisoft a gagné 200 millions d'euros grâce à Assassin's Creed",
    "Nintendo a gagné 1 million d'euros par jour avec la Switch 2",
    "Mistral a gagné 300 millions d'euros l'an dernier",
    "Tesla gagne 2 000 $ sur chaque voiture vendue",
    "Apple gagne 30 € sur chaque iPhone",
    "Le PSG a gagné 5 millions d'euros",
    "Selon elle, Apple gagne 30 € sur chaque iPhone",
    "Les joueurs ont gagné 10 000 € au tournoi",
]
PERSON_EARNINGS = [
    "Elle gagne 3 000 € par mois avec ses vidéos IA",
    "Il a gagné 120 000 € en vendant des coloriages générés par l'IA",
    "Ils gagnent 5 000 euros par mois avec des livres écrits par l'IA",
    "Un étudiant gagne 40 000 $ grâce à des applis faites avec Claude",
    "Ce créateur gagne 10 000 € par mois avec l'IA",
    "Cette créatrice a gagné 80 000 € avec ses vidéos IA",
    "Cette mère de famille gagne 2 000 € par mois avec ChatGPT",
    "Julie, 34 ans, gagne 4 000 € par mois grâce à Midjourney",
    "Ce Français a gagné 50 000 € avec une appli faite par l'IA",
    "Cette Américaine gagne 8 000 $ par mois avec Claude",
    "Une infirmière gagne 1 500 € de plus par mois grâce à l'IA",
    "Un retraité a gagné 20 000 € avec des livres pour enfants écrits par l'IA",
    "Une graphiste gagne 12 000 $ par mois avec une appli codée par Claude",
    f"Une adolescente gagne 3{NNBSP}000{NBSP}€ par mois avec ChatGPT",
]


@pytest.mark.parametrize("title", COMPANY_EARNINGS)
def test_company_earnings_are_not_lesson_stories(title):
    assert not sources.is_pillar(_item(title))
    assert _fr(title) == pytest.approx(sources.audience_factor(_item(title), french=False))


@pytest.mark.parametrize("title", PERSON_EARNINGS)
def test_a_person_s_earnings_are_lesson_stories(title):
    assert sources.is_pillar(_item(title))
    assert _fr(title) == pytest.approx(sources.WOW_BOOST)


def test_a_developer_s_earnings_are_a_lesson_story_even_without_the_boost():
    title = "Un développeur gagne 12 000 $ par mois avec une appli codée par Claude"
    assert sources.is_pillar(_item(title))
    assert _fr(title) == pytest.approx(1.0)          # « développeur » est aussi un mot d'initiés


# ---------------------------------------------------------------------------
# 2. Un âge : une seule personne, et de l'argent, une audience ou une création avec l'IA
# ---------------------------------------------------------------------------
AGE_GROUPS = [
    "Réseaux sociaux : les ados de 15 ans devront avoir l'accord des parents",
    "À 15 ans, ce sera la majorité numérique",
    "Les jeunes de 18 ans pourront conduire seuls dès 2027",
    "Les enfants de 3 ans ne doivent pas voir d'écran",
    "Les femmes de 50 ans oubliées par les IA de recrutement",
    "Un homme de 40 ans condamné pour un deepfake",
    "À 18 ans, ce sera interdit",
    "Le procès a duré, à 60 ans, il se reconvertit",
    "Une lycéenne âgée de 16 ans invente un capteur",
    "Un garçon de 12 ans sauvé par ChatGPT",
    "AVC détecté par ChatGPT : un homme de 60 ans pris en charge après une alerte de l'IA",
    "À 17 ans, il passe son bac",
]
AGE_LESSONS = [
    "Un ado de 14 ans a gagné 250 000 $ avec Claude",
    "Une adolescente de 16 ans a créé une appli avec ChatGPT",
    "Un lycéen de 17 ans compte 2 millions d'abonnés",
    f"À 17{NBSP}ans, il gagne 3{NNBSP}000{NBSP}€ par mois avec des vidéos IA",
    "Une étudiante âgée de 20 ans a fait fortune grâce à Midjourney",
    "À 15 ans, elle a codé un jeu vidéo avec Claude",
    "Un ado de 14 ans a fait fortune avec une appli codée par ChatGPT",
    "À 17 ans, elle crée une appli qui cartonne",
]


@pytest.mark.parametrize("title", AGE_GROUPS)
def test_age_groups_and_bare_ages_are_not_lesson_stories(title):
    assert not sources.is_pillar(_item(title))
    assert _fr(title) == pytest.approx(sources.audience_factor(_item(title), french=False))


@pytest.mark.parametrize("title", AGE_LESSONS)
def test_one_young_person_who_earns_or_creates_is_a_lesson_story(title):
    assert sources.is_pillar(_item(title))
    assert _fr(title) == pytest.approx(sources.WOW_BOOST)


# ---------------------------------------------------------------------------
# 3. Une audience : le compte d'un créateur, jamais une plateforme, une entreprise ou une institution
# ---------------------------------------------------------------------------
PLATFORM_AUDIENCES = [
    "TikTok compte 1,5 milliard d'abonnés",
    "YouTube Premium dépasse 125 millions d'abonnés",
    "Instagram perd des abonnés en Europe",
    "Netflix a gagné 9 millions d'abonnés sur YouTube",
    "Le compte X de la Maison-Blanche perd 1 million d'abonnés",
    "Les influenceurs perdent des abonnés",
    "Twitch : les streamers perdent leurs abonnés",
    "La chaîne YouTube de Netflix dépasse 30 millions d'abonnés",
    "Spotify gagne des abonnés grâce à l'IA, YouTube Music aussi",
    "Netflix revendique 300 millions d'abonnés",
    "Elon Musk perd 2 millions d'abonnés sur X",
    "YouTube Premium passes 125 million subscribers",
    "TikTok now has 1.5 billion followers",
    "Instagram accounts lose followers in Europe",
    "Artists lose subscribers on Spotify",
    "MrBeast's channel hits 400 million subscribers",
    "Twitch streamer loses 1 million followers after AI scandal",
]
CREATOR_AUDIENCES = [
    "Son compte Instagram 100% IA a 2,5M d'abonnés",
    "Sa chaîne YouTube faite avec l'IA dépasse 2 millions d'abonnés",
    "Ce compte TikTok 100 % généré par IA a 3 M d'abonnés",
    "Ce compte 100 % IA a 3 millions d'abonnés",
    "Ce créateur a 3 millions d'abonnés sur TikTok",
    "Ce créateur compte 2 millions d'abonnés sur TikTok",
    "Cette influenceuse a gagné 500 000 abonnés grâce à l'IA",
    "Elle a 1 million d'abonnés grâce à ses vidéos faites avec l'IA",
    "Il a 2 millions d'abonnés sur sa chaîne",
    "This AI influencer has 3 million followers on Instagram",
    "This AI band has 1 million followers",
    "Her AI-made YouTube channel passed 2 million subscribers",
    "A creator gained 1 million followers with AI videos",
]


@pytest.mark.parametrize("title", PLATFORM_AUDIENCES)
def test_platform_audiences_are_not_lesson_stories(title):
    assert not sources.is_pillar(_item(title))
    assert _fr(title) == pytest.approx(sources.audience_factor(_item(title), french=False))


@pytest.mark.parametrize("title", CREATOR_AUDIENCES)
def test_a_creator_s_audience_is_a_lesson_story(title):
    assert sources.is_pillar(_item(title))
    assert _fr(title) == pytest.approx(sources.WOW_BOOST)


# ---------------------------------------------------------------------------
# 4. « Test … » : seulement le test d'un produit (un nom de modèle avant les deux-points) ou un avis
# ---------------------------------------------------------------------------
TEST_NEWS = [
    "Test du robotaxi de Tesla en 2026 : ce qui change",
    "Test du vaccin contre le Covid-19 : des résultats encourageants",
    "Test de Turing réussi par GPT-5 : une première",
    "Test réussi pour Starship en 2026 : la fusée revient se poser",
    "Test des robotaxis Waymo à Paris dès 2027",
    "Test de conduite autonome sur l'A7 : 300 km sans les mains",
    "Test de l'IA de Google sur 1 000 médecins : elle fait mieux",
    "Test de Turing 2 : une IA bluffe 70 % des gens",
    "Test flight: SpaceX's Starship reaches orbit",
    "Test : the new Pixel 10",
]
TEST_REVIEWS = [
    "Test du Pixel 10 Pro : le meilleur Android ?",
    "Test Samsung Galaxy S26 Ultra : notre avis complet",
    "Test de l'iPhone 17 : une petite révolution",
    "Test de l’iPhone 17 Air",
    "Test du MacBook Air M5 : toujours plus fin",
    f"Test du MacBook Air M5{NBSP}: toujours plus fin",
    "Test de la Nintendo Switch 2 : une vraie réussite",
    "Test Xiaomi Mijia Vacuum Cleaner 4 Max : un aspirateur-balai en manque de souffle",
    "Test TCL 27P2A Pro-A : un moniteur Mini-Led 1440p 320 Hz réactif et ultra lumineux",
    "TEST : Pixel 10",
    "Test : le Galaxy Z Fold 8 est-il le meilleur pliable ?",
    "Test des Meta Ray-Ban : faut-il craquer ?",
]


@pytest.mark.parametrize("title", TEST_NEWS)
def test_test_titles_that_are_news_are_kept(settings, state, title):
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources.audience_factor(_item(title)) >= 1.0


@pytest.mark.parametrize("title", TEST_REVIEWS)
def test_product_reviews_are_dropped(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
    assert sources.audience_factor(_item(title)) < 1.0


# ---------------------------------------------------------------------------
# 5. « N % de réduction sur » et « jusqu'à -N % » : une remise, pas une économie dans l'actu
# ---------------------------------------------------------------------------
DISCOUNTS = [
    "30 % de réduction sur les AirPods Pro 3",
    "Jusqu'à 50 % de réduction sur les TV Samsung",
    "20 % de réduction sur les smartphones Xiaomi",
    "Les AirPods Pro 3 avec 30 % de réduction chez Amazon",
    "Profitez de 40 % de réduction sur le Galaxy S26",
    "Les TV Samsung jusqu'à -50 %",
    "Les TV Samsung jusqu'à -50 % !",
    "Les TV Samsung jusqu'à -50 %.",
    "Les TV Samsung (jusqu'à -50 %)",
    "Réductions : les TV Samsung jusqu'à -50 %",
]
SAVINGS_NEWS = [
    "L'IA permet 30 % de réduction sur la facture d'électricité des écoles",
    "30 % de réduction sur les émissions grâce à l'IA",
    "40 % de réduction sur les coûts de l'énergie dans les usines",
    "La consommation baisse jusqu'à -50 %",
    "La consommation d'eau des usines baisse jusqu'à -50 %",
    "L'IA réduit la facture jusqu'à -30 %.",
    "Une réduction de 30 % des émissions grâce à l'IA",
]


@pytest.mark.parametrize("title", DISCOUNTS)
def test_discounts_are_dropped(settings, state, title):
    reason = _hub(settings, state)._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
    assert sources.audience_factor(_item(title)) < 1.0


@pytest.mark.parametrize("title", SAVINGS_NEWS)
def test_savings_in_the_news_are_kept(settings, state, title):
    assert _hub(settings, state)._blocked_reason(_item(title)) is None
    assert sources.audience_factor(_item(title)) >= 1.0


# ---------------------------------------------------------------------------
# 6. Un prix barré : « 699 € au lieu de 899 € », avec ou sans « à », avec ou sans parenthèse
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("title", [
    "Le Galaxy S26 : 699 € au lieu de 899 €",
    "Le Galaxy S26 est à 699 € (au lieu de 899 €)",
    "Le Galaxy S26 à 699 € au lieu de 899 €",
    f"Le Galaxy S26 Ultra : 1{NNBSP}099{NBSP}€ au lieu de 1{NNBSP}399{NBSP}€",
    "Le Galaxy S26 : 699€ (au lieu de 899€)",
])
def test_was_price_without_a_is_penalised(title):
    plain = sources.audience_factor(_item("Le Galaxy S26 arrive en France"))
    assert sources.audience_factor(_item(title)) == pytest.approx(plain * sources.SHOPPING_PENALTY)


@pytest.mark.parametrize("title", [
    "ChatGPT Plus coûtera 25 € au lieu de 20 €",
    "ChatGPT Plus passera à 25 € (au lieu de 20 €) en janvier",
    "Le forfait Free : 30 € au lieu de 25 € dès mars",
    "Le Galaxy S26 699 € au lieu de 599 €",
])
def test_a_price_rise_is_not_a_deal(title):
    assert sources.audience_factor(_item(title)) >= 1.0


# ---------------------------------------------------------------------------
# 8. Les vrais titres de la collecte : aucun n'est une histoire « formation » sans en être une
# ---------------------------------------------------------------------------
NOT_LESSONS = [
    # titres réels lus dans les flux du serveur (décembre 2026)
    ("Please Don't Vibe-Code Your Camera Firmware, Fujifilm Warns", ""),
    ("Nintendo game cartridges just joined the vibe-coding party thanks to Epilogue", ""),
    ("SNCF : une panne bloque les réservations de TER, voici comment acheter votre billet", ""),
    ("Votre TV Samsung n'a pas le Dolby Vision ? Voici comment en profiter quand même", ""),
    ("Salaire : votre bulletin de paie va beaucoup changer dès le 1er janvier 2027, voici comment", ""),
    ("Sur LinkedIn, 42 % des publications seraient générées par l’IA", ""),
    ("Google améliore son outil gratuit pour distinguer les vraies photos des images générées par IA", ""),
    ("Cadeaux de Noël : cinq idées qui font vraiment plaisir chez Cdiscount",
     "Comment faire plaisir sans exploser son budget ?"),
    ("Inventor rides DIY electric hoverboard over city", "A 26-year-old inventor built it in his garage."),
    ("Microsoft sued by families over data center noise", "Their 5-year-old daughter cannot sleep."),
    ("Google's detector now reads content credentials", "It flags images made or edited with AI."),
    # inventés, de la même famille
    ("A 50-year-old puzzle solved with AI", ""),
    ("Scammers are using AI to clone voices", ""),
    ("Nvidia makes $30 billion in a quarter", ""),
    ("How they use AI at Google: a look inside", ""),
    ("Cette vidéo est devenue virale", ""),
    ("Des images générées par l'IA font le tour du web", ""),
    ("Comment faire des économies sur son forfait", ""),
    ("Le tutoriel pour changer la batterie de son vélo", ""),
    ("Side projects that became companies", ""),
]
LESSONS = [
    ("How to get ChatGPT Wrapped 2026 and see your chats with AI bot", ""),      # titre réel
    ("Voici comment utiliser ChatGPT pour faire vos courses", ""),
    ("Comment activer Gemini sur votre téléphone", ""),
    ("Le tutoriel pour créer une affiche avec Midjourney", ""),
    ("A 15-year-old has 2 million followers for his AI cartoons", ""),
    ("This 16-year-old's app built with ChatGPT makes $5,000 a month", ""),
    ("She vibe coded an app in a weekend", ""),
    ("How she built a $1M shop with ChatGPT", ""),
    ("I'm using ChatGPT to plan my meals", ""),
    ("Une chanteuse créée par l'IA signe un contrat à 3 millions de dollars", ""),
    ("Cette chanson créée avec l'IA est numéro 1 des ventes", ""),
    ("Son clip généré par l'IA fait le buzz : 10 millions de vues", ""),
    ("Comment ce retraité utilise l'IA pour écrire ses mémoires", ""),
]


@pytest.mark.parametrize("title,summary", NOT_LESSONS)
def test_ordinary_titles_are_not_lesson_stories(title, summary):
    assert not sources.is_pillar(_item(title, summary))
    assert _fr(title, summary) == pytest.approx(sources.audience_factor(_item(title, summary), french=False))


@pytest.mark.parametrize("title,summary", LESSONS)
def test_lesson_stories_from_people_and_how_tos(title, summary):
    assert sources.is_pillar(_item(title, summary))


def test_long_runs_of_numbers_stay_fast():
    import time
    for text in (("1 " * 3000) + "€", "699 € " * 1000 + "au lieu de", ("12 ans " * 800)):
        start = time.perf_counter()
        sources.PILLAR_RE.search(text)
        sources._SHOPPING_RE.search(text)
        sources._WAS_PRICE_RE.search(text)
        assert time.perf_counter() - start < 0.5


@pytest.mark.parametrize("title", ["Tesla says they made $2 billion from robotaxis",
                                   "Analysts say they earned $5 million last year"])
def test_they_is_not_a_person_for_earnings(title):
    assert not sources.is_pillar(_item(title))
