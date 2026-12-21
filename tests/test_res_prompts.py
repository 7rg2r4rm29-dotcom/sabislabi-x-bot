"""Suites de la revue des consignes françaises : règle du vendeur, contrôles des réponses, tendances, promesses de
gain faites au lecteur, chiffres à la française dans les consignes, débuts de posts accentués.
Aucun appel réseau."""
from __future__ import annotations

import re

import pytest

from bot import consignes_fr as C
from bot import filters
from bot import prompts_fr as FR
from bot import writer as wmod
from tests.test_writer import items, make_writer, only, thread_flow, thread_resp  # noqa: F401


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


def empty_thread(reason: str = "aucune histoire solide") -> dict:
    return {"tweets": [], "source_ids": [], "used_note_ids": [], "visual_url": "", "reason": reason}


# ---------------------------------------------------------------------------
# 1. La règle du vendeur : chez qui choisit, chez qui écrit, chez qui vérifie
# ---------------------------------------------------------------------------
def test_someone_who_sells_a_course_is_never_a_story():
    vendeur = "Quelqu'un qui vend une formation, une méthode ou l'outil lui-même n'est pas une histoire"
    for consigne in (C.POST, C.FIL, C.VIDEO):
        assert vendeur in consigne
    assert "une personne nommée qui ne vend ni formation ni méthode" in C.CHOIX
    assert "Elle ne vend ni formation, ni méthode, ni l'outil lui-même" in C.BESOINS["thread-method"]
    assert "sells a course, a coaching, a method or the tool itself" in FR.FACTCHECK_FRENCH
    for prompt in (wmod.SYSTEM_PROMPT, wmod.THREAD_SYSTEM_PROMPT, wmod.EXPLAINER_PROMPT):
        assert "sells a course" not in prompt


# ---------------------------------------------------------------------------
# 2. Compte anglais : un thread vide est relancé comme avant
# ---------------------------------------------------------------------------
def test_empty_english_thread_keeps_its_feedback(settings, state, items):
    w, llm = make_writer(settings, state, thread_flow({"timely": [empty_thread(), thread_resp("timely")]}))
    only(w, "timely")
    assert w.draft_thread(items, [], "") is not None
    calls = [c for c in llm.calls if c["label"] == "thread-timely"]
    assert "the thread had only 0 usable tweets: write 4 to 7" in calls[1]["user"]


# ---------------------------------------------------------------------------
# 3. Réponses : contrôle strict des sujets, avec l'exception « vote », et rien demandé à Claude
#    quand le commentaire ou notre post est hors ligne
# ---------------------------------------------------------------------------
MY_POST = "Ce robot plie votre linge en 2 minutes.\n\nPas encore en vente."
GOOD_REPLY = "Bonne question ! Le post le dit : il plie un t-shirt en 2 minutes."


def reply(text: str) -> dict:
    return {"reply": True, "reason": "vraie question", "text": text}


@pytest.fixture(params=["closed", "open"])
def any_fr(request, fr):
    fr.open_topics = request.param == "open"
    filters.configure(fr)
    return fr


class TestBlockedTopicStrict:
    def test_open_topics_not_strict_keeps_only_the_always_list(self, open_fr):
        assert filters.blocked_topic("La police est arrivée.") is None
        assert filters.blocked_topic("Des missiles partout") is None
        assert filters.blocked_topic("Il s'est suicidé.") is not None

    def test_open_topics_strict_applies_the_closed_list(self, open_fr):
        assert filters.blocked_topic("La police est arrivée.", strict=True) == "police"
        assert filters.blocked_topic("Les hôpitaux testent ce robot", strict=True) == "hôpitaux"
        assert filters.blocked_topic("Des missiles partout", strict=True) == "missiles"
        assert filters.blocked_topic("Votez dans le sondage du post !", strict=True) is None
        assert filters.blocked_topic("Vote below!", strict=True) is None

    @pytest.mark.parametrize("strict", [False, True])
    def test_closed_topics_unchanged(self, fr, strict):
        filters.configure(fr)
        assert filters.blocked_topic("La police est arrivée.", strict=strict) == "police"
        assert filters.blocked_topic("Des missiles partout", strict=strict) == "missiles"
        assert filters.blocked_topic("Votez dans le sondage du post !", strict=strict) is None


class TestReplyChecks:
    @pytest.mark.parametrize("text", ["Votez dans le sondage du post !", "Vote below!"])
    def test_vote_accepted_in_both_modes(self, any_fr, text):
        assert wmod._reply_problem(text) is None

    @pytest.mark.parametrize("text", ["La police est arrivée.", "Des missiles partout",
                                      "Vous pouvez gagner 3 000 € par mois avec ça."])
    def test_still_refused_in_both_modes(self, any_fr, text):
        assert wmod._reply_problem(text) is not None

    def test_vote_reply_is_sent(self, any_fr, state):
        w, llm = make_writer(any_fr, state, {"comment-reply": reply("Votez dans le sondage du post !")})
        assert w.draft_comment_reply(MY_POST, "bob", "Je ne sais pas quoi en penser") is not None

    @pytest.mark.parametrize("comment", ["Les hôpitaux testent déjà ce robot ?", "La police en utilise aussi ?"])
    def test_off_line_comment_costs_no_call(self, any_fr, state, comment):
        # Troisième revue : le commentaire n'est écarté d'office que sur les interdits durs ; la
        # réponse, elle, passe toujours le contrôle strict (tests/test_r3_prompts.py).
        w, llm = make_writer(any_fr, state, {"comment-reply": reply(GOOD_REPLY)})
        assert w.draft_comment_reply(MY_POST, "bob", comment) is not None
        assert llm.labels() == ["comment-reply"]

    def test_off_line_post_costs_no_call(self, open_fr, state):
        w, llm = make_writer(open_fr, state, {"comment-reply": reply(GOOD_REPLY)})
        post = "Dans les hôpitaux, ce robot range les médicaments.\n\nUn essai de six mois."
        assert w.draft_comment_reply(post, "bob", "Génial, ça marche comment ?") is None
        assert llm.calls == []

    def test_fine_comment_still_answered(self, any_fr, state):
        w, llm = make_writer(any_fr, state, {"comment-reply": reply(GOOD_REPLY)})
        assert w.draft_comment_reply(MY_POST, "bob", "Il plie aussi les chemises ?") is not None
        assert len(llm.calls) == 1

    def test_english_account_unchanged(self, settings, state):
        filters.configure(settings)
        w, llm = make_writer(settings, state, {"comment-reply": reply("Good question! The post says it folds a shirt.")})
        w.draft_comment_reply("This robot folds laundry.\n\nNot on sale yet.", "bob", "Do hospitals use it?")
        assert llm.labels() == ["comment-reply"]


# ---------------------------------------------------------------------------
# 4. Tendances : seuls les vrais petits mots du français sont ignorés
# ---------------------------------------------------------------------------
class TestTrendStopWords:
    def match(self, term, text, french_account=True):
        from bot import trends
        return trends.trend_matches(term, set(trends._tokens(text)), french_account=french_account)

    def test_world_cup_is_not_a_haircut(self):
        assert not self.match("Coupe du monde", "Cette coupe de cheveux faite par un robot")
        assert self.match("Coupe du monde", "Un robot arbitre la Coupe du monde")

    @pytest.mark.parametrize("word", ["monde", "nouveau", "nouvelle", "nouvelles", "jour", "jours", "semaine",
                                      "année", "ans", "vidéo", "vidéos", "jeu", "jeux", "direct", "saison",
                                      "épisode", "film", "films", "série", "séries", "résultats", "mise"])
    def test_content_words_are_not_stop_words(self, word):
        from bot import trends
        assert word not in trends._MATCH_STOP_FR - trends._MATCH_STOP

    @pytest.mark.parametrize("word", ["les", "des", "pour", "avec", "dans", "cette", "comment", "après", "chez"])
    def test_function_words_still_ignored(self, word):
        from bot import trends
        assert word in trends._MATCH_STOP_FR

    def test_lumieres_fix_kept(self):
        assert not self.match("Fête des Lumières", "Les premières images du robot des cuisines")

    def test_english_unchanged(self):
        assert not self.match("World Cup", "This cup holder was made by a robot", french_account=False)


# ---------------------------------------------------------------------------
# 5. Promesses faites au LECTEUR : refusées ; ce qu'une personne a gagné : permis
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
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
])
def test_promises_to_the_reader_are_refused(text):
    assert filters.find_hype(text), text


@pytest.mark.parametrize("text", [
    "Il a gagné 3 000 € le mois dernier avec son appli, d'après lui.",
    "Elle dit gagner 1 200 € par mois avec ses dessins.",
    "Ça lui rapporte 2 000 € par mois, affirme-t-il.",
    "Son appli lui rapporte gros, d'après lui.",
    "Vous pourriez gagner du temps avec cette astuce.",
    "Vous pourrez gagner des heures chaque semaine.",
    "Vous pourriez gagner en précision avec cette appli.",
    "Gagner du temps sur vos mails, c'est possible.",
    "Vous aussi, essayez-le sur vos photos.",
    "Vous aussi, vous l'avez vu passer ?",
    "Dans deux ans, vous aurez peut-être un robot à la maison.",
    "Elle s'est lancée il y a un an. Vous aussi, vous connaissez quelqu'un comme elle ?",
    "Il a hésité à se lancer, puis l'appli lui a rapporté 500 € le premier mois, dit-il.",
])
def test_stories_and_everyday_phrases_pass(text):
    assert filters.find_hype(text) is None, (text, filters.find_hype(text))


def test_a_promising_reply_is_refused(fr, state):
    filters.configure(fr)
    w, llm = make_writer(fr, state, {"comment-reply": reply("Vous pourriez vous aussi gagner pas mal avec ça !")})
    assert w.draft_comment_reply(MY_POST, "bob", "Ça rapporte combien ?") is None


# ---------------------------------------------------------------------------
# 6. Chiffres à la française et monnaie de l'article dans les consignes
# ---------------------------------------------------------------------------
def test_french_numbers_and_the_article_s_currency():
    for consigne in (C.POST, C.FIL, C.VIDEO):
        assert not re.search(r"\$\d|\d,\d{3}", consigne)
        assert "Les montants restent dans la monnaie de la fiche" in consigne
    assert "29 990 euros" in C.VIDEO and "58 %" in C.VIDEO
    assert "la monnaie des articles" in C.FICHE
    assert '("$29,990", "58%")' in wmod.EXPLAINER_PROMPT                       # l'anglais ne bouge pas


# ---------------------------------------------------------------------------
# 7. Même début qu'un post récent : les lettres accentuées comptent
# ---------------------------------------------------------------------------
class TestEchoesRecentAccents:
    def test_three_real_words(self, fr, state):
        # Avant : « Bientôt, vous » donnait « bient t vous », deux vrais mots seulement.
        w, _ = make_writer(fr, state)
        state.remember_text("news", "Bientôt, vous jouerez sans manette.\n\nDéjà en test.")
        assert w._echoes_recent("Bientôt, vous verrez des robots partout.\n\nEn test.") is None
        assert "bientôt vous jouerez" in (w._echoes_recent("Bientôt, vous jouerez par la pensée.\n\nEn test.") or "")

    def test_accented_word_is_one_word(self, fr, state):
        w, _ = make_writer(fr, state)
        state.remember_text("news", "Généré par IA, ce clip trompe tout le monde.\n\nFlippant.")
        assert w._echoes_recent("Généré par une IA, ce chat parle.\n\nBluffant.") is None
        assert "généré par ia" in (w._echoes_recent("Généré par IA, ce chat parle.\n\nBluffant.") or "")

    def test_accented_closing_compared_whole(self, fr, state):
        w, _ = make_writer(fr, state)
        state.remember_text("news", "Un robot plie le linge.\n\nÉtonnant.")
        assert w._echoes_recent("Une IA lit les factures.\n\nEtonnant.") is None
        assert w._echoes_recent("Une IA lit les factures.\n\nÉtonnant.") is not None

    def test_english_unchanged(self, settings, state):
        w, _ = make_writer(settings, state)
        state.remember_text("news", "Don't look now: robots fold laundry.\n\nWild.")
        assert "don't look now" in (w._echoes_recent("Don't look now, but AI reads bills.\n\nNice.") or "")
        assert "wild" in (w._echoes_recent("A robot fixed a car.\n\nWild!") or "")
