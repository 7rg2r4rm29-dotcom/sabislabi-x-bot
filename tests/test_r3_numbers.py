"""Le contrôle des chiffres d'un post en français (writer.ungrounded_number(…, french_text=True)),
troisième relecture : les heures écrites à la française, les tailles collées à un faux numéro de
modèle, une audience de la source prise pour une somme d'argent, et le chiffre rendu en entier.
Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import french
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
# 1 — une heure écrite à la française, sans « à » devant, quand la source la donne
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src", [
    ("Le JT de 20 h en a parlé.", "Le JT commence à 20 h."),
    ("Le JT de 20 heures en a parlé.", "Le journal, diffusé à 20 heures, en a parlé."),
    ("Disponible à partir de 18 h.", "La vente ouvre à 18 h."),
    ("Disponible à partir de 18 h.", "Disponible dès 18 h."),
    ("Disponible à partir de 18 h.", "Available from 6 pm."),
    ("Mardi 19 h, Apple présente l'iPhone.", "Apple présente l'iPhone mardi à 19 h."),
    ("Ce soir, 21 h : la présentation.", "La présentation a lieu à 21 h."),
    ("Le direct de 21 h a réuni 3 000 personnes.", "Le direct, lancé à 21 h, a réuni 3 000 personnes."),
    ("Le lancement est prévu 15 h.", "Lancement prévu à 15 h."),
    ("A 20 h, la conférence.", "The conference starts at 8 pm."),
    ("Rendez-vous ce soir 21 h.", "Rendez-vous à 21 heures."),
    ("La vente ouvre demain, 10 h.", "La vente ouvre demain à 10 h."),
    ("Le direct de 21 h.", "The 9 pm live stream"),
    ("Le JT de 20 h en a parlé.", "Le JT de 20 h en a parlé."),
])
def test_a_clock_time_given_by_the_source_passes(post, src):
    assert fr_check(post, src) is None


@pytest.mark.parametrize("post, src, shown", [
    ("Une batterie de 12 heures.", "Lancement à midi, la batterie tient 8 heures", "12"),
    ("Il a codé 20 heures d'affilée.", "La conférence a commencé à 20 h, il a codé 10 heures", "20"),
    ("Il a codé 20 heures.", "Il a commencé à 20 h.", "20"),
    ("La batterie tient 18 heures.", "La vente ouvre à 18 h.", "18"),
    ("Une autonomie de près de 20 heures.", "La présentation a eu lieu à 20 h.", "20"),
    ("Il a joué pendant 21 heures.", "Le direct a commencé à 21 h.", "21"),
    ("Elle a passé 14 heures par jour dessus.", "Elle commence à 14 h.", "14"),
    ("Il faut 15 heures de route.", "Départ à 15 h.", "15"),
    ("En 12 heures, tout était fini.", "Lancement à midi.", "12"),
    ("Il a tout codé en 20 heures.", "Il a commencé à 20 h.", "20"),
    ("Avec l'autonomie de 20 heures, ça change tout.", "La présentation a eu lieu à 20 h.", "20"),
    ("Il lui a fallu 20 heures.", "Il a commencé à 20 h.", "20"),
    ("20 heures après la sortie, tout était vendu.", "La sortie a eu lieu à 20 h.", "20"),
    ("Jusqu'à 20 heures d'autonomie.", "La présentation a eu lieu à 20 h.", "20"),
    ("Il a codé 21 heures.", "Le direct de 21 h a commencé.", "21"),        # « le direct de 21 h » : une heure
])
def test_a_duration_still_needs_a_duration_in_the_source(post, src, shown):
    assert fr_check(post, src) == shown


def test_a_clock_time_absent_from_the_source_is_still_refused():
    assert fr_check("Le JT de 20 h en a parlé.", "Le JT commence à 19 h.") == "20"
    assert fr_check("Mardi 19 h, Apple présente l'iPhone.", "Apple présente l'iPhone mardi à 20 h.") == "19"
    assert fr_check("A 21 h, la conférence.", "The conference starts at 8 pm.") == "21"
    assert fr_check("Disponible à partir de 18 h.", "Available from 7 pm.") == "18"


def test_a_duration_backed_by_a_duration_still_passes():
    assert fr_check("Il a codé 20 heures d'affilée.", "Il a commencé à 20 h et codé 20 heures d'affilée.") is None
    assert fr_check("Une batterie de 12 heures.", "La batterie tient 12 heures selon la marque.") is None
    assert fr_check("20 heures d'autonomie.", "The battery lasts 20 hours.") is None


# ---------------------------------------------------------------------------
# 2 — une taille inventée ne passe jamais grâce à un faux numéro de modèle
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src, shown", [
    ("Désormais 2 500 Go offerts.", "Désormais 500 Go offerts aux abonnés.", "2 500"),
    ("En 2026 1 500 To ont fuité.", "En 2026, 500 To de données ont fuité.", "1 500"),
    ("Netflix 4 500 Go par mois.", "Netflix consomme 500 Go par mois.", "4 500"),
    ("Bientôt 1 200 To dans le cloud.", "Bientôt 200 To dans le cloud.", "1 200"),
    ("Free 3 500 Go.", "Free offre 500 Go.", "3 500"),
    ("Chez Orange 3 200 Go.", "Chez Orange, 200 Go.", "3 200"),
    ("Total 3 500 Go.", "Total 500 Go.", "3 500"),
    ("Copilot 25 600 Go.", "Copilot a 600 Go ; il a 25 ans.", "25 600"),
    ("Le modèle GPT 4 500 Go de données.", "GPT-4 a été entraîné sur 500 Go de données.", "4 500"),
    ("La Freebox 8 000 Go de stockage.", "La Freebox a 8 To.", "8 000"),
    ("OpenAI 12 500 To de données.", "OpenAI a utilisé 500 To de données.", "12 500"),
    ("Avec Gemini 2 000 Go de stockage.", "Avec Gemini, 2 To de stockage.", "2 000"),
    ("Le serveur X 3 500 Go.", "Le serveur X a 500 Go.", "3 500"),
    ("La PS6 825 Go.", "La PS5 a 825 Go.", "6 825"),
])
def test_an_invented_size_never_passes_on_a_fake_model_number(post, src, shown):
    assert fr_check(post, src) == shown


@pytest.mark.parametrize("post, src", [
    ("L'iPhone 17 256 Go est vendu 969 $.", "The iPhone 17 256GB costs $969."),
    ("L'iPhone 17 256 Go.", "Apple lance l'iPhone 17 avec 256 Go de stockage."),
    ("L'iPhone 17 256 Go est en vente.", "L'iPhone 17 256 Go est en vente."),
    ("La PS5 825 Go coûte 549 €.", "La PS5 a 825 Go et coûte 549 euros."),
    ("Le Galaxy S26 512 Go coûte 1 259 €.", "Le Galaxy S26 avec 512 Go est à 1 259 euros."),
    ("Le Galaxy S26 512 Go coûte 1 259 €.", "Le Galaxy S26 512 Go coûte 1 259 euros."),
    ("La Switch 2 256 Go.", "La Switch 2 arrive avec 256 Go."),
    ("Le Pixel 10 128 Go coûte 899 €.", "Le Pixel 10 128 Go coûte 899 euros."),
    ("Pixel 10 128 Go : 899 €.", "Le Pixel 10 128 Go coûte 899 euros."),
    ("Le Pixel 10 128 Go coûte 899 €.", "Pixel 10 128 Go : le test, 899 euros."),
    ("Il y a 2 500 Go offerts.", "Désormais 2 500 Go offerts."),
    ("Netflix consomme 4 500 Go.", "Netflix 4 500 Go par mois."),
    ("Désormais 2 500 Go offerts.", "Désormais 2 500 Go offerts aux abonnés."),
])
def test_a_real_model_number_and_its_size_still_pass(post, src):
    assert fr_check(post, src) is None


def test_the_source_side_no_longer_splits_an_ordinary_word():
    assert french.numbers_to_english("Désormais 2 500 Go") == "Désormais 2500 Go"
    assert french.numbers_to_english("En 2026 1 500 To") == "En 2026 1500 To"
    assert french.numbers_to_english("Netflix 4 500 Go") == "Netflix 4500 Go"
    assert french.numbers_to_english("La Freebox 8 000 Go") == "La Freebox 8000 Go"
    assert french.numbers_to_english("l'iPhone 17 256 Go") == "l'iPhone 17 256 Go"
    assert french.numbers_to_english("la PS5 825 Go") == "la PS5 825 Go"


# ---------------------------------------------------------------------------
# 3 — une audience de la source n'est jamais une somme d'argent
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src, shown", [
    ("Il a 14 ans et a gagné 250 000 $ selon lui.",
     "A 14-year-old says he has 250,000 subscribers and sells a $20 guide.", "250 000 $"),
    ("Il a gagné 3 millions de dollars.", "His videos got 3 million views; he sells a $9 course.",
     "3 millions de dollars"),
    ("Elle a gagné 120 000 € grâce à sa formation.", "Elle a 120 000 abonnés et vend sa formation 49 euros.",
     "120 000 €"),
    ("Elle a gagné 120 000 euros.", "Elle a 120 000 nouveaux abonnés et vend sa formation 49 euros.",
     "120 000 euros"),
    ("Il a touché 2 millions de dollars.", "The app has 2 million monthly active users and costs $5.",
     "2 millions de dollars"),
    ("Il a gagné 50 000 €.", "Sa vidéo a fait 50 000 vues. Il vend un guide à 15 euros.", "50 000 €"),
])
def test_an_audience_count_never_backs_an_amount_of_money(post, src, shown):
    assert fr_check(post, src) == shown


@pytest.mark.parametrize("post, src", [
    ("L'abonnement passe de 10,99 € à 12,99 €.", "L'abonnement passe de 10,99 à 12,99 euros par mois."),
    ("Entre 300 et 500 €.", "Le prix sera entre 300 et 500 euros."),
    ("Netflix passe à 17,99 $ et le Premium à 24,99 $.",
     "Netflix raises Standard to $17.99 and Premium to 24.99 a month."),
    ("2 milliards de dollars cette année, contre 1,5 milliard de dollars l'an dernier.",
     "It raised $2 billion this year, up from 1.5 billion last year."),
    ("Il a 250 000 abonnés et a gagné 250 000 $ selon lui.",
     "He has 250,000 subscribers and says he made $250,000."),
    ("Il a gagné 250 000 $ selon lui.", "He has 250,000 subscribers; he made 250,000 last year, he says, in dollars."),
    ("Elle a 120 000 abonnés.", "Elle a 120 000 abonnés et vend sa formation 49 euros."),
])
def test_amounts_given_by_the_source_still_pass(post, src):
    assert fr_check(post, src) is None


# ---------------------------------------------------------------------------
# 5 — un morceau refusé est cité avec tout son groupe
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src, shown", [
    ("L'iPhone 17 512 Go coûte 969 $.", "The iPhone 17 with 256GB of storage costs $969.", "17 512"),
    ("L'iPhone 17 512 Go coûte 969 $.", "The iPhone 17 with 256GB of storage costs $969.", "17 512"),
    ("L'iPhone 17 512 Go.", "L'iPhone 17 a 256 Go.", "17 512"),
    ("La PS6 825 Go.", "La PS5 a 825 Go.", "6 825"),
    ("La Freebox 8 000 Go de stockage.", "La Freebox a 8 To.", "8 000"),
    ("OpenAI 12 500 To de données.", "OpenAI a utilisé 500 To de données.", "12 500"),
])
def test_a_refused_piece_is_shown_with_its_whole_group(post, src, shown):
    assert fr_check(post, src) == shown
