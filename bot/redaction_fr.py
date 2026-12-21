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
from dataclasses import dataclass, field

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
CLARTE_MIN = 8             # … et au dernier essai, en dessous, on ne publie pas
ENVIE_MIN = 5              # une histoire claire qui n'intéresse personne : on essaie la suivante
RESUME_MAX = 120           # caractères du résumé montrés sous un titre
VIDEO_POST_MAX = 240       # le post qui porte une vidéo
FIL_MIN, FIL_MAX = 4, 7    # posts d'un fil
HISTOIRES_SEMAINE = 6      # la semaine en revue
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
    sondage: list[str] = field(default_factory=list)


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
    (r"^contient un lien", "il y a un lien ou un nom de site : écris le nom du produit, jamais « nom.com »"),
    (r"^hors ligne éditoriale \((.*)\)", "un mot ou un sujet interdit ({0}) : enlève-le"),
    (r"^jargon \((.*)\)", "un mot de spécialiste ({0}) : dis-le avec des mots de tous les jours"),
    (r"^trop technique \((.*)\)", "un mot de spécialiste ({0}) : dis-le avec des mots de tous les jours"),
    (r"^cite un média \((.*)\)", "le nom d'un média ({0}) : donne la nouvelle toi-même, sans le citer"),
    (r"^formule toute faite \((.*)\)", "une formule de publicité ({0}) : dis simplement le fait"),
    (r"^trop de chiffres", "trop de chiffres : garde ceux qui aident à comprendre"),
    (r"^chiffre absent des sources \((.*)\)", "le chiffre {0} n'est pas dans les articles, ou pas dans cette monnaie"),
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
)


def retour_fr(probleme: str) -> str:
    from .writer import PROBLEM_SEP
    if PROBLEM_SEP in (probleme or ""):
        return " Et aussi : ".join(retour_fr(p) for p in probleme.split(PROBLEM_SEP) if p.strip())
    ou = re.match(r"^((?:post \d+|le premier post|le fil|le post|la vidéo|post|titre|fin|scène \d+(?:, [^:]{3,40})?) : )(.*)$",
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
        self.probleme = ""       # pourquoi la dernière histoire n'a rien donné ("" : Claude indisponible)
        self._raison = ""        # pourquoi les gens liront le dernier texte écrit, selon le rédacteur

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
        from .writer import _ids, _whole_lines, EDITOR_CONTEXT_MAX
        if not pool:
            return [], "aucune actu"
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
            return [], "rédaction en chef indisponible"
        raison = _txt(obj, "raison")[:200]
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
    def _versions(self, kind: str, fiche: dict, retour: str) -> list[str] | None:
        user = f"LA FICHE\n\n{self.fiche_texte(fiche)}\n\nNous sommes le {date_fr()}.\n\n{retour}Écris le post."
        obj = self.w._ask(f"post-{kind}", self._consigne(C.POST), user, schema({"versions": STR_LIST, "raison": STR}),
                          effort=self.w._post_effort(kind))
        if obj is None:
            return None
        self._raison = _txt(obj, "raison")[:200]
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

    def raconter(self, kind: str, h: Histoire, essais_max: int = ESSAIS) -> Draft | None:
        """Le post d'une histoire : fiche, versions, lecteur, relecteur des faits. None si rien n'est à la
        fois clair, juste et permis (`self.probleme` dit pourquoi ; "" si Claude n'a pas répondu)."""
        from .writer import PROBLEM_SEP
        prep = self._preparer(kind, h)
        if prep is None:
            return None
        fiche, cites = prep
        recents = self.w.recent_all()
        retour, vus = "", 0
        for essai in range(1, essais_max + 1):
            versions = self._versions(kind, fiche, retour)
            if versions is None:
                self.probleme = ""
                return None
            essais = [self._controle(v, cites, recents) for v in versions]
            for i, e in enumerate(essais):
                e.facon = FACONS[i] if i < len(FACONS) else ""
            vus += len(essais)
            bons = [e for e in essais if e.probleme is None]
            if bons:
                avis = self.lire(kind, [e.texte for e in bons])
                if avis is None:
                    self.probleme = ""
                    return None
                seuil = CLARTE_MIN if essai >= essais_max else CLARTE_VOULUE
                for e, a in zip(bons, avis, strict=True):
                    e.avis = a
                    if a.clarte < seuil:
                        e.probleme = self._pas_clair(a)
                # La clarté est acquise : entre deux versions claires, celle qui donne le plus envie.
                clairs = sorted((e for e in bons if e.probleme is None),
                                key=lambda e: e.avis.envie + 0.5 * e.avis.clarte, reverse=True)
                if clairs and clairs[0].avis.envie < ENVIE_MIN:
                    self.probleme = (f"histoire claire mais sans intérêt pour le lecteur test (envie "
                                     f"{clairs[0].avis.envie}/10 : {clairs[0].avis.pourquoi[:100]})")
                    log.info("Post %s : %s | %s", kind, self.probleme, (h.articles[0].title or "")[:80])
                    return None
                for e in clairs:
                    ok, souci = self.w._factcheck([e.texte], cites, [], compris=e.avis.compris)
                    if ok is None:
                        log.warning("Post %s : relecture des faits indisponible, rien n'est proposé", kind)
                        self.probleme = ""
                        return None
                    if ok:
                        return self._draft(kind, e, cites, essai, vus)
                    e.probleme = souci
            for e in essais:
                log.info("Post %s : version refusée (essai %d/%d, clarté %s) : %s | %r", kind, essai, essais_max,
                         e.avis.clarte if e.avis else "-", (e.probleme or "")[:180], e.texte[:120])
            self.probleme = next((e.probleme for e in essais if e.probleme), "aucune version")
            retour = self._retour([(e.texte, e.probleme) for e in essais if e.probleme])
        log.warning("Post %s : histoire abandonnée après %d essais (%s) | %s", kind, essais_max,
                    self.probleme.split(PROBLEM_SEP)[0][:160], (h.articles[0].title or "")[:80])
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

    def _draft(self, kind: str, e: Essai, cites: list[NewsItem], essai: int, vus: int) -> Draft:
        photo = self._photo(cites)
        log.info("Post %s rédigé (essai %d, %d version(s) lues, façon %s) : clarté %d/10, envie %d/10 (%s) | %r | "
                 "compris : %s | sources=%d | photo=%s", kind, essai, vus, e.facon or "-", e.avis.clarte,
                 e.avis.envie, e.avis.pourquoi[:80], e.texte[:160], e.avis.compris[:160], len(cites),
                 "oui" if photo else "non")
        raison = f"{self._raison or 'pour les gens en France'} · clarté {e.avis.clarte}/10, " \
                 f"envie {e.avis.envie}/10 au lecteur test"
        return Draft(kind=kind, texts=[e.texte], visual=photo, sources=cites, reason=raison[:400], hook=e.facon)

    def post(self, kind: str, news: list[NewsItem]) -> Draft | None:
        """Le post d'un créneau : la meilleure histoire qui se raconte clairement, sinon la suivante."""
        from .writer import MAX_ITEMS_PICK
        pool = self.w._usable_items(news, MAX_ITEMS_PICK)
        if not pool:
            log.warning("Post %s : aucune actu exploitable, rien n'est rédigé", kind)
            return None
        histoires, pourquoi = self.choisir(kind, pool, HISTOIRES_MAX)
        if not histoires:
            log.info("Post %s : la rédaction en chef ne retient aucune histoire (%s)", kind, pourquoi or "-")
            return None
        for rang, h in enumerate(histoires, start=1):
            draft = self.raconter(kind, h, ESSAIS if rang == 1 else ESSAIS - 1)
            if draft is not None:
                return draft
            if not self.probleme:            # Claude indisponible : inutile d'essayer l'histoire suivante
                return None
        return None

    def a_chaud(self, news: list[NewsItem], deja: list[dict]) -> tuple[Draft | None, list[NewsItem]]:
        """Un post en plus, tout de suite, si une nouvelle le mérite : (post ou None, articles de l'histoire
        essayée). `deja` : les histoires abandonnées aujourd'hui, jamais retentées."""
        eviter = ""
        if deja:
            eviter = ("DÉJÀ ESSAYÉ AUJOURD'HUI, sans arriver à un post clair et juste (ni ces histoires, ni les mêmes "
                      "racontées par un autre site) :\n" + "\n".join(f"- {d.get('title')}" for d in deja))
        histoires, pourquoi = self.choisir("reactive", news, 1, eviter)
        if not histoires:
            log.info("Réactif : NON — %s", pourquoi or "pas de raison donnée")
            return None, []
        draft = self.raconter("reactive", histoires[0])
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
        self.probleme = ""
        histoires, pourquoi = self.choisir(label, pool, HISTOIRES_SEMAINE if semaine else HISTOIRES_MAX - 1)
        if not histoires:
            self.probleme = f"aucune histoire retenue : {pourquoi or 'sans raison'}"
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
            if prep is not None:
                draft = self._ecrire_fil(genre, self.fiche_texte(prep[0]), prep[1])
                if draft is not None:
                    return draft
            if not self.probleme:                            # Claude indisponible
                return None
        return None

    def _ecrire_fil(self, genre: str, fiche: str, cites: list[NewsItem]) -> Draft | None:
        from .writer import _numbered
        label, retour = f"thread-{genre}", ""
        for essai in range(1, ESSAIS + 1):
            user = (f"{C.GENRES[genre]}\n\nLA FICHE\n\n{fiche}\n\nNous sommes le {date_fr()}.\n\n{retour}"
                    "Écris le fil.")
            obj = self.w._ask(label, self._consigne(C.FIL), user, schema({"posts": STR_LIST, "raison": STR}),
                              effort=self.w.settings.llm_effort_thread)
            if obj is None:
                self.probleme = ""
                return None
            posts, probleme = self._controle_fil(obj.get("posts"), cites)
            avis: list[Avis] | None = None
            if probleme is None:
                # Le premier post, seul (c'est ce que la plupart des gens verront), puis le fil entier.
                avis = self.lire(label, [posts[0], "\n\n".join(posts)],
                                 "textes : le premier post d'un fil, seul, puis le fil entier (plusieurs posts qui se "
                                 "suivent)")
                if avis is None:
                    self.probleme = ""
                    return None
                seuil = CLARTE_MIN if essai >= ESSAIS else CLARTE_VOULUE
                for quoi, a in zip(("le premier post", "le fil"), avis, strict=True):
                    if probleme is None and a.clarte < seuil:
                        probleme = f"{quoi} : {self._pas_clair(a)}"
            if probleme is None:
                ok, souci = self.w._factcheck(posts, cites, [], genre=genre, compris=avis[1].compris)
                if ok is None:
                    self.probleme = ""
                    return None
                probleme = None if ok else souci
            if probleme is None:
                raison = (f"{GENRES_FIL.get(genre, genre)} : {_txt(obj, 'raison')[:200]} · clarté {avis[0].clarte}/10 "
                          f"(premier post), {avis[1].clarte}/10 (le fil), envie {avis[1].envie}/10")
                log.info("Fil [%s] rédigé (essai %d, %d posts) : %s | %r", genre, essai, len(posts), raison[:200],
                         posts[0][:120])
                return Draft(kind="thread", texts=posts, visual=self._photo(cites), sources=cites,
                             reason=raison[:400], angle=genre)
            log.info("Fil [%s] refusé (essai %d/%d) : %s", genre, essai, ESSAIS, probleme[:220])
            self.probleme = probleme
            retour = self._retour([(_numbered(posts), probleme)])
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
        pool = self.w._usable_items(news, MAX_ITEMS_PICK)
        if not pool:
            log.warning("Vidéo explicative : aucune actu exploitable")
            return None
        histoires, pourquoi = self.choisir("explainer", pool, HISTOIRES_MAX - 1)
        if not histoires:
            log.info("Vidéo explicative : la rédaction en chef ne retient aucune histoire (%s)", pourquoi or "-")
            return None
        for h in histoires:
            prep = self._preparer("explainer", h, longue=True)
            if prep is not None:
                draft = self._ecrire_video(*prep)
                if draft is not None:
                    return draft
            if not self.probleme:                            # Claude indisponible
                return None
        return None

    def _ecrire_video(self, fiche: dict, cites: list[NewsItem]) -> Draft | None:
        from .writer import EXPLAINER_ATTEMPTS, _EXPLAINER_SCENE, _item_text
        sch = schema({"title": STR, "scenes": {"type": "array", "items": _EXPLAINER_SCENE}, "ending": STR, "text": STR,
                      "raison": STR})
        retour = ""
        for essai in range(1, EXPLAINER_ATTEMPTS + 1):
            user = f"LA FICHE\n\n{self.fiche_texte(fiche)}\n\nNous sommes le {date_fr()}.\n\n{retour}Écris la vidéo."
            obj = self.w._ask("explainer", self._consigne(C.VIDEO), user, sch, effort=self.w._post_effort("explainer"))
            if obj is None:
                self.probleme = ""
                return None
            # Les contrôles de chaque écran sont ceux d'avant (longueur, interdits, mise en page réelle).
            plan, cand, probleme = self.w._parse_explainer(
                {**obj, "source_ids": list(range(1, len(cites) + 1)), "reason": _txt(obj, "raison")}, cites,
                [_item_text(i) for i in cites], post_max=VIDEO_POST_MAX)
            ecrans = self.w._screen_texts(plan)
            avis: list[Avis] | None = None
            if probleme is None:
                avis = self.lire("explainer", [cand.texts[0], "\n\n".join(ecrans)],
                                 "textes : un post, puis les écrans d'une vidéo qui se suivent, lus par une voix")
                if avis is None:
                    self.probleme = ""
                    return None
                seuil = CLARTE_MIN if essai >= EXPLAINER_ATTEMPTS else CLARTE_VOULUE
                for quoi, a in zip(("le post", "la vidéo"), avis, strict=True):
                    if probleme is None and a.clarte < seuil:
                        probleme = f"{quoi} : {self._pas_clair(a)}"
            if probleme is None:
                ok, souci = self.w._factcheck(ecrans + cand.texts, cites, [], compris=avis[1].compris)
                if ok is None:
                    self.probleme = ""
                    return None
                probleme = None if ok else souci
            if probleme is None:
                raison = (f"vidéo explicative : {_txt(obj, 'raison')[:200]} · clarté {avis[0].clarte}/10 (post), "
                          f"{avis[1].clarte}/10 (vidéo), envie {avis[1].envie}/10")
                log.info("Vidéo explicative retenue (essai %d, %d scènes) : %s | %r", essai, len(plan["scenes"]),
                         raison[:200], plan["title"])
                return Draft(kind="explainer", texts=cand.texts, visual=self._photo(cites), sources=cites,
                             reason=raison[:400], video_plan=plan)
            log.info("Vidéo explicative refusée (essai %d/%d) : %s", essai, EXPLAINER_ATTEMPTS, probleme[:220])
            self.probleme = probleme
            script = "\n".join([_txt(obj, "title"), *(ecrans[1:-1] or [str(obj.get("scenes"))[:900]]), _txt(obj, "ending"),
                                "Le post : " + _txt(obj, "text")])
            retour = self._retour([(script, probleme)])
        return None
