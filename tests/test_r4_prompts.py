"""Relecture indépendante, 4e tour : les consignes (compte en français, sujets ouverts), le
contexte de la rédaction en chef, les notes de performance. Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import prompts_fr as FR
from bot import writer as wmod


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
