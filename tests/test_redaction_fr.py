"""L'écriture directe en français (21/12/2026 ; le propriétaire : « on ne comprend rien aux posts, on dirait
des devinettes, il faut faire les posts en français directement et pas traduire depuis l'anglais »).
Ce qui est verrouillé ici : des consignes en français ; un rédacteur qui n'a que la fiche, jamais l'article
anglais ; un lecteur qui n'a que le post ; rien de flou, de faux ou d'interdit ne part. Aucun appel réseau."""
from __future__ import annotations

import re

import pytest

from bot import consignes_fr as C
from bot import filters, french
from bot import redaction_fr as R
from bot import writer as wmod
from bot.utils import iso, now_local
from tests.fr_flow import (FAITS_OK, FIL_FR, POST_FR, POST_FR_2, POST_FR_3, actu, choix, fiche, fil, flux, lecteur,
                           versions, video)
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
TOUTES = {**ECRIRE, "FICHE": C.FICHE, "LECTEUR": C.LECTEUR, "SONDAGE": C.SONDAGE, **C.BESOINS, **C.GENRES}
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
    for regle in ("Commencer par un mystère", "Finir par une formule", "Des phrases entières", "jamais le nom du journal",
                  "Mettre un lien, un nom de site, un hashtag, une @mention", "On ne dit jamais au lecteur qu'il gagnera"):
        assert regle in texte, regle


def _exemples(marque: str) -> list[str]:
    return [m.group(1).strip() for m in re.finditer(rf"^{marque} : « (.*?) »$", C.EXEMPLES, re.S | re.M)]


def test_the_examples_to_follow_pass_our_own_checks(fr):
    bons, mauvais = _exemples("OUI"), _exemples("NON")
    assert len(bons) == len(mauvais) == 4
    for texte in bons:
        assert filters.publish_problem(propre(texte), max_len=R.POST_MAX_FR, plain=True, french_text=True) is None, texte
        assert not texte.endswith("?") and "→" not in texte


# ---------------------------------------------------------------------------
# 2. Un post : l'ordre du travail, et ce que chacun voit
# ---------------------------------------------------------------------------
def test_a_post_from_the_story_to_the_check(fr, state):
    articles = [actu(1, corps="Le Parlement européen a voté la règle ce mercredi. Beaucoup de banques refusent.")]
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR, POST_FR_2, POST_FR_3),
                                         lu=lecteur([(9, 6), (10, 8), (9, 7)])))
    d = w.draft_post("news", articles, [], "")
    assert d is not None and d.texts == [propre(POST_FR_2)]                    # la plus claire et la plus lue
    assert d.hook == "GENS" and d.sources == articles and d.visual.target == articles[0].url
    assert "clarté 10/10" in d.reason and "envie 8/10" in d.reason
    assert llm.labels() == ["pick-news", "fiche-news", "post-news", "lecteur-news", "factcheck"]
    choisir, faits, ecrire, lire, verifier = llm.calls
    assert choisir["system"].startswith("Tu es rédacteur en chef") and "L'HISTOIRE DU JOUR" in choisir["user"]
    assert "Le Parlement européen a voté la règle ce mercredi" in faits["user"]
    # Le rédacteur n'a que la fiche ; le lecteur n'a que les posts.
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
# 3. Rien de flou ne part
# ---------------------------------------------------------------------------
def test_an_unclear_post_is_rewritten_with_what_stopped_the_reader(fr, state):
    w, llm = make_writer(fr, state, flux("news", versions(POST_FR), versions(POST_FR_2),
                                         lu=lecteur((6, 7), (9, 7), bloque="« faux conseiller » : de quoi ?")))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d is not None and d.texts == [propre(POST_FR_2)]
    reprise = llm.calls[4]
    assert reprise["label"] == "post-news" and "TON PREMIER JET A ÉTÉ REFUSÉ" in reprise["user"]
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
@pytest.mark.parametrize("etape", ["pick-", "fiche-", "post-news", "lecteur-", "factcheck"])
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


QUESTION = "Les banques devront rembourser les victimes de faux conseillers. Ça vous rassure ?"


def test_a_poll_takes_the_place_of_the_photo(fr, state):
    w, llm = make_writer(fr, state, flux("news", versions(QUESTION, sondage=["Oui, un peu", "Pas du tout"])))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.poll == {"options": ["Oui, un peu", "Pas du tout"], "duration_minutes": R.POLL_DURATION_MIN}
    assert d.visual is None and "SONDAGE (permis aujourd'hui" in llm.calls[2]["user"]


def test_no_poll_without_a_question_nor_with_a_forbidden_answer(fr, state):
    w, _ = make_writer(fr, state, flux("news", versions(POST_FR_2, sondage=["Oui", "Non"])))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d.poll is None and d.visual is not None
    w, _ = make_writer(fr, state, flux("news", versions(QUESTION, sondage=["Oui", "Une bière et on verra"])))
    d = w.draft_post("news", [actu(1)], [], "")
    assert d is not None and d.poll is None


def test_questions_and_polls_are_rationed(fr, state):
    r = make_writer(fr, state)[0].redaction
    assert "SONDAGE (permis aujourd'hui" in r._derniere_ligne("news")
    assert "Pas de sondage cette fois" in r._derniere_ligne("reactive")
    state.data["poll_dates"] = [iso(now_local())] * R.SONDAGES_SEMAINE
    assert "Pas de sondage cette fois" in r._derniere_ligne("news")
    state.data["poll_dates"] = []
    state.remember_text("news", "Un post qui demande un avis. Vous en pensez quoi ?")
    assert "Pas de question à la fin cette fois" in r._derniere_ligne("news")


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


def test_breaking_news_dropped_only_when_the_story_is_the_problem(fr, state):
    reponses = flux("reactive", versions(POST_FR_2))
    reponses["lecteur-"] = lambda *a: None                                       # Claude en panne
    w, _ = make_writer(fr, state, reponses)
    assert w.draft_reactive([actu(1)], [], "") is None and w.reactive_dropped() == []


# ---------------------------------------------------------------------------
# 8. Le fil
# ---------------------------------------------------------------------------
def flux_fil(*jets, choisi=None, lu=None, faits=None, factcheck=None) -> dict:
    return {"pick-": choisi or choix(1), "fiche-": faits or fiche(), "thread-": list(jets), "lecteur-": lu or lecteur(),
            "factcheck": factcheck if factcheck is not None else dict(FAITS_OK)}


def test_a_thread_is_read_like_people_read_it(fr, state):
    w, llm = make_writer(fr, state, flux_fil(fil()))
    d = w.redaction.fil([actu(1)], ["timely"])
    assert d is not None and d.kind == "thread" and d.angle == "timely" and d.texts == [propre(t) for t in FIL_FR]
    assert llm.labels() == ["pick-thread-timely", "fiche-thread-timely", "thread-timely", "lecteur-thread-timely",
                            "factcheck"]
    lu = llm.calls[3]["user"]
    assert "POST 1" in lu and "POST 2" in lu and lu.count(propre(FIL_FR[0])) == 2       # seul, puis avec la suite
    assert "THREAD GENRE: timely" in llm.calls[4]["user"]


def test_an_unclear_first_post_is_rewritten(fr, state):
    flou = fil("Un appel, un virement, et tout bascule. On vous explique en 3 posts.", *FIL_FR[1:])
    w, llm = make_writer(fr, state, flux_fil(flou, fil(), lu=lecteur([(5, 7), (8, 7)], [(9, 7), (9, 7)])))
    d = w.redaction.fil([actu(1)], ["timely"])
    assert d is not None and d.texts[0] == propre(FIL_FR[0])
    assert "le premier post" in [c for c in llm.calls if c["label"] == "thread-timely"][1]["user"]


@pytest.mark.parametrize("n", [3, 8])
def test_a_thread_has_four_to_seven_posts(fr, state, n):
    trop = fil(*[f"Voici une phrase complète sur les banques, numéro {'a' * (i + 1)}." for i in range(n)])
    w, llm = make_writer(fr, state, flux_fil(trop, trop, trop))
    assert w.redaction.fil([actu(1)], ["timely"]) is None
    assert f"il y a {n} posts, il en faut 4 à 7" in [c for c in llm.calls if c["label"] == "thread-timely"][1]["user"]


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
    assert llm.labels() == ["pick-explainer", "fiche-explainer", "explainer", "lecteur-explainer", "factcheck"]
    assert "Que faire si ça vous arrive\n- Raccrochez tout de suite\n- Appelez votre banque" in llm.calls[4]["user"]
    assert not ANGLAIS.search(re.sub(r"\b(?:fact|steps|compare|quote|text|title|scenes|ending|kind|items|left|right|who|"
                                     r"big)\b", "", llm.calls[2]["system"] + llm.calls[2]["user"]))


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
