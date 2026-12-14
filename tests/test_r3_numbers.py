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
    ("Il a codé 21 heures.", "Le direct de 21 h a commencé.", None),        # « 21 h » de la source, sans « à »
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
