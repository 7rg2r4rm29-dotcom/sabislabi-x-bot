"""Boucle principale (bot/scheduler.py) : créneaux, réactif, pause, rapports.

Doublures maison pour Writer / NewsHub / Approvals / Publisher / CommentDesk /
Radar / Analytics : ces tests ne dépendent pas des autres modules (écrits en
parallèle). Un test d'intégration utilise les vrais Approvals / Publisher
s'ils s'importent.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

import pytest

from bot import scheduler as sched
from bot import utils
from bot.config import Slot, parse_post_slots, parse_thread_slots
from bot.models import Draft, NewsItem, Visual
from bot.scheduler import SLOT_FAILED, SLOT_PENDING, SLOT_SKIPPED, Bot, NullTelegram
from bot.utils import iso, parse_iso
from tests.fakes import FakeTelegram, FakeX, callback_data_for

from datetime import time as dtime


# ---------------------------------------------------------------------------
# Doublures
# ---------------------------------------------------------------------------
def _news_item(i: int = 1) -> NewsItem:
    return NewsItem(id=f"n{i}", title=f"Title {i}", summary="summary", url=f"https://openai.com/{i}",
                    source="OpenAI", published=utils.now_local() - timedelta(hours=1), official=True)


class StubNews:
    def __init__(self, items=None) -> None:
        self.items = items if items is not None else [_news_item(1), _news_item(2)]
        self.calls: list[dict] = []

    def collect(self, max_age_hours: float = 36, use_x: bool = True):
        self.calls.append({"max_age_hours": max_age_hours, "use_x": use_x})
        return list(self.items)


class StubWriter:
    """Chaque méthode de rédaction renvoie la prochaine valeur de sa file
    (ou un brouillon par défaut quand la file est vide)."""

    def __init__(self) -> None:
        self.queues: dict[str, list] = {"post": [], "thread": [], "reactive": []}
        self.default_post = True
        self.default_thread = True
        self.default_reactive = False
        self.calls: list[tuple] = []
        self.during_draft = None   # callable() appelé pendant une rédaction

    def _next(self, family: str, kind: str):
        if self.during_draft:
            self.during_draft()
        q = self.queues[family]
        if q:
            v = q.pop(0)
            return v(kind) if callable(v) else v
        enabled = {"post": self.default_post, "thread": self.default_thread,
                   "reactive": self.default_reactive}[family]
        if not enabled:
            return None
        texts = [f"{kind} tweet {i}" for i in range(1, 6)] if family == "thread" else [f"{kind} text"]
        return Draft(kind=kind, texts=texts, angle="tutorial" if family == "thread" else "",
                     reason="stub")

    def draft_post(self, kind, news, notes, perf):
        self.calls.append(("draft_post", kind, len(news), tuple(notes), perf))
        return self._next("post", kind)

    def draft_thread(self, news, notes, perf):
        self.calls.append(("draft_thread", "thread", len(news), tuple(notes), perf))
        return self._next("thread", "thread")

    def draft_reactive(self, news, notes, perf):
        self.calls.append(("draft_reactive", "reactive", len(news), tuple(notes), perf))
        return self._next("reactive", "reactive")

    def fallback_post(self, kind):
        self.calls.append(("fallback_post", kind))
        return Draft(kind=kind, texts=[f"fallback {kind}"], from_fallback=True, reason="secours")

    def draft_comment_reply(self, my_post_text, commenter, comment_text):
        self.calls.append(("draft_comment_reply", my_post_text, commenter, comment_text))
        return "thanks!"

    def draft_radar_reply(self, author, post_text, age_min, likes):
        self.calls.append(("draft_radar_reply", author, post_text, age_min, likes))
        return "good point", "add"

    def names(self) -> list[str]:
        return [c[0] for c in self.calls]


class StubApprovals:
    def __init__(self, state) -> None:
        self.state = state
        self.created: list[dict] = []
        self.notes: list[str] = []
        self.silent: list[bool] = []
        self.polls = 0
        self.expires = 0

    def create_post_item(self, draft, *, slot_key, slot_date, publish_at, expires_at,
                         image_path=None, image_kind=None, image_path2=None):
        meta = {"from_fallback": draft.from_fallback, "angle": draft.angle}
        if image_path2:
            meta["second_image"] = image_path2
        item = self.state.new_item(draft.kind, draft.texts, slot_key=slot_key, slot_date=slot_date,
                                   publish_at=iso(publish_at), expires_at=iso(expires_at),
                                   image_path=image_path, image_kind=image_kind, poll=draft.poll,
                                   meta=meta)
        self.created.append(item)
        return item

    def poll(self):
        self.polls += 1
        return 0

    def expire_due(self):
        self.expires += 1
        return 0

    def notify(self, text, silent=False):
        self.notes.append(text)
        self.silent.append(silent)
        return 1

    def refresh_card(self, item):
        pass


class Counter:
    def __init__(self, name: str = "", fail: bool = False) -> None:
        self.n = 0
        self.fail = fail
        self.name = name

    def __call__(self):
        self.n += 1
        if self.fail:
            raise RuntimeError(f"{self.name} en panne")
        return 0


class StubPublisher:
    def __init__(self) -> None:
        self.publish_due = Counter("publish")


class StubDesk:
    def __init__(self, fail: bool = False) -> None:
        self.check = Counter("check", fail)


class StubAnalytics:
    def __init__(self) -> None:
        self.refreshes = 0
        self.daily = 0
        self.weekly = 0

    def refresh_metrics(self):
        self.refreshes += 1
        return 3

    def performance_notes(self):
        return "tutorials do 2x better"

    def daily_report(self):
        self.daily += 1
        return "☀️ Récap"

    def weekly_report(self):
        self.weekly += 1
        return "📊 Bilan"


SHOT_URL = "https://www.theverge.com/2026/10/15/robot-folds-laundry"


def _shot_draft(kind: str = "tip", text: str = "A robot just folded a whole basket of laundry, alone.",
                **kw) -> Draft:
    """Brouillon tel que le Writer le rend : une actu citée, et sa page à capturer."""
    src = NewsItem(id="s1", title="A home robot folds laundry on its own", summary="", url=SHOT_URL,
                   source="The Verge", published=utils.now_local() - timedelta(hours=2))
    kw.setdefault("visual", Visual("shot", SHOT_URL))
    return Draft(kind=kind, texts=[text], sources=[src], reason="le robot", hook="IT CAN DO WHAT?", **kw)


class VisualRecorder:
    def __init__(self, result=(None, None)) -> None:
        self.calls: list[tuple] = []
        self.result = result

    def __call__(self, settings, draft, writer, tag):
        self.calls.append((draft.kind, tag))
        return self.result


@pytest.fixture
def parts(state, budget):
    return {
        "writer": StubWriter(), "news": StubNews(), "approvals": StubApprovals(state),
        "publisher": StubPublisher(), "comments": StubDesk(), "radar": StubDesk(),
        "analytics": StubAnalytics(), "visual": VisualRecorder(),
    }


def make_bot(settings, state, budget, parts, **over) -> Bot:
    p = dict(parts)
    p.update(over)
    return Bot(settings, llm=object(), x=FakeX(), telegram=FakeTelegram(), news=p["news"], state=state,
               writer=p["writer"], approvals=p["approvals"], publisher=p["publisher"],
               comments=p["comments"], radar=p["radar"], analytics=p["analytics"], budget=budget,
               prepare_visual=p["visual"], rng=random.Random(0))


# ---------------------------------------------------------------------------
# Créneaux
# ---------------------------------------------------------------------------
class TestPlanSlots:
    def test_gm_drafted_evening_before_at_lead_time(self, settings, state, budget, parts, clock):
        # gm@08:00, avance par défaut 660 min → rédigé la veille à 21:00.
        assert settings.lead_for("gm") == 660
        bot = make_bot(settings, state, budget, parts)
        clock(20, 59)
        assert bot.plan_slots() == 0
        assert parts["approvals"].created == []
        clock(21, 0)
        assert bot.plan_slots() == 1
        item = parts["approvals"].created[0]
        assert item["kind"] == "gm"
        assert item["slot_date"] == "2026-10-16"
        assert item["slot_key"] == "gm-0800"
        assert parse_iso(item["publish_at"]) == datetime(2026, 10, 16, 8, 0, tzinfo=utils.tz())
        assert parse_iso(item["expires_at"]) == datetime(2026, 10, 16, 10, 0, tzinfo=utils.tz())
        assert state.slot_item_id("2026-10-16", "gm-0800") == item["id"]
        # notes perso et notes de performance transmises au Writer
        assert parts["writer"].calls[0][4] == "tutorials do 2x better"

    def test_no_duplicate_drafting(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        assert bot.plan_slots() == 1
        clock(21, 1)
        assert bot.plan_slots() == 0
        clock(23, 59)
        assert bot.plan_slots() == 0
        assert parts["writer"].names().count("draft_post") == 1
        assert len(parts["approvals"].created) == 1

    def test_slot_marked_pending_before_drafting(self, settings, state, budget, parts, clock):
        seen = []
        parts["writer"].during_draft = lambda: seen.append(state.slot_item_id("2026-10-16", "gm-0800"))
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        bot.plan_slots()
        assert seen == [SLOT_PENDING]

    def test_fallback_when_writer_fails_twice(self, settings, state, budget, parts, clock):
        parts["writer"].default_post = False
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        assert bot.plan_slots() == 1
        assert parts["writer"].names() == ["draft_post", "draft_post", "fallback_post"]
        item = parts["approvals"].created[0]
        assert item["texts"] == ["fallback gm"]
        assert item["meta"]["from_fallback"] is True

    def test_second_try_succeeds_without_fallback(self, settings, state, budget, parts, clock):
        parts["writer"].queues["post"] = [None, Draft(kind="gm", texts=["gm second try"])]
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        bot.plan_slots()
        assert parts["writer"].names() == ["draft_post", "draft_post"]
        assert parts["approvals"].created[0]["texts"] == ["gm second try"]

    def test_window_closes_after_grace(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        # tip@13:30 : rédaction dès 11:00, plus rien après 15:30 (13:30 + 120 min).
        clock(15, 31)
        assert bot.plan_slots() == 0
        clock(15, 29)
        assert bot.plan_slots() == 1
        assert parts["approvals"].created[0]["kind"] == "tip"

    def test_late_drafting_keeps_publish_time_and_expiry(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(14, 0)  # bot redémarré après l'heure du tip de 13:30
        bot.plan_slots()
        item = parts["approvals"].created[0]
        assert item["kind"] == "tip"
        assert parse_iso(item["publish_at"]) == datetime(2026, 10, 15, 13, 30, tzinfo=utils.tz())
        assert parse_iso(item["expires_at"]) == datetime(2026, 10, 15, 15, 30, tzinfo=utils.tz())

    def test_jitter_within_bounds(self, settings, state, budget, parts, clock):
        settings.publish_jitter_minutes = 4
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        bot.plan_slots()
        pa = parse_iso(parts["approvals"].created[0]["publish_at"])
        occ = datetime(2026, 10, 16, 8, 0, tzinfo=utils.tz())
        assert occ <= pa <= occ + timedelta(minutes=4)

    def test_thread_slot_only_on_its_weekday(self, settings, state, budget, parts, clock):
        settings.post_slots = []
        bot = make_bot(settings, state, budget, parts)
        # Jeudi 15/10 à 11:00 : pas de thread (tue@15:00, sun@18:00).
        clock(11, 0, day=15)
        assert bot.plan_slots() == 0
        # Mardi 20/10 : thread de 15:00 rédigé dès 11:00 (avance 240 min).
        clock(10, 59, day=20)
        assert bot.plan_slots() == 0
        clock(11, 0, day=20)
        assert bot.plan_slots() == 1
        item = parts["approvals"].created[0]
        assert item["kind"] == "thread"
        assert item["slot_key"] == "thread-tue-1500"
        assert item["slot_date"] == "2026-10-20"
        assert parts["writer"].names() == ["draft_thread"]
        # Dimanche 18/10 à 14:00 : thread de 18:00.
        clock(14, 0, day=18)
        assert bot.plan_slots() == 1
        assert parts["approvals"].created[-1]["slot_key"] == "thread-sun-1800"

    def test_thread_skipped_when_nothing_solid(self, settings, state, budget, parts, clock):
        settings.post_slots = []
        parts["writer"].default_thread = False
        bot = make_bot(settings, state, budget, parts)
        clock(11, 0, day=20)
        assert bot.plan_slots() == 1
        assert parts["approvals"].created == []
        assert parts["writer"].names() == ["draft_thread", "draft_thread"]   # jamais de texte de secours
        assert state.slot_item_id("2026-10-20", "thread-tue-1500") == SLOT_SKIPPED
        assert any("Thread" in n and "sauté" in n for n in parts["approvals"].notes)
        clock(11, 30, day=20)
        assert bot.plan_slots() == 0

    def test_one_drafting_per_call(self, settings, state, budget, parts, clock):
        # Mardi 20/10 à 13:30 : le tip de 13:30 ET le thread de 17:30 sont dus.
        settings.thread_slots = parse_thread_slots("tue@17:30")
        bot = make_bot(settings, state, budget, parts)
        clock(13, 30, day=20)
        assert bot.plan_slots() == 1
        assert [i["kind"] for i in parts["approvals"].created] == ["tip"]
        assert bot.plan_slots() == 1
        assert [i["kind"] for i in parts["approvals"].created] == ["tip", "thread"]
        assert bot.plan_slots() == 0

    def test_unexpected_error_marks_slot_failed(self, settings, state, budget, parts, clock):
        def boom(kind):
            raise RuntimeError("bug")
        parts["writer"].default_post = False
        parts["writer"].fallback_post = lambda kind: boom(kind)
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        assert bot.plan_slots() == 1
        assert state.slot_item_id("2026-10-16", "gm-0800") == SLOT_FAILED
        assert any("rédaction impossible" in n for n in parts["approvals"].notes)
        assert bot.plan_slots() == 0

    def test_screenshot_is_taken_and_attached(self, settings, state, budget, parts, clock):
        """Le brouillon désigne la page de l'actu citée ; le planificateur en fait prendre la capture."""
        parts["writer"].queues["post"] = [_shot_draft()]
        parts["visual"].result = ("/tmp/shot.jpg", "shot")
        bot = make_bot(settings, state, budget, parts)
        clock(11, 0)                                       # tip de 13:30 : rédigé dès 11:00
        assert bot.plan_slots() == 1
        item = parts["approvals"].created[0]
        assert item["kind"] == "tip"
        assert item["image_path"] == "/tmp/shot.jpg" and item["image_kind"] == "shot"
        assert parts["visual"].calls == [("tip", "tip_2026-10-15")]

    def test_ai_photo_is_attached_too(self, settings, state, budget, parts, clock):
        parts["writer"].queues["post"] = [_shot_draft(visual=Visual("ai", "a robot folding a shirt"))]
        parts["visual"].result = ("/tmp/ai.png", "ai")
        bot = make_bot(settings, state, budget, parts)
        clock(11, 0)
        bot.plan_slots()
        assert parts["approvals"].created[0]["image_kind"] == "ai"

    def test_no_visual_no_image(self, settings, state, budget, parts, clock):
        """Pas de page désignée (actu sur X, captures coupées…) : le post part en texte seul,
        sans même lancer le navigateur."""
        parts["writer"].queues["post"] = [_shot_draft(visual=None)]
        parts["visual"].result = ("/tmp/shot.jpg", "shot")
        bot = make_bot(settings, state, budget, parts)
        clock(11, 0)
        bot.plan_slots()
        assert parts["visual"].calls == []
        item = parts["approvals"].created[0]
        assert item["image_path"] is None and item["image_kind"] is None

    def test_no_visual_for_poll(self, settings, state, budget, parts, clock):
        parts["writer"].queues["post"] = [_shot_draft(text="Would you let a robot fold your clothes?",
                                                      poll={"options": ["Yes", "No"]})]
        parts["visual"].result = ("/tmp/shot.jpg", "shot")
        bot = make_bot(settings, state, budget, parts)
        clock(11, 0)
        bot.plan_slots()
        assert parts["visual"].calls == []
        assert parts["approvals"].created[0]["image_path"] is None

    def test_visual_crash_never_blocks_the_post(self, settings, state, budget, parts, clock):
        def crash(*a):
            raise RuntimeError("chromium")
        parts["writer"].queues["post"] = [_shot_draft()]
        bot = make_bot(settings, state, budget, parts, visual=crash)
        clock(11, 0)
        assert bot.plan_slots() == 1
        item = parts["approvals"].created[0]
        assert item["image_path"] is None and item["image_kind"] is None
        assert state.slot_item_id("2026-10-15", "tip-1330") == item["id"]

    @pytest.mark.parametrize("bad", [None, "/tmp/shot.jpg", ("/tmp/shot.jpg",), ("/tmp/a.jpg", "shot", "x", "y"),
                                     ["/tmp/shot.jpg", "shot"], (None, "shot"), ("", "shot"), (None, "photo", "/f.jpg")])
    def test_bad_visual_return_never_blocks_the_post(self, settings, state, budget, parts, clock, bad):
        parts["writer"].queues["post"] = [_shot_draft()]
        bot = make_bot(settings, state, budget, parts, visual=VisualRecorder(bad))
        clock(11, 0)
        assert bot.plan_slots() == 1
        item = parts["approvals"].created[0]
        assert item["texts"] == ["A robot just folded a whole basket of laundry, alone."]
        assert item["image_path"] is None and item["image_kind"] is None

    def test_visual_helper(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        parts["visual"].result = ("/tmp/shot.jpg", "shot")
        assert bot._visual(_shot_draft(), "t") == ("/tmp/shot.jpg", "shot", None)
        assert bot._visual(_shot_draft(visual=None), "t") == (None, None, None)
        assert bot._visual(_shot_draft(poll={"options": ["a", "b"]}), "t") == (None, None, None)
        assert bot._visual(object(), "t") == (None, None, None)      # objet sans champ visual
        assert parts["visual"].calls == [("tip", "t")]
        # La 2e image (drapeau, logo) ne va qu'avec une photo : X ne mélange pas vidéo et photos.
        parts["visual"].result = ("/tmp/p.jpg", "photo", "/tmp/flag.jpg")
        assert bot._visual(_shot_draft(), "t") == ("/tmp/p.jpg", "photo", "/tmp/flag.jpg")
        parts["visual"].result = ("/tmp/c.mp4", "video", "/tmp/flag.jpg")
        assert bot._visual(_shot_draft(), "t") == ("/tmp/c.mp4", "video", None)

    def test_second_image_reaches_the_item(self, settings, state, budget, parts, clock):
        parts["writer"].queues["post"] = [_shot_draft()]
        bot = make_bot(settings, state, budget, parts, visual=VisualRecorder(("/tmp/p.jpg", "photo", "/tmp/logo.jpg")))
        clock(11, 0)
        assert bot.plan_slots() == 1
        item = parts["approvals"].created[0]
        assert item["image_path"] == "/tmp/p.jpg" and item["meta"]["second_image"] == "/tmp/logo.jpg"

    @pytest.mark.parametrize("kind,mode", [("tip", "telegram"), ("news", "telegram"), ("tip", "auto"),
                                           ("news", "auto"), ("gm", "auto")])
    def test_slot_skipped_when_nothing_is_drafted(self, settings, state, budget, parts, clock, kind, mode):
        """Pas de texte bouche-trou : sans histoire assez forte, le créneau est sauté."""
        settings.approval_mode = mode
        settings.post_slots = parse_post_slots(f"{kind}@13:30")
        settings.thread_slots = []
        parts["writer"].default_post = False
        bot = make_bot(settings, state, budget, parts)
        clock(13, 0)
        assert bot.plan_slots() == 1
        assert parts["writer"].names() == ["draft_post", "draft_post"]    # deux essais, jamais de secours
        assert parts["approvals"].created == []
        assert state.slot_item_id("2026-10-15", f"{kind}-1330") == SLOT_SKIPPED
        assert len(parts["approvals"].notes) == 1 and "créneau sauté" in parts["approvals"].notes[0]
        assert parts["approvals"].silent == [True]
        clock(13, 10)
        assert bot.plan_slots() == 0                                      # pas de nouvel essai

    def test_only_gm_keeps_its_fallback_and_only_with_telegram(self, settings, state, budget, parts, clock):
        settings.post_slots = parse_post_slots("gm@13:30")
        settings.thread_slots = []
        parts["writer"].default_post = False
        bot = make_bot(settings, state, budget, parts)
        clock(13, 0)
        assert bot.plan_slots() == 1
        assert parts["writer"].names() == ["draft_post", "draft_post", "fallback_post"]
        item = parts["approvals"].created[0]
        assert item["meta"]["from_fallback"] is True and item["image_path"] is None
        assert parts["visual"].calls == []                                 # le texte de secours n'a pas d'image

    def test_slot_late_evening_survives_midnight(self, settings, state, budget, parts, clock):
        settings.post_slots = parse_post_slots("news@23:30")
        settings.thread_slots = []
        bot = make_bot(settings, state, budget, parts)
        clock(0, 30, day=16)   # créneau de la veille, encore dans son délai de validation
        assert bot.plan_slots() == 1
        assert parts["approvals"].created[0]["slot_date"] == "2026-10-15"


class TestRecoverPendingSlots:
    def test_pending_without_item_is_retried_once(self, settings, state, budget, parts, clock):
        clock(21, 5)
        state.mark_slot("2026-10-16", "gm-0800", SLOT_PENDING)
        make_bot(settings, state, budget, parts)
        assert state.slot_item_id("2026-10-16", "gm-0800") is None
        # nouveau plantage pendant la même rédaction → abandon
        state.mark_slot("2026-10-16", "gm-0800", SLOT_PENDING)
        make_bot(settings, state, budget, parts)
        assert state.slot_item_id("2026-10-16", "gm-0800") == SLOT_FAILED

    def test_pending_with_existing_item_is_attached(self, settings, state, budget, parts, clock):
        clock(21, 5)
        it = state.new_item("gm", ["gm"], slot_key="gm-0800", slot_date="2026-10-16")
        state.mark_slot("2026-10-16", "gm-0800", SLOT_PENDING)
        make_bot(settings, state, budget, parts)
        assert state.slot_item_id("2026-10-16", "gm-0800") == it["id"]


# ---------------------------------------------------------------------------
# Réactif
# ---------------------------------------------------------------------------
class TestReactive:
    def _bot(self, settings, state, budget, parts):
        parts["writer"].default_reactive = True
        return make_bot(settings, state, budget, parts)

    def test_creates_item_between_slots(self, settings, state, budget, parts, clock):
        bot = self._bot(settings, state, budget, parts)
        now = clock(16, 0)   # 150 min après 13:30, 120 min avant 18:00
        assert bot.maybe_reactive() == 1
        item = parts["approvals"].created[0]
        assert item["kind"] == "reactive"
        assert item["slot_key"] is None
        assert parse_iso(item["publish_at"]) == now
        assert parse_iso(item["expires_at"]) == now + timedelta(minutes=180)
        assert state.count("reactive") == 1

    def test_disabled(self, settings, state, budget, parts, clock):
        settings.reactive_enabled = False
        bot = self._bot(settings, state, budget, parts)
        clock(16, 0)
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == []

    def test_outside_window(self, settings, state, budget, parts, clock):
        bot = self._bot(settings, state, budget, parts)
        clock(7, 30)    # fenêtre 08:00-01:00 (journée européenne + journée américaine)
        assert bot.maybe_reactive() == 0
        clock(2, 0)
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == []

    def test_too_close_to_a_slot(self, settings, state, budget, parts, clock):
        bot = self._bot(settings, state, budget, parts)
        clock(13, 0)    # 30 min avant le tip de 13:30 (écart mini 45)
        assert bot.maybe_reactive() == 0
        clock(14, 0)    # 30 min après
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == []

    def test_gap_with_a_scheduled_post_has_its_own_setting(self, settings, state, budget, parts, clock):
        """REACTIVE_SLOT_GAP_MINUTES (accord du propriétaire, 19/11/2026) : une vraie nouvelle
        n'attend plus une heure parce qu'un post prévu est proche ; un petit écart suffit."""
        settings.reactive_slot_gap_min = 10
        bot = self._bot(settings, state, budget, parts)
        clock(13, 21)   # 9 min avant le tip de 13:30 : trop près
        assert bot.maybe_reactive() == 0
        clock(13, 39)   # 9 min après : encore trop près
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == []
        clock(13, 40)   # 10 min après : l'actu chaude est de nouveau regardée
        assert bot.maybe_reactive() == 1
        assert parts["approvals"].created[0]["kind"] == "reactive"

    def test_no_gap_at_all_with_scheduled_posts(self, settings, state, budget, parts, clock):
        settings.reactive_slot_gap_min = 0
        bot = self._bot(settings, state, budget, parts)
        clock(13, 30)   # à l'heure même du tip
        assert bot.maybe_reactive() == 1

    def test_gap_between_two_breaking_posts_is_not_shortened(self, settings, state, budget, parts, clock):
        settings.reactive_max_per_day = 3
        settings.reactive_slot_gap_min = 0
        bot = self._bot(settings, state, budget, parts)
        clock(15, 50)
        state.new_item("reactive", ["earlier"])
        clock(16, 49)   # 59 min après un post « à chaud » : REACTIVE_MIN_GAP_MINUTES (60) vaut toujours
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == []
        clock(16, 50)
        assert bot.maybe_reactive() == 1

    @pytest.mark.parametrize("setting, gap", [(None, 60), (10, 10), (0, 0), (-5, 0), ("15", 15), ("x", 60)])
    def test_slot_gap_values(self, settings, state, budget, parts, setting, gap):
        settings.reactive_slot_gap_min = setting
        assert make_bot(settings, state, budget, parts)._slot_gap() == gap
        settings.reactive_min_gap_min = 45                       # sans réglage propre : le même écart
        assert make_bot(settings, state, budget, parts)._slot_gap() == (45 if gap == 60 else gap)

    def test_interval_between_checks(self, settings, state, budget, parts, clock):
        parts["writer"].default_reactive = False   # Claude dit « non »
        bot = make_bot(settings, state, budget, parts)
        clock(16, 0)
        assert bot.maybe_reactive() == 0
        assert parts["writer"].names() == ["draft_reactive"]
        parts["writer"].default_reactive = True
        clock(16, 10)   # < 20 min depuis le dernier essai
        assert bot.maybe_reactive() == 0
        assert parts["writer"].names() == ["draft_reactive"]

    def test_daily_cap(self, settings, state, budget, parts, clock):
        settings.reactive_max_per_day = 1
        bot = self._bot(settings, state, budget, parts)
        clock(10, 0)
        state.incr("reactive")
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == []

    def test_recent_reactive_item_blocks(self, settings, state, budget, parts, clock):
        settings.reactive_max_per_day = 3
        bot = self._bot(settings, state, budget, parts)
        clock(15, 50)
        state.new_item("reactive", ["earlier"])
        clock(16, 0)
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == []

    def test_force_ignores_window_but_not_cap(self, settings, state, budget, parts, clock):
        bot = self._bot(settings, state, budget, parts)
        settings.reactive_max_per_day = 1
        clock(23, 40)
        assert bot.maybe_reactive(force=True) == 1
        assert bot.maybe_reactive(force=True) == 0   # plafond 1/jour


# ---------------------------------------------------------------------------
# Actus lues pour chaque type de post (fenêtre + sélection)
# ---------------------------------------------------------------------------
class WindowNews(StubNews):
    """Note la fenêtre demandée (None = pas précisée : l'actu fraîche par défaut du NewsHub)
    et la sélection demandée à top_for."""

    def __init__(self, items=None, fail_collect=False, fail_pick=False) -> None:
        super().__init__(items)
        self.fail_collect, self.fail_pick = fail_collect, fail_pick
        self.picks: list[tuple[str, int]] = []

    def collect(self, max_age_hours=None, use_x: bool = True):
        self.calls.append({"max_age_hours": max_age_hours, "use_x": use_x})
        if self.fail_collect:
            raise RuntimeError("réseau")
        return list(self.items)

    def top_for(self, kind, items, n):
        self.picks.append((kind, n))
        if self.fail_pick:
            raise RuntimeError("tri")
        return list(items)[:1]


class TestNewsWindows:
    def test_constants(self):
        from bot import writer
        assert sched.FUTURE_NEWS_HOURS == 96
        assert sched.NEWS_PER_POST == sched.NEWS_PER_THREAD == writer.MAX_ITEMS_PICK == 120
        assert sched.WEEKLY_RECAP_WEEKDAYS == writer.WEEKLY_RECAP_WEEKDAYS == (4, 5, 6)

    @pytest.mark.parametrize("kind,day,hours,picker", [
        ("tip", 15, 96, "tip"),            # « le futur arrive » : 4 jours d'actu, fraîcheur lente
        ("tip", 16, 96, "tip"),            # … même en fin de semaine
        ("news", 15, None, "news"),        # l'histoire du jour : l'actu fraîche
        ("reactive", 15, None, "reactive"),
        ("gm", 15, None, "gm"),
        ("thread", 15, 96, "thread"),      # jeudi
        ("thread", 20, 96, "thread"),      # mardi
        ("thread", 16, 168, "weekly"),     # vendredi : la semaine en revue, classée par intérêt seul
        ("thread", 17, 168, "weekly"),     # samedi
        ("thread", 18, 168, "weekly"),     # dimanche
    ])
    def test_window_and_selection_per_kind(self, settings, state, budget, parts, clock, kind, day, hours,
                                           picker):
        clock(10, 0, day=day)
        news = WindowNews()
        bot = make_bot(settings, state, budget, parts, news=news)
        got = bot._news(kind)
        assert news.calls == [{"max_age_hours": hours, "use_x": True}]
        assert news.picks == [(picker, 120)]
        assert got == news.items[:1]

    def test_slot_drafting_uses_the_window_of_its_kind(self, settings, state, budget, parts, clock):
        news = WindowNews()
        bot = make_bot(settings, state, budget, parts, news=news)
        clock(11, 0)                                        # tip de 13:30
        bot.plan_slots()
        assert news.calls == [{"max_age_hours": 96, "use_x": True}] and news.picks == [("tip", 120)]
        assert parts["writer"].calls[0][:3] == ("draft_post", "tip", 1)

    def test_regenerate_reads_the_same_window_without_paid_x_reads(self, settings, state, budget, parts,
                                                                    clock):
        news = WindowNews()
        bot = make_bot(settings, state, budget, parts, news=news)
        clock(10, 0, day=18)                                # dimanche
        bot.regenerate({"id": "t1", "kind": "thread"})
        assert news.calls == [{"max_age_hours": 168, "use_x": False}] and news.picks == [("weekly", 120)]

    def test_selection_failure_keeps_the_whole_list(self, settings, state, budget, parts, clock):
        news = WindowNews(fail_pick=True)
        bot = make_bot(settings, state, budget, parts, news=news)
        assert bot._news("news") == news.items

    def test_collection_failure_gives_no_news(self, settings, state, budget, parts, clock):
        news = WindowNews(fail_collect=True)
        bot = make_bot(settings, state, budget, parts, news=news)
        assert bot._news("tip") == [] and news.picks == []


# ---------------------------------------------------------------------------
# « Ça vient de tomber » : le déclencheur (avant même de demander à Claude)
# ---------------------------------------------------------------------------
def _fresh(iid: str, title: str, *, hours: float = 1.0, official: bool = False, engagement: int = 0,
           summary: str = "", published=True) -> NewsItem:
    return NewsItem(id=iid, title=title, summary=summary, url=f"https://news.example.com/{iid or 'x'}",
                    source="Example", official=official, engagement=engagement,
                    published=(utils.now_local() - timedelta(hours=hours)) if published else None)


class TestBreakingTrigger:
    def test_appeal_is_the_audience_factor(self, clock):
        assert Bot._appeal(_fresh("w", "A humanoid robot folds laundry")) == pytest.approx(1.6)
        assert Bot._appeal(_fresh("i", "OpenAI launches a new API for developers")) == pytest.approx(0.45)
        assert Bot._appeal(_fresh("n", "Something happened today")) == 1.0
        assert Bot._appeal(_fresh("d", "Big headphones deal: 40% off")) < 1.0     # bon plan

    def test_appeal_is_neutral_when_it_cannot_be_computed(self, monkeypatch, clock):
        from bot import sources

        def boom(item):
            raise ValueError("bad item")
        monkeypatch.setattr(sources, "audience_factor", boom)
        assert Bot._appeal(_fresh("w", "A humanoid robot folds laundry")) == 1.0

    def test_candidates(self, settings, state, budget, parts, clock):
        now = clock(16, 0)
        threshold = sched.BREAKING_MIN_ENGAGEMENT
        items = [
            _fresh("official", "Something happened today", official=True),            # annonce officielle
            _fresh("engaged", "Something else happened", engagement=threshold),       # qui décolle
            _fresh("wow", "A humanoid robot folds laundry"),                          # qui intrigue tout le monde
            _fresh("plain", "Something happened again", engagement=threshold - 1),    # rien de tout ça
            _fresh("insider", "OpenAI launches a new API for developers", official=True,
                   engagement=10 * threshold),                                        # pour initiés : jamais
            _fresh("insider2", "Something happened", summary="Big news for developers and enterprises.",
                   official=True),                                                    # initiés (résumé)
            _fresh("old", "A humanoid robot runs a marathon", hours=13, official=True),   # > 12 h
            _fresh("undated", "A robot dog opens doors", published=False, official=True),
            _fresh("", "A robot without an id", official=True),
            _fresh("seen", "A robot dog dances", official=True),                     # déjà examinée
        ]
        state.data["breaking_seen"] = ["seen"]
        bot = make_bot(settings, state, budget, parts)
        assert bot._new_breaking_candidates(items, now) == ["official", "engaged", "wow"]

    def test_editor_only_sees_stories_that_speak_to_everyone(self, settings, state, budget, parts, clock):
        """Les annonces pour développeurs, entreprises ou investisseurs ne sont même pas
        montrées à la rédaction en chef du réactif."""
        parts["writer"].default_reactive = False
        parts["news"].items = [_fresh("wow", "A humanoid robot folds laundry"),
                               _fresh("insider", "OpenAI launches a new API for developers", official=True),
                               _fresh("plain", "Something happened today")]
        seen: list[list[str]] = []
        real = parts["writer"].draft_reactive
        parts["writer"].draft_reactive = lambda news, notes, perf: (
            seen.append([n.id for n in news]) or real(news, notes, perf))
        bot = make_bot(settings, state, budget, parts)
        clock(16, 0)
        assert bot.maybe_reactive() == 0
        assert seen == [["wow", "plain"]]
        assert state.data["breaking_seen"] == ["wow"] and state.count("reactive_checks") == 1

    def test_nothing_new_and_hot_means_no_call_to_claude(self, settings, state, budget, parts, clock):
        parts["writer"].default_reactive = True
        parts["news"].items = [_fresh("plain", "Something happened today"),
                               _fresh("insider", "New API for developers", official=True)]
        bot = make_bot(settings, state, budget, parts)
        clock(16, 0)
        assert bot.maybe_reactive() == 0
        assert parts["writer"].calls == [] and state.count("reactive_checks") == 0

    def test_checks_with_claude_are_capped_per_day(self, settings, state, budget, parts, clock):
        assert sched.REACTIVE_MAX_CHECKS_PER_DAY == 6
        settings.post_slots, settings.thread_slots = [], []
        settings.reactive_check_every_min = 0
        parts["writer"].default_reactive = False                 # Claude dit « non » à chaque fois
        bot = make_bot(settings, state, budget, parts)
        clock(16, 0)
        for i in range(sched.REACTIVE_MAX_CHECKS_PER_DAY + 3):
            parts["news"].items = [_fresh(f"n{i}", "Something happened today", official=True)]
            assert bot.maybe_reactive() == 0
        assert parts["writer"].names().count("draft_reactive") == sched.REACTIVE_MAX_CHECKS_PER_DAY
        assert state.count("reactive_checks") == sched.REACTIVE_MAX_CHECKS_PER_DAY
        # --once reactive passe outre ce plafond-là (jamais celui des posts publiés)
        bot.maybe_reactive(force=True)
        assert parts["writer"].names().count("draft_reactive") == sched.REACTIVE_MAX_CHECKS_PER_DAY + 1
        # Le lendemain, le compteur repart de zéro.
        clock(16, 0, day=16)
        parts["news"].items = [_fresh("tomorrow", "Something happened today", official=True)]
        bot.maybe_reactive()
        assert parts["writer"].names().count("draft_reactive") == sched.REACTIVE_MAX_CHECKS_PER_DAY + 2

    @pytest.mark.parametrize("setting, expected", [(2, 2), (30, 30), (0, 1), (-4, 1), ("x", 6), (None, 6)])
    def test_the_daily_cap_of_checks_is_a_setting(self, settings, state, budget, parts, clock, setting, expected):
        """REACTIVE_MAX_CHECKS_PER_DAY : à 6, le bot ne voyait plus rien le soir, quand tombent
        les annonces de la journée américaine."""
        settings.post_slots, settings.thread_slots = [], []
        settings.reactive_check_every_min = 0
        settings.reactive_max_checks_per_day = setting
        parts["writer"].default_reactive = False                 # Claude dit « non » à chaque fois
        bot = make_bot(settings, state, budget, parts)
        clock(16, 0)
        for i in range(expected + 3):
            parts["news"].items = [_fresh(f"n{i}", "Something happened today", official=True)]
            assert bot.maybe_reactive() == 0
        assert parts["writer"].names().count("draft_reactive") == expected
        assert state.count("reactive_checks") == expected


# ---------------------------------------------------------------------------
# Tour de boucle
# ---------------------------------------------------------------------------
class TestTick:
    def test_order_and_double_poll(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        bot.tick()
        # début + après chaque étape lente (créneaux, réactif, commentaires, radar) + fin
        assert parts["approvals"].polls == 6
        assert parts["publisher"].publish_due.n == 6
        assert parts["approvals"].expires == 1
        assert parts["comments"].check.n == 1
        assert parts["radar"].check.n == 1

    def test_paused_drafts_nothing(self, settings, state, budget, parts, clock):
        state.data["paused"] = True
        parts["writer"].default_reactive = True
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)   # gm de demain dû
        bot.tick()
        assert parts["writer"].calls == []
        assert parts["comments"].check.n == 0
        assert parts["radar"].check.n == 0
        # Telegram et publication tournent toujours (pour /reprendre)
        assert parts["approvals"].polls == 2
        assert parts["publisher"].publish_due.n == 2

    def test_failing_step_does_not_stop_the_tick(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts, comments=StubDesk(fail=True))
        clock(10, 0)
        res = bot.tick()
        assert res["comments"] is None
        assert parts["radar"].check.n == 1
        assert parts["approvals"].polls == 6

    def test_long_tick_postpones_optional_steps(self, settings, state, budget, parts, clock, monkeypatch):
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        t = iter([0.0] + [1000.0] * 50)
        monkeypatch.setattr(sched.time, "monotonic", lambda: next(t))
        bot.tick()
        assert parts["comments"].check.n == 0 and parts["radar"].check.n == 0
        assert parts["publisher"].publish_due.n >= 2

    def test_one_drafting_per_tick_skips_reactive(self, settings, state, budget, parts, clock):
        settings.reactive_window = (dtime(0, 0), dtime(23, 59))
        settings.reactive_min_gap_min = 0
        parts["writer"].default_reactive = True
        settings.thread_slots = parse_thread_slots("tue@17:30")
        bot = make_bot(settings, state, budget, parts)
        clock(13, 30, day=20)   # tip et thread dus
        bot.tick()
        assert parts["writer"].names() == ["draft_post"]
        bot.tick()
        assert parts["writer"].names() == ["draft_post", "draft_thread"]
        bot.tick()
        assert parts["writer"].names() == ["draft_post", "draft_thread", "draft_reactive"]

    def test_analytics_every_three_hours_without_maybe_refresh(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        bot.tick()
        clock(12, 0)
        bot.tick()
        assert parts["analytics"].refreshes == 1
        clock(13, 1)
        bot.tick()
        assert parts["analytics"].refreshes == 2

    def test_analytics_maybe_refresh_preferred(self, settings, state, budget, parts, clock):
        an = StubAnalytics()
        calls = []
        an.maybe_refresh = lambda: calls.append(1) or 0
        bot = make_bot(settings, state, budget, parts, analytics=an)
        clock(10, 0)
        bot.tick()
        bot.tick()
        assert len(calls) == 2
        assert an.refreshes == 0


class TestReports:
    def test_daily_report_once_a_day(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(8, 29)
        assert bot.maybe_daily_report() is False
        clock(8, 30)
        assert bot.maybe_daily_report() is True
        assert parts["approvals"].notes == ["☀️ Récap"]
        clock(9, 0)
        assert bot.maybe_daily_report() is False
        clock(8, 31, day=16)
        assert bot.maybe_daily_report() is True
        assert parts["analytics"].daily == 2

    def test_daily_report_mentions_pause(self, settings, state, budget, parts, clock):
        state.data["paused"] = True
        bot = make_bot(settings, state, budget, parts)
        clock(8, 30)
        bot.tick()
        assert parts["approvals"].notes and "pause" in parts["approvals"].notes[0]

    def test_daily_report_skipped_when_too_late(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        assert bot.maybe_daily_report() is False
        assert parts["analytics"].daily == 0
        clock(21, 5)
        assert bot.maybe_daily_report() is False

    def test_weekly_report_once(self, settings, state, budget, parts, clock):
        settings.weekly_report = Slot("weekly", dtime(20, 30), 6)   # dimanche 20:30
        bot = make_bot(settings, state, budget, parts)
        clock(20, 29, day=18)
        assert bot.maybe_weekly_report() is False
        clock(20, 30, day=18)
        assert bot.maybe_weekly_report() is True
        clock(22, 0, day=18)
        assert bot.maybe_weekly_report() is False
        clock(10, 0, day=19)
        assert bot.maybe_weekly_report() is False
        assert parts["analytics"].weekly == 1
        assert parts["approvals"].notes == ["📊 Bilan"]

    def test_weekly_report_not_sent_days_later(self, settings, state, budget, parts, clock):
        settings.weekly_report = Slot("weekly", dtime(20, 30), 6)
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0, day=20)   # mardi : le dimanche est passé depuis plus de 24 h
        assert bot.maybe_weekly_report() is False
        assert parts["analytics"].weekly == 0

    def test_gc_once_a_day(self, settings, state, budget, parts, clock, monkeypatch):
        calls = []
        monkeypatch.setattr(state, "gc", lambda: calls.append(1) or 0)
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        bot.maybe_gc()
        clock(20, 0)
        bot.maybe_gc()
        assert calls == [1]
        clock(10, 1, day=16)
        bot.maybe_gc()
        assert calls == [1, 1]


# ---------------------------------------------------------------------------
# Crochets (commandes, nouvelle version)
# ---------------------------------------------------------------------------
class TestHooks:
    def test_hooks_keys(self, settings, state, budget, parts):
        bot = make_bot(settings, state, budget, parts)
        assert set(bot.hooks()) == {"regenerate", "regen_comment", "regen_radar", "status", "plan", "budget"}

    def test_regenerate_uses_same_kind_and_no_paid_x_reads(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        d = bot.regenerate({"kind": "tip"})
        assert d.kind == "tip"
        t = bot.regenerate({"kind": "thread"})
        assert t.kind == "thread"
        assert parts["writer"].names() == ["draft_post", "draft_thread"]
        assert all(c["use_x"] is False for c in parts["news"].calls)
        assert bot.regenerate({"kind": "radar"}) is None

    def test_regenerate_takes_a_new_screenshot(self, settings, state, budget, parts, clock):
        """🔄 : le texte change, donc la capture aussi — celle de la page de l'actu du NOUVEAU
        texte (Approvals remplace l'image de l'item)."""
        parts["writer"].queues["post"] = [_shot_draft(text="New version."),
                                          _shot_draft(text="A poll now?", poll={"options": ["a", "b"]}),
                                          _shot_draft(text="No page to show.", visual=None),
                                          None]
        parts["visual"].result = ("/tmp/new_shot.jpg", "shot")
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        d = bot.regenerate({"id": "abc", "kind": "tip", "regen_count": 2})
        assert (d.image_path, d.image_kind) == ("/tmp/new_shot.jpg", "shot")
        assert parts["visual"].calls == [("tip", "tip_2026-10-15_v2")]
        poll = bot.regenerate({"id": "abc", "kind": "tip"})
        assert (poll.image_path, poll.image_kind) == (None, None)        # un sondage n'a pas d'image
        text_only = bot.regenerate({"id": "abc", "kind": "tip"})
        assert (text_only.image_path, text_only.image_kind) == (None, None)   # l'ancienne capture ne reste pas
        assert bot.regenerate({"id": "abc", "kind": "tip"}) is None
        assert len(parts["visual"].calls) == 1

    def test_regenerate_survives_a_visual_crash(self, settings, state, budget, parts, clock):
        def crash(*a):
            raise RuntimeError("chromium")
        parts["writer"].queues["post"] = [_shot_draft(text="New version.")]
        bot = make_bot(settings, state, budget, parts, visual=crash)
        clock(10, 0)
        d = bot.regenerate({"id": "abc", "kind": "tip"})
        assert d.texts == ["New version."] and (d.image_path, d.image_kind) == (None, None)

    def test_regen_comment_and_radar_pass_meta(self, settings, state, budget, parts):
        bot = make_bot(settings, state, budget, parts)
        assert bot.regen_comment({"meta": {"my_post_text": "mine", "commenter": "bob",
                                           "comment_text": "nice"}}) == "thanks!"
        assert parts["writer"].calls[-1] == ("draft_comment_reply", "mine", "bob", "nice")
        assert bot.regen_radar({"meta": {"author": "sama", "post_text": "p", "age_min": 5.0,
                                         "likes": 40}}) == ("good point", "add")
        assert parts["writer"].calls[-1] == ("draft_radar_reply", "sama", "p", 5.0, 40)

    def test_status_text(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        state.new_item("tip", ["a <b>tip</b> waiting"], status="awaiting")
        txt = bot.status_text()
        assert "actif" in txt
        assert "À valider (1)" in txt
        assert "&lt;b&gt;tip" in txt          # texte échappé pour le HTML Telegram
        assert "API X" in txt and "Claude" in txt
        state.data["paused"] = True
        assert "en pause" in bot.status_text()

    def test_plan_text(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(21, 0)
        bot.plan_slots()
        txt = bot.plan_text()
        assert "demain 08:00" in txt and "attend ta validation" in txt
        assert "13:30" in txt and "rédaction demain vers 11:00" in txt

    def test_budget_text(self, settings, state, budget, parts, clock):
        clock(10, 0)
        state.data["llm_usage"] = {"days": {"2026-10-15": {"calls": 3, "usd": 0.42},
                                            "2026-10-01": {"calls": 1, "usd": 1.0}}}
        bot = make_bot(settings, state, budget, parts)
        txt = bot.budget_text()
        assert "0.42 $ aujourd'hui (3 appel(s)), 1.42 $ ce mois sur 35 $ (plafond du mois)" in txt
        assert "API X" in txt and "s'arrêtent en premier" in txt
        assert "1.42 $ ce mois sur 35 $ (plafond du mois)" in bot.status_text()

    def test_budget_text_counts_manual_runs_and_hides_the_cap_when_there_is_none(self, settings, state, budget,
                                                                              parts, clock):
        from bot import llm as llm_mod
        clock(10, 0)
        state.data["llm_usage"] = {"days": {"2026-10-15": {"calls": 3, "usd": 0.42}}}
        utils.save_json(llm_mod.manual_ledger_path(), {"days": {"2026-10-03": {"calls": 4, "usd": 0.5},
                                                                "2026-09-30": {"calls": 9, "usd": 9.0}}})
        bot = make_bot(settings, state, budget, parts)
        assert "0.92 $ ce mois sur 35 $" in bot.budget_text()         # 0,42 du bot + 0,50 d'essais d'octobre
        settings.claude_budget_monthly_usd = 0
        txt = bot.budget_text()
        assert "0.92 $ ce mois" in txt and "plafond du mois" not in txt and "s'arrêtent en premier" not in txt


# ---------------------------------------------------------------------------
# Construction et boucle infinie
# ---------------------------------------------------------------------------
class TestConstructionAndLoop:
    def test_null_telegram_when_not_configured(self, settings, state, budget, parts):
        settings.telegram_token = ""
        p = dict(parts)
        bot = Bot(settings, llm=object(), x=FakeX(), news=p["news"], state=state, writer=p["writer"],
                  approvals=p["approvals"], publisher=p["publisher"], comments=p["comments"],
                  radar=p["radar"], analytics=p["analytics"], budget=budget)
        assert isinstance(bot.telegram, NullTelegram)
        assert bot.telegram.send("hello") is None
        assert bot.telegram.updates(None) == []

    def test_run_forever_survives_errors_and_stops(self, settings, state, budget, parts, monkeypatch):
        monkeypatch.setattr(utils, "start_watchdog", lambda *a, **k: None)
        bot = make_bot(settings, state, budget, parts)
        sleeps: list[float] = []
        monkeypatch.setattr(bot, "_sleep", lambda s: sleeps.append(s))
        monkeypatch.setattr(bot, "_install_sigterm", lambda: None)
        calls = {"n": 0}

        def fake_tick():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("boom")
            if calls["n"] == 3:
                bot.stop()
            return {}
        monkeypatch.setattr(bot, "tick", fake_tick)
        bot.run_forever()
        assert calls["n"] == 3
        assert sleeps[0] == sched.ERROR_SLEEP_S
        assert sleeps[1] == sched.TICK_SLEEP_S

    def test_run_forever_keyboard_interrupt(self, settings, state, budget, parts, monkeypatch):
        monkeypatch.setattr(utils, "start_watchdog", lambda *a, **k: None)
        bot = make_bot(settings, state, budget, parts)
        monkeypatch.setattr(bot, "_install_sigterm", lambda: None)

        def interrupt():
            raise KeyboardInterrupt
        monkeypatch.setattr(bot, "tick", interrupt)
        bot.run_forever()   # ne lève pas

    def test_startup_notice_not_repeated(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        clock(10, 0)
        bot._startup_notice()
        bot._startup_notice()
        assert len(parts["approvals"].notes) == 1


# ---------------------------------------------------------------------------
# Intégration avec les vrais Approvals / Publisher (s'ils s'importent)
# ---------------------------------------------------------------------------
def _real_modules():
    try:
        from bot.approvals import Approvals  # noqa: F401
        from bot.publisher import Publisher  # noqa: F401
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"Approvals/Publisher indisponibles : {e}")


def test_integration_draft_approve_publish(settings, state, budget, parts, clock):
    _real_modules()
    tg = FakeTelegram()
    x = FakeX()
    bot = Bot(settings, llm=object(), x=x, telegram=tg, news=parts["news"], state=state,
              writer=parts["writer"], comments=StubDesk(), radar=StubDesk(), analytics=StubAnalytics(),
              budget=budget, prepare_visual=VisualRecorder(), rng=random.Random(0))
    assert bot.approvals.hooks["status"] == bot.status_text
    clock(21, 0)
    bot.tick()
    assert tg.sent, "la carte du gm doit partir sur Telegram"
    gm_cards = [i for i, m in enumerate(tg.sent) if "gm text" in m["text"]]
    assert gm_cards
    tg.push_callback(callback_data_for(tg, "✅", gm_cards[0]), message_id=tg.sent[gm_cards[0]]["id"])
    clock(21, 1)
    bot.tick()
    gm = [it for it in state.items(kinds=("gm",))][0]
    assert gm["status"] == "approved"
    assert x.posts == []          # rien avant l'heure
    clock(8, 0, day=16)
    bot.tick()
    assert [p["text"] for p in x.posts] == ["gm text"]
    assert state.item(gm["id"])["status"] == "published"


def test_default_construction_wires_real_modules(settings, state, budget, fake_llm, clock):
    try:
        bot = Bot(settings, llm=fake_llm, x=FakeX(), telegram=FakeTelegram(), state=state, budget=budget)
    except ImportError as e:
        pytest.skip(f"module manquant : {e}")
    assert bot.approvals.hooks["plan"] == bot.plan_text
    assert bot.publisher.approvals is bot.approvals



def test_thread_day_drops_the_post_slot_next_to_the_thread(settings, state, budget, parts, clock):
    settings.post_slots = parse_post_slots("gm@08:30,tip@14:00,news@18:30")
    settings.thread_slots = parse_thread_slots("tue@15:00,sun@17:00")
    bot = make_bot(settings, state, budget, parts)
    clock(7, 0, day=20)                                   # mardi
    kinds = [sl.kind for occ, sl in bot._occurrences((0,))]
    assert kinds == ["gm", "thread", "news"]              # le tip de 14 h laisse la place au thread
    clock(7, 0, day=25)                                   # dimanche
    assert [sl.kind for occ, sl in bot._occurrences((0,))] == ["gm", "tip", "thread"]
    clock(7, 0, day=21)                                   # mercredi : journée normale
    assert [sl.kind for occ, sl in bot._occurrences((0,))] == ["gm", "tip", "news"]


def test_failed_news_slot_is_skipped_not_filled(settings, state, budget, parts, clock):
    parts["writer"].default_post = False
    bot = make_bot(settings, state, budget, parts)
    clock(16, 30)
    bot.plan_slots()
    assert parts["approvals"].created == []
    assert any("actu" in n.lower() and "créneau sauté" in n for n in parts["approvals"].notes)



def test_claude_paused_does_not_burn_slots(settings, state, budget, parts, clock):
    parts["writer"].default_post = False
    bot = make_bot(settings, state, budget, parts)
    bot.llm = type("PausedLLM", (), {"paused": lambda self: True})()
    clock(16, 30)                                         # actu de 18:00 à rédiger
    assert bot.plan_slots() == 0
    assert parts["approvals"].created == [] and parts["approvals"].notes == []
    assert not state.data.get("slots_done")               # rien n'est marqué : on réessaiera


def test_regenerate_tells_writer_which_item_is_replaced(settings, state, budget, parts, clock):
    bot = make_bot(settings, state, budget, parts)
    seen = {}
    real = parts["writer"].draft_post

    def spy(kind, news, notes, perf):
        seen["id"] = getattr(parts["writer"], "regen_item_id", None)
        return real(kind, news, notes, perf)

    parts["writer"].draft_post = spy
    bot.regenerate({"id": "abc123", "kind": "tip"})
    assert seen["id"] == "abc123" and parts["writer"].regen_item_id is None



def test_claude_account_problem_is_reported_once_per_12h(settings, state, budget, parts, clock):
    bot = make_bot(settings, state, budget, parts)
    bot.llm = type("NoCredit", (), {"account_problem": "plus de crédit", "paused": lambda self: True})()
    clock(10, 0)
    bot.tick()
    bot.tick()
    alerts = [n for n in parts["approvals"].notes if "Claude ne peut plus écrire" in n]
    assert len(alerts) == 1 and "plus de crédit" in alerts[0]
    assert parts["approvals"].created == []          # rien de rédigé ni de sauté en attendant
    clock(23, 0)
    bot.tick()
    assert len([n for n in parts["approvals"].notes if "Claude ne peut plus écrire" in n]) == 2


class _BudgetLLM:
    """Un Claude dont on règle la dépense du mois (plafond 35 $)."""

    def __init__(self, spent: float = 0.0, cap: float = 35.0, optional: bool = True) -> None:
        self.spent, self.monthly_budget, self.optional = spent, cap, optional

    def over(self) -> bool:
        return self.monthly_budget > 0 and self.spent >= self.monthly_budget

    def paused(self) -> bool:
        return self.over()

    def spent_month(self) -> float:
        return self.spent

    def optional_ok(self) -> bool:
        return self.optional

    def budget_warning_due(self) -> bool:
        return self.monthly_budget > 0 and self.spent >= 0.8 * self.monthly_budget

    def budget_problem(self):
        return f"plafond Claude du mois atteint ({self.spent:.2f} $ sur 35 $)" if self.over() else None

    @property
    def account_problem(self):
        return self.budget_problem()


def test_tight_claude_budget_pauses_radar_comments_and_breaking_posts_first(settings, state, budget, parts,
                                                                           clock):
    parts["writer"].default_reactive = True                 # l'actu du jour mériterait un post à chaud
    bot = make_bot(settings, state, budget, parts)
    bot.llm = _BudgetLLM(spent=30.0, optional=False)
    clock(15, 45)                                           # entre deux créneaux : rien de planifié à rédiger
    bot.tick()
    bot.tick()
    assert parts["comments"].check.n == 0 and parts["radar"].check.n == 0
    assert parts["writer"].names() == [] and parts["approvals"].created == []
    assert parts["approvals"].polls >= 2 and parts["publisher"].publish_due.n >= 2    # le reste tourne
    # …mais un post planifié est toujours rédigé.
    clock(16, 30)                                           # l'actu de 18:00 est due
    assert bot.plan_slots() == 1
    assert [i["kind"] for i in parts["approvals"].created] == ["news"]
    # La marge revient (nouveau mois, plafond relevé) : tout reprend.
    bot.llm.optional = True
    clock(20, 30)
    bot.tick()
    assert parts["comments"].check.n == 1 and parts["radar"].check.n == 1
    assert "draft_reactive" in parts["writer"].names()


def test_claude_budget_warning_once_a_month_at_80_percent(settings, state, budget, parts, clock):
    bot = make_bot(settings, state, budget, parts)
    bot.llm = _BudgetLLM(spent=27.0)
    clock(10, 0)
    bot.tick()
    assert not [n for n in parts["approvals"].notes if "dépensés sur" in n]
    bot.llm.spent = 28.4
    bot.tick()
    bot.tick()
    warnings = [n for n in parts["approvals"].notes if "dépensés sur" in n]
    assert len(warnings) == 1 and "28.40 $ dépensés sur 35 $ ce mois-ci" in warnings[0]
    assert "en pause en premier" in warnings[0]
    clock(10, 0, day=20)
    bot.tick()
    assert len([n for n in parts["approvals"].notes if "dépensés sur" in n]) == 1     # pas deux fois dans le mois
    clock(10, 0, day=20, month=11)                           # le mois suivant, de nouveau à 80 %
    bot.tick()
    assert len([n for n in parts["approvals"].notes if "dépensés sur" in n]) == 2


def test_claude_budget_reached_one_alert_and_nothing_is_drafted(settings, state, budget, parts, clock):
    bot = make_bot(settings, state, budget, parts)
    bot.llm = _BudgetLLM(spent=35.02, optional=False)
    clock(16, 30)                                            # l'actu de 18:00 serait due
    bot.tick()
    clock(23, 0)
    bot.tick()
    clock(10, 0, day=16)
    bot.tick()
    alerts = [n for n in parts["approvals"].notes if "Claude ne peut plus écrire" in n]
    assert len(alerts) == 1                                  # une fois dans le mois, pas toutes les 12 h
    assert "plafond Claude du mois atteint (35.02 $ sur 35 $)" in alerts[0] and "augmenter le plafond" in alerts[0]
    assert not [n for n in parts["approvals"].notes if "dépensés sur" in n]          # pas d'alerte « 80 % » en plus
    assert parts["approvals"].created == [] and parts["writer"].calls == []
    assert parts["comments"].check.n == 0 and parts["radar"].check.n == 0


def test_auto_mode_never_publishes_canned_text(settings, state, budget, parts, clock):
    settings.approval_mode = "auto"
    parts["writer"].default_post = False          # Claude ne propose rien de publiable
    bot = make_bot(settings, state, budget, parts)
    clock(12, 50)                                  # « le futur arrive » de 13:30 : rédigé 45 min avant en mode auto
    bot.plan_slots()
    assert parts["approvals"].created == []
    assert ("fallback_post", "tip") not in parts["writer"].calls
    assert any("créneau sauté" in n for n in parts["approvals"].notes)



def test_breaking_desk_only_asks_claude_about_new_hot_items(settings, state, budget, parts, clock):
    parts["writer"].default_reactive = False       # Claude : « rien à poster »
    bot = make_bot(settings, state, budget, parts)
    clock(16, 0)
    assert bot.maybe_reactive() == 0
    assert parts["writer"].names() == ["draft_reactive"]
    clock(16, 30)                                  # mêmes actus, déjà examinées : pas d'appel
    assert bot.maybe_reactive() == 0
    assert parts["writer"].names() == ["draft_reactive"]
    parts["news"].items.append(_news_item(3))      # une nouvelle annonce officielle arrive
    clock(17, 0)
    bot.maybe_reactive()
    assert parts["writer"].names() == ["draft_reactive", "draft_reactive"]


def test_breaking_desk_skips_news_for_insiders(settings, state, budget, parts, clock):
    """Annonce officielle, mais pour développeurs ou investisseurs : on n'appelle même pas Claude."""
    settings.reactive_window = (dtime(8, 0), dtime(23, 30))
    insider = NewsItem(id="dev1", title="Introducing the new embeddings API for developers", summary="",
                       url="https://openai.com/dev", source="OpenAI",
                       published=utils.now_local() - timedelta(hours=1), official=True)
    parts["news"].items = [insider]
    bot = make_bot(settings, state, budget, parts)
    clock(16, 0)
    assert bot.maybe_reactive() == 0
    assert parts["writer"].names() == []
    everyday = NewsItem(id="pub1", title="ChatGPT voice mode is now free for everyone", summary="",
                        url="https://openai.com/voice", source="OpenAI",
                        published=utils.now_local() - timedelta(hours=1), official=True)
    parts["news"].items.append(everyday)
    clock(17, 0)
    bot.maybe_reactive()
    assert parts["writer"].names() == ["draft_reactive"]
    assert state.data["breaking_seen"] == ["pub1"]


def test_auto_mode_drafts_close_to_publication(settings, state, budget, parts, clock):
    settings.approval_mode = "auto"
    bot = make_bot(settings, state, budget, parts)
    clock(12, 0)                                   # 90 min avant le tip de 13:30 : trop tôt en auto
    assert bot.plan_slots() == 0
    clock(12, 50)
    assert bot.plan_slots() == 1


# ---------------------------------------------------------------------------
# Claude qui tombe PENDANT la rédaction ; 🔄 d'un post à chaud ; /plan en mode auto
# ---------------------------------------------------------------------------
class _FlakyLLM:
    """Claude répond, puis tombe pendant la rédaction (crédit épuisé), puis revient."""

    def __init__(self) -> None:
        self.down = False

    def paused(self) -> bool:
        return self.down

    @property
    def account_problem(self):
        return "plus de crédit" if self.down else None


def test_claude_down_during_drafting_keeps_the_slot_for_later(settings, state, budget, parts, clock):
    llm = _FlakyLLM()
    real = parts["writer"].draft_post

    def drafting_kills_claude(kind, news, notes, perf):
        llm.down = True                                  # le crédit s'épuise pendant l'appel
        return None

    parts["writer"].draft_post = drafting_kills_claude
    bot = make_bot(settings, state, budget, parts)
    bot.llm = llm
    clock(16, 30)                                        # actu de 18:00 à rédiger
    bot.plan_slots()
    assert parts["approvals"].created == [] and parts["approvals"].notes == []   # pas de « rien d'assez fort »
    assert not (state.data.get("slots_done") or {}).get(utils.today_str())        # pas « sauté »
    parts["writer"].draft_post = real                    # Claude revient
    llm.down = False
    clock(16, 50)
    assert bot.plan_slots() == 1
    assert len(parts["approvals"].created) == 1


def test_breaking_desk_waits_while_claude_is_down(settings, state, budget, parts, clock):
    bot = make_bot(settings, state, budget, parts)
    llm = _FlakyLLM()
    llm.down = True
    bot.llm = llm
    clock(16, 0)
    assert bot.maybe_reactive() == 0
    assert parts["writer"].names() == []
    assert state.count("reactive_checks") == 0 and not state.data.get("breaking_seen")


def test_regenerate_breaking_news_never_offers_insider_items(settings, state, budget, parts, clock):
    insider = NewsItem(id="dev1", title="OpenAI opens its new API to developers and enterprises", summary="",
                       url="https://openai.com/dev", source="OpenAI",
                       published=utils.now_local() - timedelta(hours=1), official=True)
    everyday = NewsItem(id="pub1", title="ChatGPT voice mode is now free for everyone", summary="",
                        url="https://openai.com/voice", source="OpenAI",
                        published=utils.now_local() - timedelta(hours=1), official=True)
    parts["news"].items = [insider, everyday]
    seen = {}
    real = parts["writer"].draft_reactive

    def spy(news, notes, perf):
        seen["ids"] = [it.id for it in news]
        return real(news, notes, perf)

    parts["writer"].draft_reactive = spy
    bot = make_bot(settings, state, budget, parts)
    clock(16, 0)
    bot.regenerate({"id": "r1", "kind": "reactive"})
    assert seen["ids"] == ["pub1"]


def test_plan_tells_the_truth_in_auto_mode(settings, state, budget, parts, clock):
    clock(10, 0)
    settings.approval_mode = "auto"
    assert "Mode automatique : chaque post part à son heure" in make_bot(settings, state, budget, parts).plan_text()
    settings.approval_mode = "telegram"
    assert "sans ta réponse, rien n'est publié" in make_bot(settings, state, budget, parts).plan_text()


# ---------------------------------------------------------------------------
# Ce qui marche et tendances du jour (consigne du propriétaire, 23/11/2026)
# ---------------------------------------------------------------------------
class ContextWriter(StubWriter):
    def __init__(self) -> None:
        super().__init__()
        self.contexts: list[str] = []
        self.labels_asked: list[list[str]] = []
        self.drafts: list = []

    def _next(self, family: str, kind: str):
        d = super()._next(family, kind)
        self.drafts.append(d)
        return d

    def set_editor_context(self, text: str) -> None:
        self.contexts.append(text)

    def label_topics(self, texts):
        self.labels_asked.append(list(texts))
        return ["games"] * len(texts)


class WorksAnalytics(StubAnalytics):
    def __init__(self) -> None:
        super().__init__()
        self.labeled = 0

    def editor_notes(self, explore=False):
        return "WHAT WORKS ON THIS ACCOUNT: video games" + (" · THIS PICK IS A TEST" if explore else "")

    def style_notes(self, explore=False):
        return "THIS POST IS A TEST" if explore else "OUR BEST RECENT POSTS: GTA VI is out"

    def ensure_topics(self, labeler):
        self.labeled += 1
        return len([t for t in labeler(["GTA VI is out"]) if t])


class StubTrends:
    def __init__(self, text: str = "TRENDING TODAY — Grand Theft Auto VI (308,867 views)") -> None:
        self.text = text
        self.calls = 0

    def block(self) -> str:
        self.calls += 1
        return self.text


class _Draw:
    """style_rng qui tire toujours la même valeur (< 0.25 : post d'essai)."""

    def __init__(self, value: float) -> None:
        self.value = value

    def random(self) -> float:
        return self.value


@pytest.fixture
def works_parts(parts):
    return dict(parts, writer=ContextWriter(), analytics=WorksAnalytics())


def works_bot(settings, state, budget, parts, draw: float = 0.9) -> Bot:
    bot = make_bot(settings, state, budget, parts)
    bot.trends = StubTrends()
    bot.style_rng = _Draw(draw)
    return bot


class TestWhatWorksAndTrends:
    def test_each_slot_follows_what_works_and_looks_at_trends(self, settings, state, budget, works_parts, clock):
        bot = works_bot(settings, state, budget, works_parts)
        clock(21, 0)
        assert bot.plan_slots() == 1
        w = works_parts["writer"]
        assert w.contexts == ["WHAT WORKS ON THIS ACCOUNT: video games\n\n"
                              "TRENDING TODAY — Grand Theft Auto VI (308,867 views)"]
        assert w.calls[0][4] == "tutorials do 2x better\nOUR BEST RECENT POSTS: GTA VI is out"
        assert w.drafts[0].style_test is False
        assert bot.trends.calls == 1

    def test_one_planned_post_in_four_tries_something_else(self, settings, state, budget, works_parts, clock):
        bot = works_bot(settings, state, budget, works_parts, draw=0.1)
        clock(21, 0)
        assert bot.plan_slots() == 1
        w = works_parts["writer"]
        assert "THIS PICK IS A TEST" in w.contexts[0] and "TRENDING TODAY" in w.contexts[0]
        assert w.calls[0][4].endswith("THIS POST IS A TEST")
        assert w.drafts[0].style_test is True
        assert sched.STYLE_TEST_SHARE == 0.25

    def test_breaking_news_always_follows_what_works(self, settings, state, budget, works_parts, clock):
        works_parts["writer"].default_reactive = True
        bot = works_bot(settings, state, budget, works_parts, draw=0.0)
        clock(16, 0)
        assert bot.maybe_reactive() == 1
        w = works_parts["writer"]
        assert "TEST" not in w.contexts[-1] and "TRENDING TODAY" in w.contexts[-1]
        assert w.calls[-1][0] == "draft_reactive" and "OUR BEST RECENT POSTS" in w.calls[-1][4]

    def test_new_version_follows_what_works(self, settings, state, budget, works_parts, clock):
        bot = works_bot(settings, state, budget, works_parts, draw=0.0)
        bot.regenerate({"id": "t1", "kind": "news"})
        assert "TEST" not in works_parts["writer"].contexts[-1]

    def test_without_trends_or_numbers_the_editor_gets_nothing_new(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, dict(parts, writer=ContextWriter()))
        bot.trends = StubTrends("")
        clock(21, 0)
        assert bot.plan_slots() == 1
        assert parts["writer"].calls == [] and bot.writer.contexts == [""]
        assert bot.writer.calls[0][4] == "tutorials do 2x better"      # comme avant

    def test_trends_can_be_switched_off(self, settings, state, budget, parts):
        settings.trends_enabled = False
        assert make_bot(settings, state, budget, parts).trends is None
        settings.trends_enabled = True
        from bot.trends import TrendWatch
        assert isinstance(make_bot(settings, state, budget, parts).trends, TrendWatch)

    def test_failing_helpers_never_stop_a_slot(self, settings, state, budget, works_parts, clock):
        class Broken:
            def block(self):
                raise RuntimeError("trends down")

        bot = works_bot(settings, state, budget, works_parts)
        bot.trends = Broken()
        works_parts["analytics"].editor_notes = lambda explore=False: 1 / 0
        clock(21, 0)
        assert bot.plan_slots() == 1
        assert works_parts["writer"].contexts == [""]

    def test_stats_step_sorts_posts_by_topic(self, settings, state, budget, works_parts):
        bot = make_bot(settings, state, budget, works_parts)
        bot.maybe_analytics()
        assert works_parts["analytics"].labeled == 1
        assert works_parts["writer"].labels_asked == [["GTA VI is out"]]

    def test_topic_sorting_yields_to_a_tight_claude_budget(self, settings, state, budget, works_parts):
        bot = make_bot(settings, state, budget, works_parts)
        bot.llm = _BudgetLLM(spent=30.0, optional=False)
        bot.maybe_analytics()
        assert works_parts["analytics"].labeled == 0
        assert works_parts["analytics"].refreshes == 1                # les stats, elles, sont relevées


# ---------------------------------------------------------------------------
# Vidéos explicatives animées (consigne du propriétaire, 23/11/2026)
# ---------------------------------------------------------------------------
from bot.config import parse_explainer_slots  # noqa: E402


class VideoWriter(StubWriter):
    def __init__(self, ok: bool = True) -> None:
        super().__init__()
        self.ok = ok

    def draft_explainer(self, news, notes, perf):
        self.calls.append(("draft_explainer", "explainer", len(news), tuple(notes), perf))
        if not self.ok:
            return None
        return Draft(kind="explainer", texts=["Your car can now tell you're not watching the road."],
                     reason="stub", visual=Visual("photo", SHOT_URL),
                     video_plan={"title": "How?", "scenes": [{"kind": "fact", "text": "It sees you."}],
                                 "ending": "Would you trust it?"})


class VideoMaker:
    def __init__(self, result=("/tmp/explainer.mp4", "video", None), fail: bool = False) -> None:
        self.result, self.fail = result, fail
        self.calls: list[tuple] = []

    def __call__(self, settings, draft, writer, tag):
        self.calls.append((draft.kind, tag))
        if self.fail:
            raise RuntimeError("ffmpeg crashed")
        return self.result


def video_bot(settings, state, budget, parts, *, writer=None, maker=None) -> Bot:
    p = dict(parts, writer=writer or VideoWriter())
    bot = Bot(settings, llm=object(), x=FakeX(), telegram=FakeTelegram(), news=p["news"], state=state,
              writer=p["writer"], approvals=p["approvals"], publisher=p["publisher"], comments=p["comments"],
              radar=p["radar"], analytics=p["analytics"], budget=budget, prepare_visual=p["visual"],
              rng=random.Random(0), prepare_explainer=maker if maker is not None else VideoMaker())
    bot.trends = None
    return bot


class TestExplainerSlots:
    def test_an_explainer_takes_the_place_of_the_nearest_post(self, settings, state, budget, parts, clock):
        settings.explainer_slots = parse_explainer_slots("thu@13:30,fri@14:00")
        bot = video_bot(settings, state, budget, parts)
        clock(9, 0)                                           # jeudi
        today = [(o.strftime("%a %H:%M"), s.kind) for o, s in bot._occurrences((0,))]
        assert today == [("Thu 08:00", "gm"), ("Thu 13:30", "explainer"), ("Thu 18:00", "news")]
        friday = [(o.strftime("%a %H:%M"), s.kind) for o, s in bot._occurrences((1,))]
        assert friday == [("Fri 08:00", "gm"), ("Fri 14:00", "explainer"), ("Fri 18:00", "news")]
        saturday = [s.kind for _o, s in bot._occurrences((2,))]
        assert saturday == ["gm", "tip", "news"]              # pas de vidéo ce jour-là : rien ne change

    def test_on_a_thread_day_the_thread_wins(self, settings, state, budget, parts, clock):
        settings.explainer_slots = parse_explainer_slots("tue@15:00")
        bot = video_bot(settings, state, budget, parts)
        clock(9, 0, day=13)                                   # mardi : thread à 15:00
        kinds = [s.kind for _o, s in bot._occurrences((0,))]
        assert "explainer" not in kinds and "thread" in kinds

    def test_the_video_is_drafted_then_made(self, settings, state, budget, parts, clock):
        settings.explainer_slots = parse_explainer_slots("thu@13:30")
        maker = VideoMaker()
        settings.approval_mode = "auto"
        bot = video_bot(settings, state, budget, parts, maker=maker)
        assert settings.lead_for("explainer") == 90           # script, photo et vidéo : 1 h 30 avant
        clock(11, 59)
        assert bot.plan_slots() == 0
        clock(12, 0)
        assert bot.plan_slots() == 1
        assert bot.writer.calls[0][0] == "draft_explainer"
        assert maker.calls == [("explainer", "explainer_2026-10-15")]
        item = parts["approvals"].created[0]
        assert item["kind"] == "explainer" and item["slot_key"] == "explainer-thu-1330"
        assert item["image_kind"] == "video" and item["image_path"] == "/tmp/explainer.mp4"
        assert parts["visual"].calls == []                    # pas la recherche d'image d'un post

    def test_a_failed_video_never_blocks_the_post(self, settings, state, budget, parts, clock):
        settings.explainer_slots = parse_explainer_slots("thu@13:30")
        bot = video_bot(settings, state, budget, parts, maker=VideoMaker(fail=True))
        clock(13, 0)
        assert bot.plan_slots() == 1
        item = parts["approvals"].created[0]
        assert item["kind"] == "explainer" and item["image_path"] is None

    def test_nothing_worth_explaining_skips_the_slot(self, settings, state, budget, parts, clock):
        settings.explainer_slots = parse_explainer_slots("thu@13:30")
        bot = video_bot(settings, state, budget, parts, writer=VideoWriter(ok=False))
        clock(13, 0)
        bot.plan_slots()
        assert parts["approvals"].created == []
        assert state.slot_item_id("2026-10-15", "explainer-thu-1330") == SLOT_SKIPPED
        assert any("rien d'assez fort" in n for n in parts["approvals"].notes)

    def test_new_version_of_a_video(self, settings, state, budget, parts, clock):
        maker = VideoMaker()
        bot = video_bot(settings, state, budget, parts, maker=maker)
        draft = bot.regenerate({"id": "e1", "kind": "explainer"})
        assert draft is not None and draft.image_kind == "video" and maker.calls[0][0] == "explainer"


# ---------------------------------------------------------------------------
# Le format suit les résultats (consigne du propriétaire, 24/11/2026 : « visuel ou textuel, peu
# importe : choisis la meilleure option à chaque fois »)
# ---------------------------------------------------------------------------
class FormatAnalytics(StubAnalytics):
    def __init__(self, feature=("explainer", "format encore peu essayé (0 sur 3 essais)"), second=None,
                 photo=(True, "")) -> None:
        super().__init__()
        self.feature, self.second, self.photo = feature, second, photo
        self.asked: list[tuple] = []

    def choose_format(self, candidates, rng, pending=None):
        self.asked.append((tuple(candidates), dict(pending or {})))
        return self.feature

    def second_format(self, first, candidates):
        return self.second if self.second and self.second[0] != first and self.second[0] in candidates else None

    def photo_advice(self):
        return self.photo


def auto_bot(settings, state, budget, parts, analytics=None, **kw) -> Bot:
    settings.format_auto = True
    settings.explainer_slots = parse_explainer_slots("fri@14:00")     # les vidéos sont permises
    return video_bot(settings, state, budget, dict(parts, analytics=analytics or FormatAnalytics()), **kw)


def _day(bot, off: int = 0) -> list[tuple[str, str]]:
    return [(o.strftime("%a %H:%M"), s.kind) for o, s in bot._occurrences((off,))]


class TestFormatAuto:
    def test_off_by_default_the_fixed_days_apply(self, settings, state, budget, parts, clock):
        an = FormatAnalytics()
        settings.explainer_slots = parse_explainer_slots("fri@14:00")
        bot = video_bot(settings, state, budget, dict(parts, analytics=an))
        clock(9, 0)                                           # jeudi
        assert settings.format_auto is False
        assert _day(bot) == [("Thu 08:00", "gm"), ("Thu 13:30", "tip"), ("Thu 18:00", "news")]
        assert _day(bot, 1) == [("Fri 08:00", "gm"), ("Fri 14:00", "explainer"), ("Fri 18:00", "news")]
        assert an.asked == [] and "format_plan" not in state.data

    @pytest.mark.parametrize("kind, key", [("explainer", "explainer-thu-1330"), ("thread", "thread-thu-1330"),
                                           ("tip", "tip-1330")])
    def test_the_big_slot_gets_the_format_that_works(self, settings, state, budget, parts, clock, kind, key):
        clock(9, 0)                                           # jeudi, avant toute rédaction
        bot = auto_bot(settings, state, budget, parts, FormatAnalytics(feature=(kind, "tiré selon les résultats")))
        occs = bot._occurrences((0,))
        assert [(o.strftime("%H:%M"), s.kind) for o, s in occs] == [("08:00", "gm"), ("13:30", kind), ("18:00", "news")]
        assert [s.key for _o, s in occs][1] == key
        plan = state.data["format_plan"]["2026-10-15"]
        assert plan["feature"] == kind and plan["second"] is None and plan["why"] == "tiré selon les résultats"

    def test_the_formats_allowed_come_from_the_settings(self, settings, state, budget, parts, clock):
        clock(9, 0)
        an = FormatAnalytics()
        bot = auto_bot(settings, state, budget, parts, an)
        bot._occurrences((0,))
        assert an.asked[0][0] == ("explainer", "thread", "tip")
        settings.explainer_slots = []                         # pas de vidéos dans les réglages
        assert bot._format_candidates() == ["thread", "tip"]

    def test_the_choice_is_made_once_and_survives_a_restart(self, settings, state, budget, parts, clock):
        clock(9, 0)
        an = FormatAnalytics(feature=("explainer", "essai"))
        bot = auto_bot(settings, state, budget, parts, an)
        assert _day(bot)[1] == ("Thu 13:30", "explainer")
        an.feature = ("thread", "les chiffres ont bougé")     # nouveau relevé des chiffres dans la journée
        assert _day(bot)[1] == ("Thu 13:30", "explainer")
        again = auto_bot(settings, state, budget, parts, FormatAnalytics(feature=("tip", "autre tirage")))
        assert _day(again)[1] == ("Thu 13:30", "explainer")   # redémarrage : le plan du jour est dans l'état
        assert len(an.asked) == 1

    def test_a_proven_format_also_takes_the_place_of_a_news_post(self, settings, state, budget, parts, clock):
        clock(9, 0)
        an = FormatAnalytics(feature=("explainer", "essai"), second=("thread", "🧵 1,9x contre 1,0x"))
        bot = auto_bot(settings, state, budget, parts, an)
        occs = bot._occurrences((0,))
        assert [(o.strftime("%H:%M"), s.kind) for o, s in occs] == [("08:00", "gm"), ("13:30", "explainer"),
                                                                     ("18:00", "thread")]
        assert occs[2][1].key == "thread-thu-1800"            # toujours trois posts ce jour-là
        assert state.data["format_plan"]["2026-10-15"]["second"] == "thread"
        text = bot.plan_text()
        assert "🎯 Formats aujourd'hui : 🎬 vidéo explicative — essai" in text
        assert "🧵 thread à la place d'un post d'actu" in text

    def test_a_thread_never_sits_next_to_another_post(self, settings, state, budget, parts, clock):
        """Un post d'actu à moins de 3 h d'un autre post ne peut pas devenir un thread."""
        settings.post_slots = parse_post_slots("tip@13:30,news@15:00,news@19:00")
        clock(8, 0)
        bot = auto_bot(settings, state, budget, parts, FormatAnalytics(second=("thread", "prouvé")))
        assert bot._second_slot(bot._feature_slot()).key == "news-1900"
        settings.post_slots = parse_post_slots("tip@13:30,news@15:00")
        assert bot._second_slot(bot._feature_slot()) is None
        # Et un thread au grand créneau écarte, comme avant, le post d'actu trop proche.
        state.data.pop("format_plan", None)
        bot2 = auto_bot(settings, state, budget, parts, FormatAnalytics(feature=("thread", "tiré")))
        assert [(o.strftime("%H:%M"), s.kind) for o, s in bot2._occurrences((0,))] == [("13:30", "thread")]

    def test_too_late_for_today_the_fixed_day_stays(self, settings, state, budget, parts, clock):
        clock(12, 30)                                         # la rédaction de 13:30 a pu commencer
        an = FormatAnalytics(feature=("thread", "tiré"))
        bot = auto_bot(settings, state, budget, parts, an)
        assert _day(bot) == [("Thu 08:00", "gm"), ("Thu 13:30", "tip"), ("Thu 18:00", "news")]
        assert state.data["format_plan"]["2026-10-15"]["static"] is True
        assert _day(bot, 1) == [("Fri 08:00", "gm"), ("Fri 13:30", "thread"), ("Fri 18:00", "news")]
        assert _day(bot) == [("Thu 08:00", "gm"), ("Thu 13:30", "tip"), ("Thu 18:00", "news")]   # et ça ne change plus

    def test_no_figures_keep_the_fixed_days(self, settings, state, budget, parts, clock):
        clock(9, 0)
        bot = auto_bot(settings, state, budget, parts, FormatAnalytics(feature=None))
        assert _day(bot, 1) == [("Fri 08:00", "gm"), ("Fri 14:00", "explainer"), ("Fri 18:00", "news")]
        assert state.data["format_plan"]["2026-10-16"] == {"static": True, "why": "pas assez de chiffres"}

    def test_past_and_far_days_are_never_decided(self, settings, state, budget, parts, clock):
        clock(9, 0)
        an = FormatAnalytics(feature=("thread", "tiré"))
        bot = auto_bot(settings, state, budget, parts, an)
        assert _day(bot, -1) == [("Wed 08:00", "gm"), ("Wed 13:30", "tip"), ("Wed 18:00", "news")]
        assert _day(bot, 2) == [("Sat 08:00", "gm"), ("Sat 13:30", "tip"), ("Sat 18:00", "news")]
        assert an.asked == [] and not state.data.get("format_plan")

    def test_what_is_planned_but_not_published_counts_as_a_try(self, settings, state, budget, parts, clock):
        clock(9, 0)
        an = FormatAnalytics(feature=("explainer", "essai"), second=("thread", "prouvé"))
        bot = auto_bot(settings, state, budget, parts, an)
        bot._occurrences((0, 1))
        assert an.asked[0][1] == {} and an.asked[1][1] == {"explainer": 1, "thread": 1}
        state.data["published"].append({"tweet_id": "1", "kind": "explainer", "text": "x",
                                        "created_at": "2026-10-15T13:31:00+02:00"})
        plans = state.data["format_plan"]
        # Aujourd'hui : la vidéo est publiée (elle ne compte plus), le thread pas encore ; demain : les deux.
        assert bot._pending_formats(plans, "2026-10-15", "2026-10-17") == {"thread": 2, "explainer": 1}
        assert bot._pending_formats(plans, "2026-10-15", "2026-10-16") == {"thread": 1}
        assert bot._pending_formats(plans, "2026-10-16", "2026-10-17") == {"thread": 1, "explainer": 1}   # hier ne compte plus

    def test_a_crash_in_the_choice_keeps_the_fixed_day(self, settings, state, budget, parts, clock):
        clock(9, 0)

        class Broken(FormatAnalytics):
            def choose_format(self, candidates, rng, pending=None):
                raise RuntimeError("stats illisibles")

        bot = auto_bot(settings, state, budget, parts, Broken())
        assert _day(bot) == [("Thu 08:00", "gm"), ("Thu 13:30", "tip"), ("Thu 18:00", "news")]
        assert state.data["format_plan"]["2026-10-15"]["static"] is True

    def test_nothing_solid_for_a_video_gives_a_post_instead(self, settings, state, budget, parts, clock):
        settings.approval_mode = "auto"
        clock(9, 0)
        writer = VideoWriter(ok=False)
        writer.queues["post"] = [_shot_draft("tip")]          # le post de remplacement, avec sa photo à chercher
        bot = auto_bot(settings, state, budget, parts, writer=writer)
        bot._occurrences((0,))
        clock(12, 0)                                          # 1 h 30 avant : rédaction
        assert bot.plan_slots() == 1
        assert writer.names() == ["draft_explainer", "draft_explainer", "draft_post"]
        assert writer.calls[-1][1] == "tip"                   # le grand créneau redevient « le futur arrive »
        item = parts["approvals"].created[0]
        assert item["kind"] == "tip" and item["slot_key"] == "explainer-thu-1330"
        assert state.slot_item_id("2026-10-15", "explainer-thu-1330") == item["id"]
        assert any("remplacé par un post" in n for n in parts["approvals"].notes)
        assert parts["visual"].calls == [("tip", "tip_2026-10-15")]

    def test_nothing_solid_for_a_thread_in_a_news_slot_gives_the_news_post(self, settings, state, budget, parts,
                                                                           clock):
        settings.approval_mode = "auto"
        clock(9, 0)
        writer = VideoWriter()
        writer.default_thread = False
        bot = auto_bot(settings, state, budget, parts, FormatAnalytics(feature=("tip", "tiré"),
                                                                       second=("thread", "prouvé")), writer=writer)
        bot._occurrences((0,))
        clock(16, 30)                                         # 1 h 30 avant le thread de 18:00
        state.mark_slot("2026-10-15", "tip-1330", "déjà-fait")
        assert bot.plan_slots() == 1
        assert writer.names() == ["draft_thread", "draft_thread", "draft_post"] and writer.calls[-1][1] == "news"
        assert parts["approvals"].created[0]["kind"] == "news"
        assert parts["approvals"].created[0]["slot_key"] == "thread-thu-1800"

    def test_when_even_the_post_fails_the_slot_is_skipped(self, settings, state, budget, parts, clock):
        settings.approval_mode = "auto"
        clock(9, 0)
        writer = VideoWriter(ok=False)
        writer.default_post = False
        bot = auto_bot(settings, state, budget, parts, writer=writer)
        bot._occurrences((0,))
        clock(12, 0)
        bot.plan_slots()
        assert parts["approvals"].created == []
        assert state.slot_item_id("2026-10-15", "explainer-thu-1330") == SLOT_SKIPPED

    def test_with_the_fixed_days_a_format_without_story_is_still_skipped(self, settings, state, budget, parts,
                                                                         clock):
        settings.explainer_slots = parse_explainer_slots("thu@13:30")
        writer = VideoWriter(ok=False)
        bot = video_bot(settings, state, budget, parts, writer=writer)
        clock(13, 0)
        bot.plan_slots()
        assert writer.names() == ["draft_explainer", "draft_explainer"]        # aucun post de remplacement
        assert state.slot_item_id("2026-10-15", "explainer-thu-1330") == SLOT_SKIPPED

    @pytest.mark.parametrize("genre, cle", [("explainer", "explainer-thu-1330"), ("thread", "thread-thu-1330")])
    def test_on_a_fixed_day_the_post_takes_its_place_back(self, settings, state, budget, parts, clock, genre, cle):
        """23/12/2026 : pas encore assez de chiffres, donc planning fixe ; la vidéo refusée faisait perdre le
        post de 12 h 30, que rien ne remplaçait."""
        settings.approval_mode = "auto"
        clock(9, 0)
        writer = VideoWriter(ok=False)
        writer.default_thread = False
        bot = auto_bot(settings, state, budget, parts, FormatAnalytics(feature=None), writer=writer)
        settings.explainer_slots = parse_explainer_slots("thu@13:30" if genre == "explainer" else "fri@14:00")
        settings.thread_slots = parse_thread_slots("thu@13:30" if genre == "thread" else "sun@18:00")
        assert _day(bot) == [("Thu 08:00", "gm"), ("Thu 13:30", genre), ("Thu 18:00", "news")]
        assert state.data["format_plan"]["2026-10-15"]["static"] is True
        clock(12, 0)
        assert bot.plan_slots() == 1
        assert writer.calls[-1][1] == "tip" and writer.names()[-1] == "draft_post"
        item = parts["approvals"].created[0]
        assert item["kind"] == "tip" and item["slot_key"] == cle                      # le post qui avait cédé sa place

    def test_on_a_fixed_day_a_format_that_replaced_nothing_adds_no_post(self, settings, state, budget, parts, clock):
        settings.approval_mode = "auto"
        clock(9, 0)
        writer = VideoWriter(ok=False)
        bot = auto_bot(settings, state, budget, parts, FormatAnalytics(feature=None), writer=writer)
        settings.explainer_slots = parse_explainer_slots("thu@15:30")                  # à 2 h des autres posts
        assert _day(bot) == [("Thu 08:00", "gm"), ("Thu 13:30", "tip"), ("Thu 15:30", "explainer"), ("Thu 18:00", "news")]
        slot = settings.explainer_slots[0]
        assert bot._fallback_kind(slot, clock(12, 0).replace(hour=15, minute=30)) is None

    def test_photos_follow_the_figures(self, settings, state, budget, parts, clock):
        seen: list[tuple] = []

        def finder(s, draft, writer, tag):
            seen.append((s.photos_enabled, s.second_image_enabled, s.videos_enabled))
            return None, None

        clock(9, 0)
        an = FormatAnalytics(photo=(False, "avec photo 0,70x (9 posts), texte seul 1,10x (12 posts)"))
        bot = auto_bot(settings, state, budget, dict(parts, visual=finder), an)
        bot._visual(_shot_draft("news"), "news_x")
        test_post = _shot_draft("news")
        test_post.style_test = True                           # un post d'essai garde la photo : on continue de mesurer
        bot._visual(test_post, "news_y")
        an.photo = (True, "")
        bot._visual(_shot_draft("news"), "news_z")
        assert seen == [(False, False, True), (True, True, True), (True, True, True)]
        assert settings.photos_enabled is True                # les réglages eux-mêmes ne changent jamais
        settings.format_auto = False
        an.photo = (False, "net")
        bot._visual(_shot_draft("news"), "news_w")
        assert seen[-1] == (True, True, True)                 # réglage coupé : comme avant


# ---------------------------------------------------------------------------
# L'agent d'analyse dans la boucle (consigne du propriétaire, 24/11/2026 : « analyse avec les
# agents et prends les bonnes décisions, tout est question de trend, de chiffre et d'algorithme »)
# ---------------------------------------------------------------------------
class StubStrategist:
    def __init__(self, due: bool = True, memo=None) -> None:
        self._due = due
        self.memo_out = {"editor": [], "writer": []} if memo is None else memo
        self.reviews = 0
        self.watched = 0

    def watch(self) -> None:
        self.watched += 1

    def due(self) -> bool:
        return self._due

    def review(self, force: bool = False):
        self.reviews += 1
        self._due = False
        return self.memo_out

    def report_fr(self, memo=None) -> str:
        return "🧠 Analyse automatique : 2 consignes"

    def editor_block(self) -> str:
        return "STRATEGY FOR CHOOSING STORIES: breaking news first"

    def writer_block(self) -> str:
        return "STRATEGY FOR WRITING: end with a statement"

    def test_block(self) -> str:
        return "WHAT TO TRY IN THIS TEST POST: a two-line post"


class EditorWriter(StubWriter):
    def __init__(self) -> None:
        super().__init__()
        self.editor_context = ""

    def set_editor_context(self, text: str) -> None:
        self.editor_context = text


def strategy_bot(settings, state, budget, parts, strategist, **over) -> Bot:
    p = dict(parts)
    p.update(over)
    bot = Bot(settings, llm=object(), x=FakeX(), telegram=FakeTelegram(), news=p["news"], state=state,
              writer=p["writer"], approvals=p["approvals"], publisher=p["publisher"], comments=p["comments"],
              radar=p["radar"], analytics=p["analytics"], budget=budget, prepare_visual=p["visual"],
              rng=random.Random(0), strategist=strategist)
    bot.trends = None
    return bot


class TestStrategyInTheLoop:
    def test_off_by_default(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        assert settings.strategy_enabled is False and bot.strategist is None and bot.maybe_strategy() == 0

    def test_the_real_agent_is_built_when_the_setting_is_on(self, settings, state, budget, parts, clock):
        settings.strategy_enabled = True
        bot = make_bot(settings, state, budget, parts)
        from bot.algo import AlgoWatch
        from bot.strategy import Strategist
        assert isinstance(bot.strategist, Strategist) and isinstance(bot.strategist.algo, AlgoWatch)
        assert bot.strategist.analytics is bot.analytics and bot.strategist.writer is bot.writer

    def test_a_due_review_runs_and_is_reported_to_the_owner(self, settings, state, budget, parts, clock):
        st = StubStrategist()
        bot = strategy_bot(settings, state, budget, parts, st)
        assert bot.maybe_strategy() == 1 and st.reviews == 1
        assert parts["approvals"].notes == ["🧠 Analyse automatique : 2 consignes"] and parts["approvals"].silent == [True]
        assert bot.maybe_strategy() == 0 and st.reviews == 1          # plus dû : rien
        assert st.watched == 2                                        # l'algorithme de X est surveillé à chaque passage

    def test_no_review_no_message(self, settings, state, budget, parts, clock):
        st = StubStrategist()
        st.memo_out = None                                            # pas assez de chiffres, ou Claude muet
        st.review = lambda force=False: None
        bot = strategy_bot(settings, state, budget, parts, st)
        assert bot.maybe_strategy() == 0 and parts["approvals"].notes == []

    def test_it_waits_when_claude_is_down(self, settings, state, budget, parts, clock):
        st = StubStrategist()

        class DownLLM:
            def paused(self):
                return True

        bot = strategy_bot(settings, state, budget, parts, st)
        bot.llm = DownLLM()
        assert bot.maybe_strategy() == 0 and st.reviews == 0 and st.due() is True     # réessayé plus tard

    def test_the_loop_runs_it_last_and_not_when_paused(self, settings, state, budget, parts, clock):
        clock(3, 0)
        st = StubStrategist()
        bot = strategy_bot(settings, state, budget, parts, st)
        first = bot.tick()                                            # ce tour rédige un créneau : pas d'analyse en plus
        assert first["plan"] == 1 and "strategy" not in first and st.reviews == 0
        assert bot.tick()["strategy"] == 1 and st.reviews == 1        # tour suivant, rien à rédiger : l'analyse passe
        st2 = StubStrategist()
        bot2 = strategy_bot(settings, state, budget, parts, st2)
        state.data["paused"] = True
        assert "strategy" not in bot2.tick() and st2.reviews == 0

    def test_the_editor_and_the_writer_read_the_directives(self, settings, state, budget, parts, clock):
        writer = EditorWriter()
        bot = strategy_bot(settings, state, budget, parts, StubStrategist(due=False), writer=writer)
        bot.style_rng = random.Random(1)
        bot.style_rng.random = lambda: 0.9                            # pas un post d'essai
        perf, test = bot._context("news")
        assert test is False
        assert "STRATEGY FOR CHOOSING STORIES: breaking news first" in writer.editor_context
        assert perf.endswith("STRATEGY FOR WRITING: end with a statement") and "WHAT TO TRY" not in perf

    def test_a_test_post_gets_the_idea_to_try_instead(self, settings, state, budget, parts, clock):
        writer = EditorWriter()
        bot = strategy_bot(settings, state, budget, parts, StubStrategist(due=False), writer=writer)
        bot.style_rng.random = lambda: 0.1                            # post d'essai
        perf, test = bot._context("news")
        assert test is True
        assert "STRATEGY FOR CHOOSING STORIES" not in writer.editor_context
        assert perf.endswith("WHAT TO TRY IN THIS TEST POST: a two-line post") and "STRATEGY FOR WRITING" not in perf


# ---------------------------------------------------------------------------
# Le nombre de posts par jour décidé par l'agent d'analyse (bot/limits.py)
# ---------------------------------------------------------------------------
class TestPostLimitsInTheLoop:
    def _decide(self, state, scheduled: int, reactive: int, date: str = "2026-10-15") -> None:
        state.data["post_limits"] = [{"from": date, "scheduled": scheduled, "reactive": reactive,
                                      "decided_at": "2026-10-14T09:00:00+02:00"}]

    def test_by_default_nothing_changes(self, settings, state, budget, parts, clock):
        clock(9, 0)
        bot = make_bot(settings, state, budget, parts)
        assert [s.key for _o, s in bot._occurrences((0,))] == ["gm-0800", "tip-1330", "news-1800"]
        assert bot.limits.reactive() == settings.reactive_max_per_day

    def test_one_more_post_a_day(self, settings, state, budget, parts, clock):
        clock(7, 0)
        settings.post_slots = parse_post_slots("tip@14:30,news@19:00,news@23:00")
        self._decide(state, 4, settings.reactive_max_per_day)
        bot = make_bot(settings, state, budget, parts)
        assert [s.key for _o, s in bot._occurrences((0,))] == ["news-0900", "tip-1430", "news-1900", "news-2300"]
        assert [s.key for _o, s in bot._occurrences((-1,))] == ["tip-1430", "news-1900", "news-2300"]   # hier : avant la décision

    def test_one_post_less_a_day(self, settings, state, budget, parts, clock):
        clock(7, 0)
        settings.post_slots = parse_post_slots("tip@14:30,news@19:00,news@23:00")
        self._decide(state, 2, settings.reactive_max_per_day)
        bot = make_bot(settings, state, budget, parts)
        assert [s.key for _o, s in bot._occurrences((0,))] == ["tip-1430", "news-1900"]

    def test_the_breaking_cap_follows_the_decision(self, settings, state, budget, parts, clock):
        clock(15, 0)
        settings.reactive_enabled = True
        settings.reactive_max_per_day = 1
        bot = make_bot(settings, state, budget, parts)
        state.incr("reactive")
        assert bot.maybe_reactive(force=True) == 0                 # plafond du jour atteint : 1 sur 1
        self._decide(state, bot.limits.scheduled_base(), 2)
        assert bot.limits.reactive() == 2 and "⚡ Réactif : 1/2 aujourd'hui" in bot.plan_text()

    def test_with_the_formats_chosen_by_the_figures(self, settings, state, budget, parts, clock):
        clock(7, 0)
        settings.post_slots = parse_post_slots("tip@14:30,news@19:00,news@23:00")
        self._decide(state, 4, settings.reactive_max_per_day)
        bot = auto_bot(settings, state, budget, parts,
                       FormatAnalytics(feature=("explainer", "essai"), second=("thread", "prouvé")))
        assert [(o.strftime("%H:%M"), s.kind) for o, s in bot._occurrences((0,))] == [
            ("09:00", "news"), ("14:30", "explainer"), ("19:00", "thread"), ("23:00", "news")]

    def test_the_real_analyst_gets_the_limits(self, settings, state, budget, parts, clock):
        settings.strategy_enabled = True
        bot = make_bot(settings, state, budget, parts)
        assert bot.strategist.limits is bot.limits and bot.limits.budget is budget


# ---------------------------------------------------------------------------
# Chaque post note s'il colle à une tendance du jour
# ---------------------------------------------------------------------------
class MatchTrends:
    def __init__(self, answer: str = "gta 6") -> None:
        self.answer = answer
        self.seen: list[list[str]] = []

    def block(self) -> str:
        return ""

    def match(self, texts):
        self.seen.append(list(texts))
        return self.answer


class TestTrendFlag:
    def test_the_draft_is_checked_against_the_trends_of_the_day(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        bot.trends = MatchTrends()
        draft = _shot_draft("news", "683 million hours of GTA 6.")
        bot._mark_trend(draft)
        assert draft.trend == "gta 6"
        assert bot.trends.seen == [["683 million hours of GTA 6.", "A home robot folds laundry on its own"]]

    def test_a_scheduled_post_carries_the_flag(self, settings, state, budget, parts, clock):
        seen = {}
        real = parts["approvals"].create_post_item

        def spy(draft, **kw):
            seen["trend"] = draft.trend
            return real(draft, **kw)

        parts["approvals"].create_post_item = spy
        bot = make_bot(settings, state, budget, parts)
        bot.trends = MatchTrends("Grand Theft Auto VI")
        clock(11, 0)                                               # rédaction du post de 13:30
        state.mark_slot("2026-10-15", "gm-0800", "déjà-fait")
        assert bot.plan_slots() == 1 and seen["trend"] == "Grand Theft Auto VI"

    def test_without_trends_or_when_matching_fails_nothing_breaks(self, settings, state, budget, parts, clock):
        bot = make_bot(settings, state, budget, parts)
        bot.trends = None
        draft = _shot_draft("news")
        bot._mark_trend(draft)
        assert draft.trend == ""
        bot.trends = MatchTrends()
        bot.trends.match = lambda texts: 1 / 0
        bot._mark_trend(draft)
        assert draft.trend == ""
        bot._mark_trend(None)


# ---------------------------------------------------------------------------
# Corrections du 01/12/2026
# ---------------------------------------------------------------------------
class TestDecemberFixes:
    def test_a_thread_is_never_a_test_post(self, settings, state, budget, works_parts, clock):
        """Les essais (1 post prévu sur 4) ne tombent plus sur nos deux meilleurs formats."""
        bot = works_bot(settings, state, budget, works_parts, draw=0.0)       # le tirage dit « essai »
        now = clock(13, 45, day=13)                                             # mardi
        occ = now.replace(hour=15, minute=0)
        bot._draft_slot(Slot("thread", occ.time(), occ.weekday()), occ, occ.strftime("%Y-%m-%d"))
        w = works_parts["writer"]
        assert w.calls[0][0] == "draft_thread"
        assert "TEST" not in w.contexts[0] and "OUR BEST RECENT POSTS" in w.calls[0][4]
        assert w.drafts[0].style_test is False
        assert sched.NEVER_A_TEST == ("thread", "explainer")

    def test_a_single_post_can_still_be_a_test(self, settings, state, budget, works_parts, clock):
        bot = works_bot(settings, state, budget, works_parts, draw=0.0)
        now = clock(17, 0)
        occ = now.replace(hour=18, minute=0)
        bot._draft_slot(Slot("news", occ.time()), occ, occ.strftime("%Y-%m-%d"))
        assert "THIS PICK IS A TEST" in works_parts["writer"].contexts[0]

    def test_no_more_breaking_posts_once_too_many_stories_were_dropped(self, settings, state, budget, works_parts,
                                                                       clock):
        w = works_parts["writer"]
        w.default_reactive = True
        w.reactive_spent = lambda: True
        bot = works_bot(settings, state, budget, works_parts)
        clock(16, 0)
        assert bot.maybe_reactive() == 0
        assert w.calls == [] and state.count("reactive_checks") == 0       # ni Claude, ni vérification comptée
        w.reactive_spent = lambda: False
        assert bot.maybe_reactive() == 1
