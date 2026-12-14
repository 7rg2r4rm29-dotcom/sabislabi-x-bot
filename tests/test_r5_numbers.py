"""Le contrôle des chiffres d'un post en français (writer.ungrounded_number(…, french_text=True)),
cinquième relecture : une durée inventée ne passe jamais grâce à l'heure de la source, une audience
avec le nom d'une plateforme n'est jamais une somme, un post qui commence par le nom du produit,
et un groupe de la source coupé après un mot à majuscule. Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import writer as wmod
from bot.models import NewsItem
from bot.utils import now_local


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


def item(title: str, summary: str = "", body: str = "") -> NewsItem:
    return NewsItem(id="1", title=title, summary=summary, url="https://e.fr/a", source="X", published=now_local(),
                    body=body)


def fr_check(post: str, *srcs, notes=None):
    return wmod.ungrounded_number(post, [item(*s) if isinstance(s, tuple) else item(s) for s in srcs], notes,
                                  french_text=True)


# ---------------------------------------------------------------------------
# 1 — une durée inventée ne passe jamais grâce à l'heure de la source
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src, shown", [
    ("Un live de 12 heures pour fêter ça.", "Le streamer a lancé son live à midi et a tenu 8 heures.", "12"),
    ("Une panne de 12 heures chez Orange.", "La panne a commencé à 12 h et a duré 3 heures.", "12"),
    ("Un stream de 20 heures sur Twitch.", "Le stream a démarré à 20 h. Il a duré 9 heures.", "20"),
    ("Une vidéo de 10 heures, générée par IA.", "La vidéo a été publiée à 10 h ; elle dure 3 heures.", "10"),
    ("Un vol de 14 heures sans pilote.", "Le drone a décollé à 14 h et a volé 6 heures.", "14"),
    ("Une coupure de 18 heures.", "La coupure a commencé à 18 h et a duré 5 heures.", "18"),
    ("Une session de 12 heures.", "Session lancée à midi, elle dure 4 heures.", "12"),
    ("Une journée de 14 heures.", "Le salon ouvre à 14 h.", "14"),
    ("Un trajet de 12 heures en voiture autonome.", "Départ à midi, le trajet a duré 9 heures.", "12"),
    ("Un marathon de code de 20 heures.", "Le marathon de code a commencé à 20 h et a duré 10 heures.", "20"),
    ("Un robot qui travaille 20 heures sans pause.", "Le robot démarre à 20 h et travaille 8 heures.", "20"),
    ("L'IA a regardé seule 15 heures de match.", "Le match commence à 15 h.", "15"),
    ("Un live de 12 heures.", "Lancement à midi.", "12"),
    ("Un live de 12 heures.", "Lancement à 12 h 00.", "12"),
    ("Un live de 20 heures.", "Live starts at 8 pm.", "20"),
    ("Un live de 20 heures.", "Live at 20:00.", "20"),
    ("Un live de 12 h pour fêter ça.", "Le live a commencé à 12 h.", "12"),
    ("Elle joue 19 heures sans s'arrêter.", "Elle commence à 19 h.", "19"),
    ("Le drone vole 14 heures.", "Le drone décolle à 14 h.", "14"),
    # l'heure de la source écrite sans « à » (le nom d'une émission, un jour) ne vaut pas une durée
    ("Il a joué 19 heures d'affilée.", "Apple présente l'iPhone mardi 19 h.", "19"),
    ("Il a codé 13 heures.", "Le journal de 13 h en a parlé.", "13"),
    ("Il a codé 20 heures.", "Le 20 h de TF1 en a parlé.", "20"),
])
def test_an_invented_duration_never_passes_on_the_source_clock(post, src, shown):
    assert fr_check(post, src) == shown


@pytest.mark.parametrize("post, src", [
    # les heures de la troisième relecture
    ("Le JT de 20 h en a parlé.", "Le JT commence à 20 h."),
    ("Le JT de 20 heures en a parlé.", "Le journal, diffusé à 20 heures, en a parlé."),
    ("Disponible à partir de 18 h.", "La vente ouvre à 18 h."),
    ("Disponible à partir de 18 h.", "Available from 6 pm."),
    ("Mardi 19 h, Apple présente l'iPhone.", "Apple présente l'iPhone mardi à 19 h."),
    ("Mardi 19 h, Apple présente l'iPhone.", "Apple présente l'iPhone mardi 19 h."),
    ("Ce soir, 21 h : la présentation.", "La présentation a lieu à 21 h."),
    ("Le direct de 21 h a réuni 3 000 personnes.", "Le direct, lancé à 21 h, a réuni 3 000 personnes."),
    ("Le lancement est prévu 15 h.", "Le lancement aura lieu à 15 h."),
    ("A 20 h, la conférence.", "The conference starts at 8 pm."),
    # les noms d'émission
    ("Le journal de 13 h l'a montré.", "Le journal de 13 h l'a montré."),
    ("L'édition de 6 h en a parlé.", "Diffusée à 6 h, l'édition en a parlé."),
    ("Le 20 h de TF1 en a parlé.", "Le JT de 20 h de TF1 en a parlé."),
    ("Le 13 heures de TF1 l'a montré.", "Le 13 heures de TF1 l'a montré."),
    ("2 millions de Français ont regardé le 20 h.", "2 millions de Français devant le journal de 20 h, diffusé à 20 h."),
    ("Il est passé au 20 h de TF1.", "Il était invité sur TF1 à 20 h."),
    ("Le JT de 20 heures de TF1 en a parlé.", "Le JT de TF1 à 20 heures en a parlé."),
    # de vraies durées, données par la source
    ("Un live de 12 heures pour fêter ça.", "Le streamer a tenu un live de 12 heures."),
    ("Une panne de 12 heures chez Orange.", "La panne a duré 12 heures."),
    ("Un robot qui travaille 20 heures sans pause.", "The robot works 20 hours without a break."),
    ("L'IA a regardé seule 15 heures de match.", "L'IA a regardé 15 heures de match."),
    ("Il a codé 21 heures.", "Il a codé pendant 21 heures."),
    ("Il a joué 19 heures d'affilée.", "Il a joué 19 heures mardi."),
])
def test_clock_times_and_real_durations_still_pass(post, src):
    assert fr_check(post, src) is None


# ---------------------------------------------------------------------------
# 2 — une audience avec le nom d'une plateforme ou « N fois » n'est jamais une somme
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src, shown", [
    ("Il a gagné 250 000 $ selon lui.",
     "A 14-year-old says he has 250,000 YouTube subscribers and sells a $20 guide.", "250 000 $"),
    ("Elle a gagné 1,2 million de dollars.", "She has 1.2 million TikTok followers and sells a $49 course.",
     "1,2 million de dollars"),
    ("Il a gagné 3 millions de dollars.", "His channel passed 3 million monthly YouTube views; his course costs $9.",
     "3 millions de dollars"),
    ("Il a gagné 2 millions de dollars.", "His AI app was downloaded 2 million times. Premium costs $4.99.",
     "2 millions de dollars"),
    ("Il a gagné 100 000 $.", "Sa vidéo a été vue 100 000 fois. Sa formation coûte 20 dollars.", "100 000 $"),
    ("Il a gagné 100 000 $.", "His video was viewed 100,000 times. His course costs $20.", "100 000 $"),
    ("Il a gagné 100 000 $.", "His newsletter has 100K readers and costs $5 a month.", "100 000 $"),
    ("Il a gagné 500 000 €.", "Sa chaîne réunit 500 000 auditeurs ; il vend un guide à 49 euros.", "500 000 €"),
    ("Il a gagné 500 000 €.", "Sa newsletter compte 500 000 inscrits ; elle coûte 5 euros.", "500 000 €"),
    ("Il a gagné 2 millions de dollars.", "The app has 2 million paying Instagram creators; it costs $5.",
     "2 millions de dollars"),
    ("Il a gagné 50 000 $.", "His podcast has 50,000 Spotify listeners. Ads pay $10 per thousand.", "50 000 $"),
    ("Il a gagné 1 million de dollars.", "The video was watched 1 million times; he sells a $15 guide.",
     "1 million de dollars"),
])
def test_an_audience_with_a_platform_name_never_backs_money(post, src, shown):
    assert fr_check(post, src) == shown


@pytest.mark.parametrize("post, src", [
    ("Il a gagné 250 000 $ selon lui.", "He has 250,000 YouTube subscribers and says he made $250,000."),
    ("Il a 250 000 abonnés sur YouTube.", "A 14-year-old says he has 250,000 YouTube subscribers."),
    ("Sa vidéo a été vue 100 000 fois.", "His video was viewed 100,000 times."),
    ("Il a gagné 2 millions de dollars.", "His app was downloaded 2 million times and earned $2 million."),
    ("L'abonnement coûte 9,99 €.", "Sa chaîne YouTube a 9 millions d'abonnés ; l'abonnement coûte 9,99 euros."),
])
def test_amounts_and_audiences_given_by_the_source_still_pass(post, src):
    assert fr_check(post, src) is None


# ---------------------------------------------------------------------------
# 3 — un post qui commence par le nom du produit (que la source écrit devant le même chiffre)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src", [
    ("Switch 2 256 Go : Nintendo double le stockage.", "La Switch 2 a 256 Go de stockage."),
    ("Pixel 10 128 Go : le prix chute.", "Le Pixel 10 en version 128 Go baisse."),
    ("Nintendo lance sa console. Switch 2 256 Go : 469 €.", "La Switch 2 a 256 Go et coûte 469 euros."),
    ("Galaxy S26 512 Go : moins cher.", "Le Galaxy S26 512 Go baisse."),
])
def test_a_post_opening_with_the_product_name_passes(post, src):
    assert fr_check(post, src) is None


@pytest.mark.parametrize("post, src, shown", [
    ("Switch 3 256 Go : Nintendo double le stockage.", "La Switch 2 a 256 Go de stockage.", "3 256"),
    ("Switch 2 512 Go : Nintendo double le stockage.", "La Switch 2 a 256 Go de stockage.", "2 512"),
    ("Désormais 2 500 Go offerts.", "Désormais 500 Go offerts aux abonnés.", "2 500"),
    ("Free 3 500 Go.", "Free offre 500 Go.", "3 500"),
    ("Total 3 500 Go.", "Total 500 Go.", "3 500"),
    ("Pixel 1 128 Go : le prix chute.", "Le Pixel 10 en version 128 Go baisse.", "1 128"),
    # la source écrit le mot en tête de phrase : ce n'est pas un nom de produit
    ("Mardi 2 500 Go offerts.", "Mardi 2 décembre, Free offre 500 Go.", "2 500"),
    ("Entre 2 500 Go et plus.", "Entre 2 et 500 Go.", "2 500"),
])
def test_a_sentence_initial_word_without_the_same_pair_is_still_one_number(post, src, shown):
    assert fr_check(post, src) == shown


# ---------------------------------------------------------------------------
# 4 — un groupe de la source n'est coupé qu'après des lettres collées ou un nom qu'elle écrit seul
# devant le même chiffre
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src, shown", [
    ("Sosh offre 500 Go.", "Le nouveau forfait Sosh 1 500 Go arrive.", "500"),
    ("Bouygues Telecom offre 500 Go.", "Le forfait Bouygues Telecom 1 500 Go coûte 20 euros.", "500"),
    ("Le forfait offre 200 Go.", "Le forfait Red 1 200 Go arrive.", "200"),
])
def test_a_source_group_after_a_capitalised_word_stays_whole(post, src, shown):
    assert fr_check(post, src) == shown


@pytest.mark.parametrize("post, src", [
    ("Sosh offre 1 500 Go.", "Le nouveau forfait Sosh 1 500 Go arrive."),
    ("Le forfait Sosh 1 500 Go arrive.", "Le nouveau forfait Sosh 1 500 Go arrive."),
    ("L'iPhone 17 256 Go est en vente.", "L'iPhone 17 256 Go est en vente."),
    ("L'iPhone 17 avec 256 Go.", "L'iPhone 17 arrive. L'iPhone 17 256 Go coûte 969 euros."),
    ("L'iPhone 17 256 Go coûte 969 €.", "L'iPhone 17 arrive. L'iPhone 17 256 Go coûte 969 euros."),
    ("La PS5 a 825 Go.", "La PS5 825 Go revient."),
    ("Le Galaxy S26 a 512 Go.", "Le Galaxy S26 512 Go baisse."),
    ("L'iPhone 17 256 Go est vendu 969 $.", "The iPhone 17 256GB costs $969."),
])
def test_real_model_numbers_in_the_source_still_pass(post, src):
    assert fr_check(post, src) is None
