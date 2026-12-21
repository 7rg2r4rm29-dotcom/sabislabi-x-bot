"""L'écriture du compte en français, de l'histoire au post (21/12/2026).

Demande du propriétaire : « on ne comprend rien aux posts, on dirait des devinettes, il faut faire les
posts en français directement et pas traduire depuis l'anglais ». Le travail se fait dans cet ordre, avec
des consignes courtes écrites en français (bot/consignes_fr.py) :

1. `choisir` : une histoire qui parle aux gens en France, sur des titres français d'abord ;
2. `fiche` : les articles lus une fois, les faits notés en français simple. Le rédacteur n'aura que ça :
   il n'écrit jamais d'après une phrase anglaise ;
3. `ecrire` : trois façons de raconter la même nouvelle ;
4. `lire` : un lecteur qui ne voit QUE les posts dit ce qu'il a compris et ce qui l'a bloqué. En dessous
   de `CLARTE_MIN`, on réécrit ; et si ça ne vient pas, on passe à une autre histoire plutôt que de
   publier une devinette ;
5. le relecteur des faits (Writer._factcheck), articles sous les yeux, comme avant.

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
ESSAIS_POST = 3            # le premier jet, puis deux réécritures guidées
CLARTE_MIN = 8             # note du lecteur (sur 10) sous laquelle un texte est réécrit
RESUME_MAX = 120           # caractères du résumé montrés sous un titre
TITRES_FR_PART = 0.7       # part des titres français dans la liste de la rédaction en chef (sources.py)

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")
# Les trois façons de raconter, notées avec chaque post (fmt.hook) : les chiffres diront laquelle plaît.
FACONS = ("JOURNAL", "GENS", "PROCHE")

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

    # ------------------------------------------------------------------
    # Consignes
    # ------------------------------------------------------------------
    def _interdits(self) -> str:
        return C.INTERDITS_OUVERTS if self.w.open_topics else C.INTERDITS_FERMES

    def _consigne(self, texte: str) -> str:
        return texte.replace("{INTERDITS}", self._interdits()).replace("{MAX}", str(POST_MAX_FR))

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

    def _deja_dit(self) -> str:
        """Les posts des sept derniers jours, une ligne chacun : jamais deux fois la même histoire."""
        lignes = self.w.week_lines()
        if not lignes:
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
        user = ("\n\n".join(blocs) + "\n\n" + self._deja_dit()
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

    def fiche(self, genre: str, h: Histoire) -> dict | None:
        """Les faits de l'histoire, en français simple. None si Claude n'a pas répondu."""
        idee = f"Ce que le rédacteur en chef en a retenu, sur le titre seul : {h.a_table}\n\n" if h.a_table else ""
        user = (f"{self._articles(h.articles)}\n\n{idee}Nous sommes le {date_fr()}. Remplis la fiche.")
        return self.w._ask(f"fiche-{genre}", self._consigne(C.FICHE), user, _FICHE_SCHEMA, effort="medium")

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
    def _retour(essais: list[Essai]) -> str:
        """Ce qui n'allait pas dans le jet précédent, pour la réécriture."""
        blocs = []
        for e in essais:
            if e.probleme:
                blocs.append(f"« {e.texte} »\nCe qui ne va pas : {retour_fr(e.probleme)}.")
        if not blocs:
            return ""
        return ("TON PREMIER JET A ÉTÉ REFUSÉ. Voici tes versions et ce qui ne va pas. Ne les rafistole pas : "
                "reprends la fiche et raconte la nouvelle autrement, plus simplement.\n\n" + "\n\n".join(blocs)
                + "\n\n")

    def raconter(self, kind: str, h: Histoire, essais_max: int = ESSAIS_POST) -> Draft | None:
        """Le post d'une histoire : fiche, versions, lecteur, relecteur des faits. None si rien n'est à la
        fois clair, juste et permis (`self.probleme` dit pourquoi ; "" si Claude n'a pas répondu)."""
        from .writer import PROBLEM_SEP, _ids
        self.probleme = ""
        self.w._read_articles(h.articles)
        fiche = self.fiche(kind, h)
        if fiche is None:
            return None
        if fiche.get("a_raconter") is not True:
            self.probleme = f"histoire écartée à la lecture : {_txt(fiche, 'pourquoi')[:160] or 'sans raison'}"
            log.info("Post %s : %s | %s", kind, self.probleme, (h.articles[0].title or "")[:80])
            return None
        cites = [h.articles[i - 1] for i in _ids(fiche.get("sources"), len(h.articles))] or list(h.articles)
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
                for e, a in zip(bons, avis, strict=True):
                    e.avis = a
                    if a.clarte < CLARTE_MIN:
                        e.probleme = "pas clair : " + self._pas_clair(a)
                # Du plus clair et plus intéressant au moins bon : la clarté d'abord, l'envie ensuite.
                bons.sort(key=lambda e: (e.avis.clarte >= CLARTE_MIN, e.avis.envie + 0.5 * e.avis.clarte), reverse=True)
                for e in bons:
                    if e.probleme:
                        continue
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
            retour = self._retour(essais)
        log.warning("Post %s : histoire abandonnée après %d essais (%s) | %s", kind, essais_max,
                    self.probleme.split(PROBLEM_SEP)[0][:160], (h.articles[0].title or "")[:80])
        return None

    @staticmethod
    def _pas_clair(a: Avis) -> str:
        quoi = a.bloque or "la nouvelle n'est pas claire à la première lecture"
        return f"un lecteur ordinaire n'a pas bien compris. Ce qui l'a bloqué : {quoi} Ce qu'il en a compris : " \
               f"{a.compris or 'rien'}"

    def _draft(self, kind: str, e: Essai, cites: list[NewsItem], essai: int, vus: int) -> Draft:
        photo = None
        if getattr(self.w.settings, "photos_enabled", True):
            cible = self.w._photo_target("", cites, cites)
            photo = Visual("photo", cible) if cible else None
        log.info("Post %s rédigé (essai %d, %d version(s) lues, façon %s) : clarté %d/10, envie %d/10 (%s) | %r | "
                 "compris : %s | sources=%d | photo=%s", kind, essai, vus, e.facon or "-", e.avis.clarte,
                 e.avis.envie, e.avis.pourquoi[:80], e.texte[:160], e.avis.compris[:160], len(cites),
                 "oui" if photo else "non")
        raison = f"{getattr(self, '_raison', '') or 'pour les gens en France'} · clarté {e.avis.clarte}/10, " \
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
            draft = self.raconter(kind, h, ESSAIS_POST if rang == 1 else ESSAIS_POST - 1)
            if draft is not None:
                return draft
            if not self.probleme:            # Claude indisponible : inutile d'essayer l'histoire suivante
                return None
        return None
