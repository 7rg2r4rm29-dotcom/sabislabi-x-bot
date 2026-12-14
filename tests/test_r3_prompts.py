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


# ---------------------------------------------------------------------------
# 2. Un commentaire amical avec une expression (« mort de rire ») va au rédacteur ; la réponse,
#    elle, passe toujours le contrôle strict
# ---------------------------------------------------------------------------
from bot import writer as wmod  # noqa: E402
from tests.test_writer import make_writer  # noqa: E402

MY_POST = "Ce robot plie votre linge en 2 minutes.\n\nPas encore en vente."
GOOD_REPLY = "Il plie un t-shirt en 2 minutes, oui !"


def reply(text: str) -> dict:
    return {"reply": True, "reason": "vrai commentaire", "text": text}


@pytest.fixture(params=["closed", "open"])
def any_fr(request, fr):
    fr.open_topics = request.param == "open"
    filters.configure(fr)
    return fr


class TestCommentPreCheck:
    @pytest.mark.parametrize("comment", ["Mort de rire 😂 il plie mieux que moi", "Je suis mort 😂 j'en veux un",
                                         "C'est la guerre entre les robots de linge !",
                                         "La police en utilise aussi ?"])
    def test_friendly_comment_reaches_the_writer(self, any_fr, state, comment):
        w, llm = make_writer(any_fr, state, {"comment-reply": reply(GOOD_REPLY)})
        out = w.draft_comment_reply(MY_POST, "bob", comment)
        assert out is not None and out.startswith("Il plie un t-shirt en 2 minutes")
        assert llm.labels() == ["comment-reply"]

    @pytest.mark.parametrize("comment", ["Je me suis suicidé de rire", "Il donne aussi des paris sportifs ?",
                                         "Avec une bière à la main, ce serait parfait",
                                         "Il range aussi mes bitcoins ?", "Et l'horoscope du robot ?"])
    def test_comment_on_a_hard_line_costs_no_call(self, any_fr, state, comment):
        w, llm = make_writer(any_fr, state, {"comment-reply": reply(GOOD_REPLY)})
        assert w.draft_comment_reply(MY_POST, "bob", comment) is None
        assert llm.calls == []

    def test_post_check_stays_strict(self, open_fr, state):
        w, llm = make_writer(open_fr, state, {"comment-reply": reply(GOOD_REPLY)})
        post = "La police teste ce robot.\n\nUn essai de six mois."
        assert w.draft_comment_reply(post, "bob", "Mort de rire 😂") is None
        assert llm.calls == []

    @pytest.mark.parametrize("bad", ["La police aussi est morte de rire !", "Je suis mort aussi 😂",
                                     "Vous pourriez gagner 3 000 € par mois avec ça !"])
    def test_the_reply_still_passes_the_strict_check(self, any_fr, state, bad):
        w, llm = make_writer(any_fr, state, {"comment-reply": reply(bad)})
        assert w.draft_comment_reply(MY_POST, "bob", "Je suis mort 😂 j'en veux un") is None


# ---------------------------------------------------------------------------
# 3. Tendances : un seul mot trop courant ne suffit pas
# ---------------------------------------------------------------------------
class TestGenericSingleWordTrends:
    @staticmethod
    def match(term: str, text: str, french_account: bool = True) -> bool:
        from bot import trends
        return trends.trend_matches(term, set(trends._tokens(text)), french_account=french_account)

    @pytest.mark.parametrize("term,text", [
        ("Le Monde", "Ce robot est le plus rapide au monde.\nIl court 40 km/h."),
        ("Une semaine", "Le nouveau jeu de Nintendo arrive cette semaine.\nAvec une IA qui parle."),
        ("La Saison", "Netflix teste une série écrite par une IA.\nLa saison 1 arrive en mars."),
        ("Série", "Netflix teste une série écrite par une IA.\nLa saison 1 arrive en mars."),
        ("Vidéo", "Cette vidéo a été faite par une IA."),
        ("Résultats", "Les résultats de l'essai sont bons."),
        ("Nouvelle", "Une nouvelle appli traduit votre chat."),
        ("France", "Le robot arrive en France en mars."),
        ("Le Match", "Ce robot a gagné son match de ping-pong."),
        ("Hiver", "Du sucre pour tout l'hiver."),
    ])
    def test_a_generic_word_alone_does_not_match(self, term, text):
        assert not self.match(term, text)

    @pytest.mark.parametrize("term,text", [
        ("Coupe du monde", "La Coupe du monde 2030 sera filmée par des drones."),
        ("Semaine de 4 jours", "Cette entreprise passe à la semaine de 4 jours grâce à l'IA."),
        ("Nintendo", "Le nouveau jeu de Nintendo arrive cette semaine."),
        ("Netflix", "Netflix teste une série écrite par une IA."),
        ("Stranger Things saison 5", "La saison 5 de Stranger Things utilise des effets faits par IA."),
    ])
    def test_real_trends_still_match(self, term, text):
        assert self.match(term, text)

    def test_english_unchanged(self):
        assert self.match("Nintendo", "Nintendo has a new game.", french_account=False)
        assert self.match("France", "This robot is coming to France.", french_account=False)


# ---------------------------------------------------------------------------
# 4. La semaine en revue vide est relancée en semaine en revue, pas en histoire seule
# ---------------------------------------------------------------------------
from tests.test_writer import items, only, thread_flow, thread_resp  # noqa: E402,F401


def empty_thread() -> dict:
    return {"tweets": [], "source_ids": [], "used_note_ids": [], "visual_url": "", "reason": "trop peu d'histoires"}


def _retry_feedback(llm, genre: str) -> str:
    calls = [c for c in llm.calls if c["label"] == f"thread-{genre}"]
    assert len(calls) == 2
    return calls[1]["user"][calls[1]["user"].index("YOUR PREVIOUS ANSWER"):]


class TestEmptyWeeklyFeedback:
    def test_weekly_retry_tells_the_week(self, fr, state, items):
        w, llm = make_writer(fr, state, thread_flow({"weekly": [empty_thread(), thread_resp("weekly")]}))
        only(w, "weekly")
        assert w.draft_thread(items, [], "") is not None
        fb = _retry_feedback(llm, "weekly")
        assert "tell the week with the other stories you were given, one per tweet" in fb
        assert "if too few of them are fit, return no tweets" in fb
        assert "another of the stories" not in fb and "4 to 7" not in fb

    @pytest.mark.parametrize("genre", ["timely", "future"])
    def test_story_retry_unchanged(self, fr, state, items, genre):
        w, llm = make_writer(fr, state, thread_flow({genre: [empty_thread(), thread_resp(genre)]}))
        only(w, genre)
        assert w.draft_thread(items, [], "") is not None
        fb = _retry_feedback(llm, genre)
        assert "tell another of the stories you were given, in 4 to 7 tweets" in fb
        assert "tell the week" not in fb


# ---------------------------------------------------------------------------
# 5. Débuts et fins de posts : le compte anglais les lit comme avant (sans accents)
# ---------------------------------------------------------------------------
class _RecentState:
    def __init__(self, recent):
        self.recent = recent

    def recent_texts(self, kind):
        return self.recent if kind == "news" else []

    def items(self, **kw):
        return []


def _echo(new: str, old: str, fr: bool) -> str | None:
    w = type("W", (), {})()
    w.state, w.fr = _RecentState([old]), fr
    return wmod.Writer._echoes_recent(w, new)


class TestEchoesByLanguage:
    def test_english_account_as_before(self):
        assert _echo("Pokémon Go is back with AI.\nWild.", "Pokémon Go was hacked.\nScary.", fr=False)
        assert _echo("A robot opens doors.\nNaïve, maybe.", "Cars now drive alone.\nNave, maybe.", fr=False)
        assert _echo("A robot opens doors.\nOk.", "Cars now drive alone.\nNo.", fr=False) is None

    def test_french_account_reads_accents(self):
        assert _echo("Pokémon Go est de retour.\nFou.", "Pokémon Go a été piraté.\nDingue.", fr=True) is None
        assert _echo("Bientôt, vous parlerez à votre frigo.\nFou.",
                     "Bientôt, vous conduirez sans mains.\nDingue.", fr=True) is None
        assert _echo("Bientôt, vous parlerez.\nFou.", "Bientôt, vous parlerez au robot.\nDingue.", fr=True)
