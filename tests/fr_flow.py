"""Réponses de Claude simulées pour l'écriture en français (bot/redaction_fr.py) : le choix, la fiche,
les versions, le correcteur, le lecteur qui n'a que le texte. Partagé par les tests du compte en français."""
from __future__ import annotations

import re
from datetime import timedelta

from bot.models import NewsItem
from bot.utils import now_local
from tests.test_writer import FC_OK, scene

# Le relecteur des faits du compte en français, sujets ouverts comme sur le serveur : juste ET sans danger.
FAITS_OK = {**FC_OK, "safe": True, "safety_issue": ""}

# Un post clair, écrit comme on parle ; toutes ses informations sont dans `actu(1)`.
POST_FR = ("Les banques vont devoir rembourser les gens trompés par un faux conseiller au téléphone. L'Europe "
           "vient de le voter.\n\nAujourd'hui, beaucoup de banques refusent.")
POST_FR_2 = ("Si un faux conseiller vous fait faire un virement, votre banque devra vous rembourser. L'Europe vient "
             "de voter cette règle.")
POST_FR_3 = ("L'Europe oblige les banques à rembourser les victimes de faux conseillers. Beaucoup refusaient "
             "jusqu'ici.")


def actu(n: int, titre: str = "Faux conseillers bancaires : l'Europe oblige les banques à rembourser",
         resume: str = "Le Parlement européen a voté la règle. Beaucoup de banques refusent aujourd'hui.",
         lang: str = "fr", source: str = "Franceinfo", heures: float = 3.0, corps: str = "", **kw) -> NewsItem:
    return NewsItem(id=f"fr{n}", title=titre, summary=resume, url=f"https://exemple{n}.fr/a", source=source,
                    published=now_local() - timedelta(hours=heures), lang=lang, body=corps, **kw)


def choix(*groupes, raison: str = "ça touche tout le monde") -> dict:
    """La rédaction en chef : un groupe de numéros de titres par histoire, la meilleure d'abord."""
    return {"histoires": [{"titres": list(g) if isinstance(g, (list, tuple)) else [g],
                           "a_table": "Les banques devront rembourser.", "pourquoi": "tout le monde a une banque"}
                          for g in groupes], "raison": raison}


def fiche(sources=(1,), a_raconter: bool = True, **over) -> dict:
    f = {"nouvelle": "L'Europe oblige les banques à rembourser les victimes de faux conseillers.",
         "le_plus_fort": "Les banques devront rembourser.",
         "presentations": ["Le Parlement européen : il vote les lois de l'Union européenne"],
         "faits": ["Beaucoup de banques refusent aujourd'hui."], "questions": ["Quand ? Les articles ne le disent pas."],
         "pour_les_gens": "Prévenir vite sa banque.", "prudence": "Pas encore appliqué.", "sources": list(sources),
         "a_raconter": a_raconter, "pourquoi": "clair et utile"}
    f.update(over)
    return f


def versions(*textes, question: str = "", sondage=(), raison: str = "tout le monde a une banque") -> dict:
    return {"versions": list(textes), "question": question, "sondage": list(sondage), "raison": raison}


def textes_recus(user: str) -> list[str]:
    """Les textes montrés au correcteur, dans l'ordre."""
    return re.findall(r'TEXTE \d+\n"""\n(.*?)\n"""', user, re.S)


def correcteur(corrige: dict | None = None, notes: dict | None = None, defaut: str = "« ça vaut » ne se dit pas ainsi"):
    """Le correcteur : rend chaque texte tel quel avec 10, sauf ceux qui contiennent une clé de `corrige` (note 5, et
    le texte donné en échange) ou de `notes` (cette note, sans correction)."""
    def repondre(_label, _system, user, _schema):
        out = []
        for i, t in enumerate(textes_recus(user), start=1):
            neuf = next((v for k, v in (corrige or {}).items() if k in t), None)
            note = next((v for k, v in (notes or {}).items() if k in t), 5 if neuf else 10)
            out.append({"n": i, "defauts": [defaut] if note < 9 else [], "note": note, "corrige": neuf or t})
        return {"textes": out}
    return repondre


def lecteur(*tours, bloque: str = "« le Parlement » : lequel ?", compris: str = "Les banques vont rembourser."):
    """Le lecteur test. Chaque tour donne les notes (clarté, envie) des textes lus, dans l'ordre ; une seule
    note vaut pour tous ; le dernier tour se répète."""
    tours = [t if isinstance(t, list) else [t] for t in tours] or [[(10, 8)]]
    vus = {"n": 0}

    def repondre(_label, _system, user, _schema):
        notes = tours[min(vus["n"], len(tours) - 1)]
        vus["n"] += 1
        n = max(1, user.count("\nPOST ") + user.startswith("POST "))
        notes = notes if len(notes) == n else [notes[0]] * n
        return {"avis": [{"n": i, "compris": compris, "bloque": "" if c >= 9 else bloque, "en_plus": "",
                          "clarte": c, "envie": e, "pourquoi": "ça me concerne" if e >= 6 else "ça ne me fait rien"}
                         for i, (c, e) in enumerate(notes, start=1)],
                "classement": list(range(1, n + 1))}
    return repondre


def flux(genre: str, *jets, choisi=None, lu=None, faits=None, factcheck=None, relu=None) -> dict:
    """Toute la chaîne d'un post (`genre` : news, tip, reactive…) : les jets se consomment l'un après l'autre."""
    return {"pick-": choisi or choix(1), "fiche-": faits or fiche(), f"post-{genre}": list(jets),
            "correcteur-": relu or correcteur(), "lecteur-": lu or lecteur(), "factcheck": factcheck if factcheck is not None else dict(FAITS_OK)}


FIL_FR = ["Les banques devront rembourser les victimes de faux conseillers. L'Europe vient de le voter. On vous "
          "explique en 3 posts.",
          "Comment ça marche, cette arnaque ? Quelqu'un vous appelle, dit qu'il travaille à votre banque et vous "
          "fait faire un virement.",
          "Aujourd'hui, beaucoup de banques refusent de rembourser, parce que le client a fait le virement lui-même.",
          "Si ça vous arrive, raccrochez, puis appelez votre banque au numéro écrit au dos de votre carte."]


def fil(*posts, raison: str = "une arnaque que tout le monde connaît") -> dict:
    return {"posts": list(posts or FIL_FR), "raison": raison}


def video(**over) -> dict:
    v = {"title": "Faux conseiller bancaire : la banque devra rembourser",
         "scenes": [scene("fact", "L'Europe vient de voter une règle pour les victimes de faux conseillers."),
                    scene("steps", "Que faire si ça vous arrive", items=["Raccrochez tout de suite",
                                                                         "Appelez votre banque"])],
         "ending": "Beaucoup de banques refusent encore aujourd'hui.",
         "text": "Si un faux conseiller vous fait faire un virement, votre banque devra vous rembourser : l'Europe vient "
                 "de voter cette règle.",
         "raison": "tout le monde peut se faire avoir"}
    v.update(over)
    return v
