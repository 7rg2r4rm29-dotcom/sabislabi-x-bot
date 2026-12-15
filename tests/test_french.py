"""Le compte en français (décision du propriétaire, 03/12/2026 : « on va faire le compte en
français, on part sur la même DA », avec des threads « formation » : de vraies personnes qui
gagnent de l'argent ou une audience avec l'IA, et l'IA expliquée très simplement).
Aucun appel réseau."""
from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pytest

from bot import explainer, filters, french, sources, trends
from bot import voice as vmod
from bot import writer as wmod
from bot.analytics import Analytics
from bot.config import load_settings
from bot.models import NewsItem
from bot.strategy import Strategist
from bot.utils import iso, line_start, now_local
from tests.test_voice import FakeRun
from tests.test_writer import (FC_OK, explainer_flow, flow, items, make_writer, news, only, post_resp,  # noqa: F401
                               scene, thread_flow, thread_resp)

FR_TEXT = ("ChatGPT parle maintenant à voix haute, gratuitement.\n"
           "Plus besoin d'abonnement payant.\n"
           "Vous l'essayez ce soir ?")


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


@pytest.fixture
def fr(settings):
    settings.post_language = "fr"
    return settings


# ---------------------------------------------------------------------------
# Le réglage
# ---------------------------------------------------------------------------
def test_english_stays_the_default(settings):
    assert settings.post_language == "en" and not french.is_french(settings)
    assert settings.stats_since == "" and line_start(settings) is None


@pytest.mark.parametrize("raw, lang", [("fr", "fr"), ("FR", "fr"), ("french", "fr"), ("en", "en"), ("", "en"),
                                       ("de", "en")])
def test_post_language_setting(monkeypatch, raw, lang):
    monkeypatch.setenv("POST_LANGUAGE", raw)
    monkeypatch.setenv("STATS_SINCE", "2026-12-03T17:30")
    s = load_settings()
    assert s.post_language == lang
    start = line_start(s)
    assert start is not None and (start.year, start.month, start.day, start.hour, start.minute) == (2026, 12, 3, 17, 30)


# ---------------------------------------------------------------------------
# Les mêmes interdits, dits en français
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Le trading avec l'IA rapporte gros.", "Il parie sur les paris sportifs grâce à une IA.",
    "Une cryptomonnaie créée par une IA.", "Les élections vues par une IA.", "Un attentat déjoué par une IA.",
    "Une appli de rencontre pilotée par l'IA.", "Un casino en ligne géré par une IA.",
    "Le robot sert des bières tout seul.", "Un vin choisi par l'IA.", "Du jambon coupé par un robot.",
    "Son horoscope écrit par une IA.", "Payer en plusieurs fois grâce à l'IA.",
])
def test_off_limits_in_french(text):
    assert filters.off_limits_term(text), text
    assert filters.publish_problem(text, plain=True, french_text=True).startswith("hors ligne éditoriale")


@pytest.mark.parametrize("text", [
    "Sa voix revient dans un jeu, deux ans après sa mort.", "Un commentateur décédé en 2023 revient grâce à l'IA.",
    "La guerre des robots a commencé.", "Un drone armé piloté par une IA.", "L'armée américaine teste un robot.",
    "Le procès de l'IA s'ouvre lundi.", "Des victimes d'une arnaque à l'IA.", "Un hôpital teste un robot.",
    "Les soldats ont un nouveau robot.", "Il a été tué par un robot.", "Une mosquée imprimée en 3D.",
])
def test_blocked_topics_in_french(text):
    assert filters.blocked_topic(text), text
    assert filters.hard_blocked(text) or filters.military_term(text)


@pytest.mark.parametrize("text", [
    "Une armée de robots trie les colis.", "Le voyant s'allume quand l'IA écoute.", "Vous pouvez amortir l'achat en un an.",
    "Ce robot amortit les chocs.", "Paris teste des taxis sans chauffeur.", "Il vote pour le robot le plus drôle.",
    "Un robot livreur est resté coincé une heure devant un trottoir.", "Les paramètres de votre téléphone changent.",
    "Ce compte TikTok est entièrement géré par une IA. Il a 3 millions d'abonnés.",
])
def test_ordinary_french_is_not_blocked(text):
    assert filters.publish_problem(text, plain=True, french_text=True) is None, text


@pytest.mark.parametrize("text, word", [
    ("De l'argent facile avec ChatGPT.", "argent facile"), ("Des revenus passifs grâce à l'IA.", "revenus passifs"),
    ("Gagnez 5 000 € par mois avec l'IA.", "Gagnez 5 000 €"), ("La méthode secrète des pros de l'IA.", "méthode secrète"),
    ("Devenez riche avec Claude.", "Devenez riche"), ("Sans effort, il gagne 2 000 € par mois.", "Sans effort, il gagne 2 000 €"),
    ("Un robot révolutionnaire.", "révolutionnaire"), ("Cette IA change la donne.", "change la donne"),
    ("ALERTE INFO : un robot plie le linge.", "ALERTE INFO"),
])
def test_sales_talk_is_refused(text, word):
    """Le compte montre comment de vraies personnes gagnent de l'argent avec l'IA ; il ne promet
    rien à personne, et ne parle jamais comme un vendeur de méthode."""
    assert filters.find_hype(text) == word
    assert filters.publish_problem(text, plain=True, french_text=True) == f"formule toute faite ({word})"


@pytest.mark.parametrize("text", [
    "Selon TechCrunch, un robot plie le linge.", "D'après The Verge, ChatGPT lit les factures.",
    "Numerama a révélé l'astuce.", "L'astuce, rapporte Le Parisien, marche partout.", "Selon la presse, il gagne gros.",
    "Un article de Wired le montre.", "Le Blog du Modérateur explique la méthode.", "BFM Tech a testé ce robot.",
])
def test_the_news_site_is_never_named_in_french(text):
    assert filters.news_outlet_cited(text), text


def test_who_did_it_stays_named_in_french():
    for text in ("OpenAI affirme que ChatGPT lit les factures.", "D'après lui, l'appli rapporte 3 000 dollars par mois.",
                 "Des chercheurs de Zurich ont montré un robot qui plie le linge."):
        assert filters.news_outlet_cited(text) is None, text


def test_french_jargon():
    assert filters.find_tech_jargon("Un grand modèle de langage répond.") == "modèle de langage"
    assert filters.find_tech_jargon("Des agents IA font vos courses.") == "agents IA"
    assert filters.find_tech_jargon("Allez dans les paramètres de l'appli.") is None


def test_feed_stories_in_french_get_the_same_treatment():
    deal = NewsItem(id="1", title="Bon plan : les AirPods passent de 279 à 199 €", summary="", url="https://x.fr/a",
                    source="BFM Tech", published=now_local())
    story = NewsItem(id="2", title="Ce compte TikTok généré par IA a 3 millions d'abonnés", summary="",
                     url="https://x.fr/b", source="Numerama", published=now_local())
    money = NewsItem(id="3", title="Startup lève 30 millions en levée de fonds", summary="", url="https://x.fr/c",
                     source="Maddyness", published=now_local())
    assert sources._SHOPPING_BLOCK_RE.search(deal.title)
    assert sources.audience_factor(story) > 1.0 > sources.audience_factor(money)
    side = NewsItem(id="4", title="A 17-year-old built an app with ChatGPT and it went viral", summary="",
                    url="https://x.com/c", source="Business Insider", published=now_local())
    assert sources.audience_factor(side) > 1.0


# ---------------------------------------------------------------------------
# Typographie et chiffres
# ---------------------------------------------------------------------------
def test_french_typography():
    nb = french.NBSP
    assert french.typography("Vous monteriez dedans ?") == f"Vous monteriez dedans{nb}?"
    assert french.typography("Vous monteriez dedans?") == f"Vous monteriez dedans{nb}?"
    assert french.typography("Résultat : « c'est fou » !") == f"Résultat{nb}: «{nb}c'est fou{nb}»{nb}!"
    assert french.typography("À 14:30, tout change.") == "À 14:30, tout change."
    assert filters.weighted_length(french.typography("Génial ou flippant ?")) == len("Génial ou flippant ?")


def test_french_numbers_are_read_like_the_source_s():
    src = [NewsItem(id="1", title="Teen made $250,000 with an AI app", url="https://e.com/a", source="X",
                    published=now_local(),
                    summary="He is 17. The app has 3 billion views and 1.5 million users. It grew 25% in 6 months.")]
    ok = ("À 17 ans, il a gagné 250 000 $ avec une appli créée grâce à l'IA. 3 milliards de vues, "
          "1,5 million d'utilisateurs, +25 % en 6 mois.")
    assert wmod.ungrounded_number(ok, src, french_text=True) is None
    assert wmod.ungrounded_number("Il a gagné 250.000 dollars.", src, french_text=True) is None
    assert wmod.ungrounded_number("Il a gagné 300 000 $.", src, french_text=True) == "300 000 $"
    assert wmod.ungrounded_number("Deux milliards de vues.", src, french_text=True) == "Deux milliards"
    assert wmod.ungrounded_number("Il a gagné 250 000 $.", src) is not None     # sans le mode français : mal lu


def test_french_sources_work_too():
    src = [NewsItem(id="1", title="Il gagne 12 000 euros par mois avec une IA", url="https://f.fr/a", source="Numerama",
                    published=now_local(),
                    summary="Son compte a 3 millions d'abonnés et deux milliards de vues cette année.")]
    assert wmod.ungrounded_number("12 000 € par mois, 3 millions d'abonnés, 2 milliards de vues.", src,
                                  french_text=True) is None
    assert wmod.ungrounded_number("15 000 € par mois.", src, french_text=True) == "15 000 €"


def test_one_french_figure_is_one_number():
    text = "250 000 $ en 6 mois, 3 000 000 d'abonnés, 12 000 vidéos, 1 500 clients."
    assert filters.too_many_numbers(text, 4)                                  # compté à l'anglaise : 8 morceaux
    assert filters.publish_problem(text, allow_numbers=4, french_text=True) is None


# ---------------------------------------------------------------------------
# La rédaction en français
# ---------------------------------------------------------------------------
class TestFrenchWriter:
    def test_a_post_is_written_and_checked_in_french(self, fr, state, items):  # noqa: F811
        w, llm = make_writer(fr, state, flow("news", post_resp(FR_TEXT)))
        d = w.draft_post("news", items, [], "")
        assert d is not None and d.texts == [FR_TEXT.replace(" ?", f"{french.NBSP}?")]
        calls = {c["label"]: c for c in llm.calls}
        assert calls["pick-news"]["system"] == wmod.EDITOR_PROMPT_FR
        assert calls["post-news"]["system"] == wmod.SYSTEM_PROMPT_FR
        assert calls["factcheck"]["system"] == wmod.FACTCHECK_PROMPT_FR
        for prompt in (wmod.SYSTEM_PROMPT_FR, wmod.THREAD_SYSTEM_PROMPT_FR, wmod.EXPLAINER_PROMPT_FR):
            assert "is in FRENCH" in prompt and "international X account" not in prompt
            assert "« vous »" in prompt
        assert "SOMEONE DID IT" in wmod.SYSTEM_PROMPT_FR and "SOMEONE DID IT" in wmod.EXPLAINER_PROMPT_FR
        assert "HOW THEY DID IT" in wmod.THREAD_ANGLES_FR["method"]

    def test_english_account_is_untouched(self, settings, state, items):  # noqa: F811
        w, llm = make_writer(settings, state, flow("news", post_resp("ChatGPT now talks out loud, for free.\n"
                                                                     "No paid plan needed.\nWould you try it?")))
        d = w.draft_post("news", items, [], "")
        assert d is not None and d.texts[0].endswith("Would you try it?")       # pas de typographie française
        assert {c["label"]: c["system"] for c in llm.calls}["post-news"] == wmod.SYSTEM_PROMPT
        assert w._p("EDITOR_PROMPT") == wmod.EDITOR_PROMPT and w._p("THREAD_ANGLES") is wmod.THREAD_ANGLES

    def test_the_second_pillar_is_in_the_instructions(self):
        assert "PEOPLE WHO EARN MONEY OR AN AUDIENCE WITH AI" in wmod.EDITOR_PROMPT_FR
        assert "how-to guides" in wmod.PICKS and "how-to guides" not in wmod.PICKS_FR
        assert "Never promise the reader anything" in wmod.SYSTEM_PROMPT_FR
        assert "never trading" in wmod.EDITOR_PROMPT_FR.lower() or "trading, crypto, betting" in wmod.EDITOR_PROMPT_FR
        assert "No trading, no betting, no lending" in wmod.SYSTEM_PROMPT_FR
        assert "MONEY AND METHODS" in wmod.FACTCHECK_PROMPT_FR and "TODAY'S DATE" in wmod.FACTCHECK_PROMPT_FR
        assert "translated quote" in wmod.FACTCHECK_PROMPT_FR
        for text in (wmod.SYSTEM_PROMPT_FR, wmod.EDITOR_PROMPT_FR, wmod.STRATEGY_PROMPT_FR):
            assert "Every fact" in text or "every fact" in text or "serious outlet" in text

    def test_every_rule_of_the_english_account_is_still_there(self):
        """Le français change la langue et ajoute un pilier ; il ne lève aucune règle."""
        for block in (wmod.GROUNDING, wmod.PERSONAL_FACTS, wmod.PHOTO_RULES, wmod.FORMAT_RULES, wmod.NEWS_VOICE):
            assert block in wmod.SYSTEM_PROMPT_FR
        for rule in ("Crypto, NFTs, web3", "Politics, elections", "Weapons, armies", "Muslim faith"):
            assert rule in wmod.SYSTEM_PROMPT_FR and rule in wmod.EDITOR_PROMPT_FR
        assert "No links and no domain names" in wmod.THREAD_SYSTEM_PROMPT_FR
        assert "cannot be told without saying that somebody died" in wmod.EDITOR_PROMPT_FR
        assert "never likes anything by program" in wmod.STRATEGY_PROMPT_FR
        assert "never likes anything by program" in wmod.STRATEGY_CHECK_PROMPT_FR

    def test_new_hook_shapes_are_recognized(self):
        assert wmod.hook_shape("12. SOMEONE DID IT") == "SOMEONE DID IT"
        assert wmod.hook_shape("how to") == "HOW TO"
        assert wmod.HOOK_SHAPES_FR[:len(wmod.HOOK_SHAPES)] == wmod.HOOK_SHAPES

    def test_thread_plan_always_offers_a_lesson(self, fr, state, clock):
        w, _ = make_writer(fr, state)
        fr.thread_candidates = 3
        clock(10, 0, day=13)                                                     # mardi
        assert w.thread_plan([]) == ["method", "timely", "future"]
        assert w.thread_plan(["method"]) == ["howto", "timely", "future"]                 # la leçon alterne…
        assert w.thread_plan(["method", "timely"]) == ["howto", "future", "timely"]       # … l'histoire passe derrière
        assert w.thread_plan(["howto", "future"]) == ["method", "timely", "future"]
        clock(10, 0, day=17)                                                     # samedi : la semaine en revue d'abord
        assert w.thread_plan(["method"]) == ["weekly", "howto", "timely"]
        fr.thread_candidates = 1
        clock(10, 0, day=13)
        assert w.thread_plan([]) == ["method"]

    def test_a_lesson_thread_is_written_with_its_own_brief_and_angle(self, fr, state, items):  # noqa: F811
        tweets = ["Un lycéen a créé une appli avec ChatGPT, depuis sa chambre.\n\nVoici comment, étape par étape.",
                  "D'abord, il a décrit son idée à ChatGPT, en une phrase.",
                  "Ensuite, il a demandé à l'IA d'écrire l'appli à sa place.",
                  "Ce que ça lui a pris : des semaines d'essais, d'après lui.",
                  "Un premier pas possible : décrire votre idée à une IA. Vous commenceriez par quoi ?"]
        w, llm = make_writer(fr, state, thread_flow({"method": thread_resp("timely", tweets=tweets, reason="sa méthode")}))
        only(w, "method")
        d = w.draft_thread(items, [], "")
        assert d is not None and d.angle == "method" and len(d.texts) == 5
        assert d.texts[-1].endswith(f"par quoi{french.NBSP}?")
        assert llm.labels() == ["pick-thread-method", "thread-method", "factcheck"]
        pick_call, write_call = llm.calls[0], llm.calls[1]
        assert "HOW THEY DID IT" in pick_call["user"] and "return an empty list" in pick_call["user"]
        assert write_call["system"] == wmod.THREAD_SYSTEM_PROMPT_FR
        assert "say only that the figures come from him or her" in write_call["user"] and "Only steps the article" in write_call["user"]
        assert w.recent_thread_kinds() == []                                     # pas encore publié

    def test_nothing_solid_for_a_lesson_leaves_the_story_thread(self, fr, state, items):  # noqa: F811
        answers = {"pick-thread-method": {"picks": [], "reason": "rien d'assez solide"},
                   "pick-thread-timely": {"picks": [1], "reason": "ok"},
                   "thread-": lambda *a: thread_resp("timely"), "factcheck": FC_OK}
        w, llm = make_writer(fr, state, answers)
        fr.thread_candidates = 2
        d = w.draft_thread(items, [], "")
        assert d is not None and d.angle == "timely"
        assert llm.labels()[:2] == ["pick-thread-method", "pick-thread-timely"]

    def test_the_video_script_is_marked_french(self, fr, state, items):  # noqa: F811
        from tests.test_writer import explainer_resp
        script = explainer_resp(
            title="Comment parler à ChatGPT à voix haute ?",
            scenes=[scene("fact", "Parler avec ChatGPT ne demande plus d'abonnement payant.", big="GRATUIT"),
                    scene("steps", "Ce qui change", items=["Avant : il fallait payer", "Maintenant : tout le monde y a droit"])],
            ending="Vous lui parleriez de quoi ?",
            text="Parler à voix haute avec ChatGPT devient gratuit pour tout le monde.")
        w, llm = make_writer(fr, state, explainer_flow(script))
        d = w.draft_explainer(items, [], "")
        assert d is not None and d.video_plan["lang"] == "fr"
        assert llm.calls[1]["system"] == wmod.EXPLAINER_PROMPT_FR
        scenes = explainer.scenes_of(d.video_plan)
        assert {sc.lang for sc in scenes} == {"fr"}
        assert explainer.narration(scenes[-1])[-1] == explainer.FOLLOW_FR

    def test_agents_know_the_account_is_french(self, fr, state):
        w, llm = make_writer(fr, state, {"strategy": {"findings": []}, "algo-brief": {"rewards": []}})
        w.strategy_review("OUR NUMBERS")
        w.algo_brief("FILES")
        by = {c["label"]: c["system"] for c in llm.calls}
        assert by["strategy"] == wmod.STRATEGY_PROMPT_FR and "writes in FRENCH" in by["strategy"]
        assert "in French; news about AI" in by["algo-brief"]
        assert "mid-November" not in by["strategy"]


def test_english_video_keeps_its_english_voice_lines():
    plan = {"title": "How?", "scenes": [{"kind": "quote", "text": "It works.", "who": "OpenAI"}], "ending": "Would you?"}
    scenes = explainer.scenes_of(plan)
    assert explainer.narration(scenes[1]) == ["As OpenAI put it: It works."]
    assert explainer.narration(scenes[-1])[-1] == explainer.FOLLOW
    plan["lang"] = "fr"
    assert explainer.narration(explainer.scenes_of(plan)[1]) == ["Comme le dit OpenAI : It works."]


# ---------------------------------------------------------------------------
# La voix
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("written, said", [
    ("L'IA de ChatGPT lit une facture.", "L'I A de Tchat G P T lit une facture."),
    ("GTA VI est 3x plus grand, selon OpenAI.", "G T A 6 est 3 fois plus grand, selon Open A I."),
    ("À 14 h 30, la 2e version sort.", "À 14 heures 30, la deuxième version sort."),
    ("Ouvert 24h/24, 7j/7.", "Ouvert 24 heures sur 24, 7j/7."),
    ("Meta vs Uber → n° 1", "Méta contre Ubeur numéro 1"),
    ("Elle gagne 250 000 $ par an, soit 25 % de plus.", "Elle gagne 250 000 $ par an, soit 25 % de plus."),
])
def test_what_the_french_voice_says(written, said):
    assert vmod.spoken_fr(written) == said


def test_the_french_account_speaks_french(fr, settings, tmp_path, monkeypatch):
    assert vmod.voice_name(fr) == "ff_siwis" and vmod.voice_lang(fr) == "fr-fr"
    fr.explainer_voice = "af_heart"                      # la voix anglaise choisie avant : elle ne sait pas le français
    assert vmod.voice_name(fr) == "ff_siwis"
    fr.explainer_voice = "fm_test"
    assert vmod.voice_name(fr) == "fm_test"
    fr.post_language = "en"
    fr.explainer_voice = "af_heart"
    assert vmod.voice_name(fr) == "af_heart" and vmod.voice_lang(fr) == "en-us"


def test_the_voice_job_is_french(fr, tmp_path, monkeypatch):
    fr.explainer_voice_enabled = True
    fr.voice_model_dir = str(tmp_path / "kokoro")
    (tmp_path / "kokoro").mkdir()
    for name in (vmod.MODEL_FILE, vmod.VOICES_FILE):
        (tmp_path / "kokoro" / name).write_bytes(b"x")
    real = vmod.importlib.util.find_spec
    monkeypatch.setattr(vmod.importlib.util, "find_spec",
                        lambda name, *a: object() if name == "kokoro_onnx" else real(name, *a))
    run = FakeRun()
    monkeypatch.setattr(vmod.subprocess, "run", run)
    out = vmod.synthesize(fr, ["L'IA lit vos factures.", "Sans souris, sans clavier."], tmp_path / "v")
    assert out and len(out) == 2
    job = json.loads(Path(run.calls[0][3]).read_text())
    assert job["lang"] == "fr-fr" and job["voice"] == "ff_siwis" and job["clean_switch"] is True
    assert job["texts"][0] == "L'I A lit vos factures."


def test_english_words_marked_by_the_phonemizer_are_cleaned(tmp_path, monkeypatch):
    """En français, « Google » ressort « (en)…(fr) » du phonétiseur : lues telles quelles, ces
    balises s'entendent. Le processus de voix les retire et synthétise à partir des sons."""
    calls = []

    class Tok:
        def phonemize(self, text, lang="en-us"):
            return "(en)ɡˈuːɡəl(fr) e (en)ˈapəl(fr)"

    class Engine:
        tokenizer = Tok()

        def __init__(self, *a):
            pass

        def create(self, text, voice, speed=1.0, lang="en-us", is_phonemes=False):
            calls.append((text, lang, is_phonemes))
            return [0.0] * 240, 24000

    import sys
    import types
    monkeypatch.setitem(sys.modules, "kokoro_onnx", types.SimpleNamespace(Kokoro=Engine))
    job = {"texts": ["Google et Apple"], "out": str(tmp_path), "voice": "ff_siwis", "speed": 1.0, "lang": "fr-fr",
           "model": "m", "voices": "v", "clean_switch": True}
    vmod.run_job(job)
    assert calls == [("ɡˈuːɡəl e ˈapəl", "fr-fr", True)]
    calls.clear()
    vmod.run_job(dict(job, clean_switch=False, lang="en-us"))
    assert calls == [("Google et Apple", "en-us", False)]


# ---------------------------------------------------------------------------
# Tendances, statistiques, agents
# ---------------------------------------------------------------------------
def test_trends_follow_the_french_public(fr, state):
    seen = []

    def get(url, accept):
        seen.append(url)
        return 404, ""

    tw = trends.TrendWatch(fr, state, http_get=get)
    tw.refresh(force=True)
    assert any("geo=FR" in u for u in seen) and any("geo=US" in u for u in seen)
    assert not any("geo=GB" in u for u in seen)
    assert any("fr.wikipedia.org" in u for u in seen) and not any("en.wikipedia.org" in u for u in seen)
    assert "Spécial:" in trends.WIKI_SKIP_PREFIXES


def _published(state, tid, days, views=40, kind="news"):
    state.data["published"].append({
        "tweet_id": tid, "kind": kind, "text": f"Post {tid}", "item_id": None, "slot_key": None,
        "created_at": iso(now_local() - timedelta(days=days)),
        "metrics": {"impressions": views, "likes": 0, "replies": 0, "reposts": 0, "quotes": 0, "bookmarks": 0}})


def test_what_works_only_looks_at_the_current_line(settings, state, fake_x, budget):
    for i in range(8):
        _published(state, f"old{i}", days=6 + i, views=400)            # l'ancienne ligne, en anglais
    for i in range(6):
        _published(state, f"new{i}", days=1.5 + i * 0.3, views=40)      # la nouvelle
    an = Analytics(settings, state, fake_x, budget)
    assert an.what_works()["posts"] == 14
    settings.stats_since = (now_local() - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
    ww = an.what_works()
    assert ww["posts"] == 6 and ww["baseline"] == 40
    sheet, n = an.figures_sheet()
    assert n == 6 and "400 views" not in sheet
    settings.stats_since = now_local().strftime("%Y-%m-%dT%H:%M")       # jour du changement : pas encore de chiffres
    assert an.what_works() == {} and an.editor_notes() == "" and an.choose_format(["thread", "tip"], None) is None


def test_directives_of_the_old_line_are_dropped(settings, state):
    state.data["strategy"] = {"at": iso(now_local() - timedelta(days=2)), "posts": 130,
                              "editor": [{"text": "Pick stories where a machine shows a measured result."}], "writer": []}
    st = Strategist(settings, state, analytics=None, writer=None)
    assert "measured result" in st.editor_block()
    settings.stats_since = (now_local() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    assert st.memo() is None and st.editor_block() == "" and st.writer_block() == ""


def test_new_topics_and_feeds():
    from bot.analytics import HOOK_LEGEND, TOPICS
    assert "ai-money" in TOPICS and "how-to" in TOPICS
    assert "SOMEONE DID IT" in HOOK_LEGEND and "HOW TO" in HOOK_LEGEND
    feeds = json.loads(Path("config/settings.json").read_text(encoding="utf-8"))["news_feeds"]
    names = {f["name"] for f in feeds}
    assert {"Numerama", "Blog du Modérateur", "Clubic", "Business Insider", "Tubefilter"} <= names
    # 01net retiré le 14/12/2026 : barrière anti-robots (HTTP 403 « Just a moment… ») à chaque relevé
    assert "01net" not in names
    # The Robot Report retiré le 15/12/2026 : page de contrôle anti-robots de Cloudflare (HTTP 403,
    # « cf-mitigated: challenge ») à chaque relevé depuis le 14/12 au soir
    assert "The Robot Report" not in names
    for gone in ("01net", "The Robot Report"):       # retirés des flux, mais leur nom n'est jamais cité
        assert filters.news_outlet_cited(f"Selon {gone}, le robot est prêt."), gone
        assert filters.news_outlet_cited(f"{gone} a révélé que le robot est prêt."), gone
        assert filters.news_outlet_cited(f"According to {gone}, the robot is ready."), gone
    for name in {f["name"] for f in feeds if not f.get("official")} - {"Space.com"}:   # jamais cités dans un post
        assert filters.news_outlet_cited(f"Selon {name}, le robot est prêt."), name
        assert filters.news_outlet_cited(f"{name} a révélé que le robot est prêt."), name


def test_lessons_look_back_a_whole_week():
    from bot.scheduler import news_hours
    assert news_hours("thread", False, True) == news_hours("explainer", False, True) == 168
    assert news_hours("thread", False, False) == news_hours("tip", False, True) == 96
    assert news_hours("news", False, True) is None and news_hours("thread", True, False) == 168


def test_nothing_on_a_french_video_stays_in_english():
    """Essai réel du 08/12/2026 : tout était en français, sauf l'étiquette « EXPLAINED » en haut."""
    assert explainer.label_text("fr") == "ON VOUS EXPLIQUE" and explainer.label_text("en") == explainer.LABEL
    lay = explainer.Layout(540, 675)
    assert lay.chip("fr").width > lay.chip("en").width > 0
    plan = {"title": "Comment ça marche ?", "scenes": [{"kind": "fact", "text": "Un boîtier se fixe dehors."}],
            "ending": "Vous l'essaieriez ?", "lang": "fr"}
    first = next(iter(explainer.frames(explainer.scenes_of(plan), size=(270, 338), fps=2)))
    assert first.size == (270, 338)


# Vérification du 08/12/2026 avant l'installation : ces phrases passaient encore le filtre du code.
@pytest.mark.parametrize("text", [
    "Il a gagné 10 000 € en bourse grâce à une IA.", "Il investit en actions avec ChatGPT.",
    "Ce bot parie sur les matchs de foot.", "La police utilise une IA pour filmer la rue.",
    "Les gendarmes testent un drone.", "Une IA écrit des prières.", "Le pape parle de l'IA.", "Un imam virtuel.",
    "Un accident mortel avec une Tesla.", "Un adolescent s'est suicidé après avoir parlé à un chatbot.",
    "Un incendie causé par une batterie.", "Une petite amie virtuelle pour adultes.",
    "Un homme arrêté à cause d'une IA.", "Il risque la prison pour un deepfake.",
    "Un tueur à gages recruté sur ChatGPT.", "Une arme imprimée en 3D.", "Un robot barman sert des cocktails.",
])
def test_no_off_limits_topic_slips_through_in_french(text):
    assert filters.off_limits_term(text) or filters.blocked_topic(text), text
    assert filters.publish_problem(text, plain=True, french_text=True).startswith("hors ligne éditoriale")


@pytest.mark.parametrize("text", [
    "Vous pouvez gagner 3 000 € par mois avec ChatGPT.", "Gagner de l'argent facilement avec l'IA, c'est possible.",
    "Devenir millionnaire grâce à Claude.", "Un complément de revenu garanti.",
    "N'importe qui peut gagner 5 000 € avec cette méthode.", "Cette astuce rapporte 500 € par jour à tout le monde.",
    "Vous aussi, gagnez votre vie avec l'IA.", "Gagnez de l'argent avec Claude.",
])
def test_no_promise_of_money_gets_through(text):
    assert filters.publish_problem(text, plain=True, french_text=True).startswith("formule toute faite"), text


@pytest.mark.parametrize("text", [
    "Un lycéen de 17 ans a créé une appli avec ChatGPT. Elle lui rapporte 3 000 dollars par mois, d'après lui.",
    "Elle a gagné 250 000 $ en vendant des modèles créés avec Claude, selon ses chiffres.",
    "Vous gagnez du temps : ChatGPT lit la facture à votre place.", "Gagnez du temps avec cette astuce.",
    "Changez la police d'écriture en deux gestes.", "Son arme secrète : une IA qui répond aux clients.",
    "Il a divisé ses factures par deux.", "Le marché des applis explose.", "Il travaille seul, depuis sa chambre.",
    "Free accroche un boîtier 5G sur votre façade.", "Voici comment il a fait, étape par étape.",
    "Le pari de Google : une IA dans chaque paire de lunettes.", "Elle vend ses dessins faits avec l'IA.",
])
def test_the_new_pillar_can_still_be_told(text):
    assert filters.publish_problem(text, plain=True, french_text=True) is None, text
