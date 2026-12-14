"""Relecture indépendante, 4e tour : les consignes (compte en français, sujets ouverts), le
contexte de la rédaction en chef, les notes de performance. Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import prompts_fr as FR
from bot import writer as wmod
from tests.test_writer import items, make_writer, pick  # noqa: F401
from tests.test_scheduler import (EditorWriter, StubStrategist, WorksAnalytics, _Draw, parts,  # noqa: F401
                                  strategy_bot)


def _open(name: str):
    return wmod._FRENCH_OPEN_SET[name]


# ---------------------------------------------------------------------------
# P1 : la sobriété vaut pour un malheur, pas pour une machine qui soigne ou qui aide
# ---------------------------------------------------------------------------
def test_sober_rule_is_for_misfortunes_only():
    for text in (FR.OFF_LIMITS_OPEN, FR.FACTCHECK_SAFETY, FR.STRATEGY_OFF_LIMITS_OPEN):
        assert FR.MISFORTUNES in text and FR.HELPING_MACHINES in text
    # L'ancienne liste mettait toute maladie avec les morts : le meilleur genre du compte y passait.
    assert "ILLNESS, TRIALS" not in FR.OFF_LIMITS_OPEN
    assert "a disaster, an illness or a trial" not in FR.FACTCHECK_SAFETY


@pytest.mark.parametrize("name", ["SYSTEM_PROMPT", "THREAD_SYSTEM_PROMPT", "EXPLAINER_PROMPT", "EDITOR_PROMPT",
                                  "FACTCHECK_PROMPT", "STRATEGY_PROMPT", "STRATEGY_CHECK_PROMPT"])
def test_every_open_prompt_says_the_same_scope(name):
    text = _open(name)
    assert FR.MISFORTUNES in text and FR.HELPING_MACHINES in text


def test_helping_machines_keep_the_usual_voice_but_never_a_joke_or_a_cure():
    for text in (FR.OFF_LIMITS_OPEN, FR.FACTCHECK_SAFETY):
        assert "kicker" in text and "closing question" in text
        assert "never a joke about the illness or the disability" in text.lower() or \
            "jokes about an illness or a disability" in text
        assert "cure" in text


def test_the_sober_rule_wins_over_the_closing_question_of_a_thread():
    # Les angles des threads finissent tous sur une question : sur un malheur, la sobriété passe avant.
    thread = _open("THREAD_SYSTEM_PROMPT")
    assert "wins over any instruction to end on a question" in thread
    assert "ONE genuine question" in thread          # la règle habituelle reste


def test_closed_and_english_prompts_do_not_change_for_p1():
    assert FR.MISFORTUNES not in wmod._FRENCH_SET["SYSTEM_PROMPT"]
    assert FR.MISFORTUNES not in wmod.SYSTEM_PROMPT and FR.MISFORTUNES not in wmod.FACTCHECK_PROMPT


# ---------------------------------------------------------------------------
# P2 / F3 : le contexte de la rédaction en chef, dans l'ordre des priorités
# ---------------------------------------------------------------------------
STRAT = ("STRATEGY FOR CHOOSING STORIES (decided on December 13 from our own numbers):\n"
         "- Prefer a machine doing something astonishing over a feature announcement.")
MOMENTUM = "TAKING OFF RIGHT NOW (our posts of the last 72 hours):\n- \"Billy joue à GTA 6 par la pensée\" (8.0x)"
NOTES = "WHAT WORKS ON THIS ACCOUNT (our own numbers):\n- Stories our readers react to: video games (1.3x, 6 posts)."
# Un bloc de tendances aussi long que celui du serveur le 14/12 (7 lignes, environ 3 700 caractères) et plus.
TRENDS = "TRENDING TODAY — what the public searches, reads and likes right now:\n" + "\n".join(
    f"- Trend line {i}: " + "x" * 540 for i in range(12))


def test_editor_context_order_is_strategy_momentum_notes_trends():
    ctx = wmod.editor_context(notes=NOTES, momentum=MOMENTUM, trends=TRENDS, strategy=STRAT)
    assert ctx.index("STRATEGY FOR CHOOSING") < ctx.index("TAKING OFF") < ctx.index("WHAT WORKS") \
        < ctx.index("TRENDING TODAY")
    assert len(ctx) <= wmod.EDITOR_CONTEXT_MAX


def test_only_the_trends_are_trimmed_and_on_a_line_boundary():
    ctx = wmod.editor_context(notes=NOTES, momentum=MOMENTUM, trends=TRENDS, strategy=STRAT)
    assert STRAT in ctx and MOMENTUM in ctx and NOTES in ctx
    trends_part = ctx[ctx.index("TRENDING TODAY"):]
    kept = trends_part.splitlines()
    assert 1 < len(kept) < len(TRENDS.splitlines())
    assert all(line in TRENDS.splitlines() for line in kept)      # que des lignes entières


def test_trends_with_no_room_for_one_line_are_left_out():
    big = "WHAT WORKS ON THIS ACCOUNT:\n" + "\n".join("- " + "y" * 200 for _ in range(28))
    ctx = wmod.editor_context(notes=big, trends=TRENDS)
    assert "TRENDING TODAY" not in ctx and ctx == big


def test_cap_is_about_6000_characters():
    assert 5500 <= wmod.EDITOR_CONTEXT_MAX <= 7000


def test_the_strategy_reaches_the_pick_prompt_even_with_long_trends(settings, state, items):
    w, llm = make_writer(settings, state, {"pick-": pick()})
    w.set_editor_context(wmod.editor_context(notes=NOTES, momentum=MOMENTUM, trends=TRENDS, strategy=STRAT))
    w._pick("news", items, 1)
    user = llm.calls[0]["user"]
    assert "STRATEGY FOR CHOOSING STORIES" in user and "TAKING OFF" in user and "WHAT WORKS" in user
    assert "Trend line 0" in user


class _Analytics:
    def editor_notes(self, explore=False):
        return NOTES

    def momentum_notes(self):
        return MOMENTUM


class _Trends:
    def block(self):
        return TRENDS


class _Strategist:
    def editor_block(self):
        return STRAT


def test_gathered_context_follows_the_test_flag():
    full = wmod.gather_editor_context(_Analytics(), _Trends(), _Strategist(), test=False)
    assert "STRATEGY FOR CHOOSING" in full and "TAKING OFF" in full
    test = wmod.gather_editor_context(_Analytics(), _Trends(), _Strategist(), test=True)
    assert "STRATEGY FOR CHOOSING" not in test and "TAKING OFF" not in test and "WHAT WORKS" in test


def test_gathered_context_survives_broken_parts():
    class Broken:
        def editor_notes(self, explore=False):
            raise RuntimeError("panne")

        def momentum_notes(self):
            raise RuntimeError("panne")

        def block(self):
            raise RuntimeError("panne")

    assert wmod.gather_editor_context(Broken(), Broken(), _Strategist()) == STRAT
    assert wmod.gather_editor_context(None, None, None) == ""


def test_the_live_bot_gives_the_editor_the_strategy_first(settings, state, budget, parts):
    class Works(WorksAnalytics):
        def editor_notes(self, explore=False):
            return NOTES

        def momentum_notes(self):
            return MOMENTUM

    writer = EditorWriter()
    bot = strategy_bot(settings, state, budget, parts, StubStrategist(due=False), writer=writer, analytics=Works())
    bot.trends = _Trends()
    bot.style_rng = _Draw(0.9)                                    # pas un post d'essai
    bot._context("news")
    ctx = writer.editor_context
    assert ctx.index("STRATEGY FOR CHOOSING") < ctx.index("TAKING OFF") < ctx.index("WHAT WORKS") \
        < ctx.index("TRENDING TODAY")
    assert len(ctx) <= wmod.EDITOR_CONTEXT_MAX


# ---------------------------------------------------------------------------
# F4 : --preview montre à la rédaction en chef le même contexte que le bot en service
# ---------------------------------------------------------------------------
def _preview_contexts(settings, tmp_path, monkeypatch):
    from bot import analytics, strategy, trends
    from tests.test_main import TestPreview, PreviewWriter
    monkeypatch.setattr(analytics.Analytics, "editor_notes", lambda self, explore=False: NOTES)
    monkeypatch.setattr(analytics.Analytics, "momentum_notes", lambda self: MOMENTUM)
    monkeypatch.setattr(trends.TrendWatch, "block", lambda self: TRENDS)
    monkeypatch.setattr(strategy.Strategist, "editor_block", lambda self: STRAT)
    contexts: list[str] = []
    monkeypatch.setattr(PreviewWriter, "set_editor_context", lambda self, text: contexts.append(text), raising=False)
    TestPreview()._run(settings, tmp_path, {}, kinds="tip")
    return contexts


def test_preview_gives_the_editor_the_same_blocks_as_the_live_bot(settings, tmp_path, clock, monkeypatch):
    settings.strategy_enabled = True
    contexts = _preview_contexts(settings, tmp_path, monkeypatch)
    expected = wmod.editor_context(strategy=STRAT, momentum=MOMENTUM, notes=NOTES, trends=TRENDS)
    assert contexts == [expected]


def test_preview_without_the_agent_has_no_strategy(settings, tmp_path, clock, monkeypatch):
    settings.strategy_enabled = False                  # comme le bot : pas d'agent, pas de consignes
    contexts = _preview_contexts(settings, tmp_path, monkeypatch)
    assert contexts and "STRATEGY FOR CHOOSING" not in contexts[0] and "TAKING OFF" in contexts[0]


# ---------------------------------------------------------------------------
# P3 : la photo et la vidéo, elles aussi, sans porc, drogue, astrologie ni publicité de crédit
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["PHOTO_CHECK_PROMPT", "VIDEO_CHECK_PROMPT"])
@pytest.mark.parametrize("word", ["pork", "drugs", "astrology", "zodiac", "tarot", "loan", "credit"])
def test_media_checks_carry_the_owner_s_list(name, word):
    assert word in getattr(wmod, name)


def test_media_checks_keep_their_old_list():
    for word in ("violence", "weapons", "the military", "the police", "alcohol", "gambling", "nudity", "crypto"):
        assert word in wmod._MEDIA_RULES


# ---------------------------------------------------------------------------
# P4 : le juge des threads, sujets ouverts : la liste du propriétaire, pas « la politique »
# ---------------------------------------------------------------------------
_JUDGE_OLD = "Any mention of crypto, trading or politics disqualifies a candidate."


def test_open_judge_uses_the_owner_s_list():
    judge = wmod._FRENCH_OPEN_SET["JUDGE_SYSTEM_PROMPT"]
    assert _JUDGE_OLD not in judge
    for word in ("sexual content", "gambling", "alcohol", "pork", "drugs", "astrology", "interest-based",
                 "suicide", "sexual violence", "trading tip"):
        assert word in judge


def test_open_judge_never_disqualifies_a_step_to_try():
    # Un thread pas à pas finit sur une étape à essayer : seul l'appel à voter ou à agir en politique est exclu.
    judge = wmod._FRENCH_OPEN_SET["JUDGE_SYSTEM_PROMPT"]
    assert "call to vote or to act" not in judge and "political action" in judge


def test_closed_and_english_judges_unchanged():
    assert _JUDGE_OLD in wmod._FRENCH_SET["JUDGE_SYSTEM_PROMPT"]
    assert _JUDGE_OLD in wmod.JUDGE_SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# P5 : réponses aux commentaires en français — personne ne relit, et la liste fermée complète
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("which", ["_FRENCH_SET", "_FRENCH_OPEN_SET"])
def test_french_reply_prompt_does_not_promise_a_human_check(which):
    text = getattr(wmod, which)["COMMENT_REPLY_PROMPT"]
    assert "The owner validates every reply" not in text
    assert "nobody rereads it" in text


@pytest.mark.parametrize("which", ["_FRENCH_SET", "_FRENCH_OPEN_SET"])
@pytest.mark.parametrize("word", ["religio", "haram", "pork", "interest", "violence", "war", "police", "death"])
def test_french_reply_prompt_skips_the_closed_list(which, word):
    text = getattr(wmod, which)["COMMENT_REPLY_PROMPT"]
    skip = text[text.index("Reply ONLY if"):text.index("How to reply:")]
    assert word in skip


def test_english_reply_prompt_unchanged_for_p5():
    assert "The owner validates every reply before it goes out." in wmod.COMMENT_REPLY_PROMPT
    assert "haram" not in wmod.COMMENT_REPLY_PROMPT


# ---------------------------------------------------------------------------
# P6 : la dernière consigne d'un thread « formation » rappelle la liste vide
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("genre", ["method", "howto"])
def test_lesson_thread_closing_line_allows_the_empty_list(settings, state, items, genre):
    settings.post_language = "fr"
    w, _llm = make_writer(settings, state, {})
    user = w._thread_user(genre, items[:1], [], "")
    closing = user[user.index("Write the thread now"):]
    assert "empty list" in closing
    assert closing.index("empty list") < closing.index("Fill every field")


@pytest.mark.parametrize("genre", ["timely", "future", "weekly"])
def test_story_thread_closing_line_unchanged(settings, state, items, genre):
    w, _llm = make_writer(settings, state, {})
    user = w._thread_user(genre, items[:1], [], "")
    assert "empty list" not in user[user.index("Write the thread now"):]



# ---------------------------------------------------------------------------
# P7 : un thread pas à pas tient en 7 tweets : trois ou quatre étapes
# ---------------------------------------------------------------------------
def test_howto_brief_asks_for_three_or_four_steps():
    brief = FR.PICK_BRIEFS_EXTRA["thread-howto"]
    assert "three to five steps" not in brief and "three or four steps" in brief


@pytest.mark.parametrize("genre", ["method", "howto"])
def test_lesson_angles_fit_in_the_tweet_maximum(genre):
    angle = FR.THREAD_ANGLES[genre]
    assert "three or four steps" in angle.lower()
    assert f"{wmod.THREAD_MAX_TWEETS} tweets in all" in angle


# ---------------------------------------------------------------------------
# P8 : un post qui décolle ne pousse jamais l'émerveillement sur un sujet grave, ni au-dessus d'une règle
# ---------------------------------------------------------------------------
def test_momentum_note_never_pushes_wonder_on_a_sober_subject(settings, state, monkeypatch):
    from bot.analytics import Analytics
    an = Analytics(settings, state, None, None)
    hot = {"text": "Attaque au couteau dans une gare : un robot de sécurité a donné l'alerte en 4 secondes.",
           "topic": "robots", "metrics": {"impressions": 400}}
    monkeypatch.setattr(an, "_posts", lambda days, settled=True: [hot] * 6)
    monkeypatch.setattr(an, "_average_score", lambda posts: 20.0)
    notes = an.momentum_notes()
    assert notes.startswith("TAKING OFF RIGHT NOW")
    assert "same kind of wow" not in notes
    assert "never overrides a rule" in notes
    assert "misfortune" in notes and "wonder" in notes


# ---------------------------------------------------------------------------
# P9 : un tweet de thread (« … ci-dessous. ») n'est jamais un modèle de post simple
# ---------------------------------------------------------------------------
def _best(text, kind):
    return {"text": text, "kind": kind, "impressions": 45, "likes": 0, "replies": 0, "reposts": 1, "bookmarks": 0,
            "lift": 1.6}


def test_style_models_leave_out_threads_and_teasers(settings, state, monkeypatch):
    from bot.analytics import Analytics
    an = Analytics(settings, state, None, None)
    best = [
        _best("Un homme demandait à ChatGPT de l'aider.\n\nIl était en train de faire un AVC.\n\n"
              "Ce qui a donné l'alerte, ci-dessous.", "thread"),
        _best("Le jour de la sortie, comme tout le monde.", "news"),
        _best("Une IA a trouvé la faille.\n\nLa suite ci-dessous.", "reactive"),     # un post qui renvoie plus bas
        _best("Robots at the post office.\n\n4 more below.", "tip"),
    ]
    monkeypatch.setattr(an, "what_works", lambda: {"best": best, "hooks": {}})
    notes = an.style_notes()
    assert "Le jour de la sortie" in notes
    assert "ci-dessous" not in notes and "AVC" not in notes and "more below" not in notes


def test_style_models_are_left_out_when_only_threads_are_best(settings, state, monkeypatch):
    from bot.analytics import Analytics
    an = Analytics(settings, state, None, None)
    monkeypatch.setattr(an, "what_works", lambda: {"best": [_best("Billy.\n\n5 autres ci-dessous.", "thread")],
                                                   "hooks": {}})
    assert "OUR BEST RECENT POSTS" not in an.style_notes()


# ---------------------------------------------------------------------------
# P10 : des exemples en français dans les consignes françaises
# ---------------------------------------------------------------------------
_ENGLISH_EXAMPLES = ("How does a car know", "15 feet per second", "\"How it works\"", "\"Before: …\"",
                     "\"A human: …\"", "a soft robot, made of")


@pytest.mark.parametrize("which", ["_FRENCH_SET", "_FRENCH_OPEN_SET"])
def test_french_explainer_has_french_examples(which):
    text = getattr(wmod, which)["EXPLAINER_PROMPT"]
    for english in _ENGLISH_EXAMPLES:
        assert english not in text
    assert "« Avant : … » / « Maintenant : … »" in text and "mètres par seconde" in text


def test_english_explainer_keeps_its_examples():
    for english in _ENGLISH_EXAMPLES:
        assert english in wmod.EXPLAINER_PROMPT


def _tip_user(settings, state, items, fr: bool) -> str:
    settings.post_language = "fr" if fr else "en"
    w, _llm = make_writer(settings, state, {})
    return w._post_user("tip", items[:1], [], "", polls_left=2)


def test_french_tip_and_poll_examples(settings, state, items):
    user = _tip_user(settings, state, items, fr=True)
    assert "Soon, you won't need a controller" not in user and "Exciting or terrifying?" not in user
    assert "« Bientôt, vous n'aurez plus besoin de manette pour jouer. »" in user
    assert "« Génial ou flippant ? »" in user


def test_english_tip_and_poll_examples_unchanged(settings, state, items):
    user = _tip_user(settings, state, items, fr=False)
    assert "Soon, you won't need a controller to play video games." in user
    assert "\"Exciting or terrifying?\", \"Would you use it?\"" in user
