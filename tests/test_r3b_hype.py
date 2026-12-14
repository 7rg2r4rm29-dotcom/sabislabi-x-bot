"""Promesses d'argent faites au lecteur (french.HYPE_RE) : la troisième relecture.

Une promesse se reconnaît à son objet d'argent ; « toucher votre vie », « rapporter des likes »
ou « en vivre l'ambiance » n'en sont pas. Cas relevés par le relecteur du 14/12/2026."""
import pytest

from bot import filters

PROMISES = [
    "Vous aussi, gagnez des milliers d'euros avec ChatGPT.",
    "Ça peut vous rapporter des centaines d'euros.",
    "Vous pourriez gagner un revenu complémentaire avec l'IA.",
    "Vous aussi, vous pourriez gagner un revenu complémentaire avec l'IA.",
    "Ça peut vous rapporter un revenu complémentaire.",
    "Vous pourrez gagner un second salaire avec ChatGPT.",
    "Ça pourrait vous rapporter un salaire.",
    "Vous aussi, vous pourriez gagner des revenus chaque mois.",
    "Vous aurez vos premières commandes en une semaine.",
    "Vous aussi, gagnez de quoi payer votre loyer.",
    "Gagner de l'argent avec l'IA, vous aussi, vous pouvez.",
    "Dans un mois, vous aurez votre premier client.",
    "Vous aurez votre premier euro en une semaine.",
    "Vous aussi, vous pouvez toucher 2 000 € par mois.",
    "Vous aussi, touchez un second salaire grâce à l'IA.",
    "Vous pourrez en vivre.",
    "N'importe qui peut gagner 3 000 € par mois.",
    "Lancez-vous : ça peut rapporter gros.",
    "Lancez-vous : ça peut rapporter.",
    # déjà refusés avant : ils doivent le rester
    "Vous pourriez gagner 3 000 € par mois.",
    "Vous aussi, vous pouvez gagner de l'argent avec ChatGPT.",
    "Ça peut vous rapporter gros.",
    "Dans un mois vous aurez vos premiers clients.",
    "Et si vous aussi, vous gagniez votre vie avec l'IA ?",
    "Vous aussi, faites-vous 1 000 € par mois.",
]

ORDINARY = [
    "Vous aussi, ça va toucher votre vie.",
    "Vous aussi, ce robot va toucher votre vie de tous les jours.",
    "Vous aussi, l'IA peut toucher votre vie privée.",
    "Vous aussi, cette histoire va vous toucher beaucoup.",
    "Vous aussi, ce jeu va vous toucher pas mal.",
    "Lancez-vous dans la photo IA : ça peut rapporter des likes.",
    "Lancez-vous : ça peut rapporter des abonnés.",
    "Lancez-vous dans le dessin, ça peut rapporter des compliments.",
    "Un concert en réalité virtuelle : vous pourrez en vivre chaque minute.",
    "Vous pourrez en vivre l'ambiance depuis votre canapé.",
    "Ce jeu, vous pourrez en vivre la suite dès mars.",
    "Avec ce jeu, n'importe qui peut gagner.",
    "Avec cette astuce, vous pourrez gagner de la place sur votre iPhone.",
    "Vous pourrez gagner deux heures par semaine.",
    "Vous aussi, vous pourriez gagner contre l'IA aux échecs ?",
    "Ce chien robot est malin : il va vous rapporter la balle.",
    "Il a gagné 3 000 € le premier mois, d'après lui.",
    "Elle dit gagner 2 000 € par mois avec ses vidéos.",
    "Ça lui rapporte 2 000 € par mois.",
    "Vous gagnez du temps chaque matin.",
    "Vous aussi, essayez-le sur vos photos.",
    "Il touche 500 € par mois, selon lui.",
]


@pytest.mark.parametrize("text", PROMISES)
def test_promise_to_the_reader_is_refused(text):
    assert filters.find_hype(text), text


@pytest.mark.parametrize("text", ORDINARY)
def test_ordinary_french_is_not_a_promise(text):
    assert filters.find_hype(text) is None, (text, filters.find_hype(text))
