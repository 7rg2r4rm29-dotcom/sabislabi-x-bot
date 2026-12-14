"""Le contrôle des chiffres d'un post en français (writer.ungrounded_number(…, french_text=True)),
après la relecture du sceptique : un montant inventé ne passe plus grâce au dernier bloc de trois
chiffres, la devise d'une fourchette de prix, un numéro de modèle dans une source française, un
titre français avec un mot anglais, et les durées qui ne sont pas des heures. Aucun appel réseau."""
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
# 1 — un montant inventé ne passe jamais grâce à son dernier bloc de trois chiffres
# ---------------------------------------------------------------------------
FEES_FR = "Elle paie 500 euros de frais par mois et gagne 2 000 euros grâce à son appli, selon elle."
FEES_EN = "She pays $500 in fees and makes $2,000 a month from her AI app, she said."


@pytest.mark.parametrize("post, shown", [
    ("Elle gagne 3 500 € par mois.", "3 500 €"), ("Elle gagne 9 500 euros par mois.", "9 500 euros"),
    ("Elle gagne 2 500 € par mois.", "2 500 €"),
])
def test_an_invented_amount_never_passes_on_its_last_block(post, shown):
    assert fr_check(post, FEES_FR) == shown


def test_the_right_amounts_still_pass():
    assert fr_check("Elle gagne 2 000 € par mois.", FEES_FR) is None
    assert fr_check("Elle paie 500 € de frais.", FEES_FR) is None
    assert fr_check("Elle gagne 2 000 $ par mois.", FEES_EN) is None


def test_an_invented_amount_with_an_english_source():
    assert fr_check("Elle gagne 7 500 $ par mois.", FEES_EN) == "7 500 $"


def test_a_two_digit_first_block_is_not_a_model_number():
    assert fr_check("Il gagne 25 500 € par an.", "À 25 ans, il gagne 500 euros par mois avec son appli, selon lui.") \
        == "25 500 €"
    assert fr_check("Il a 17 500 abonnés.", "À 17 ans, il a 500 abonnés sur sa chaîne, selon lui.") == "17 500"
    assert fr_check("Elle a publié 5 500 vidéos.",
                    "Elle a publié 500 vidéos et compte 12 000 abonnés sur sa chaîne, selon le média.") == "5 500"


def test_a_price_after_a_model_number_is_one_number():
    # « 2 449 $ » est 2 449 dollars en français, même après « Switch »
    assert fr_check("La Switch 2 449 $, c'est cher ?", "The Switch 2 costs $449.") == "2 449 $"
    assert fr_check("La PlayStation 5 499 $.", "The PlayStation 5 now costs $499.") == "5 499 $"
    assert fr_check("La Switch 2 coûte 449 $.", "The Switch 2 costs $449.") is None


def test_a_model_number_followed_by_a_size_is_still_two_numbers():
    src = "The iPhone 17 with 256GB of storage costs $969."
    assert fr_check("L'iPhone 17 256 Go coûte 969 $.", src) is None
    assert fr_check("L'iPhone 17 512 Go coûte 969 $.", src) == "17 512"
    assert fr_check("L'iPhone 18 256 Go coûte 969 $.", src) == "18 256"


def test_numbers_to_english_keeps_a_model_number_apart_from_its_size():
    assert french.numbers_to_english("l'iPhone 17 256 Go") == "l'iPhone 17 256 Go"
    assert french.numbers_to_english("la PS5 825 Go") == "la PS5 825 Go"
    assert french.numbers_to_english("Galaxy S26 512 Go") == "Galaxy S26 512 Go"
    assert french.numbers_to_english("l'iPhone 17 256 Go") == "l'iPhone 17 256 Go"
    assert french.numbers_to_english("Elle gagne 3 500 €") == "Elle gagne €3500"
    assert french.numbers_to_english("Il a 17 500 abonnés") == "Il a 17500 abonnés"
    assert french.numbers_to_english("Les 12 500 Go du serveur") == "Les 12500 Go du serveur"
    assert french.join_thousands("l'iPhone 17 256 Go") == "l'iPhone 17256 Go"     # compte des chiffres inchangé


# ---------------------------------------------------------------------------
# 2 — la devise : une fourchette ou une liste donne sa devise à chacun de ses montants
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("post, src", [
    ("Netflix passe de 10,99 € à 12,99 €.",
     "Netflix : l'abonnement passe de 10,99 à 12,99 euros par mois pour les abonnés."),
    ("Comptez entre 300 € et 500 €.", "Le casque coûtera entre 300 et 500 euros selon les versions."),
    ("1,5 milliard de dollars l'an dernier.",
     "The startup raised $2 billion this year, up from 1.5 billion last year, the company said."),
    ("Le forfait Premium passe à 24,99 $.",
     "Netflix raises its Standard plan to $17.99 and Premium to 24.99 a month, the company said."),
])
def test_a_price_given_once_for_several_amounts_is_accepted(post, src):
    assert fr_check(post, src) is None


def test_a_range_gives_its_currency_to_each_amount():
    src = "The phone costs $999 in the US and between 900 and 1,000 euros in France, the company said."
    assert fr_check("Il coûte 900 € en France.", src) is None
    assert fr_check("Il coûte 900 $.", src) == "900 $ : devise différente des sources"
    src = "Plans cost $10 to 20 a month, or 15 euros in France, the company said."
    assert fr_check("Le forfait coûte 20 $.", src) is None
    assert fr_check("Le forfait coûte 20 €.", src) == "20 € : devise différente des sources"


def test_a_different_currency_is_still_refused():
    assert fr_check("Comptez 300 $.", "Le casque coûtera entre 300 et 500 euros selon les versions.") \
        == "300 $ : devise différente des sources"
    assert fr_check("Il a gagné 250 000 €.", "Teen made $250,000 with an AI app") \
        == "250 000 € : devise différente des sources"


# ---------------------------------------------------------------------------
# 3 — un numéro de modèle dans une source française ; titre, résumé et texte jamais collés
# ---------------------------------------------------------------------------
def test_a_model_number_in_a_french_source():
    src = "Apple lance l'iPhone 17 256 Go, vendu 1 329 euros en France dans les boutiques."
    assert fr_check("L'iPhone 17 est vendu 1 329 euros.", src) is None
    assert fr_check("L'iPhone 17 256 Go est vendu 1 329 €.", src) is None
    assert fr_check("Il a 256 Go.", src) is None
    assert fr_check("Il coûte 329 euros.", src) == "329 euros"
    assert fr_check("La PS5 a 825 Go.", "Sony : la PS5 825 Go est vendue 499 euros en France, selon la marque.") \
        is None


def test_title_summary_and_body_are_never_fused():
    assert fr_check("L'iPhone 17 coûte 1 329 €.",
                    ("Apple dévoile l'iPhone 17", "256 Go de stockage pour 1 329 euros, selon la marque.")) is None
    assert fr_check("Un ado de 17 ans a codé 300 heures.",
                    ("Un ado de 17", "300 heures de code pour son appli, d'après lui.")) is None
    assert fr_check("Il a 25 ans.", ("Un ado code son appli", "Il a 25",
                                     "300 heures de code pour son appli, d'après lui.")) is None


# ---------------------------------------------------------------------------
# 4 — un titre français avec un mot anglais
# ---------------------------------------------------------------------------
def test_a_french_title_with_an_english_word():
    assert fr_check("500 joueurs bannis.", "Call of Duty : 3 500 joueurs bannis") == "500"
    assert fr_check("3 500 joueurs bannis.", "Call of Duty : 3 500 joueurs bannis") is None
    witcher = "The Witcher 4 : CD Projekt annonce 3 500 développeurs"
    assert fr_check("Elle compte 500 développeurs.", witcher) == "500"
    assert fr_check("Elle compte 3 500 développeurs.", witcher) is None


def test_english_sources_still_read_the_english_way():
    src = "The iPhone 17 256GB costs $969 in the US, the company said."
    assert fr_check("L'iPhone 17 coûte 969 $.", src) is None
    assert fr_check("Il a 256 Go.", src) is None
    assert fr_check("3 500 développeurs.", "CD Projekt now has 3,500 developers") is None
    assert fr_check("500 développeurs.", "CD Projekt now has 3,500 developers") == "500"


# ---------------------------------------------------------------------------
# 5 — une durée n'est pas une heure
# ---------------------------------------------------------------------------
def test_a_duration_is_not_a_clock_time():
    assert fr_check("Une batterie de 12 heures.", "Lancement à midi, la batterie tient 8 heures selon la marque.") \
        == "12"
    assert fr_check("Il a codé 20 heures d'affilée.",
                    "La conférence a commencé à 20 h, il a codé 10 heures selon lui.") == "20"
    assert fr_check("20 heures d'autonomie.",
                    "La présentation a eu lieu à 20 h, et le casque tient 10 heures selon la marque.") == "20"


def test_clock_times_and_right_durations_still_pass():
    src = "La présentation a eu lieu à 20 h, et le casque tient 10 heures selon la marque."
    assert fr_check("Le casque tient 10 heures.", src) is None
    assert fr_check("La présentation a eu lieu à 20 h.", src) is None
    assert fr_check("Ouvert de 9 h à 18 h.", "It is open from 9 am to 6 pm.") is None
    assert fr_check("Ouvert jusqu'à 20 h.", "It is open until 8 pm.") is None
    assert fr_check("Dès 19 h, le jeu est en ligne.", "The game goes live from 7 p.m.") is None
    assert fr_check("Vers 21 heures, tout change.", "It changes at 9 pm.") is None
    assert fr_check("Rendez-vous avant 22 h.", "Sign up before 10 pm.") is None
    assert fr_check("Une autonomie de 20 heures.", "The battery lasts 20 hours.") is None
    assert fr_check("Elle tient 20 heures.", "L'autonomie passe de 10 à 20 heures selon la marque.") is None
    assert fr_check("Ouvert jusqu'à 21 h.", "It is open until 8 pm.") is not None
    assert fr_check("Il faut 12 heures de route.", "Le village est à 12 heures de route de Paris, selon le guide.") \
        is None
