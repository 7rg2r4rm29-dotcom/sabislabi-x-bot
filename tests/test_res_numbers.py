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
    assert fr_check("L'iPhone 17 512 Go coûte 969 $.", src) == "512"
    assert fr_check("L'iPhone 18 256 Go coûte 969 $.", src) == "18"


def test_numbers_to_english_keeps_a_model_number_apart_from_its_size():
    assert french.numbers_to_english("l'iPhone 17 256 Go") == "l'iPhone 17 256 Go"
    assert french.numbers_to_english("la PS5 825 Go") == "la PS5 825 Go"
    assert french.numbers_to_english("Galaxy S26 512 Go") == "Galaxy S26 512 Go"
    assert french.numbers_to_english("l'iPhone 17 256 Go") == "l'iPhone 17 256 Go"
    assert french.numbers_to_english("Elle gagne 3 500 €") == "Elle gagne €3500"
    assert french.numbers_to_english("Il a 17 500 abonnés") == "Il a 17500 abonnés"
    assert french.numbers_to_english("Les 12 500 Go du serveur") == "Les 12500 Go du serveur"
    assert french.join_thousands("l'iPhone 17 256 Go") == "l'iPhone 17256 Go"     # compte des chiffres inchangé
