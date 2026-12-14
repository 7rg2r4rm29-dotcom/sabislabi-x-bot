"""Troisième revue des consignes françaises : promesses faites au lecteur reconnues seulement avec
de l'argent, commentaires amicaux à expressions (« mort de rire ») envoyés au rédacteur, tendances
d'un seul mot trop courant, relance de la semaine en revue, débuts de posts anglais comme avant.
Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import filters


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


@pytest.fixture
def fr(settings):
    settings.post_language = "fr"
    return settings


@pytest.fixture
def open_fr(fr):
    fr.open_topics = True
    filters.configure(fr)
    return fr


# ---------------------------------------------------------------------------
# 1. Une promesse au lecteur parle toujours d'argent
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Avec cette astuce, vous pourrez gagner de la place sur votre iPhone.",
    "Vous pourrez gagner de l'espace de stockage en deux clics.",
    "Vous pourrez gagner deux heures par semaine.",
    "Avec ce réglage, vous pourrez gagner 20 % d'autonomie.",
    "Vous aussi, vous pourriez gagner contre l'IA aux échecs ?",
    "Vous pourriez gagner une partie contre lui ?",
    "Vous aussi, essayez de gagner contre ce robot au ping-pong.",
    "Dans deux ans, vous aurez des commandes vocales dans votre voiture.",
    "Vous aurez des gains de performance de 30 %.",
    "Ce chien robot est malin : il va vous rapporter la balle.",
    "L'assistant lit vos mails, puis il va vous rapporter l'essentiel.",
    "Vous aussi, vous avez du mal à vous lancer dans le dessin ?",
    "Les joueurs pourront gagner des récompenses, vous aussi.",
    # Ce qu'une personne a gagné, d'après un article : permis.
    "Il a gagné 3 000 € le mois dernier avec son appli.",
    "Elle dit gagner 2 000 € par mois avec ses dessins.",
    "Ça lui rapporte 2 000 € par mois, affirme-t-il.",
    "Vous pourriez gagner du temps avec cette astuce.",
    "Gagner du temps sur vos mails, c'est possible.",
    "Vous pourriez gagner pas mal de temps chaque matin.",
    "Vous aussi, vous avez gagné une partie contre lui ?",
    "Vous aussi, gagnez du temps avec ce raccourci.",
    "Ça peut vous rapporter des points bonus dans le jeu.",
    "Le pari est risqué pour la marque, mais ça peut rapporter.",
    "Avec la retraite, vous aurez des revenus plus bas.",
    "Ce robot peut vous rapporter vos clés.",
    "Vous pourriez gagner beaucoup en autonomie.",
    "Il va vous rapporter beaucoup de souvenirs.",
])
def test_everyday_french_passes(text):
    assert filters.find_hype(text) is None, (text, filters.find_hype(text))


@pytest.mark.parametrize("text", [
    "Vous pourriez gagner 3 000 € par mois.",
    "Vous aussi, vous pouvez gagner de l'argent avec ChatGPT.",
    "Ça peut vous rapporter gros.",
    "Dans un mois vous aurez vos premiers clients.",
    "Et si vous aussi, vous gagniez votre vie avec l'IA ?",
    "Ça pourrait bien vous rapporter de l'argent.",
    "Vous aurez vos premiers euros en une semaine.",
    "Vous aussi, faites-vous 1 000 € par mois.",
    # Déjà refusées au tour d'avant : elles le restent.
    "Vous pourriez vous aussi gagner pas mal avec ça, franchement.",
    "Ça peut vous rapporter gros si vous vous lancez maintenant.",
    "Commencez ce soir, et dans un mois vous aurez vos premiers clients.",
    "Vous aussi, vous pouvez vous lancer et gagner pas mal.",
    "Vous aussi, lancez-vous : ça peut rapporter.",
    "Vous pourrez gagner un bon complément chaque mois.",
    "Vous pourriez gagner pas mal en quelques semaines.",
    "Cela pourrait vous rapporter un joli complément.",
    "Une appli qui peut rapporter gros.",
    "Vous aurez des clients dès la première semaine.",
    "Vous aussi, vous pourriez gagner votre vie avec vos dessins.",
    "Elle pourrait vous rapporter 500 € par mois.",
    "Vous aussi, gagnez votre vie avec l'IA.",
    "Vous aussi, gagnez 3 000 € par mois.",
    "Vous aussi, gagnez un complément de revenu.",
    "Cela pourrait vous rapporter beaucoup.",
    "Ça pourrait bien vous rapporter.",
    "Vous aussi vous pouvez en vivre.",
])
def test_promises_to_the_reader_are_refused(text):
    assert filters.find_hype(text), text
