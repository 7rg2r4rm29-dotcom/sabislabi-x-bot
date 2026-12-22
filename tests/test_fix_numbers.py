"""Les chiffres d'un post en français (writer.ungrounded_number(…, french_text=True)) : chaque
source lue dans sa langue, nombres en lettres et abréviations, deux chiffres jamais fondus en un,
la devise de la source, l'heure à la française ; et les écrans d'une vidéo gardés à part pour le
relecteur. Le compte en anglais ne change pas d'un résultat. Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import filters, french, sources
from bot import writer as wmod
from bot.models import NewsItem
from bot.utils import now_local
from tests.fr_flow import choix, fiche, flux, correcteur, lecteur, versions
from tests.test_writer import FC_OK, explainer_flow, explainer_resp, items, make_writer, scene  # noqa: F401

NB, NNB, THIN = " ", " ", " "


@pytest.fixture(autouse=True)
def _frozen(clock):           # 15/10/2026 : « l'année en cours » = 2026
    return clock


@pytest.fixture
def fr(settings):
    settings.post_language = "fr"
    return settings


def item(title: str, summary: str = "", body: str = "") -> NewsItem:
    return NewsItem(id="1", title=title, summary=summary, url="https://e.fr/a", source="X", published=now_local(),
                    body=body)


def fr_check(post: str, *srcs, notes=None):
    return wmod.ungrounded_number(post, [item(*s) if isinstance(s, tuple) else item(s) for s in srcs], notes,
                                  french_text=True)


# ---------------------------------------------------------------------------
# TÂCHE 1 — une source française se lit à la française, jamais par morceaux
# ---------------------------------------------------------------------------
FR_SOURCE = sources.strip_html(
    "<p>Elle gagne 3&nbsp;500&nbsp;euros par mois et compte 250&#8239;000 abonnés. Prix&nbsp;: 9,99&nbsp;€. "
    "Hausse de 12,5&nbsp;%. 1,5 million de vues.</p>")


@pytest.mark.parametrize("post", ["Elle gagne 500 euros par mois.", "Elle compte 250 abonnés.", "Prix : 99 €.",
                                  "Hausse de 5 %.", "5 millions de vues.", "Prix : 9 €, 12 %."])
def test_a_piece_of_a_french_number_is_not_given_by_the_source(post):
    assert fr_check(post, FR_SOURCE) is not None


@pytest.mark.parametrize("post", ["Elle gagne 3 500 euros par mois.", f"Elle compte 250{NB}000 abonnés.",
                                  "Prix : 9,99 €.", "Hausse de 12,5 %.", "1,5 million de vues.",
                                  f"3{NNB}500 € par mois, 250 000 abonnés."])
def test_the_whole_french_number_is_given_by_the_source(post):
    assert fr_check(post, FR_SOURCE) is None


def test_english_sources_keep_their_own_way_of_writing_numbers():
    en = "The app made $3,500 a month and has 1.5 million users. It costs $9.99, up 12.5% since 2025."
    for post in ("Elle rapporte 3 500 $ par mois.", "1,5 million d'utilisateurs.", "Elle coûte 9,99 $.",
                 "Hausse de 12,5 %."):
        assert fr_check(post, en) is None, post
    for post in ("Elle rapporte 500 $ par mois.", "5 millions d'utilisateurs.", "Elle coûte 99 $.", "Hausse de 5 %."):
        assert fr_check(post, en) is not None, post


def test_a_french_source_can_quote_an_english_figure():
    src = "Le lycéen a gagné $250,000 avec son appli, et elle compte 1.5 million d'utilisateurs."
    assert fr_check("Il a gagné 250 000 $ avec son appli.", src) is None
    assert fr_check("1,5 million d'utilisateurs.", src) is None
    assert fr_check("Il a gagné 25 000 $.", src) == "25 000 $"


def test_each_source_is_read_in_its_own_language():
    fr_item = item("Elle gagne 3 500 euros par mois", "avec une appli créée grâce à l'IA")
    en_item = item("The iPhone 17 with 256GB of storage costs $969", "and it ships in 2026")
    srcs = [fr_item, en_item]
    assert wmod.ungrounded_number("L'iPhone 17 coûte 969 $, elle gagne 3 500 €.", srcs, french_text=True) is None
    assert wmod.ungrounded_number("Elle gagne 500 €.", srcs, french_text=True) == "500 €"
    assert wmod._looks_french("Elle gagne 3 500 euros par mois avec une appli") is True
    assert wmod._looks_french("The iPhone 17 with 256GB of storage costs $969") is False
    assert wmod._looks_french("GTA 6 : 1,5 million") is None


def test_a_source_whose_language_cannot_be_told_never_credits_a_piece():
    src = "GTA 6 : 3 500 précommandes, 9,99"          # aucun mot pour deviner la langue
    assert fr_check("3 500 précommandes.", src) is None
    assert fr_check("500 précommandes.", src) is not None
    assert fr_check("99 précommandes.", src) is not None


def test_notes_are_read_in_their_language_too():
    assert fr_check("Je l'ai testé pendant 14 jours.", notes=["J'ai testé l'appli pendant 14 jours"]) is None
    assert fr_check("Il gagne 500 € par mois.", notes=["Il gagne 3 500 € par mois avec son appli"]) == "500 €"


# ---------------------------------------------------------------------------
# TÂCHE 2 — nombres en lettres, abréviations, faux amis
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("words, digits", [
    ("dix-sept ans", "17 ans"), ("vingt et un jours", "21 jours"), ("soixante et onze", "71"),
    ("soixante-dix-sept", "77"), ("quatre-vingts", "80"), ("quatre-vingt-dix-neuf", "99"),
    ("deux cents salariés", "200 salariés"), ("trois cent mille", "300000"), ("mille euros", "1000 euros"),
    ("mille deux cents", "1200"), ("cent vingt mille abonnés", "120000 abonnés"), ("seize mille", "16000"),
    ("deux mille vingt-six", "2026"), ("vingt-cinq millions de vues", "25 million de vues"),
    ("un million et demi d'abonnés", "1.5 million d'abonnés"), ("treize millions", "13 million"),
    ("vingt-cinq pour cent", "25 %"), ("25 pour cent", "25 %"),
])
def test_french_number_words(words, digits):
    assert french.numbers_to_english(words) == digits


@pytest.mark.parametrize("text, english", [
    ("12 M€", "€12 million"), ("1,2 Md€", "€1.2 billion"), ("50 k€", "€50 thousand"), ("2 M$", "$2 million"),
    ("250 k$", "$250 thousand"), ("3 Md$", "$3 billion"), ("3 Mds€", "€3 billion"),
    ("1,5 M d'utilisateurs", "1.5 million d'utilisateurs"), ("x10", "10x"), ("×10.", "10x."),
    ("12 millions €", "€12 million"), ("12 mille", "12 thousand"),
    # pas des abréviations de nombre
    ("5 km", "5 km"), ("12 Mo", "12 Mo"), ("plus d'un million", "plus d'un million"), ("un robot", "un robot"),
    ("deux trois", "deux trois"),
])
def test_french_shorthand(text, english):
    assert french.numbers_to_english(text) == english


def test_number_words_are_understood_in_the_sources():
    src = ("À dix-sept ans, il gagne mille euros par mois avec une appli créée grâce à ChatGPT",
           "Il a mis vingt minutes à la créer. Deux cent mille utilisateurs. Deux cents salariés, treize millions "
           "de vues, vingt-cinq millions de joueurs.")
    ok = ("À 17 ans, il gagne 1 000 € par mois.", "20 minutes suffisent.", "200 000 personnes s'en servent.",
          "200 salariés.", "13 millions de vues.", "25 millions de joueurs.")
    for post in ok:
        assert fr_check(post, src) is None, post
    assert fr_check("À 16 ans, il gagne 1 000 € par mois.", src) == "16"
    assert fr_check("100 000 utilisateurs.", src) == "100 000"
    assert fr_check("5 millions de joueurs.", src) == "5 millions"


def test_number_words_are_understood_in_the_post():
    assert fr_check("Vingt-cinq millions de joueurs y jouent.", "The game has 25 million players.") is None
    assert fr_check("Vingt-cinq millions de joueurs y jouent.", "The game has 5 million players.") \
        == "Vingt-cinq millions"
    assert fr_check("Trois cent mille dollars.", "He made $300,000 with the app.") is None
    assert fr_check("Cent mille dollars.", "He made $300,000 with the app.") == "Cent mille dollars"
    assert fr_check("Cent vingt mille abonnés.", "It has 120,000 followers.") is None
    assert fr_check("Un million et demi d'abonnés.", "It has 1.5 million followers.") is None
    assert fr_check("Un million d'abonnés.", "It has 1.5 million followers.") == "Un million"
    assert fr_check("Plus d'un million d'abonnés.", "It has 1.2 million followers.") is None   # pas précis
    assert fr_check("Il a dix-sept ans.", "He is 17.") is None
    assert fr_check("Il a seize ans.", "He is 17.") == "seize"
    assert fr_check("Trois robots, six bras.", "A robot.") is None                             # petits nombres


def test_french_shorthand_amounts_are_checked():
    src = "Teen made $250,000 with an AI app. The app has 3 billion views and 1.5 million users. It is 10x faster."
    for post in ("Il a gagné 250 k$.", "1,5 M d'utilisateurs.", "Elle va x10 plus vite.", "3 milliards de vues."):
        assert fr_check(post, src) is None, post
    assert fr_check("Il a gagné 2 M$.", src) == "2 M$"
    assert fr_check("Il gagne 5 k€ par mois.", src) == "5 k€"
    assert fr_check("Ses revenus ont fait x20.", src) == "x20"
    # la source donne 3 milliards de vues, jamais une somme de 3 milliards : refusé (une audience n'est
    # jamais une somme d'argent, troisième relecture)
    assert fr_check("3 Md$ de revenus.", src) == "3 Md$"
    assert fr_check("3 Md€ de revenus.", src) is not None           # la source ne parle que de dollars
    euro = "Une levée de 12 M€, puis 1,2 Md€ et une aide de 50 k€."
    for post in ("Elle lève 12 millions d'euros.", "Puis 1,2 milliard d'euros.", "Une aide de 50 000 €.",
                 "Elle lève 12 M€.", "Puis 1,2 Md€."):
        assert fr_check(post, euro) is None, post
    assert fr_check("Elle lève 15 M€.", euro) == "15 M€"


def test_billion_is_a_false_friend_in_a_french_post():
    src = "Teen made $3 billion with an AI app. It raised $1.2 billion."
    for post in ("3 billions de dollars.", "Elle a levé 1,2 billion de dollars.", "Trois billions de vues."):
        got = fr_check(post, src)
        assert got is not None and got.endswith(": faux ami"), post
    assert fr_check("3 milliards de dollars.", src) is None
    assert fr_check("Les billions de cellules du corps.", src) is None          # pas de chiffre devant
    fb = wmod._feedback_en(f"chiffre absent des sources ({fr_check('3 billions de dollars.', src)})")
    assert "milliard" in fb and "3 billions" in fb


# ---------------------------------------------------------------------------
# TÂCHE 3 — deux chiffres côte à côte ne font pas un seul nombre
# ---------------------------------------------------------------------------
def test_a_model_number_followed_by_a_size_is_two_numbers():
    src = "The iPhone 17 with 256GB of storage costs $969."
    assert fr_check("L'iPhone 17 256 Go coûte 969 $.", src) is None
    # devant une devise, c'est un seul chiffre (« 2 449 $ » : 2 449 dollars)
    assert fr_check("La Switch 2 449 $, c'est cher ?", "The Switch 2 costs $449.") == "2 449 $"
    assert fr_check("La PlayStation 5 499 $.", "The PlayStation 5 now costs $499.") == "5 499 $"
    # chaque morceau doit venir de la source, et un millier rond reste un seul chiffre
    assert fr_check("L'iPhone 17 512 Go coûte 969 $.", src) == "17 512"
    assert fr_check("Il a gagné 17 000 $.", "He is 17. He made $969.") == "17 000 $"


@pytest.mark.parametrize("post", ["Le robot trie les colis 24h/24.", "Le robot trie les colis 24 h/24.",
                                  "Il travaille 24 heures sur 24, 7 jours sur 7.", "Ouvert 7j/7.", "Il tourne 24/7."])
def test_round_the_clock_is_not_a_figure(post):
    assert fr_check(post, "This warehouse robot works around the clock in the warehouse.") is None


def test_quinze_jours_means_two_weeks():
    assert fr_check("Elle arrive dans quinze jours.", "It ships in two weeks.") is None
    assert fr_check("Elle arrive dans 15 jours.", "It ships in two weeks.") == "15"
    assert fr_check("Elle arrive dans seize jours.", "It ships in two weeks.") == "seize"


def test_french_clock_times_match_the_source_s_time():
    assert fr_check("Ça commence lundi à 19 h.", "The keynote starts Monday at 7 p.m. Paris time.") is None
    assert fr_check("À 14 h 30, la mise à jour arrive.", "The update arrives at 2:30 pm.") is None
    assert fr_check("Rendez-vous à 17 h 30.", "The update arrives at 5:30 pm.") is None
    assert fr_check("Rendez-vous à 17h30.", "La mise à jour arrive à 17 h 30.") is None
    assert fr_check("Rendez-vous à 17:30.", "The update arrives at 5:30 pm.") is None
    assert fr_check("À 21 heures, tout change.", "It starts at 9 pm.") is None
    assert fr_check("En 2 h 30, l'IA a tout écrit.", "The AI wrote it all in 2.5 hours.") is None
    # la mauvaise heure reste refusée
    assert fr_check("Rendez-vous à 18 h 30.", "The update arrives at 5:30 pm.") is not None
    assert fr_check("Ça commence à 20 h.", "The keynote starts Monday at 7 p.m.") is not None


def test_video_screens_are_never_fused_into_one_number():
    src = [item("A teen built an app on an iPhone 17 in 300 hours", "He made $250,000 with it, he says.")]
    plan = {"title": "Comment un ado a fait une appli ?", "ending": "Vous essaieriez ?",
            "scenes": [{"kind": "steps", "text": "Sa méthode", "big": "",
                        "items": ["Il a tout fait sur son iPhone 17", "300 heures de travail, d'après lui"],
                        "left": "", "right": "", "who": ""},
                       {"kind": "fact", "big": "17", "text": "250 000 dollars gagnés avec une appli",
                        "items": [], "left": "", "right": "", "who": ""}]}
    joined = " \n ".join(t.replace("\n", " \n ") for t in wmod.Writer._screen_texts(plan) + ["Le post."])
    assert wmod.ungrounded_number(joined, src, french_text=True) is None
    assert "17300" not in french.numbers_to_english(joined) and "17250000" not in french.numbers_to_english(joined)


def _video_flow(scripts, **notes) -> dict:
    """La vidéo du compte en français : choix, fiche, script (autant d'essais que donnés), lecteur, relecteur."""
    return {"pick-": choix(1), "fiche-": fiche(**notes), "explainer": list(scripts), "correcteur-": correcteur(), "lecteur-": lecteur(),
            "factcheck": dict(FC_OK)}


class TestFrenchVideoFigures:
    def test_iphone_17_then_300_hours_is_accepted(self, fr, state):
        story = [NewsItem(id="1", title="A teen built a hit app on his iPhone 17 in 300 hours",
                          summary="He made $250,000 with it, he says.", url="https://e.com/a", source="X",
                          published=now_local())]
        script = explainer_resp(
            title="Comment un ado a créé une appli ?",
            scenes=[scene("steps", "Sa méthode", items=["Il a tout fait sur son iPhone 17",
                                                        "300 heures de travail, d'après lui"]),
                    scene("fact", "250 000 dollars gagnés avec son appli, d'après lui.", big="17")],
            ending="Vous essaieriez ?",
            text="Un ado a créé une appli sur son iPhone et dit avoir gagné 250 000 $.")
        w, llm = make_writer(fr, state, _video_flow([script]))
        d = w.draft_explainer(story, [], "")
        assert d is not None, w.redaction.probleme
        assert llm.labels() == ["pick-explainer", "fiche-explainer", "explainer", "correcteur-explainer",
                                "lecteur-explainer", "factcheck"]

    def test_a_euro_slip_in_a_video_is_refused(self, fr, state):
        story = [NewsItem(id="1", title="A teen made $250,000 with an AI app", summary="He is 17.",
                          url="https://e.com/a", source="X", published=now_local())]
        script = explainer_resp(
            title="Comment un ado a gagné autant ?",
            scenes=[scene("fact", "Il a gagné 250 000 euros avec son appli.", big="17 ans"),
                    scene("steps", "Sa méthode", items=["Une idée simple", "Une appli faite avec l'IA"])],
            ending="Vous essaieriez ?", text="Un ado de 17 ans a gagné 250 000 $ avec une appli faite avec l'IA.")
        w, llm = make_writer(fr, state, _video_flow([script] * 3))
        assert w.draft_explainer(story, [], "") is None
        assert "lecteur-explainer" not in llm.labels() and "factcheck" not in llm.labels()
        reprise = [c for c in llm.calls if c["label"] == "explainer"][1]["user"]
        assert "n'est pas dans cette monnaie dans les articles : garde la leur, sans convertir" in reprise


# ---------------------------------------------------------------------------
# TÂCHE 4 — la devise de la source
# ---------------------------------------------------------------------------
def test_the_currency_must_be_the_source_s():
    src = "Teen made $250,000 with an AI app"
    for post in ("Il a gagné 250 000 €.", "Il a gagné 250 000 euros.", "Il a gagné 250 000 £."):
        got = fr_check(post, src)
        assert got is not None and got.endswith(": devise différente des sources"), post
    for post in ("Il a gagné 250 000 $.", "Il a gagné 250 000 dollars.", "Il a gagné 250 000 de plus."):
        assert fr_check(post, src) is None, post
    assert fr_check("Elle a levé 1,2 milliard d'euros.", "It raised $1.2 billion") is not None
    assert fr_check("Elle a levé 1,2 milliard de dollars.", "It raised $1.2 billion") is None
    assert fr_check("Elle a levé 1,2 milliard de dollars.", "Elle a levé 1,2 milliard d'euros cette année") \
        is not None


def test_euro_and_pound_sources():
    assert fr_check("Il gagne 3 500 € par mois.", "Il gagne 3 500 euros par mois avec son appli") is None
    assert fr_check("Il gagne 3 500 $ par mois.", "Il gagne 3 500 euros par mois avec son appli") is not None
    assert fr_check("Il coûte 499 £.", "It costs £499 in the UK") is None
    assert fr_check("Il coûte 499 €.", "It costs £499 in the UK") is not None
    assert fr_check("Il coûte 499 €.", "It costs 499 in the UK") is None          # aucune devise dans la source


def test_a_source_with_both_currencies():
    src = "He made $250,000 (about 230,000 euros) with the app"
    assert fr_check("Il a gagné 250 000 $.", src) is None
    assert fr_check("Il a gagné 230 000 €.", src) is None
    assert fr_check("Il a gagné 250 000 €.", src) is not None
    assert fr_check("Il a gagné 230 000 $.", src) is not None


def test_a_currency_named_in_words_by_the_source():
    assert fr_check("Il a gagné 5 000 $.", "He made five thousand dollars with it") is None
    assert fr_check("Une entreprise à 1 milliard de dollars.", "a 1 billion-dollar company") is None
    assert fr_check("250 000 $.", "He made USD 250,000") is None


def test_the_currency_message_for_the_writer():
    fb = wmod._feedback_en("chiffre absent des sources (250 000 € : devise différente des sources)")
    assert fb.startswith("the amount 250 000 € is not in that currency") and "never convert" in fb
    fb = wmod._feedback_en("tweet 2 : chiffre absent des sources (250 000 € : devise différente des sources)")
    assert fb.startswith("tweet 2 was rejected: the amount 250 000 €")


def test_a_euro_slip_in_a_post_is_refused_end_to_end(fr, state):
    story = [NewsItem(id="1", title="A teen made $250,000 with an AI app", summary="He is 17.",
                      url="https://e.com/a", source="X", published=now_local())]
    bad = versions("À 17 ans, il a gagné 250 000 € avec une appli créée grâce à l'IA.\nVous auriez osé ?")
    good = versions("À 17 ans, il a gagné 250 000 $ avec une appli créée grâce à l'IA.\nVous auriez osé ?")
    w, llm = make_writer(fr, state, flux("news", bad, good, factcheck=dict(FC_OK)))
    d = w.draft_post("news", story, [], "")
    assert d is not None and "250 000 $" in d.texts[0]
    reprise = [c for c in llm.calls if c["label"] == "post-news"][1]["user"]
    assert "le montant 250 000 €" in reprise and "garde la leur, sans convertir" in reprise


# ---------------------------------------------------------------------------
# TÂCHE 5 — « cette année-là », espaces fines, chiffre cité tel qu'écrit
# ---------------------------------------------------------------------------
def test_that_year_is_not_this_year():
    assert fr_check("En 2026, il a gagné 250 000 $.",
                    "En 2019, il lance son appli. Cette année-là, il gagne 250 000 dollars.") == "2026"
    assert fr_check("En 2026, il a gagné 250 000 $.", "Il gagne 250 000 dollars cette année avec son appli.") is None


@pytest.mark.parametrize("space", [" ", NB, NNB, THIN, " ", " ", " "])
def test_any_thin_space_is_a_thousands_separator(space):
    assert fr_check(f"Il a gagné 250{space}000 $ en 6 mois.", "Teen made $250,000 with an AI app") is None
    text = f"250{space}000 $ en 6 mois, 3{space}000{space}000 d'abonnés, 12{space}000 vidéos, 1{space}500 clients."
    assert filters.publish_problem(text, allow_numbers=4, french_text=True) is None


def test_the_refused_figure_is_shown_as_the_writer_wrote_it():
    src = "Teen made $250,000 with an AI app. The app has 3 billion views."
    assert fr_check("Il a gagné 300 000 $.", src) == "300 000 $"
    assert fr_check("Deux milliards de vues.", src) == "Deux milliards"
    assert fr_check("Il a gagné 300 000 dollars.", src) == "300 000 dollars"
    assert fr_check("Elle lève 12 M€.", src) == "12 M€"
    fb = wmod._feedback_en("chiffre absent des sources (300 000 $)")
    assert fb.startswith("the figure 300 000 $ is not in the stories you cite")
    assert "written exactly as they give them" not in fb and "same value and currency" in fb


# ---------------------------------------------------------------------------
# TÂCHE 6 — les morceaux d'un écran restent à part pour le relecteur
# ---------------------------------------------------------------------------
def test_screen_texts_keep_each_piece_apart():
    plan = {"title": "Comment a-t-il fait ?", "ending": "Vous essaieriez ?",
            "scenes": [{"kind": "fact", "big": "13 jours", "text": "Anis Ayari a codé son appli seul."},
                       {"kind": "steps", "text": "Sa méthode", "items": ["16 lignes de code", "Un employé l'aide"]},
                       {"kind": "compare", "text": "Avant, après", "left": "3 semaines", "right": "2 jours"},
                       {"kind": "quote", "text": "C'était fou.", "who": "Anis Ayari"},
                       {"kind": "fact", "big": "", "text": "Un texte seul."},
                       {"kind": "fact", "big": "SEUL", "text": ""}]}
    texts = wmod.Writer._screen_texts(plan)
    assert texts == ["Comment a-t-il fait ?",
                     "13 jours — Anis Ayari a codé son appli seul.",
                     "Sa méthode\n- 16 lignes de code\n- Un employé l'aide",
                     "Avant, après\n- 3 semaines\n- 2 jours",
                     "\"C'était fou.\" — Anis Ayari",
                     "Un texte seul.",
                     "SEUL",
                     "Vous essaieriez ?"]
    assert not any("13 jours Anis" in t or "16 lignes Un" in t for t in texts)


def test_the_reviewer_sees_the_label_apart_from_the_sentence(fr, state):
    story = [NewsItem(id="1", title="Anis Ayari a codé son appli en 13 jours, avec 16 lignes d'instructions",
                      summary="Un employé de sa boîte l'a aidé.", url="https://e.fr/a", source="X",
                      published=now_local())]
    script = explainer_resp(
        title="Comment a-t-il codé son appli ?",
        scenes=[scene("fact", "Anis Ayari a codé son appli tout seul.", big="13 jours"),
                scene("steps", "Sa méthode", items=["16 lignes d'instructions", "Un employé l'a aidé"])],
        ending="Vous essaieriez ?", text="Une appli faite seul, en deux semaines à peine : voici comment il s'y est pris.")
    w, llm = make_writer(fr, state, _video_flow([script]))
    assert w.draft_explainer(story, [], "") is not None, w.redaction.probleme
    fc = next(c for c in llm.calls if c["label"] == "factcheck")["user"]
    assert "13 jours — Anis Ayari a codé son appli tout seul." in fc
    assert "Sa méthode\n- 16 lignes d'instructions\n- Un employé l'a aidé" in fc
    assert "13 jours Anis" not in fc and "16 lignes d'instructions Un" not in fc


def test_line_breaks_never_join_numbers():
    src = "It took 17 days and 300 hours."
    assert fr_check("Il a fallu 17 \n 300 heures.", src) is None
    assert fr_check("Il a fallu 17\n300 heures.", src) is None
    assert french.join_thousands("17\n300") == "17\n300"


# ---------------------------------------------------------------------------
# Le compte en anglais : mêmes résultats qu'avant (valeurs relevées avec le code d'avant)
# ---------------------------------------------------------------------------
ENGLISH_BEFORE = [
    ("Teen made $250,000 with an AI app.", "Teen made $250,000 with an AI app", None),
    ("He made $300,000.", "Teen made $250,000 with an AI app", "$300,000"),
    ("3 billion views.", "The app has 3 billion views", None),
    ("3bn views.", "The app has 3 billion views", None),
    ("2 billion views.", "The app has 3 billion views", "2 billion"),
    ("1.5 million users.", "1.5 million users", None),
    ("5 million users.", "1.5 million users", "5 million"),
    ("It grew 25% in 6 months.", "It grew 25% in 6 months", None),
    ("It grew 35%.", "It grew 25% in 6 months", "35%"),
    ("It costs $969.", "The iPhone 17 with 256GB of storage costs $969.", None),
    ("The iPhone 17 256GB costs $969.", "The iPhone 17 with 256GB of storage costs $969.", None),
    ("It runs 24/7.", "The robot works around the clock", None),
    ("It starts at 7 p.m.", "The keynote starts at 7 p.m.", None),
    ("It starts at 5:30 pm.", "It starts at 5:30 pm.", None),
    ("It starts at 19:00.", "It starts at 7 p.m.", "19"),
    ("$5m raised.", "They raised $5 million", None),
    ("$2M raised.", "They raised $250,000", "$2M"),
    ("10x faster.", "It is ten times faster", None),
    ("10x faster.", "It is 10x faster", None),
    ("3x faster.", "It is 2x faster", None),
    ("$5k a month.", "He makes $5,000 a month", None),
    ("$5k a month.", "He makes $4,000 a month", "$5k"),
    ("He is 17.", "A seventeen-year-old", None),
    ("25 million players.", "twenty-five million players", None),
    ("300 robots.", "three hundred robots", None),
    ("100 robots.", "three hundred robots", "100"),
    ("In 2026, it ships.", "It ships this year", None),
    ("In 2026, it ships.", "It ships next spring", "2026"),
    ("It walks 12 km.", "It walks 12 km", None),
    ("The RTX 5090 is here.", "The RTX5090 is here", None),
    ("It costs €1,299.", "It costs €1,299", None),
    ("It costs £499.", "It costs $499", None),
    ("It costs $9.99.", "It costs $9.99", None),
    ("It costs $99.", "It costs $9.99", "$99"),
    ("12.5% more.", "12.5% more", None),
    ("5% more.", "12.5% more", "5%"),
    ("1,000 robots.", "1000 robots", None),
    ("It has 3,500 robots.", "It has 3 500 robots", "3,500"),
    ("It has 500 robots.", "It has 3,500 robots", "500"),
    ("A 20m tower.", "A 20 million tower", "20m"),
    ("$1.2B deal.", "a $1.2 billion deal", None),
    ("$1.2 trillion.", "a $1.2 billion deal", "$1.2 trillion"),
    ("Version 5.2 is out.", "Version 5.2 is out", None),
    ("GPT-5.5 is out.", "GPT-5.5 is out", None),
    ("It took 14 days.", "It took two weeks", "14"),
    ("Two dozen robots, 24 in all.", "two dozen robots", None),
    ("It has 300k users.", "It has 300,000 users", None),
    ("1.5 million users and 250,000 in sales.", "1,5 million users, 250 000 sales", "1.5 million"),
    ("17 300 hours.", "The iPhone 17 took 300 hours", None),
    ("It costs 250 000 $.", "It costs $250,000", "250"),
]


@pytest.mark.parametrize("text, hay, before", ENGLISH_BEFORE)
def test_the_english_account_gives_the_same_answers_as_before(text, hay, before):
    it = NewsItem(id="1", title=hay, summary="", url="https://e.com/a", source="X", published=now_local())
    assert wmod.ungrounded_number(text, [it]) == before


def test_the_english_retry_message_still_names_the_figure():
    assert wmod._feedback_en("chiffre absent des sources ($499)").startswith(
        "the figure $499 is not in the stories you cite")
