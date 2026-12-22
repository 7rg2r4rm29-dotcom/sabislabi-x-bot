"""L'étalon de l'écriture en français (22/12/2026), sur de vrais textes : ceux que le propriétaire a refusés
(`incompris` : 34 posts du 16 au 21/12, « on ne comprend rien aux posts » ; `bancals` : 10 textes du 21/12,
« c'est même pas français ») et des posts bien écrits (`bons`, plus les modèles des consignes).

Dit combien passeraient le correcteur ET le lecteur test. À relancer après tout changement des consignes
CORRECTEUR ou LECTEUR (bot/consignes_fr.py). Appelle Claude pour de vrai (0,80 $ environ, compté avec les essais du
mois), ne publie rien, ne touche pas à l'état du bot. Pas un test pytest.

Sur le serveur, depuis une copie du code dans un dossier temporaire :
  XBOT_ENV_FILE=~/x-degen-bot/config/.env ~/x-degen-bot/.venv/bin/python -m tests.etalon_fr [textes par groupe]
Mesuré le 22/12/2026 : 3 incompris sur 34 passent (Cdiscount, Miami, le pneu crevé : des posts clairs), aucun bancal
sur 10, presque tous les bons (une note varie d'un ou deux points d'un passage à l'autre).
"""
from __future__ import annotations

import json
import logging
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ICI = Path(__file__).with_name("etalon_fr.json")


def textes() -> dict[str, list[str]]:
    from bot import consignes_fr as C
    groupes = json.loads(ICI.read_text(encoding="utf-8"))
    return {**groupes, "bons": groupes["bons"] + re.findall(r"^« (.*) »$", C.EXEMPLES, re.M)}


def main(combien: int = 0) -> None:
    from bot import filters, llm
    from bot.config import load_settings
    from bot.main import load_env
    from bot.redaction_fr import CLARTE_VOULUE, FRANCAIS_VOULU
    from bot.state import StateStore
    from bot.writer import Writer
    load_env()
    logging.disable(logging.CRITICAL)
    reel = Path.home() / "x-degen-bot" / "state" / llm.MANUAL_LEDGER       # le coût compte dans le plafond du mois
    if reel.parent.is_dir():
        llm.manual_ledger_path = lambda: reel
    settings = load_settings()
    filters.configure(settings)
    with tempfile.TemporaryDirectory() as tmp:
        w = Writer(settings, llm.LLM(settings, None, manual=True), StateStore(Path(tmp) / "state.json"))

        def juger(texte: str) -> tuple[str, int, int, str]:
            c, a = w.redaction.corriger("etalon", [texte]), w.redaction.lire("etalon", [texte])
            if not c or not a:
                return texte, -1, -1, "Claude n'a pas répondu"
            return texte, c[0].note, a[0].clarte, " ; ".join(c[0].defauts) or a[0].bloque

        for nom, lot in textes().items():
            lot = lot[:combien] if combien else lot
            with ThreadPoolExecutor(16) as ex:
                avis = list(ex.map(juger, lot))
            passent = [x for x in avis if x[1] >= FRANCAIS_VOULU and x[2] >= CLARTE_VOULUE]
            print(f"\n{nom} : {len(passent)} sur {len(avis)} passent | correcteur {sum(x[1] for x in avis) / len(avis):.1f}, "
                  f"lecteur {sum(x[2] for x in avis) / len(avis):.1f} en moyenne")
            for texte, note, clarte, pourquoi in (passent if nom != "bons" else [x for x in avis if x not in passent]):
                print(f"  correcteur {note}, lecteur {clarte} | {' '.join(texte.split())[:140]} | {pourquoi[:140]}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
