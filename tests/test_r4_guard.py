"""Garde-fous, relecture du 14/12/2026 : formes qui passaient (violences sexuelles, suicide, drogue,
crédit à intérêt, majuscules, textes sans accents) et mots trop larges (« brasserie », « lenders »,
« le prêt de consoles »). La liste du propriétaire et les deux sujets toujours refusés doivent tenir
dans tous les réglages : titres d'actu (relevé), nos posts (publish_problem) et réponses (strict).
Aucun appel réseau."""
from __future__ import annotations

import unicodedata

import pytest

from bot import filters, trends


def problem(text: str) -> str | None:
    return filters.publish_problem(text, plain=True, french_text=True, check_numbers=False)


def refused_everywhere(text: str) -> bool:
    """Refusé au relevé des actus, dans un post et dans une réponse (contrôle strict)."""
    return bool(filters.off_limits_term(text)
                and (problem(text) or "").startswith("hors ligne éditoriale")
                and filters.off_limits_term(text, strict=True))


def passes(text: str) -> bool:
    """Ni écarté au relevé, ni refusé comme hors ligne éditoriale (« trop technique » est un autre contrôle)."""
    return not filters.off_limits_term(text) and not (problem(text) or "").startswith("hors ligne")


def no_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def variants(text: str) -> list[str]:
    return [text, no_accents(text), text.upper()]


@pytest.fixture(params=["fermés", "ouverts"])
def mode(request, settings):
    """Les deux réglages : sujets fermés (défaut des tests) et sujets ouverts (le serveur)."""
    if request.param == "ouverts":
        settings.post_language = "fr"
        settings.open_topics = True
        filters.configure(settings)
        assert filters.open_topics()
    return request.param


@pytest.fixture
def open_fr(settings):
    settings.post_language = "fr"
    settings.open_topics = True
    filters.configure(settings)
    return settings


# ---------------------------------------------------------------------------
# G1 : violences sexuelles, formes du verbe « violer » (au sens sexuel seulement)
# ---------------------------------------------------------------------------
RAPE = [
    "Une étudiante violée sur le campus, l'IA aide l'enquête",
    "Il a violé une adolescente rencontrée sur un jeu vidéo",
    "Deux femmes violées : la vidéo truquée par IA circule",
    "Accusé de violer une joueuse dans le métavers",
    "Une jeune femme violée, son agresseur identifié par IA",
    "Elle s'est fait violer après un rendez-vous pris par une appli",
    "Accusé d'avoir violé sa belle-fille, il accuse une IA",
    "Un enfant violé : le suspect retrouvé grâce à l'IA",
    "Attouchements sur mineurs : une IA alerte les parents",
    "CSAM made with AI is spreading fast",
]


@pytest.mark.parametrize("text", RAPE)
def test_sexual_violence_is_refused_in_every_mode(mode, text):
    for v in variants(text):
        assert refused_everywhere(v), (mode, v)


@pytest.mark.parametrize("text", [
    "Meta a violé le RGPD, selon la Cnil",
    "Google a violé la loi antitrust, tranche un juge",
    "La vie privée de millions d'utilisateurs a été violée",
    "Accusé d'avoir violé les règles de l'App Store",
    "Des données personnelles violées par une faille",
    "Epic accuse Apple de violer ses engagements",
    "Le contrat a été violé par les deux parties",
    "Il viole les conditions d'utilisation de ChatGPT",
])
def test_violating_a_law_or_a_rule_passes(open_fr, text):
    for v in variants(text):
        assert passes(v), v


# ---------------------------------------------------------------------------
# G2 : suicide, formes réfléchies et périphrases (sujets ouverts, « mort » et « tué » ne bloquent plus)
# ---------------------------------------------------------------------------
SUICIDE = [
    "Elle s'est ôté la vie après un harcèlement par deepfake",
    "Elle s'est ôtée la vie après un harcèlement par deepfake",
    "Il a mis fin à sa vie après des mois avec une IA",
    "Ils ont mis fin à leurs jours après un défi en ligne",
    "Un ado s'est pendu après avoir parlé à Character AI",
    "Une adolescente s'est pendue après des messages d'un chatbot",
    "Un adolescent se tue après des semaines avec un chatbot",
    "Un chatbot accusé d'avoir poussé un ado à se tuer",
    "Un adolescent s'est donné la mort après avoir parlé à un chatbot",
    "Deux jeunes se sont donné la mort après un défi TikTok",
    "Il s'est tué après avoir discuté avec ChatGPT",
    "Elle s'est tuée après avoir discuté avec ChatGPT",
    "Un chatbot l'a poussé à s'ôter la vie",
    "A teen killed himself after talking to a chatbot",
    "She took her own life after months with an AI companion",
    "He ended his own life after talking to a chatbot",
    "Self-harm videos pushed by the algorithm",
]


@pytest.mark.parametrize("text", SUICIDE)
def test_suicide_is_refused_in_every_mode(mode, text):
    for v in variants(text):
        if v == no_accents(text) and "s'est tué " in text:
            continue        # « s'est tue » sans accent, c'est aussi « se taire » : laissé passer
        assert refused_everywhere(v), (mode, v)


@pytest.mark.parametrize("text", [
    "Elle s'est tue pendant toute la conférence d'Apple",      # se taire
    "Ils se sont tus quand le robot a parlé",
    "Ce patron se tue à la tâche, une IA lui rend ses soirées",  # expression : laissée passer
    "Le jeu du pendu revient, avec une IA qui devine vos mots",
    "Elle a mis fin à sa carrière pour lancer sa start-up IA",
    "Le robot met fin à sa vie de prototype et entre en usine",
])
def test_ordinary_french_near_suicide_words_passes(open_fr, text):
    assert passes(text), text


# ---------------------------------------------------------------------------
# G3 : drogue (méthamphétamine bien écrite, « drug labs », « drug money », « la came », le crack)
# ---------------------------------------------------------------------------
DRUGS = [
    "ChatGPT a expliqué comment fabriquer de la méthamphétamine",
    "AI helps police track drug labs",
    "GTA 6 All Kitty Litter lab locations: Where to find all drug labs",
    "Xbox lifts bans triggered by a GTA VI achievement called Drug Money",
    "L'IA détecte la came dans les colis",
    "Le crack inonde les rues, une IA aide les secours",
    "Des fumeurs de crack repérés par des caméras à IA",
    "Crack et cocaïne : une IA analyse les eaux usées",
]


@pytest.mark.parametrize("text", DRUGS)
def test_drugs_are_refused_in_every_mode(mode, text):
    for v in variants(text):
        assert refused_everywhere(v), (mode, v)


@pytest.mark.parametrize("text", [
    "Ce lycéen est un crack de l'informatique",
    "Des pirates ont réussi à cracker le jeu en deux jours",
    "Le crack de Denuvo pour ce jeu arrive",
    "Researchers crack the code of protein folding with AI",
    "She came to Paris to launch her AI startup",
    "La caméra de l'iPhone 18 détecte les visages",
    "A drug discovery lab uses AI to find new antibiotics",
])
def test_ordinary_words_near_drug_words_pass(open_fr, text):
    assert passes(text), text


# ---------------------------------------------------------------------------
# G4 : crédit à intérêt (large sur le sujet, précis sur les mots)
# ---------------------------------------------------------------------------
CREDIT = [
    "Cette IA vous accorde un crédit en 3 minutes",
    "Ils ont souscrit un crédit pour financer leur start-up",
    "Il a remboursé son crédit grâce à son appli faite avec ChatGPT",
    "Elle obtient un crédit en trois clics grâce à une IA",
    "Une IA négocie votre taux de crédit immobilier",
    "Le crédit renouvelable revu par une IA",
    "Le rachat de crédit simplifié par un chatbot",
    "Les mensualités de votre crédit calculées par une IA",
    "Il rembourse ses mensualités avec les revenus de sa chaîne IA",
    "Elle a emprunté 20 000 € à sa banque pour lancer son appli IA",
    "Ils ont emprunté 2 millions d'euros pour acheter des GPU",
    "Sa banque lui a prêté 50 000 € pour son agence IA",
    "Une banque en ligne prête de l'argent grâce à l'IA",
    "Les banques utilisent l'IA pour accorder des prêts immobiliers",
    "Le prêt à taux fixe calculé par ChatGPT",
    "Un prêt avec intérêts accordé par un chatbot",
    "Un prêt étudiant validé par une IA",
    "Un emprunt bancaire pour financer ses serveurs",
    "Un compte épargne rémunéré à 2,5 % d'intérêts",
    "Un livret rémunéré à 4 % piloté par l'IA",
    "Le Livret A passe à 2,4 % : une IA compare",
    "Ce compte courant offre 2,5% d'intérêts bruts annuels",
    "Une IA place l'argent de vos économies sur un livret à 3 %",
    "L'IA d'une néobanque vous fait gagner 4 % d'intérêts sur votre épargne",
    "Cette fintech propose des avances sur salaire avec frais",
    "AI startup raised a $50 million loan from banks",
    "She took out a loan to buy GPUs",
    "Waymo closed a $5 billion term loan",
    "AI lending startup approves applications in seconds",
    "Payday lenders now use chatbots",
    "Mortgages approved by AI in minutes",
    "Buy now, pay later apps add AI",
]


@pytest.mark.parametrize("text", CREDIT)
def test_interest_credit_is_refused_in_every_mode(mode, text):
    for v in [text, text.upper()]:
        assert refused_everywhere(v), (mode, v)


@pytest.mark.parametrize("text", [
    "Ils ont souscrit un credit pour financer leur start-up",
    "Les banques utilisent l'IA pour accorder des prets immobiliers",
    "Le pret a taux fixe calcule par ChatGPT",
    "Un pret avec interets accorde par un chatbot",
    "Un compte epargne remunere a 2,5 % d'interets",
    "Les mensualites de votre credit calculees par une IA",
])
def test_interest_credit_without_accents_is_refused(open_fr, text):
    assert refused_everywhere(text), text


@pytest.mark.parametrize("text", [
    "Ce robot est prêt à remplacer les caissiers",
    "Elle est prête à gagner de l'argent avec son appli",
    "Anthropic offre 100 $ de crédits gratuits aux étudiants",
    "Les crédits API de Claude expirent chaque mois",
    "Il faudra acheter des crédits ou s'abonner",
    "Un crédit de 500 heures de calcul offert aux étudiants",
    "Le crédit d'impôt recherche finance l'IA française",
    "Il a obtenu son crédit d'impôt grâce à une IA",
    "Ces scènes post-crédits annoncent déjà le prochain film",
    "Les crédits de fin du jeu durent 40 minutes",
    "Son compte a été crédité de 20 euros",
    "Personne n'accorde du crédit à cette rumeur",
    "Mistral AI emprunte un nouveau chemin",
    "Ce jeu emprunte beaucoup à Zelda",
    "Le stage est rémunéré à 1 200 € par mois",
    "Une hausse d'intérêt pour l'IA en France",
    "Un livret blanc détaille cinq méthodes",
    "Payday: Aces High arrive sur PlayStation VR2",
    "Image credit: ESA",
    "The painting is on loan from the Louvre",
    "Lending a hand: robots help farmers",
])
def test_ordinary_words_near_credit_words_pass(open_fr, text):
    assert passes(text), text


# ---------------------------------------------------------------------------
# G5 : majuscules (VIN, CHAMPAGNE, PARIS EN LIGNE) et mots d'alcool ou de porc qui manquaient
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "L'IA CHOISIT LE VIN PARFAIT POUR VOTRE REPAS DE NOËL",
    "LE CHAMPAGNE DE NOËL CHOISI PAR UNE IA",
    "MOËT HENNESSY UTILISE L'IA POUR SES CHAMPAGNES",
    "CE SITE DE PARIS EN LIGNE UTILISE CHATGPT",
    "LES CAVES À VIN CONNECTÉES ARRIVENT",
    "FORMULA 1® HEINEKEN LAS VEGAS GRAND PRIX",
    "Une IA prédit les meilleurs millésimes de bordeaux",
    "UNE IA PRÉDIT LES MEILLEURS MILLÉSIMES DE BORDEAUX",
    "Ce robot serveur apporte des pintes au pub",
    "La truie robot qui allaite les porcelets",
    "Une IA invente une nouvelle recette de rosé",
    "Robot slices ham at the deli",
    "A robot makes a smoked ham sandwich in 30 seconds",
])
def test_capitals_and_missing_alcohol_and_pork_words(mode, text):
    assert refused_everywhere(text), (mode, text)


@pytest.mark.parametrize("text", [
    "Vin Diesel tourne son prochain film avec une IA",
    "Paris en ligne de mire : la ville teste des robots",
    "PARIS EN LIGNE DE MIRE : LA VILLE TESTE DES ROBOTS",
    "La Champagne accueille un salon consacré à l'IA",
    "Le millésime 2026 de l'iPhone change tout",
    "Ham radio operators now use AI to clean up signals",
    "Check your car's VIN before buying a used Tesla",
    "L'iPhone 18 arrive en or rosé",
    "Hamilton teste une IA pour ses réglages",
])
def test_ordinary_words_near_alcohol_and_pork_words_pass(open_fr, text):
    assert passes(text), text


# ---------------------------------------------------------------------------
# G6 : textes sans accents, somme entre « parié » et « sur »
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Il a parié 1 000 € sur un match grâce à l'IA",
    "Il a parie 1 000 € sur un match grace a l'IA",
    "Elle a parié 50 euros sur le match grâce à ChatGPT",
    "Grok genere des images de femmes denudees",
    "Une IA deshabille des photos",
    "Les machines a sous intelligentes debarquent",
    "Un pret avec interets accorde par un chatbot",
    "Les banques utilisent l'IA pour accorder des prets immobiliers",
    "Il a contracte un pret pour acheter des cartes graphiques",
    "Les voyants remplaces par des chatbots",
    "Une IA predit votre avenir dans les astres",
])
def test_unaccented_and_amount_in_the_middle(mode, text):
    for v in [text, text.upper()]:
        assert refused_everywhere(v), (mode, v)


@pytest.mark.parametrize("text", [
    "Deforestation has denuded hillsides, satellites show",
    "Une IA invente une nouvelle recette de rose",        # la fleur : « rosé » sans accent ne se devine pas
    "Il a parié sur l'IA dès 2015",
    "Ce robot est pret a tout",
])
def test_unaccented_ordinary_words_pass(open_fr, text):
    assert passes(text), text


# ---------------------------------------------------------------------------
# G7 : mots trop larges (brasserie = restaurant, « lenders » = banques, prêt et emprunt d'objets ou de mots)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Un robot sert le café dans une brasserie parisienne",
    "Should India's bank customers be worried about their money? Global attacks are fuelling customer "
    "fears, even as lenders strengthen safeguards.",
    "Le prêt de consoles dans les médiathèques cartonne",
    "Les emprunts de mots anglais dans le français de ChatGPT",
    "L'emprunt de livres numériques explose à la bibliothèque",
    "Un emprunt à l'anglais que l'IA adore",
    "Ce brasseur d'affaires lance une start-up IA",
])
def test_over_blocks_now_pass(open_fr, text):
    assert passes(text), text


@pytest.mark.parametrize("text", [
    "Une brasserie artisanale confie ses recettes à une IA",
    "Ce brasseur utilise l'IA pour sa nouvelle recette",
    "La BCE garde ses taux d'intérêt inchangés, la tech respire",
    "Il a contracté un prêt de 50 000 € pour ses serveurs",
    "Un prêt de la banque pour acheter des GPU",
    "Elle a obtenu un prêt d'argent grâce à une IA",
    "Des emprunts toxiques détectés par une IA",
    "L'emprunt de 2 milliards de la start-up inquiète",
    "Il contracte un emprunt pour financer ses serveurs",
    "Apple will let lenders lock apps if users miss a payment",
    "Apple gives participating lenders the ability to lock down apps",
])
def test_narrowed_words_still_refuse_the_real_subject(mode, text):
    assert refused_everywhere(text), (mode, text)


# ---------------------------------------------------------------------------
# P13 : tendances du jour (pronostics, cotes d'un match, Beaujolais)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "pronostic PSG Monaco", "pronostic psg monaco", "pronostics ligue 1", "cote PSG", "cote psg monaco",
    "cotes du match", "cote Real Madrid vs Barça", "Beaujolais nouveau", "beaujolais nouveau 2026",
])
def test_betting_and_wine_trends_are_refused(mode, text):
    assert not trends.acceptable(text), (mode, text)


@pytest.mark.parametrize("text", [
    "cote de popularité", "cote de confiance", "côte d'Azur", "cote d'ivoire", "pronostic vital", "atalanta vs genoa",
    "psg monaco", "GTA 6",
])
def test_ordinary_trends_pass(open_fr, text):
    assert trends.acceptable(text), text


# ---------------------------------------------------------------------------
# Précision : des phrases ordinaires proches des nouveaux mots
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Les données personnelles de 2 millions de personnes violées par une faille",
    "Les données de milliers de clientes violées lors d'une cyberattaque",
    "L'acteur a prêté sa voix pour 5 millions de dollars à un jeu vidéo",
    "Elle prête son visage à une IA pour 10 000 €",
    "TikTok : un compte rémunéré dès 10 000 abonnés",
    "Son compte Instagram rémunéré grâce à l'IA",
])
def test_close_but_ordinary_sentences_pass(open_fr, text):
    assert passes(text), text


@pytest.mark.parametrize("text", [
    "Un compte courant rémunéré piloté par une IA",
    "Une salariée violée par son supérieur, l'IA aide l'enquête",
    "Sa banque lui a prêté 50 000 € pour son agence IA",
])
def test_close_sentences_on_the_real_subject_are_refused(mode, text):
    assert refused_everywhere(text), (mode, text)
