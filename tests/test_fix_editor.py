"""Corrections vues sur le compte en français entre le 08 et le 13/12/2026 :
1. la même histoire racontée deux fois en quelques jours (la rédaction en chef ne voyait que
   les 10 derniers posts) ;
2. des posts français refusés « trop proches d'une source » pour des petits mots communs ;
3. « ce qui décolle en ce moment » : nos posts des 72 dernières heures qui marchent nettement.
Les 33 posts publiés sur la période (texte exact) servent de données. Aucun appel réseau."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from bot import utils
from bot import writer as wmod
from tests.test_writer import make_writer, news, pick

PARIS = ZoneInfo("Europe/Paris")

POSTS_0812_1312 = [
    {'created_at': '2026-12-08T12:03:07+01:00', 'kind': 'reactive', 'topic': 'science', 'views': 75, 'text': "Paralysé des bras et des jambes, Billy a joué au jeu vidéo GTA 6. Par la pensée.\n\nUn implant au cerveau, de Neuralink (société d'Elon Musk), remplace sa manette.\n\nL'implant reste à l'essai, sans feu vert officiel.\n\nLe jour de la sortie, comme tout le monde."},
    {'created_at': '2026-12-08T14:10:18+01:00', 'kind': 'reactive', 'topic': 'privacy-safety', 'views': 38, 'text': "WhatsApp peut maintenant vous prévenir quand un message ressemble à une arnaque.\n\nLa fonction s'appelle «\xa0Scam Alert\xa0». L'IA qui fait le tri tourne sur votre téléphone lui-même.\n\nÀ montrer à vos parents."},
    {'created_at': '2026-12-08T14:33:08+01:00', 'kind': 'explainer', 'topic': 'cars', 'views': 33, 'text': "Un volant qui rentre dans le tableau de bord quand la voiture conduit seule. Tensor, jeune entreprise californienne, vient d'en sortir d'usine. Livraisons prévues début 2027."},
    {'created_at': '2026-12-08T15:42:48+01:00', 'kind': 'reactive', 'topic': 'robots', 'views': 30, 'text': "Un robot à quatre pattes qui porte votre colis de la camionnette jusqu'à votre porte.\n\nAmazon le teste chez de vrais clients, au Texas. Il monte les marches, sur des roues.\n\nEncore surveillé par des employés d'Amazon.\n\nVous lui ouvririez\xa0?"},
    {'created_at': '2026-12-08T19:03:55+01:00', 'kind': 'news', 'topic': 'robots', 'views': 43, 'text': "On dirait de la science-fiction\xa0: un robot de 2,05 mètres.\n\nD'après ses créateurs chinois, c'est le plus grand humanoïde grandeur nature à deux jambes au monde.\n\nCharge annoncée\xa0: plus de 50 kg.\n\nDans sa vidéo, il pose… un carton.\n\nPatience, colosse."},
    {'created_at': '2026-12-08T23:02:39+01:00', 'kind': 'news', 'topic': 'games', 'views': 68, 'text': "Vous pouvez jouer à GTA 6 sur certaines télés Samsung. Sans console.\n\nModèles sortis depuis 2021, France comprise.\n\nIl faut le jeu, une manette et une bonne connexion.\n\nSans abonnement\xa0: des pubs, puis 30 minutes de jeu.\n\nSamsung parle d'une première."},
    {'created_at': '2026-12-09T12:02:33+01:00', 'kind': 'reactive', 'topic': 'ai-apps', 'views': 25, 'text': "Dans l'appli Gemini, griffonnez sur un objet d'une image\xa0: l'IA de Google le retouche sans casser le reste.\n\nC'est en cours de déploiement.\n\nChaque image créée ou retouchée garde une marque invisible, que Gemini sait repérer.\n\nRetouche facile, mais signée."},
    {'created_at': '2026-12-09T14:30:59+01:00', 'kind': 'thread', 'topic': 'robots', 'views': 33, 'text': "Pour Thanksgiving, Billy s'est nourri lui-même. Une première en neuf ans.\n\nParalysé des bras et des jambes, il guide un bras robot par la pensée, via un implant Neuralink dans le cerveau.\n\nC'est encore une étude. Son récit ci-dessous."},
    {'created_at': '2026-12-09T15:58:04+01:00', 'kind': 'reactive', 'topic': 'privacy-safety', 'views': 20, 'text': "Vous pouvez demander à YouTube de traquer les fausses vidéos IA de votre visage.\n\n→ Appli YouTube, Paramètres, Compte\n→ Photo de votre pièce d'identité\n→ Courte vidéo de votre visage\n\nRetrait pas garanti.\n\nVotre visage, pour protéger votre visage."},
    {'created_at': '2026-12-09T17:46:24+01:00', 'kind': 'reactive', 'topic': 'ai-apps', 'views': 30, 'text': "Sur votre téléphone, l'appli d'IA de Google traduit maintenant le texte écrit sur une photo.\n\nL'appli s'appelle Gemini. Gratuit dès 18 ans, sur Android, iPhone et le Web.\n\nLes panneaux à l'étranger, enfin lisibles."},
    {'created_at': '2026-12-09T19:03:10+01:00', 'kind': 'news', 'topic': 'ai-feats', 'views': 20, 'text': "Claude, une IA, a écrit son propre logiciel pour fouiller le ciel.\n\n→ Il empile des images pour faire ressortir les objets pâles\n→ En 5 heures\xa0: une possible planète naine\n→ Un autre télescope la retrouve à l'endroit prédit\n\nSans jamais lever les yeux."},
    {'created_at': '2026-12-09T23:03:01+01:00', 'kind': 'news', 'topic': 'cars', 'views': 24, 'text': "Ce SUV lance un drone depuis son toit. Sans s'arrêter, sans descendre.\n\nIl décolle en roulant, filme tout seul, puis revient sur le toit en un clic.\n\nChez BYD, en Chine. Option dès environ 16 000 yuans.\n\nLe selfie prend de la hauteur."},
    {'created_at': '2026-12-10T12:02:21+01:00', 'kind': 'reactive', 'topic': 'science', 'views': 29, 'text': "Une demande à ChatGPT consomme en moyenne l'électricité d'un peu plus de 2 minutes de télé.\n\nUn demi-litre d'eau toutes les 40 à 75 demandes environ, calcule un chercheur.\n\nChiffres d'OpenAI, non vérifiés.\n\nBeaucoup, ou presque rien\xa0?"},
    {'created_at': '2026-12-10T14:33:12+01:00', 'kind': 'thread', 'topic': 'ai-feats', 'views': 42, 'text': "Un homme demandait à ChatGPT de l'aider pour un souci technique.\n\nL'IA a remarqué que ses mots sortaient mélangés.\n\nIl était en train de faire un AVC. ChatGPT l'a poussé à se faire soigner.\n\nCe qui a donné l'alerte, ci-dessous."},
    {'created_at': '2026-12-10T15:57:37+01:00', 'kind': 'reactive', 'topic': 'gadgets', 'views': 21, 'text': "Des lunettes avec caméra et IA, signées Google\xa0: dès 395 dollars. En vente depuis aujourd'hui.\n\nSolaires ou à votre vue, faites avec Samsung.\n\nMeta, qui en vend déjà, a un vrai rival.\n\nVous porteriez une caméra sur le nez\xa0?"},
    {'created_at': '2026-12-10T19:02:02+01:00', 'kind': 'news', 'topic': 'cars', 'views': 31, 'text': "À 2 h du matin, près de 30 taxis sans chauffeur se sont alignés devant chez une femme, près de Miami.\n\nSon adresse servait de point de rendez-vous aux clients Waymo d'une soirée musicale voisine.\n\nPas de chauffeur à qui se plaindre."},
    {'created_at': '2026-12-10T23:02:03+01:00', 'kind': 'news', 'topic': 'ai-apps', 'views': 42, 'text': "Une IA qui lit vos mails et votre agenda, puis se met au travail. Sans attendre, sans qu'on lui demande.\n\nC'est Claude Duet, pour certains abonnés, dans plus de 150 pays.\n\nVous pouvez reprendre la main à tout moment.\n\nVous la laisseriez faire\xa0?"},
    {'created_at': '2026-12-11T14:32:22+01:00', 'kind': 'tip', 'topic': 'robots', 'views': 20, 'text': 'On dirait de la science-fiction\xa0: un chien-robot à roulettes qui livre vos colis.\n\nAmazon le teste devant de vraies maisons, au Texas.\n\nPour remonter dans la camionnette, il grimpe marche par marche.\n\nUn vieux chien qui monte dans un SUV.'},
    {'created_at': '2026-12-11T16:13:30+01:00', 'kind': 'reactive', 'topic': 'ai-apps', 'views': 35, 'text': "En trois jours, une IA qui fait vos corvées est devenue n°1 sur iPhone dans les 27 pays de l'UE.\n\nMuse, de Meta, trie vos mails, réclame vos remboursements, même appli fermée.\n\nAvant de payer, elle attend votre feu vert.\n\nReste à lui ouvrir votre vie."},
    {'created_at': '2026-12-11T17:15:38+01:00', 'kind': 'reactive', 'topic': 'privacy-safety', 'views': 14, 'text': "Au café, vos confidences peuvent finir dans la montre de la table d'à côté.\n\nEn test, la nouvelle Apple Watch a capté des conversations d'inconnus. Avec leurs infos personnelles.\n\nLes murs ont des oreilles. Les poignets aussi."},
    {'created_at': '2026-12-11T19:01:05+01:00', 'kind': 'news', 'topic': 'robots', 'views': 20, 'text': "Il y a 5 mois, ce robot italien savait juste marcher. Aujourd'hui, il court dans un parc.\n\nIl scanne d'abord la pièce, puis trace sa route\xa0: 28 pas jusqu'à la porte.\n\nVidéo du fabricant, prix non dévoilé.\n\nCourir, oui. Travailler, on attend."},
    {'created_at': '2026-12-11T20:12:44+01:00', 'kind': 'reactive', 'topic': 'ai-apps', 'views': 27, 'text': "ChatGPT sait maintenant regarder une vidéo et l'écouter à la fois.\n\nEn démo, il reconstitue un échange de tennis\xa0: les joueurs, la balle, le bruit des raquettes.\n\nOpenAI l'admet\xa0: en test, il va parfois plus loin que demandé.\n\nLe stagiaire trop zélé."},
    {'created_at': '2026-12-11T23:00:12+01:00', 'kind': 'news', 'topic': 'cars', 'views': 29, 'text': "Au bord d'une route, un homme sort d'un taxi Tesla qui roule seul et pose une poupée sur une caisse.\n\nLe but, d'après un fan\xa0: voir s'il repère un enfant et s'arrête. Tesla se tait.\n\nIl prend des clients payants depuis septembre.\n\nLa poupée arrive tard."},
    {'created_at': '2026-12-12T12:03:10+01:00', 'kind': 'reactive', 'topic': 'privacy-safety', 'views': 33, 'text': "WhatsApp vous prévient quand le message d'un inconnu ressemble à une arnaque.\n\nL'appli met la discussion en pause et vous dit d'où le message est parti. Tout reste dans votre téléphone.\n\nEncore en test, en anglais d'abord.\n\nÀ montrer à vos parents."},
    {'created_at': '2026-12-12T14:33:38+01:00', 'kind': 'tip', 'topic': 'robots', 'views': 28, 'text': "Un fabricant d'aspirateurs robots prépare un robot à bras pour ranger les jouets qui traînent chez vous.\n\nLa taille d'un petit enfant, deux grands yeux.\n\nJuste une vidéo pour l'instant. Présentation au printemps 2027.\n\nLes parents comptent les jours."},
    {'created_at': '2026-12-12T19:00:58+01:00', 'kind': 'news', 'topic': 'science', 'views': 23, 'text': "En France, un «\xa0soleil artificiel\xa0» est resté allumé près de 39 minutes. Record du monde.\n\nL'an dernier\xa0: 22 minutes.\n\nUne machine d'essai pour produire de l'énergie comme le Soleil\xa0: la fusion nucléaire. Pas encore une centrale.\n\nCocorico."},
    {'created_at': '2026-12-12T23:02:55+01:00', 'kind': 'news', 'topic': 'privacy-safety', 'views': 25, 'text': 'Une IA chargée de pirater un système a passé 104 minutes sur 120 à jouer à un jeu vidéo.\n\nLe piège, posé par des chercheurs\xa0: des jeux façon Tetris ou Frogger.\n\nEn test, ça a fait chuter les missions réussies de 21 %.\n\nMême les pirates procrastinent.'},
    {'created_at': '2026-12-13T12:17:34+01:00', 'kind': 'reactive', 'topic': 'cars', 'views': 33, 'text': "Pendant six ans, le record des voitures de série appartenait à une Bugatti\xa0: 490 km/h.\n\nUne électrique chinoise de BYD l'a battu\xa0: 503 km/h, sur autoroute fermée à Abou Dhabi.\n\nSur un seul passage, dans un sens.\n\nLa Bugatti prend un coup de vieux."},
    {'created_at': '2026-12-13T13:19:36+01:00', 'kind': 'reactive', 'topic': 'daily-life', 'views': 25, 'text': "28 millions d'assurés peuvent maintenant mettre leur carte Vitale dans leur téléphone.\n\n→ l'appli Carte Vitale\n→ un code par mail\n→ votre pièce d'identité et votre visage\n\nMais en Île-de-France, 1 médecin sur 8 est équipé.\n\nVous l'installez\xa0?"},
    {'created_at': '2026-12-13T14:30:42+01:00', 'kind': 'tip', 'topic': 'cars', 'views': 15, 'text': "Une voiture dont le volant se replie dans le tableau de bord quand elle conduit seule.\n\nTensor, une entreprise californienne, la fabrique déjà. Elle vise les Émirats début de l'an prochain, puis l'Europe.\n\nVous lâcheriez le volant\xa0?"},
    {'created_at': '2026-12-13T16:44:00+01:00', 'kind': 'reactive', 'topic': 'ai-apps', 'views': 16, 'text': "Un testeur a demandé à l'IA de Meta une tarte tatin pour six. Elle a rempli son panier Carrefour seule.\n\n18,65 euros, prêt au drive. Pour payer, elle attend son accord.\n\nUn raté\xa0: pour 120 g de sucre, elle commande un kilo.\n\nDu sucre pour tout l'hiver."},
    {'created_at': '2026-12-13T19:00:52+01:00', 'kind': 'news', 'topic': None, 'views': 6, 'text': 'Un jour, un patch sur votre main pilotera peut-être votre robot. Il est fait de carapaces de vers de farine.\n\nEn test, la personne qui le porte a commandé en direct un robot à quatre pattes.\n\nEncore au labo.\n\nBeurk. Mais ça marche.'},
    {'created_at': '2026-12-13T23:00:26+01:00', 'kind': 'news', 'topic': None, 'views': None, 'text': "Un couple a confié son mariage à Gemini, l'IA de Google. Même la cérémonie.\n\nLes officiants\xa0: des peluches, avec des voix créées par IA.\n\nLeur ami, qui pensait marier le couple\xa0: «\xa0Ça aurait dû être moi.\xa0»\n\nLe gâteau à deux yeux, lui, a été refusé."},
]

WHATSAPP_0812 = "WhatsApp peut maintenant vous prévenir quand un message ressemble à une arnaque."
ROBOT_DOG_0812 = "Un robot à quatre pattes qui porte votre colis de la camionnette jusqu'à votre porte."
TENSOR_0812 = ("Un volant qui rentre dans le tableau de bord quand la voiture conduit seule. Tensor, jeune "
               "entreprise californienne, vient d'en sortir d'usine.")
OLD_POST = "Vieux post du 1er décembre sur un robot qui fait la vaisselle."
OLD_POST_2 = "Autre vieux post, du 5 décembre au matin, sur des lunettes qui traduisent."


def at(day: int, h: int, m: int = 0) -> datetime:
    dt = datetime(2026, 12, day, h, m, tzinfo=PARIS)
    utils.set_clock(dt)
    return dt


def load_posts(state, until: datetime, remember: bool = True) -> None:
    """Les vrais posts publiés avant `until`, comme le publieur les note (published + textes
    retenus), plus deux posts de plus de 7 jours."""
    rows = [{"created_at": "2026-12-01T19:00:00+01:00", "kind": "news", "text": OLD_POST},
            {"created_at": "2026-12-05T10:00:00+01:00", "kind": "news", "text": OLD_POST_2}]
    rows += [p for p in POSTS_0812_1312 if datetime.fromisoformat(p["created_at"]) < until]
    for i, p in enumerate(rows):
        state.data["published"].append({"tweet_id": str(9000 + i), "kind": p["kind"], "text": p["text"][:500],
                                        "item_id": None, "slot_key": None, "created_at": p["created_at"],
                                        "metrics": None})
        if remember:
            state.data["recent_texts"].setdefault(p["kind"], []).append(p["text"])
    state.flush()


def fr_settings(settings):
    settings.post_language = "fr"
    return settings


def editor_message(settings, state, brief: str = "news") -> str:
    pool = [news(1, "Un titre d'actu", "Un résumé.")]
    w, llm = make_writer(fr_settings(settings), state, {"pick-": pick()})
    n = 1 if brief == "reactive" else 3
    w._pick(brief, pool, n)
    return llm.calls[-1]["user"]


# ---------------------------------------------------------------------------
# TÂCHE 1 — la même histoire deux fois dans la semaine
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("when", [(12, 11, 55), (13, 14, 0)])
def test_editor_sees_the_whole_week(settings, state, when):
    now = at(*when)
    load_posts(state, now)
    user = editor_message(settings, state)
    for t in (WHATSAPP_0812, ROBOT_DOG_0812, TENSOR_0812[:100]):
        assert t in user, t
    assert OLD_POST not in user and OLD_POST_2 not in user          # plus de 7 jours
    assert "never pick the same story again" in user
    assert "already told this week" in user and '"suite :"' in user
    # Du plus ancien au plus récent : le dernier post publié vient en dernier.
    last = [p for p in POSTS_0812_1312 if datetime.fromisoformat(p["created_at"]) < now][-1]
    first_line = last["text"].splitlines()[0]
    assert user.index(WHATSAPP_0812) < user.index(first_line)
    # Une ligne par post, jamais deux fois le même.
    assert user.count(WHATSAPP_0812) == 1


def test_week_list_without_remembered_texts(settings, state):
    now = at(13, 14, 0)
    load_posts(state, now, remember=False)
    user = editor_message(settings, state)
    assert TENSOR_0812[:100] in user and OLD_POST not in user


@pytest.mark.parametrize("brief", ["news", "tip", "reactive", "explainer", "thread-timely"])   # en français : test_redaction_fr
def test_every_pick_sees_the_week(settings, state, brief):
    load_posts(state, at(12, 11, 55))
    user = editor_message(settings, state, brief)
    assert WHATSAPP_0812 in user and ROBOT_DOG_0812 in user


def test_scheduled_post_is_listed(settings, state):
    load_posts(state, at(12, 11, 55))
    state.new_item("news", ["Un post programmé sur un robot jardinier.\n\nIl taille la haie."], status="approved")
    user = editor_message(settings, state)
    assert "Un post programmé sur un robot jardinier." in user


def test_week_block_is_bounded(settings, state):
    at(13, 14, 0)
    for i in range(300):
        state.data["published"].append({"tweet_id": str(i), "kind": "news", "item_id": None, "slot_key": None,
                                        "text": f"Post numéro {i:03d} " + "x" * 300 + "\nsuite",
                                        "created_at": f"2026-12-{8 + i // 60:02d}T{8 + (i % 60) // 5:02d}:00:00+01:00",
                                        "metrics": None})
    state.data["published"] = state.data["published"][-200:]
    state.flush()
    user = editor_message(settings, state)
    week = user.split("already told this week")[1].split("\n\n")[0]
    assert week.count("\n- ") <= wmod.WEEK_LINES_MAX
    assert len(week) <= wmod.WEEK_CHARS_MAX + 200
    assert "Post numéro 299" in user                                 # le plus récent est toujours là


def test_english_editor_keeps_recent_block(settings, state):
    """Compte anglais : le bloc des derniers posts est toujours là, la semaine en plus."""
    at(13, 14, 0)
    state.data["published"].append({"tweet_id": "1", "kind": "news", "item_id": None, "slot_key": None,
                                    "text": "Robots now fold laundry.", "created_at": "2026-12-12T10:00:00+01:00",
                                    "metrics": None})
    state.flush()
    w, llm = make_writer(settings, state, {"pick-": pick()})
    w._pick("news", [news(1, "A headline", "A summary.")], 3)
    user = llm.calls[-1]["user"]
    assert "- Robots now fold laundry." in user and "never pick the same story again" in user


# ---------------------------------------------------------------------------
# TÂCHE 2 — « trop proche d'une source » pour des petits mots communs
# ---------------------------------------------------------------------------
from bot import filters  # noqa: E402

TENSOR_SOURCE = (
    "Tensor lance la production de sa Robocar, une voiture autonome vendue aux particuliers. "
    "La jeune entreprise de Californie a commencé à fabriquer en série cette voiture dont le volant et les "
    "pédales se replient dans le tableau de bord quand elle roule seule. Le conducteur peut reprendre la main "
    "à tout moment : il suffit de demander, et le volant ressort en quelques secondes. Les premières livraisons "
    "sont prévues au début de l'année 2027 aux États-Unis, pour un prix qui n'a pas été dévoilé. "
    "Pour l'entreprise, c'est la première voiture pensée dès le départ pour se passer de conducteur.")
# Un vrai post récrit : il ne reprend que les noms clés (volant, tableau de bord, Tensor, 2027).
TENSOR_REWRITE = ("Une voiture sans volant ? Presque : chez Tensor, il se range dans le tableau de bord et la "
                  "voiture roule seule. Il revient sur demande. Livraisons en 2027.")
# Une copie à peine retouchée de la source.
TENSOR_COPY = ("Tensor lance la production de sa Robocar : le volant et les pédales se replient dans le tableau "
               "de bord quand elle roule seule. Livraisons prévues au début de l'année 2027.")


def test_french_rewrite_was_refused_for_function_words():
    """Le défaut vu le 12/12 : en comptant tous les mots, la réécriture est « trop proche »."""
    assert filters.is_too_similar(TENSOR_REWRITE, [TENSOR_SOURCE])


def test_french_rewrite_passes_and_copy_is_still_refused():
    assert not filters.is_too_similar(TENSOR_REWRITE, [TENSOR_SOURCE], french_text=True)
    assert filters.is_too_similar(TENSOR_COPY, [TENSOR_SOURCE], french_text=True)
    assert filters.publish_problem(TENSOR_REWRITE, sources=[TENSOR_SOURCE], plain=True, french_text=True,
                                   max_len=260) is None
    assert filters.publish_problem(TENSOR_COPY, sources=[TENSOR_SOURCE], plain=True, french_text=True,
                                   max_len=260) == "trop proche d'une source"


def test_english_similarity_unchanged():
    src = "OpenAI says voice conversations no longer require a paid plan for all ChatGPT users."
    copy = "Voice conversations no longer require a paid plan for ChatGPT users, OpenAI says."
    assert filters.is_too_similar(copy, [src]) is True
    assert filters.publish_problem(copy, sources=[src]) == "trop proche d'une source"
    assert filters.is_too_similar("the quick brown fox jumps", ["the quick brown fox jumps high"])
    assert not filters.is_too_similar("Robots fold laundry now", ["the cat sleeps"])
    # Les petits mots ne sont retirés qu'en français : « le, la, de » restent des mots en anglais.
    assert filters.is_too_similar("le la de un mot", ["le la de un autre"]) is True
    assert filters.is_too_similar("le la de un mot", ["le la de un autre"], french_text=True) is False


@pytest.mark.parametrize("kw", [dict(max_len=wmod.POST_MAX, plain=True),                       # post
                                dict(max_len=wmod.POST_MAX, plain=True, thread=True, position=2),  # thread
                                dict(max_len=wmod.EXPLAINER_POST_MAX, plain=True)])           # post de la vidéo
def test_writer_checks_french_posts_against_sources_in_french(settings, state, kw):
    w, _ = make_writer(fr_settings(settings), state)
    _, problem = w._vet(TENSOR_REWRITE, sources=[TENSOR_SOURCE], recent=[], **kw)
    assert problem is None
    _, problem = w._vet(TENSOR_COPY, sources=[TENSOR_SOURCE], recent=[], **kw)
    assert problem == "trop proche d'une source"


# ---------------------------------------------------------------------------
# TÂCHE 3 — ce qui décolle en ce moment
# ---------------------------------------------------------------------------
from bot import analytics as amod  # noqa: E402
from bot.analytics import Analytics  # noqa: E402
from tests.test_scheduler import ContextWriter, StubTrends, WorksAnalytics, _Draw, make_bot, parts  # noqa: E402,F401


def metrics(views, likes=0):
    return {"impressions": views, "likes": likes, "replies": 0, "reposts": 0, "quotes": 0, "bookmarks": 0,
            "fetched_at": "2026-12-13T00:00:00+01:00"}


def load_measured(state, until: datetime) -> None:
    """Les vrais posts publiés avant `until`, avec leurs vraies vues et leur sujet."""
    for i, p in enumerate(POSTS_0812_1312):
        if datetime.fromisoformat(p["created_at"]) >= until:
            continue
        state.data["published"].append({"tweet_id": str(7000 + i), "kind": p["kind"], "text": p["text"],
                                        "item_id": None, "slot_key": None, "created_at": p["created_at"],
                                        "topic": p["topic"],
                                        "metrics": metrics(p["views"]) if p["views"] is not None else None})
    state.flush()


@pytest.fixture
def an(settings, state, fake_x, budget):
    settings.post_language = "fr"
    settings.stats_since = "2026-12-08T11:00:00+01:00"
    return Analytics(settings, state, fake_x, budget)


@pytest.fixture
def fake_x():
    from tests.fakes import FakeX
    return FakeX()


def test_momentum_on_the_real_posts_of_11_12(an, state):
    """Le 11/12 à midi, les deux posts du 08/12 qui ont fait 75 et 68 vues (Billy et GTA 6 par la
    pensée, GTA 6 sur les télés Samsung) font près de deux fois notre post moyen."""
    now = at(11, 12, 0)
    load_measured(state, now)
    notes = an.momentum_notes()
    assert notes.startswith("TAKING OFF RIGHT NOW")
    assert "Paralysé des bras et des jambes, Billy a joué au jeu vidéo GTA 6" in notes
    assert "Vous pouvez jouer à GTA 6 sur certaines télés Samsung" in notes
    assert "science, health & space" in notes and "video games & play" in notes
    assert "75 views" in notes and "x, " in notes
    assert "WhatsApp" not in notes                                     # 38 vues : un post ordinaire
    assert "prefer stories of the same kind" in notes and "real new fact" in notes
    # Le plus fort d'abord.
    assert notes.index("Billy") < notes.index("Samsung")


def test_momentum_is_empty_when_nothing_takes_off(an, state):
    """Le 13/12 au soir : aucun post des 72 dernières heures ne fait 1,8 fois la moyenne."""
    load_measured(state, at(13, 23, 30))
    assert an.momentum_notes() == ""


def test_momentum_needs_five_measured_posts(an, state):
    at(9, 20, 0)
    load_measured(state, datetime(2026, 12, 8, 16, 0, tzinfo=PARIS))   # 4 posts, et aucun de 24 h
    assert an.momentum_notes() == ""


def _base_week(state, n=8, views=30):
    for i in range(n):
        state.data["published"].append({"tweet_id": f"b{i}", "kind": "news", "text": f"Post ordinaire {i}",
                                        "item_id": None, "slot_key": None, "topic": "ai-apps",
                                        "created_at": f"2026-12-{8 + i % 3:02d}T1{i}:00:00+01:00",
                                        "metrics": metrics(views)})


def _hot(state, tid, text, topic, views, likes=0, when="2026-12-12T19:00:00+01:00"):
    state.data["published"].append({"tweet_id": tid, "kind": "news", "text": text, "item_id": None,
                                    "slot_key": None, "topic": topic, "created_at": when,
                                    "metrics": metrics(views, likes)})


def test_momentum_rules(an, state):
    at(13, 12, 0)
    _base_week(state)
    _hot(state, "h1", "Un robot court un marathon.\n\nDétails.", "robots", 120)          # 4x : oui
    _hot(state, "h2", "Un outil pour développeurs.", "insider", 200)                       # initiés : jamais
    _hot(state, "h3", "Un petit post aimé.", "games", 20, likes=3)                         # < 50 vues : non
    _hot(state, "h4", "Un post moyen.", "games", 50)                                       # 1,7x : non
    _hot(state, "h5", "Un vieux succès.", "games", 300, when="2026-12-09T11:00:00+01:00")  # > 72 h : non
    _hot(state, "h6", "Un post tout neuf qui démarre fort.", None, 90,
         when="2026-12-13T10:00:00+01:00")                                                 # < 24 h : oui
    notes = an.momentum_notes()
    assert "Un robot court un marathon." in notes and "Détails" not in notes
    assert "Un post tout neuf qui démarre fort." in notes and "topic not sorted yet" in notes
    for t in ("développeurs", "petit post aimé", "Un post moyen", "vieux succès"):
        assert t not in notes, t
    assert notes.index("marathon") < notes.index("tout neuf")


def test_momentum_lists_three_posts_at_most(an, state):
    at(13, 12, 0)
    _base_week(state)
    for i in range(5):
        _hot(state, f"h{i}", f"Succès numéro {i}", "robots", 100 + 10 * i)
    notes = an.momentum_notes()
    assert notes.count("\n- ") == amod.MOMENTUM_MAX
    assert "Succès numéro 4" in notes and "Succès numéro 0" not in notes


def test_momentum_only_counts_the_current_line(an, state, settings):
    """Un succès de l'ancienne ligne (avant STATS_SINCE) n'est jamais montré."""
    at(13, 12, 0)
    settings.stats_since = "2026-12-12T00:00:00+01:00"
    _base_week(state)
    for i in range(6):
        _hot(state, f"n{i}", f"Post de la ligne {i}", "ai-apps", 30, when=f"2026-12-12T0{i}:00:00+01:00")
    _hot(state, "old", "Succès de l'ancienne ligne", "robots", 400, when="2026-12-11T20:00:00+01:00")
    assert "ancienne ligne" not in an.momentum_notes()


class MomentumAnalytics(WorksAnalytics):
    def momentum_notes(self):
        return "TAKING OFF RIGHT NOW: robots"


@pytest.mark.parametrize("draw, test_ok, shown", [(0.9, True, True),     # post prévu qui suit ce qui marche
                                                  (0.1, True, False),    # post d'essai : autre chose
                                                  (0.0, False, True)])   # à chaud, thread, vidéo : toujours
def test_context_gives_momentum_except_to_test_posts(settings, state, budget, parts, draw, test_ok, shown):
    bot = make_bot(settings, state, budget, dict(parts, writer=ContextWriter(), analytics=MomentumAnalytics()))
    bot.trends = StubTrends()
    bot.style_rng = _Draw(draw)
    bot._context("news", test_ok=test_ok)
    ctx = bot.writer.contexts[-1]
    assert ("TAKING OFF RIGHT NOW: robots" in ctx) is shown
    if shown:
        # Ordre des priorités (relecture du 14/12/2026) : ce qui décolle, puis ce qui marche, puis les tendances.
        assert ctx.index("TAKING OFF") < ctx.index("WHAT WORKS") < ctx.index("TRENDING TODAY")


def test_context_survives_a_failing_momentum(settings, state, budget, parts):
    class Broken(WorksAnalytics):
        def momentum_notes(self):
            raise RuntimeError("panne")

    bot = make_bot(settings, state, budget, dict(parts, writer=ContextWriter(), analytics=Broken()))
    bot.trends = StubTrends()
    bot.style_rng = _Draw(0.9)
    bot._context("news")
    assert "WHAT WORKS" in bot.writer.contexts[-1]


def test_momentum_never_raises(an, state, monkeypatch):
    at(13, 12, 0)
    state.data["published"] = [{"kind": "news", "created_at": "pas une date", "metrics": {"impressions": "x"}}]
    assert an.momentum_notes() == ""

    def boom():
        raise RuntimeError("panne")
    monkeypatch.setattr(an, "_momentum_notes", boom)          # le chemin de l'exception lui-même
    assert an.momentum_notes() == ""



# ---------------------------------------------------------------------------
# Après la relecture : noms en 2e ligne, semaine en revue, doublons, source anglaise
# ---------------------------------------------------------------------------
def test_week_line_carries_the_name_from_the_second_line(settings, state):
    """Le style du compte met l'accroche en 1re ligne et le nom en 2e : la ligne de la semaine
    doit montrer le début du post entier, sinon « Amazon » n'apparaît nulle part."""
    at(13, 14, 0)
    state.data["published"].append({"tweet_id": "9", "kind": "reactive", "item_id": None, "slot_key": None,
                                    "text": "Un robot à quatre pattes qui porte votre colis.\n\nAmazon le teste.",
                                    "created_at": "2026-12-08T15:42:00+01:00", "metrics": None})
    for i in range(12):                                   # 12 posts plus récents : il n'est pas montré en entier
        state.data["published"].append({"tweet_id": str(100 + i), "kind": "news", "item_id": None, "slot_key": None,
                                        "text": f"Autre histoire {i}.", "metrics": None,
                                        "created_at": f"2026-12-12T{8 + i:02d}:00:00+01:00"})
    state.flush()
    user = editor_message(settings, state)
    week = user.split("already told this week")[1].split("\n\n")[0]
    assert "Un robot à quatre pattes qui porte votre colis. / Amazon le teste." in week


def test_weekly_recap_gets_the_list_without_the_ban(settings, state):
    load_posts(state, at(12, 15, 0))
    user = editor_message(settings, state, brief="thread-weekly")
    assert "already told this week" in user and WHATSAPP_0812 in user
    assert "is never picked again" not in user
    assert "is never picked again" in editor_message(settings, state, brief="news")


def test_week_list_dedupes_by_text_not_by_substring(settings, state):
    """Un post dont la 1re ligne se retrouve DANS un autre post montré en entier reste listé."""
    load_posts(state, at(12, 23, 30))
    state.data["published"].insert(0, {"tweet_id": "8", "kind": "news", "item_id": None, "slot_key": None,
                                       "text": "Record du monde.\n\nUne IA a résolu en 2 heures un problème de maths.",
                                       "created_at": "2026-12-09T08:00:00+01:00", "metrics": None})
    state.flush()
    user = editor_message(settings, state)
    assert "Une IA a résolu en 2 heures un problème de maths." in user


def test_french_post_against_english_source_keeps_its_own_small_words():
    src = "Sony PlayStation 5 Pro launches November 7 at $799.99 — preorders open today in the US."
    tweet = "Sony PlayStation 5 Pro : 799,99 dollars, le 7 novembre."
    assert not filters.is_too_similar(tweet, [src])
    assert not filters.is_too_similar(tweet, [src], french_text=True)
