"""L'écriture du compte en français, de l'histoire au post (21/12/2026).

Demande du propriétaire : « on ne comprend rien aux posts, on dirait des devinettes, il faut faire les
posts en français directement et pas traduire depuis l'anglais ». Le travail se fait dans cet ordre, avec
des consignes courtes écrites en français (bot/consignes_fr.py) :

1. `choisir` : une histoire qui parle aux gens en France, sur des titres français d'abord ;
2. `fiche` : les articles lus une fois, les faits notés en français de journal. Le rédacteur n'aura que
   ça : il n'écrit jamais d'après une phrase anglaise ;
3. `ecrire` : trois versions de la même nouvelle, dans le ton d'un compte d'actualité français ;
4. `corriger` : un correcteur de journal, qui n'a que les textes, arrête tout ce qui n'est pas du bon
   français, corrige, puis relit ce qu'il a changé (22/12/2026, le propriétaire devant « On ne sait pas
   encore si ça vaut en France » : « c'est même pas français ») ;
5. `lire` : un lecteur qui ne voit QUE les posts dit ce qu'il a compris et ce qui l'a bloqué. En dessous
   de `CLARTE_VOULUE`, on réécrit ; et si ça ne vient pas, on passe à une autre histoire plutôt que de
   publier une devinette ;
6. le relecteur des faits (Writer._factcheck), articles sous les yeux, comme avant ; il sait aussi ce que
   le lecteur a compris, pour arrêter un texte exact qui ferait croire autre chose.

Un fil (`fil`) et une vidéo (`video`) suivent le même chemin, avec une fiche plus longue.

Le compte anglais (bot/writer.py) ne passe jamais par ici.
"""
from __future__ import annotations

import copy
import logging
import re
from dataclasses import dataclass
from datetime import timedelta

from . import consignes_fr as C
from .filters import blocked_topic, off_limits_term
from .llm import BOOL, INT, INT_LIST, STR, STR_LIST, schema
from .models import Draft, NewsItem, Visual
from .utils import iso, now_local, parse_iso

log = logging.getLogger("xbot.redaction_fr")

POST_MAX_FR = 280          # la limite d'un post ; le français est plus long que l'anglais (260 avant)
HISTOIRES_MAX = 3          # histoires essayées pour un même créneau, la meilleure d'abord
ARTICLES_MAX = 3           # articles lus pour une histoire
ESSAIS = 3                 # le premier jet, puis deux réécritures guidées
# Note du lecteur, sur 10. Étalonnée le 21/12/2026 : 6,8 en moyenne pour les 34 posts que le propriétaire
# ne comprenait pas (24 sous 8), 9,2 pour douze posts clairs écrits à la main (un seul sous 8).
# Note du correcteur, sur 10. Étalonnée le 22/12/2026 : 5 en moyenne pour les phrases que le propriétaire a
# refusées ou que je juge bancales, 9,7 pour de vrais posts de comptes d'actualité français.
FRANCAIS_VOULU = 9         # en dessous, le texte ne part pas : on réécrit, sinon une autre histoire
RELECTURES = 3             # passages du correcteur : la relecture, puis celle de ses propres corrections
FRANCAIS_GRAVE = 7         # un texte déjà accepté n'est repris que pour un défaut sérieux vu au passage suivant
CLARTE_VOULUE = 9          # en dessous, on réécrit…
CLARTE_MIN = 8             # … et si rien n'y arrive, la meilleure version à 8 part ; jamais moins
ENVIE_VOULUE = 7           # en dessous, on raconte aussi l'histoire suivante et on garde la plus forte
ENVIE_MIN = 5              # une histoire claire qui n'intéresse personne : jamais publiée
ENVIE_CHAUD = 6            # un post « à chaud » est un post en plus : il doit vraiment intéresser
TITRES_CHAUD = 40          # titres relus à chaque vérification de l'actu chaude (jusqu'à 30 par jour)…
CHAUD_AILLEURS = 10        # … dont ces places pour l'étranger : une grande annonce y paraît souvent d'abord
ECARTEES_JOURS = 3         # une histoire essayée sans succès n'est pas rachetée au créneau suivant
ECARTEES_MAX = 60          # articles gardés dans cette mémoire
DEJA_DIT_JOURS = 7         # un article déjà raconté ne resservira pas de la semaine
SONDAGES_SEMAINE = 4       # un sondage tous les deux jours au plus
RESUME_MAX = 120           # caractères du résumé montrés sous un titre
VIDEO_POST_MAX = 240       # le post qui porte une vidéo
FIL_MIN, FIL_MAX = 4, 7    # posts d'un fil
HISTOIRES_SEMAINE = 6      # la semaine en revue
POLL_DURATION_MIN = 1440   # un sondage reste ouvert un jour
SEMAINE_MIN = 4            # … jamais avec moins de nouvelles que ça

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")
# Les trois versions d'une nouvelle, notées avec chaque post (fmt.hook) : les chiffres diront laquelle plaît.
FACONS = ("ALERTE", "DÉTAIL", "PRATIQUE")
GENRES_FIL = {"timely": "une histoire racontée en entier", "future": "un changement qui arrive",
              "howto": "mode d'emploi", "method": "la méthode de quelqu'un", "weekly": "la semaine en revue"}

_AVIS = schema({"n": INT, "compris": STR, "bloque": STR, "en_plus": STR, "clarte": INT, "envie": INT,
                "pourquoi": STR})
_AVIS_SCHEMA = schema({"avis": {"type": "array", "items": _AVIS}, "classement": INT_LIST})
_CHOIX_SCHEMA = schema({"histoires": {"type": "array", "items": schema(
    {"titres": INT_LIST, "a_table": STR, "pourquoi": STR})}, "raison": STR})
_CORRECTIONS_SCHEMA = schema({"textes": {"type": "array", "items": schema(
    {"n": INT, "defauts": STR_LIST, "note": INT, "corrige": STR})}})
_FICHE_SCHEMA = schema({"nouvelle": STR, "le_plus_fort": STR, "presentations": STR_LIST, "faits": STR_LIST, "questions": STR_LIST,
                        "pour_les_gens": STR, "prudence": STR, "sources": INT_LIST, "a_raconter": BOOL,
                        "pourquoi": STR})


@dataclass
class Histoire:
    articles: list[NewsItem]
    a_table: str = ""          # la phrase que la rédaction en chef dirait à table
    pourquoi: str = ""


@dataclass
class Avis:
    """Ce qu'un lecteur qui n'a que le texte en a compris."""
    clarte: int = 0
    envie: int = 0
    compris: str = ""
    bloque: str = ""
    pourquoi: str = ""


@dataclass
class Correction:
    """Un texte relu par le correcteur : sa note, ce qui n'allait pas, et le texte prêt à publier."""
    texte: str
    note: int = 0
    defauts: tuple[str, ...] = ()


@dataclass
class Essai:
    texte: str
    facon: str = ""
    probleme: str | None = None        # refus des contrôles du code
    avis: Avis | None = None
    sondage: list[str] | None = None   # les réponses à voter, quand le texte finit par une question

    @property
    def force(self) -> float:
        """Pour départager des versions claires : l'envie de lire d'abord, la clarté ensuite."""
        return self.avis.envie + 0.5 * self.avis.clarte if self.avis else 0.0


def _txt(obj: dict, key: str) -> str:
    v = obj.get(key) if isinstance(obj, dict) else None
    return " ".join(str(v or "").split())


def _cle(texte: str) -> str:
    """Une réponse de sondage, sans les différences qui ne comptent pas (majuscules, apostrophes, point final)."""
    return " ".join(str(texte or "").replace("’", "'").replace("\u00a0", " ").split()).strip(" .!").lower()


_REPONSES = {_cle(r): r for r in C.REPONSES_SONDAGE}
_NOMBRES = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix")
# « On vous explique en 4 posts. », « Et quatre autres nouvelles de la semaine » : combien de posts suivent.
_N = r"(\d{1,2}|" + "|".join(_NOMBRES[2:]) + ")"
_ANNONCE_RES = (re.compile(r"\b((?:en|[Ll]es)\s)" + _N + r"(\s(?:petits\s)?posts\b)"),
                re.compile(r"\b()" + _N + r"(\sautres\snouvelles\b)", re.I))


# « Les victimes de faux conseillers » : une arnaque, pas un drame. La liste fermée ne fait pas la différence.
_VICTIME_ARNAQUE_RE = re.compile(r"\bvictimes?\s+(?=(?:de\s+(?:la\s+)?|des\s+|du\s+|d['’](?:une?\s+)?)(?:cette\s+)?(?:faux|fausses?|"
                                 r"arnaques?|arnaqueurs?|escrocs?|escroqueries?|fraudes?|piratages?|pirates?|fuites?|"
                                 r"vols? de données|pannes?)\b)", re.I)


def _sensible(texte: str) -> bool:
    """Politique, religion, guerre, police, drame, justice : pas de vote là-dessus (la liste fermée des sujets, même
    quand ils sont ouverts)."""
    texte = _VICTIME_ARNAQUE_RE.sub("", texte)
    return bool(off_limits_term(texte, strict=True) or blocked_topic(texte, strict=True))


# Une fin de phrase, suivie d'une majuscule ; « M. Dupont », « J. K. Rowling » n'en sont pas.
_FIN_DE_PHRASE_RE = re.compile(r"(?<!\bM)(?<!\bMM)(?<!\bMme)(?<!\bMlle)(?<!\bDr)(?<!\bPr)(?<!\bSt)(?<!\b[A-Z])[.!?…»](?=\s+[«A-ZÀ-Ý0-9])")


def _sans_question(texte: str) -> str:
    """Le post donne la nouvelle ; une question collée à la fin par habitude est retirée. Celle d'un sondage arrive à
    part (`_essayer`)."""
    t = texte.rstrip()
    while t.endswith("?"):
        fins = [m.end() for m in _FIN_DE_PHRASE_RE.finditer(t)]
        if not fins or len(t[:fins[-1]].rstrip()) < 40:
            return texte                                 # rien, ou presque, ne resterait sans elle
        t = t[:fins[-1]].rstrip()
    return t if t != texte.rstrip() else texte


def compte_juste(posts: list[str]) -> list[str]:
    """Le premier post d'un fil annonce combien de posts suivent : le bon nombre, compté par le code."""
    reste = len(posts) - 1
    if not 2 <= reste < len(_NOMBRES):
        return posts

    def corrige(m: re.Match) -> str:
        n = str(reste) if m[2].isdigit() else _NOMBRES[reste]
        return m[1] + (n.capitalize() if m[2][0].isupper() else n) + m[3]
    premier = posts[0]
    for motif in _ANNONCE_RES:
        premier = motif.sub(corrige, premier)
    return [premier, *posts[1:]]


def _lignes(obj: dict, key: str) -> list[str]:
    raw = obj.get(key) if isinstance(obj, dict) else None
    return [" ".join(str(x or "").split()) for x in (raw if isinstance(raw, list) else []) if str(x or "").strip()]


def _note(v) -> int:
    try:
        return max(0, min(10, int(v)))
    except (TypeError, ValueError, OverflowError):
        return 0


def _long(genre: str) -> bool:
    """Un fil ou une vidéo : il faut une histoire plus riche que pour un post."""
    return genre.startswith("thread") or genre == "explainer"


def date_fr() -> str:
    now = now_local()
    return f"{JOURS[now.weekday()]} {now.day} {MOIS[now.month - 1]} {now.year}"


def age_fr(hours: float | None) -> str:
    if hours is None:
        return "date inconnue"
    if hours < 1:
        return "il y a moins d'une heure"
    if hours < 48:
        return f"il y a {hours:.0f} h"
    return f"il y a {hours / 24:.0f} jours"


# Un refus du code ou du relecteur, dit au rédacteur en français.
_RETOURS = (
    (r"^texte vide", "le texte était vide"),
    (r"^ressemble à du JSON", "il y a des caractères de code : écris du texte normal"),
    (r"^contient un lien", "il y a un lien ou un nom de site : écris le nom du produit, jamais « nom.com »"),
    (r"^hors ligne éditoriale \((.*)\)", "un mot ou un sujet interdit ({0}) : enlève-le"),
    (r"^jargon \((.*)\)", "un mot de spécialiste ({0}) : dis-le avec des mots de tous les jours"),
    (r"^trop technique \((.*)\)", "un mot de spécialiste ({0}) : dis-le avec des mots de tous les jours"),
    (r"^trop technique : (.*)", "le relecteur bute sur ceci : {0}. Dis-le plus simplement"),
    (r"^cite un média \((.*)\)", "le nom d'un média ({0}) : donne la nouvelle toi-même, sans le citer"),
    (r"^formule toute faite \((.*)\)", "une formule de publicité ({0}) : dis simplement le fait"),
    (r"^trop de chiffres", "trop de chiffres : garde ceux qui aident à comprendre"),
    (r"^chiffre absent des sources \((.*) : devise différente des sources\)",
     "le montant {0} n'est pas dans cette monnaie dans les articles : garde la leur, sans convertir"),
    (r"^chiffre absent des sources \((.*) : faux ami\)", "« {0} » : un « billion » anglais se dit « un milliard » en français"),
    (r"^chiffre absent des sources \((.*)\)", "le chiffre {0} n'est pas dans les articles : garde seulement les "
                                              "leurs, avec la même valeur"),
    (r"^trop long \((\d+) > (\d+)\)", "trop long : {0} caractères, le maximum est {1}. Enlève un détail, pas un "
                                      "mot de liaison"),
    (r"^trop proche d'une source", "trop proche des mots de l'article : redis-le avec les tiens"),
    (r"^trop proche d'un post récent", "trop proche d'un post déjà publié par le compte"),
    (r"^même début qu'un post récent \((.*)\)", "un post récent commence par les mêmes mots (« {0}… »)"),
    (r"^même fin qu'un post récent \((.*)\)", "un post récent finit par la même phrase (« {0} »)"),
    (r"^contenu sensible : (.*)", "refusé pour prudence : {0}"),
    (r"^vérification factuelle : (.*)", "des faits que les articles ne disent pas : {0}. Enlève-les, ou dis "
                                        "seulement ce que dit la fiche"),
    (r"^pas clair : (.*)", "{0}"),
    (r"^mal écrit : (.*)", "le correcteur l'a refusé : {0}"),
    (r"^ne tient pas à l'écran \((.*)\)", "un texte est trop long pour l'écran ({0}) : raccourcis-le"),
    (r"^(\d+) scène\(s\) : il en faut (.*)", "il y a {0} écran(s), il en faut {1}"),
    (r"^(\d+) posts : il en faut (.*)", "il y a {0} posts, il en faut {1}"),
)


def retour_fr(probleme: str) -> str:
    from .writer import PROBLEM_SEP
    if PROBLEM_SEP in (probleme or ""):
        return " Et aussi : ".join(retour_fr(p) for p in probleme.split(PROBLEM_SEP) if p.strip())
    ou = re.match(r"^((?:post \d+|le premier post|le fil|le post(?: qui porte la vidéo)?|la vidéo|post|titre|le titre|fin|"
                  r"le dernier écran|(?:scène|écran) \d+(?:(?:,| sous) [^:]{2,40})?) : )(.*)$", probleme or "", re.S)
    if ou:
        return ou.group(1) + retour_fr(ou.group(2))
    for motif, texte in _RETOURS:
        m = re.match(motif, probleme or "", re.S)
        if m:
            return texte.format(*m.groups())
    return probleme or "refusé par les contrôles"


class RedactionFR:
    """Écrit pour le compte en français avec les outils communs du `Writer` (appels à Claude, lecture des
    articles, contrôles du code, relecture des faits, mémoire des posts)."""

    def __init__(self, writer) -> None:
        self.w = writer
        self.probleme = ""       # pourquoi rien n'est sorti ("" : Claude n'a pas répondu, on peut réessayer)
        self.envie = 0           # l'envie de lire du dernier texte accepté
        self._raison = ""        # pourquoi les gens liront le dernier texte écrit, selon le rédacteur
        self._question = ""      # la question d'un sondage, proposée par le rédacteur avec ses versions…
        self._sondage: list[str] = []                    # … et les réponses à voter

    # ------------------------------------------------------------------
    # Consignes
    # ------------------------------------------------------------------
    def _interdits(self) -> str:
        return C.INTERDITS_OUVERTS if self.w.open_topics else C.INTERDITS_FERMES

    def _consigne(self, texte: str) -> str:
        return (texte.replace("{INTERDITS}", self._interdits()).replace("{MAX_VIDEO}", str(VIDEO_POST_MAX))
                .replace("{MAX}", str(POST_MAX_FR)))

    # ------------------------------------------------------------------
    # 1. Choisir l'histoire
    # ------------------------------------------------------------------
    @staticmethod
    def _titres(items: list[NewsItem], debut: int) -> str:
        from .writer import _age_hours
        now = now_local()
        out = []
        for i, it in enumerate(items, start=debut):
            line = f"[{i}] {it.source or '?'} · {age_fr(_age_hours(it, now))} — {(it.title or '').strip()}"
            resume = " ".join((it.summary or "").split())
            if resume:
                line += f" — {resume[:RESUME_MAX]}"
            out.append(line)
        return "\n".join(out)

    def _deja_dit(self, genre: str) -> str:
        """Les posts des sept derniers jours, une ligne chacun : jamais deux fois la même histoire (sauf
        pour la semaine en revue, qui les reprend justement)."""
        lignes = self.w.week_lines()
        if not lignes or genre == "thread-weekly":
            return ""
        return ("DÉJÀ RACONTÉ PAR LE COMPTE CETTE SEMAINE (jamais la même histoire, sauf vraie suite ; ne "
                "t'inspire pas de leur style) :\n" + "\n".join(lignes) + "\n\n")

    def en_panne(self) -> bool:
        """Claude ne répond pas en ce moment (réseau, panne, crédit, clé, plafond) : rien à voir avec l'histoire,
        et inutile d'en essayer une autre. Un refus ou une réponse illisible, si : on passe à la suivante."""
        llm = self.w.llm
        pause = getattr(llm, "paused", None)
        return bool((callable(pause) and pause()) or getattr(llm, "account_problem", None)
                    or getattr(llm, "last_call_unserved", False))

    def _ecartees(self, genre: str) -> list[dict]:
        """Les articles des histoires essayées ces derniers jours sans arriver à un texte clair, juste et
        intéressant : [{id, title, genre, at}]. Sans cette mémoire, la même histoire refusée à 12 h 30 était
        relue, réécrite et refusée à 18 h, puis à 21 h (revue du 22/12/2026). Une histoire trop mince pour un
        fil ou une vidéo peut encore faire un bon post."""
        limite = now_local() - timedelta(days=ECARTEES_JOURS)
        out = []
        for d in self.w.state.data.get("histoires_ecartees") or []:
            quand = parse_iso(d.get("at")) if isinstance(d, dict) else None
            if quand is not None and quand > limite and (_long(genre) or not _long(str(d.get("genre") or ""))):
                out.append(d)
        return out

    def _ecarter(self, genre: str, h: Histoire) -> None:
        connus = {d.get("id") for d in self._ecartees("thread")}
        neufs = [{"id": a.id, "title": " ".join((a.title or "").split())[:160], "genre": genre, "at": iso(now_local())}
                 for a in h.articles if a.id not in connus or not _long(genre)]
        gardes = [d for d in self._ecartees("thread") if d.get("id") not in {x["id"] for x in neufs}]
        self.w.state.data["histoires_ecartees"] = (gardes + neufs)[-ECARTEES_MAX:]
        self.w.state.flush()

    def _deja_racontes(self) -> set[str]:
        """Les adresses des articles d'où viennent nos posts de la semaine (publiés, prêts ou programmés)."""
        from .writer import _norm_url
        limite = now_local() - timedelta(days=DEJA_DIT_JOURS)
        refait = getattr(self.w, "regen_item_id", None)          # 🔄 : le post qu'on est en train de refaire
        out: set[str] = set()
        for it in self.w.state.items(kinds=("tip", "news", "reactive", "thread", "explainer"),
                                     statuses=("awaiting", "approved", "publishing", "published")):
            quand = parse_iso(it.get("created_at"))
            if quand is None or quand < limite or (refait and it.get("id") == refait):
                continue
            for src in (it.get("meta") or {}).get("sources") or []:
                if isinstance(src, dict) and src.get("url"):
                    out.add(_norm_url(str(src["url"])))
        return out

    def _encore_possibles(self, genre: str, pool: list[NewsItem]) -> list[NewsItem]:
        """Les articles encore à raconter : ni ceux d'un post de la semaine, ni ceux essayés en vain. La semaine
        en revue, elle, reprend justement ce qui a été dit."""
        from .writer import _norm_url
        if genre == "thread-weekly":
            return pool
        dits, ids = self._deja_racontes(), {d.get("id") for d in self._ecartees(genre)}
        return [it for it in pool if it.id not in ids and _norm_url(it.url) not in dits]

    def _deja_essaye(self, genre: str) -> str:
        """Le même événement peut revenir par un autre article : la rédaction en chef doit savoir."""
        titres = [] if genre == "thread-weekly" else \
            list(dict.fromkeys(str(d.get("title")) for d in self._ecartees(genre) if d.get("title")))[-15:]
        if not titres:
            return ""
        return ("DÉJÀ ESSAYÉ ces derniers jours, sans arriver à un texte clair, juste et intéressant. À reprendre "
                "seulement si un nouvel article en dit nettement plus :\n" + "\n".join(f"- {t}" for t in titres))

    def choisir(self, genre: str, pool: list[NewsItem], n: int, eviter: str = "") -> tuple[list[Histoire], str]:
        """Les `n` meilleures histoires pour les gens en France, la meilleure d'abord ; ([], raison) quand
        rien ne vaut un post, ou quand Claude n'a pas répondu."""
        from .writer import EDITOR_CONTEXT_MAX, _ids, _whole_lines
        self.probleme = "aucune actu"
        pool = self._encore_possibles(genre, pool)
        if not pool:
            return [], self.probleme
        francais = [it for it in pool if it.lang == "fr"]
        ailleurs = [it for it in pool if it.lang != "fr"]
        pool = francais + ailleurs
        blocs = [C.BESOINS[genre].format(n=n)]
        if francais:
            blocs.append("TITRES FRANÇAIS (numéro, source, âge, titre, début) :\n" + self._titres(francais, 1))
        if ailleurs:
            blocs.append("TITRES ÉTRANGERS, à ne prendre que s'ils sont nettement plus forts pour des gens qui "
                         "vivent en France :\n" + self._titres(ailleurs, len(francais) + 1))
        contexte = (self.w.editor_context or "").strip()
        if contexte:
            blocs.append("POUR T'AIDER À CHOISIR (ce dont les gens parlent aujourd'hui, ce que nos lecteurs ont "
                         "regardé ; jamais une source de faits) :\n" + _whole_lines(contexte, EDITOR_CONTEXT_MAX))
        blocs += [b for b in ((eviter or "").strip() or self._deja_essaye(genre),) if b]
        user = ("\n\n".join(blocs) + "\n\n" + self._deja_dit(genre)
                + f"Nous sommes le {date_fr()}. Quelles histoires racontes-tu ?")
        obj = self.w._ask(f"pick-{genre}", self._consigne(C.CHOIX), user, _CHOIX_SCHEMA,
                          effort="low" if genre == "reactive" else "medium")
        if obj is None:
            self.probleme = ""
            return [], "rédaction en chef indisponible"
        raison = _txt(obj, "raison")[:200]
        self.probleme = f"aucune histoire retenue : {raison or 'sans raison'}"
        histoires, pris = [], set()
        for h in (obj.get("histoires") or [])[:max(0, n)]:
            if not isinstance(h, dict):
                continue
            nums = [i for i in _ids(h.get("titres"), len(pool)) if i not in pris][:ARTICLES_MAX]
            if nums:
                pris.update(nums)
                histoires.append(Histoire([pool[i - 1] for i in nums], _txt(h, "a_table"), _txt(h, "pourquoi")))
        log.info("Choix [%s] : %d histoire(s) sur %d titres (%d français) — %s | %s", genre, len(histoires),
                 len(pool), len(francais), raison or "sans commentaire",
                 " ¦ ".join((h.articles[0].title or "")[:60] for h in histoires) or "aucune")
        return histoires, raison

    # ------------------------------------------------------------------
    # 2. La fiche des faits
    # ------------------------------------------------------------------
    @staticmethod
    def _articles(items: list[NewsItem]) -> str:
        from .writer import ARTICLE_SHOWN, _age_hours
        now = now_local()
        out = []
        for i, it in enumerate(items, start=1):
            corps = (it.body or "").strip()[:ARTICLE_SHOWN] or " ".join((it.summary or "").split())[:900]
            officiel = " · communiqué officiel" if it.official else ""
            out.append(f"ARTICLE {i} ({it.source or '?'}, {age_fr(_age_hours(it, now))}{officiel})\n"
                       f"Titre : {(it.title or '').strip()}\n{corps}")
        return "\n\n".join(out)

    def fiche(self, genre: str, h: Histoire, longue: bool = False) -> dict | None:
        """Les faits de l'histoire, en français simple. None si Claude n'a pas répondu."""
        faits, questions = C.FICHE_LONGUE if longue else C.FICHE_COURTE
        consigne = C.FICHE.replace("{FAITS}", faits).replace("{QUESTIONS}", questions)
        idee = f"Ce que le rédacteur en chef en a retenu, sur le titre seul : {h.a_table}\n\n" if h.a_table else ""
        user = (f"{self._articles(h.articles)}\n\n{idee}Nous sommes le {date_fr()}. Remplis la fiche.")
        return self.w._ask(f"fiche-{genre}", consigne, user, _FICHE_SCHEMA, effort="medium")

    def _preparer(self, genre: str, h: Histoire, longue: bool = False) -> tuple[dict, list[NewsItem]] | None:
        """Lit les articles et remplit la fiche. None si l'histoire ne vaut pas un post (`self.probleme`
        dit pourquoi) ou si Claude n'a pas répondu (`self.probleme` vide)."""
        from .writer import _ids
        self.probleme = ""
        self.w._read_articles(h.articles)
        fiche = self.fiche(genre, h, longue)
        if fiche is None:
            return None
        vide = not _txt(fiche, "nouvelle") or not _lignes(fiche, "faits")      # rien à raconter : ne pas inventer
        if fiche.get("a_raconter") is not True or vide:
            self.probleme = "histoire écartée à la lecture : " + (
                "la fiche est vide" if vide else _txt(fiche, "pourquoi")[:160] or "sans raison")
            log.info("%s : %s | %s", genre, self.probleme, (h.articles[0].title or "")[:80])
            return None
        return fiche, [h.articles[i - 1] for i in _ids(fiche.get("sources"), len(h.articles))] or list(h.articles)

    @staticmethod
    def fiche_texte(f: dict) -> str:
        """La fiche, telle que la lit le rédacteur."""
        def liste(titre: str, lignes: list[str]) -> str:
            return f"{titre}\n" + "\n".join(f"- {x}" for x in lignes) if lignes else ""
        blocs = [f"LA NOUVELLE\n{_txt(f, 'nouvelle')}",
                 f"CE QUE LES GENS RÉPÉTERONT\n{_txt(f, 'le_plus_fort')}" if _txt(f, "le_plus_fort") else "",
                 liste("QUI EST QUI, CE QUE C'EST", _lignes(f, "presentations")),
                 liste("LES FAITS", _lignes(f, "faits")),
                 liste("CE QUE LES GENS DEMANDERAIENT", _lignes(f, "questions")),
                 f"POUR LES GENS EN FRANCE\n{_txt(f, 'pour_les_gens')}" if _txt(f, "pour_les_gens") else "",
                 f"À DIRE AVEC PRUDENCE\n{_txt(f, 'prudence')}" if _txt(f, "prudence") else ""]
        return "\n\n".join(b for b in blocs if b)

    # ------------------------------------------------------------------
    # 4. Le correcteur
    # ------------------------------------------------------------------
    def corriger(self, genre: str, textes: list[str], quoi: str = "") -> list[Correction] | None:
        """Chaque texte relu par un correcteur de journal : (texte corrigé, note du texte reçu, défauts). None si
        Claude n'a pas répondu. Demande du propriétaire, 22/12/2026 : « on ne sait pas encore si ça vaut en
        France, ça veut dire quoi ? c'est même pas français » ; le lecteur test, lui, avait mis 9 sur 10."""
        corps = "\n\n".join(f"TEXTE {i}\n\"\"\"\n{t}\n\"\"\"" for i, t in enumerate(textes, start=1))
        intro = f"{quoi}\n\n" if quoi else ""
        user = f"{intro}{corps}\n\nRelis et corrige."
        for _ in (1, 2):
            obj = self.w._ask(f"correcteur-{genre}", self._consigne(C.CORRECTEUR), user, _CORRECTIONS_SCHEMA,
                              effort="medium")
            if obj is None:
                return None
            rang = self._numerotes(obj.get("textes"), len(textes))
            if rang is not None:
                return [self._correction(t, c) for t, c in zip(textes, rang, strict=True)]
            log.warning("Correcteur [%s] : corrections mal numérotées pour %d texte(s), on redemande", genre, len(textes))
        return [Correction(t) for t in textes]           # pas d'avis sûr : note 0, aucun de ces textes ne part

    @staticmethod
    def _correction(texte: str, c: dict) -> Correction:
        """Un texte jugé bon, sans défaut, reste tel quel : sa « correction » n'est alors qu'une retouche de goût, ou
        un commentaire (« Aucun défaut. ») qui aurait pris la place du post."""
        note, defauts, neuf = _note(c.get("note")), tuple(_lignes(c, "defauts")), str(c.get("corrige") or "").strip()
        return Correction(texte if not neuf or (note >= FRANCAIS_VOULU and not defauts) else neuf, note, defauts)

    def relire(self, genre: str, textes: list[str], quoi: str = "") -> list[Correction] | None:
        """Les textes tels qu'ils peuvent partir, chacun avec SA note. Ce que le correcteur a changé lui est remontré,
        au milieu des autres textes (seule, « La banque pourra encore refuser » lui faisait demander « refuser
        quoi ? »), sans lui dire que ça vient de lui. Un texte déjà accepté n'est repris que s'il y voit alors un
        défaut sérieux, par exemple une contradiction avec un autre. None si Claude n'a pas répondu."""
        rendus = [Correction(t) for t in textes]
        a_juger = set(range(len(textes)))
        for passage in range(1, RELECTURES + 1):
            relus = self.corriger(genre, [r.texte for r in rendus], quoi)
            if relus is None:
                return None
            dernier, changes = passage == RELECTURES, set()
            for i, (r, c) in enumerate(zip(rendus, relus, strict=True)):
                if i not in a_juger and (dernier or c.note > FRANCAIS_GRAVE):
                    continue
                if c.texte.split() != r.texte.split() and not dernier:
                    rendus[i] = Correction(c.texte)                   # note 0 tant qu'il n'est pas relu
                    changes.add(i)
                else:
                    rendus[i] = Correction(r.texte, c.note, c.defauts)
            if not changes:
                break
            a_juger = changes
        return rendus

    @staticmethod
    def _mal_ecrit(c: Correction) -> str | None:
        """Pourquoi ce texte ne part pas, d'après le correcteur. None quand il est bon."""
        if c.note >= FRANCAIS_VOULU:
            return None
        return "mal écrit : " + (" ; ".join(c.defauts)[:600] or "ce n'est pas du bon français")

    @staticmethod
    def _numerotes(brut, n: int) -> list[dict] | None:
        """Une réponse par texte, dans l'ordre des textes. None si les numéros ne sont pas exactement 1 à `n`, une
        fois chacun : on ne saurait pas de quel texte parle « 10 sur 10 »."""
        avis = [a for a in (brut if isinstance(brut, list) else []) if isinstance(a, dict)]
        if n == 1 and len(avis) == 1:
            return avis                                  # un seul texte, un seul avis : pas de doute possible
        nums = [a.get("n") for a in avis]
        if any(isinstance(x, bool) or not isinstance(x, int) for x in nums) or sorted(nums) != list(range(1, n + 1)):
            return None
        return sorted(avis, key=lambda a: a["n"])

    # ------------------------------------------------------------------
    # 5. Le lecteur
    # ------------------------------------------------------------------
    def lire(self, genre: str, textes: list[str], quoi: str = "versions du même post") -> list[Avis] | None:
        """L'avis d'un lecteur ordinaire, qui n'a que les textes. None si Claude n'a pas répondu."""
        corps = "\n\n".join(f"POST {i}\n\"\"\"\n{t}\n\"\"\"" for i, t in enumerate(textes, start=1))
        intro = f"Voici {len(textes)} {quoi}. Lis chacun comme si tu ne lisais que celui-là.\n\n" \
            if len(textes) > 1 else ""
        for _ in (1, 2):
            obj = self.w._ask(f"lecteur-{genre}", C.LECTEUR, f"{intro}{corps}\n\nDonne ton avis.", _AVIS_SCHEMA,
                              effort="low")
            if obj is None:
                return None
            avis = self._ranger(obj.get("avis"), len(textes))
            if avis is not None:
                return avis
            log.warning("Lecteur [%s] : avis mal numérotés pour %d texte(s), on redemande", genre, len(textes))
        return [Avis() for _ in textes]                  # pas d'avis sûr : aucun de ces textes ne part

    @staticmethod
    def _ranger(brut, n: int) -> list[Avis] | None:
        """Un avis par texte, dans l'ordre des textes. None si les numéros ne sont pas exactement 1 à `n`, une
        fois chacun : on ne saurait pas de quel texte parle « 10 sur 10 », et c'est la version obscure qui
        partait (revue du 22/12/2026)."""
        ranges = RedactionFR._numerotes(brut, n)
        if ranges is None:
            return None
        return [Avis(_note(a.get("clarte")), _note(a.get("envie")), _txt(a, "compris"), _txt(a, "bloque"),
                     _txt(a, "pourquoi")) for a in ranges]

    # ------------------------------------------------------------------
    # 3. Le post
    # ------------------------------------------------------------------
    def _question_recente(self) -> bool:
        return any(t.strip().endswith("?") for t in self.w.recent_all()[-2:] if isinstance(t, str))

    def _sondage_permis(self, kind: str) -> bool:
        """Un sondage de temps en temps, jamais pour un post « à chaud » ni juste après un autre."""
        return kind != "reactive" and not self._question_recente() and self.w.polls_left(SONDAGES_SEMAINE) > 0

    def _derniere_ligne(self, kind: str) -> str:
        """Un sondage de temps en temps (voter, c'est la réponse la plus facile) ; sinon, pas de question. Le
        22/12/2026, « Bonne ou mauvaise idée ? » finissait presque tous les essais, même sur un robot d'usine."""
        return (C.SONDAGE if self._sondage_permis(kind) else
                "Pas de sondage cette fois : question et sondage restent vides.") + "\n\n"

    def _sondage_sur(self, kind: str, texte: str, reponses: list[str]) -> list[str] | None:
        """Les réponses à voter, ou None : au moindre doute, le post part sans sondage. Personne ne relit ces
        réponses avant la publication : elles viennent toutes de C.REPONSES_SONDAGE, et jamais sous un sujet
        sensible."""
        if not reponses or not texte.rstrip().endswith("?"):
            return None
        souci = ""
        if not self._sondage_permis(kind):
            souci = "pas de sondage permis pour ce post"
        elif _sensible(texte):
            souci = "sujet sensible"
        choix = list(dict.fromkeys(_REPONSES.get(_cle(r), "") for r in reponses))
        if not souci and ("" in choix or not 2 <= len(choix) <= 4):
            souci = "réponses hors de la liste permise"
        if souci:
            log.info("Post %s : sondage ignoré, %s (%s)", kind, souci, " / ".join(reponses)[:120])
            return None
        return choix

    def _deja_pris(self) -> str:
        """Les premiers mots et les dernières phrases des derniers posts : le code refuse de les revoir
        (Writer._echoes_recent), le rédacteur doit donc les connaître avant d'écrire."""
        debuts, fins = self.w.recent_edges()
        lignes = [f"{nom} : " + " ; ".join(f"« {t} »" for t in textes)
                  for nom, textes in (("débuts", debuts), ("dernières phrases", fins)) if textes]
        return ("DÉJÀ PRIS par nos derniers posts, à ne pas reprendre mot pour mot :\n" + "\n".join(lignes) + "\n\n"
                if lignes else "")

    def _versions(self, kind: str, fiche: dict, retour: str) -> list[str] | None:
        from .writer import clean_output
        user = (f"LA FICHE\n\n{self.fiche_texte(fiche)}\n\nNous sommes le {date_fr()}.\n\n"
                f"{self._derniere_ligne(kind)}{self._deja_pris()}{retour}Écris le post.")
        obj = self.w._ask(f"post-{kind}", self._consigne(C.POST), user,
                          schema({"versions": STR_LIST, "question": STR, "sondage": STR_LIST, "raison": STR}),
                          effort=self.w._post_effort(kind))
        if obj is None:
            return None
        self._raison, self._question, self._sondage = _txt(obj, "raison")[:200], _txt(obj, "question"), _lignes(obj, "sondage")
        brut = obj.get("versions")
        propres = [clean_output(v) for v in (brut if isinstance(brut, list) else []) if isinstance(v, str)]
        return [_sans_question(v) for v in propres if v.strip()][:3]

    def _essayer(self, kind: str, versions: list[str], cites: list[NewsItem], recents: list[str]) -> list[Essai] | None:
        """Les versions passées par le correcteur, puis par les contrôles du code. La question d'un sondage n'est
        ajoutée que si tout la permet ; sinon le post part sans elle. None si Claude n'a pas répondu."""
        if not versions:
            return []
        question = self._question if self._sondage_permis(kind) and self._question.endswith("?") else ""
        quoi = f"Voici {len(versions)} versions du même post." if len(versions) > 1 else ""
        if question:
            quoi += f" Le texte {len(versions) + 1} est la question posée aux lecteurs sous le post."
        relus = self.relire(kind, versions + ([question] if question else []), quoi.strip())
        if relus is None:
            return None
        bonne_question = question and self._mal_ecrit(relus[-1]) is None
        essais = []
        for i, c in enumerate(relus[:len(versions)]):
            e = self._controle(c.texte, cites, recents)
            e.probleme = e.probleme or self._mal_ecrit(c)
            if e.probleme is None and bonne_question:
                avec = self._controle(f"{e.texte}\n\n{relus[-1].texte}", cites, recents)
                avec.sondage = self._sondage_sur(kind, avec.texte, self._sondage) if avec.probleme is None else None
                e = avec if avec.sondage else e
            e.facon = FACONS[i] if i < len(FACONS) else ""
            essais.append(e)
        return essais

    def _controle(self, texte: str, cites: list[NewsItem], recents: list[str]) -> Essai:
        """Le texte passé par les contrôles du code (longueur, interdits, chiffres, redites)."""
        from .writer import _item_text, ungrounded_number
        propre, probleme = self.w._vet(texte, max_len=POST_MAX_FR, sources=[_item_text(i) for i in cites],
                                       recent=recents, plain=True)
        if probleme is None:
            chiffre = ungrounded_number(propre, cites, [], french_text=True)
            if chiffre:
                probleme = f"chiffre absent des sources ({chiffre})"
        return Essai(propre, probleme=probleme or self.w._echoes_recent(propre))

    @staticmethod
    def _retour(refus: list[tuple[str, str]]) -> str:
        """Ce qui n'allait pas dans le jet précédent, pour la réécriture : (texte, problème)."""
        if not refus:
            return ""
        blocs = [f"« {texte} »\nCe qui ne va pas : {retour_fr(probleme).rstrip(' .')}." for texte, probleme in refus]
        return ("TON JET PRÉCÉDENT A ÉTÉ REFUSÉ. Voici ce que tu avais écrit et ce qui ne va pas. Ne rafistole pas : "
                "reprends la fiche et raconte la nouvelle autrement, plus simplement.\n\n" + "\n\n".join(blocs)
                + "\n\n")

    def raconter(self, kind: str, h: Histoire, essais_max: int = ESSAIS, envie_min: int = ENVIE_MIN) -> Draft | None:
        """Le post d'une histoire : fiche, versions, correcteur, lecteur, relecteur des faits. None si rien n'est
        à la fois bien écrit, clair, juste et permis (`self.probleme` dit pourquoi ; "" si Claude n'a pas répondu)."""
        from .writer import PROBLEM_SEP
        prep = self._preparer(kind, h)
        if prep is None:
            return None
        fiche, cites = prep
        titre = (h.articles[0].title or "")[:80]
        recents = self.w.recent_all()
        retour, secours = "", []
        for essai in range(1, essais_max + 1):
            versions = self._versions(kind, fiche, retour)
            if versions is None:
                self.probleme = ""
                return None
            essais = self._essayer(kind, versions, cites, recents)
            if essais is None:
                self.probleme = ""
                return None
            bons = [e for e in essais if e.probleme is None]
            avis = self.lire(kind, [e.texte for e in bons]) if bons else []
            if avis is None:
                self.probleme = ""
                return None
            for e, a in zip(bons, avis, strict=True):
                e.avis = a
                if a.clarte < CLARTE_VOULUE:
                    e.probleme = self._pas_clair(a)
                    if a.clarte >= CLARTE_MIN:
                        secours.append((e, essai))
            # Une histoire claire qui ne donne envie à personne : la réécrire n'y changera rien.
            if bons and max(e.avis.envie for e in bons) < envie_min and any(e.probleme is None for e in bons):
                e = max(bons, key=lambda e: e.force)
                self.probleme = f"claire, mais sans intérêt pour le lecteur test ({e.avis.envie}/10 : {e.avis.pourquoi[:100]})"
                log.info("Post %s : histoire %s | %s", kind, self.probleme, titre)
                return None
            clairs = [(e, essai) for e in bons if e.probleme is None]
            draft = self._premier_juste(kind, clairs, cites, envie_min)
            if draft is not None or not self.probleme:
                return draft
            for e in essais:
                log.info("Post %s : version refusée (essai %d/%d, clarté %s) : %s | %r", kind, essai, essais_max,
                         e.avis.clarte if e.avis else "-", (e.probleme or "")[:180], e.texte[:120])
            self.probleme = next((e.probleme for e in essais if e.probleme), "aucune version")
            retour = self._retour([(e.texte, e.probleme) for e in essais if e.probleme])
        # Rien au-dessus de 9 : la meilleure version à 8 (l'histoire est comprise, un détail a gêné).
        dernier = self.probleme
        draft = self._premier_juste(kind, secours, cites, envie_min)
        if draft is not None or not self.probleme:
            return draft
        self.probleme = dernier
        log.warning("Post %s : histoire abandonnée après %d essais (%s) | %s", kind, essais_max,
                    self.probleme.split(PROBLEM_SEP)[0][:160], titre)
        return None

    def _premier_juste(self, kind: str, versions: list[tuple[Essai, int]], cites: list[NewsItem],
                       envie_min: int) -> Draft | None:
        """Parmi des versions claires, (version, essai), la plus forte dont les faits sont justes. None sinon ;
        `self.probleme` vide si la relecture des faits n'a pas pu se faire."""
        self.probleme = "aucune version claire et juste"
        for e, essai in sorted(versions, key=lambda v: v[0].force, reverse=True):
            if e.avis.envie < envie_min:
                continue
            ok, souci = self.w._factcheck([e.texte], cites, [], compris=e.avis.compris)
            if ok is None:
                log.warning("Post %s : relecture des faits indisponible, rien n'est proposé", kind)
                self.probleme = ""
                return None
            if ok:
                return self._draft(kind, e, cites, essai)
            e.probleme = souci
        return None

    @staticmethod
    def _pas_clair(a: Avis) -> str:
        return (f"pas clair : un lecteur ordinaire n'a pas tout compris du premier coup. Ce qui l'a gêné : "
                f"{a.bloque or 'la nouvelle elle-même'} Ce qu'il en a retenu : {a.compris or 'rien'}")

    def _photo(self, cites: list[NewsItem]) -> Visual | None:
        if not getattr(self.w.settings, "photos_enabled", True):
            return None
        cible = self.w._photo_target("", cites, cites)
        return Visual("photo", cible) if cible else None

    def _draft(self, kind: str, e: Essai, cites: list[NewsItem], essai: int) -> Draft:
        self.envie, choix = e.avis.envie, e.sondage
        photo = None if choix else self._photo(cites)              # X n'accepte pas les deux
        log.info("Post %s rédigé (essai %d, façon %s) : clarté %d/10, envie %d/10 (%s) | %r | compris : %s | "
                 "sources=%d | photo=%s | sondage=%s", kind, essai, e.facon or "-", e.avis.clarte, e.avis.envie,
                 e.avis.pourquoi[:80], e.texte[:160], e.avis.compris[:160], len(cites), "oui" if photo else "non",
                 " / ".join(choix) if choix else "non")
        raison = f"{self._raison or 'pour les gens en France'} · clarté {e.avis.clarte}/10, " \
                 f"envie {e.avis.envie}/10 au lecteur test"
        return Draft(kind=kind, texts=[e.texte], visual=photo, sources=cites, reason=raison[:400], hook=e.facon,
                     poll={"options": choix, "duration_minutes": POLL_DURATION_MIN} if choix else None)

    def post(self, kind: str, news: list[NewsItem]) -> Draft | None:
        """Le post d'un créneau. La meilleure histoire d'abord ; si elle ne passionne pas le lecteur, on raconte
        aussi la suivante et on garde celle qui lui donne le plus envie."""
        from .writer import MAX_ITEMS_PICK
        pool = self.w._usable_items(news, MAX_ITEMS_PICK)
        histoires, pourquoi = self.choisir(kind, pool, HISTOIRES_MAX)
        if not histoires:
            log.info("Post %s : la rédaction en chef ne retient aucune histoire (%s)", kind, pourquoi or "-")
            return None
        meilleur, envie, soucis = None, 0, []
        for rang, h in enumerate(histoires, start=1):
            draft = self.raconter(kind, h, ESSAIS if rang == 1 else ESSAIS - 1)
            if draft is None and self._abandonner(kind, h, soucis):
                break
            if draft is not None and (meilleur is None or self.envie > envie):
                meilleur, envie = draft, self.envie
            if envie >= ENVIE_VOULUE:
                break
        if meilleur is None:
            self._bilan(soucis)
        elif rang > 1:
            log.info("Post %s : %d histoire(s) racontée(s), la plus forte gardée (envie %d/10) | %r", kind, rang, envie,
                     meilleur.texts[0][:100])
        return meilleur

    def _abandonner(self, genre: str, h: Histoire, soucis: list[str]) -> bool:
        """Une histoire n'a rien donné. Refusée : notée, pour ne pas la racheter au créneau suivant. Vrai si
        Claude ne répond plus du tout : inutile d'en essayer une autre."""
        soucis.append(self.probleme)
        if self.probleme:
            self._ecarter(genre, h)
            return False
        return self.en_panne()

    def _bilan(self, soucis: list[str]) -> None:
        """Rien n'est sorti : pourquoi. "" seulement si aucune histoire n'a pu être jugée (Claude muet) : le
        planning refait alors un essai ; sinon il ne rachète pas toute la chaîne."""
        self.probleme = next((s for s in reversed(soucis) if s), "")

    @staticmethod
    def _titres_chauds(news: list[NewsItem]) -> list[NewsItem]:
        """Les titres montrés pour un post à chaud. Des places sont gardées pour l'étranger, les annonces
        officielles d'abord : ce sont souvent elles qui ont déclenché la vérification, et la rédaction en chef
        ne les voyait jamais, faute de place (revue du 22/12/2026)."""
        francais = [i for i in news if i.lang == "fr"]
        ailleurs = sorted((i for i in news if i.lang != "fr"), key=lambda i: not i.official)
        places = min(len(ailleurs), max(CHAUD_AILLEURS, TITRES_CHAUD - len(francais)))
        return francais[:TITRES_CHAUD - places] + ailleurs[:places]

    def a_chaud(self, news: list[NewsItem], deja: list[dict]) -> tuple[Draft | None, list[NewsItem]]:
        """Un post en plus, tout de suite, si une nouvelle le mérite : (post ou None, articles de l'histoire
        essayée). `deja` : les histoires abandonnées aujourd'hui, jamais retentées à chaud."""
        eviter = ""
        if deja:
            eviter = ("DÉJÀ ESSAYÉ AUJOURD'HUI, sans arriver à un post clair et juste (ni ces histoires, ni les mêmes "
                      "racontées par un autre site) :\n" + "\n".join(f"- {d.get('title')}" for d in deja))
        titres = self._titres_chauds(self._encore_possibles("reactive", news))
        histoires, pourquoi = self.choisir("reactive", titres, 1, eviter)
        if not histoires:
            log.info("Réactif : NON — %s", pourquoi or "pas de raison donnée")
            return None, []
        draft = self.raconter("reactive", histoires[0], envie_min=ENVIE_CHAUD)
        if draft is not None:
            log.info("Réactif : OUI — %s | %r", draft.reason, draft.texts[0][:120])
        else:
            self._abandonner("reactive", histoires[0], [])
        return draft, histoires[0].articles

    # ------------------------------------------------------------------
    # Le fil
    # ------------------------------------------------------------------
    def fil(self, news: list[NewsItem], genres: list[str]) -> Draft | None:
        """Un fil de quatre à sept posts : le premier genre de la liste qui trouve une histoire solide.
        (Avant le 21/12/2026 : trois fils écrits, un juge en gardait un ; deux étaient jetés.)"""
        from .writer import LESSON_KINDS, MAX_ITEMS_PICK
        pool = self.w._usable_items(news, MAX_ITEMS_PICK)
        if not pool:
            log.warning("Fil : aucune actu exploitable, rien n'est rédigé")
            return None
        soucis: list[str] = []
        for genre in genres:
            if genre in LESSON_KINDS:
                self.w._remember_lesson_tried(genre)        # le prochain essai prendra l'autre genre
            draft = self._un_fil(genre, pool)
            if draft is not None:
                return draft
            soucis.append(self.probleme)
            log.info("Fil [%s] : rien de publiable (%s)", genre, self.probleme[:200] or "Claude n'a pas répondu")
        self._bilan(soucis)
        return None

    def _un_fil(self, genre: str, pool: list[NewsItem]) -> Draft | None:
        semaine = genre == "weekly"
        label = f"thread-{genre}"
        histoires, _ = self.choisir(label, pool, HISTOIRES_SEMAINE if semaine else HISTOIRES_MAX - 1)
        if not histoires:
            return None
        if semaine:
            fiches = [p for p in (self._preparer(label, h) for h in histoires) if p is not None]
            if len(fiches) < SEMAINE_MIN:
                self.probleme = f"semaine en revue : {len(fiches)} nouvelle(s) solide(s), il en faut {SEMAINE_MIN}"
                return None
            texte = "\n\n".join(f"NOUVELLE {i}\n\n{self.fiche_texte(f)}" for i, (f, _c) in enumerate(fiches, start=1))
            return self._ecrire_fil(genre, texte, [a for _f, c in fiches for a in c])
        soucis: list[str] = []
        for h in histoires:
            prep = self._preparer(label, h, longue=True)
            draft = self._ecrire_fil(genre, self.fiche_texte(prep[0]), prep[1]) if prep else None
            if draft is not None:
                return draft
            if self._abandonner(label, h, soucis):
                break
        self._bilan(soucis)
        return None

    def _ecrire_fil(self, genre: str, fiche: str, cites: list[NewsItem]) -> Draft | None:
        from .writer import _numbered, clean_output
        label = f"thread-{genre}"

        def ecrire(retour: str) -> tuple[list[str], str | None, dict] | None:
            user = (f"{C.GENRES[genre]}\n\nLA FICHE\n\n{fiche}\n\nNous sommes le {date_fr()}.\n\n{retour}"
                    "Écris le fil.")
            obj = self.w._ask(label, self._consigne(C.FIL), user, schema({"posts": STR_LIST, "raison": STR}),
                              effort=self.w.settings.llm_effort_thread)
            if obj is None:
                return None
            brut = [clean_output(str(t or "")) for t in (obj.get("posts") if isinstance(obj.get("posts"), list) else [])]
            brut = [t for t in brut if t.strip()]
            relus = self.relire(label, brut, "Voici les posts d'un même fil, dans l'ordre où on les lit.") if brut else []
            if relus is None:
                return None
            posts, probleme = self._controle_fil([c.texte for c in relus], cites)
            faux = next(((n, m) for n, c in enumerate(relus, start=1) if (m := self._mal_ecrit(c))), None)
            if probleme is None and faux:
                probleme = f"post {faux[0]} : {faux[1]}"
            return posts, probleme, {"posts": posts, "raison": _txt(obj, "raison")[:200]}

        bon = self._essais(
            label, ecrire, brouillon=_numbered,
            # Le premier post, seul (c'est ce que la plupart des gens verront), puis le fil entier.
            textes=lambda posts: [posts[0], "\n\n".join(posts)], noms=("le premier post", "le fil"),
            quoi="textes : le premier post d'un fil, seul, puis le fil entier (plusieurs posts qui se suivent)",
            verifier=lambda posts, compris: self.w._factcheck(posts, cites, [], genre=genre, compris=compris))
        if bon is None:
            return None
        garde, avis, essai = bon
        raison = (f"{GENRES_FIL.get(genre, genre)} : {garde['raison']} · clarté {avis[0].clarte}/10 (premier post), "
                  f"{avis[1].clarte}/10 (le fil), envie {avis[1].envie}/10")
        log.info("Fil [%s] rédigé (essai %d, %d posts) : %s | %r", genre, essai, len(garde["posts"]), raison[:240],
                 garde["posts"][0][:120])
        return Draft(kind="thread", texts=garde["posts"], visual=self._photo(cites), sources=cites,
                     reason=raison[:400], angle=genre)

    def _essais(self, label: str, ecrire, *, brouillon, textes, noms: tuple[str, str], quoi: str, verifier):
        """Le travail commun d'un fil et d'une vidéo : écrire, contrôler, faire lire (deux textes : ce qu'on voit
        d'abord, puis le tout), vérifier les faits, réécrire si besoin. Rend (résultat, avis, essai) ou None
        (`self.probleme` dit pourquoi ; "" si Claude n'a pas répondu)."""
        retour, secours = "", []
        for essai in range(1, ESSAIS + 1):
            jet = ecrire(retour)
            if jet is None:
                self.probleme = ""
                return None
            corps, probleme, garde = jet
            avis: list[Avis] = []
            if probleme is None:
                lus = self.lire(label, textes(corps), quoi)
                if lus is None:
                    self.probleme = ""
                    return None
                avis = lus
                if max(a.envie for a in avis) < ENVIE_MIN and min(a.clarte for a in avis) >= CLARTE_MIN:
                    self.probleme = f"clair, mais sans intérêt pour le lecteur test ({avis[1].pourquoi[:100]})"
                    log.info("%s : %s", label, self.probleme)
                    return None
                # Ce qu'on voit d'abord doit toujours être limpide. Sur un texte entier, un lecteur trouve toujours
                # un mot à redire : après une réécriture, « compris, un détail m'a gêné » suffit.
                seuils = (CLARTE_VOULUE, CLARTE_VOULUE if essai == 1 else CLARTE_MIN)
                for nom, a, seuil in zip(noms, avis, seuils, strict=True):
                    if probleme is None and a.clarte < seuil:
                        probleme = f"{nom} : {self._pas_clair(a)}"
                if probleme is not None and min(a.clarte for a in avis) >= CLARTE_MIN:
                    secours.append((corps, garde, avis, essai))
            if probleme is None:
                ok, souci = verifier(corps, avis[1].compris)
                if ok is None:
                    self.probleme = ""
                    return None
                if ok:
                    return garde, avis, essai
                probleme = souci
            log.info("%s : refusé (essai %d/%d) : %s", label, essai, ESSAIS, probleme[:220])
            self.probleme = probleme
            retour = self._retour([(brouillon(corps), probleme)])
        # Compris, avec un détail qui a gêné : mieux que rien, si les faits sont justes.
        for corps, garde, avis, essai in sorted(secours, key=lambda x: -sum(a.clarte + a.envie for a in x[2])):
            ok, souci = verifier(corps, avis[1].compris)
            if ok is None:
                self.probleme = ""
                return None
            if ok:
                return garde, avis, essai
        return None

    def _controle_fil(self, brut, cites: list[NewsItem]) -> tuple[list[str], str | None]:
        from .writer import SIMILAR_RECENT, _item_text, clean_output, is_too_similar, strip_thread_numbering, \
            ungrounded_number
        posts: list[str] = []
        for t in (brut if isinstance(brut, list) else []):
            if not strip_thread_numbering(clean_output(str(t or ""))).strip():
                continue
            texte, probleme = self.w._vet(str(t), max_len=POST_MAX_FR, sources=[_item_text(i) for i in cites], recent=[],
                                          thread=True, plain=True, position=len(posts) + 1)
            posts.append(texte)
            if probleme is None:
                chiffre = ungrounded_number(texte, cites, [], french_text=True)
                probleme = f"chiffre absent des sources ({chiffre})" if chiffre else None
            if probleme:
                return posts, f"post {len(posts)} : {probleme}"
        if not FIL_MIN <= len(posts) <= FIL_MAX:
            return posts, f"{len(posts)} posts : il en faut {FIL_MIN} à {FIL_MAX}"
        posts = compte_juste(posts)
        if is_too_similar(posts[0], self.w.recent_all(), threshold=SIMILAR_RECENT):
            return posts, "trop proche d'un post récent"
        return posts, None

    # ------------------------------------------------------------------
    # La vidéo
    # ------------------------------------------------------------------
    def video(self, news: list[NewsItem]) -> Draft | None:
        """Le script d'une vidéo (titre, écrans, fin) et le post qui la porte. bot/explainer.py l'anime."""
        from .writer import MAX_ITEMS_PICK
        histoires, pourquoi = self.choisir("explainer", self.w._usable_items(news, MAX_ITEMS_PICK), HISTOIRES_MAX - 1)
        if not histoires:
            log.info("Vidéo explicative : la rédaction en chef ne retient aucune histoire (%s)", pourquoi or "-")
            return None
        soucis: list[str] = []
        for h in histoires:
            prep = self._preparer("explainer", h, longue=True)
            draft = self._ecrire_video(*prep) if prep else None
            if draft is not None:
                return draft
            if self._abandonner("explainer", h, soucis):
                break
        self._bilan(soucis)
        return None

    def _relire_video(self, obj: dict) -> tuple[dict | None, str | None]:
        """Le script relu par le correcteur, champ par champ : (script corrigé, ce qui reste mal écrit). Une citation
        est jugée, jamais corrigée : ce sont les mots de quelqu'un. (None, None) si Claude n'a pas répondu."""
        from .writer import clean_output
        o = copy.deepcopy(obj)
        places: list[tuple[dict | list, str | int, str]] = [(o, "title", "le titre")]
        for n, sc in enumerate((s for s in (o.get("scenes") or []) if isinstance(s, dict)), start=1):
            genre = str(sc.get("kind") or "").strip().lower()
            if genre == "quote":
                places.append((sc, "text", f"écran {n}, citation"))
                continue
            gros = _txt(sc, "big") if genre == "fact" else ""
            places.append((sc, "text", f"écran {n}" + (f" sous « {gros} » en gros" if gros else "" if genre == "fact"
                                                         else ", petit titre")))
            items = sc.get("items") if isinstance(sc.get("items"), list) else []
            places += [(items, i, f"écran {n}, étape {i + 1}") for i in range(len(items))]
            places += [(sc, k, f"écran {n}, {nom}") for k, nom in (("left", "à gauche"), ("right", "à droite"))]
        places += [(o, "ending", "le dernier écran"), (o, "text", "le post qui porte la vidéo")]
        places = [p for p in places if isinstance(p[0][p[1]] if isinstance(p[0], list) else p[0].get(p[1]), str)
                  and p[0][p[1]].strip()]
        if not places:
            return o, None
        for boite, cle, _nom in places:
            boite[cle] = clean_output(boite[cle]) or boite[cle]
        quoi = ("Voici les textes d'une petite vidéo, dans l'ordre, puis le post qui la porte. Une voix lit chaque texte, "
                "sauf les mots en gros. Sur un écran, un titre ou une étape est court exprès : ce n'est pas un défaut. Une "
                "citation garde les mots de celui qui parle, même familiers : ne signale que ce qu'on ne comprend pas ou "
                "une mauvaise traduction.\n"
                + "\n".join(f"TEXTE {i} : {nom}" for i, (_o, _k, nom) in enumerate(places, start=1)))
        relus = self.relire("explainer", [boite[cle] for boite, cle, _nom in places], quoi)
        if relus is None:
            return None, None
        mal = None
        for (boite, cle, nom), c in zip(places, relus, strict=True):
            m = self._mal_ecrit(c)
            if nom.endswith("citation") and c.texte.split() != boite[cle].split():
                m = "mal écrit : cette citation ne se comprend pas telle quelle : choisis-en une autre, ou raconte-la"
            else:
                boite[cle] = c.texte
            mal = mal or (f"{nom} : {m}" if m else None)
        return o, mal

    def _ecrire_video(self, fiche: dict, cites: list[NewsItem]) -> Draft | None:
        from .writer import _EXPLAINER_SCENE, _item_text
        sch = schema({"title": STR, "scenes": {"type": "array", "items": _EXPLAINER_SCENE}, "ending": STR, "text": STR,
                      "raison": STR})

        def ecrire(retour: str) -> tuple[dict, str | None, dict] | None:
            user = f"LA FICHE\n\n{self.fiche_texte(fiche)}\n\nNous sommes le {date_fr()}.\n\n{retour}Écris la vidéo."
            obj = self.w._ask("explainer", self._consigne(C.VIDEO), user, sch, effort=self.w._post_effort("explainer"))
            if obj is None:
                return None
            obj, mal = self._relire_video(obj)
            if obj is None:
                return None
            # Les contrôles de chaque écran sont ceux d'avant (longueur, interdits, mise en page réelle).
            plan, cand, probleme = self.w._parse_explainer(
                {**obj, "source_ids": list(range(1, len(cites) + 1)), "reason": _txt(obj, "raison")}, cites,
                [_item_text(i) for i in cites], post_max=VIDEO_POST_MAX)
            corps = {"post": cand.texts[0], "ecrans": self.w._screen_texts(plan), "obj": obj}
            return corps, probleme or mal, {"plan": plan, "texts": cand.texts, "raison": _txt(obj, "raison")[:200]}

        def brouillon(c: dict) -> str:
            """Le script refusé, tel que le rédacteur l'avait écrit (le contrôle s'arrête parfois en route)."""
            o = c["obj"]
            scenes = [" / ".join(x for x in (_txt(sc, "big"), _txt(sc, "text"), *_lignes(sc, "items"), _txt(sc, "left"),
                                             _txt(sc, "right"), _txt(sc, "who")) if x)
                      for sc in (o.get("scenes") or []) if isinstance(sc, dict)]
            return "\n".join([_txt(o, "title"), *scenes, _txt(o, "ending"), "Le post : " + _txt(o, "text")])

        bon = self._essais(
            "explainer", ecrire, brouillon=brouillon, textes=lambda c: [c["post"], "\n\n".join(c["ecrans"])],
            noms=("le post", "la vidéo"),
            quoi="textes : un post, puis les écrans d'une vidéo qui se suivent, lus par une voix",
            verifier=lambda c, compris: self.w._factcheck([*c["ecrans"], c["post"]], cites, [], compris=compris))
        if bon is None:
            return None
        garde, avis, essai = bon
        raison = (f"vidéo explicative : {garde['raison']} · clarté {avis[0].clarte}/10 (post), {avis[1].clarte}/10 "
                  f"(vidéo), envie {avis[1].envie}/10")
        log.info("Vidéo explicative retenue (essai %d, %d scènes) : %s | %r", essai, len(garde["plan"]["scenes"]),
                 raison[:240], garde["plan"]["title"])
        return Draft(kind="explainer", texts=garde["texts"], visual=self._photo(cites), sources=cites,
                     reason=raison[:400], video_plan=garde["plan"])
