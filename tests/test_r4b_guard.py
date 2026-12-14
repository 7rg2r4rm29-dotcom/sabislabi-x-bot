"""Garde-fous, contre-relecture du 14/12/2026 : ce que la relecture des corrections a encore trouvé.
Enfreindre une règle n'est pas un viol ; les hommes et les métiers au féminin peuvent être victimes ;
un jeu arrêté, la part d'un créateur, des crédits cloud ou un produit « prêt pour 599 € » ne sont ni
un suicide ni un crédit à intérêt. Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import filters
from tests.test_r4_guard import mode, open_fr, passes, refused_everywhere, variants  # noqa: F401

REFUSED = [
    # Violences sexuelles : hommes, métiers au féminin, pronoms.
    "Il a été violé par un prêtre",
    "Un homme violé en prison",
    "Des hommes violés",
    "Une infirmière violée",
    "Elle a été violée à l'hôpital",
    "Il l'a violée",
    "Elle accuse un youtubeur de l'avoir violée",
    "Un enfant violé : le suspect retrouvé grâce à l'IA",
    "Une IA génère des images d'abus sur enfants",
    # Suicide.
    "Il s'est tue apres avoir parle a ChatGPT",
    "Elle a mis un terme à sa vie après des échanges avec ChatGPT",
    "Il a mis fin à ses jours après une conversation avec une IA",
    # Crédit à intérêt.
    "Un compte rémunéré à 4 % chez Trade Republic",
    "Livret rémunéré à 3 % brut",
    "Un prêt à 5 % pour acheter une voiture",
    "3 % d'intérêts sur votre épargne",
    "Elle prête 500 € à son frère",
]

ALLOWED = [
    # Enfreindre une règle ; des données ou des droits « violés ».
    "Une joueuse viole le règlement du tournoi et se fait disqualifier",
    "Une étudiante viole les conditions d'utilisation de ChatGPT pour son mémoire",
    "Une salariée viole la clause de confidentialité de son contrat",
    "Un enfant viole les règles de Roblox et perd son compte",
    "La vie privée des enfants violée par une appli de contrôle parental",
    "Les droits de l'enfant violés par TikTok, selon la Cnil",
    "Les données des patientes violées : l'hôpital piraté",
    "Les droits de l'homme violés, selon l'ONU",
    # Produits arrêtés.
    "Concord : Sony met fin à son existence après deux semaines",
    "Stadia met fin à son existence le 18 janvier",
    "Le robot Pepper met fin à sa vie commerciale",
    # La part des créateurs, des crédits cloud, un produit prêt, l'intérêt du public.
    "Les créateurs rémunérés à 55 % des revenus publicitaires sur YouTube",
    "Les développeurs sont rémunérés à 85 % sur l'App Store",
    "Microsoft accorde un crédit Azure de 150 $ aux étudiants",
    "Les étudiants peuvent obtenir un crédit AWS pour tester l'IA",
    "Demandez votre crédit OpenAI gratuit pour développer",
    "La PS6 est prête pour 599 € au lancement",
    "La Switch 2, prête pour 449 €, arrive en juin",
    "Les vidéos IA suscitent 300 % d'intérêt en plus sur Google",
    # Mots proches.
    "LE NOUVEAU FILM DE VIN DIESEL ENTIÈREMENT FAIT PAR IA",
    "Le Galaxy S26 passe du doré au rosé",
    "Arbre à cames : la came usée détectée par une IA",
    "Test du brasseur d'air Dyson connecté",
    "Elle s'est tue pendant toute la présentation",
    "Il s'est tu quand l'IA a répondu",
]

ALLOWED_EN = [
    "Library loans of e-books surge with AI recommendations",
    "Microsoft loans its engineers to OpenAI",
]

REFUSED_EN = [
    "OpenAI commits up to $100 million in loans to a housing fund",
    "Foundation CEO sues over $4.6 million loan",
]


@pytest.mark.parametrize("text", REFUSED)
def test_still_refused_in_every_mode(mode, text):
    for v in variants(text):
        assert refused_everywhere(v), (mode, v)


@pytest.mark.parametrize("text", ALLOWED)
def test_ordinary_news_passes_with_open_topics(open_fr, text):
    assert passes(text), text


@pytest.mark.parametrize("text", ALLOWED_EN)
def test_lending_an_object_or_people_passes(open_fr, text):
    assert not filters.off_limits_term(text), text


@pytest.mark.parametrize("text", REFUSED_EN)
def test_loans_of_money_stay_refused(mode, text):
    assert filters.off_limits_term(text), (mode, text)
