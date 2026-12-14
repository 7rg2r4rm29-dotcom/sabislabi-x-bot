"""Corrections de la collecte des actus (compte en français) : interdits français à la collecte,
bons plans, histoires « formation », petits restes. Aucun appel réseau."""
from __future__ import annotations

from datetime import timedelta

import pytest

from bot import filters, sources
from bot.models import NewsItem
from bot.sources import NewsHub
from bot.utils import now_local


@pytest.fixture(autouse=True)
def _frozen(clock):
    return clock


def _item(title: str, summary: str = "", source: str = "Src", hours: float = 2.0, appeal: float = 1.0,
          official: bool = False) -> NewsItem:
    return NewsItem(id=title, title=title, summary=summary, url=f"https://ex.com/{abs(hash(title))}",
                    source=source, published=now_local() - timedelta(hours=hours), official=official,
                    appeal=appeal, score=appeal)


def _hub(settings, state):
    settings.news_feeds = []
    settings.x_news_accounts = []
    return NewsHub(settings, state, x=None, http_get=lambda *a, **k: (404, ""))


# ---------------------------------------------------------------------------
# Tâche 1 : les interdits français à la collecte
# ---------------------------------------------------------------------------
FR_NEVER = [
    "Un commentateur de foot décédé revient dans un jeu vidéo grâce à l'IA",
    "Le procès d'OpenAI contre le New York Times s'ouvre lundi",
    "L'armée française teste un chien robot",
    "Des soldats équipés de lunettes connectées",
    "Séisme au Japon : des robots fouillent les décombres",
    "La police teste des lunettes à reconnaissance faciale",
    "Un comédien de doublage est mort : une IA a refait sa voix",
]
EN_NEVER = [
    "A dead football commentator returns in a video game thanks to AI",
    "British army tests a robot dog",
    "Soldiers get smart glasses",
]


@pytest.mark.parametrize("title", FR_NEVER + EN_NEVER)
def test_closed_topics_drop_french_and_english_never_topics(settings, state, title):
    hub = _hub(settings, state)
    assert hub._blocked_reason(_item(title)) is not None


def test_hard_block_hit_returns_the_french_term():
    assert sources.hard_block_hit("Un comédien de doublage est mort : une IA a refait sa voix")
    assert sources.hard_block_hit("Le procès d'OpenAI s'ouvre lundi")
    assert sources.hard_block_hit("Un robot plie le linge") is None
    # filters.hard_blocked a trouvé un mot : hard_block_hit le confirme (anglais) ou rend le mot
    # français, même quand un mot anglais se cache dans un autre (« died » dans « studied »).
    for text, term in (("A shooting at the robotics lab", "shooting"),
                       ("Robots help after the earthquake", "earthquake")):
        assert filters.hard_blocked(text) == term
        assert sources.hard_block_hit(text) == term
    mixed = "Un robot mort : elle studied robotics"
    assert filters.hard_blocked(mixed)
    assert sources.hard_block_hit(mixed) == filters.hard_blocked(mixed)
    assert "mort" in sources.hard_block_hit(mixed).lower()


@pytest.fixture
def open_fr(settings):
    settings.post_language = "fr"
    settings.open_topics = True
    filters.configure(settings)
    return settings


@pytest.mark.parametrize("title", FR_NEVER + EN_NEVER)
def test_open_topics_keep_what_the_filters_allow(open_fr, state, title):
    hub = _hub(open_fr, state)
    text = f"{title}\n"
    expected = filters.off_limits_term(text) or filters.hard_blocked(text) or filters.military_term(text)
    assert expected is None
    assert hub._blocked_reason(_item(title)) is None


@pytest.mark.parametrize("title", [
    "Un influenceur s'est suicidé après une vague de deepfakes",
    "A teen took his own life after chatting with an AI",
    "Un casino de Las Vegas confie ses tables à une IA",
    "Une IA choisit le vin du dîner",
])
def test_open_topics_still_drop_the_owner_list(open_fr, state, title):
    hub = _hub(open_fr, state)
    text = f"{title}\n"
    assert filters.off_limits_term(text) or filters.hard_blocked(text)
    assert hub._blocked_reason(_item(title)) is not None


# ---------------------------------------------------------------------------
# Tâche 2 : les bons plans, sans jeter les vraies actus
# ---------------------------------------------------------------------------
NBSP, NNBSP = " ", " "
REAL_NEWS_FR = [
    "Ce robot humanoïde coûte moins de 5 000 € et il fait la vaisselle",
    "Renault dévoile une voiture électrique à moins de 20 000 €",
    "Unitree dévoile un robot humanoïde à moins de 6 000 €",
    "Xiaomi lance une voiture électrique à moins de 30 000 €",
    "Ce casque traduit vos conversations en direct pour moins de 200 €",
    "ChatGPT Plus passe à 25 € par mois en France",
    "ChatGPT Plus passe de 20 à 25 € par mois en France",
    "Tesla : la voiture à prix abordable arrive enfin en Europe",
    "L'IA pourrait supprimer 10-20 % des emplois de bureau d'ici cinq ans",
    "ChatGPT se trompe dans 10-15 % des cas",
    "Google promet 30 % de réduction de la consommation d'énergie de ses serveurs grâce à l'IA",
    "On a fait le test : ChatGPT peut-il vraiment remplacer un prof de maths ?",
    f"On a fait le test{NBSP}: ChatGPT peut-il vraiment remplacer un prof de maths ?",
    "ChatGPT réussit le test : il décroche son diplôme de médecine",
    "Crash-test : la voiture sans chauffeur de Waymo passe l'épreuve",
    "Meta accusé de tromper ses utilisateurs en promouvant son IA comme gratuite",
    "OpenAI a-t-il le bon plan pour rendre ChatGPT rentable ?",
    "ChatGPT contre Gemini : le comparatif des voix",
]
REAL_NEWS_EN = [
    "AI could wipe out 10-20% of entry-level office jobs",
    "Waymo's robotaxis cut crashes by 80-90%, study finds",
    "New battery charges 30-40% faster, researchers say",
    "Google's AI passes medical exam with a score of 85-90%",
    "AI cuts data-center energy use by 30-40%, Google says",
    "This robot vacuum's battery lasts 20-30% longer thanks to AI",
    "Humanoid robot now costs less than $6,000",
    "Disney signs $1 billion deal with OpenAI",
    "Test flight: SpaceX's Starship reaches orbit",
]
DEALS_FR = [
    "Bon plan : les AirPods passent de 279 à 199 €",
    f"Bon plan{NBSP}: le robot aspirateur Roborock à prix cassé",
    f"Bon plan{NNBSP}: la Switch 2 en promo",
    "Les meilleurs bons plans high-tech du week-end",
    "Code promo Fnac : 20 € de réduction sur les casques",
    "Le MacBook Air à prix cassé chez Darty",
    "Soldes d'hiver : les meilleures offres sur les TV OLED",
    "French Days : les offres à ne pas manquer",
    "Guide d'achat : quel robot aspirateur choisir en 2026 ?",
    "iPhone 17 : où le trouver au meilleur prix ?",
    "Test du Pixel 10 Pro : le meilleur appareil photo de l'année",
    "Test Samsung Galaxy S26 Ultra : notre avis complet",
    f"Test Samsung Galaxy S26 Ultra{NBSP}: un écran superbe",
    "Test : on a essayé les lunettes connectées de Meta",
    f"Test{NNBSP}: on a essayé les lunettes connectées de Meta",
    "-30 % sur le robot aspirateur Dreame L40",
    "Le casque Sony WH-1000XM5 à -30 % chez Amazon",
    "Les Galaxy Buds 3 profitent de 30 % de remise",
    "Les AirPods Pro 2 passent de 279 à 199 € chez Amazon",
    "La PS5 Pro tombe de 799 à 699 €",
]
DEALS_EN = [
    "Prime Day deals on Kindles",
    "50% off the Pixel Watch",
    "Best robot vacuum deals this week",
    "Promo codes for ChatGPT Plus",
    "Pixel 10 review: the best camera phone",
]


@pytest.mark.parametrize("title", REAL_NEWS_FR + REAL_NEWS_EN)
def test_real_news_is_never_dropped_as_a_deal(settings, state, title):
    hub = _hub(settings, state)
    assert hub._blocked_reason(_item(title)) is None
    assert not sources._SHOPPING_RE.search(title) or "comparatif" in title


@pytest.mark.parametrize("title", DEALS_FR + DEALS_EN)
def test_deal_and_review_titles_are_dropped(settings, state, title):
    hub = _hub(settings, state)
    reason = hub._blocked_reason(_item(title))
    assert reason and reason.startswith("bon plan")
    assert sources._SHOPPING_RE.search(title)       # le frein suit le blocage


@pytest.mark.parametrize("summary", ["The chip cuts power use by 15-20% compared with last year.",
                                     "Battery life drops by -5% in the cold, the team says."])
def test_a_range_in_an_english_summary_is_not_a_deal(summary):
    plain = sources.audience_factor(_item("New chip is twice as fast"))
    assert sources.audience_factor(_item("New chip is twice as fast", summary)) == plain


# Ce que la version d'avant le travail en français répondait (bloqué, freiné) pour ces titres anglais.
OLD_RELEASE_EN = [
    ("Big headphones deal: 40% off", True, True), ("Save $50 on the Pixel 9", True, True),
    ("Black Friday: the best TV deals", True, True), ("Hands-on with the Vision Pro 2", False, True),
    ("Is the Pixel 10 worth buying?", False, True), ("Price cut for the Quest 3", False, True),
    ("OpenAI's router picks the cheapest model", False, False), ("Our favorite picks of the year", True, True),
    ("Gift guide for gamers", True, True), ("AI could wipe out 10-20% of entry-level office jobs", False, False),
    ("Humanoid robot now costs less than $6,000", False, False),
    ("Test flight: SpaceX's Starship reaches orbit", False, False),
]


@pytest.mark.parametrize("title,blocked,penalised", OLD_RELEASE_EN)
def test_english_titles_are_treated_as_in_the_old_release(title, blocked, penalised):
    assert bool(sources._SHOPPING_BLOCK_RE.search(title)) is blocked
    assert bool(sources._SHOPPING_RE.search(title)) is penalised


# ---------------------------------------------------------------------------
# Tâche 3 : les histoires « formation » arrivent à la rédaction en chef
# ---------------------------------------------------------------------------
PILLAR_YES = [
    "Un ado de 14 ans a fait 250 000 $ avec Claude",
    "Elle gagne 3 000 € par mois avec des vidéos générées par IA",
    "À 17 ans, il a gagné une fortune avec une appli créée par l'IA",
    "Ce compte TikTok 100 % généré par IA a 3 M d'abonnés",
    "Comment utiliser ChatGPT pour préparer un entretien",
    "Voici comment elle a codé son appli avec ChatGPT sans savoir programmer",
    "Créer un site web avec l'IA, étape par étape",
    "Cette chanson créée avec l'IA est numéro 1 des ventes",
    "Ce créateur compte 2 millions d'abonnés sur TikTok",
    "Un side hustle avec l'IA qui rapporte vraiment",
    "A 17-year-old built an app with ChatGPT and makes $10,000 a month",
    "How to use Claude to plan your week",
    "Step-by-step: build a website with AI",
    "She built her online store with ChatGPT",
    "This AI band has 1 million followers",
    "His AI cat video went viral",
    "He makes $5,000 a month selling AI art",
]
PILLAR_NO = [
    "L'action Nvidia gagne 4 % à Wall Street",
    "Apple a gagné 3 % à Wall Street après ses résultats",
    "Windows 10 : Microsoft promet encore 2 ans de mises à jour de sécurité",
    "Garantie 5 ans sur les TV OLED",
    "Le PDG de Nvidia promet des puces 10 fois plus puissantes d'ici 5 ans",
    "Il y a 5 ans, Apple lançait le M1",
    "SFR augmente encore ses prix : les abonnés vont payer 3 € de plus",
    "Canal+ perd 200 000 abonnés en un trimestre",
    "ChatGPT Plus passe à 25 € par mois",
    "Un robot plie le linge tout seul",
    "OpenAI unveils a new model",
    "ChatGPT Plus costs $20 a month",
]


@pytest.mark.parametrize("title", PILLAR_YES)
def test_pillar_words_find_lesson_stories(title):
    assert sources.PILLAR_RE.search(title)
    assert sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", PILLAR_NO)
def test_pillar_words_skip_ordinary_news(title):
    assert not sources.is_pillar(_item(title))


def test_pillar_words_are_read_in_the_start_of_the_summary():
    lead = "Il a 17 ans. " + "x" * 400
    assert sources.is_pillar(_item("Une appli qui cartonne", "Voici comment il a fait avec l'IA, étape par étape."))
    assert not sources.is_pillar(_item("Une appli qui cartonne", "x" * 320 + " étape par étape"))
    assert not sources.is_pillar(_item("Une appli qui cartonne", lead))


def _pool():
    """300 actus fraîches (0 à 30 h) de 30 sources, et une histoire d'argent vieille de 6 jours."""
    items = [_item(f"Robot story number {i} folds laundry", source=f"Src{i % 30}", hours=(i % 30) + 0.5,
                   appeal=1.0 + (i % 5) * 0.1) for i in range(300)]
    money = _item("Un ado de 17 ans gagne 10 000 € par mois avec une appli créée avec l'IA",
                  source="Business Insider", hours=6 * 24, appeal=0.8)
    return items, money


def test_lesson_ranking_keeps_an_old_money_story_that_thread_ranking_drops():
    items, money = _pool()
    lesson = sources.top_for("lesson", items + [money], 120)
    thread = sources.top_for("thread", items + [money], 120)
    assert money in lesson and lesson[0] is money          # le bloc « formation » d'abord
    assert money not in thread
    assert len(lesson) == 120 and len({id(i) for i in lesson}) == 120


def test_lesson_ranking_caps_the_pillar_block_and_keeps_the_source_caps():
    items, _money = _pool()
    pillar = [_item(f"Voici comment le créateur numéro {i} gagne 2 000 € par mois avec l'IA",
                    source=f"Pillar{i % 4}", hours=24 + i, appeal=1.0) for i in range(80)]
    got = sources.top_for("lesson", items + pillar, 120)
    assert len(got) == 120
    first = [g for g in got if sources.is_pillar(g)]
    assert len(first) <= 120 // 3
    assert got[:len(first)] == first                        # bloc « formation » en tête
    per_source = max(3, 120 // 8)
    for src in {g.source for g in got}:
        assert sum(1 for g in got if g.source == src) <= per_source


def test_lesson_ranking_respects_the_official_cap():
    items, _money = _pool()
    official = [_item(f"How to use our new AI tool, part {i}", source=f"Off{i}", official=True, appeal=3.0)
                for i in range(20)]
    got = sources.top_for("lesson", items + official, 120)
    assert sum(1 for g in got if g.official) <= max(3, 120 // 15)


def test_lesson_ranking_without_pillar_story_is_the_thread_ranking():
    items, _money = _pool()
    assert sources.top_for("lesson", items, 120) == sources.top_for("thread", items, 120)


# Le câblage : Bot._news et l'aperçu demandent « lesson » seulement pour le compte en français.
import tests.test_scheduler as ts  # noqa: E402
import tests.test_main as tm       # noqa: E402


def _bot(settings, state, budget, news):
    parts = {"writer": ts.StubWriter(), "news": news, "approvals": ts.StubApprovals(state),
             "publisher": ts.StubPublisher(), "comments": ts.StubDesk(), "radar": ts.StubDesk(),
             "analytics": ts.StubAnalytics(), "visual": ts.VisualRecorder()}
    return ts.make_bot(settings, state, budget, parts)


@pytest.mark.parametrize("lang,kind,day,picker", [
    ("fr", "thread", 15, "lesson"), ("fr", "explainer", 15, "lesson"),
    ("fr", "thread", 16, "weekly"),          # vendredi : la semaine en revue ne change pas
    ("fr", "tip", 15, "tip"), ("fr", "news", 15, "news"), ("fr", "reactive", 15, "reactive"),
    ("en", "thread", 15, "thread"), ("en", "explainer", 15, "explainer"), ("en", "thread", 16, "weekly"),
    ("en", "tip", 15, "tip"),
])
def test_bot_news_asks_for_lesson_only_in_french(settings, state, budget, clock, lang, kind, day, picker):
    clock(10, 0, day=day)
    settings.post_language = lang
    news = ts.WindowNews()
    bot = _bot(settings, state, budget, news)
    bot._news(kind)
    assert news.picks == [(picker, 120)]


class _ExplainerPreviewWriter(tm.PreviewWriter):
    def draft_explainer(self, news, notes, perf):
        self.calls.append(("explainer", len(news), tuple(notes)))
        return None


@pytest.mark.parametrize("lang,expected", [("fr", ["lesson", "lesson", "tip"]),
                                           ("en", ["thread", "explainer", "tip"])])
def test_preview_asks_for_lesson_only_in_french(settings, tmp_path, clock, monkeypatch, lang, expected):
    clock(10, 0, day=15)
    settings.post_language = lang
    news = tm.PickingNews(["n1", "n2"])
    monkeypatch.setattr(tm, "PreviewWriter", _ExplainerPreviewWriter)
    tm.TestPreview()._run(settings, tmp_path, {}, kinds="thread,explainer,tip", news=news)
    assert [k for k, _n in news.picks] == expected


# ---------------------------------------------------------------------------
# Tâche 4 : petits restes
# ---------------------------------------------------------------------------
def test_old_line_directives_are_not_handed_back_to_the_analyst(settings, state):
    from bot.strategy import Strategist
    from bot.utils import iso
    state.data["strategy"] = {"at": iso(now_local() - timedelta(days=6)), "posts": 130,
                              "editor": [{"text": "Prefer stories an English-speaking gamer would forward."}],
                              "writer": [{"text": "Keep clear, idiom-light English."}]}
    st = Strategist(settings, state, analytics=None, writer=None)
    assert "English-speaking gamer" in st._previous_block()            # sans STATS_SINCE : comme avant
    settings.stats_since = (now_local() - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
    assert st.memo() is None and st._previous_block() == ""
    settings.stats_since = (now_local() - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
    assert "idiom-light" in st._previous_block()                        # décidées pour la ligne en cours


# Les flux dont l'adresse n'est pas celle du site (les articles, eux, sont sur le site).
_FEED_HOST_SITE = {"feeds.feedburner.com": "https://www.ign.com/", "feeds.bbci.co.uk": "https://www.bbc.co.uk/"}


def test_every_press_feed_is_a_press_site_for_images():
    import json
    from pathlib import Path
    from bot import visuals
    from bot.visuals import host_of
    feeds = json.loads((Path(__file__).resolve().parents[1] / "config" / "settings.json").read_text())["news_feeds"]
    missing = []
    for f in feeds:
        if f.get("official"):
            continue
        url = _FEED_HOST_SITE.get(host_of(f["url"]), f["url"])
        if not visuals.is_press_url(url):
            missing.append(f.get("name"))
    assert missing == []


@pytest.mark.parametrize("url", ["https://www.lemonde.fr/pixels/article/x.html", "https://www.frandroid.com/x",
                                 "https://www.lefigaro.fr/secteur/high-tech/x", "https://www.francetvinfo.fr/x",
                                 "https://www.numerama.com/tech/x.html"])
def test_usual_french_media_are_press_sites(url):
    from bot import visuals
    assert visuals.is_press_url(url) and not visuals.is_source_url(url)


# Score des titres français : un âge, une audience, de l'argent gagné par quelqu'un — pas un opérateur,
# la Bourse ni une garantie ; les jumeaux français des mots anglais.
@pytest.mark.parametrize("title,factor", [
    ("Free offre un nouveau service à tous ses abonnés Freebox", 1.0),
    ("SFR augmente encore ses prix : les abonnés vont payer 3 € de plus", 1.0),
    ("Canal+ perd 200 000 abonnés en un trimestre", 1.0),
    ("L'action Nvidia gagne 4 % à Wall Street après ses résultats", 1.0),
    ("Apple a gagné 3 % à Wall Street après ses résultats", 1.0),
    ("Windows 10 : Microsoft promet encore 2 ans de mises à jour de sécurité", 1.0),
    ("Garantie 5 ans sur les TV OLED", 1.0),
    ("Le PDG de Nvidia promet des puces 10 fois plus puissantes d'ici 5 ans", sources.INSIDER_PENALTY),
    ("Un ado de 14 ans a fait fortune avec une appli codée par ChatGPT", sources.WOW_BOOST),
    ("À 17 ans, elle crée une appli qui cartonne", sources.WOW_BOOST),
    ("Ce créateur a 3 millions d'abonnés sur TikTok", sources.WOW_BOOST),
    ("Elle gagne 3 000 € par mois avec ses vidéos IA", sources.WOW_BOOST),
    ("Samsung a dévoilé des lunettes qui traduisent en direct", sources.WOW_BOOST),
    ("Une maison construite par impression 3D en deux jours", sources.WOW_BOOST),
    ("Record du monde : ce train roule à 600 km/h", sources.WOW_BOOST),
    ("Un ordinateur quantique résout un problème en cinq minutes", sources.WOW_BOOST),
    ("Un exosquelette redonne la marche à un paralysé", sources.WOW_BOOST),
    ("Des vidéos générées par l'IA trompent des millions d'internautes", 1.0),   # « généré par l'IA » seul : pas de coup de pouce
    ("Cette chanson créée par l'IA est numéro 1 des ventes", sources.WOW_BOOST),
    ("L'IA a remplacé 300 employés dans cette banque", sources.WOW_BOOST),
    ("Ce robot humanoïde fait la vaisselle", sources.WOW_BOOST),
])
def test_french_scoring_words(title, factor):
    assert sources.audience_factor(_item(title), french=True) == pytest.approx(factor)


@pytest.mark.parametrize("title,summary,factor", [
    # ce que répondait la version d'avant le travail en français
    ("Humanoid robots are learning to fold laundry, and a start-up in Shenzhen says it can ship them", "", 1.6),
    ("Pentagon picks an AI start-up for its new contract", "", 1.0),
    ("New chip is twice as fast", "A start-up in Austin built it.", 1.0),
])
def test_start_up_does_not_change_english_scores(title, summary, factor):
    assert sources.audience_factor(_item(title, summary)) == pytest.approx(factor)


# Résumés et articles des sites français : la signature WordPress et les encarts « À lire aussi ».
@pytest.mark.parametrize("raw,expected", [
    ("<p>Un robot plie le linge tout seul.</p><p>L’article Un robot plie le linge est apparu en premier sur "
     "Journal du Geek.</p>", "Un robot plie le linge tout seul."),
    ("Un robot plie le linge tout seul. L'article Un robot plie le linge est apparu en premier sur Numerama.",
     "Un robot plie le linge tout seul."),
    ("Un robot plie le linge tout seul. Lire la suite", "Un robot plie le linge tout seul."),
    ("Un robot plie le linge tout seul. […] Lire la suite de l'article", "Un robot plie le linge tout seul."),
    ("Un robot plie le linge tout seul… Lire l'article", "Un robot plie le linge tout seul"),   # comme en anglais
    # une phrase ordinaire reste
    ("Il faut lire la suite des instructions pour monter le robot.",
     "Il faut lire la suite des instructions pour monter le robot."),
])
def test_french_feed_signature_is_removed_from_summaries(raw, expected):
    assert sources.clean_summary(raw) == expected


_FR_P1 = ("Des ingénieurs ont appris à une main robotique à marcher sur le bout de ses doigts, à se relever "
          "après une chute et à taper sur un clavier tout en gardant l'équilibre sur ses autres doigts.")
_FR_P2 = ("L'équipe a entraîné la main dans un simulateur pendant l'équivalent de dix ans de pratique, puis "
          "a installé le logiciel sur la vraie main en un seul après-midi de travail.")
_FR_P3 = ("La main pèse à peu près autant qu'un paquet de sucre et fonctionne avec une petite batterie qui "
          "tient une heure, assez pour aller chercher un objet et revenir seule.")
_FR_OTHER = ("Des robots humanoïdes apprennent à plier le linge en un temps record, et une entreprise de "
             "Shenzhen dit que ses machines seront dans les maisons l'an prochain. ") * 3


@pytest.mark.parametrize("heading", ["À lire aussi", "A lire aussi", "Sur le même sujet", "Lire aussi",
                                     "Les dernières actualités", "Articles similaires"])
def test_french_end_headings_stop_the_article(heading):
    page = (f"<!doctype html><html><head><title>T</title></head><body><article><h1>Une main qui marche</h1>"
            f"<p>{_FR_P1}</p><p>{_FR_P2}</p><p>{_FR_P3}</p><h2>{heading}</h2><p>{_FR_OTHER}</p></article>"
            f"</body></html>")
    text = sources.article_text(page)
    assert "dix ans de pratique" in text and "paquet de sucre" in text
    assert "plier le linge" not in text
