"""Sujets ouverts (décision du propriétaire, 08/12/2026 : « tu peux aborder tous les sujets
(simplement en respectant la sunna quand nécessaire) mais éviter contenu sexuel, jeux d'argent,
alcool, porc, drogue, astrologie, crédit à intérêt »). Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import filters
from bot import writer as wmod
from bot.models import NewsItem
from bot.strategy import directive_problem
from bot.utils import now_local
from tests.fr_flow import POST_FR_2, actu, flux, versions
from tests.test_scheduler import make_bot, parts  # noqa: F401
from tests.test_writer import FC_OK, make_writer


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


@pytest.fixture
def open_fr(settings):
    settings.post_language = "fr"
    settings.open_topics = True
    filters.configure(settings)
    return settings


# ---------------------------------------------------------------------------
# L'interrupteur
# ---------------------------------------------------------------------------
def test_topics_are_closed_by_default(settings):
    assert settings.open_topics is False and not filters.open_topics()
    filters.configure(settings)
    assert not filters.open_topics()
    assert filters.blocked_topic("Le président parle de l'IA après la guerre.")


def test_open_topics_only_for_the_french_account(settings):
    settings.open_topics = True                         # compte en anglais : rien ne s'ouvre
    filters.configure(settings)
    assert not filters.open_topics()
    settings.post_language = "fr"
    filters.configure(settings)
    assert filters.open_topics()
    filters.configure(None)
    assert not filters.open_topics()


def test_the_setting_is_read(monkeypatch):
    from bot.config import load_settings
    monkeypatch.setenv("OPEN_TOPICS", "true")
    assert load_settings().open_topics is True
    monkeypatch.setenv("OPEN_TOPICS", "false")
    assert load_settings().open_topics is False


def test_the_bot_tells_the_guardrails_at_start_up(settings, state, budget, parts):
    settings.post_language, settings.open_topics = "fr", True
    make_bot(settings, state, budget, parts)
    assert filters.open_topics()
    settings.open_topics = False
    make_bot(settings, state, budget, parts)
    assert not filters.open_topics()


# ---------------------------------------------------------------------------
# Ce qui s'ouvre, ce qui reste fermé
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Le président a signé une loi sur l'intelligence artificielle.", "Les élections auront lieu en juin.",
    "La guerre a détruit le réseau internet du pays.", "L'armée teste un robot chien.",
    "La police utilise une IA pour retrouver une voiture.", "Le procès d'OpenAI s'ouvre lundi.",
    "Trois morts dans un accident, selon les autorités.", "Un séisme a fait des dizaines de victimes.",
    "La mosquée de la ville ouvre une salle de classe.", "Le Ramadan commence dans dix jours.",
    "Le bitcoin a perdu 20 % en une semaine.", "Le gouvernement veut interdire les écrans à l'école.",
    "A court has ruled against the company in a lawsuit.", "The army bought 200 drones.",
])
def test_every_other_topic_is_open(open_fr, text):
    assert filters.publish_problem(text, plain=True, french_text=True) is None, text
    assert filters.off_limits_term(text) is None and filters.blocked_topic(text) is None
    assert filters.hard_blocked(text) is None and filters.military_term(text) is None


@pytest.mark.parametrize("text", [
    "Une IA génère des images pornographiques.", "Un casino en ligne tenu par des robots.",
    "Il parie sur les matchs de foot avec une IA.", "Gagner au loto grâce à l'IA ?",
    "Le robot sert des bières tout seul.", "Un vin choisi par l'IA.", "Du jambon coupé par un robot.",
    "Une appli pour livrer du cannabis.", "Votre horoscope écrit par ChatGPT.",
    "Un crédit à la consommation accordé par une IA.", "Une appli de rencontre pilotée par l'IA.",
    "Polymarket lets people bet on the election.", "A poker bot beat the champions.",
])
def test_the_owner_s_list_stays_closed(open_fr, text):
    """« … mais éviter contenu sexuel, jeux d'argent, alcool, porc, drogue, astrologie, crédit à intérêt »."""
    assert filters.off_limits_term(text), text
    assert filters.publish_problem(text, plain=True, french_text=True).startswith("hors ligne éditoriale")


@pytest.mark.parametrize("text", [
    "Un adolescent s'est suicidé après avoir parlé à un chatbot.", "Il a mis fin à ses jours.",
    "Une affaire de viol filmée par une caméra connectée.", "Des violences sexuelles dans un jeu en ligne.",
    "A teenager died by suicide after talking to a chatbot.", "She was sexually assaulted in a robotaxi.",
])
def test_suicide_and_sexual_violence_are_never_told(open_fr, text):
    """Limite gardée pour un compte automatique que personne ne relit, dite au propriétaire."""
    assert filters.blocked_topic(text) or filters.off_limits_term(text), text
    assert filters.publish_problem(text, plain=True, french_text=True).startswith("hors ligne éditoriale")


def test_promises_and_outlets_are_still_refused(open_fr):
    assert filters.publish_problem("Vous pouvez gagner 3 000 € par mois avec ChatGPT.", plain=True, french_text=True)
    assert filters.publish_problem("Selon Le Monde, le président a signé la loi.", plain=True, french_text=True)
    assert "Meta a violé la loi européenne, selon la Commission." and \
        filters.publish_problem("Meta a violé la loi européenne, selon la Commission.", plain=True, french_text=True) is None


def test_replies_to_comments_keep_the_old_limits(open_fr):
    """On ne débat ni de politique ni de religion dans les réponses automatiques."""
    assert filters.off_limits_term("Et les élections alors ?") is None
    assert filters.off_limits_term("Et les élections alors ?", strict=True)
    assert filters.hard_blocked("Que dit l'islam là-dessus ?", strict=True)
    assert filters.hard_blocked("Que dit l'islam là-dessus ?") is None
    assert filters.military_term("L'armée américaine teste un robot.", strict=True)


def test_news_about_any_topic_reaches_the_editor(open_fr, state):
    w, _ = make_writer(open_fr, state)
    news = [NewsItem(id="1", title="Les élections racontées par une IA dans les écoles", summary="", url="https://e.fr/a",
                     source="Le Parisien", published=now_local()),
            NewsItem(id="2", title="Un casino confie ses tables à des robots", summary="", url="https://e.fr/b",
                     source="Clubic", published=now_local())]
    assert [it.id for it in w._usable_items(news, 10)] == ["1"]
    filters.configure(None)
    assert [it.id for it in w._usable_items(news, 10)] == []


def test_the_analysis_agent_follows_the_new_list(open_fr):
    ok = {"text": "Pick stories about laws and court rulings that change what people can do with AI.",
          "basis": "trends", "n": 0, "why": "people search for them"}
    assert directive_problem(ok) is None
    bad = dict(ok, text="Pick stories about casinos and sports betting run by AI when they are in the list.")
    assert directive_problem(bad).startswith("sujet interdit")
    filters.configure(None)
    assert directive_problem(dict(ok, text="Pick stories about the elections and the army when they trend.")) \
        .startswith("sujet interdit")


# ---------------------------------------------------------------------------
# Les consignes et le troisième avis du relecteur
# ---------------------------------------------------------------------------
class TestOpenTopicsWriter:
    """Les règles du propriétaire, dites en français à qui choisit et à qui écrit, puis revérifiées par le
    relecteur (son troisième avis, « safe » : tests/test_redaction_fr.py, TestSafety)."""

    def test_the_writer_gets_the_owner_s_rules(self, open_fr, state):
        w, llm = make_writer(open_fr, state, flux("news", versions(POST_FR_2)))
        assert w.open_topics and w.draft_post("news", [actu(1)], [], "") is not None
        by = {c["label"]: c for c in llm.calls}
        for label in ("pick-news", "post-news"):
            system = by[label]["system"]
            assert "le propriétaire du compte est musulman" in system and "Les autres sujets sont permis" in system
            assert "politique ; guerres, armes, armée et police" not in system      # l'ancienne liste n'y est plus
            for garde in ("alcool", "porc, même dans une recette", "jeux d'argent et paris", "astrologie et voyance",
                          "crédit à intérêt", "contenu sexuel", "drogue", "suicide", "violences sexuelles"):
                assert garde in system, garde
            for regle in ("Jamais un avis (« halal », « haram »)", "jamais un verset, un hadith",
                          "Rien contre l'islam, aucune moquerie d'une religion", "Jamais d'appel à la violence",
                          "de soutien à un groupe armé", "jamais de théorie du complot", "pas de question à la fin"):
                assert regle in system, regle
        check = by["factcheck"]
        assert "SAFETY CHECK" in check["system"] and "When in doubt, safe is false" in check["system"]
        assert {"safe", "safety_issue"} <= set(check["schema"]["properties"])

    def test_closed_topics_keep_the_old_limits(self, settings, state):
        settings.post_language = "fr"
        texte = "Les billets de train en papier disparaissent en janvier. La SNCF les remplace par son appli."
        w, llm = make_writer(settings, state, flux("news", versions(texte), factcheck=dict(FC_OK)))
        article = actu(1, "La SNCF change ses billets", "Les billets papier disparaissent en janvier.")
        assert not w.open_topics and w.draft_post("news", [article], [], "") is not None
        by = {c["label"]: c for c in llm.calls}
        assert "politique ; guerres, armes, armée et police" in by["post-news"]["system"]
        assert "safe" not in by["factcheck"]["schema"]["properties"]
        assert "SAFETY CHECK" not in by["factcheck"]["system"]

    def test_the_analysis_agents_know_the_new_list(self):
        for name in ("STRATEGY_PROMPT", "STRATEGY_CHECK_PROMPT"):
            text = wmod._FRENCH_OPEN_SET[name]
            assert "Every other topic is open since December 2026" in text
            assert "politics, wars, weapons, the military and the police, religion" not in text
            assert "never likes anything by program" in text                 # les autres règles n'ont pas bougé
        assert wmod._FRENCH_SET["STRATEGY_PROMPT"] != wmod._FRENCH_OPEN_SET["STRATEGY_PROMPT"]
