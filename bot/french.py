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
# Les espaces qui séparent les milliers : ordinaire, insécable, insécable fine, fine, et les autres
# espaces étroites qu'un texte bien composé peut contenir (jamais un retour à la ligne : deux
# lignes, ce sont deux chiffres).
SEP = " \u00a0\u202f\u2009\u2007\u2008\u200a"
_SPACE_THOUSANDS_RE = re.compile(rf"(?<![\d.,])(\d{{1,3}})((?:[{SEP}]\d{{3}})+)(?!\d)")
_DOT_THOUSANDS_RE = re.compile(r"(?<![\d.,])(\d{1,3})((?:\.\d{3})+)(?![\d,])")
_DECIMAL_COMMA_RE = re.compile(r"(?<=\d),(?=\d{1,2}(?!\d))")
_PERCENT_WORDS_RE = re.compile(rf"\bpour[{SEP}]cent\b", re.I)
_DIGITS_THEN_MILLE_RE = re.compile(rf"(?<=\d)[{SEP}]?mille\b", re.I)
# Les abréviations : « 12 M€ », « 1,2 Md€ », « 50 k€ », « 250 k$ », « 1,5 M d'utilisateurs », « 4K ».
# « m » minuscule n'est un million que suivi d'une devise (sinon, des mètres) ; « Mo », « km » ne
# sont pas des abréviations de nombre.
_SHORT_SCALES = {"k": "thousand", "m": "million", "md": "billion", "mds": "billion", "mrd": "billion",
                 "mrds": "billion"}
_SHORT_MONEY_RE = re.compile(
    rf"(?<![\w.,])(\d+(?:\.\d+)?)[{SEP}]?((?i:k|m|mds?|mrds?))[{SEP}]?([$€£])")
_SHORT_RE = re.compile(rf"(?<![\w.,])(\d+(?:\.\d+)?)[{SEP}]?(k|K|M|Mds?|Mrds?)(?![\w$€£])")
_SCALE_WORDS = {"milliard": "billion", "milliards": "billion", "million": "million", "millions": "million"}
_SCALE_RE = re.compile(r"\b(milliards?|millions?)\b", re.I)
_HALF_RE = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?) (million|billion) et demie?\b", re.I)
_SCALE_MONEY_RE = re.compile(rf"(?<![\w.,])(\d+(?:\.\d+)?) (thousand|million|billion)[{SEP}]?([$€£])")
_MONEY_AFTER_RE = re.compile(rf"(?<![\w.,])(\d+(?:\.\d+)?)[{SEP}]?([$€£])")
_TIMES_RE = re.compile(r"(?<![\w.,])[x×](\d+)(?![\w,]|\.\d)")       # « x10 », « ×10 » : comme « 10x »

# Les nombres écrits en lettres : « dix-sept », « vingt et un », « quatre-vingt-dix-neuf »,
# « deux cents », « trois cent mille », « mille ». Les millions et milliards suivent à part.
_UNITS_FR = {"zéro": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
             "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "treize": 13, "quatorze": 14,
             "quinze": 15, "seize": 16, "vingt": 20, "vingts": 20, "trente": 30, "quarante": 40,
             "cinquante": 50, "soixante": 60}
_NUMBER_WORD = r"(?:" + "|".join(sorted([*_UNITS_FR, "cents?", "mille"], key=len, reverse=True)) + r")"
_WORDS_RE = re.compile(
    rf"(?<![\w-]){_NUMBER_WORD}(?:(?:[-{SEP}]|[ -]et[ -](?=(?:un|une|onze)\b)){_NUMBER_WORD})*(?![\w-])", re.I)
# « plus d'un million » n'est pas un chiffre précis : laissé à la relecture.
_ROUGHLY_RE = re.compile(r"(?:\b(?:plus|près|moins|presque) d['’]|\b(?:environ|presque|quelque) )$", re.I)
_SCALE_AFTER_RE = re.compile(rf"^[{SEP}]+(?:millions?|milliards?)\b", re.I)


def _words_value(phrase: str) -> int | None:
    """La valeur d'un nombre écrit en lettres, ou None s'il ne se lit pas comme un seul nombre."""
    toks = [t for t in re.split(rf"[-{SEP}]+", phrase.lower()) if t and t != "et"]
    thousands = hundreds = sub = None
    prev = ""
    for t in toks:
        if t in ("cent", "cents"):
            if hundreds is not None or (sub or 0) >= 10:
                return None
            hundreds, sub = (sub or 1), None
        elif t == "mille":
            if thousands is not None:
                return None
            thousands = ((hundreds or 0) * 100 + (sub or 0)) or 1
            hundreds = sub = None
        elif t in ("vingt", "vingts") and prev == "quatre" and sub == 4:
            sub = 80                                         # quatre-vingt(s)
        else:
            v = _UNITS_FR[t]
            s = sub or 0
            if sub is None:
                sub = v
            elif (s >= 20 and s % 10 == 0 and 0 < v < 10 and s not in (70, 90)) \
                    or (s in (60, 80) and 10 <= v < 20) or (s == 10 and 7 <= v <= 9) \
                    or (s in (70, 90) and 0 < v < 10):
                sub = s + v
            else:
                return None
        prev = t
    return (thousands or 0) * 1000 + (hundreds or 0) * 100 + (sub or 0)


def _words_to_digits(m: re.Match) -> str:
    phrase = m.group(0)
    if phrase.lower() in ("un", "une"):
        # « un » n'est un chiffre que devant million ou milliard (« un million »), et jamais dans
        # « plus d'un million ».
        after = m.string[m.end():]
        if not _SCALE_AFTER_RE.match(after) or _ROUGHLY_RE.search(m.string[:m.start()]):
            return phrase
    value = _words_value(phrase)
    return phrase if value is None else str(value)


def _sub(pattern: re.Pattern, repl, text: str, spans: list[tuple[int, int]]) -> tuple[str, list[tuple[int, int]]]:
    """re.sub qui garde, pour chaque caractère du résultat, le passage du texte d'origine dont il
    vient (pour citer un chiffre tel que le rédacteur l'a écrit)."""
    out: list[str] = []
    new: list[tuple[int, int]] = []
    pos = 0
    for m in pattern.finditer(text):
        s, e = m.span()
        if s == e:
            continue
        r = repl(m) if callable(repl) else m.expand(repl)
        if r == m.group(0):
            continue
        out.append(text[pos:s])
        new.extend(spans[pos:s])
        lo, hi = min(a for a, _ in spans[s:e]), max(b for _, b in spans[s:e])
        out.append(r)
        new.extend([(lo, hi)] * len(r))
        pos = e
    out.append(text[pos:])
    new.extend(spans[pos:])
    return "".join(out), new


def _join_groups(m: re.Match) -> str:
    return m.group(1) + re.sub(r"\D", "", m.group(2))


# « iPhone 17 256 Go », « PS5 825 Go » : un numéro de modèle suivi d'une taille. Seul cas où des
# chiffres séparés par une espace font deux nombres : une taille juste après (Go, To, GB…), un seul bloc
# de trois chiffres qui n'est pas « 000 » (« 8 000 Go » est un seul chiffre), et devant :
# - soit des lettres collées au premier chiffre (« PS5 825 Go », « Galaxy S26 512 Go ») ;
# - soit un nom de produit séparé par une espace (« iPhone 17 256 Go ») : une majuscule, aucun chiffre,
#   pas un mot courant ni une entreprise (« Netflix 4 500 Go »), pas un mot à simple majuscule en tête de
#   phrase (« Désormais 2 500 Go », « Free 3 500 Go »), jamais une année (« En 2026 1 500 To »). Une
#   source doit aussi écrire ce nom seul devant le même chiffre ailleurs (« l'iPhone 17 arrive »). Pour
#   un post, la source doit écrire ce nom juste devant le même premier chiffre (`model_pairs`) :
#   « Copilot 25 600 Go » ne se coupe pas parce que la source dit « 25 ans » et « 600 Go ».
# Jamais devant une devise ou « % » : « Switch 2 449 $ », « 3 500 € » sont un seul chiffre.
_MODEL_NAME_RE = re.compile(rf"(?<![\w-])([^\W\d_][\w-]*)[{SEP}]+$")
_GLUED_NAME_RE = re.compile(r"(?<![\w-])([^\W\d_]{1,8})$")
_SIZE_AFTER_RE = re.compile(rf"[{SEP}]?(?:[KkMmGgTt][oBb]|[KMGT]iB)(?![^\W\d_])")
_ONE_BLOCK_RE = re.compile(rf"(\d{{1,3}})[{SEP}](\d{{3}})")
_STORAGE_SIZES = frozenset({"128", "256", "512"})
_SENTENCE_START_RE = re.compile(rf"(?:^|[.!?:;«»\"“”(\[\n•→–—])[\s{SEP}]*$")
_NOT_MODEL_NAMES = frozenset(
    "le la les un une des du de en et à au aux ces ses nos vos leurs plus avec sur pour dans chez dès depuis "
    "désormais bientôt total environ soit puis donc ainsi mais the a an of and with "
    "netflix free orange sfr bouygues apple google microsoft amazon meta openai anthropic nvidia intel tesla "
    "disney spotify youtube tiktok instagram facebook whatsapp".split())


def _product_word(word: str, start: int, text: str, sourced: bool = False) -> bool:
    """Un nom de produit devant un numéro (« iPhone », « Pixel », « Switch »), jamais un mot courant.
    `sourced` (pour un post) : la source écrit ce mot en nom de produit (avec sa majuscule, hors tête de
    phrase) juste devant le même chiffre ; il compte alors aussi en tête de phrase (« Switch 2 256 Go : … »),
    jamais « Mardi 2 » ni « Entre 2 »."""
    if not re.search(r"[A-Z]", word) or re.search(r"\d", word) or word.lower() in _NOT_MODEL_NAMES:
        return False
    if not sourced and word[0].isupper() and not re.search(r"[A-Z]", word[1:]) \
            and _SENTENCE_START_RE.search(text, max(0, start - 20), start):
        return False                         # « Désormais », « Free » en tête de phrase
    return True


def _model_split(m: re.Match, pairs: set[tuple[str, str]] | None = None) -> bool:
    """Le groupe « 17 256 » suivi d'une taille fait-il deux nombres ? `pairs` (pour un post) : les
    « nom chiffre » que les sources écrivent ; sans `pairs`, on lit une source."""
    block = _ONE_BLOCK_RE.fullmatch(m.group(0))
    if not block or block.group(2) == "000" or not _SIZE_AFTER_RE.match(m.string, m.end()):
        return False
    glued = _GLUED_NAME_RE.search(m.string, max(0, m.start() - 9), m.start())
    if glued:
        return glued.group(1).lower() != "x"           # « PS5 825 Go » ; « x2 » est un multiplicateur
    name = _MODEL_NAME_RE.search(m.string, max(0, m.start() - 40), m.start())
    if not name:
        return False
    sourced = pairs is not None and (name.group(1).lower(), block.group(1)) in pairs
    product = pairs is not None and (name.group(1).lower(), block.group(1), "product") in pairs
    if not _product_word(name.group(1), name.start(1), m.string, product):
        return False
    if pairs is None:
        # Une source ne coupe que devant une taille de stockage (128, 256, 512 Go : « l'iPhone 17 256 Go »),
        # ou si elle écrit aussi ce nom seul devant le même chiffre (« l'iPhone 17 arrive ») : « le forfait
        # Sosh 1 500 Go » reste 1 500, jamais « 500 Go ».
        if block.group(2) in _STORAGE_SIZES:
            return True
        alone = rf"(?<![\w-]){re.escape(name.group(1))}[{SEP}]+{block.group(1)}(?![\d]|[.,]\d|[{SEP}]\d{{3}}(?!\d))"
        return bool(re.search(alone, m.string, re.I))
    return sourced


_NAME_NUMBER_RE = re.compile(rf"(?<![\w-])([^\W\d_][\w-]*)[{SEP}]+(\d{{1,3}})(?![\d]|[.,]\d)")


def model_pairs(text: str) -> set[tuple[str, ...]]:
    """Les « nom chiffre » qu'un texte écrit (« iPhone 17 », « Switch 2 »), en minuscules : le chiffre
    seul, ou suivi d'une taille quand la source elle-même y lit un numéro de modèle (« iPhone 17 256 Go »).
    Quand le nom y est écrit en nom de produit (« la Switch 2 »), aussi (nom, chiffre, « product »)."""
    t = str(text or "")
    out: set[tuple[str, str]] = set()
    for m in _NAME_NUMBER_RE.finditer(t):
        group = _SPACE_THOUSANDS_RE.match(t, m.start(2))
        if group and not _model_split(group):
            continue                         # « Netflix 4 500 Go » : 4 500, pas « Netflix 4 »
        out.add((m.group(1).lower(), m.group(2)))
        if _product_word(m.group(1), m.start(1), t):
            out.add((m.group(1).lower(), m.group(2), "product"))
    return out


def model_groups(text: str) -> list[str]:
    """Les groupes qu'une source coupe en deux (« 17 256 » de « iPhone 17 256 Go »), lus aussi en un seul
    chiffre (« 17256 ») : un post qui ne les coupe pas (en tête de phrase) y retrouve son chiffre."""
    t = str(text or "")
    return [_join_groups(m) for m in _SPACE_THOUSANDS_RE.finditer(t) if _model_split(m)]


def glued_models(text: str, pairs: set[tuple[str, str]]) -> list[tuple[str, str]]:
    """Pour un post : les groupes coupés après des lettres collées (« PS5 825 Go » → (« 5 825 », « 5 »)).
    Le chiffre collé se juge aussi : « PS6 825 Go » n'est pas donné par « PS5 a 825 Go »."""
    t = str(text or "")
    return [(m.group(0), m.group(1)) for m in _SPACE_THOUSANDS_RE.finditer(t)
            if m.start() and t[m.start() - 1].isalpha() and _model_split(m, pairs)]


def _join_unless_model(m: re.Match, pairs: set[tuple[str, str]] | None = None) -> str:
    if _model_split(m, pairs):
        return re.sub(rf"[{SEP}]+", " ", m.group(0))        # deux nombres, séparés par une espace simple
    return _join_groups(m)


def join_spaced_numbers(text: str) -> str:
    """« 3 500 » → « 3500 », sauf un numéro de modèle suivi d'une taille (« iPhone 17 256 Go »)."""
    return _SPACE_THOUSANDS_RE.sub(_join_unless_model, str(text or ""))


def join_thousands(text: str) -> str:
    """« 250 000 » et « 250.000 » → « 250000 » (un seul nombre, pas deux)."""
    t = _SPACE_THOUSANDS_RE.sub(_join_groups, str(text or ""))
    return _DOT_THOUSANDS_RE.sub(lambda m: m.group(1) + m.group(2).replace(".", ""), t)


def _steps(pairs: set[tuple[str, str]] | None = None) -> tuple:
    return (
        (_SPACE_THOUSANDS_RE, lambda m: _join_unless_model(m, pairs)),
        (_DOT_THOUSANDS_RE, lambda m: m.group(1) + m.group(2).replace(".", "")),
        (_DECIMAL_COMMA_RE, "."),
        (_PERCENT_WORDS_RE, "%"),
        (_DIGITS_THEN_MILLE_RE, " thousand"),
        (_SHORT_MONEY_RE, lambda m: f"{m.group(3)}{m.group(1)} {_SHORT_SCALES[m.group(2).lower()]}"),
        (_SHORT_RE, lambda m: f"{m.group(1)} {_SHORT_SCALES[m.group(2).lower()]}"),
        (_WORDS_RE, _words_to_digits),
        (_SCALE_RE, lambda m: _SCALE_WORDS[m.group(1).lower()]),
        (_HALF_RE, lambda m: f"{float(m.group(1)) + 0.5:g} {m.group(2)}"),
        (_SCALE_MONEY_RE, lambda m: f"{m.group(3)}{m.group(1)} {m.group(2)}"),
        (_MONEY_AFTER_RE, lambda m: f"{m.group(2)}{m.group(1)}"),
        (_TIMES_RE, lambda m: f"{m.group(1)}x"),
    )


def numbers_to_english_spans(text: str, pairs: set[tuple[str, str]] | None = None
                              ) -> tuple[str, list[tuple[int, int]]]:
    """Comme numbers_to_english, avec pour chaque caractère du résultat le passage (début, fin) du
    texte d'origine dont il vient. `pairs` (pour un post) : les « nom chiffre » des sources, seuls
    numéros de modèle permis devant une taille (`model_pairs`)."""
    t = str(text or "")
    spans = [(i, i + 1) for i in range(len(t))]
    for pattern, repl in _steps(pairs):
        t, spans = _sub(pattern, repl, t, spans)
    return t, spans


def numbers_to_english(text: str) -> str:
    """Les chiffres d'un texte français, écrits comme les contrôles les lisent : « 250 000 $ » →
    « $250000 », « 1,5 million » → « 1.5 million », « 3 milliards » → « 3 billion », « vingt-cinq
    millions » → « 25 million », « 12 M€ » → « €12 million », « x10 » → « 10x ». Les autres mots ne
    changent pas."""
    t = str(text or "")
    for pattern, repl in _steps():
        t = pattern.sub(repl, t)
    return t


# ---------------------------------------------------------------------------
# Ligne éditoriale, en français (mêmes interdits qu'en anglais : bot/filters.py)
# ---------------------------------------------------------------------------
def _any(patterns: list[str], flags=re.I) -> re.Pattern:
    return re.compile("|".join(patterns), flags)


_CUR = r"(?:€|\$|euros?|dollars?)"                      # une somme d'argent, dite ou écrite
_START = r"(?:^|[\n.!?»:]\s*)"                          # début de phrase (ou de ligne)

# Crypto, trading, bourse : fermés tant que les sujets ne sont pas ouverts (les paris, eux, restent
# interdits dans tous les cas : BETTING_RE).
CRYPTO_RE = _any([
    r"\bcryptomonnaies?\b", r"\bcrypto-?actifs?\b", r"\bjetons? non fongibles?\b",
    r"\btrading\b(?! cards?\b| card games?\b)", r"\btraders?\b(?! joe\b)", r"\btradeurs?\b", r"\bboursicot\w*",
    r"\bspécul(?:ateurs?|atrices?)\b", r"\bspéculations? (?:boursières?|financières?|immobilières?)\b",
    r"\bspécul\w+ (?:en|à la|sur (?:la|le|les|des)) (?:bourse|cours|actions?|marchés? financiers?|crypto\w*|monnaies?)\b",
    r"\bopérations? de bourse\b", r"\b(?:actions?|titres?) à acheter\b", r"\binvestir en bourse\b",
    r"\bplacements? financiers?\b", r"\ben bourse\b", r"\bà la bourse\b",
    r"\bbourse de (?:paris|new york|tokyo|londres|shanghai)\b",
    r"(?<!étudiant )(?<!étudiante )(?<!étudiants )(?<!élève )(?<!lycéen )(?<!lycéenne )\bboursi(?:er|ère|ers|ères)\b",
    r"\binvest\w+ (?:en|dans|sur) (?:des |les |la |le |l['’])?(?:actions?|bourse|marchés? (?:financiers?|boursiers?)|"
    r"crypto\w*|immobilier)\b",
    r"\bactions? (?:en bourse|cotées?|à acheter)\b", r"\bportefeuilles? (?:d['’]actions|boursiers?)\b",
    r"\bquelles? actions? acheter\b", r"\bjetons? numériques?\b", r"\bmonnaies? (?:virtuelles?|numériques?)\b",
    r"\bminage\b", r"(?-i:\bEther\b)", r"\bde l['’]ether\b", r"\btrad(?:e|ent|er|ez|ait) (?:des|ses|les|en|sur)\b",
    r"\bdividendes?\b", r"\bassurances?-vie\b",
    r"\b(?:ach[èe]t\w+|vend\w*|revend\w*) (?:des|ses|les|\d+|quelques) actions\b",
])

# Les paris et les jeux d'argent : interdits même quand les sujets sont ouverts (liste du propriétaire).
BETTING_RE = _any([
    r"\bparis? (?:sportifs?|hippiques?)\b", r"(?-i:\b(?:paris? en ligne|PARIS? EN LIGNE)\b(?! DE MIRE\b))", r"\bcotes? (?:sportives?|des paris)\b",
    r"\bmarchés? de prédictions?\b", r"\bpronostiqueurs?\b",
    r"\bpronostics? (?:sportifs?|hippiques?|foot\w*|de (?:foot\w*|matchs?|courses?|paris))\b",
    r"\bparieurs?\b", r"\bparieuses?\b", r"\bbookmakers?\b",
    r"\bpari(?:s|e|es|ent|er|ez|ons|ait|é)? (?:\d[\d  ,.]* ?(?:€|\$|euros?|dollars?) )?sur (?:les |des |le |la |un |une |du )?"
    r"(?:matchs?|chevaux|foot\w*|"
    r"tennis|basket\w*|rugby|tiercé|courses? (?:de chevaux|hippiques?))\b",
    r"\b(?:betclic|winamax|unibet|parions ?sport|zebet|bwin|pokerstars|française des jeux|euromillions?|tiercé|"
    r"quinté)\b", r"(?-i:\bPMU\b)", r"(?-i:\bFDJ\b)", r"\bjeux? de grattage\b", r"\btickets? à gratter\b",
    r"\bjeux? d['’]argent\b", r"\bjeux? de hasard\b", r"\bloteries?\b", r"\bloto\b", r"\bmachines? [àa] sous\b",
    r"\bjeux? à gratter\b",
    r"\bmis(?:e|es|ent|er|ez|é|ait|aient) (?:de l['’]argent |\d[\d  ]* ?(?:€|euros?|\$|dollars?) )?sur (?:les |des |le |un |une |ses |leurs )?"
    r"(?:matchs?|chevaux|courses? (?:de chevaux|hippiques?)|résultats? (?:des?|du) (?:matchs?|foot\w*|courses?))\b",
])

# Jamais racontés sur ce compte, quels que soient les réglages : le suicide et les violences sexuelles
# (un compte automatique, sans personne pour relire, ne s'y risque pas).
# « Violer » veut aussi dire enfreindre (« Meta a violé le RGPD », « la vie privée a été violée ») :
# le verbe n'est refusé qu'avec une personne pour victime (« une étudiante violée », « violer une
# joueuse ») ou dans « se faire violer ». Formes sans accents comprises (« femmes violees »).
_VICTIM_NOUNS = (r"(?:(?:jeunes? )?femmes?|(?:jeunes? )?filles?|fillettes?|adolescente?s?|ados?|enfants?|gamine?s?|"
                 r"mineure?s?|joueuses?|[ée]tudiantes?|patientes?|[ée]l[èe]ves?|coll[ée]giennes?|lyc[ée]ennes?|"
                 r"[ée]pouses?|compagnes?|ni[èe]ces?|cousines?|s(?:œ|oe)urs?|belles?-filles?|petites?-filles?|"
                 r"touristes?|b[ée]b[ée]s?|gar[çc]ons?|m[èe]res?|salari[ée]es?|employ[ée]es?|(?:jeunes? )?hommes?|"
                 r"infirmi[èe]res?|actrices?|influenceuses?|youtubeuses?|streameuses?|chanteuses?|mannequins?|"
                 r"d[ée]tenue?s?)")
_VICTIMS = r"(?:" + _VICTIM_NOUNS[3:-1] + r"|personnes?|victimes?)"     # après le verbe seulement
_RAPED = r"viol(?:ée|ee|é|e)s?"
# Après le nom, seulement le participe, jamais derrière un auxiliaire : « une joueuse viole le règlement »
# et « une joueuse a violé le règlement » (elle l'enfreint) passent. « Viole » sans accent reste un participe
# quand rien ne le suit comme un complément (« Un enfant viole : … », « une femme viole par … »).
_RAPED_PP = (r"(?:viol(?:ée|ee|é)s?|violes?(?! (?:le|la|les|l['’]|un|une|des|du|ses|son|sa|leurs?|cette|ce|cet|ces|"
             r"toutes?|tous|à nouveau|encore|régulièrement|ouvertement)\b))")
_NOT_AUX = r"(?!(?:a|ont|avait|avaient|aurait|auraient|avoir)\b)"
# Les droits, la vie privée ou les données de quelqu'un peuvent être « violés » : ce n'est pas la personne.
_NOT_RIGHTS = (r"(?<!droits des )(?<!droits de l')(?<!droits de l’)(?<!droit des )(?<!privée des )(?<!privee des )"
               r"(?<!privée de )(?<!privee de )(?<!données des )(?<!donnees des )(?<!données de )(?<!donnees de )")
ALWAYS_RE = _any([
    r"\bsuicid\w+\b(?! squad\b)", r"\bautomutil\w+", r"\bse donner la mort\b", r"\bmis fin à ses jours\b", r"\bviols?\b",
    r"\bvioleurs?\b", r"\bagress\w+ sexuel\w+", r"\bviolences? sexuelles?\b", r"\babus sexuels?\b",
    r"\bp[ée]do(?:porn|crimin|phil)\w*", r"\binceste\w*", r"\battouchements?\b",
    # « 2 millions de personnes violées » peut parler de leurs données : « personnes » ne compte qu'après le verbe.
    _NOT_RIGHTS + r"\b" + _VICTIM_NOUNS + r" (?:" + _NOT_AUX + r"[\w-]+ )?" + _RAPED_PP + r"\b",
    _NOT_RIGHTS + r"\b" + _VICTIM_NOUNS + r" (?:a|ont|avait|avaient|aurait|auraient) [ée]t[ée] " + _RAPED + r"\b",
    # « Il a été violé », « elle a été violée », « il l'a violée », « l'accuse de l'avoir violée ».
    r"\b(?:il|elle|ils|elles) (?:a|ont|avait|avaient|aurait|auraient) [ée]t[ée] " + _RAPED + r"\b",
    r"\bl['’](?:a|ont|avait|avaient|aurait|auraient|avoir) viol(?:ée|ee)\b",
    # Images d'abus sur enfants.
    r"\babus (?:sur|envers|contre) (?:des |les |un |une |de |d['’])?(?:jeunes? )?(?:enfants?|mineure?s?|fillettes?|"
    r"b[ée]b[ée]s?)\b", r"\babus d['’]enfants?\b",
    r"\b(?:violer|violée?s?|violee?s?|viole|violait|violaient|violant|violera|violeront)\b (?:(?:une?|des|la|le|les|"
    r"sa|son|ses|leurs?|deux|trois|quatre|cinq|plusieurs|\d+) |l['’])(?:[\w-]+ )?" + _VICTIMS + r"\b",
    r"\b(?:fait|faite|faites|faits|faire|font|fais|faisait|fera|feront) violer\b",
    # Le suicide dit autrement : « s'est ôté la vie », « a mis fin à sa vie », « s'est pendu », « se tue »,
    # « s'est donné la mort ». « Elle s'est tue » (se taire) passe : « tué » n'est refusé qu'avec l'accent
    # (ou au féminin, « tuee »). « Se tuer à la tâche » (trop travailler) passe aussi.
    r"\b(?:s['’](?:est |était |être |étant |étaient )?|se (?:sont |seraient |serait )?)(?:donn|[ôo]t)"
    r"(?:é|ée|és|ées|e|ee|er|ent|ait|aient|ant)s? la (?:vie|mort)\b",
    # « Sony met fin à son existence » (un jeu arrêté) et « sa vie commerciale » passent : seuls « ses jours »
    # et « sa vie » comptent.
    r"\b(?:mis|mise|mettre|met|mets|mettent|mettait|mettaient|mettra|mettant) (?:fin|un terme) [àa] (?:ses|sa|leurs?) "
    r"(?:jours|vies?)\b(?! (?:de|d['’]|du|des|professionnelle|publique|politique|sportive|sociale|commerciale|"
    r"numérique|virtuelle|active|en ligne)\b)",
    r"\b(?:s['’](?:est|était|étant|être)|se (?:sont|seraient|serait)) (?:pendu(?:e|s|es)?|tu(?:é|ée|és|ées|ee|ees))\b",
    # « Il s'est tue » sans accent (souvent en capitales) : avec « il », ce n'est pas « se taire » (« il s'est tu »).
    r"\bils? (?:s['’](?:est|était)|se (?:sont|seraient|serait)) tues?\b",
    r"\bretrouv(?:é|ée|és|ées|e|ee|es|ees) pendu(?:e|s|es)?\b", r"\bse pend(?:re|ent|ait|aient)?\b(?! (?:au|à son|à sa) cou\b)",
    r"\bse tu(?:e|ent|er|ait|aient|era|eront)\b(?! [àa] (?:la t[âa]che|petit feu|le dire|répéter|expliquer|travailler)\b)",
])

# Politique, actualité du monde, religion : fermés tant que les sujets ne sont pas ouverts.
SENSITIVE_RE = _any([
    r"\bélections?\b", r"\bréélections?\b", r"\bélectora\w+", r"\bprésidentielles?\b", r"\blégislatives\b",
    r"\bmunicipales\b", r"\bréférendums?\b", r"\bbulletins? de vote\b", r"\ble pen\b", r"\bmélenchon\b",
    r"\bbardella\b", r"\bzemmour\b", r"\bsarkozy\b", r"(?-i:\bPoutine\b)", r"\bn[ée]tan[iy]ahou\b",
    r"\bisraël\w*", r"\bisra[ée]li\w+", r"\bpalestin\w*", r"\bukrain\w*", r"\brussie\b",
    r"(?<!montagnes )(?<!poupées )(?<!roulette )\brusses?\b", r"\bdémocrates\b", r"\brépublicains\b",
    r"\bcongrès (?:américain|des [ée]tats-unis)\b", r"\bassemblée nationale\b", r"\bparlementaires?\b",
    r"\bsénat(?:eurs?|rices?)\b", r"\bélysée\b", r"\bmatignon\b",
    r"\bmanifestations? (?:contre|anti|de protestation|d['’]opposants)\b", r"\battentats?\b", r"\bterroris\w*",
    r"\bfusillades?\b", r"\bgénocides?\b", r"\bavortements?\b", r"\bIVG\b", r"\bimmigr\w+",
    r"\bexpulsions? (?:de|des) (?:migrants?|étrangers?|sans-papiers)\b", r"\bmassacres?\b",
    r"\bcrimes? de guerre\b", r"\bsuicid\w+\b(?! squad\b)", r"\breligi(?:on|ons|eux|euse|euses)\b",
    r"\ble pape\b(?! d(?:e l['’]|u |es ))", r"\bpapes\b", r"\bprêtres?\b", r"\bimams?\b", r"\brabbins?\b",
    r"\bévêques?\b", r"\bprières?\b(?! de (?:ne|bien|laisser)\b)", r"\bsynagogues?\b", r"\bcatholiques?\b", r"\bramadan\b",
    r"\b(?:la|une|des|les|cette|sa) messes?\b(?! basses?)",
    r"\bélect(?:eurs?|rices?)\b", r"\b(?:la|en) politique\b(?! (?:de |d['’]|du |des |tarifaire|commerciale|interne|maison|zéro))",
    r"\b(?:hommes?|femmes?|personnalités?|responsables?|partis?|classe|débats?|campagnes?|meetings?) politiques?\b",
    r"\b(?:les|des) politiques\b(?! (?:de |d['’]|du |des |tarifaires|commerciales|internes))",
    r"\bgouvernements?\b", r"\bgouvernementa(?:l|le|ux|les)\b", r"\bministres?\b", r"\bministères?\b",
    r"\bchefs? d(?:e l['’]|['’])[ÉEé]tat\b", r"\bmaison[- ]blanche\b", r"\bkremlin\b", r"\bxi jinping\b",
    r"\bm[ée]lenchon\b", r"\brassemblement national\b", r"\bfrance insoumise\b", r"\bextrême[- ](?:droite|gauche)\b",
    r"\bgrèves?\b", r"\bgrévistes?\b", r"\bmotions? de censure\b", r"\baux urnes\b",
    r"\bcandidat\w* (?:à la|aux) (?:mairie|présidentielle|présidence|législatives|municipales|élections?)\b",
    r"\bsans-papiers\b", r"\bréfugiée?s?\b", r"\bcoups? de feu\b", r"\bvatican\b", r"\bjésus\b", r"(?-i:\bDieu\b)",
    r"\btemples? (?:bouddhistes?|hindous?|protestants?|religieux)\b", r"\bbouddhis\w+", r"\bhalal\b", r"\bcasher\b",
    r"\bpèlerin\w*", r"\bchretien\w*",
])

# La liste du propriétaire (08/12/2026) : « contenu sexuel, jeux d'argent, alcool, porc, drogue,
# astrologie, crédit à intérêt ». Refusée par le code dans tous les cas, sujets ouverts ou non.
_NUDE_NOUNS = (r"(?:photos?|images?|vidéos?|clichés?|selfies?|femmes?|hommes?|filles?|garçons?|stars?|célébrités?|"
               r"chanteuses?|actrices?|deepfakes?|corps)")
# Une somme prêtée ou empruntée : « 20 000 € », « 2 millions d'euros », « 50 000 dollars ».
_LOAN_AMOUNT = (r"\d[\d  ,.]*(?:(?:millions?|milliards?|k|M|Mds?) )?(?:d['’]|de )?(?:€|\$|(?:euros?|dollars?)\b)")
FAITH_RE = _any([
    # Contenu sexuel.
    r"\bnudit[ée]s?\b", r"\bcontenus? (?:pour adultes?|adultes?|explicites?)\b", r"\bmodes? adultes?\b",
    r"\b(?:contenus?|sites?|films?|vidéos?|images?|photos?|versions?|chats?|chatbots?|plateformes?|"
    r"divertissements?) (?:\w+ )?pour adultes\b", r"\bvirtuel\w* pour adultes\b",
    r"\b(?:sites?|applis?|applications?|plateformes?) de rencontres?\b", r"\brencontres en ligne\b",
    r"\bmeetic\b", r"\bgrindr\b", r"(?-i:\bBumble\b)", r"\bdragu(?:er|e|ent|eurs?|euses?)\b",
    r"\bpetites? amies? (?:virtuelles?|IA|artificielles?)\b", r"\bpetits? amis? (?:virtuels?|IA)\b",
    r"\bpetite amie est une (?:IA|intelligence artificielle)\b", r"\b[ée]roti\w+", r"\bsensuel\w*",
    r"\bprostitu\w+", r"\b(?:images?|photos?|vidéos?|contenus?|deepfakes?) intimes?\b", r"\bfilms? (?-i:X)\b",
    r"\bclassée?s? (?-i:X)\b", r"\bcoquin\w*", r"\bstrip-?teas\w+", r"\bhentai\b", r"\bcamgirls?\b",
    r"\blibertin\w*", r"\b" + _NUDE_NOUNS + r" (?:\w+ )?(?:dé)?nue?s?\b", r"\bnus de\b",
    r"\b(?:tout|toute|toutes|entièrement|complètement|à moitié|retrouvée?s?|apparaî\w+|posant|poser) nue?s?\b",
    r"\bdénud\w+", r"\bdéshabill\w+", r"\bdévêt\w+",
    # Sans accents (certains flux les perdent) ; « denuded » (anglais) passe.
    r"\bdenud(?:ee|ees|ait|aient|ant|er|ent)\b", r"\bdeshabill\w+",
    # Alcool.
    # « vin » et « champagne » en minuscules ou TOUT EN CAPITALES (« Vin Diesel », la Champagne, le VIN d'une
    # voiture en anglais passent).
    r"\bbi[èe]res?\b", r"(?-i:(?<![-\w])vins?\b)", r"(?-i:\b(?:LE|LES|DU|DES|UN|AU|AUX|DE|À|SON|SES|CE|CES|BON|"
    r"GRAND|GRANDS) VINS?\b(?! DIESEL\b))", r"(?-i:\bVINS? (?:ROUGES?|BLANCS?|ROSÉS?|CHAUDS?|NATURES?|BIO)\b)",
    r"(?-i:\b(?:champagnes?|CHAMPAGNES?)\b)", r"\balcool\w*", r"\bapéro\w*",
    r"\bapéritifs?\b", r"\bivres?\b(?! de (?:joie|bonheur|fatigue|colère|rage))", r"\bivresse\b", r"\bsao[uû]le?s?\b", r"\bsoûle?s?\b", r"\bbourrée?s?\b(?! d[e'’])",
    r"\bwhisk(?:y|ies)\b", r"\bvodka\b", r"\brhums?\b", r"\bpastis\b", r"\bcidres?\b",
    r"\bcocktails?\b(?! d(?:e |['’]))", r"\bvigneron\w*", r"\bvignobles?\b", r"\bviticult\w+", r"\bœnolog\w+",
    # Une brasserie, en français, c'est d'abord un restaurant : seule la brasserie de bière est refusée.
    r"\bsommeli[eè]r\w*", r"\bmicro-?brasseries?\b",
    r"\bbrasseries? (?:artisanales?|industrielles?|de bi[èe]res?|brassicoles?|ind[ée]pendantes?|locales?)\b",
    r"\bbrasseurs?\b(?! d['’](?:affaires|idées|air)| de vent\b)", r"\bdistilleries?\b", r"\bliqueurs?\b",
    r"\bspiritueux\b", r"\bgueule de bois\b", r"\bsaké\b", r"\bcognac\b", r"\bheineken\b", r"\bpintes?\b", r"\bbeaujolais\b",
    r"\b(?:le|du|de|un|des|les|ce|son) rosés?\b",
    # « Millésime » seulement pour le vin : la presse tech dit aussi « le millésime 2026 de l'iPhone ».
    r"\bmill[ée]sim\w* (?:de |d['’]|du )?(?:bordeaux|bourgogne|champagne|vins?|crus?|rouges?|blancs?|rosés?|grands? crus?)\b",
    r"\b(?:grands?|vieux|beaux) mill[ée]simes?\b",
    # Porc.
    r"\bporcs?\b(?!-épic)", r"\bporcine?s?\b", r"\bjambons?\b", r"\blardons?\b", r"\bsaucissons?\b", r"\bsaucisses?\b",
    r"\bcharcuteries?\b", r"\bcochons?\b(?! d['’]Inde)", r"\brillettes\b", r"\bporcelets?\b", r"\btruies?\b",
    # Drogue.
    r"\bdrogu(?:e|es|é|ée|és|ées|er)\b", r"\bcannabis\b", r"\bcoca[ïi]ne\b", r"\b(?:des|de|aux|les|en) stupéfiants\b",
    r"\bhéroïne (?:saisie|pure|coupée)\b", r"\b(?:trafic|saisie|doses?|grammes?|kilos?) d['’]héroïne\b",
    r"\bde l['’]héroïne (?:saisie|cachée|vendue|trouvée)\b", r"\b(?:un|le|les|des|du|ce|son|ses) dealers?\b",
    r"\bnarcotrafi\w+", r"\bMDMA\b", r"\bLSD\b", r"\bfentanyl\b", r"\bopio[ïi]des?\b", r"\b(?:m[ée]th?)?amph[ée]tamines?\b",
    r"\bkétamine\b", r"\bhasch(?:isch|ich)?\b", r"\bhallucinogènes?\b", r"\bopium\b", r"\boverdoses?\b",
    # « La came » (avec l'article : « came » est un verbe anglais) ; le crack seulement dit comme une drogue
    # (« un crack de l'informatique », « le crack d'un jeu », « cracker un jeu » passent).
    r"\b(?:la|cette|sa|leur|ta) came\b(?! us[ée]e\b| de l['’]arbre\b| d['’](?:arbre|admission|échappement)\b)",
    r"\b(?:fumeu(?:rs?|ses?)|consommat(?:eurs?|rices?)|usag[eè]r(?:e|s|es)?|dealers?|vendeu(?:rs?|ses?)|trafic|"
    r"trafiquants?|cailloux|pipes?|salles?|sc[èe]nes?|doses?|grammes?|kilos?) (?:de|du) crack\b",
    r"\bcrack,? (?:et|ou) (?:de la |la |l['’]|du |le )?(?:coca[ïi]ne|h[ée]ro[ïi]ne|drogues?|cannabis)\b",
    r"\b(?:coca[ïi]ne|h[ée]ro[ïi]ne|drogues?|cannabis),? (?:et|ou) (?:le |du )?crack\b",
    r"\ble crack (?:inonde|envahit|ravage|fait des ravages|circule|se répand|tue)\b",
    r"\b(?:fum\w*|consomm\w*|vend\w*|deal\w*) du crack\b",
    # Astrologie, voyance.
    r"\bzodiaque\b", r"\bastra(?:l|le|ux|les)\b", r"\bvoyance\b",
    r"\b(?:une|la|sa|ma|votre|cette|les|des) voyantes?\b",
    r"\bvoyants? (?:remplac[ée]s?|virtuels?|IA|extralucides?|pr[ée]di\w+)\b", r"\bmédiums?\b", r"\bnumérolog\w+",
    r"\bcartomanc\w+", r"\bchiroman\w+", r"\blignes de (?:la|votre|sa|leur|ta) main\b", r"\bdivinat\w+",
    r"\bésotéri\w+", r"\bpr[ée]di\w+ (?:votre|ton) avenir\b",
    # Crédit à intérêt.
    r"\bcr[ée]dits? (?:à la consommation|conso|renouvelables?|revolving|immobiliers?|auto|bancaires?|personnels?|"
    r"accordés?|instantanés?|rapides?|en ligne|(?:à|a) intérêts?)\b", r"\bà crédit\b", r"\bmicro-?crédits?\b",
    r"\bpaiements? (?:fractionnés?|en (?:\d+|deux|trois|quatre|dix|plusieurs) fois)\b",
    r"\bpaye[zr] en (?:\d+|deux|trois|quatre|dix|plusieurs) fois\b", r"\bpaye[zr] plus tard\b",
    r"\b(?:\d+|trois|quatre) fois sans frais\b", r"\bprêts? sur salaire\b", r"\bavances? sur salaires?\b",
    # « Accorder un crédit », « souscrire un crédit », « rembourser son crédit » (pas « accorder du crédit à
    # une rumeur », ni le crédit d'impôt, ni les crédits d'une API ou de calcul).
    r"\b(?:accord\w*|souscri\w*|rembours\w*|obten\w*|obtient|obtenu\w*|contract\w*|décroch\w*|demand\w*) "
    r"(?:un|son|leur|votre|ton|mon|ce) cr[ée]dit\b(?! d['’]imp[ôo]ts?\b| carbone\b| de \d"
    r"| (?:de |d['’])?(?:cloud|API|Azure|AWS|Google|OpenAI|Anthropic|Claude|GPU|calcul|IA|heures?)\b| gratuits?\b"
    r"| offerts?\b)",
    r"\brachats? de cr[ée]dits?\b", r"\bmensualit[ée]s?\b",
    # Emprunter ou prêter une somme (« a emprunté 20 000 € », « lui a prêté 50 000 € », « prête de l'argent ») ;
    # « prête à » (prête à faire quelque chose) passe.
    r"\bemprunt(?:é|ée|és|ées|e|es|er|ent|ait|aient|ant|ons|ez)\b (?:[\w'’]+ ){0,3}?(?:" + _LOAN_AMOUNT
    + r"|de l['’]argent\b)",
    r"\bemprunt\w* (?:\w+ ){0,2}?(?:à|auprès d['’]une?|auprès de (?:la|sa|leur|leurs|ses|des)) banques?\b",
    r"\bpr[êe]t(?:é|ée|és|ées|e|es|er|ent|ait|aient|ant)\b(?! [àa]\b| pour\b| dès\b| (?:sa|son|ses|leurs?) (?:voix|nom|image|visage|"
    r"concours|talent|plume|traits)\b) (?:[\w'’]+ ){0,3}?(?:" + _LOAN_AMOUNT
    + r"|de l['’]argent\b)",
    # Épargne rémunérée, intérêts versés.
    # « Un compte rémunéré dès 10 000 abonnés » (un créateur payé) passe : le compte doit être bancaire.
    r"\b(?:comptes? (?:courants?|[ée]pargne|d['’][ée]pargne|bancaires?|sur livret)|livrets?|[ée]pargnes?|placements?) "
    r"r[ée]mun[ée]r[ée]e?s?\b", r"\blivrets? (?-i:A)\b", r"\blivrets? (?:d['’][ée]pargne|[àa] \d)",
    r"\bint[ée]r[êe]ts? (?:bruts?|nets?|annuels?|mensuels?|vers[ée]s?|garantis?|cumul[ée]s?)\b",
    r"\b\d+(?:[,.]\d+)? ?% d['’]int[ée]r[êe]ts\b",
    r"\b\d+(?:[,.]\d+)? ?% d['’]int[ée]r[êe]t\b(?! (?:en plus|supplémentaires?|de plus|pour|chez|du public|"
    r"des (?:internautes|utilisateurs|joueurs|fans|Français))\b)", r"\bpr[êe]ts? [àa] \d+(?:[,.]\d+)? ?%",
    r"\b(?:comptes?|livrets?|[ée]pargnes?|placements?|d[ée]p[ôo]ts?|liquidit[ée]s|fonds) (?:[\w'’-]+ ){0,2}?"
    r"r[ée]mun[ée]r[ée]e?s? [àa] \d+(?:[,.]\d+)? ?%",
    r"\br[ée]mun[ée]r[ée]e?s? [àa] \d+(?:[,.]\d+)? ?% (?:bruts?|nets?|par an|l['’]an|annuels?)",
    # « Le prêt de consoles » (à la médiathèque) passe ; « un prêt de 50 000 € », « un prêt de la banque » non.
    r"\b(?:un|le|ce|son|leur|votre|ton|des|les|ses|vos|leurs|du|nos|notre|mon|mes|aucun|chaque) pr[êe]ts?\b"
    r"(?![- ][àa]\b| (?:de|des|du)\b(?! \d| l['’]argent\b| (?:la |sa |leur |une )?banques?\b| cr[ée]dit\b| l['’][ÉEé]tat\b)"
    r"| d['’](?!argent\b|un montant\b))",
    r"\bpr[êe]ts? (?:immobiliers?|personnels?|bancaires?|[ée]tudiants?|conso|auto|[àa] la consommation|[àa] taux\b|"
    r"accord[ée]s?|(?:avec|[àa]) int[ée]r[êe]ts?)",
    # L'emprunt d'argent, pas « les emprunts de mots » ni « l'emprunt de livres ».
    r"\bemprunts? (?:bancaires?|immobiliers?|obligataires?|toxiques?|[àa] taux\b|d['’][ÉEé]tat\b|sur \d+ ans\b)",
    r"\b(?:(?:un|son|leur|cet|les|ses|leurs|nouvel|gros|grand|nos|vos|votre|notre) |l['’])emprunts?\b"
    r"(?! (?:de|des|du|au|aux|à)\b(?! \d| (?:la |sa |leur |une )?banques?\b| (?:l['’])?(?:ménages|particuliers|"
    r"entreprises|[ÉEé]tats?)\b)| d['’](?!un montant\b|[ÉEé]tat\b))",
    r"\btaux d['’]intérêts?\b", r"\bintérêts? (?:bancaires?|composés?|d['’]emprunt|du prêt|du crédit)\b",
    r"\b(?:sur)?endett\w+", r"\bklarna\b", r"\bcofidis\b", r"\bcetelem\b", r"\bsofinco\b", r"\bafterpay\b",
])

# Morts, drames, justice, police, santé grave : fermés tant que les sujets ne sont pas ouverts.
# Mots entiers : « mort » ne doit toucher ni « mortgage » ni « amortir ».
HARD_BLOCK_RE = _any([
    r"\bvotes? (?:des? (?:députés|sénateurs|électeurs|parlementaires|motions?|lois?)|au (?:parlement|sénat)|"
    r"à l['’]assemblée)\b", r"\bscrutins?\b",
    r"\bprésidente?s? (?:de la République|des [ÉE]tats-Unis|américaine?|russe|chinoise?|française?|turc|turque|"
    r"ukrainien(?:ne)?|brésilien(?:ne)?|argentine?|indien(?:ne)?|sud-coréen(?:ne)?)\b", r"\bsénat\b",
    r"\bparlement\b", r"\bdéputée?s?\b", r"\bguerres?\b", r"\bcessez-le-feu\b", r"\btuée?s?\b",
    r"\b(?:tue|tuent) (?:un|une|des|deux|trois|\d)",
    r"(?<!angle )(?<!point )(?<!temps )(?<!nature )(?<!langue )(?<!lettre )\bmorte?s?\b", r"\bdécès\b",
    r"\bdécédée?s?\b", r"\bdécèd\w+", r"\bdécéder\b", r"\b(?:a|ont) (?:perdu la vie|succombé)\b",
    r"\bposthumes?\b", r"\bcadavres?\b", r"\bdisparue?s? (?:en \d{4}|il y a|depuis)\b", r"\bnous a quittés\b",
    r"\bdéfunte?s?\b", r"\bfunérailles\b", r"\bobsèques\b", r"\benterrements?\b", r"\bfun(?:éraires?|èbres?)\b",
    r"\bmeurtres?\b", r"\bmeurtri(?:er|ère)s?\b", r"\btueries?\b", r"\bassassin(?!['’]s creed)\w*",
    r"\bpoignard\w*", r"\babattue?s? (?:par|d['’]une balle)\b", r"\bbombes?\b", r"\bséismes?\b",
    r"\btremblements? de terre\b", r"\bouragans?\b", r"\binondations?\b", r"(?<!détecteur d')(?<!détecteur d’)(?<!détecteurs d')(?<!détecteurs d’)(?<!alarme )\bincendies?\b", r"\bfeux? de forêt\b",
    r"\bvictimes?\b(?! (?:de (?:son|leur) succès|d['’]une? (?:panne|bug)|de la mode))", r"\bhôpital\b",
    r"\bhôpitaux\b", r"\bpandémies?\b", r"\bépidémies?\b", r"\bracis\w+", r"\bmusulman\w*", r"\bchrétien\w*",
    r"\bjuifs?\b", r"\bjuives?\b", r"\béglises?\b", r"\bmosquées?\b", r"\bcoran\b", r"\bviolences? policières?\b",
    r"\bémeutes?\b", r"\bmanifestants?\b", r"\binterpellée?s? par (?:la police|les gendarmes|les policiers)\b",
    r"\binculpée?s?\b", r"\bmise?s? en examen\b", r"\bgarde à vue\b", r"\bprocès\b", r"\btribuna(?:l|ux)\b",
    r"\bcondamnée?s? à\b", r"\bporte(?:nt)? plainte\b", r"\bplaintes? (?:contre|déposées?|pénales?|collectives?)\b",
    r"\bdépos\w+ plainte\b", r"\bpoursuites? (?:judiciaires?|pénales?)\b", r"\ben justice\b",
    # Police, justice, prison (« police d'écriture » et « jeu policier » restent permis).
    r"(?<!jeu )(?<!roman )(?<!film )(?<!série )\bpolic(?:e|ier|ière|iers|ières)\b"
    r"(?! (?:d['’]écriture|de caractères?|d['’]assurance))",
    r"\bgendarm(?:erie|es)\b", r"\bgendarme\b(?! d(?:e |es |u ))", r"\bprisons?\b(?! (?:break|architect)\b)", r"\bemprisonn\w+",
    r"\bincarcér\w+", r"\barrestations?\b",
    r"\b(?:hommes?|femmes?|adolescente?s?|suspecte?s?|individus?|étudiante?s?|jeunes?) (?:a été |ont été )?arrêtée?s?\b",
    r"\b(?:il|elle|ils|elles|qui) (?:a|ont|avait|aurait) été arrêtée?s?\b",
    r"\barrêtée?s? (?:par la police|par les gendarmes|pour (?:avoir|une|un|des)|à (?:son domicile|l['’]aéroport))",
    # Morts et drames, sous toutes leurs formes.
    r"\bmortel(?:le)?s?\b", r"\bmeur(?:t|ent)\b(?! (?:d['’]envie|de rire|d['’]ennui))",
    r"\bmourir\b(?! (?:d['’]envie|de rire|d['’]ennui))", r"\btueu(?:r|rs|se|ses)\b(?! d[e'’])",
    r"(?<!n'a été )(?<!n’a été )(?<!aucun )(?<!aucune )\bblessée?s?\b", r"\bbless(?:e|ent|ures?)\b",
    r"(?<!à la )(?<!film )(?<!films )\bcatastrophes?\b", r"\bnaufrages?\b",
    # Les mêmes mots écrits sans accent, et ce qui manquait.
    r"\bdeces\b", r"\bdeced\w+", r"\bseismes?\b", r"\bproces\b", r"\bepidemies?\b", r"\bhopital\b", r"\bhopitaux\b",
    r"\bhomicides?\b", r"\bcyclones?\b", r"\btyphons?\b", r"\bcrash(?:s|es)? (?:d['’]avions?|aériens?)\b",
    r"\bcimetières?\b", r"\bnoyades?\b", r"\bnoyée?s?\b", r"\bdeuils?\b", r"\bveu(?:f|fs|ve|ves)\b",
    r"\b(?:un|une|aux|ses|nos|leurs|d['’]une?) disparue?s?\b", r"\btuent\b(?! le (?:temps|game|jeu|suspense))",
    r"\b(?:un|une|le|la|les|des|du|ce|cette) juges?\b", r"\b(?:a|ont|avait|aurait) été interpellée?s?\b",
    r"\binterpellations?\b", r"\binculp\w+", r"\bactions? collectives?\b", r"\brecours collectifs?\b",
    r"\botages?\b", r"\bforces de l['’]ordre\b", r"\bcommissariats?\b",
])

MILITARY_RE = _any([
    r"\bmilitaires?\b", r"\bnavires? de guerre\b", r"\bavions? de chasse\b", r"\bporte-avions\b",
    r"\b(?:avions?|chars?|hélicoptères?|véhicules?) de combat\b", r"\b(?:l['’]armée|les armées)\b(?! de\b)",
    r"\b(?:son|leur|une|cette) armée\b(?! de\b)", r"\bforces armées\b", r"\btroupes\b(?! de théâtre)",
    r"\barmée (?:américaine|russe|chinoise|ukrainienne|israélienne|française|britannique|allemande|indienne|"
    r"iranienne|japonaise|turque|de terre|de l['’]air)\b", r"(?-i:\bArmée\b)(?! d(?:e |es |u |['’]))",
    r"\bconflits? armés?\b", r"\bpistolets?\b(?! (?:à (?:colle|peinture|eau|air|impulsion)|de (?:massage|recharge|peinture)))",
    r"\b(?:un|des|les|le|ce|ces) blindés?\b", r"\bvéhicules? blindés?\b",
    r"\bsous-marins? (?:nucléaires?|militaires?|d['’]attaque|de guerre)\b", r"\bréarm\w+",
    r"\bsoldats?\b", r"\bchamps? de bataille\b", r"\bartillerie\b", r"\bogives?\b", r"\btorpilles?\b",
    r"\bpentagone\b", r"\botan\b", r"\bminist(?:ère|re) (?:des armées|de la défense)\b", r"\bdéfense nationale\b",
    r"\b(?:industries?|industriels?|groupes?|géants?|entreprises?|start-?ups?|contrats?|secteur) de (?:la )?défense\b",
    r"\barmes\b(?! secrètes\b)", r"\barmement\w*",
    r"\barmes? (?:nucléaires?|à feu|autonomes?|chimiques?|biologiques?|de guerre|de poing|de service|de destruction|"
    r"imprimées?|artisanales?|létales?|blanches?|automatiques?)\b",
    r"\bfusils?\b", r"\bmitrailleuses?\b", r"\bchars? d['’]assaut\b", r"\bfrappes? (?:aériennes?|de drones?)\b",
    r"\bbombardiers?\b", r"\bbombard\w+", r"\b(?:drones?|robots?) (?:armés?(?! d[e'’])|kamikazes?|de combat)\b",
])

TECH_JARGON_RE = _any([
    r"\bmodèles? de (?:langage|langue|fondation|raisonnement)\b", r"\bapprentissage (?:automatique|profond)\b",
    r"\bréseaux? (?:de neurones|neurona(?:l|ux))\b", r"\bjeux? de données\b", r"\bfenêtres? de contexte\b",
    r"\bagentiques?\b", r"\bagents? (?:d['’])?IA\b", r"\bcas d['’]usage\b", r"\bétat de l['’]art\b",
    r"\bIA génératives?\b", r"\bintelligences? artificielles? génératives?\b", r"\bingénierie de prompts?\b",
    r"\binférences?\b", r"\bmilliards de paramètres\b",
])

# Formules de pub ou de machine — et celles des vendeurs de « méthodes » : le compte montre
# comment de vraies personnes gagnent de l'argent avec l'IA, il ne promet rien à personne.
# Une promesse a toujours un objet d'argent : « vous pouvez gagner du temps », « vous gagnez 2 heures »
# ou « le robot soulève 50 kilos sans effort » ne sont pas des promesses de gain.
_EARN = r"(?:gagner|toucher|empocher|encaisser|vous faire|te faire|se faire)"
_MONEY = r"(?:" + _CUR + r"|argent|autant|gros\b|la même chose|votre vie|ta vie|sa vie)"
# Une promesse faite au lecteur se reconnaît à son objet d'argent, juste après le verbe : « gagner de la
# place », « gagner deux heures », « gagner contre l'IA », « il va vous rapporter la balle » ou « vous
# aurez des commandes vocales » ne promettent rien.
_SUM = r"\d[\d \u00a0\u202f.,]*(?:k ?)?" + _CUR                 # « 3 000 € », « 1 000 euros »
_PAYOFF = (r"(?:" + _SUM + r"|(?:de l['’]|plus d['’]|beaucoup d['’])argent\b|(?:votre|sa|ta) vie\b"
           r"|(?:un |une |des )?(?:bon |joli |petit |vrai )?compléments?(?: de revenus?)?\b(?! alimentaires?| d['’]info)|gros\b"
           r"|pas mal\b(?! d)|pas mal d['’](?:argent|euros)\b|beaucoup(?= ?[.!?…]|$)|des clients\b"
           r"|(?:des |plusieurs )?(?:dizaines|centaines|milliers|millions) d['’](?:euros|dollars)\b"
           r"|(?:un |une |des )?(?:second |deuxième |vrai |petit |bon )?(?:salaire|revenus?)"
           r"(?: complémentaires?| supplémentaires?| mensuels?| chaque mois)?\b"
           r"|de quoi (?:payer|vivre|arrondir)\b"
           r"|(?:vos|tes) premi(?:er|ère)s (?:euros|dollars|clients|ventes|revenus|commandes)\b"
           r"|(?:votre|ton) premier (?:euro|dollar|client|salaire)\b)")
_SOFT = r"(?:(?:bien|vite|vraiment|facilement|rapidement|jusqu['’]à|plus de|environ|au moins) ){0,2}"
# Le verbe de la promesse, dit au lecteur : « gagner », « vous gagniez », « faites-vous », « vous rapporter ».
# Jamais « toucher » seul : « ça va toucher votre vie », « cette histoire va vous toucher beaucoup ».
_EARN_YOU = r"(?:gagn(?:er|ez|iez|eriez|erez)|vous faire|faites-vous|te faire|vous rapporter|empocher)"
# « toucher » ne promet de l'argent qu'avec un montant ou un salaire juste après.
_TOUCH_PAYOFF = (r"touch(?:er|ez) " + _SOFT + r"(?:" + _SUM + r"|(?:de l['’]|plus d['’]|beaucoup d['’])argent\b"
                 r"|(?:un |des )?(?:second |deuxième )?(?:salaire|revenus?)\b"
                 r"|(?:des |plusieurs )?(?:dizaines|centaines|milliers|millions) d['’](?:euros|dollars)\b)")
HYPE_RE = _any([
    r"\br[ée]volutionn\w+", r"\b(?:vraie|véritable|petite) révolution\b", r"\bchang\w+ la donne\b",
    r"\b(?:ça|cela) change tout\b", r"\btout va changer\b", r"\baccrochez-vous\b", r"\btenez-vous bien\b",
    r"\b(?:le futur|l['’]avenir) est (?:déjà )?là\b", r"(?<!les )(?<!des )(?<!ses )(?<!ces )\bplongeons\b", r"\bdans le monde d['’]aujourd['’]hui\b",
    r"\bincroyable mais vrai\b", r"\bvous n['’]allez pas en croire vos yeux\b", r"\bà couper le souffle\b",
    r"\bargent facile(?:ment)?\b", r"\bfacilement gagné\b", r"\brevenus? passifs?\b", r"\bdevenez riches?\b",
    r"\b(?:pour|comment|peut|pouvez|allez|voulez|rêvez de) devenir (?:riches?|millionnaires?|rentiers?)\b",
    _START + r"devenir (?:riches?|millionnaires?|rentiers?)\b", r"\bdevenez (?:millionnaires?|rentiers?)\b",
    r"\b(?:méthodes?|astuces?|techniques?|recettes?|formules?) secrètes?\b",
    r"\ble secret pour (?:gagner|réussir|devenir)\b", r"\b(?:liberté|indépendance) financière\b",
    # Une promesse faite au lecteur, sous toutes ses formes.
    r"\b(?:vous|on|tu|chacun|tout le monde|n['’]importe qui) (?:aussi,? )?(?:vous )?(?:peu[tx]|pouvez|pourrez|pourriez|"
    r"allez|vas|va|pourra|pourrait) (?:[\w'’-]+ ){0,3}" + _EARN + r"\b[^.?!\n]{0,40}" + _MONEY,
    r"\bil est possible de " + _EARN + r"\b[^.?!\n]{0,40}" + _MONEY,
    r"\bvous (?:gagnerez|toucherez|empocherez|encaisserez)\b", r"\btu (?:gagneras|toucheras)\b",
    r"\bvous rapporter\w+\b[^.?!\n]{0,15}(?:\d|gros\b)", r"\b(?:gagner|toucher) autant\b",
    r"\bvous le pouvez aussi\b",
    r"\bvous aussi\b[^.?!\n]{0,40}\b" + _EARN_YOU + r" " + _SOFT + _PAYOFF,
    r"\bvous aussi\b[^.?!\n]{0,40}\b" + _TOUCH_PAYOFF,
    r"\bgagner (?:de l['’]argent|sa vie|votre vie|un salaire|des revenus)\b[^.?!\n]{0,40}\bvous aussi\b",
    r"\bvous (?:aussi,? )?(?:pourriez|pourrez)(?:,? vous aussi,?| aussi,?)? gagner " + _SOFT + _PAYOFF,
    r"\b(?:ça|cela|ceci|il|elle|qui) (?:peut|pourrait|va|devrait) " + _SOFT + r"vous rapporter " + _SOFT + _PAYOFF,
    r"\b(?:ça|cela) (?:peut|pourrait|va|devrait) " + _SOFT + r"vous rapporter(?= ?[.!?…]|$)",
    # « en vivre » promet un revenu seulement en fin de phrase : « vous pourrez en vivre l'ambiance » non.
    r"\bvous (?:aussi,? )?(?:pouvez|pourriez|pourrez)(?:,? vous aussi,?| aussi,?)? en vivre(?= ?[.!?…,;]|$)",
    r"\b(?:vous aussi|lancez-vous)\b[^.?!\n]{0,40}\b(?:ça|cela) (?:peut|pourrait) (?:bien |vraiment )?rapporter"
    r"(?= ?[.!?…]|$| " + _SOFT + _PAYOFF + r")",
    r"\brapporter gros\b",
    r"\bvous aurez (?:vos premi(?:er|ère)s (?:clients|ventes|revenus|euros|dollars|commandes)|des clients"
    r"|votre premier (?:client|euro|dollar|salaire))\b",
    r"\bgagnez (?:de l['’]argent|votre vie|des (?:euros|dollars)|plus d['’]argent)\b",
    r"\b(?:gagnez|touchez|empochez|encaissez) (?:jusqu['’]à |plus de |environ )?\d[^.?!\n]{0,25}" + _CUR,
    _START + r"(?:gagne|touche|empoche|encaisse) (?:jusqu['’]à |plus de )?\d[^.?!\n]{0,25}" + _CUR,
    _START + r"(?:voici )?(?:comment |pour )?(?:gagner|toucher|empocher) (?:jusqu['’]à |plus de )?\d[^.?!\n]{0,25}" + _CUR,
    r"\bcomment (?:gagner|toucher|se faire) [^.?!\n]{0,30}(?:" + _CUR + r"|argent)",
    _START + r"jusqu['’]à \d[^.?!\n]{0,20}" + _CUR + r" par (?:mois|jour|semaine|an)\b",
    r"\bgagner (?:de l['’]argent|sa vie|plus) (?:facilement|rapidement|sans rien faire)\b",
    r"\bfacilement (?:de l['’]argent|\d[\d \u00a0\u202f.,]*" + _CUR + r")",
    _CUR + r" par (?:mois|jour|semaine|an)[^.?!\n]{0,15}\b(?:garantis?|assurés?)\b",
    _CUR + r" (?:garantis?|assurés?)\b", _CUR + r"[^.?!\n]{0,30}\bvous attend(?:ent)?\b",
    _CUR + r"[^.?!\n]{0,30}à la portée de (?:tous|tout le monde|n['’]importe qui)\b", _CUR + r" en quelques clics\b",
    r"\b(?:revenus?|gains?|compléments? de revenus?) (?:garantis?|assurés?|automatiques?)\b",
    r"\brésultats? garantis?\b",
    r"\bgarantie? (?:de gains?|de revenus?)\b", r"\brentes? à vie\b", r"\brentable à coup sûr\b",
    # « Avec ce jeu, n'importe qui peut gagner » parle d'une partie, pas d'argent.
    r"\bn['’]importe qui peut (?:gagner " + _SOFT + _PAYOFF + r"|en vivre(?= ?[.!?…,;]|$))",
    r"\btout le monde peut en vivre(?= ?[.!?…,;]|$)",
    r"\b(?:rapporte|gagne)[^.?!\n]{0,40}à (?:tout le monde|n['’]importe qui)\b",
    r"\b(?:gagn\w+|touch\w+|revenus?|argent|" + _CUR + r")[^.?!\n]{0,60}\bsans (?:aucun |le moindre )?efforts?\b",
    r"\bsans (?:aucun |le moindre )?efforts?\b[^.?!\n]{0,60}(?:gagn\w+|revenus?|argent|" + _CUR + r")",
    r"\b(?:gagn\w+|revenus?|argent|" + _CUR + r")[^.?!\n]{0,60}\bsans (?:rien faire|travailler)\b",
    r"\bvive?z[^.?!\n]{0,40}sans travailler\b", r"\bvous rendre riches?\b", r"\bte rendre riche\b",
    r"\bfaites fortune\b", r"\b(?:pour|comment|pouvez|allez) faire fortune\b",
    r"\b(?:doublez|triplez|multipliez|boostez|augmentez) (?:vos|tes) (?:revenus|gains|ventes)\b",
    r"\b(?:arrondi\w+|boucl\w+) (?:vos|tes) fins de mois\b", r"\bfaites comme (?:lui|elle|eux)\b",
    r"\bcopiez (?:sa|leur) méthode\b", r"\binvestissez\b", r"\bplacez votre argent\b",
    r"\bquittez votre (?:travail|job|emploi|patron)\b",
    # Le vocabulaire des vendeurs de formations.
    r"\b(?:ma|notre) formation\b", r"\binscrivez-vous\b", r"\bplaces limitées\b",
    r"\blien (?:en|dans (?:la|ma)) bio\b", r"\bencaissez\b", r"\blancez votre business\b",
])
HYPE_CAPS_RE = re.compile(r"\b(?:ALERTE(?: INFO)?|URGENT|FLASH|DERNI[ÈE]RE MINUTE|EXCLUSIF)\b|(?:^|\n)\s*INFO\s?:"
                          r"|(?:^|\n)\s*(?i:alerte info)\b")

# Les médias français que le bot lit ou peut citer malgré lui (voir filters.NEWS_OUTLETS).
NEWS_OUTLETS = (
    "Numerama", "Frandroid", "01net", "Les Numériques", "Clubic", "Journal du Geek", "Presse-citron",
    "Siècle Digital", "Blog du Modérateur", "BDM", "Le Monde", "Le Figaro", "Les Échos", "Les Echos",
    "Libération", "BFM", "BFMTV", "BFM Tech", "franceinfo", "Franceinfo", "France Info", "L'Usine Digitale",
    "L'Usine Nouvelle", "Korben", "Le Parisien", "20 Minutes", "Ouest-France", "Maddyness", "L'ADN",
    "Futura Sciences", "Sciences et Avenir", "Phonandroid", "iGeneration", "MacGeneration", "Le Point",
    "L'Express", "TF1", "France Inter", "Radio France", "RTL", "Europe 1", "Le Huffington Post", "HuffPost",
    "Le HuffPost", "Konbini", "Usbek & Rica", "Les Échos Start", "La Tribune", "ZDNet France", "Journal du Net",
    "JDN", "Gamekult", "Jeuxvideo.com", "Radio-Canada", "RTBF", "RTS", "LCI", "CNews", "France 24", "Mediapart",
    "L'Obs", "Télérama", "Courrier international",
    # Flux ajoutés le 21/12/2026.
    "TF1 Info", "BFM Conso", "BFM Auto", "Midi Libre", "CommentCaMarche", "Comment Ça Marche", "KultureGeek",
    "Génération NT", "Tom's Guide France", "Neozone", "Automobile Propre", "Futura", "ActuGaming", "Gameblog",
    "La Dépêche", "Sud Ouest", "La Voix du Nord", "Nice-Matin", "Le Dauphiné libéré", "Actu.fr",
    "La Dépêche du Midi", "Ouest France", "BFM TV",
)
# Des noms qui sont aussi des mots de tous les jours : reconnus seulement juste après « selon »,
# « d'après », « a confié à »… jamais comme sujet d'une phrase.
OUTLETS_AFTER_ONLY = ("Fortune", "Capital", "Challenges", "Le Temps", "Le Soir", "Marianne", "JV", "Slate", "Next")
# Des chaînes, des radios et des journaux dont on parle aussi pour eux-mêmes (« la jurée du Meilleur Pâtissier
# sur M6 », « Canal+ augmente ses prix ») : même règle. Ils passaient, même après « selon » (revue du 22/12/2026).
# Pas l'UFC-Que Choisir ni 60 Millions de consommateurs : ce sont eux qui font l'enquête, ils restent nommés.
CHANNELS = ("RMC", "RMC Conso", "RMC Sport", "France 2", "France 3", "France 5", "France Bleu", "France Culture",
            "France Télévisions", "M6", "Arte", "Canal+", "TMC", "L'Équipe", "L'Equipe", "L'Humanité", "La Croix",
            "Le Télégramme", "Le Progrès", "Le Journal du Dimanche", "Le JDD", "JDD", "Paris Match", "Public Sénat",
            "LCP", "L'Indépendant", "Télé 7 Jours", "Télé-Loisirs", "Brut")
# Les antennes où l'on vient parler : « a annoncé le ministre sur Franceinfo ».
STATIONS = ("franceinfo", "Franceinfo", "France Info", "France Inter", "France Culture", "France Bleu", "RTL", "RMC",
            "Europe 1", "BFM", "BFMTV", "LCI", "CNews", "Public Sénat", "LCP", "Radio France")
# « L'ADN révèle… » (la molécule), « L'IGN a testé… » (l'institut), « Le Parisien explique sa méthode »
# (un habitant de Paris) : suivis d'un verbe, ces noms ne désignent le média que devant « que ».
OUTLETS_ALSO_WORDS = ("L'ADN", "IGN", "Le Parisien")
# Entre « selon » et le nom : « le site The Verge », « nos confrères de Numerama », « les informations de ».
OUTLET_KIND = (r"(?:(?:le|la|les|l['’]|un|une|ce|cette|nos confrères (?:de|du|des|d['’])|"
               r"(?:les|des|une) (?:informations?|révélations?|chiffres) (?:de|du|des|d['’])) ?)?"
               r"(?:(?:site|média|magazine|journal|quotidien|hebdomadaire|agence|chaîne|radio|blog)(?: [a-zà-ÿ]+){0,2} )?")
_OF = r"(?:de |d['’]|(?=du |des |au |aux ))"
OUTLET_BEFORE = (r"selon|d['’]après|rapporte|rapportent|révèle|révèlent|indique|indiquent|affirme|affirment|écrit|"
                 r"écrivent|explique|expliquent|relaie|relaient|raconte|racontent|note|notent|souligne|soulignent|"
                 r"précise|précisent|confirme|confirment|détaille|rappelle|sources? ?:|(?:lue?s?|vue?s?|parue?s?) "
                 r"(?:dans|sur|chez)|au micro (?:de|du|des|d['’])|"
                 r"(?:repérée?s?|citée?s?|interrogée?s?|relayée?s?|révélée?s?|consultée?s?|contactée?s?|rapportée?s?) par|"
                 r"dans les colonnes(?: de)?|l['’]information vient (?:de|du|des|d['’])|"
                 r"(?:un|une|l['’]|le|la|les|ce|cette|des) ?(?:article|enquête|test|tests|reportage|interview|vidéo|"
                 r"analyse|rapport|podcast|informations?|infos?|dépêche|scoop|papier|journalistes?|rédaction)s? " + _OF + r"|"
                 r"à en croire|comme l['’](?:a révélé|explique|a rapporté|écrit)")
# « a dit le ministre à Franceinfo », « a annoncé hier le patron d'Orange sur RTL » : quand, puis qui parle, entre
# le verbe et le média. Jamais au-delà d'une virgule ni d'un point, et six mots au plus.
OUTLET_WHEN = (r"(?:\s+(?:hier|aujourd['’]hui|ce matin|ce soir|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"
               r"(?:\s+(?:matin|soir))?)?")
OUTLET_SPEAKER = (r"(?:\s+(?:l['’]|(?:le|la|les|un|une|son|sa|ses|leur|leurs)\s+)?[\w'’&-]+(?:\s+[\w'’&-]+){0,5}?)?")
# « Invité de BFMTV », « sur le plateau de TF1 », « à l'antenne de RTL », « dans la matinale de France Inter ».
OUTLET_GUEST = (r"(?:invitée?s? (?:de|du|des|d['’]|sur|dans|au|à)|"
                r"(?:sur le plateau|à l['’]antenne|dans la matinale|dans le journal|au journal|dans l['’]émission|"
                r"au 20 heures|au 13 heures|au jt|dans le jt|au micro) (?:de|du|des|d['’]))")
OUTLET_SAY = (r"(?:dit|déclar\w+|confi\w+|racont\w+|expliqu\w+|affirm\w+|assur\w+|indiqu\w+|précis\w+|répond\w*)"
              r"(?:-t-(?:il|elle|on)|-(?:il|elle|on|ils|elles))?")
OUTLET_TELL = r"(?:" + OUTLET_SAY + r"|annonc\w+|confirm\w+)"
OUTLET_VERBS = (r"rapporte|rapportent|a rapporté|révèle|révèlent|a révélé|ont révélé|affirme|affirment|a affirmé|"
                r"indique|indiquent|a indiqué|écrit|écrivent|a écrit|explique|expliquent|a expliqué|a testé|ont testé|"
                r"a pu (?:consulter|tester|voir|essayer|lire)|a repéré|a constaté|a appris|raconte|racontent|a raconté|"
                r"a mené l['’]enquête|a enquêté|confirme|a confirmé|précise|souligne|a publié|s['’]est procurée?s?")
NO_NAME_RE = re.compile(
    r"(?<![\w-])(?i:(?:selon|d['’]après) (?:un|une|des|la|les|plusieurs|certains) (?:article|articles|médias?|presse|"
    r"journal|journaux|sites?|blogs?)(?! (?:de vente|officiels?|de bord|intime|marchands?|d['’]annonces|web d|"
    r"internet d|de rencontres?))|"
    r"(?:selon|d['’]après) (?:le|ce|l['’]) ?(?:site|journal|quotidien|magazine|média|article|journaliste)"
    r"(?! (?:officiel|web d|internet d|de |du |des |d['’]))|(?:selon|d['’]après) un journaliste|"
    r"la presse (?:[a-zà-ÿ]+ )?(?:rapporte|affirme|révèle|parle)|"
    r"(?:plusieurs|des|les|certains) médias (?:[a-zà-ÿ]+ )?(?:rapportent|affirment|révèlent|indiquent)|"
    r"(?:selon|d['’]après) la presse)(?![\w-])")
