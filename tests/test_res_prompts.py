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
