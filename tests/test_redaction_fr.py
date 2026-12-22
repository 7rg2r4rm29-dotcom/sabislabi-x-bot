"""L'écriture directe en français (21/12/2026 ; le propriétaire : « on ne comprend rien aux posts, on dirait
des devinettes, il faut faire les posts en français directement et pas traduire depuis l'anglais »).
Ce qui est verrouillé ici : des consignes en français ; un rédacteur qui n'a que la fiche, jamais l'article
anglais ; un correcteur qui arrête ce qui n'est pas du bon français (22/12/2026 : « c'est même pas français ») ;
un lecteur qui n'a que le post ; rien de flou, de faux ou d'interdit ne part. Aucun appel réseau."""
from __future__ import annotations

import re
from datetime import timedelta

import pytest

from bot import consignes_fr as C
from bot import filters, french
from bot import redaction_fr as R
from bot import writer as wmod
from bot.models import NewsItem
from bot.utils import iso, now_local
from tests.fr_flow import (FAITS_OK, FIL_FR, POST_FR, POST_FR_2, POST_FR_3, actu, choix, correcteur, fiche, fil, flux,
                           lecteur, textes_recus, versions, video)
from tests.test_writer import FC_OK, fc_fail, make_writer, scene

NB = french.NBSP


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


@pytest.fixture
def fr(settings):
    """Le compte comme sur le serveur : en français, sujets ouverts (sauf la liste du propriétaire)."""
    settings.post_language, settings.open_topics = "fr", True
    filters.configure(settings)
    return settings


def propre(texte: str) -> str:
    return french.typography(texte)


# ---------------------------------------------------------------------------
# 1. Les consignes : en français, courtes, complètes
# ---------------------------------------------------------------------------
ECRIRE = {"CHOIX": C.CHOIX, "POST": C.POST, "FIL": C.FIL, "VIDEO": C.VIDEO}
TOUTES = {**ECRIRE, "FICHE": C.FICHE, "CORRECTEUR": C.CORRECTEUR, "LECTEUR": C.LECTEUR, "SONDAGE": C.SONDAGE,
          **C.BESOINS, **C.GENRES}
ANGLAIS = re.compile(r"\b(?:the|and|with|your|you|story|stories|reader|never|always|must|should|write|every|when|this|"
                     r"that|from|about|only|keep|line|words?|tweets?|hook|headline)\b", re.I)


@pytest.mark.parametrize("nom", sorted(TOUTES))
def test_the_instructions_are_in_french(nom):
    """28 000 caractères de consignes en anglais donnaient des posts qui avaient l'air traduits."""
    trouves = [m.group(0) for m in ANGLAIS.finditer(TOUTES[nom])]
    assert not trouves, (nom, trouves[:8])


def test_the_instructions_stay_short():
    # Le propriétaire a eu trois semaines de règles empilées : elles ne doivent pas repousser.
    for nom, texte in ECRIRE.items():
        assert len(texte) < 11000, (nom, len(texte))


@pytest.mark.parametrize("ouvert", [False, True])
@pytest.mark.parametrize("nom", sorted(ECRIRE))
def test_the_owner_s_list_is_in_every_writing_instruction(settings, state, nom, ouvert):
    settings.post_language, settings.open_topics = "fr", ouvert
    w, _ = make_writer(settings, state)
    texte = w.redaction._consigne(ECRIRE[nom])
    assert "{" not in texte.replace("« {", "") and "}" not in texte, "un repère n'a pas été rempli"
    for mot in ("sexuel", "jeux d'argent", "alcool", "porc", "drogue", "astrologie", "crédit à intérêt", "suicide",
                "violences sexuelles", "médical", "promesse de gain"):
        assert mot in texte, (nom, mot)
    assert ("politique ; guerres" in texte) is (not ouvert)
    assert ("un malheur (un mort" in texte) is ouvert


@pytest.mark.parametrize("nom", ["POST", "FIL", "VIDEO"])
def test_whoever_writes_gets_the_clear_french_and_the_money_rules(nom):
    texte = ECRIRE[nom]
    for bloc in (C.QUI_LIT, C.ECRITURE, C.FAITS, C.ARGENT):
        assert bloc in texte
    for regle in ("la nouvelle, tout de suite, dans un français de journaliste", "Ni langage parlé, ni ton de professeur",
                  "de devinette, de sous-entendu", "jamais le nom du journal", "de lien, de nom de site, de hashtag",
                  "Jamais une phrase de plus pour dire ce qu'on ne sait pas", "On ne dit jamais au lecteur qu'il gagnera"):
        assert regle in texte, regle


def _modeles(texte: str, debut: str) -> list[str]:
    """Les textes donnés en modèle, un par paragraphe entre « »."""
    return [m.group(1) for m in re.finditer(r"^« (.*) »$", texte[texte.index(debut):], re.M)]


def test_the_models_to_follow_pass_our_own_checks(fr):
    """Le rédacteur imite ses modèles : ceux du 21/12 étaient lourds, les posts aussi."""
    posts, fil_modele = _modeles(C.POST, "DES POSTS COMME IL FAUT"), _modeles(C.FIL, "UN FIL COMME IL FAUT")
    assert len(posts) == 10 and len(fil_modele) == 4
    parle = re.compile(r"\b(?:du coup|par contre|ça|se faire avoir|en entier|on ne sait pas|environ)\b", re.I)
    for texte in posts + fil_modele:
        assert filters.publish_problem(propre(texte), max_len=R.POST_MAX_FR, plain=True, french_text=True) is None, texte
        assert not texte.endswith("?") and "→" not in texte and not parle.search(texte), texte
    assert all(len(t) <= 240 for t in posts)
    assert R.compte_juste(fil_modele) == fil_modele                              # « On vous explique en 3 posts. »


# ---------------------------------------------------------------------------
# 2. Un post : l'ordre du travail, et ce que chacun voit
# ---------------------------------------------------------------------------
def test_a_post_from_the_story_to_the_check(fr, state):
    articles = [actu(1, corps="Le Parlement européen a voté la règle ce mercredi. Beaucoup de banques refusent.")]
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR, POST_FR_2, POST_FR_3),
                                         lu=lecteur([(9, 6), (10, 8), (9, 7)])))
    d = w.draft_post("news", articles, [], "")
    assert d is not None and d.texts == [propre(POST_FR_2)]                    # la plus claire et la plus lue
    assert d.hook == "DÉTAIL" and d.sources == articles and d.visual.target == articles[0].url
    assert "clarté 10/10" in d.reason and "envie 8/10" in d.reason
    assert llm.labels() == ["pick-news", "fiche-news", "post-news", "correcteur-news", "lecteur-news", "factcheck"]
    choisir, faits, ecrire, relire, lire, verifier = llm.calls
    assert choisir["system"].startswith("Tu es rédacteur en chef") and "L'HISTOIRE DU JOUR" in choisir["user"]
    assert "Le Parlement européen a voté la règle ce mercredi" in faits["user"]
    # Le rédacteur n'a que la fiche ; le correcteur et le lecteur n'ont que les posts.
    assert textes_recus(relire["user"]) == [POST_FR, POST_FR_2, POST_FR_3] and "FICHE" not in relire["user"]
    assert articles[0].title not in relire["user"]
    assert "LA FICHE" in ecrire["user"] and articles[0].title not in ecrire["user"]
    assert "ce mercredi" not in ecrire["user"]
    assert propre(POST_FR) in lire["user"] and articles[0].title not in lire["user"] and "FICHE" not in lire["user"]
    # Le relecteur des faits a l'article, et sait ce que le lecteur a compris.
    assert "ce mercredi" in verifier["user"] and "Les banques vont rembourser." in verifier["user"]
    assert verifier["system"] == w._p("FACTCHECK_PROMPT") and "FRENCH" in verifier["system"]


def test_an_english_article_never_reaches_the_writer(fr, state):
    article = actu(1, "Europe forces banks to refund victims of fake advisers", "Parliament voted the rule.",
                   lang="", source="The Verge", corps="The European Parliament voted on Wednesday to force banks to refund.")
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR_2)))
    assert w.draft_post("news", [article], [], "") is not None
    ecrire = next(c for c in llm.calls if c["label"] == "post-news")
    assert not ANGLAIS.search(ecrire["system"] + ecrire["user"])


def test_french_headlines_come_first(fr, state):
    items = [actu(1, "Robot folds laundry at home", "A robot.", lang="", source="The Verge"),
             actu(2, "La SNCF change ses billets", "Une nouveauté."),
             actu(3, "New phone from Apple", "A phone.", lang="", source="Wired")]
    w, llm = make_writer(fr, state, {"pick-": choix(1)})
    histoires, _ = w.redaction.choisir("news", items, 3)
    user = llm.calls[0]["user"]
    assert histoires[0].articles == [items[1]]                                  # le n° 1 est le titre français
    assert user.index("TITRES FRANÇAIS") < user.index("La SNCF change ses billets") < user.index("TITRES ÉTRANGERS") \
        < user.index("Robot folds laundry")


def test_the_week_already_told_is_shown_but_not_for_the_weekly_thread(fr, state):
    state.remember_text("news", "La SNCF change ses billets dès janvier.")
    state.data["published"].append({"tweet_id": "1", "kind": "news", "text": "La SNCF change ses billets dès janvier.",
                                    "created_at": iso(now_local()), "metrics": None, "item_id": None, "slot_key": None})
    w, llm = make_writer(fr, state, {"pick-": choix()})
    for genre in ("news", "tip", "reactive", "explainer", "thread-timely", "thread-howto", "thread-weekly"):
        w.redaction.choisir(genre, [actu(1)], 1)
        assert ("La SNCF change ses billets" in llm.calls[-1]["user"]) is (genre != "thread-weekly"), genre


def test_what_our_readers_watched_helps_to_choose_never_to_write(fr, state):
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR_2)))
    w.set_editor_context("CE QUI MARCHE : les arnaques bancaires (1,8x)")
    assert w.draft_post("news", [actu(1)], [], "NOS MEILLEURS POSTS : à imiter") is not None
    assert "les arnaques bancaires (1,8x)" in llm.calls[0]["user"]
    for appel in llm.calls[1:]:
        assert "1,8x" not in appel["user"] and "à imiter" not in appel["user"]   # plus d'anciens posts en modèle


# ---------------------------------------------------------------------------
# 2 bis. Rien de mal écrit ne part
# ---------------------------------------------------------------------------
BANCAL = ("Les banques devront rembourser les victimes de faux conseillers. On ne sait pas encore si ça vaut en France.")


def test_the_proofreader_corrects_and_checks_his_own_correction(fr, state):
    """La phrase que le propriétaire a montrée le 22/12/2026 : « ça veut dire quoi ? c'est même pas français »."""
    w, llm = make_writer(fr, state, flux("news", versions(BANCAL), relu=correcteur({"si ça vaut": NOUVELLE})))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.texts == [propre(NOUVELLE)]
    relectures = [c for c in llm.calls if c["label"] == "correcteur-news"]
    assert [textes_recus(c["user"]) for c in relectures] == [[BANCAL], [NOUVELLE]]       # il relit ce qu'il a changé
    assert "« On ne sait pas encore si ça vaut en France. »" in relectures[0]["system"]
    for c in llm.calls[-2:]:                                                     # le lecteur et le relecteur des faits
        assert "si ça vaut" not in c["user"]


@pytest.mark.parametrize("note", [0, 6, 8])
def test_badly_written_french_never_goes_out(fr, state, note):
    """Sous 9 sur 10 au correcteur, rien ne part : le texte est réécrit avec ses remarques, trois fois au plus."""
    w, llm = make_writer(fr, state, flux("news", *[versions(BANCAL)] * 9, relu=correcteur(notes={"si ça vaut": note})))
    assert w.draft_post("news", [actu(1)], [], "") is None
    ecrits = [c["user"] for c in llm.calls if c["label"] == "post-news"]
    assert len(ecrits) == R.ESSAIS and "le correcteur l'a refusé : « ça vaut » ne se dit pas ainsi" in ecrits[1]
    assert "lecteur-news" not in llm.labels() and "factcheck" not in llm.labels()
    assert w.redaction.probleme.startswith("mal écrit")


def test_a_correction_that_is_still_clumsy_is_refused(fr, state):
    w, _ = make_writer(fr, state, flux("news", *[versions(BANCAL)] * 3, relu=correcteur(
        {"si ça vaut": "Les banques devront rembourser, mais pas avant fin 2028 environ."}, {"2028 environ": 5})))
    assert w.draft_post("news", [actu(1)], [], "") is None


def test_the_proofreader_may_correct_himself_twice_and_sees_the_other_texts(fr, state):
    """Vidéo du 22/12/2026 perdue pour « La banque pourra encore refuser » (refuser quoi ?), relu seul : le texte
    corrigé est remontré au milieu des autres, et une deuxième correction est encore relue."""
    demi = "Les banques vont rembourser, sauf si ça vaut non."
    relu = correcteur({"si ça vaut en France": demi, "si ça vaut non": NOUVELLE})
    w, llm = make_writer(fr, state, flux("news", versions(BANCAL, POST_FR_2), relu=relu, lu=lecteur([(10, 9), (9, 6)])))
    assert w.draft_post("news", [actu(1)], [], "").texts == [propre(NOUVELLE)]
    assert [textes_recus(c["user"]) for c in llm.calls if c["label"] == "correcteur-news"] == [
        [BANCAL, POST_FR_2], [demi, POST_FR_2], [NOUVELLE, POST_FR_2]]


def test_the_proofreader_never_goes_round_in_circles(fr, state):
    def jamais_content(_label, _system, user, _schema):
        return {"textes": [{"n": i, "defauts": ["encore un mot à changer"], "note": 7, "corrige": t + " Encore."}
                           for i, t in enumerate(textes_recus(user), start=1)]}
    w, llm = make_writer(fr, state, flux("news", *[versions(NOUVELLE)] * 9, relu=jamais_content))
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert llm.labels().count("correcteur-news") == R.RELECTURES * R.ESSAIS


def _passages(*notes_du_second):
    """Le correcteur corrige le 1er texte, puis donne ces notes au 2e texte (accepté d'abord) aux passages suivants."""
    vus, bon = {"n": 0}, "Les banques devront rembourser les victimes, c'est la règle."

    def repondre(label, system, user, schema):
        vus["n"] += 1
        if vus["n"] == 1:
            return correcteur({"si ça vaut": NOUVELLE})(label, system, user, schema)
        t, note = textes_recus(user), notes_du_second[min(vus["n"] - 2, len(notes_du_second) - 1)]
        return {"textes": [{"n": 1, "defauts": [], "note": 10, "corrige": t[0]},
                           {"n": 2, "defauts": ["contredit le premier"] if note < 9 else [], "note": note,
                            "corrige": bon if note < 9 else t[1]}]}
    return repondre, bon


@pytest.mark.parametrize("notes, parti, passages", [
    ((8,), POST_FR_2, 2),                      # une nuance de plus sur un texte déjà accepté : il ne bouge pas
    ((6, 10), None, 3),                        # une contradiction : il est repris, et sa correction relue
])
def test_a_text_already_accepted_is_only_taken_back_for_a_serious_fault(fr, state, notes, parti, passages):
    """Vidéo du 22/12/2026 : « Avant : la banque refusait », accepté seul, contredisait « Rien ne change encore »."""
    repondre, bon = _passages(*notes)
    w, llm = make_writer(fr, state, flux("news", versions(BANCAL, POST_FR_2), relu=repondre, lu=lecteur([(9, 6), (10, 9)])))
    assert w.draft_post("news", [actu(1)], [], "").texts == [propre(parti or bon)]
    assert llm.labels().count("correcteur-news") == passages


@pytest.mark.parametrize("faux, dit", [
    ("Les banques devront rembourser 4 000 € à chaque victime d'un faux conseiller.", "n'est pas dans les articles"),
    ("Selon Franceinfo, les banques devront rembourser les victimes de faux conseillers.", "le nom d'un média"),
])
def test_what_the_proofreader_adds_goes_through_the_same_checks(fr, state, faux, dit):
    w, llm = make_writer(fr, state, flux("news", *[versions(BANCAL)] * 3, relu=correcteur({"si ça vaut": faux})))
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert dit in [c for c in llm.calls if c["label"] == "post-news"][1]["user"]


@pytest.mark.parametrize("nums", [(0, 1), (1, 1), (None, 2), (1,), (1, 2, 3)])
def test_badly_numbered_corrections_are_never_guessed(fr, state, nums):
    faux = {"textes": [{"n": n, "defauts": [], "note": 10, "corrige": f"Un texte rendu {i}."} for i, n in enumerate(nums)]}
    w, llm = make_writer(fr, state, flux("news", *[versions(BANCAL, POST_FR_2)] * 3, relu=lambda *a: faux))
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert llm.labels().count("correcteur-news") == 2 * llm.labels().count("post-news")


def test_a_serious_fault_without_a_correction_is_a_refusal(fr, state):
    """Revue du 22/12/2026 : noté 10, puis 6 au passage suivant sans correction proposée, le texte partait."""
    vus = {"n": 0}
    def repondre(label, system, user, schema):
        vus["n"] += 1
        if vus["n"] == 1:
            return correcteur({"si ça vaut": NOUVELLE})(label, system, user, schema)
        t = textes_recus(user)
        return {"textes": [{"n": 1, "defauts": [], "note": 10, "corrige": t[0]},
                           {"n": 2, "defauts": ["contredit le premier"], "note": 6, "corrige": t[1]}]}
    w, _ = make_writer(fr, state, flux("news", versions(BANCAL, POST_FR_2), relu=repondre, lu=lecteur([(9, 6), (10, 9)])))
    assert w.draft_post("news", [actu(1)], [], "").texts == [propre(NOUVELLE)]


@pytest.mark.parametrize("retouche", ["Aucun défaut.", "", POST_FR_3])
def test_a_text_without_a_fault_is_never_replaced(fr, state, retouche):
    """Un commentaire à la place du texte corrigé, ou une retouche de goût : le post jugé bon reste tel quel."""
    bon = {"textes": [{"n": 1, "defauts": [], "note": 10, "corrige": retouche}]}
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR_2), relu=lambda *a: bon))
    assert w.draft_post("news", [actu(1)], [], "").texts == [propre(POST_FR_2)]
    assert llm.labels().count("correcteur-news") == 1


def test_the_proofreader_sees_the_text_after_the_cleaning(fr, state):
    """« Selon @OpenAI, les banques… » : la mention retirée après lui laissait « Selon , les banques… »."""
    w, llm = make_writer(fr, state, flux("news", versions(f"Selon @OpenAI, {NOUVELLE}")))
    w.draft_post("news", [actu(1)], [], "")
    vu = textes_recus(next(c for c in llm.calls if c["label"] == "correcteur-news")["user"])[0]
    assert "@" not in vu and vu.startswith("Selon")


def test_the_proofreader_stops_what_the_owner_saw_and_leaves_newspaper_style():
    for refuse in ("On ne sait pas encore si ça vaut en France", "Mais pas avant fin 2028 environ",
                   "Les députés européens ont voté : si un escroc", "ces petites pièces qui font marcher les ordinateurs"):
        assert refuse in C.CORRECTEUR
    assert "CE QUI PASSE, et que tu laisses tel quel" in C.CORRECTEUR and "n'invente pas de défaut" in C.CORRECTEUR
    assert "changeant le moins de mots possible" in C.CORRECTEUR


# ---------------------------------------------------------------------------
# 3. Rien de flou ne part
# ---------------------------------------------------------------------------
def test_an_unclear_post_is_rewritten_with_what_stopped_the_reader(fr, state):
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR), versions(POST_FR_2),
                                         lu=lecteur((6, 7), (9, 7), bloque="« faux conseiller » : de quoi ?")))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d is not None and d.texts == [propre(POST_FR_2)]
    reprise = llm.calls[5]
    assert reprise["label"] == "post-news" and "TON JET PRÉCÉDENT A ÉTÉ REFUSÉ" in reprise["user"]
    assert "« faux conseiller » : de quoi ?" in reprise["user"] and propre(POST_FR) in reprise["user"]
    assert llm.labels().count("fiche-news") == 1                                # la fiche ne se refait pas


@pytest.mark.parametrize("note", [0, 4, 7])
def test_a_riddle_never_goes_out(fr, state, note):
    """Sous 8 sur 10, jamais de post : mieux vaut rien qu'une devinette."""
    w, llm = make_writer(fr, state, flux("news", *[versions(POST_FR, POST_FR_2, POST_FR_3)] * 9, lu=lecteur((note, 9))))
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert llm.labels().count("post-news") == R.ESSAIS and "factcheck" not in llm.labels()
    assert w.redaction.probleme.startswith("pas clair")


def test_the_best_understood_version_goes_out_when_none_is_perfect(fr, state):
    """8 sur 10 : l'histoire est comprise, un mot a gêné. Seulement après les trois essais."""
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR), versions(POST_FR_2), versions(POST_FR_3),
                                         lu=lecteur((7, 8), (8, 6), (7, 9))))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d is not None and d.texts == [propre(POST_FR_2)]
    assert llm.labels().count("post-news") == 3 and llm.labels()[-1] == "factcheck"


def test_a_missing_opinion_is_not_a_yes(fr, state):
    muet = {"avis": [], "classement": []}
    w, _ = make_writer(fr, state, flux("news", *[versions(POST_FR)] * 9, lu=lambda *a: muet))
    assert w.draft_post("news", [actu(1)], [], "") is None


def avis(*lignes) -> dict:
    return {"avis": [{"n": n, "compris": "", "bloque": "", "en_plus": "", "clarte": c, "envie": 8, "pourquoi": ""}
                     for n, c in lignes], "classement": []}


@pytest.mark.parametrize("nums", [(0, 1), (1, 1), (2, 3), (None, 1), ("1", "2"), (1,), (1, 2, 3), (True, 2)])
def test_a_badly_numbered_opinion_never_lets_the_obscure_version_out(fr, state, nums):
    """Le lecteur aime la 2e version (10) et pas la 1re (3), mais se trompe de numéros : on redemande une fois,
    puis aucun de ces textes ne part (revue du 22/12/2026 : c'était l'obscure qui partait, « clarté 10/10 »)."""
    notes = [3, 10, 9][:len(nums)]
    faux = avis(*zip(nums, notes, strict=True))
    w, llm = make_writer(fr, state, flux("news", *[versions("Une phrase obscure sur la télé.", POST_FR_2)] * 3,
                                         lu=lambda *a: faux))
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert llm.labels().count("lecteur-news") == 2 * llm.labels().count("post-news")
    w, llm = make_writer(fr, state, flux("news", versions("Une phrase obscure sur la télé.", POST_FR_2),
                                         lu=[faux, avis((2, 10), (1, 3))]))                # la 2e fois, juste et en désordre
    assert w.draft_post("news", [actu(2)], [], "").texts == [propre(POST_FR_2)]


def test_a_single_text_needs_no_number(fr, state):
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR_2), lu=lambda *a: avis((0, 10))))
    assert w.draft_post("news", [actu(1)], [], "") is not None and llm.labels().count("lecteur-news") == 1


def test_a_clear_story_nobody_wants_is_dropped_for_the_next_one(fr, state):
    items = [actu(1), actu(2, "La SNCF change ses billets de train", "Les billets papier disparaissent en janvier.")]
    sncf = "Les billets de train en papier disparaissent en janvier. La SNCF les remplace par son appli."
    reponses = flux("news", versions(POST_FR_2), versions(sncf), choisi=choix(1, 2), lu=lecteur((10, 3), (10, 8)))
    w, llm = make_writer(fr, state, reponses)
    d = w.draft_post("news", items, [], "")
    assert d is not None and d.texts == [propre(sncf)] and d.sources == [items[1]]
    assert llm.labels().count("post-news") == 2 and llm.labels().count("factcheck") == 1


def test_the_strongest_story_wins_and_the_search_stops_when_one_is_good(fr, state):
    items = [actu(1), actu(2, "La SNCF change ses billets de train", "Les billets papier disparaissent en janvier."),
             actu(3, "Une troisième histoire", "Un résumé.")]
    sncf = "Les billets de train en papier disparaissent en janvier. La SNCF les remplace par son appli."
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR_2), versions(sncf), choisi=choix(1, 2, 3),
                                         lu=lecteur((10, 5), (10, 8))))
    d = w.draft_post("news", items, [], "")
    assert d.texts == [propre(sncf)] and llm.labels().count("fiche-news") == 2          # la 3e n'est pas racontée
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR_2), versions(sncf), choisi=choix(1, 2),
                                         lu=lecteur((10, 6), (10, 5))))
    assert w.draft_post("news", items, [], "").texts == [propre(POST_FR_2)]


@pytest.mark.parametrize("vide", [dict(nouvelle=""), dict(faits=[]), dict(faits=None)])
def test_nothing_is_written_from_an_empty_sheet(fr, state, vide):
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR_2), faits=fiche(**vide)))
    assert w.draft_post("news", [actu(1)], [], "") is None and "post-news" not in llm.labels()
    assert w.redaction.probleme == "histoire écartée à la lecture : la fiche est vide"


@pytest.mark.parametrize("brut", [None, "un texte au lieu d'une liste", 5, [5, None, ["x"]]])
def test_a_malformed_answer_is_not_a_post(fr, state, brut):
    w, _ = make_writer(fr, state, flux("news", *[{"versions": brut, "sondage": [], "raison": ""}] * 3))
    assert w.draft_post("news", [actu(1)], [], "") is None


def test_a_story_that_falls_apart_when_read_is_left(fr, state):
    items = [actu(1), actu(2)]
    reponses = flux("news", versions(POST_FR_2), choisi=choix(1, 2),
                    faits=[fiche(a_raconter=False, pourquoi="une publicité"), fiche()])
    w, llm = make_writer(fr, state, reponses)
    d = w.draft_post("news", items, [], "")
    assert d is not None and d.sources == [items[1]] and llm.labels().count("post-news") == 1


# ---------------------------------------------------------------------------
# 4. Rien de faux ni d'interdit ne part
# ---------------------------------------------------------------------------
def test_a_false_fact_is_never_published(fr, state):
    faux = {**fc_fail("l'article dit « voté », pas « appliqué »"), "safe": True}
    w, llm = make_writer(fr, state, flux("news", *[versions(POST_FR_2)] * 9, factcheck=lambda *a: dict(faux)))
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert "l'article dit « voté », pas « appliqué »" in [c for c in llm.calls if c["label"] == "post-news"][1]["user"]
    assert w.redaction.probleme.startswith("vérification factuelle")


@pytest.mark.parametrize("reproche", [dict(issues="L'article dit 2027, pas 2026."),
                                      dict(issues="No item says the banks will pay."),
                                      dict(safety_issue="se moque d'une religion")])
def test_a_yes_followed_by_a_reproach_is_not_a_yes(fr, state, reproche):
    w, _ = make_writer(fr, state, flux("news", *[versions(POST_FR_2)] * 3, factcheck={**FAITS_OK, **reproche}))
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert next(iter(reproche.values())) in w.redaction.probleme


@pytest.mark.parametrize("rien", ["", "none", "None.", "Aucun problème.", "aucune affirmation non appuyée", "RAS", "n/a",
                                  "All claims are supported.", "Toutes les affirmations sont appuyées.", "rien à signaler"])
def test_nothing_to_say_is_not_a_reproach(fr, state, rien):
    w, _ = make_writer(fr, state, flux("news", versions(POST_FR_2), factcheck={**FAITS_OK, "issues": rien,
                                                                              "safety_issue": rien}))
    assert w.draft_post("news", [actu(1)], [], "") is not None


@pytest.mark.parametrize("texte", [
    "Le train sera moins cher, a dit le ministre à Franceinfo.", "« C'est fini », a expliqué la ministre à l'AFP.",
    "Le patron d'Orange a annoncé sur RTL que la 2G s'arrête.", "Invité de BFMTV, le ministre a promis une règle.",
    "La règle change, a annoncé mardi le gouvernement sur franceinfo.", "Selon RMC, les prix vont monter.",
    "D'après France 2, la règle arrive.", "Selon L'Équipe, le PSG veut un robot.",
    "« On arrête », a confié le patron de Free au Parisien.", "Il l'a promis sur le plateau de TF1.",
    "Contactée par l'AFP, la banque ne répond pas.",
])
def test_the_place_where_it_was_said_is_not_named(fr, texte):
    assert "cite un média" in (filters.publish_problem(texte, plain=True, french_text=True, max_len=280) or "")


@pytest.mark.parametrize("texte", [
    "La jurée du Meilleur Pâtissier sur M6 donne ses recettes à ChatGPT.", "Canal+ augmente ses prix en janvier.",
    "France 2 diffusera le match sans commentateur.", "Cyril Lignac a annoncé son retour sur M6.",
    "Selon l'UFC-Que Choisir, les frais de banque ont augmenté.", "La Croix-Rouge a annoncé une collecte à Paris.",
    "La SNCF a dit aux voyageurs de garder leur billet.", "Le ministre a dit au monde entier que c'est fini.",
    "La banque a annoncé à Marianne, une cliente, qu'elle serait remboursée.",
])
def test_a_channel_the_story_is_about_may_be_named(fr, texte):
    assert filters.publish_problem(texte, plain=True, french_text=True, max_len=280) is None


def test_the_fact_checker_knows_the_french_exceptions():
    ouvert = wmod._FRENCH_OPEN_SET["FACTCHECK_PROMPT"]
    for texte in (wmod.FACTCHECK_PROMPT_FR, ouvert):
        assert "« OpenAI, le créateur de ChatGPT »" in texte and "« Meta, la maison mère de Facebook et d'Instagram »" in texte
        # « pas avant fin 2028 environ » : il réclamait une précaution de plus, et la phrase devenait bancale.
        assert "« devrait », « pourrait », « serait »" in texte and "Never ask for « environ »" in texte
        assert "si ça vaut en France" not in texte
        assert "NEVER THE NAME OF WHERE THE STORY WAS READ" in texte
        assert "a short list, in simple French" in texte and "in English, of each unsupported" not in texte
    assert "a few plain French words" in ouvert and "in English, of each unsupported" in wmod.FACTCHECK_PROMPT


def test_the_writer_and_the_reader_know_the_same_names():
    """Sinon le rédacteur ne présente pas GTA, et le lecteur test refuse le post parce qu'il ne connaît pas GTA."""
    assert C.CONNUS in C.QUI_LIT and C.CONNUS in C.LECTEUR
    assert all(nom in C.CONNUS for nom in ("ChatGPT", "YouTube", "Nintendo", "GTA", "l'iPhone", "Tesla", "WhatsApp"))
    assert not any(nom in C.CONNUS for nom in ("OpenAI", "Claude", "Gemini", "Meta"))


def test_a_removed_mention_leaves_no_empty_brackets(fr, state):
    e = make_writer(fr, state)[0].redaction._controle("La SNCF (@SNCFConnect) change ses billets.", [actu(1)], [])
    assert e.texte == "La SNCF change ses billets."


def test_another_true_version_replaces_a_false_one(fr, state):
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR, POST_FR_2), lu=lecteur([(10, 9), (9, 7)]),
                                         factcheck=[{**fc_fail("faux"), "safe": True}, dict(FAITS_OK)]))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.texts == [propre(POST_FR_2)] and llm.labels().count("post-news") == 1


def test_a_figure_the_article_does_not_give_never_reaches_the_reader(fr, state):
    invente = "Les banques vont devoir rembourser 4 000 € à chaque victime d'un faux conseiller."
    w, llm = make_writer(fr, state, flux("news", versions(invente, POST_FR_2)))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.texts == [propre(POST_FR_2)]
    assert "4 000" not in next(c for c in llm.calls if c["label"] == "lecteur-news")["user"]


@pytest.mark.parametrize("texte, dit", [
    ("Votre horoscope sera écrit par une IA dès janvier, selon la société.", "un mot ou un sujet interdit"),
    ("Un robot sert le vin dans ce restaurant de Lyon.", "un mot ou un sujet interdit"),
    ("Selon Franceinfo, les banques vont devoir rembourser les victimes.", "le nom d'un média"),
    ("Les banques vont rembourser les victimes : tout est sur exemple.fr.", "un lien ou un nom de site"),
    ("Vous aussi, gagnez 3 000 € par mois avec ChatGPT, sans effort.", "une formule de publicité"),
    ("Les banques vont rembourser. " * 12, "trop long"),
])
def test_what_the_code_refuses_is_said_in_french_and_never_published(fr, state, texte, dit):
    w, llm = make_writer(fr, state, flux("news", *[versions(texte)] * 9))
    assert w.draft_post("news", [actu(1)], [], "") is None
    ecrits = [c["user"] for c in llm.calls if c["label"] == "post-news"]
    assert len(ecrits) == R.ESSAIS and dit in ecrits[1]
    assert "lecteur-news" not in llm.labels() and "factcheck" not in llm.labels()


class TestSafety:
    def test_a_post_the_safety_check_refuses_never_goes_out(self, fr, state):
        non = {**FAITS_OK, "safe": False, "safety_issue": "gives a religious ruling of its own"}
        w, llm = make_writer(fr, state, flux("news", *[versions(POST_FR_2)] * 9, factcheck=lambda *a: dict(non)))
        assert w.draft_post("news", [actu(1)], [], "") is None
        assert w.redaction.probleme.startswith("contenu sensible")
        assert "refusé pour prudence : gives a religious ruling" in [c for c in llm.calls
                                                                     if c["label"] == "post-news"][1]["user"]
        check = next(c for c in llm.calls if c["label"] == "factcheck")
        assert "SAFETY CHECK" in check["system"] and {"safe", "safety_issue"} <= set(check["schema"]["properties"])

    def test_no_clear_yes_means_no(self, fr, state):
        # Le relecteur oublie de répondre sur la prudence : c'est non.
        w, _ = make_writer(fr, state, flux("news", *[versions(POST_FR_2)] * 9, factcheck=lambda *a: dict(FC_OK)))
        assert w.draft_post("news", [actu(1)], [], "") is None

    def test_a_safe_rewrite_goes_out(self, fr, state):
        w, _ = make_writer(fr, state, flux("news", versions(POST_FR), versions(POST_FR_2),
                                           factcheck=[{**FAITS_OK, "safe": False, "safety_issue": "x"}, dict(FAITS_OK)]))
        assert w.draft_post("news", [actu(1)], [], "").texts == [propre(POST_FR_2)]


# ---------------------------------------------------------------------------
# 5. Claude ne répond pas : rien ne part, et le créneau pourra être retenté
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("etape", ["pick-", "fiche-", "post-news", "correcteur-", "lecteur-", "factcheck"])
def test_when_claude_is_down_nothing_goes_out_and_it_can_be_retried(fr, state, etape):
    reponses = flux("news", versions(POST_FR_2))
    reponses[etape] = lambda *a: None
    w, _ = make_writer(fr, state, reponses)
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert w.redaction.probleme == ""


def test_nothing_worth_a_post_is_a_decision_not_a_failure(fr, state):
    w, llm = make_writer(fr, state, {"pick-": choix(raison="rien de fort")})
    assert w.draft_post("news", [actu(1)], [], "") is None
    assert llm.labels() == ["pick-news"] and "rien de fort" in w.redaction.probleme


# ---------------------------------------------------------------------------
# 6. Longueur, questions, sondages
# ---------------------------------------------------------------------------
def test_a_post_may_use_the_whole_length(fr, state):
    base = "Les banques vont devoir rembourser les victimes de faux conseillers, l'Europe vient de le voter. "
    juste = (base * 3)[:279].rstrip(" ,.") + "."
    long = juste + " Oui."
    e = make_writer(fr, state)[0].redaction
    assert e._controle(juste, [actu(1, "Autre titre", "Autre résumé")], []).probleme is None
    assert e._controle(long, [actu(1, "Autre titre", "Autre résumé")], []).probleme.startswith("trop long")


NOUVELLE = "Les banques devront rembourser les victimes de faux conseillers."
DEMANDE = "Votre banque vous a déjà remboursé ?"
QUESTION = f"{NOUVELLE}\n\n{DEMANDE}"


def test_a_poll_takes_the_place_of_the_photo(fr, state):
    w, llm = make_writer(fr, state, flux("news", versions(NOUVELLE, question=DEMANDE, sondage=["Oui", "non.", "Ça dépend"])))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.poll == {"options": ["Oui", "Non", "Ça dépend"], "duration_minutes": R.POLL_DURATION_MIN}
    assert d.texts == [propre(QUESTION)] and d.visual is None
    assert "UN SONDAGE EST PERMIS" in llm.calls[2]["user"]
    # Le correcteur relit aussi la question ; le lecteur et le relecteur des faits voient le post tel qu'il partira.
    assert textes_recus(llm.calls[3]["user"]) == [NOUVELLE, DEMANDE] and "Le texte 2 est la question" in llm.calls[3]["user"]
    assert propre(QUESTION) in llm.calls[4]["user"] and propre(DEMANDE) in llm.calls[5]["user"]


@pytest.mark.parametrize("question, sondage", [("", ["Oui", "Non"]), ("Votre avis", ["Oui", "Non"]), (DEMANDE, []),
                                               (DEMANDE + " " + "Et pourquoi ? " * 20, ["Oui", "Non"])])
def test_no_poll_without_a_good_question_and_the_post_goes_out_alone(fr, state, question, sondage):
    w, _ = make_writer(fr, state, flux("news", versions(NOUVELLE, question=question, sondage=sondage)))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.poll is None and d.visual is not None and d.texts == [propre(NOUVELLE)]


def test_a_badly_written_question_is_dropped_not_the_post(fr, state):
    w, _ = make_writer(fr, state, flux("news", versions(NOUVELLE, question=DEMANDE, sondage=["Oui", "Non"]),
                                       relu=correcteur(notes={DEMANDE: 6})))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.poll is None and d.texts == [propre(NOUVELLE)]


@pytest.mark.parametrize("texte, attendu", [
    (f"{NOUVELLE} Bonne ou mauvaise idée ?", NOUVELLE), (f"{NOUVELLE}\n\n{DEMANDE}", NOUVELLE), (NOUVELLE, NOUVELLE),
    ("Un joueur a été banni. Riot a-t-il raison ?",) * 2,                                                  # trop court sans elle
    (f"{NOUVELLE} Pratique ? Inquiétant ?", NOUVELLE),
    ("Netflix augmente encore ses prix en France dès lundi. Vous restez abonné ?",
     "Netflix augmente encore ses prix en France dès lundi."),
    ("« Où sont passées nos données ? » : Leclerc répond à ses clients après la cyberattaque de samedi.",) * 2,
    (f"{NOUVELLE} Vous connaissez M. Dupont ?", NOUVELLE), (f"{NOUVELLE} Et vous, J. K. Rowling ?", NOUVELLE),
    ("Le constructeur a présenté ce mardi à Paris une voiture de 3.5 mètres, et M. Dupont ?",) * 2,          # une seule phrase
    ("Leclerc répond « non » à ses clients qui demandent un geste après la cyberattaque, et vous ?",) * 2,
])
def test_a_question_glued_to_the_news_is_removed(texte, attendu):
    """22/12/2026 : « Bonne ou mauvaise idée ? » finissait presque tous les essais."""
    assert R._sans_question(texte) == attendu


@pytest.mark.parametrize("reponses", [
    ["C'est haram", "C'est halal"], ["Vote pour elle", "Vote pour lui"], ["Les étrangers dehors", "Non"],
    ["Gagnez 3 000 €", "Argent facile"], ["Comme Numerama", "Oui"], ["80 % des gens", "20 % des gens"],
    ["Oui", "Une bière et on verra"], ["Oui, mort aux banques", "Non"], ["Oui"], ["Oui", "oui", "OUI"],
    ["Oui", "Non", "Ça dépend", "Jamais", "Souvent"],
])
def test_nobody_rereads_the_answers_so_only_neutral_ones_go_out(fr, state, reponses):
    """Revue du 22/12/2026 : ni le lecteur test ni le relecteur des faits ne voient les réponses à voter."""
    w, _ = make_writer(fr, state, flux("news", versions(NOUVELLE, question=DEMANDE, sondage=reponses)))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d is not None and d.poll is None and d.visual is not None                      # le post part, avec sa photo
    assert d.texts == [propre(NOUVELLE)]                                                  # … et sans la question


def test_the_writer_is_given_the_answers_the_code_accepts(fr, state):
    r = make_writer(fr, state)[0].redaction
    for reponse in C.REPONSES_SONDAGE:
        assert len(reponse) <= 25 and reponse in C.SONDAGE and wmod.off_limits_term(reponse) is None
        assert r._sondage_sur("news", QUESTION, [reponse.upper() + ".", "Ça dépend de rien"]) is None
        autre = "Oui" if reponse != "Oui" else "Non"
        assert r._sondage_sur("news", QUESTION, [reponse.replace("'", "’"), autre]) == [reponse, autre]


@pytest.mark.parametrize("texte", [
    "Le gouvernement veut interdire les réseaux sociaux avant 15 ans. Vous êtes d'accord ?",
    "Un incendie a fait trois morts dans un entrepôt à Lyon. Ça vous inquiète ?",
    "Un accident d'avion a fait des victimes. Vous prendriez l'avion ?",
    "Une appli donne les heures de prière à la mosquée. Vous l'utiliseriez ?",
])
def test_no_vote_on_politics_religion_or_a_misfortune(fr, state, texte):
    r = make_writer(fr, state)[0].redaction
    assert r._sondage_sur("news", texte, ["Oui", "Non"]) is None
    assert r._sondage_sur("news", QUESTION, ["Oui", "Non"]) == ["Oui", "Non"]


def test_questions_and_polls_are_rationed(fr, state):
    r = make_writer(fr, state)[0].redaction
    assert "UN SONDAGE EST PERMIS" in r._derniere_ligne("news")
    assert "Pas de sondage cette fois" in r._derniere_ligne("reactive")
    state.data["poll_dates"] = [iso(now_local())] * R.SONDAGES_SEMAINE
    assert "Pas de sondage cette fois" in r._derniere_ligne("news")
    state.data["poll_dates"] = []
    state.remember_text("news", "Un post qui demande un avis. Vous en pensez quoi ?")
    assert "Pas de sondage cette fois" in r._derniere_ligne("news")


def test_the_limits_on_polls_are_in_the_code_too(fr, state):
    """Une consigne ne suffit pas : le rédacteur peut proposer un sondage quand même."""
    r = make_writer(fr, state)[0].redaction
    assert r._sondage_sur("reactive", QUESTION, ["Oui", "Non"]) is None                    # jamais à chaud
    state.data["poll_dates"] = [iso(now_local())] * R.SONDAGES_SEMAINE
    assert r._sondage_sur("news", QUESTION, ["Oui", "Non"]) is None                        # déjà quatre cette semaine
    state.data["poll_dates"] = []
    state.remember_text("news", "Un post qui demande un avis. Vous en pensez quoi ?")
    assert r._sondage_sur("news", QUESTION, ["Oui", "Non"]) is None                        # le compte vient d'en poser une


# ---------------------------------------------------------------------------
# 7. Un post en plus, « à chaud »
# ---------------------------------------------------------------------------
def test_breaking_news_must_really_interest_people(fr, state):
    w, _ = make_writer(fr, state, flux("reactive", *[versions(POST_FR_2)] * 3, lu=lecteur((10, 5))))
    assert w.draft_reactive([actu(1)], [], "") is None
    assert w.reactive_dropped()[0]["title"] == actu(1).title                    # pas retentée de la journée
    w2, llm2 = make_writer(fr, state, flux("reactive", versions(POST_FR_2)))
    assert w2.draft_reactive([actu(1)], [], "") is None and llm2.calls == []
    autre = actu(2, "Panne géante chez Orange dans toute la France", "Des millions de clients sans réseau.")
    panne = "Orange est en panne dans toute la France : des millions de clients n'ont plus de réseau."
    w3, llm3 = make_writer(fr, state, flux("reactive", versions(panne)))
    d = w3.draft_reactive([autre], [], "")
    assert d is not None and d.kind == "reactive" and "DÉJÀ ESSAYÉ AUJOURD'HUI" in llm3.calls[0]["user"]


@pytest.mark.parametrize("panne", [dict(paused=lambda: True), dict(account_problem="plus de crédit"),
                                   dict(last_call_unserved=True)])
def test_breaking_news_is_tried_again_after_an_outage(fr, state, panne):
    reponses = flux("reactive", versions(POST_FR_2))
    reponses["lecteur-"] = lambda *a: None
    w, llm = make_writer(fr, state, reponses)
    vars(llm).update(panne)
    assert w.draft_reactive([actu(1)], [], "") is None and w.reactive_dropped() == []


def test_breaking_news_claude_will_not_answer_about_is_not_bought_again(fr, state):
    """Un refus ou une réponse illisible, Claude en marche : la même histoire coûtait jusqu'à 17 appels à chaque
    vérification, trente fois par jour. Plus d'essai à chaud aujourd'hui ; un créneau prévu peut encore la prendre."""
    reponses = flux("reactive", versions(POST_FR_2))
    reponses["lecteur-"] = lambda *a: None
    w, llm = make_writer(fr, state, reponses)
    assert w.draft_reactive([actu(1)], [], "") is None and len(w.reactive_dropped()) == 1
    avant = len(llm.calls)
    assert w.draft_reactive([actu(1)], [], "") is None and len(llm.calls) == avant
    w, _ = make_writer(fr, state, flux("news", versions(POST_FR_2)))
    assert w.draft_post("news", [actu(1)], [], "") is not None


def test_a_story_told_by_three_sites_counts_once(fr, state):
    items = [actu(i, t, "Un résumé.") for i, t in enumerate(
        ("Orange en panne dans toute la France", "Des millions de clients sans réseau ce matin",
         "Pourquoi votre téléphone ne capte plus", "La SNCF supprime le billet en papier",
         "Prendre le train sans imprimer, dès janvier", "Fin du ticket cartonné pour les voyageurs"), start=1)]
    for groupe in ([1, 2, 3], [1, 2, 3]):
        w, _ = make_writer(fr, state, flux("reactive", versions(POST_FR_2), choisi=choix(groupe),
                                           faits=fiche(a_raconter=False)))
        assert w.draft_reactive(items, [], "") is None
    assert len(w.reactive_dropped()) == 6 and not w.reactive_spent()             # deux histoires, pas six
    faits = [{"id": f"x{i}", "title": f"Histoire {i}", "why": "", "story": f"x{i}"}
             for i in range(wmod.REACTIVE_MAX_DROPPED_PER_DAY)]
    state.data["reactive_dropped"]["stories"] = faits
    assert w.reactive_spent()


def test_foreign_announcements_keep_a_place_among_the_hot_titles(fr, state):
    ici = [actu(i, f"Titre français numéro {i}", "Un résumé.") for i in range(1, 60)]
    la_bas = [actu(100 + i, f"Foreign headline {i}", "A summary.", lang="en", source="Site") for i in range(12)]
    officiel = actu(200, "OpenAI launches ChatGPT for watches", "A summary.", lang="en", source="OpenAI", official=True)
    r = make_writer(fr, state)[0].redaction
    vus = r._titres_chauds(ici + la_bas + [officiel])
    assert len(vus) == R.TITRES_CHAUD and vus[:30] == ici[:30] and vus[30] is officiel
    assert len(r._titres_chauds(ici[:5] + la_bas)) == 17 and r._titres_chauds(ici) == ici[:R.TITRES_CHAUD]


# ---------------------------------------------------------------------------
# 7 bis. Jamais deux fois la même histoire, jamais deux fois le même échec
# ---------------------------------------------------------------------------
def test_an_unreadable_answer_moves_on_to_the_next_story(fr, state):
    items = [actu(1), actu(2, "La SNCF change ses billets de train", "Les billets papier disparaissent en janvier.")]
    sncf = "Les billets de train en papier disparaissent en janvier. La SNCF les remplace par son appli."
    reponses = flux("news", None, versions(sncf), choisi=choix(1, 2))
    w, llm = make_writer(fr, state, reponses)
    d = w.draft_post("news", items, [], "")
    assert d is not None and d.sources == [items[1]]
    w, llm = make_writer(fr, state, flux("news", None, versions(sncf), choisi=choix(1, 2)))
    llm.last_call_unserved = True                                                # le réseau, pas l'histoire
    assert w.draft_post("news", items, [], "") is None and w.redaction.probleme == ""
    assert llm.labels().count("post-news") == 1


def test_a_refused_story_is_not_bought_again_at_the_next_slot(fr, state, clock):
    items = [actu(1), actu(2, "La SNCF change ses billets de train", "Les billets papier disparaissent en janvier.")]
    w, _ = make_writer(fr, state, flux("news", *[versions(POST_FR)] * 3, lu=lecteur((4, 8))))
    assert w.draft_post("news", items, [], "") is None
    w, llm = make_writer(fr, state, flux("tip", versions(POST_FR_2)))
    d = w.draft_post("tip", items, [], "")
    vu = llm.calls[0]["user"]
    assert d.sources == [items[1]] and "DÉJÀ ESSAYÉ ces derniers jours" in vu
    assert f"- {items[0].title}" in vu and vu.count(items[0].title) == 1          # dans le rappel, plus dans la liste
    assert w.draft_post("news", items[:1], [], "") is None and w.redaction.probleme == "aucune actu"
    now = now_local() + timedelta(days=R.ECARTEES_JOURS, hours=1)
    clock(now.hour, now.minute, day=now.day, month=now.month)
    assert w.redaction._ecartees("news") == []


def test_too_thin_for_a_thread_can_still_make_a_post(fr, state):
    w, _ = make_writer(fr, state, flux_fil(fil(), faits=fiche(a_raconter=False)))
    assert w.redaction.fil([actu(1)], ["timely"]) is None
    assert w.redaction._encore_possibles("thread-future", [actu(1)]) == []
    assert w.redaction._encore_possibles("explainer", [actu(1)]) == []
    assert w.redaction._encore_possibles("news", [actu(1)]) == [actu(1)]
    w, _ = make_writer(fr, state, flux("news", *[versions(POST_FR)] * 3, lu=lecteur((4, 8))))
    assert w.draft_post("news", [actu(1)], [], "") is None                        # refusée en post : pour tout le monde
    assert w.redaction._encore_possibles("news", [actu(1)]) == []


def test_an_article_already_told_does_not_come_back_this_week(fr, state):
    dit, neuf = actu(1), actu(2, "Faux conseiller : la règle européenne expliquée", "Un résumé.")
    it = state.new_item("news", [POST_FR], status="published", meta={"sources": [dit.brief()]})
    r = make_writer(fr, state)[0].redaction
    assert r._encore_possibles("tip", [dit, neuf]) == [neuf]
    assert r._encore_possibles("thread-weekly", [dit, neuf]) == [dit, neuf]        # la semaine en revue la reprend
    r.w.regen_item_id = it["id"]                                                  # 🔄 : on refait ce post-là
    assert r._encore_possibles("tip", [dit, neuf]) == [dit, neuf]
    r.w.regen_item_id = None
    state.update_item(it["id"], created_at=iso(now_local() - timedelta(days=R.DEJA_DIT_JOURS, hours=1)))
    assert r._encore_possibles("tip", [dit, neuf]) == [dit, neuf]


def test_the_writer_knows_the_openings_and_endings_already_used(fr, state):
    state.remember_text("news", "Si vous avez un compte chez Free, changez votre mot de passe.\n\nÇa vous rassure ?")
    w, llm = make_writer(fr, state, flux("tip", versions(POST_FR_2)))
    assert w.draft_post("tip", [actu(1)], [], "") is not None
    vu = llm.calls[2]["user"]
    assert "DÉJÀ PRIS par nos derniers posts" in vu and "débuts : « Si vous avez »" in vu
    assert "dernières phrases : « Ça vous rassure ? »" in vu


# ---------------------------------------------------------------------------
# 8. Le fil
# ---------------------------------------------------------------------------
def flux_fil(*jets, choisi=None, lu=None, faits=None, factcheck=None, relu=None) -> dict:
    return {"pick-": choisi or choix(1), "fiche-": faits or fiche(), "thread-": list(jets),
            "correcteur-": relu or correcteur(), "lecteur-": lu or lecteur(),
            "factcheck": factcheck if factcheck is not None else dict(FAITS_OK)}


def test_a_thread_is_read_like_people_read_it(fr, state):
    w, llm = make_writer(fr, state, flux_fil(fil()))
    d = w.redaction.fil([actu(1)], ["timely"])
    assert d is not None and d.kind == "thread" and d.angle == "timely" and d.texts == [propre(t) for t in FIL_FR]
    assert llm.labels() == ["pick-thread-timely", "fiche-thread-timely", "thread-timely", "correcteur-thread-timely",
                            "lecteur-thread-timely", "factcheck"]
    assert textes_recus(llm.calls[3]["user"]) == FIL_FR
    lu = llm.calls[4]["user"]
    assert "POST 1" in lu and "POST 2" in lu and lu.count(propre(FIL_FR[0])) == 2       # seul, puis avec la suite
    assert "THREAD GENRE: timely" in llm.calls[5]["user"]


def test_an_unclear_first_post_is_rewritten(fr, state):
    flou = fil("Un appel, un virement, et tout bascule. On vous explique en 3 posts.", *FIL_FR[1:])
    w, llm = make_writer(fr, state, flux_fil(flou, fil(), lu=lecteur([(5, 7), (8, 7)], [(9, 7), (9, 7)])))
    d = w.redaction.fil([actu(1)], ["timely"])
    assert d is not None and d.texts[0] == propre(FIL_FR[0])
    assert "le premier post" in [c for c in llm.calls if c["label"] == "thread-timely"][1]["user"]


def test_every_post_of_a_thread_is_proofread(fr, state):
    bancal = fil(*FIL_FR[:3], "Si ça vous arrive, on ne sait pas encore si ça vaut en France.")
    w, llm = make_writer(fr, state, flux_fil(bancal, relu=correcteur({"si ça vaut": FIL_FR[3]})))
    d = w.redaction.fil([actu(1)], ["timely"])
    assert d is not None and d.texts == [propre(t) for t in FIL_FR]
    assert [textes_recus(c["user"]) for c in llm.calls if c["label"].startswith("correcteur-")][1] == FIL_FR
    w, llm = make_writer(fr, state, flux_fil(bancal, fil(), relu=correcteur(notes={"si ça vaut": 5})))
    assert w.redaction.fil([actu(2)], ["timely"]).texts == [propre(t) for t in FIL_FR]
    assert "post 4 : le correcteur l'a refusé" in [c for c in llm.calls if c["label"] == "thread-timely"][1]["user"]


@pytest.mark.parametrize("n", [3, 8])
def test_a_thread_has_four_to_seven_posts(fr, state, n):
    trop = fil(*[f"Voici une phrase complète sur les banques, numéro {'a' * (i + 1)}." for i in range(n)])
    w, llm = make_writer(fr, state, flux_fil(trop, trop, trop))
    assert w.redaction.fil([actu(1)], ["timely"]) is None
    assert f"il y a {n} posts, il en faut 4 à 7" in [c for c in llm.calls if c["label"] == "thread-timely"][1]["user"]


@pytest.mark.parametrize("annonce, attendu", [
    ("On vous explique en 9 posts.", "On vous explique en 3 posts."),
    ("On vous explique en neuf posts.", "On vous explique en trois posts."),
    ("Tout est dans les 5 posts qui suivent.", "Tout est dans les 3 posts qui suivent."),
    ("Et cinq autres nouvelles de la semaine, ci-dessous.", "Et trois autres nouvelles de la semaine, ci-dessous."),
    ("Voici quatre autres nouvelles de la semaine.", "Voici trois autres nouvelles de la semaine."),
    ("Il publie 9 posts par jour.", "Il publie 9 posts par jour."),
    ("La règle concerne 27 pays.", "La règle concerne 27 pays."),
])
def test_the_first_post_announces_the_right_number_of_posts(fr, state, annonce, attendu):
    debut = "Les banques devront rembourser les victimes de faux conseillers. "
    assert R.compte_juste([debut + annonce, *FIL_FR[1:]]) == [debut + attendu, *FIL_FR[1:]]


def test_a_thread_without_a_solid_story_leaves_its_place_to_the_next_kind(fr, state):
    reponses = flux_fil(fil())
    reponses = {"pick-thread-method": choix(raison="personne de nommé"), **reponses}
    w, llm = make_writer(fr, state, reponses)
    d = w.redaction.fil([actu(1)], ["method", "timely"])
    assert d is not None and d.angle == "timely" and state.data["lesson_tried"]["genre"] == "method"
    assert llm.labels()[:2] == ["pick-thread-method", "pick-thread-timely"]


def test_the_week_needs_four_solid_stories(fr, state):
    items = [actu(i, f"Une nouvelle de la semaine, sujet {'abcdef'[i]}", "Un résumé.") for i in range(6)]
    w, llm = make_writer(fr, state, flux_fil(fil(), choisi=choix(1, 2, 3)))
    assert w.redaction.fil(items, ["weekly"]) is None and "thread-weekly" not in llm.labels()
    w, llm = make_writer(fr, state, flux_fil(fil(), choisi=choix(1, 2, 3, 4)))
    d = w.redaction.fil(items, ["weekly"])
    assert d is not None and len(d.sources) == 4 and "NOUVELLE 4" in next(
        c for c in llm.calls if c["label"] == "thread-weekly")["user"]


# ---------------------------------------------------------------------------
# 9. La vidéo
# ---------------------------------------------------------------------------
def flux_video(*jets, **kw) -> dict:
    r = flux_fil(**kw)
    r.pop("thread-")
    return {**r, "explainer": list(jets)}


def test_a_video_is_written_and_read_the_same_way(fr, state):
    w, llm = make_writer(fr, state, flux_video(video()))
    d = w.draft_explainer([actu(1)], [], "")
    assert d is not None and d.kind == "explainer" and d.video_plan["lang"] == "fr"
    assert llm.labels() == ["pick-explainer", "fiche-explainer", "explainer", "correcteur-explainer", "lecteur-explainer",
                            "factcheck"]
    assert "Que faire si ça vous arrive\n- Raccrochez tout de suite\n- Appelez votre banque" in llm.calls[5]["user"]
    assert not ANGLAIS.search(re.sub(r"\b(?:fact|steps|compare|quote|text|title|scenes|ending|kind|items|left|right|who|"
                                     r"big)\b", "", llm.calls[2]["system"] + llm.calls[2]["user"]))


def test_every_screen_of_a_video_is_proofread_but_never_a_quote(fr, state):
    script = video(ending="On ne sait pas encore si ça vaut en France.",
                   scenes=[scene("fact", "L'Europe vient de voter une règle pour les victimes de faux conseillers."),
                           scene("steps", "Que faire", items=["Raccrochez, si ça vaut le coup", "Appelez votre banque"]),
                           scene("compare", "Ce qui change", left="Avant : la banque refuse", right="Après : elle paie"),
                           scene("quote", "Les banques vont payer, si ça vaut la peine.", who="Une députée")])
    bon = {"si ça vaut en France": "Beaucoup de banques refusent encore aujourd'hui.", "si ça vaut le coup": "Raccrochez"}
    w, llm = make_writer(fr, state, flux_video(script, relu=correcteur(bon)))
    plan = w.draft_explainer([actu(1)], [], "").video_plan
    assert plan["ending"] == propre("Beaucoup de banques refusent encore aujourd'hui.")
    assert plan["scenes"][1]["items"] == ["Raccrochez", "Appelez votre banque"]
    assert "si ça vaut la peine" in plan["scenes"][3]["text"]                    # les mots exacts de quelqu'un restent
    premiere = next(c for c in llm.calls if c["label"] == "correcteur-explainer")["user"]
    assert "TEXTE 1 : le titre" in premiere and "écran 4, citation" in premiere and "sauf les mots en gros" in premiere
    assert "écran 2, étape 1" in premiere and "écran 3, à gauche" in premiere and "le post qui porte la vidéo" in premiere
    w, llm = make_writer(fr, state, flux_video(script, video(), relu=correcteur(notes={"si ça vaut": 5})))
    assert w.draft_explainer([actu(2)], [], "") is not None
    refus = [c for c in llm.calls if c["label"] == "explainer"][1]["user"]
    assert "écran 2, étape 1 : le correcteur l'a refusé" in refus


def test_a_quote_nobody_understands_stops_the_video(fr, state):
    """Les mots de quelqu'un ne se corrigent pas : si le correcteur doit les changer, il faut une autre citation."""
    script = video(scenes=[scene("fact", "Les banques vont rembourser.", big="15 jours"),
                           scene("quote", "On ne sait pas encore si ça vaut en France.", who="Une députée")])
    w, llm = make_writer(fr, state, flux_video(script, video(), relu=correcteur({"si ça vaut": "Autre chose."})))
    assert w.draft_explainer([actu(1, corps="Les banques auront 15 jours.")], [], "").video_plan["scenes"][0]["kind"] == "fact"
    refus = [c for c in llm.calls if c["label"] == "explainer"][1]["user"]
    assert "écran 2, citation : le correcteur l'a refusé : cette citation ne se comprend pas" in refus
    assert "écran 1 sous « 15 jours » en gros" in next(c for c in llm.calls if c["label"] == "correcteur-explainer")["user"]


@pytest.mark.parametrize("abime, dit", [
    (dict(ending="Votre horoscope sera écrit par une IA."), "un mot ou un sujet interdit"),
    (dict(scenes=[scene("fact", "Une seule scène sur les banques.")]), "il y a 1 écran(s), il en faut"),
    (dict(scenes=[scene("fact", "Les banques vont rendre 4 000 € aux victimes."), scene("fact", "Une règle européenne.")]),
     "n'est pas dans les articles"),
    (dict(scenes=[scene("quote", "Les banques vont payer.", who="Franceinfo"), scene("fact", "Une règle européenne.")]),
     "le nom d'un média"),
])
def test_a_faulty_video_is_never_kept(fr, state, abime, dit):
    w, llm = make_writer(fr, state, flux_video(*[video(**abime)] * 3))
    assert w.draft_explainer([actu(1)], [], "") is None
    assert "factcheck" not in llm.labels()
    assert dit in [c for c in llm.calls if c["label"] == "explainer"][1]["user"]


# ---------------------------------------------------------------------------
# 10. Les refus dits au rédacteur : en français, et tous connus
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("probleme, attendu", [
    ("chiffre absent des sources (250 000 € : devise différente des sources)", "garde la leur, sans convertir"),
    ("chiffre absent des sources (3 billions : faux ami)", "se dit « un milliard » en français"),
    ("post 2 : trop long (300 > 280)", "post 2 : trop long : 300 caractères, le maximum est 280"),
    ("scène 2, côté droit : hors ligne éditoriale (vin)", "scène 2, côté droit : un mot ou un sujet interdit (vin)"),
    ("scène 1, étape 2 : trop technique (API)", "scène 1, étape 2 : un mot de spécialiste (API)"),
    ("ne tient pas à l'écran (titre)", "un texte est trop long pour l'écran (titre)"),
    ("même fin qu'un post récent (étonnant)", "un post récent finit par la même phrase (« étonnant »)"),
    ("vérification factuelle : faux" + wmod.PROBLEM_SEP + "trop technique : un mot", "Et aussi : le relecteur bute"),
    ("", "refusé par les contrôles"),
])
def test_refusals_are_translated_for_the_writer(probleme, attendu):
    assert attendu in R.retour_fr(probleme)


def test_dates_are_in_french(clock):
    clock(10, 0, day=22, month=12)
    assert R.date_fr() == "mardi 22 décembre 2026"
    assert [R.age_fr(h) for h in (None, 0.4, 5, 60)] == ["date inconnue", "il y a moins d'une heure", "il y a 5 h",
                                                         "il y a 2 jours"]


def test_the_english_account_never_goes_through_here(settings, state):
    w, _ = make_writer(settings, state)
    assert w.redaction is None


def test_the_benchmark_keeps_what_the_owner_refused():
    """tests/etalon_fr.py le relance avec le vrai Claude : les posts qu'il ne comprenait pas, les phrases bancales."""
    from tests.etalon_fr import textes
    groupes = textes()
    assert len(groupes["incompris"]) == 34 and len(groupes["bancals"]) == 10 and len(groupes["bons"]) == 15
    assert any("On ne sait pas encore si ça vaut en France." in t for t in groupes["bancals"])
    assert set(_modeles(C.POST, "DES POSTS COMME IL FAUT")) <= set(groupes["bons"])
