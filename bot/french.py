"""Le compte en français (décision du propriétaire, 03/12/2026 : « on va faire le compte en
français, on part sur la même DA »).

Ce module tient ce qui dépend de la langue hors des consignes de `bot/writer.py` :
- `is_french(settings)` : le réglage `POST_LANGUAGE=fr` ;
- la typographie française (`typography` : espace insécable avant « ? ! : ; » et dans « … ») ;
- les chiffres écrits à la française (`join_thousands`, `numbers_to_english` : « 250 000 $ »,
  « 3 milliards », « 1,5 million » relus comme « $250000 », « 3 billion », « 1.5 million » par
  les contrôles de `writer.ungrounded_number`) ;
- le vocabulaire français des garde-fous (`bot/filters.py` les applique toujours, en plus de
  l'anglais : la ligne éditoriale ne dépend pas de la langue du post).
"""
from __future__ import annotations

import re

NBSP = " "


def is_french(settings) -> bool:
    return str(getattr(settings, "post_language", "") or "").strip().lower().startswith("fr")


# ---------------------------------------------------------------------------
# Typographie
# ---------------------------------------------------------------------------
_SPACE_BEFORE_RE = re.compile(r"(?<=\S)[  ](?=[?!:;»])")
_MISSING_BEFORE_RE = re.compile(r"(?<=[^\W\d_])(?=[?!](?:\s|$))")
_SPACE_AFTER_RE = re.compile(r"(?<=«)[  ](?=\S)")


def typography(text: str) -> str:
    """Espace insécable avant « ? ! : ; » et à l'intérieur des guillemets français : sur un
    téléphone, le point d'interrogation ne passe jamais seul à la ligne. Rien d'autre ne change."""
    t = str(text or "")
    t = _SPACE_BEFORE_RE.sub(NBSP, t)
    t = _MISSING_BEFORE_RE.sub(NBSP, t)          # « Vous monteriez dedans? » → « … dedans ? »
    t = _SPACE_AFTER_RE.sub(NBSP, t)
    return t


# ---------------------------------------------------------------------------
# Chiffres à la française
# ---------------------------------------------------------------------------
_SPACE_THOUSANDS_RE = re.compile(r"(?<![\d.,])(\d{1,3})((?:[   ]\d{3})+)(?!\d)")
_DOT_THOUSANDS_RE = re.compile(r"(?<![\d.,])(\d{1,3})((?:\.\d{3})+)(?![\d,])")
_DECIMAL_COMMA_RE = re.compile(r"(?<=\d),(?=\d{1,2}(?!\d))")
_WORD_NUMBERS = {"un": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8,
                 "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "quinze": 15, "vingt": 20, "trente": 30,
                 "quarante": 40, "cinquante": 50, "soixante": 60, "cent": 100}
_WORD_BEFORE_SCALE_RE = re.compile(r"\b(" + "|".join(_WORD_NUMBERS) + r")\s+(?=(?:millions?|milliards?|mille)\b)",
                                   re.I)
_MONEY_AFTER_RE = re.compile(r"(?<![\w.,])(\d+(?:\.\d+)?)[   ]?([$€£])")


def join_thousands(text: str) -> str:
    """« 250 000 » et « 250.000 » → « 250000 » (un seul nombre, pas deux)."""
    t = _SPACE_THOUSANDS_RE.sub(lambda m: m.group(1) + re.sub(r"\D", "", m.group(2)), str(text or ""))
    return _DOT_THOUSANDS_RE.sub(lambda m: m.group(1) + m.group(2).replace(".", ""), t)


def numbers_to_english(text: str) -> str:
    """Les chiffres d'un texte français, écrits comme les contrôles les lisent : « 250 000 $ » →
    « $250000 », « 1,5 million » → « 1.5 million », « 3 milliards » → « 3 billion », « deux
    millions » → « 2 million ». Les mots ne changent pas."""
    t = join_thousands(text)
    t = _DECIMAL_COMMA_RE.sub(".", t)
    t = _WORD_BEFORE_SCALE_RE.sub(lambda m: f"{_WORD_NUMBERS[m.group(1).lower()]} ", t)
    t = re.sub(r"\bmilliards?\b", "billion", t, flags=re.I)
    t = re.sub(r"\bmillions?\b", "million", t, flags=re.I)
    t = re.sub(r"(?<=\d)[   ]?mille\b", " thousand", t, flags=re.I)
    return _MONEY_AFTER_RE.sub(lambda m: f"{m.group(2)}{m.group(1)}", t)


# ---------------------------------------------------------------------------
# Ligne éditoriale, en français (mêmes interdits qu'en anglais : bot/filters.py)
# ---------------------------------------------------------------------------
def _any(patterns: list[str], flags=re.I) -> re.Pattern:
    return re.compile("|".join(patterns), flags)


# Crypto, trading, paris : jamais, même pour « gagner de l'argent avec l'IA ».
CRYPTO_RE = _any([
    r"\bcryptomonnaies?\b", r"\bcrypto-?actifs?\b", r"\bjetons? non fongibles?\b", r"\btrading\b",
    r"\btraders?\b", r"\btradeurs?\b", r"\bboursicot\w*", r"\bspécul\w+", r"\bparis? (?:sportifs?|en ligne)\b",
    r"\bcotes? (?:sportives?|des paris)\b", r"\bmarchés? de prédictions?\b", r"\bopérations? de bourse\b",
    r"\b(?:actions?|titres?) à acheter\b", r"\binvestir en bourse\b", r"\bplacements? financiers?\b",
    r"\ben bourse\b", r"\bà la bourse\b", r"\bbourse de (?:paris|new york|tokyo|londres|shanghai)\b",
    r"\bboursi(?:er|ère|ers|ères)\b",
    r"\binvest\w+ (?:en|dans|sur) (?:des |les |la |le )?(?:actions?|bourse|marchés?|crypto\w*|immobilier)\b",
    r"\bactions? (?:en bourse|cotées?|à acheter)\b", r"\bportefeuilles? (?:d['’]actions|boursiers?)\b",
    r"\bpari(?:e|es|ent|er|ez|ons|ait)? sur (?:les |des |le |un |une )?(?:matchs?|courses?|chevaux|résultats?|scores?|"
    r"équipes?)\b", r"\bparis? hippiques?\b", r"\bpronostics?\b",
])

# Les paris : des jeux d'argent, interdits même quand les sujets sont ouverts (filters.BETTING).
BETTING_RE = _any([
    r"\bparis? (?:sportifs?|en ligne|hippiques?)\b", r"\bcotes? (?:sportives?|des paris)\b",
    r"\bmarchés? de prédictions?\b", r"\bpronostics?\b", r"\bparieurs?\b", r"\bbookmakers?\b",
    r"\bpari(?:e|es|ent|er|ez|ons|ait)? sur (?:les |des |le |un |une )?(?:matchs?|courses?|chevaux|résultats?|scores?|"
    r"équipes?)\b",
])
# Jamais racontés sur ce compte, quels que soient les réglages : le suicide et les violences sexuelles
# (un compte automatique, sans personne pour relire, ne s'y risque pas).
ALWAYS_RE = _any([
    r"\bsuicid\w+", r"\bautomutil\w+", r"\bse donner la mort\b", r"\bmis fin à ses jours\b", r"\bviols?\b",
    r"\bvioleurs?\b", r"\bagress\w+ sexuel\w+", r"\bviolences? sexuelles?\b", r"\babus sexuels?\b",
    r"\bpédocrimin\w+", r"\bpédophil\w+", r"\binceste\w*",
])

SENSITIVE_RE = _any([
    r"\bélections?\b", r"\bélectora\w+", r"\bprésidentielles?\b", r"\blégislatives\b", r"\bmunicipales\b",
    r"\bréférendums?\b", r"\ble pen\b", r"\bmélenchon\b", r"\bbardella\b", r"\bzemmour\b", r"\bsarkozy\b",
    r"\bpoutine\b", r"\bnétanyahou\b", r"\bisraël\w*", r"\bpalestin\w*", r"\bukrain\w*", r"\battentats?\b",
    r"\bterroris\w*", r"\bfusillades?\b", r"\bgénocides?\b", r"\bavortements?\b", r"\bIVG\b", r"\bimmigr\w+",
    r"\bexpulsions? (?:de|des) (?:migrants?|étrangers?|sans-papiers)\b", r"\bsuicides?\b", r"\bmassacres?\b",
    r"\bcrimes? de guerre\b", r"\bsuicid\w+", r"\breligi\w+", r"\bpapes?\b", r"\bprêtres?\b", r"\bimams?\b",
    r"\brabbins?\b", r"\bévêques?\b", r"\bprières?\b", r"\bprier\b", r"\bsynagogues?\b", r"\bcatholiques?\b",
    r"\bramadan\b", r"\bmesses?\b",
])

# Convictions du propriétaire : mêmes interdits qu'en anglais (filters._FAITH_RE).
FAITH_RE = _any([
    r"\bnudité\b", r"\bcontenus? (?:pour adultes|explicites?)\b", r"\b(?:sites?|applis?|applications?) de rencontres?\b",
    r"\bjeux? d['’]argent\b", r"\bjeux? de hasard\b", r"\bparis? sportifs?\b", r"\bparieurs?\b", r"\bbookmakers?\b",
    r"\bloteries?\b", r"\bloto\b", r"\bmachines? à sous\b", r"\bbières?\b", r"\bvins?\b", r"\bchampagne\b",
    r"\balcool\w*", r"\bapéro\w*", r"\bivres?\b", r"\bivresse\b", r"\bporc\b", r"\bjambon\b", r"\blardons?\b",
    r"\bsaucisson\b", r"\bcharcuterie\b", r"\bcocaïne\b", r"\bdrogues?\b", r"\bzodiaque\b", r"\bvoyance\b",
    r"\bvoyantes?\b", r"\bcrédits? (?:à la consommation|conso|renouvelables?|revolving)\b",
    r"\bpaiements? (?:fractionnés?|en plusieurs fois)\b", r"\bpayer en plusieurs fois\b", r"\bprêts? sur salaire\b",
    r"\bpour adultes\b", r"\bpetites? amies? (?:virtuelles?|IA|artificielles?)\b", r"\bpetits? amis? (?:virtuels?|IA)\b",
    r"\bérotiques?\b", r"\bsensuel\w*", r"\bwhisky\b", r"\bvodka\b", r"\bcocktails?\b", r"\bbarman\b",
    r"\bcannabis\b", r"\bcrédits? (?:immobiliers?|auto)\b",
])

# Sujets où le compte ne va JAMAIS (morts, drames, guerre, justice, religion, santé grave).
# Mots entiers : « mort » ne doit toucher ni « mortgage » ni « amortir ».
HARD_BLOCK_RE = _any([
    r"\bvotes? (?:de|du|des|au|à l['’])\b", r"\bscrutins?\b", r"\bprésidents? (?:de la République|américain|russe|chinois|"
    r"des États-Unis|français)\b", r"\bsénat\b", r"\bparlement\b", r"\bdéputée?s?\b", r"\bguerres?\b",
    r"\bcessez-le-feu\b", r"\btuée?s?\b", r"\btuer\b", r"\bmorte?s?\b", r"\bdécès\b", r"\bdécédée?s?\b",
    r"\bdéfunte?s?\b", r"\bfunérailles\b", r"\bobsèques\b", r"\bmeurtres?\b", r"\bassassin\w*", r"\bpoignard\w*",
    r"\bbombes?\b", r"\bséismes?\b", r"\btremblements? de terre\b", r"\bouragans?\b", r"\binondations?\b",
    r"\bincendies? de forêt\b", r"\bvictimes?\b", r"\bhôpital\b", r"\bhôpitaux\b", r"\bpandémies?\b",
    r"\bépidémies?\b", r"\bracis\w+", r"\bmusulman\w*", r"\bchrétien\w*", r"\bjuifs?\b", r"\bjuives?\b",
    r"\béglises?\b", r"\bmosquées?\b", r"\bcoran\b", r"\bviolences? policières?\b", r"\bémeutes?\b",
    r"\bmanifestants?\b", r"\binterpellée?s?\b", r"\binculpée?s?\b", r"\bmise?s? en examen\b", r"\bgarde à vue\b",
    r"\bprocès\b", r"\bporte(?:nt)? plainte\b", r"\bpoursuivie?s? en justice\b",
    # Police, justice, prison (« police d'écriture » reste permis : c'est une typographie).
    r"\bpolic(?:e|ier|ière|iers|ières)\b(?! (?:d['’]écriture|de caractères?|d['’]assurance))", r"\bgendarm\w+",
    r"\bprisons?\b", r"\bemprisonn\w+", r"\bincarcér\w+",
    r"\b(?:hommes?|femmes?|adolescente?s?|suspecte?s?|individus?|conducteurs?|conductrices?|étudiante?s?|jeunes?) "
    r"(?:a été |ont été |est |sont )?arrêtée?s?\b",
    # Morts et drames, sous toutes leurs formes.
    r"\bmortel(?:le)?s?\b", r"\bmeur(?:t|ent)\b", r"\bmourir\b", r"\btueu(?:r|rs|se|ses)\b", r"\bblessée?s?\b",
    r"\bincendies?\b", r"\bcatastrophes?\b", r"\bnaufrages?\b",
])

MILITARY_RE = _any([
    r"\bmilitaires?\b", r"\bnavires? de guerre\b", r"\bavions? de chasse\b", r"\b(?:l['’]armée|les armées)\b(?! de\b)",
    r"\barmée (?:américaine|russe|chinoise|ukrainienne|israélienne|française|de terre|de l['’]air)\b",
    r"\bsoldats?\b", r"\bchamps? de bataille\b", r"\bartillerie\b", r"\bogives?\b", r"\btorpilles?\b",
    r"\bpentagone\b", r"\botan\b", r"\bministère de la défense\b", r"\barmes?\b(?! secrètes?\b)", r"\barmement\w*",
    r"\barme (?:nucléaire|à feu|autonome|chimique|biologique|de guerre)\b", r"\bfusils?\b", r"\bmitrailleuses?\b",
    r"\bchars? d['’]assaut\b", r"\bfrappes? (?:aériennes?|de drones?)\b", r"\bbombardiers?\b", r"\bbombard\w+",
    r"\b(?:drones?|robots?) (?:armés?|kamikazes?|de combat)\b",
])

TECH_JARGON_RE = _any([
    r"\bmodèles? de langage\b", r"\bapprentissage (?:automatique|profond)\b",
    r"\bréseaux? de neurones\b", r"\bjeux? de données\b", r"\bfenêtres? de contexte\b", r"\bagentiques?\b",
    r"\bagents? (?:d['’])?IA\b", r"\bcas d['’]usage\b", r"\bétat de l['’]art\b", r"\bIA générative\b",
    r"\bingénierie de prompts?\b",
])

# Formules de pub ou de machine — et celles des vendeurs de « méthodes » : le compte montre
# comment de vraies personnes gagnent de l'argent avec l'IA, il ne promet rien à personne.
HYPE_RE = _any([
    r"\brévolutionn\w+", r"\b(?:vraie|véritable|petite) révolution\b", r"\bchange(?:nt|ra)? la donne\b",
    r"\bça change tout\b", r"\baccrochez-vous\b", r"\btenez-vous bien\b", r"\ble futur est (?:déjà )?là\b",
    r"\bplongeons\b", r"\bdans le monde d['’]aujourd['’]hui\b", r"\bargent facile\b", r"\brevenus? passifs?\b",
    r"\bdevenez riches?\b", r"\bdevenir riche\b", r"\bsans (?:aucun )?effort\b", r"\bméthodes? secrètes?\b",
    r"\b(?:liberté|indépendance) financière\b", r"\bgagnez (?:jusqu['’]à )?\d", r"\bvous aussi,? (?:gagnez|pouvez gagner)\b",
    # Toute promesse faite au lecteur : le compte raconte ce que quelqu'un a gagné, il ne promet rien.
    r"\bvous (?:pouvez|pourrez|pourriez|allez) (?:aussi |vous aussi |facilement |tous )?gagner\b",
    r"\bgagnez (?:de l['’]argent|votre vie|des (?:euros|dollars)|plus d['’]argent)\b",
    r"\bgagner (?:de l['’]argent|sa vie|plus) (?:facilement|rapidement|sans rien faire)\b",
    r"\bfacilement (?:de l['’]argent|\d[\d \u00a0\u202f.,]*(?:€|\$|euros?|dollars?))", r"\bdeven(?:ir|ez) (?:millionnaires?|rentiers?|riches?)\b",
    r"\b(?:revenus?|gains?|résultats?|compléments? de revenus?) (?:garantis?|assurés?|automatiques?)\b",
    r"\bn['’]importe qui peut (?:gagner|le faire|en vivre)\b", r"\btout le monde peut (?:gagner|en vivre)\b",
    r"\b(?:rapporte|gagne)[^.?!\n]{0,40}à (?:tout le monde|n['’]importe qui)\b", r"\bgarantie? (?:de gains?|de revenus?)\b",
])
HYPE_CAPS_RE = re.compile(r"\b(?:ALERTE(?: INFO)?|URGENT|FLASH|DERNIÈRE MINUTE)\b")

# Les médias français que le bot lit ou peut citer malgré lui (voir filters.NEWS_OUTLETS).
NEWS_OUTLETS = (
    "Numerama", "Frandroid", "01net", "Les Numériques", "Clubic", "Journal du Geek", "Presse-citron",
    "Siècle Digital", "Blog du Modérateur", "BDM", "Le Monde", "Le Figaro", "Les Échos", "Les Echos",
    "Libération", "BFM", "BFMTV", "BFM Tech", "franceinfo", "France Info", "L'Usine Digitale", "Korben",
    "Le Parisien", "20 Minutes", "Ouest-France", "Maddyness", "L'ADN", "Futura Sciences",
    "Sciences et Avenir", "Phonandroid", "iGeneration", "MacGeneration", "Le Point", "L'Express", "TF1",
    "France Inter", "Radio France", "RTL", "Europe 1", "Le Huffington Post", "HuffPost", "Konbini", "Usbek & Rica",
    "Les Échos Start", "La Tribune", "ZDNet France", "Les Numériques",
)
OUTLET_BEFORE = (r"selon|d['’]après|rapporte|rapportent|révèle|révèlent|indique|indiquent|affirme|affirment|écrit|"
                 r"écrivent|explique|expliquent|relaie|relaient|raconte|racontent|note|notent|"
                 r"repérée?s? par|citée?s? par|interrogée?s? par|relayée?s? par|dans les colonnes (?:de|du|des)|"
                 r"(?:un|une|l['’]) ?(?:article|enquête|test|reportage|interview|vidéo|analyse) (?:de|du|des|d['’])|"
                 r"à en croire|comme l['’](?:a révélé|explique|a rapporté|écrit)")
OUTLET_VERBS = (r"rapporte|a rapporté|révèle|a révélé|affirme|a affirmé|indique|a indiqué|écrit|a écrit|explique|"
                r"a expliqué|a testé|a pu (?:consulter|tester|voir)|a repéré|a constaté|a appris|raconte|a raconté|"
                r"a mené l['’]enquête|a enquêté")
NO_NAME_RE = re.compile(
    r"(?<![\w-])(?i:(?:selon|d['’]après) (?:un|une|des|la|les|plusieurs|certains) (?:article|articles|médias?|presse|"
    r"journal|journaux|sites?|blogs?)|la presse (?:rapporte|affirme|révèle)|les médias (?:rapportent|affirment)|"
    r"(?:selon|d['’]après) la presse)(?![\w-])")
