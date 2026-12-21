"""Compte en français : quelles actus arrivent devant la rédaction en chef (21/12/2026). Le compte racontait
des histoires américaines à des gens qui vivent en France ; désormais, les titres français d'abord, et le
quotidien des gens (leur téléphone, leur banque, leurs courses, leurs trajets). Aucun appel réseau."""
from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from bot import config, filters, sources, trends
from bot.models import NewsItem
from bot.scheduler import Bot
from bot.utils import iso, now_local
from tests.test_strategy import FakeWriter, make, proposal

SETTINGS = json.loads((Path(__file__).resolve().parent.parent / "config" / "settings.json").read_text(encoding="utf-8"))
FEEDS = SETTINGS["news_feeds"]
quotidien = sources.topic_filter({"filter": "quotidien"})


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


@pytest.fixture
def fr(settings):
    settings.post_language, settings.open_topics = "fr", True
    filters.configure(settings)
    return settings


def titre(i: int, texte: str, lang: str = "fr", appeal: float = 1.0, heures: float = 3.0) -> NewsItem:
    it = NewsItem(id=f"{lang}{i}", title=texte, summary="", url=f"https://e{lang}{i}.fr/a", source="Franceinfo",
                  published=now_local() - timedelta(hours=heures), lang=lang)
    it.score = it.appeal = appeal
    return it


# ---------------------------------------------------------------------------
# Le filtre « quotidien » des journaux généralistes
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("texte", [
    "Faux conseillers bancaires : les banques devront rembourser les victimes",
    "Soldes d'hiver : une semaine de plus cette année",
    "La facture d'eau va augmenter en janvier dans plusieurs villes",
    "SNCF : ce qui change pour vos billets de train le 1er janvier",
    "Cyberattaque chez Fnac Darty : des données personnelles volées",
    "WhatsApp va permettre d'envoyer des messages sans numéro de téléphone",
    "Rappel de produits : ces jouets vendus chez Lidl sont dangereux",
    "Stationnement : cette application va disparaître dans votre ville",
    "Un robot livre les colis dans ce quartier de Lyon",
])
def test_everyday_stories_pass(texte):
    assert quotidien(texte), texte


@pytest.mark.parametrize("texte", [
    "Un homme mis en examen après un meurtre à Marseille",
    "Budget : le Premier ministre renversé par l'Assemblée",
    "Guerre en Ukraine : une frappe fait douze morts",
    "Ligue 1 : le PSG s'impose à Lens",
    "Mort d'un ancien ministre à 87 ans",
])
def test_politics_crime_and_football_do_not(texte):
    assert not quotidien(texte), texte


def test_the_other_filters_did_not_move():
    assert sources.topic_filter({"filter": "ai"})("ChatGPT learns to call you") and sources.topic_filter({}) is None
    assert not sources.topic_filter({"filter": "tech"})("Un homme mis en examen après un meurtre")


# ---------------------------------------------------------------------------
# Les flux livrés
# ---------------------------------------------------------------------------
def test_four_feeds_out_of_ten_are_french():
    francais = [f for f in FEEDS if f.get("lang") == "fr"]
    assert len(francais) >= 40 and len(francais) / len(FEEDS) > 0.4
    noms = {f["name"] for f in francais}
    assert {"Franceinfo", "TF1 Info", "Numerama", "Cybermalveillance.gouv.fr", "BFM Auto"} <= noms
    # La une d'un journal passe toujours par un filtre : sinon, faits divers et politique remplissent la liste.
    for f in francais:
        if any(bout in f["url"] for bout in ("titres.rss", "rss-une", "all_headline", "europe1.fr/rss", "midilibre.fr/rss",
                                             "rss/une", "economie", "decouverte")):
            assert f.get("filter") == "quotidien" or "consommation" in f["url"], f


def test_a_french_feed_marks_its_items():
    rss = ("<?xml version='1.0'?><rss version='2.0'><channel><title>F</title><item><title>La SNCF change ses billets</title>"
           "<link>https://e.fr/a</link><description>Une nouveauté.</description></item></channel></rss>")
    assert sources.parse_rss(rss, {"name": "F", "url": "https://e.fr/rss", "lang": "fr"})[0].lang == "fr"
    assert sources.parse_rss(rss, {"name": "F", "url": "https://e.fr/rss"})[0].lang == ""


# ---------------------------------------------------------------------------
# Le classement
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("genre", ["news", "tip", "reactive", "thread", "lesson"])
def test_french_headlines_fill_most_of_the_list(genre):
    ici = [titre(i, f"Une histoire française numéro {i}") for i in range(40)]
    ailleurs = [titre(i, f"A much stronger American story {i}", "", appeal=9.0) for i in range(40)]
    liste = sources.top_for(genre, ailleurs + ici, 20, french=True)
    langues = [it.lang for it in liste]
    assert len(liste) == 20 and langues == ["fr"] * 14 + [""] * 6
    assert all(it.lang == "" for it in sources.top_for(genre, ailleurs + ici, 20, french=False))   # anglais : inchangé


def test_the_list_is_full_when_one_side_is_short():
    ici = [titre(i, f"Une histoire française numéro {i}") for i in range(30)]
    peu = [titre(i, f"American story {i}", "") for i in range(2)]
    assert [it.lang for it in sources.top_for("news", ici + peu, 20, french=True)] == ["fr"] * 18 + [""] * 2
    beaucoup = [titre(i, f"American story {i}", "") for i in range(30)]
    assert [it.lang for it in sources.top_for("news", ici[:3] + beaucoup, 20, french=True)] == ["fr"] * 3 + [""] * 17


def test_everyday_life_is_pushed_and_a_disguised_promo_is_not():
    def facteur(texte, lang="fr", french=True):
        return sources.audience_factor(titre(1, texte, lang), french)
    assert facteur("Les banques vont rembourser les victimes de faux conseillers") == sources.WOW_BOOST
    assert facteur("Les banques vont rembourser les victimes de faux conseillers", french=False) == 1.0
    promo = facteur("Ce téléphone Samsung passe à 199 euros chez ce marchand")
    assert promo < facteur("Ce téléphone Samsung se plie en trois") and promo <= sources.WOW_BOOST * 0.3 + 1e-9


# ---------------------------------------------------------------------------
# Tendances, agent d'analyse, notes du rédacteur
# ---------------------------------------------------------------------------
def test_the_market_is_the_big_french_news_accounts(monkeypatch):
    monkeypatch.setenv("POST_LANGUAGE", "fr")
    assert config.load_settings().market_accounts == list(config.MARKET_ACCOUNTS_FR)
    monkeypatch.setenv("POST_LANGUAGE", "en")
    assert config.load_settings().market_accounts == list(config.DEFAULT_MARKET_ACCOUNTS)


def test_changing_the_accounts_reads_the_new_ones_once_and_forgets_the_old(fr, state):
    """À l'installation, l'état garde encore les comptes américains : ils ne passent jamais pour français."""
    lus = []

    class X:
        def user_ids(self, handles):
            return {h: f"id-{h}" for h in handles}

        def user_posts(self, uid, max_results=10, optional=False):
            lus.append(uid)
            return [{"id": f"t-{uid}", "text": f"Une nouvelle de {uid}", "created_at": iso(now_local()),
                     "public_metrics": {"like_count": 900}}], None

    fr.market_watch_enabled, fr.market_accounts = True, ["CerfiaFR", "AlertesInfos"]
    recent = iso(now_local() - timedelta(hours=2))
    state.data["trends"] = {"market": {"checked_at": recent, "at": recent, "ids": {"minchoi": "1"}, "rows": [
        {"id": "9", "handle": "minchoi", "text": "This AI is insane", "created_at": recent, "likes": 99999}]}}
    tw = trends.TrendWatch(fr, state, http_get=lambda url, accept: (404, ""), x=X())
    assert "This AI is insane" not in (tw.block() or "")
    tw.refresh_market()
    assert sorted(set(lus)) == ["id-AlertesInfos", "id-CerfiaFR"]
    deja = len(lus)
    assert tw.refresh_market() is False and len(lus) == deja                      # une lecture payante par jour
    bloc = tw.block()
    assert "@CerfiaFR" in bloc and "minchoi" not in bloc


def test_a_day_without_budget_does_not_cost_the_next_one(fr, state):
    from bot.x_api import XError

    class X:
        pauvre, muet = True, True

        def user_ids(self, handles):
            if self.muet:
                raise XError("network", "pas de réseau")
            return {h: f"id-{h}" for h in handles}

        def user_posts(self, uid, max_results=10, optional=False):
            if self.pauvre:
                raise XError("budget", "plafond du jour atteint")
            return [{"id": f"t-{uid}", "text": "Une nouvelle", "created_at": iso(now_local()),
                     "public_metrics": {"like_count": 5}}], None

    fr.market_watch_enabled, fr.market_accounts = True, ["CerfiaFR"]
    x = X()
    tw = trends.TrendWatch(fr, state, http_get=lambda url, accept: (404, ""), x=x)
    tw.refresh_market()
    x.muet = False
    tw.refresh_market()
    assert "@CerfiaFR" not in (tw.block() or "")
    x.pauvre = False
    tw.refresh_market()
    assert "@CerfiaFR" in tw.block() and tw.refresh_market() is False


def test_the_editor_is_told_whose_reactions_these_are(fr, state):
    tw = trends.TrendWatch(fr, state, http_get=lambda url, accept: (404, ""))
    tw._market_rows = lambda _now: [{"handle": "CerfiaFR", "text": f"Une nouvelle {i}", "likes": 900 - i, "reposts": 3}
                                    for i in range(12)]
    bloc = tw.block()
    assert "What people in France react to on X" in bloc and "never copy them" in bloc
    assert bloc.count("@CerfiaFR") == trends.MAX_MARKET_FR


def test_the_analysis_agent_no_longer_touches_the_writing(fr, settings, state):
    """Ses consignes d'écriture (« ouvre sur ceci, finis sur cela ») sont ignorées ; ses choix d'histoires, non."""
    analyste = FakeWriter()
    st = make(fr, state, writer=analyste)
    assert proposal()["writer"], "l'exemple n'a pas de consigne d'écriture : ce test ne vérifierait rien"
    assert st.review(force=True) is not None
    montrees = " ".join(analyste.checks[0][3])
    assert "for choosing stories" in montrees and "for writing" not in montrees
    assert st.editor_block() and st.writer_block() == ""
    fr.post_language = "en"                                                     # le compte anglais garde les deux
    st = make(fr, state, writer=analyste)
    assert st.review(force=True) is not None and "for writing" in " ".join(analyste.checks[1][3])


def test_the_writer_no_longer_gets_our_old_posts(fr, state, fake_x, budget):
    """« Patience, colosse. » était l'un des trois modèles à imiter : le rédacteur n'en reçoit plus aucun."""
    bot = SimpleNamespace(settings=fr, analytics=SimpleNamespace(performance_notes=lambda: "NOS CHIFFRES",
                                                                 style_notes=lambda test: "NOS MODÈLES"),
                          strategist=SimpleNamespace(test_block=lambda: "ESSAI", writer_block=lambda: "CONSIGNES"))
    assert Bot._perf(bot) == "" and Bot._perf(bot, True) == ""
    fr.post_language = "en"
    assert "NOS MODÈLES" in Bot._perf(bot) and "CONSIGNES" in Bot._perf(bot)
