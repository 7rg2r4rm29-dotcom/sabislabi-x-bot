"""Le contrôle des chiffres d'un post en français, contre-relecture du 14/12/2026 : « 12 heures » écrit
en toutes lettres, sans « à », « dès » ou nom d'émission devant, est une durée (jamais l'heure de la
source) ; « vue 3 millions de fois » est une audience, jamais une somme gagnée. Aucun appel réseau."""
from __future__ import annotations

import pytest

from tests.test_r5_numbers import _frozen, fr_check  # noqa: F401

CLOCK_SRC = "La conférence a commencé à 12 h et a duré 3 heures."


@pytest.mark.parametrize("post", [
    "Le robot est resté allumé 12 heures.",
    "Il streame depuis 12 heures.",
    "La batterie résiste 12 heures.",
    "Le site a été coupé 12 heures.",
    "Elle reste 12 heures devant l'écran.",
    "Il lui a suffi de 12 heures.",
    "Le robot nettoie 12 heures chaque nuit.",
    "Autonomie : 12 heures.",
    "Une autonomie record : 12 heures.",
])
def test_spelled_out_hours_are_a_duration(post):
    assert fr_check(post, CLOCK_SRC) == "12", post


@pytest.mark.parametrize("post", [
    "Il code le samedi 20 heures.",
    "Un robot qui travaille lundi 20 heures sans pause.",
    "Il streame ce soir 20 heures.",
])
def test_a_day_before_spelled_out_hours_is_no_clock(post):
    assert fr_check(post, "La présentation commence à 20 h.") == "20", post


@pytest.mark.parametrize("post, src", [
    ("Rendez-vous à 20 heures.", "La présentation commence à 20 h."),
    ("Dès 18 heures, la vente ouvre.", "La vente ouvre à 18 h."),
    ("Le JT de 20 heures en a parlé.", "Le JT de 20 h a montré le robot."),
    ("Mardi 19 h, Apple présente l'iPhone.", "Apple présente l'iPhone mardi à 19 h."),
    ("Le robot a tenu 12 heures.", "La batterie du robot tient 12 heures."),
])
def test_clock_times_and_real_durations_still_pass(post, src):
    assert fr_check(post, src) is None, post


@pytest.mark.parametrize("src", [
    "Sa vidéo a été vue 3 millions de fois. Il vend un guide 20 euros.",
    "Sa vidéo a été vue plus de 3 millions de fois.",
    "Sa vidéo a été visionnée 3 millions de fois.",
    "Sa chanson a été écoutée 3 millions de fois.",
    "Sa chanson IA cumule 3 millions d'écoutes. Il vend un guide 20 dollars.",
    "His AI song racked up 3 million plays. He sells a $20 guide.",
    "His AI song has 3 million listens.",
    "His GPT was used 3 million times.",
    "His video racked up 3 million impressions.",
])
def test_an_audience_never_backs_money_earned(src):
    assert fr_check("Il a gagné 3 millions d'euros.", src) == "3 millions d'euros", src


def test_money_the_source_gives_still_passes():
    assert fr_check("Il a gagné 3 millions d'euros, d'après lui.",
                    "Il dit avoir gagné 3 millions d'euros avec son appli.") is None
