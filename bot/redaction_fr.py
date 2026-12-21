"""L'écriture du compte en français, de l'histoire au post (21/12/2026).

Demande du propriétaire : « on ne comprend rien aux posts, on dirait des devinettes, il faut faire les
posts en français directement et pas traduire depuis l'anglais ». Le travail se fait dans cet ordre, avec
des consignes courtes écrites en français (bot/consignes_fr.py) :

1. `choisir` : une histoire qui parle aux gens en France, sur des titres français d'abord ;
2. `fiche` : les articles lus une fois, les faits notés en français simple. Le rédacteur n'aura que ça :
   il n'écrit jamais d'après une phrase anglaise ;
3. `ecrire` : trois façons de raconter la même nouvelle ;
4. `lire` : un lecteur qui ne voit QUE les posts dit ce qu'il a compris et ce qui l'a bloqué. En dessous
   de `CLARTE_VOULUE`, on réécrit ; et si ça ne vient pas, on passe à une autre histoire plutôt que de
   publier une devinette ;
5. le relecteur des faits (Writer._factcheck), articles sous les yeux, comme avant ; il sait aussi ce que
   le lecteur a compris, pour arrêter un texte exact qui ferait croire autre chose.

Un fil (`fil`) et une vidéo (`video`) suivent le même chemin, avec une fiche plus longue.

Le compte anglais (bot/writer.py) ne passe jamais par ici.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from . import consignes_fr as C
from .llm import BOOL, INT, INT_LIST, STR, STR_LIST, schema
from .models import Draft, NewsItem, Visual
from .utils import now_local

log = logging.getLogger("xbot.redaction_fr")

POST_MAX_FR = 280          # la limite d'un post ; le français est plus long que l'anglais (260 avant)
HISTOIRES_MAX = 3          # histoires essayées pour un même créneau, la meilleure d'abord
ARTICLES_MAX = 3           # articles lus pour une histoire
ESSAIS = 3                 # le premier jet, puis deux réécritures guidées
# Note du lecteur, sur 10. Étalonnée le 21/12/2026 : 6,8 en moyenne pour les 34 posts que le propriétaire
# ne comprenait pas (24 sous 8), 9,2 pour douze posts clairs écrits à la main (un seul sous 8).
CLARTE_VOULUE = 9          # en dessous, on réécrit…
CLARTE_MIN = 8             # … et si rien n'y arrive, la meilleure version à 8 part ; jamais moins
ENVIE_VOULUE = 7           # en dessous, on raconte aussi l'histoire suivante et on garde la plus forte
ENVIE_MIN = 5              # une histoire claire qui n'intéresse personne : jamais publiée
ENVIE_CHAUD = 6            # un post « à chaud » est un post en plus : il doit vraiment intéresser
TITRES_CHAUD = 40          # titres relus à chaque vérification de l'actu chaude (jusqu'à 30 par jour)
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
# Les trois façons de raconter, notées avec chaque post (fmt.hook) : les chiffres diront laquelle plaît.
FACONS = ("JOURNAL", "GENS", "PROCHE")
GENRES_FIL = {"timely": "une histoire racontée en entier", "future": "un changement qui arrive",
              "howto": "mode d'emploi", "method": "la méthode de quelqu'un", "weekly": "la semaine en revue"}

_AVIS = schema({"n": INT, "compris": STR, "bloque": STR, "en_plus": STR, "clarte": INT, "envie": INT,
                "pourquoi": STR})
_AVIS_SCHEMA = schema({"avis": {"type": "array", "items": _AVIS}, "classement": INT_LIST})
_CHOIX_SCHEMA = schema({"histoires": {"type": "array", "items": schema(
    {"titres": INT_LIST, "a_table": STR, "pourquoi": STR})}, "raison": STR})
_FICHE_SCHEMA = schema({"nouvelle": STR, "presentations": STR_LIST, "faits": STR_LIST, "questions": STR_LIST,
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
class Essai:
    texte: str
    facon: str = ""
    probleme: str | None = None        # refus des contrôles du code
    avis: Avis | None = None

    @property
    def force(self) -> float:
        """Pour départager des versions claires : l'envie de lire d'abord, la clarté ensuite."""
        return self.avis.envie + 0.5 * self.avis.clarte if self.avis else 0.0


def _txt(obj: dict, key: str) -> str:
    v = obj.get(key) if isinstance(obj, dict) else None
    return " ".join(str(v or "").split())


def _lignes(obj: dict, key: str) -> list[str]:
    raw = obj.get(key) if isinstance(obj, dict) else None
    return [" ".join(str(x or "").split()) for x in (raw if isinstance(raw, list) else []) if str(x or "").strip()]


def _note(v) -> int:
    try:
        return max(0, min(10, int(v)))
    except (TypeError, ValueError):
        return 0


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
    (r"^ne tient pas à l'écran \((.*)\)", "un texte est trop long pour l'écran ({0}) : raccourcis-le"),
    (r"^(\d+) scène\(s\) : il en faut (.*)", "il y a {0} écran(s), il en faut {1}"),
    (r"^(\d+) posts : il en faut (.*)", "il y a {0} posts, il en faut {1}"),
)


def retour_fr(probleme: str) -> str:
    from .writer import PROBLEM_SEP
    if PROBLEM_SEP in (probleme or ""):
        return " Et aussi : ".join(retour_fr(p) for p in probleme.split(PROBLEM_SEP) if p.strip())
    ou = re.match(r"^((?:post \d+|le premier post|le fil|le post|la vidéo|post|titre|fin|scène \d+(?:, [^:]{2,40})?) : )(.*)$",
                  probleme or "", re.S)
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
        self._sondage: list[str] = []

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

    def choisir(self, genre: str, pool: list[NewsItem], n: int, eviter: str = "") -> tuple[list[Histoire], str]:
        """Les `n` meilleures histoires pour les gens en France, la meilleure d'abord ; ([], raison) quand
        rien ne vaut un post, ou quand Claude n'a pas répondu."""
        from .writer import EDITOR_CONTEXT_MAX, _ids, _whole_lines
        self.probleme = "aucune actu"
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
        if (eviter or "").strip():
            blocs.append(eviter.strip())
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
        if fiche.get("a_raconter") is not True:
            self.probleme = f"histoire écartée à la lecture : {_txt(fiche, 'pourquoi')[:160] or 'sans raison'}"
            log.info("%s : %s | %s", genre, self.probleme, (h.articles[0].title or "")[:80])
            return None
        return fiche, [h.articles[i - 1] for i in _ids(fiche.get("sources"), len(h.articles))] or list(h.articles)

    @staticmethod
    def fiche_texte(f: dict) -> str:
        """La fiche, telle que la lit le rédacteur."""
        def liste(titre: str, lignes: list[str]) -> str:
            return f"{titre}\n" + "\n".join(f"- {x}" for x in lignes) if lignes else ""
        blocs = [f"LA NOUVELLE\n{_txt(f, 'nouvelle')}",
                 liste("QUI EST QUI, CE QUE C'EST", _lignes(f, "presentations")),
                 liste("LES FAITS", _lignes(f, "faits")),
                 liste("CE QUE LES GENS DEMANDERAIENT", _lignes(f, "questions")),
                 f"POUR LES GENS EN FRANCE\n{_txt(f, 'pour_les_gens')}" if _txt(f, "pour_les_gens") else "",
                 f"À DIRE AVEC PRUDENCE\n{_txt(f, 'prudence')}" if _txt(f, "prudence") else ""]
        return "\n\n".join(b for b in blocs if b)

    # ------------------------------------------------------------------
    # 4. Le lecteur
    # ------------------------------------------------------------------
    def lire(self, genre: str, textes: list[str], quoi: str = "versions du même post") -> list[Avis] | None:
        """L'avis d'un lecteur ordinaire, qui n'a que les textes. None si Claude n'a pas répondu."""
        corps = "\n\n".join(f"POST {i}\n\"\"\"\n{t}\n\"\"\"" for i, t in enumerate(textes, start=1))
        intro = f"Voici {len(textes)} {quoi}. Lis chacun comme si tu ne lisais que celui-là.\n\n" \
            if len(textes) > 1 else ""
        obj = self.w._ask(f"lecteur-{genre}", C.LECTEUR, f"{intro}{corps}\n\nDonne ton avis.", _AVIS_SCHEMA,
                          effort="low")
        if obj is None:
            return None
        out = [Avis() for _ in textes]
        for a in obj.get("avis") or []:
            n = a.get("n") if isinstance(a, dict) else None
            if isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= len(textes):
                out[n - 1] = Avis(_note(a.get("clarte")), _note(a.get("envie")), _txt(a, "compris"),
                                  _txt(a, "bloque"), _txt(a, "pourquoi"))
        return out

    # ------------------------------------------------------------------
    # 3. Le post
    # ------------------------------------------------------------------
    def _derniere_ligne(self, kind: str) -> str:
        """Ce que le post a le droit de faire à la fin : une question seulement si les deux derniers posts
        n'en ont pas posé, un sondage de temps en temps (voter, c'est la réponse la plus facile)."""
        derniers = [t.strip() for t in self.w.recent_all()[-2:] if isinstance(t, str)]
        if any(t.endswith("?") for t in derniers):
            return "Pas de question à la fin cette fois : le compte vient d'en poser une. sondage reste vide.\n\n"
        if kind == "reactive" or self.w.polls_left(SONDAGES_SEMAINE) <= 0:
            return "Pas de sondage cette fois : sondage reste vide.\n\n"
        return C.SONDAGE + "\n\n"

    def _versions(self, kind: str, fiche: dict, retour: str) -> list[str] | None:
        user = (f"LA FICHE\n\n{self.fiche_texte(fiche)}\n\nNous sommes le {date_fr()}.\n\n"
                f"{self._derniere_ligne(kind)}{retour}Écris le post.")
        obj = self.w._ask(f"post-{kind}", self._consigne(C.POST), user,
                          schema({"versions": STR_LIST, "sondage": STR_LIST, "raison": STR}),
                          effort=self.w._post_effort(kind))
        if obj is None:
            return None
        self._raison, self._sondage = _txt(obj, "raison")[:200], _lignes(obj, "sondage")
        return [str(v) for v in (obj.get("versions") or []) if str(v or "").strip()][:3]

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
        blocs = [f"« {texte} »\nCe qui ne va pas : {retour_fr(probleme)}." for texte, probleme in refus]
        return ("TON PREMIER JET A ÉTÉ REFUSÉ. Voici ce que tu avais écrit et ce qui ne va pas. Ne rafistole pas : "
                "reprends la fiche et raconte la nouvelle autrement, plus simplement.\n\n" + "\n\n".join(blocs)
                + "\n\n")

    def raconter(self, kind: str, h: Histoire, essais_max: int = ESSAIS, envie_min: int = ENVIE_MIN) -> Draft | None:
        """Le post d'une histoire : fiche, versions, lecteur, relecteur des faits. None si rien n'est à la
        fois clair, juste et permis (`self.probleme` dit pourquoi ; "" si Claude n'a pas répondu)."""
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
            sondage = self._sondage
            essais = [self._controle(v, cites, recents) for v in versions]
            for i, e in enumerate(essais):
                e.facon = FACONS[i] if i < len(FACONS) else ""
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
                        secours.append((e, essai, sondage))
            # Une histoire claire qui ne donne envie à personne : la réécrire n'y changera rien.
            if bons and max(e.avis.envie for e in bons) < envie_min and any(e.probleme is None for e in bons):
                e = max(bons, key=lambda e: e.force)
                self.probleme = f"claire, mais sans intérêt pour le lecteur test ({e.avis.envie}/10 : {e.avis.pourquoi[:100]})"
                log.info("Post %s : histoire %s | %s", kind, self.probleme, titre)
                return None
            clairs = [(e, essai, sondage) for e in bons if e.probleme is None]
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

    def _premier_juste(self, kind: str, versions: list[tuple[Essai, int, list[str]]], cites: list[NewsItem],
                       envie_min: int) -> Draft | None:
        """Parmi des versions claires, (version, essai, sondage), la plus forte dont les faits sont justes.
        None sinon ; `self.probleme` vide si la relecture des faits n'a pas pu se faire."""
        self.probleme = "aucune version claire et juste"
        for e, essai, sondage in sorted(versions, key=lambda v: v[0].force, reverse=True):
            if e.avis.envie < envie_min:
                continue
            ok, souci = self.w._factcheck([e.texte], cites, [], compris=e.avis.compris)
            if ok is None:
                log.warning("Post %s : relecture des faits indisponible, rien n'est proposé", kind)
                self.probleme = ""
                return None
            if ok:
                return self._draft(kind, e, cites, essai, sondage)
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

    def _draft(self, kind: str, e: Essai, cites: list[NewsItem], essai: int, sondage: list[str]) -> Draft:
        self.envie = e.avis.envie
        choix, pourquoi = self.w._poll_options(sondage) if e.texte.rstrip().endswith("?") else (None, "")
        if pourquoi:
            log.info("Post %s : %s", kind, pourquoi)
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
        meilleur, envie = None, 0
        for rang, h in enumerate(histoires, start=1):
            draft = self.raconter(kind, h, ESSAIS if rang == 1 else ESSAIS - 1)
            if draft is None and not self.probleme:         # Claude ne répond plus : inutile d'insister
                break
            if draft is not None and (meilleur is None or self.envie > envie):
                meilleur, envie = draft, self.envie
            if envie >= ENVIE_VOULUE:
                break
        if meilleur is not None and rang > 1:
            log.info("Post %s : %d histoire(s) racontée(s), la plus forte gardée (envie %d/10) | %r", kind, rang, envie,
                     meilleur.texts[0][:100])
        return meilleur

    def a_chaud(self, news: list[NewsItem], deja: list[dict]) -> tuple[Draft | None, list[NewsItem]]:
        """Un post en plus, tout de suite, si une nouvelle le mérite : (post ou None, articles de l'histoire
        essayée). `deja` : les histoires abandonnées aujourd'hui, jamais retentées."""
        eviter = ""
        if deja:
            eviter = ("DÉJÀ ESSAYÉ AUJOURD'HUI, sans arriver à un post clair et juste (ni ces histoires, ni les mêmes "
                      "racontées par un autre site) :\n" + "\n".join(f"- {d.get('title')}" for d in deja))
        histoires, pourquoi = self.choisir("reactive", news[:TITRES_CHAUD], 1, eviter)
        if not histoires:
            log.info("Réactif : NON — %s", pourquoi or "pas de raison donnée")
            return None, []
        draft = self.raconter("reactive", histoires[0], envie_min=ENVIE_CHAUD)
        if draft is not None:
            log.info("Réactif : OUI — %s | %r", draft.reason, draft.texts[0][:120])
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
        for genre in genres:
            if genre in LESSON_KINDS:
                self.w._remember_lesson_tried(genre)        # le prochain essai prendra l'autre genre
            draft = self._un_fil(genre, pool)
            if draft is not None:
                return draft
            log.info("Fil [%s] : rien de publiable (%s)", genre, self.probleme[:200] or "voir plus haut")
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
        for h in histoires:
            prep = self._preparer(label, h, longue=True)
            draft = self._ecrire_fil(genre, self.fiche_texte(prep[0]), prep[1]) if prep else None
            if draft is not None or not self.probleme:       # trouvé, ou Claude ne répond plus
                return draft
        return None

    def _ecrire_fil(self, genre: str, fiche: str, cites: list[NewsItem]) -> Draft | None:
        from .writer import _numbered
        label = f"thread-{genre}"

        def ecrire(retour: str) -> tuple[list[str], str | None, dict] | None:
            user = (f"{C.GENRES[genre]}\n\nLA FICHE\n\n{fiche}\n\nNous sommes le {date_fr()}.\n\n{retour}"
                    "Écris le fil.")
            obj = self.w._ask(label, self._consigne(C.FIL), user, schema({"posts": STR_LIST, "raison": STR}),
                              effort=self.w.settings.llm_effort_thread)
            if obj is None:
                return None
            posts, probleme = self._controle_fil(obj.get("posts"), cites)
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
        for h in histoires:
            prep = self._preparer("explainer", h, longue=True)
            draft = self._ecrire_video(*prep) if prep else None
            if draft is not None or not self.probleme:       # trouvé, ou Claude ne répond plus
                return draft
        return None

    def _ecrire_video(self, fiche: dict, cites: list[NewsItem]) -> Draft | None:
        from .writer import _EXPLAINER_SCENE, _item_text
        sch = schema({"title": STR, "scenes": {"type": "array", "items": _EXPLAINER_SCENE}, "ending": STR, "text": STR,
                      "raison": STR})

        def ecrire(retour: str) -> tuple[dict, str | None, dict] | None:
            user = f"LA FICHE\n\n{self.fiche_texte(fiche)}\n\nNous sommes le {date_fr()}.\n\n{retour}Écris la vidéo."
            obj = self.w._ask("explainer", self._consigne(C.VIDEO), user, sch, effort=self.w._post_effort("explainer"))
            if obj is None:
                return None
            # Les contrôles de chaque écran sont ceux d'avant (longueur, interdits, mise en page réelle).
            plan, cand, probleme = self.w._parse_explainer(
                {**obj, "source_ids": list(range(1, len(cites) + 1)), "reason": _txt(obj, "raison")}, cites,
                [_item_text(i) for i in cites], post_max=VIDEO_POST_MAX)
            corps = {"post": cand.texts[0], "ecrans": self.w._screen_texts(plan), "obj": obj}
            return corps, probleme, {"plan": plan, "texts": cand.texts, "raison": _txt(obj, "raison")[:200]}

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
