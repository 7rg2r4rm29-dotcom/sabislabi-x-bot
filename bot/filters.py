"""Garde-fous éditoriaux appliqués à TOUT texte avant de te le proposer.

Repris de la v1 (ligne éditoriale d'octobre 2026) : zéro crypto/NFT, zéro
politique/drames, rien de contraire à la foi du propriétaire, pas de jargon,
pas de chiffres empilés, pas de copie d'une source, pas de fuite JSON.
Novembre 2026 : le compte parle au grand public — `find_tech_jargon` refuse le
vocabulaire de spécialiste (LLM, API, benchmark, open-source…) dans les posts.
Nouveau en v2 : pas de lien (0,20 $ le post via l'API au lieu de 0,015 $ ; l'algorithme,
lui, ne pénalise plus les liens), et
longueur pondérée comme X la compte.
"""
from __future__ import annotations

import json
import logging
import re
import unicodedata

from . import french

log = logging.getLogger("xbot.filters")

MAX_WEIGHTED = 280

# ---------------------------------------------------------------------------
# Similarité (anti-plagiat / anti-répétition)
# ---------------------------------------------------------------------------
def _normalize_words(s: str) -> set[str]:
    # Lettres accentuées comprises : « généré » est un mot, pas trois morceaux.
    return set(re.findall(r"[a-z0-9à-öø-ÿœ]+", (s or "").lower()))


# Petits mots du français (articles, pronoms, prépositions, liaisons, « est », « a »…) : n'importe
# quel texte français les partage avec n'importe quelle source. Comptés, ils faisaient refuser
# comme « trop proche d'une source » un post récrit qui ne reprenait que les noms clés (vidéo du
# 12/12/2026 refusée trois fois sur six). « l'appli » donne « l » et « appli » : les élisions y sont.
_FR_FUNCTION_WORDS = frozenset("""
le la les l un une des de du d et ou mais donc ni car est sont a ont été être
pour dans sur avec au aux ce cet cette ces c ça qui que qu quoi dont où ne n pas plus
vous votre vos nous notre nos je j tu te t me m se s son sa ses leur leurs
il ils elle elles on lui y en à si
""".split())


def is_too_similar(candidate: str, sources: list[str], threshold: float = 0.7,
                   french_text: bool = False) -> bool:
    """Part des mots du texte déjà présents dans une source. `french_text` : les petits mots
    du français que la source partage avec le texte ne comptent pas ; ceux qu'elle n'a pas
    (une source en anglais) comptent encore, sinon un post fait de noms et de chiffres repris
    d'un article anglais devenait « trop proche »."""
    cand = _normalize_words(candidate)
    if len(cand - _FR_FUNCTION_WORDS if french_text else cand) < 3:
        return False
    for src in sources:
        sw = _normalize_words(src)
        mine = cand
        if french_text:
            mine = cand - (_FR_FUNCTION_WORDS & sw)
            sw = sw - _FR_FUNCTION_WORDS
        if sw and mine and len(mine & sw) / len(mine) > threshold:
            return True
    return False


# ---------------------------------------------------------------------------
# Nettoyage
# ---------------------------------------------------------------------------
def clean_output(raw: str) -> str:
    """Guillemets englobants, hashtags, @mentions, tirets longs, espaces. Garde les
    sauts de ligne."""
    t = (raw or "").strip()
    t = re.sub(r"^(here'?s (the |a |your )?(post|reply|tweet)\s*:?\s*|(post|reply|tweet)\s*:\s*)", "", t,
               flags=re.I).strip()
    # Guillemets qui entourent TOUT le texte (une seule paire), jamais deux citations.
    for q_open, q_close in (('"', '"'), ("'", "'"), ("`", "`"), ("“", "”"), ("‘", "’")):
        inner = t[1:-1]
        if (len(t) > 2 and t.startswith(q_open) and t.endswith(q_close)
                and q_open not in inner and q_close not in inner):
            t = inner.strip()
    t = re.sub(r"(?<![\w&])#(?=\w*[^\W\d_])\w+", "", t)   # #AI oui, « #1 » non (pas un hashtag)
    t = re.sub(r"(?<![\w.])@\w+", "", t)
    t = re.sub(r"(?<=\d) ?[–—] ?(?=\d)", "-", t)        # 2–3, 2 – 3 → 2-3
    t = re.sub(r"(?<![\w.])[–—](?=\d)", "-", t)         # –5°C : un signe moins
    t = re.sub(r"[ \t]*[—–][ \t]*(?=\S)", ", ", t)      # tiret long → virgule
    t = re.sub(r"[ \t]*[—–][ \t]*$", "", t, flags=re.M)  # en fin de ligne : rien
    t = re.sub(r"^, ", "", t, flags=re.M)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t


# « 1/ », « 2/7 », « 3. », « 4) », « 5/7: » en tête de tweet — suivis d'un espace.
_THREAD_NUMBER_RE = re.compile(r"^\s*(\d{1,2})\s*(?:/\s*(\d{1,2})|[/.)])(?=\s|$|\s*[-–:])\s*[-–:]?\s*")


def strip_thread_numbering(t: str, position: int | None = None) -> str:
    """Retire la numérotation d'un tweet de thread (« 1/ », « 2/7 », « 3. », « 4) »),
    jamais un chiffre du texte : « 2.5 million homes », « 24/7, it never sleeps » restent.
    Une fraction (« 2/3 of people ») reste aussi : « n/m » n'est une numérotation que si
    m ≥ n, que la suite n'est pas « of … » et, avec `position` (rang du tweet), que n
    est ce rang."""
    t = t or ""
    m = _THREAD_NUMBER_RE.match(t)
    if m:
        n, total, rest = int(m.group(1)), m.group(2), t[m.end():]
        fraction = total is not None and (int(total) < n or rest[:3].lower() == "of "
                                           or (position is not None and n != position))
        if not fraction:
            t = rest
    return t.strip()


# ---------------------------------------------------------------------------
# Jargon / chiffres
# ---------------------------------------------------------------------------
_JARGON_PATTERNS = [
    r"\bopen interest\b", r"\bfunding rates?\b", r"\bliquidity cascades?\b",
    r"\bliquidation heat ?maps?\b", r"\bdominance thesis\b", r"\border ?books?\b", r"\bperps?\b",
    r"\bperpetuals?\b", r"\bbasis trade\b", r"\bon-?chain flows?\b", r"\brealized cap\b",
    r"\bMVRV\b", r"\bSOPR\b", r"\bTVL\b", r"\bMEV\b", r"\brollups?\b",
]
_JARGON_RE = re.compile("|".join(_JARGON_PATTERNS), re.I)


def find_jargon(text: str) -> str | None:
    m = _JARGON_RE.search(text or "")
    return m.group(0) if m else None


# Vocabulaire de spécialiste, incompréhensible pour M. et Mme Tout-le-monde.
# Sigles : casse exacte (« RAG » oui, « rag » non). Mots : casse indifférente.
# Volontairement absents, car ils ont un sens courant : model, agent, chip,
# prompt, developer (la relecture par Claude s'en charge selon le contexte).
_TECH_ACRONYMS_RE = re.compile(
    r"\b(?:LLMs?|APIs?|SDKs?|RAG|GPUs?|CLI|MCP|SOTA|AGI|ASI|NLP|IDE|OSS(?! 117)|SaaS|B2B|KPIs?|ROI)\b")
_TECH_WORDS_RE = re.compile("|".join([
    r"\bbenchmarks?\b", r"\bbenchmarked\b", r"\bopen[- ]source\b", r"\bopen[- ]weights?\b",
    r"\bfine[- ]?tun\w*", r"\bmulti[- ]?modal\w*", r"\bcontext windows?\b", r"\binference\b",
    r"\btokens?\b", r"\bparameters?\b", r"\bdatasets?\b", r"\bagentic\b", r"\bAI agents?\b",
    r"\bprompt engineering\b", r"\bembeddings?\b", r"\blatency\b", r"\bworkflows?\b",
    r"\buse[- ]cases?\b", r"\bleverag\w*", r"\bhallucinat\w*", r"\bneural net\w*",
    r"\bmachine learning\b", r"\bdeep learning\b", r"\blarge language models?\b",
    r"\blanguage models?\b", r"\bfoundation models?\b", r"\bfrontier models?\b",
    r"\breasoning models?\b", r"\bquantiz\w*", r"\bself[- ]host\w*", r"\bcodebases?\b",
    r"\brepositor(?:y|ies)\b", r"\bpull requests?\b", r"\bend[- ]to[- ]end\b", r"\bscalab\w*",
    r"\bsynerg\w*", r"\bstate[- ]of[- ]the[- ]art\b", r"\bgenerative AI\b", r"\bgen ?AI\b",
]), re.I)


def find_tech_jargon(text: str) -> str | None:
    """Premier mot de jargon tech trouvé dans un texte destiné au grand public."""
    text = _nfc(text)
    m = _TECH_ACRONYMS_RE.search(text) or _TECH_WORDS_RE.search(text) or french.TECH_JARGON_RE.search(text)
    return m.group(0) if m else None


# Formules toutes faites qui sentent la pub ou la machine : un lecteur les repère, et un
# texte qu'on croit écrit par une machine est moins cru et moins partagé.
_HYPE_RE = re.compile("|".join([
    r"\bgame[- ]?chang\w+", r"\bmind[- ]?blow\w+", r"\bjaw[- ]?dropping\b", r"\bground[- ]?breaking\b",
    r"\bcutting[- ]edge\b", r"\brevolutioni[sz]\w+", r"\brevolutionary\b", r"\blet that sink in\b",
    r"\bbuckle up\b", r"\bthe future is here\b", r"\b(?:this )?changes everything\b",
    r"\bthis is (?:insane|huge)\b", r"\bdelv(?:e|es|ed|ing)\b", r"\btapestry\b", r"\ba testament to\b",
    r"\bunleash\w*", r"\bsupercharg\w+", r"\bin today'?s (?:fast[- ]paced )?world\b",
]), re.I)
_HYPE_CAPS_RE = re.compile(r"\b(?:BREAKING|JUST IN|RIP)\b")     # en capitales seulement


def find_hype(text: str) -> str | None:
    """Première formule toute faite trouvée (« game changer », « BREAKING »…)."""
    text = _nfc(text)
    m = (_HYPE_RE.search(text) or _HYPE_CAPS_RE.search(text)
         or french.HYPE_RE.search(text) or french.HYPE_CAPS_RE.search(text))
    return m.group(0).strip() if m else None


def too_many_numbers(text: str, max_numbers: int = 1) -> bool:
    nums = re.findall(r"(?<![:\w])\$?\d[\d,.]*\s*[kKmMbB%]?(?![:\w])", text or "")
    big = [n for n in nums if re.search(r"[kKmMbB%$]|\d{3,}", n)]
    return len(big) > max_numbers


# ---------------------------------------------------------------------------
# Ligne éditoriale : crypto, sujets sensibles, foi
# ---------------------------------------------------------------------------
_CRYPTO_RE = re.compile("|".join([
    r"\bnfts?\b", r"\bcrypto(?!graph)\w*", r"\bbitcoin\w*", r"\bbtc\b", r"\bethereum\b", r"\beth\b",
    r"\bsolana\b", r"\bmeme ?coins?\b", r"\baltcoins?\b", r"\bshitcoins?\b", r"\bstablecoins?\b",
    r"\bweb ?3\b", r"\bdefi\b", r"\bblockchains?\b", r"\bon-?chain\b", r"\bairdrops?\b", r"\bdegens?\b",
    r"\bwagmi\b", r"\bngmi\b", r"\bhodl\w*", r"\brug ?pulls?\b", r"\b(?:got|get|gets|been|getting) rugged\b", r"\brugged (?:us|me|them|again)\b", r"\bopensea\b",
    r"\bbinance\b", r"\bcoinbase\b", r"\bmetamask\b", r"\bdogecoin\b", r"\bsatoshi\b", r"\busdt\b",
    r"\busdc\b", r"\bjpegs\b", r"\bfloor prices?\b", r"\bseed phrase\b", r"\bfrens\b", r"\bser\b",
    r"\banon\b", r"\blfg\b", r"\brekt\b",
    # Paris / trading spéculatif (proches du crypto, contraires à la ligne éditoriale)
    r"\bpolymarket\b", r"\bkalshi\b", r"\bprediction markets?\b", r"\b(?:day|swing|copy)[ -]?trad\w*",
    r"\bforex\b", r"\bxrp\b", r"\btokens? (?:sale|launch)\b", r"\bico\b", r"\bmemestocks?\b",
]), re.I)

_SENSITIVE_RE = re.compile("|".join([
    r"\belections?\b", r"\btrump\b", r"\bbiden\b", r"\bkamala\b", r"\bmacron\b", r"\bputin\b",
    r"\bnetanyahu\b", r"\bzelensk\w*", r"\bgaza\b", r"\bisrael\w*", r"\bpalestin\w*", r"\bukrain\w*",
    r"\bhamas\b", r"\bhezbollah\b", r"\bterroris\w*", r"\bterror attacks?\b", r"\bmass shooting\b",
    r"\bgenocide\b", r"\babortion\b", r"\bimmigra\w*", r"\bdeport\w*", r"\bsuicide\b", r"\bmassacre\b",
    r"\bwar crimes?\b",
]), re.I)

# Volontairement littéral : « Apple's big gamble » ou « betting on AI » restent
# autorisés ; « gambling », « sports betting », « casino »… ne le sont pas.
_FAITH_RE = re.compile("|".join([
    r"\bporn\w*", r"\bnsfw\b", r"\bonlyfans\b", r"\bnudes?\b", r"\bnudity\b", r"\bsex(?!ag[ée]naires?\b)\w*",
    r"\badults?[- ]only\b", r"\bexplicit content\b", r"\bdating (?:apps?|sites?|profiles?)\b", r"\btinder\b",
    r"\bhookups?\b", r"\bescorts?\b", r"\bstrip ?clubs?\b", r"\bcasinos?\b", r"\bgambling\b",
    r"\bsports ?betting\b", r"\bbetting (?:apps?|sites?|odds|tips|slips?)\b", r"\bsportsbooks?\b",
    r"\bbookmakers?\b", r"\bpoker\b", r"\blotter(?:y|ies)\b", r"\bjackpots?\b", r"\broulette\b(?! de (?:la |sa |votre )?souris)",
    r"\bblackjack\b", r"\bslot machines?\b", r"\bparlays?\b", r"\bbet365\b", r"\bbeers?\b",
    r"\bwines?\b", r"\bvodka\b", r"\bwhiske?y\b", r"\btequila\b", r"\bcocktails?\b(?! (?:of|de)\b| d['’])", r"\balcohol\w*",
    r"\bdrunk\b", r"\bbooze\b", r"\bpork\b", r"(?-i:\bbacon\b)", r"\bcannabis\b", r"\bmarijuana\b",
    r"\bcocaine\b", r"\bhoroscopes?\b", r"\bastrolog\w*", r"\bzodiac signs?\b", r"(?-i:\bzodiac\b)", r"\btarot\b",
    r"\bpayday (?:loans?|lenders?|lending|advances?)\b", r"\bbuy now,? pay later\b",
    # Liste du propriétaire (08/12/2026), formes qui manquaient : contenu sexuel, alcool, porc, drogue,
    # voyance, crédit à intérêt.
    r"\bundress\w*", r"\bnudif\w+", r"\bnaked\b(?! (?:eye|truth))", r"\berotic\w*", r"\bprostitut\w+",
    r"\b(?:AI|virtual|robot) (?:girlfriends?|boyfriends?|lovers?)\b", r"\bx-rated\b", r"\bhentai\b",
    r"\bintimate (?:images?|photos?|videos?|deepfakes?)\b", r"\bstrippers?\b", r"\bgrindr\b",
    r"\bwiner(?:y|ies)\b", r"\bvineyards?\b", r"\bbrewer(?:y|ies)\b", r"\bbartenders?\b", r"\bliquor\b",
    r"\bhangovers?\b", r"\bsommeliers?\b", r"(?<!guinea )\bpigs?\b(?![- ]butchering)", r"\bsausages?\b",
    r"\bprosciutto\b", r"\bpepperoni\b", r"\bswine\b",
    r"\b(?:slic\w*|smoked|cured|honey|baked|glazed|parma|serrano|iberian|christmas|deli|roast|boiled) ham\b",
    r"\bham (?:sandwich(?:es)?|and cheese|slices?|hocks?)\b", r"\bheroin\b", r"\bfentanyl\b", r"\bopioids?\b",
    r"\bmeth(?:amphetamines?)?\b", r"\bketamine\b", r"\bpsychedelics?\b", r"\bmagic mushrooms?\b", r"\bweed\b",
    r"\bnarcotics?\b", r"\bMDMA\b", r"\bLSD\b", r"\boverdos\w+", r"\b(?:illegal|recreational|hard) drugs?\b",
    r"\bdrug (?:dealers?|traffick\w+|cartels?|smuggl\w+|lords?|use|users?|abuse|addict\w*|trade|busts?|labs?|money)\b",
    r"\bfortune[- ]tell\w+", r"\bpsychics?\b", r"\bpalm[- ]read\w+", r"\bnumerolog\w+", r"\bclairvoyan\w+",
    r"\bbirth charts?\b", r"\bstar signs?\b", r"\bdivination\b",
    r"\b(?:personal|student|car|auto|home|bank|business|consumer|instant|quick) loans?\b",
    r"\bloans? (?:approved|granted|officers?|sharks?|apps?|applications?)\b", r"\bmortgages?\b",
    r"\binterest rates?\b", r"\bBNPL\b", r"\bklarna\b", r"\bafterpay\b",
    # « Lenders » seul désigne souvent les banques (une histoire de sécurité, par exemple) : refusé quand
    # il s'agit bien de prêter.
    r"\b(?:payday|online|consumer|BNPL|predatory|subprime|mortgage|digital|instant|student|car|auto|participating|"
    r"private|money|loan|third-party) lenders?\b",
    r"\blenders? (?:to |can |will |could |may |now )?(?:restrict|lock|approv|charg|offer|issu|repossess|lend|financ|"
    r"den(?:y|ie)|reject|disabl)\w*",
    r"\binstal?lment (?:plans?|loans?|payments?)\b", r"\bcredit card debt\b",
    # Prêts et crédit en anglais (« Payday » seul est aussi un jeu vidéo ; « on loan » se dit d'un tableau prêté).
    r"(?<!\bon )(?<!\blibrary )\bloans?\b(?! (?:its|his|her|their|our|your)\b)", r"\bmoneylenders?\b",
    r"\b(?:peer-to-peer|p2p|online|consumer|mortgage|student|predatory|subprime|AI|digital|instant) lending\b",
    r"\blending (?:startups?|platforms?|apps?|business(?:es)?|markets?|firms?|compan(?:y|ies)|services?|products?|"
    r"rates?|money|decisions?|giants?|fintechs?|standards?|practices?)\b",
    r"\bpay in (?:\d+|four|three) (?:interest-free )?instal?lments\b",
]), re.I)

# Sujets où l'on ne veut JAMAIS réagir, même intelligemment (radar / actu).
HARD_BLOCK = (
    "election", "vote", "ballot", "president", "senate", "congress", "parliament", "democrat",
    "republican", "trump", "biden", "macron", "putin", "netanyahu", "israel", "gaza", "palestine",
    "ukraine", "russia", " war ", "ceasefire", "hamas", "shooting", "shot dead", "killed", "died",
    "death", " dead ", "rip ", "r.i.p", "funeral", "murder", "stabbed", "terror", "bomb", "explosion",
    "earthquake", "hurricane", "flood", "wildfire", "tsunami", "victims", "cancer", "hospital",
    "suicide", "overdose", "pandemic", "outbreak", "abortion", "immigration", "migrant", "deport",
    "racis", "genocide", "islam", "muslim", "christian", "jewish", "church", "mosque", "bible",
    "quran", "police brutality", "protest", "riot", "arrested", "indicted", "lawsuit",
)

NOISE_PATTERNS = (
    "giveaway", "give away", "giving away", "airdrop", "whitelist", " wl ", "like + rt", "like and rt",
    "like & rt", "rt + like", "retweet and", "drop your wallet", "shill me", "drop the ticker",
    "tag 3", "tag a friend", "follow me", "must follow", "winner will", "comment to win",
    "reply to win", "free mint", "claim your", "claim now",
)


# ---------------------------------------------------------------------------
# Sujets ouverts (décision du propriétaire, 08/12/2026)
# ---------------------------------------------------------------------------
# « Tu peux aborder tous les sujets (simplement en respectant la sunna quand nécessaire) mais éviter
# contenu sexuel, jeux d'argent, alcool, porc, drogue, astrologie, crédit à intérêt. » Avec le réglage
# OPEN_TOPICS (compte en français seulement), les contrôles ci-dessous ne refusent plus la politique,
# l'actualité du monde, la religion, la justice, les morts et les drames. Restent refusés par le code :
# la liste du propriétaire (`mentions_haram`, paris compris) et, par prudence pour un compte
# automatique, le suicide et les violences sexuelles (`_ALWAYS_RE`). Le reste — sobriété, aucun appel
# à la violence, aucun mépris d'un groupe, aucun avis religieux inventé — est demandé au rédacteur et
# vérifié par le relecteur (`writer.FACTCHECK_SAFETY`), qui refuse dans le doute.
# Les réponses aux commentaires et le radar gardent les anciens interdits (`strict=True`) : on ne
# débat pas de politique ni de religion dans les réponses.
_OPEN_TOPICS = False
_FRENCH_ACCOUNT = False
_BETTING_RE = re.compile(r"\bpolymarket\b|\bkalshi\b|\bprediction markets?\b|\bsports ?betting\b|\bsportsbooks?\b"
                         r"|\bdraftkings\b|\bfanduel\b|\bbetting markets?\b", re.I)
_ALWAYS_RE = re.compile("|".join([
    r"\bsuicid\w*\b(?! squad\b)", r"\bself[- ]harm\w*", r"\bkill(?:ed|s|ing)? (?:him|her|them|my|your)sel(?:f|ves)\b",
    r"\b(?:take|takes|taking|took|end|ends|ended|ending) (?:his|her|their|my|your) own li(?:fe|ves)\b",
    r"\bhang(?:ed|s|ing)? (?:him|her|them)sel(?:f|ves)\b", r"\brap(?:e|ed|es|ist|ists)\b",
    r"\bsexual(?:ly)? (?:assault\w*|abus\w*|violence|exploit\w*)\b", r"\bchild abuse\b", r"\bpa?edophil\w+",
    r"\bincest\w*", r"\bmolest\w+", r"\bCSAM\b",
]), re.I)


_ODD_SPACES = str.maketrans({"\u00a0": " ", "\u202f": " ", "\u2009": " ", "\u2007": " "})


def _nfc(text) -> str:
    """Le texte tel que les listes le lisent : accents recomposés (certains flux écrivent « é » en
    deux signes, e + accent) et espaces insécables rendues ordinaires (« Gagnez 5 000 € » s'écrit
    avec des insécables en français)."""
    return unicodedata.normalize("NFC", str(text or "")).translate(_ODD_SPACES)


def configure(settings) -> None:
    """À appeler au démarrage (bot/main.py, Bot) : ouvre les sujets si le réglage OPEN_TOPICS est
    posé ET que le compte est en français. Sans réglages (None) : les anciens interdits."""
    global _OPEN_TOPICS, _FRENCH_ACCOUNT
    _OPEN_TOPICS = bool(getattr(settings, "open_topics", False)) and french.is_french(settings)
    _FRENCH_ACCOUNT = french.is_french(settings)


def open_topics() -> bool:
    return _OPEN_TOPICS


def french_account() -> bool:
    """Vrai si le compte publie en français (POST_LANGUAGE=fr), d'après le dernier configure()."""
    return _FRENCH_ACCOUNT


def _always(text: str) -> str | None:
    text = _nfc(text)
    m = _ALWAYS_RE.search(text) or french.ALWAYS_RE.search(text)
    return m.group(0) if m else None


def mentions_crypto(text: str, strict: bool = False) -> str | None:
    text = _nfc(text)
    bet = _BETTING_RE.search(text) or french.BETTING_RE.search(text)      # les paris : jamais
    if _OPEN_TOPICS and not strict:          # la crypto se raconte comme une actu
        return bet.group(0) if bet else None
    m = _CRYPTO_RE.search(text) or french.CRYPTO_RE.search(text) or bet
    return m.group(0) if m else None


def mentions_sensitive(text: str, strict: bool = False) -> str | None:
    always = _always(text)                   # suicide, violences sexuelles : dans tous les cas
    if always or (_OPEN_TOPICS and not strict):
        return always
    text = _nfc(text)
    m = _SENSITIVE_RE.search(text) or french.SENSITIVE_RE.search(text)
    return m.group(0) if m else None


def mentions_haram(text: str) -> str | None:
    text = _nfc(text)
    m = _FAITH_RE.search(text) or french.FAITH_RE.search(text)
    return m.group(0) if m else None


def off_limits_term(text: str, strict: bool = False) -> str | None:
    return mentions_crypto(text, strict) or mentions_sensitive(text, strict) or mentions_haram(text)


def _hard_block_regex(term: str) -> re.Pattern:
    """Le mot-clé doit COMMENCER un mot (« killed » ne touche pas « skilled », ni
    « shooting » « troubleshooting », ni « rip » « trip »). Espace final = mot entier."""
    core = term.strip()
    right = r"(?![a-z0-9])" if term.endswith(" ") else ""
    return re.compile(r"(?<![a-z0-9])" + re.escape(core) + right, re.I)


_HARD_BLOCK_RES = tuple((t.strip(), _hard_block_regex(t)) for t in HARD_BLOCK if t.strip())


def hard_blocked(text: str, strict: bool = False) -> str | None:
    always = _always(text)
    if always or (_OPEN_TOPICS and not strict):
        return always
    text = _nfc(text)
    for term, rx in _HARD_BLOCK_RES:
        if rx.search(text):
            return term
    m = french.HARD_BLOCK_RE.search(text)          # les mêmes sujets, dits en français
    return m.group(0) if m else None


# Guerres et armement : jamais (actus écartées par sources, et posts refusés).
MILITARY_RE = re.compile(r"\b(?:" + "|".join([
    # Toujours militaire…
    r"militar(?:y|ies|ism|ized|ised)(?![- ]grade)", r"missiles?", r"warships?", r"warplanes?", r"fighter jets?",
    r"air force", r"pentagon", r"troops", r"soldiers?", r"battlefields?", r"munitions?", r"artiller\w+",
    r"warfare", r"warheads?", r"warfighters?", r"war ?zones?", r"torpedo(?:es)?", r"minesweep\w*",
    r"mine hunting", r"lockheed", r"raytheon", r"northrop", r"anduril", r"helsing", r"shield ai",
    r"service ?members?", r"veterans? affairs", r"national guard", r"nato", r"dod", r"darpa", r"space force",
    r"marine corps", r"marines", r"navy seals?", r"(?-i:Navy)(?! [Bb]lue)",
    r"navy (?:ships?|vessels?|sailors?|officers?|destroyers?|submarines?|drones?)", r"bombers?", r"kamikaze",
    r"drone strikes?", r"air ?strikes?", r"f-(?:16|22|35|47)", r"battle ?tanks?", r"rifles?", r"firearms?",
    r"machine guns?", r"gunfire", r"weapons", r"weaponry", r"weaponi[sz](?:e|ed|ing)", r"armed (?:robots?|drones?)",
    r"(?:department|ministry|secretary|minister) of defen[cs]e", r"(?:air|missile) defen[cs]e",
    r"defen[cs]e (?:department|ministry|secretary|minister|contractors?|firms?|tech|startups?|"
    r"compan(?:y|ies)|industry|giants?|contracts?|systems?|forces?|officials?|budgets?|spending)",
    r"hypersonic (?:missiles?|weapons?|glide)",
    # … et ce qui ne l'est que dans ce contexte (« robot army », « combat spam »,
    # « industry veterans », « secret weapon », « Naval Ravikant » restent permis).
    r"(?:u\.?s\.?|british|russian|chinese|ukrainian|israeli|iranian|indian|the) army(?! of)",
    r"army (?:bases?|soldiers?|units?|officers?|chiefs?|generals?|drones?|robots?)",
    r"combat (?:troops|aircraft|drones?|zones?|missions?|vehicles?|operations?|units?|soldiers?|robots?)",
    r"weapons? (?:systems?|makers?|manufacturers?|tests?|programs?|of war)",
    r"(?:nuclear|autonomous|lethal|chemical|biological) weapons?",
    r"naval (?:ships?|bases?|forces?|warfare|vessels?|drones?|officers?)",
]) + r")\b", re.I)


def military_term(text: str, strict: bool = False) -> str | None:
    if _OPEN_TOPICS and not strict:
        return None
    text = _nfc(text)
    m = MILITARY_RE.search(text) or french.MILITARY_RE.search(text)
    return m.group(0) if m else None


# Mots de HARD_BLOCK qui, sous notre plume, ne trahissent aucun sujet interdit (« Vote below »).
_OWN_TEXT_OK = {"vote"}


def blocked_topic(text: str, strict: bool = False) -> str | None:
    """Sujet hors ligne éditoriale dans un texte du compte (mort, guerre, armée, police,
    maladie, procès…), même quand l'actu choisie n'en parlait pas dans son titre : le
    texte de l'article, lu en entier, peut en parler au détour d'une phrase.
    `strict` : les anciens interdits même quand les sujets sont ouverts (réponses aux commentaires)."""
    always = _always(text)
    if always or (_OPEN_TOPICS and not strict):
        return always
    text = _nfc(text)
    for term, rx in _HARD_BLOCK_RES:
        if term not in _OWN_TEXT_OK and rx.search(text):
            return term
    m = french.HARD_BLOCK_RE.search(text)
    return m.group(0) if m else military_term(text, strict=strict)


def is_noise(text: str) -> bool:
    low = f" {(text or '').lower()} "
    return any(p in low for p in NOISE_PATTERNS)


# ---------------------------------------------------------------------------
# Fuite JSON / format
# ---------------------------------------------------------------------------
def looks_like_json_leak(text: str) -> bool:
    if not text:
        return False
    t = text.strip()
    if t.startswith("{") or t.endswith("}"):
        return True
    if re.search(r'"\s*(text|reply|post|reason|angle|image_prompt|visual_url|tweets|visual|hook|hook_options|'
                 r'source_ids|used_note_ids|poll_options|picks|claims)\s*"\s*:', t):
        return True
    # Clé sans guillemets : seulement tout au début (« text: "…" »). Au milieu d'une
    # phrase, « then reply: "shorter, please" » est un conseil tout à fait normal.
    if re.match(r"(text|image_prompt|visual_url|reply|tweets|card_type|card_title|card_lines)\s*:\s*\"", t):
        return True
    return "\\n" in t or '\\"' in t


def parse_json_object(raw: str) -> dict | None:
    """Secours si la sortie structurée n'est pas exploitable : premier objet
    JSON {...} d'un texte (fences markdown tolérées)."""
    t = (raw or "").strip()
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.I)
    t = re.sub(r"\s*```$", "", t)
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        obj = json.loads(t[start:end + 1])
    except (json.JSONDecodeError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


# ---------------------------------------------------------------------------
# Longueur pondérée (règles twitter-text v3 : la plupart des caractères latins
# comptent 1, le reste — emojis, CJK… — compte 2)
# ---------------------------------------------------------------------------
_LIGHT_RANGES = ((0, 4351), (8192, 8205), (8208, 8223), (8242, 8247))


def weighted_length(text: str) -> int:
    total = 0
    for ch in unicodedata.normalize("NFC", text or ""):
        cp = ord(ch)
        if 0xFE00 <= cp <= 0xFE0F or cp == 0x200D:  # sélecteurs de variante / ZWJ
            continue
        total += 1 if any(a <= cp <= b for a, b in _LIGHT_RANGES) else 2
    return total


# ---------------------------------------------------------------------------
# Le compte donne la nouvelle LUI-MÊME (novembre 2026)
# ---------------------------------------------------------------------------
# Comme un compte d'alertes info : le post dit le fait, il ne renvoie pas au site,
# au journal ou au blog qui l'a raconté (« TechCrunch reports », « according to The
# Verge »). Qui a fait l'annonce, qui l'a dit, qui a mené l'étude : ça, oui, c'est un
# fait. Le nom d'un média reste permis quand il est le SUJET de l'histoire (« The BBC
# will read the news with an AI voice ») : seule la citation est refusée.
# Les noms sont écrits sans « The » (« the Verge » et « The Verge » sont reconnus) ;
# ils sont lus avec leurs majuscules (« the verge of », « wired headphones » passent).
NEWS_OUTLETS = (
    "TechCrunch", "Verge", "Wired", "WIRED", "Ars Technica", "Engadget", "ZDNET", "ZDNet", "Guardian",
    "BBC", "BBC News", "MIT Technology Review", "Technology Review", "TechRadar", "Tom's Guide",
    "Tom’s Guide", "Tom's Hardware", "IEEE Spectrum", "Hacker News", "CNET", "Reuters", "Bloomberg",
    "Axios", "Mashable", "9to5Mac", "9to5Google", "MacRumors", "VentureBeat", "Business Insider", "Insider",
    "Forbes", "CNBC", "CNN", "Associated Press", "AP", "AFP", "New York Times", "NYT", "Washington Post",
    "Wall Street Journal", "WSJ", "Financial Times", "FT", "Fast Company", "NPR", "PCMag", "PC Magazine",
    "Lifehacker", "How-To Geek", "Android Authority", "Android Police", "Gizmodo", "Futurism", "New Scientist",
    "Popular Science", "PopSci", "Live Science", "Interesting Engineering", "Digital Trends", "Electrek",
    "Semafor", "Platformer", "Nikkei", "Sky News", "NBC News", "NBC", "CBS News", "ABC News", "Fox News",
    "Daily Mail", "Quartz", "Vox", "Rest of World", "404 Media", "New Atlas", "ScienceAlert",
    "Science Alert", "Dexerto", "UNILAD", "UNILAD Tech", "Singularity Hub", "ZME Science", "IGN",
    "GamesRadar", "UploadVR", "Humanoids Daily", "DroneDJ", "Science News", "Kotaku", "Polygon",
    "Eurogamer", "PC Gamer", "Road to VR", "InsideEVs", "TechSpot", "Neowin", "XDA", "Euronews",
    "GameSpot", "VGC", "Video Games Chronicle", "TechXplore", "Tech Xplore", "Robot Report",
    "Tubefilter", "Social Media Today", "MakeUseOf", "MUO",
    "Independent", "Information", "Times", "Atlantic", "Register", "Debrief", "Decoder",
) + french.NEWS_OUTLETS
# Ceux-là ne désignent un média qu'avec leur « The » (« the information », « times »…).
_OUTLETS_NEED_THE = frozenset({"Independent", "Information", "Times", "Atlantic", "Register", "Debrief",
                               "Decoder", "Verge", "Guardian"})
# (Pas « tests » : « AI can now pass AP tests » parle d'examens, pas d'un média.)
_OUTLET_VERBS = (r"reports?|reported|reporting|found|finds|revealed|reveals|learned|learns|tested|"
                 r"spotted|spots|confirmed|confirms|writes|wrote|notes|noted|says|said|broke(?: the)? news|"
                 r"got (?:an? )?(?:look|demo|hands-on)|obtained|saw|reviewed|reviews|asked|explains|explained|"
                 r"describes|described|estimates|estimated|first reported|has reported|has learned|has found")
_OUTLET_NOUNS = (r"report|reporting|reporter|reporters|story|article|review|reviewer|test|tests|testing|"
                 r"investigation|analysis|interview|editor|editors|journalist|journalists|team|video|podcast|"
                 r"newsletter|coverage|scoop")
_OUTLET_BEFORE = (r"according to|via|per|told|tells|telling|in an interview with|speaking to|speaking with|"
                  r"spoke to|spoke with|talking to|reported by|first reported by|as reported by|cited by|"
                  r"quoted by|confirmed to|(?:a|an|the) (?:new |recent )?(?:report|story|article|review|test|"
                  r"investigation|interview|piece|video|analysis) (?:by|from|in|on)")


def _outlet_name_re(name: str) -> str:
    the = r"(?i:the)\s+" if name in _OUTLETS_NEED_THE else r"(?:(?i:the)\s+)?"
    return the + re.escape(name).replace("\\ ", r"\s+") + r"(?![\w-])"


_OUTLET_ALT = "|".join(_outlet_name_re(n) for n in sorted(set(NEWS_OUTLETS), key=len, reverse=True))
_OUTLET_CITED_RES = (
    # « according to The Verge », « told Reuters », « a report from Bloomberg »
    re.compile(r"(?<![\w-])(?i:" + _OUTLET_BEFORE + r")\s+(?:" + _OUTLET_ALT + r")"),
    # « TechCrunch reports », « The Verge has learned », « Wired first reported »
    re.compile(r"(?<![\w-])(?:" + _OUTLET_ALT + r")\s+(?i:(?:has |have |first |just |also |now )?(?:"
               + _OUTLET_VERBS + r"))(?![\w-])"),
    # « The Verge's test », « Engadget's review »
    re.compile(r"(?<![\w-])(?:" + _OUTLET_ALT + r")(?:'s|’s)\s+(?i:(?:own |new |latest )?(?:"
               + _OUTLET_NOUNS + r"))(?![\w-])"),
    # Sans nom : « according to a report », « media reports », « reports say »
    re.compile(r"(?<![\w-])(?i:according to (?:a |an |the |one )?(?:new |recent |latest )?(?:media |news |press )?"
               r"(?:report|reports|article|story|stories|outlet|newspaper|website|site|blog)"
               r"|(?:media|press) reports?|news reports? (?:say|says|suggest|suggests|claim|claims)"
               r"|reports (?:say|suggest|claim|indicate))(?![\w-])"),
    # « 211 points on Hacker News » : la preuve vient d'un forum, pas du compte
    re.compile(r"(?<![\w-])(?i:on|from)\s+Hacker\s+News(?![\w-])"),
)


_OUTLET_NAME_RE = re.compile(r"(?<![\w-])(?:" + _OUTLET_ALT + r")")


# Les mêmes renvois, dits en français. Un nom de média français porte presque toujours un article :
# « le Monde », « du Monde », « au Parisien », « des Échos », « l'AFP », « la BBC », « le New York
# Times ». Entre « selon » et le nom : « le site », « le magazine », « nos confrères de ». Et les
# histoires « comment il a fait » viennent d'entretiens : « a-t-il raconté à Business Insider ».
def _outlet_name_fr(name: str) -> str:
    def esc(part: str) -> str:
        return re.escape(part).replace("\\ ", r"\s+").replace("'", "['’]")
    tail = r"(?![\w-])"
    m = re.match(r"(Les|Le|La|L')\s*(.+)$", name)
    if m:
        lead = {"Le": r"(?:[Ll]e|du|au)\s+", "La": r"[Ll]a\s+", "Les": r"(?:[Ll]es|des|aux)\s+",
                "L'": r"[Ll]['’]"}[m.group(1)]
        return lead + esc(m.group(2)) + tail
    if name in _OUTLETS_NEED_THE:
        return r"(?i:the|le|la|du|au)\s+" + esc(name) + tail
    return r"(?:(?i:the|le|la|les|l['’]|du|de la|des|au|aux|d['’])\s*)?" + esc(name) + tail


def _outlet_alt_fr(names) -> str:
    return "(?:" + "|".join(_outlet_name_fr(n) for n in sorted(set(names), key=len, reverse=True)) + ")"


_FR_ALL = _outlet_alt_fr(NEWS_OUTLETS + french.OUTLETS_AFTER_ONLY + french.CHANNELS)   # après « selon », « a confié à »…
_FR_TOLD = _outlet_alt_fr(NEWS_OUTLETS + french.CHANNELS)                  # plus loin du verbe : jamais « Marianne »
_FR_STATIONS = _outlet_alt_fr(french.STATIONS)
_FR_SUBJECT = _outlet_alt_fr(n for n in NEWS_OUTLETS if n not in french.OUTLETS_ALSO_WORDS)   # devant un verbe
_FR_WORDS = _outlet_alt_fr(french.OUTLETS_ALSO_WORDS)
_OUTLET_CITED_FR_RES = (
    # « selon le Monde », « d'après le site The Verge », « un article du Parisien », « Source : Numerama »
    re.compile(r"(?<![\w-])(?i:" + french.OUTLET_BEFORE + r")\s*(?i:" + french.OUTLET_KIND + r")«?\s*" + _FR_ALL),
    # « Numerama a révélé », « Les Numériques ont testé », « Bloomberg confirme »
    re.compile(r"(?<![\w-])" + _FR_SUBJECT + r"\s+(?i:" + french.OUTLET_VERBS + r")(?![\w-])"),
    # « L'ADN révèle que… » : le magazine ; « L'ADN révèle ses secrets » : la molécule
    re.compile(r"(?<![\w-])" + _FR_WORDS + r"\s+(?i:" + french.OUTLET_VERBS + r")\s+(?i:que\b|qu['’])"),
    # « a-t-il raconté à Business Insider », « explique-t-il au Parisien »
    re.compile(r"(?<![\w-])(?i:" + french.OUTLET_SAY + r")\s+(?i:à l['’]|à |(?=au |aux ))?\s*" + _FR_ALL),
    # « a dit le ministre à Franceinfo », « a expliqué le patron d'Orange au Monde » (22/12/2026)
    re.compile(r"(?<![\w-])(?i:" + french.OUTLET_TELL + french.OUTLET_WHEN + french.OUTLET_SPEAKER
               + r")\s+(?i:à l['’]|à |auprès de l['’]|auprès de |(?=au |aux ))\s*" + _FR_TOLD),
    # « a annoncé lundi sur RTL que », « a annoncé le ministre sur Franceinfo » ; pas « a annoncé son retour sur M6 »
    re.compile(r"(?<![\w-])(?i:" + french.OUTLET_TELL + french.OUTLET_WHEN + r")\s+(?i:sur|dans|chez)\s+" + _FR_TOLD),
    re.compile(r"(?<![\w-])(?i:" + french.OUTLET_TELL + french.OUTLET_WHEN + french.OUTLET_SPEAKER + r")\s+(?i:sur|chez)\s+"
               + _FR_STATIONS),
    # « à l'AFP », « auprès de Reuters » : une agence n'est là que pour dire d'où vient la phrase
    re.compile(r"(?<![\w-])(?i:à l['’]|auprès de l['’]|de l['’])AFP(?![\w-])"),
    re.compile(r"(?<![\w-])(?i:à|auprès de|par)\s+(?:Reuters|Bloomberg|Associated Press)(?![\w-])"),
    # « Invité de BFMTV », « sur le plateau de TF1 »
    re.compile(r"(?<![\w-])(?i:" + french.OUTLET_GUEST + r")\s*" + _FR_TOLD),
    # « dans une interview à Wired », « un entretien accordé au Monde »
    re.compile(r"(?<![\w-])(?i:(?:interview|entretien)(?: accordée?)? (?:à l['’]|à |avec |dans |(?=au |aux )))\s*"
               + _FR_ALL),
    # « Dans Le Parisien, il raconte… », « Sur BFMTV, … », « 211 points sur Hacker News »
    re.compile(r"(?<![\w-])(?i:dans les colonnes|dans|sur)\s+" + _FR_ALL + r"(?=,)"),
    re.compile(r"(?<![\w-])(?i:sur)\s+Hacker\s+News(?![\w-])"),
    french.NO_NAME_RE,
)


def names_news_outlet(text: str) -> str | None:
    """Le nom d'un média n'importe où dans un texte court : l'auteur d'une citation à l'écran
    d'une vidéo (« — The Verge » est refusé, comme « The Verge reports » dans un post)."""
    m = _OUTLET_NAME_RE.search(text or "")
    return re.sub(r"\s+", " ", m.group(0)).strip() if m else None


def news_outlet_cited(text: str) -> str | None:
    """Le passage où le post renvoie à un média (« TechCrunch reports », « according to a
    report »), ou None. Le compte donne la nouvelle lui-même."""
    text = _nfc(text)
    for rx in _OUTLET_CITED_RES + _OUTLET_CITED_FR_RES:
        m = rx.search(text)
        if m:
            return re.sub(r"\s+", " ", m.group(0)).strip()
    return None


# ---------------------------------------------------------------------------
# Verdict global
# ---------------------------------------------------------------------------
def publish_problem(text: str, *, sources: list[str] | None = None, max_len: int = MAX_WEIGHTED,
                    allow_numbers: int = 1, check_numbers: bool = True, plain: bool = False,
                    french_text: bool = False) -> str | None:
    """Raison pour laquelle `text` ne doit PAS être proposé, ou None si OK.
    `plain` : texte pour le grand public (posts, threads), sans jargon tech.
    `french_text` : texte en français (« 250 000 $ » est UN chiffre, pas deux)."""
    from .x_api import contains_url

    if not text or not text.strip():
        return "texte vide"
    if looks_like_json_leak(text):
        return "ressemble à du JSON"
    if contains_url(text):
        return "contient un lien ou un nom de domaine (0,20 $ le post via l'API au lieu de 0,015 $)"
    off = off_limits_term(text) or (blocked_topic(text) if plain else None)
    if off:
        return f"hors ligne éditoriale ({off})"
    jargon = find_jargon(text)
    if jargon:
        return f"jargon ({jargon})"
    if plain:
        tech = find_tech_jargon(text)
        if tech:
            return f"trop technique ({tech})"
        hype = find_hype(text)
        if hype:
            return f"formule toute faite ({hype})"
        outlet = news_outlet_cited(text)
        if outlet:
            return f"cite un média ({outlet})"
    if check_numbers and too_many_numbers(french.join_thousands(text) if french_text else text, allow_numbers):
        return "trop de chiffres"
    if weighted_length(text) > max_len:
        return f"trop long ({weighted_length(text)} > {max_len})"
    if sources and is_too_similar(text, sources, french_text=french_text):
        return "trop proche d'une source"
    return None
