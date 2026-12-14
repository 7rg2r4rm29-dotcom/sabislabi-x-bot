"""Suites de la revue des consignes françaises : règle du vendeur limitée aux histoires d'argent ou
de méthode, relance d'un thread « histoire » vide, contrôles des réponses, tendances, promesses de
gain faites au lecteur, chiffres à la française dans les consignes, débuts de posts accentués.
Aucun appel réseau."""
from __future__ import annotations

import pytest

from bot import filters
from bot import prompts_fr as FR
from bot import writer as wmod
from tests.test_writer import FC_OK, items, make_writer, only, thread_flow, thread_resp  # noqa: F401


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
# 1. La règle du vendeur ne vaut que pour une histoire d'argent ou de méthode
# ---------------------------------------------------------------------------
class TestSellerRuleScope:
    def seller_line(self) -> str:
        return next(ln for ln in FR.TRUTH_PILLAR.splitlines() if "sells a course" in ln)

    def test_scoped_to_money_or_method_stories(self):
        line = self.seller_line()
        assert line.startswith("- In a money or method story (how a real person earns money or an audience)")

    def test_no_empty_thread_order_outside_the_method_angle(self):
        assert "return no tweets" not in FR.TRUTH_PILLAR
        for prompt in (wmod.SYSTEM_PROMPT_FR, wmod.THREAD_SYSTEM_PROMPT_FR, wmod.EXPLAINER_PROMPT_FR):
            assert "return no tweets" not in prompt
        assert "return no tweets" in FR.THREAD_ANGLES["method"]
        assert "return no tweets" not in FR.THREAD_ANGLES["howto"]

    def test_still_reaches_the_writers(self):
        for prompt in (wmod.SYSTEM_PROMPT_FR, wmod.THREAD_SYSTEM_PROMPT_FR, wmod.EXPLAINER_PROMPT_FR):
            assert self.seller_line() in prompt
        for prompt in (wmod.SYSTEM_PROMPT, wmod.THREAD_SYSTEM_PROMPT, wmod.EXPLAINER_PROMPT):
            assert "sells a course" not in prompt


# ---------------------------------------------------------------------------
# 2. Un thread « histoire » vide est relancé sans être poussé vers la même histoire
# ---------------------------------------------------------------------------
class TestEmptyStoryThreadFeedback:
    @pytest.mark.parametrize("genre", ["timely", "future", "weekly"])
    def test_feedback_allows_another_story_or_nothing(self, fr, state, items, genre):
        w, llm = make_writer(fr, state, thread_flow({genre: [empty_thread("vendeur de formation"),
                                                             thread_resp(genre)]}))
        only(w, genre)
        assert w.draft_thread(items, [], "") is not None
        calls = [c for c in llm.calls if c["label"] == f"thread-{genre}"]
        assert len(calls) == 2                       # la relance reste
        fb = calls[1]["user"][calls[1]["user"].index("YOUR PREVIOUS ANSWER"):]
        assert "write 4 to 7" not in fb
        assert "another of the stories" in fb and "return no tweets again" in fb

    def test_third_try_still_possible(self, fr, state, items):
        # Le cas du 10/12 : vide au premier essai, réussi au troisième.
        w, llm = make_writer(fr, state, thread_flow({"timely": [empty_thread(), empty_thread(),
                                                                thread_resp("timely")]}))
        only(w, "timely")
        assert w.draft_thread(items, [], "") is not None
        assert llm.labels().count("thread-timely") == 3

    def test_short_thread_keeps_its_feedback(self, fr, state, items):
        w, llm = make_writer(fr, state, thread_flow({"timely": [thread_resp("timely", n=3), thread_resp("timely")]}))
        only(w, "timely")
        assert w.draft_thread(items, [], "") is not None
        calls = [c for c in llm.calls if c["label"] == "thread-timely"]
        assert "the thread had only 3 usable tweets: write 4 to 7" in calls[1]["user"]

    def test_english_unchanged(self, settings, state, items):
        w, llm = make_writer(settings, state, thread_flow({"timely": [empty_thread(), thread_resp("timely")]}))
        only(w, "timely")
        assert w.draft_thread(items, [], "") is not None
        calls = [c for c in llm.calls if c["label"] == "thread-timely"]
        assert "the thread had only 0 usable tweets: write 4 to 7" in calls[1]["user"]
