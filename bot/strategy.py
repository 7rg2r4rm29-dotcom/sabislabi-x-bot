"""L'agent d'analyse : chiffres, tendances et algorithme → décisions appliquées toutes seules
(consigne du propriétaire, 24/11/2026 : « pas besoin de passer ici, analyse avec les agents et
prends les bonnes décisions, tout est question de trend, de chiffre et d'algorithme »).

Tous les trois jours, sans personne :
  1. le code réunit une feuille de chiffres (Analytics.figures_sheet : portée par sujet, type,
     format, accroche, heure, longueur, fin de post… avec le nombre de posts de chaque groupe), ce
     que X a publié sur son algorithme (bot/algo.py) et les tendances du jour (bot/trends.py) ;
  2. un agent analyste (Claude, réflexion longue : Writer.strategy_review) en tire au plus cinq
     consignes pour la rédaction en chef, cinq pour le rédacteur et une idée d'essai, chacune avec
     les chiffres qui la fondent ;
  3. le code écarte ce qui touche aux règles du compte (sujets interdits, liens, hashtags, sujets
     pour initiés) ou repose sur trop peu de posts, puis un agent relecteur (Writer.strategy_check :
     statisticien strict et gardien des règles) revoit chaque consigne ; ce qu'il refuse est écarté ;
  4. ce qui reste est noté dans l'état (`strategy`), lu avant chaque post par la rédaction en chef
     (`editor_block`) et le rédacteur (`writer_block`), et résumé au propriétaire sur Telegram.

Les consignes affinent le choix des histoires et l'écriture ; elles ne passent jamais devant les
règles du compte, ni devant les contrôles de chaque post (faits, mots simples, sujets interdits).
Un post prévu sur quatre reste un essai, hors consignes : sinon le compte n'apprendrait plus rien.
"""
from __future__ import annotations

import logging
import re
from datetime import timedelta

from . import french
from .filters import blocked_topic, off_limits_term
from .telegram import esc
from .utils import iso, line_start, now_local, parse_iso
from .x_api import contains_url

log = logging.getLogger("xbot.strategy")

EVERY_DAYS = 3               # une analyse tous les trois jours…
REACT_MIN_GAP_H = 20         # … ou dès le lendemain quand X a changé son algorithme
MAX_AGE_DAYS = 10            # des consignes plus vieilles ne sont plus suivies
MIN_POSTS = 20               # posts mesurés avant la première analyse
MAX_DIRECTIVES = 5
TEXT_MAX = 220
MIN_N = 5                    # posts de chaque côté pour une consigne fondée sur nos chiffres
HISTORY_KEEP = 6
RUN_HOURS = (7, 23)          # jamais la nuit : l'analyse passe après les créneaux, pas pendant
BASES = ("numbers", "algorithm", "trends")
BASIS_FR = {"numbers": "nos chiffres", "algorithm": "l'algorithme de X", "trends": "les tendances"}
# Ce qu'une consigne ne peut pas toucher : les liens, hashtags et mentions, les réponses sous les
# autres comptes, le nombre de posts ; et jamais les sujets pour initiés.
_RULE_RE = re.compile(
    r"(?i)\bhashtags?\b|\burls?\b|\b(?:a|the|with|add|adding|include|including|external|outbound) links?\b|@\w|#\w|"
    r"\b(?:mention|tag|tagging|mentioning) (?:other |big |the )?(?:accounts?|people|users|handles?|brands?|them)\b|"
    r"\brepl(?:y|ies|ying) (?:to|under|on|in) (?:other|big|bigger|large|larger|popular|viral)\b|"
    r"\bunder (?:other|big|bigger|large|larger|popular) accounts?\b|\bother (?:accounts'?|people'?s?) posts\b|"
    r"\bquote[- ]?(?:tweets?|posts?)\b|\b(?:more|fewer|less) posts? (?:a|per|each) day\b|\bposts? per day\b|"
    r"\bdevelopers?\b|\bprogrammers?\b|\bAPIs?\b|\bSDKs?\b|\bbenchmarks?\b|\bopen[- ]source\b|"
    # Jamais de like fait par le programme, même sur nos propres posts (règles de X pour les développeurs).
    r"\bself[- ]?lik\w*|\bauto[- ]?lik\w*|\blik(?:e|es|ing) (?:our|its|your|the account's) own\b|"
    r"\blik(?:e|es|ing) (?:each|every|our|its|other|their|big|the) (?:\w+ ){0,2}posts?\b|\bautomat\w* lik\w*")


# Second pilier : on raconte ce qu'une vraie personne a gagné, on ne promet rien au lecteur, et
# jamais de trading, de bourse, de placements, d'intérêts, de crypto pour s'enrichir, de paris ni de
# « revenus passifs » (limite dite au propriétaire le 03/12/2026 ; l'intérêt, sa règle du 08/12). Une
# consigne de l'agent d'analyse ne NOMME jamais ces sujets, même pour les écarter, mettre en garde contre
# une arnaque ou parler d'une vraie personne : comme les liens et les hashtags (_RULE_RE), ces limites
# valent déjà pour chaque post, et le code écarte toute consigne qui en nomme un. Lire une négation
# (« never skip the trading tips », « no trading, no crypto, passive income with AI ») s'est révélé trop
# fragile (relectures du 14/12/2026) ; l'agent est prévenu (STRATEGY_RULES) et aucune de ses consignes
# depuis le 24/11 n'en parlait. Restent permis, parce qu'ils ne nomment rien de tout ça : une actu sur
# la crypto (un piratage, une loi, une arnaque), « des gens qui gagnent de l'argent avec l'IA », une
# actu d'entreprise (investissements, entrée en bourse, revenus d'abonnements), les traders remplacés
# par l'IA, et les mots voisins (guerre commerciale, salon, cartes à collectionner, commerçants d'un
# marché, « gagner du temps », économies d'énergie, rendements agricoles, portfolio d'un designer).
_CRYPTO_WORDS = (r"(?:crypto(?!graph|gramm|log)\w*(?! (?:explainers?|educat\w*|scam\w*|fraud\w*|hack\w*|theft\w*|thie(?:f|ves)|law(?:s|suits?)?|ban(?:s|ned)?|crimes?|criminals?)\b)|bitcoins?|ethereum|ether|memecoins?|meme ?coins?|NFTs?|airdrops?|altcoins?|"
                 r"dogecoins?|solana|shitcoins?|(?:AI|IA) coins?(?! (?:a|an|the|new|its|their|words?|phrases?|terms?)\b))")
# Pas « gains » ni « claim » tout seuls : « a crypto mine gains approval », « crypto scams that claim
# thousands of victims » sont des actus.
# Ce qui est beau ou riche à voir, pas riche d'argent : « night photos get rich colors », « rich in facts », « riches de
# souvenirs », « riche d'une astuce ». Jamais « rich in 30 days », « riche en un an », « riche en dormant », « riche de 3 millions ».
_RICH_LOOKS = (r"(?! (?:colou?rs?|couleurs|details?|détails|textures?|tones?|sounds?|visuals?|graphics|features?|facts?|contrast|"
               r"shadows?|blacks?|images?|photos?|pictures?|content|contenus?|flavou?rs?)\b"
               r"| (?:in|en) (?!(?:a|an|one|the|no|record|just|only|under|less|un|une|quelques|peu|moins|dormant|ligne|bourse|"
               r"crypto\w*|bitcoins?|stocks?|trading|actions|weeks?|months?|years?|days?|semaines?|mois|ans?|jours?|\d[\w,.]*|"
               r"two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|few|several|"
               r"(?:their|his|her|your|my|our) (?:sleep|spare|free|pajamas|pyjamas|beds?)|hours?\b(?! of)|minutes?\b(?! of)|deux|trois|"
               r"quatre|cinq|sept|huit|neuf|dix|onze|douze|quinze|vingt|trente|quarante|cinquante|plusieurs|"
               r"heures?\b(?! (?:de|d['’]|gagnées|libres))|seulement|tout juste|à peine)\b)[^\W\d_]"
               r"| (?:de |d['’])(?!(?:l['’]argent|argent|\d|millions?|milliards?|billets|euros?|dollars?|(?:plusieurs|quelques|"
               r"centaines|milliers|dizaines|des) (?:de |d['’])?(?:millions?|milliards?|milliers|centaines|euros?|dollars?|billets))\b)"
               r"[^\W\d_]"
               r"| (?:de |d['’])\d+ (?!(?:millions?|milliards?|mille|euros?|dollars?|k€|M€)\b)[^\W\d_]"
               r"| in[- ]game\b| in (?:the |this |that )?(?:game|sim)\b|, (?:concrete|detailed|clear|useful|practical|simple|vivid|"
               r"colou?rful|varied|deep|in-depth|visual)\b(?! (?:steps?|actions?|methods?|tips?|ways?|moves?|plans?|instructions?|strateg\w*|"
               r"tactics?|recipes?|guides?)\b))")
_GAIN_WORDS = (r"(?:(?<!au )(?<!poor )(?<!weak )(?<!low )(?<!falling )profits?|earn\w*(?! (?:criticism|praise|respect|trust|backlash|scrutiny|attention|approval|recognition|"
               r"awards?|a (?:spot|place|reputation|win)|(?:its|their|his|her) place|(?:big )?headlines?|users|fans|followers|views|"
               r"replies|clicks|likes|shares|millions of (?:users|views|fans|players))\b)|rich\b" + _RICH_LOOKS + r"|"
               r"riches|riche\b(?! en | de | d['’])|enrich\w*|(?<!wiped out )(?<!wiped out small )(?<!lost )(?<!lost their )(?<!lost a )(?<!perdu une )(?<!perdre une )"
               r"(?<!perdu des )(?<!englouti des )(?<!englouti de petites )fortunes?(?! diverses)|millionaires?|"
               r"millionnaires?|gagn\w*(?! (?:du terrain|des vues|plus de vues|du temps|des abonnés|des parts|la confiance|leur confiance|sa confiance|"
               r"en confiance)\b"
               r"| en (?!(?:bourse|dormant|ligne|crypto\w*|bitcoins?|un|une|quelques|\d[\w,.]*)\b)[^\W\d_]))")
_READER = (r"(?:readers?|lecteurs?|you|vous|followers|abonnés|anyone|everyone|n['’]importe qui|tout le monde)")
# Millionnaire « en vues », « en pièces d'or » : une audience ou une monnaie de jeu.
_MILLIONAIRE = (r"(?:millionaires?(?! in (?:views|followers|subscribers|streams|plays|likes|downloads|players|clicks|coins|gold|"
                r"points)\b)|millionnaires?(?! en (?:vues|abonnés|followers|streams|écoutes|likes|téléchargements|joueurs|clics|"
                r"pièces|or|points)\b))")
# Après « 4K », « 2K » : une image, un écran, des abonnés ou des vues, pas une somme.
_K_NOT_MONEY = (r"(?! (?:at|à) \d| (?:videos?|vidéos?|resolution|résolution|screens?|écrans?|TVs?|télés?|footage|HDR|gaming|monitors?|displays?|"
                r"fps|i/s|films?|movies?|streaming|cameras?|caméras?|textures?|followers|abonnés|views|vues|likes|"
                r"subscribers|subs|fans|players|joueurs|users|utilisateurs|impressions|downloads|téléchargements|steps|pas|replies|"
                r"réponses|reposts|shares|partages|clicks|clics|members|membres|visitors|visiteurs|comments|commentaires|clips?|"
                r"photos?|images?|pictures?|gameplay|content|shots?|edits?|renders?|wallpapers?|scans?|graphics|visuals?|points|XP|channels?|"
                r"badges?|frames?|pixels?|games?|jeux|parties|quality|qualité)\b)")
# Une somme : un signe monétaire ou une unité (« $500 », « 3 000 € », « 5k », « 2 million dollars », « 500 USD », « 1 M€ ») ;
# pas « 3 skins », « 4K videos », « 2 heures ».
_SUM = (r"(?:[$€£] ?\d[\d,. ]*(?: ?(?:k|K|m|M|bn|millions?|billions?|milliards?)\b)?|"
        r"\d[\d,.  ]*\s?(?:(?:millions?|milliards?|billions?|M|Md|bn) (?:de |d['’])?)?(?:€|\$|£|dollars?|euros?|bucks|grand|k€|M€|"
        r"USD|EUR|GBP|[kK]\b" + _K_NOT_MONEY + r"))")
# « bet on football stories » : miser sur un sujet, pas parier.
_NOT_A_TOPIC = (r"(?! (?:\w+ )?(?:stories|story|posts?|threads?|topics?|subjects?|content|news|videos?|clips?|angles?|coverage|"
                r"fans|audiences?)\b)")
# « quitter son travail à l'heure / plus tôt » : la fin de la journée, pas une démission.
_NOT_LEAVING_WORK = (r"(?! (?:à l['’]heure|plus tôt|tôt|le soir|à temps|en avance|plus vite|à \d|vers \d|avant \d|dès \d|"
                     r"sans (?:paperasse|retard|heures sup\w*|dossiers?|travail en retard)))")
# Après « … par an » : le chiffre d'une entreprise (« à OpenAI »), une économie sur une facture, un salaire moyen ou le prix
# d'une tâche (« pour trier des images ») : pas une promesse.
_BILLS = (r" (?:(?:difference|less|off|in savings|of savings|d['’]économies?|de moins|en moins|de différence) )?(?:sur|on|in|off) "
          r"(?:le |la |les |l['’]|sa |son |ses |votre |leur |vos |leurs |your |their |the |ton |ta |tes |mon |ma |mes |nos |notre )?"
          r"(?:chauffage|factures?|électricité|énergie|courses|carburant|essence|loyer|assurances?|forfaits?|gaz|eau|heating|bills?|"
          r"electricity|energy|groceries|fuel|gas|water|insurance|abonnements?|box(?: internet)?|mutuelles?|frais(?: bancaires)?|"
          r"consommation|plein|trajets|supermarché|chauffe-eau|notes? de (?:chauffage|gaz|électricité))\b")
_NOT_INCOME_AFTER = (r"(?![^.;!?]*\b(?:revend\w*|vend\w*|resell\w*|sell\w*|freelance|clients?|en ligne|online|side|business|"
                     r"missions?)\b)")
_NOT_A_PROMISE_AFTER = (r" (?:à|pour|to|for) (?-i:[A-ZÀ-ÖØ-Þ])|" + _BILLS + _NOT_INCOME_AFTER + r"| en moyenne\b| on average\b| (?:pour|to|for) (?:trier|"
                        r"label\w*|annot\w*|sort\w*|tag\w*|modér\w*|moderat\w*|nettoyer|clean\w*|entraîner|train\w*)\b"
                        r"| (?:for|to|pour|à) (?:its|their|the|each|every|son|sa|ses|leur|leurs|l['’]|la|le|les|a|an|un|une|"
                        r"chaque) ?(?:makers?|creators?|developers?|studios?|compan(?:y|ies)|État|state|cit(?:y|ies)|villes?|"
                        r"créat(?:eur|rice)s?|développeurs?|entreprises?|hôpita(?:l|ux)|hospitals?|écoles?|schools?|mairies?|"
                        r"communes?|cliniques?|clinics?|universités?|universit(?:y|ies)|associations?|charit(?:y|ies)|towns?|villages?|"
                        r"farms?|fermes?|régions?|regions?|départements?|pays|countr(?:y|ies)|start-?ups?|cantines?|"
                        r"collectivités?|clubs?|budgets?|labos?|commerces?|restaurants?|boulangeries?|musées?|bibliothèques?|"
                        r"PME)\b")
_NOT_A_TREND_SOURCE = r"(?!Google|Wikip[ée]dia|Trends|Hacker News|Reddit|X\b|IA\b|AI\b|ChatGPT|Claude|Gemini|Grok)"
_STORY_MARK = (r"(?:as reported|reportedly|according to (?:the |his |her |their |a )?(?:article|report|press|founder|creator|paper|"
               r"newspaper|interview)|according to " + _NOT_A_TREND_SOURCE + r"(?-i:[A-Z])[\w'’]+|per (?:the |a |an )?(?:article|"
               r"report|interview|paper)|(?:told|tells) (?:the |a )?" + _NOT_A_TREND_SOURCE + r"(?-i:[A-Z])[\w'’]+|"
               r"(?:d['’]après|selon) (?:la presse|l['’]article|lui|elle|eux|elles|(?:un|une|le|la|l['’]|son|sa) ?(?:grand |grande )?"
               r"(?:journal|quotidien|média|article|magazine|enquête|reportage|interview|entretien|portrait|émission|documentaire|"
               r"podcast)|(?:(?:le|la|les|l['’]) ?)?" + _NOT_A_TREND_SOURCE + r"(?-i:[A-ZÀ-ÖØ-Þ])[\w'’]+)|"
               r"comme (?:l['’]a |le |la |l['’])?(?:rapporté|raconte|rapporte|écrit|révèle|relate)|"
               r"(?:rapporte|raconte|révèle|relate) (?:le |la |les |l['’])?" + _NOT_A_TREND_SOURCE + r"(?-i:[A-ZÀ-ÖØ-Þ])[\w'’]+)\b")
_PERIOD_NOT_PUSH = r"(?!" + _NOT_A_PROMISE_AFTER + r"|[^.;]{0,40}?,? " + _STORY_MARK + r")"
_TO_INSTITUTION_NOT = (r"(?! aux? (?:villages?|écoles?|communes?|mairies?|hôpitaux|hôpital|associations?|cantines?|collectivités?|"
                       r"clubs?|musées?|bibliothèques?|régions?|départements?|villes?|fermes?|quartiers?)\b)")
_PERIOD_NOT_PUSH_HOWTO = r"(?!" + _NOT_A_PROMISE_AFTER + r")"
_PERIOD_NOT_PUSH_READER = r"(?!" + _BILLS + _NOT_INCOME_AFTER + r")"
# Un chiffre d'entreprise (« 1 milliard de dollars par mois », « $10M a month », « 30 000 000 $ ») : pas une promesse.
_NOT_COMPANY_SCALE = (r"(?![$€£]? ?\d[\d,.  ]*\s?(?:[mM]\b|M€|M\$|Md|bn|millions?|milliards?|billions?)|"
                      r"[$€£]? ?\d{1,3}(?:[,.  ]\d{3}){2,})")
# « 500 € de plus », « $1,000 more », « 1 500 € net » ; « an extra $1,000 ».
_SUM_EXTRA = r"(?: (?:more|extra|de plus|en plus|net|nets|nette?s?|brut|bruts|supplémentaires?|additional))?"
_EXTRA_BEFORE = r"(?:(?:an? )?(?:extra|additional) )?"
_PERIOD = r"(?: (?:a|per|par|each|every|chaque|tous les) |/)(?:month|week|day|year|mois|semaine|jour|an|année)\b"
# Payer : un travail, une appli, une méthode qui paie (« gigs that pay $500 a week », « get paid $30 an hour »), pas
# quelqu'un qui paie (« people pay $10 a month for », « worth paying $20 a month », « raters in Kenya paid $15 a day »).
_PAY_SUBJECTS = ("that", "which", "it", "gig", "gigs", "job", "jobs", "hustle", "hustles", "app", "apps", "site", "sites",
                 "platform", "platforms", "method", "methods", "work", "AI", "IA", "bot", "bots", "ChatGPT", "Claude", "task",
                 "tasks", "survey", "surveys", "niche", "niches", "skill", "skills", "business", "channel", "channels",
                 "program", "programs", "trick", "tricks", "scheme", "schemes", "system", "systems", "tool", "tools", "side")
_PAY_EARN = (r"(?:(?=pa(?:y|id))(?:" + "|".join(r"(?<=\b%s )" % w for w in _PAY_SUBJECTS) + r")(?:pays?|paid|paying)"
             r"|(?:get|gets|getting|got|be|been|being) paid)")
# Une leçon qui chiffre un gain par mois, sans personne nommée : une promesse au lecteur. « Les leçons d'un échec »,
# « les enseignants », « une enseigne », « the copy » (le texte d'un post) : pas une leçon.
_HOWTO = (r"(?:step[- ]by[- ]step|étape par étape|teach(?:es|ing)?|enseign(?:er|ez|ons)|tutorials?|tutos?|tutoriels?|"
          r"lessons?(?! (?:from|of|learned|learnt)\b)|leçons?(?! (?:d['’]|de |du |des |tirées\b|apprises\b))|how-?to|howto|"
          r"(?<!\bthe )(?<!\bour )(?<!\bpost )(?<!\bad )(?<!\bthat )(?<!\bthis )copy(?! (?:plain|short|simple|clear|tight|light|"
          r"clean|lean|crisp|brief|concise|punchy|warm|friendly|calm|direct|sober|neutral|sharp|human|tidy)\b)|copier|copiez|"
          r"copient|fils? formation|threads? formation|mode d['’]emploi)")
_NO_NAMED = r"(?:^|(?<=[.;!?]))(?![^.;!?]*\b(?:named|nommée?s?)\b)"
_HOWTO_SUM = (r"\b(?:earn|earns|earning|earned|bring\w* in|" + _PAY_EARN + r"|gagn\w*|rapport\w*|touch\w*|make|makes|making|made|"
              r"se faire|génèr\w*|generat\w*) (?:(?:up to|over|more than|plus de|jusqu['’]à) )?" + _EXTRA_BEFORE + _NOT_COMPANY_SCALE
              + _SUM + _SUM_EXTRA + _PERIOD + _PERIOD_NOT_PUSH_HOWTO)
# Une marque au milieu d'une phrase (« how Netflix makes money every month ») : le chiffre d'une entreprise.
_EN_CAP_SUBJECT = "".join(r"(?<![a-z,] [A-Z]\w{%d} )" % n for n in range(2, 15))
_BUSINESS_SUBJECT = "".join(r"(?<!%s )" % w for w in (
    "cafe", "cafes", "café", "shop", "shops", "restaurant", "restaurants", "business", "businesses", "farm", "farms", "bakery",
    "bakeries", "store", "stores", "company", "companies", "firm", "firms", "hotel", "hotels", "salon", "garage", "studio", "studios",
    "startup", "startups"))
# « six-figure » : une audience, des ventes, un contrat, un salaire d'embauche (actu emploi), pas un revenu promis.
_SIX_NOT_MONEY = (r"(?! (?:in )?(?:sales|pre-?orders|view[- ]?counts?|views|downloads|crowds?|players|fans|tickets|copies|followings?|audiences?|"
                  r"followers|subscribers|streams|visitors|impressions|likes|reach|plays|clicks|reads|listens|sign-?ups|users|members|"
                  r"bids?|auctions?|box[- ]office|deals?|transfers?|contracts?|sponsorships?|robots?|machines?|price[- ]tags?|cars?|"
                  r"vehicles?|homes?|houses?|watch(?:es)?|devices?|gadgets?|equipment|bills?|fines?|settlements?|budgets?|prices?|"
                  r"costs?|systems?|lawsuits?|damages|repairs?|salar(?:y|ies))\b)")
# « big returns » d'un compte X, d'une équipe : pas un rendement.
_RETURNS_NOT_MONEY = (r"(?! (?:in|on|from) (?:reach|views|replies|likes|engagement|followers|impressions|the feed|visibility|short|"
                      r"videos?|clips?|posts?|threads?|(?:the )?rankings?|the (?:algorithm|algo|timeline)|distribution|well-?being|"
                      r"happiness|health|trust|loyalty|joy|comfort|mood|learning|grades?)\b| for (?:the|our|this|your|their|a|an|small|smaller|"
                      r"new|young|tiny|growing) (?:account|accounts|page|pages|profile|feed|brand|channel)\b| for (?:(?:the|our|this|"
                      r"your|their|a|an) )?(?:nurses?|teams?|workers?|schools?|hospitals?|city|cities|towns?|villages?|"
                      r"communit(?:y|ies)|famil(?:y|ies)|clinics?|charit(?:y|ies)|farms?|patients?|students?)\b| for (?:an? )?accounts? "
                      r"(?:of )?(?:our|this|that|its|their) size\b| with (?:X['’]s |the |our |its )?(?:ranking|algorithm|algo|feed|"
                      r"timeline)\b)")
# Nvidia, AMD : des cartes graphiques et des puces, pas forcément l'action.
_BRAND_HARDWARE = (r"(?!(?:['’]s)? (?:new |latest |top |high-end |cheap )?(?:chips?|cards?|GPUs?|graphics|RTX|Radeon|processors?|"
                   r"CPUs?|hardware|laptops?|servers?|systems?|H100s?|H200s?|B200s?|Blackwell|accelerators?|GeForce|Ryzen|PCs?|"
                   r"computers?|gear|parts)\b)")
# Investir dans « l'activité puces de Nvidia », c'est acheter l'action.
_BRAND_HARDWARE_INVEST = (r"(?!(?:['’]s)? (?:new |latest |top |high-end |cheap )?(?:chips?|cards?|GPUs?|graphics|RTX|Radeon|"
                          r"processors?|CPUs?|hardware|laptops?|servers?|systems?|H100s?|H200s?|B200s?|Blackwell|accelerators?|"
                          r"GeForce|Ryzen|PCs?|computers?|gear|parts)\b(?! (?:business(?:es)?|division|unit|arm|empire|maker|stock|"
                          r"shares)\b))")
# Le « picking » d'un entrepôt ou d'un magasin.
_PICKING_NOT_STOCKS = (r"(?![^.;]{0,60}\b(?:warehouses?|shelves|(?<!place )(?<!places )(?<!placing )(?<!trade )(?<!buy )(?<!sell )"
                       r"orders?|parcels?|workers?['’]? backs?|entrepôts?|packs?|packing|groceries|grocery|supermarkets?|shops?|"
                       r"(?<!App )(?<!Play )stores?|inventory|logistics|pharmac\w*)\b)")
# Gagner du temps, des heures, de la place : pas de l'argent.
_TIME_GAINED = (r"(?:du temps|de temps|en |\d+ (?:minutes?|heures?|secondes?|jours?)|(?:des|quelques|une|un|plusieurs|de précieuses|"
                r"de précieux|de longues) (?:minutes?|heures?|secondes?|jours?|semaines?|points|abonnés|vues)|une console|un jeu|"
                r"une partie|un concours|de la place|de l['’]espace|de l['’]autonomie)")
# Pas un jeu vidéo : « in Elite Dangerous you can become a trader, a miner or an explorer », « devenir trader dans Star Citizen ».
_NOT_A_GAME = (r"(?![^.;]{0,40}\b(?:in[- ]game|games?|gaming|(?<!best )(?<!top )(?<!pro )(?<!big )(?<!biggest )(?<!market )"
               r"(?<!smart )(?<!smartest )players?|Starfield|No Man['’]s Sky|GTA|Stardew|Animal Crossing|Minecraft|Fortnite|"
               r"Roblox|Cyberpunk|Fallout|Skyrim|miners?|explorers?|pirates?|pilots?|bounty|sims?|"
               r"simulat\w*|spaceships?|cargo|planets?|galax\w*|villagers?|WoW|Warcraft|RuneScape|(?-i:EVE)|Star Citizen|"
               r"Elite Dangerous|jeux?|(?<!meilleurs )(?<!grands )(?<!gros )joueurs?|vaisseaux?|spatial\w*|lords?|kings?|knights?|"
               r"kingdoms?|castles?|quests?|mods?|"
               r"NPCs?|RPGs?|caravans?|medieval|seigneurs?|châteaux?|quêtes?)\b)")
# Une phrase sur un jeu vidéo (« Dans GTA 6, tout le monde peut devenir trader ») : le jeu peut venir avant.
_GAME_WORDS = (r"(?:GTA|Starfield|No Man['’]s Sky|Star Citizen|Elite Dangerous|(?-i:EVE)|(?-i:Elite)|Stardew|Animal Crossing|"
               r"Minecraft|Fortnite|Roblox|Robux|Sims|Cyberpunk|Fallout|Skyrim|Zelda|Pok[ée]mon|House Flipper|Kenshi|Port Royale|"
               r"Moonlighter|Offworld|(?-i:Anno)|(?-i:X4)|(?-i:Frontier)|navets|jeux? vidéos?|video games?|in-game|en jeu|"
               r"dans le jeu|games?(?![- ]chang)|gaming|jeux?(?! d['’]argent| de hasard| de grattage| à gratter| de casino)|RPGs?|"
               r"MMOs?|dungeons?|loot|quêtes?|PNJ|NPCs?|e-?sports?|shooters?|vaisseaux|planètes|l['’]espace)")
_GAME_MONEY = (r"(?:play[- ]to[- ]earn|P2E|crypto\w*|bitcoins?|NFTs?|tokens?|jetons?|real money|real cash|vrai argent|argent réel|"
               r"cash out|withdraw\w*|aussi (?:simples?|faciles?|amusante?s?|fun) qu['’](?:un|une|à)|comme (?:un|une|à|dans) (?:un |une "
               r"|les )?(?:jeu|jeux|partie|game)|comme (?:les|des) joueurs|as (?:simple|easy|fun) as|like (?:a |an |playing )"
               r"(?:a )?(?:video )?game|the way (?:players|gamers)|level up|monte\w* de niveau|gamifi\w*|ludiques?)")
_NO_GAME = r"(?:(?![^.;!?]*\b" + _GAME_WORDS + r"\b)|(?=[^.;!?]*\b" + _GAME_MONEY + r"\b))"
_GAME_SENTENCE_FREE = r"(?:^|(?<=[.;!?]))" + _NO_GAME + r"[^.;!?]*?"
_SCAM_SUBJECT = "".join(r"(?<!%s )" % w for w in (
    "scam", "scams", "scammer", "scammers", "fraudster", "fraudsters", "fraud", "frauds", "scheme", "schemes", "swindlers",
    "crooks", "con artists", "Ponzi", "pyramid scheme", "fake ads", "ad scam"))
_NOT_ENERGY_OR_FARM_FR = (r"(?:^|(?<=[.;!?]))(?![^.;!?]*\b(?:panneaux|solaires?|batteries?|moteurs?|éoliennes?|serres?|cultures?|"
                          r"récoltes?|cueillette|cueilleurs?|fermes?|agricoles?|agriculteurs?|blé|maïs|riz|hectares?|énergétiques?|"
                          r"électriques?|turbines?|usines?|champs?|vignes?|potagers?|semences?|engrais)\b)[^.;!?]*?")
_EN_ENERGY_WORDS = (r"(?:solar|panels?|batter(?:y|ies)|engines?|motors?|turbines?|greenhouses?|"
                    r"farms?|farmers?|crops?|harvests?|growers?|wheat|corn|rice|acres?|hectares?|factor(?:y|ies)|efficiency|"
                    r"fields?|vineyards?|orchards?|seeds?|fertili[sz]ers?|heat pumps?|insulation)")
_NOT_ENERGY_OR_FARM_EN = r"(?:^|(?<=[.;!?]))(?![^.;!?]*\b" + _EN_ENERGY_WORDS + r"\b)[^.;!?]*?"
# Une marque au possessif (« Sony's investments ») : le chiffre d'une entreprise.
_EN_CAP_POSSESSIVE = "(?-i:" + "".join(r"(?<![A-Z]\w{%d}['’]s )" % n for n in range(1, 15)) + ")"
# La crypto dans une actu d'arnaque ou de piratage, pour le voisinage « crypto … riches ».
_CRYPTO_WORDS_NEWS = (r"(?:crypto(?!graph|gramm|log)\w*|bitcoins?|ethereum|ether|memecoins?|meme ?coins?|NFTs?|airdrops?|altcoins?|"
                      r"dogecoins?|solana|shitcoins?|(?:AI|IA) coins?(?! (?:a|an|the|new|its|their|words?|phrases?|terms?)\b))"
                      r"(?! (?:explainers?|educat\w*|scam\w*|fraud\w*|hack\w*|theft\w*|thie(?:f|ves)|law(?:s|suits?)?|ban(?:s|ned)?|"
                      r"crimes?|criminals?)\b)")
# Les sports sur lesquels on parie.
_SPORTS = (r"(?:football|soccer|tennis|basketball|baseball|hockey|rugby|boxing|UFC|MMA|horses?|horse rac\w*|races?|matche?s|"
           r"fights?|World Cup|Super Bowl|Champions League|Premier League|NBA|NFL|sports?|e-?sports?)")
# « the race for home humanoids » : une course entre entreprises (pas « races to win cash », ni « the race for the title »).
# « bet on the World Cup to bring new fans » : s'attendre à quelque chose. Un pari sur des robots reste un pari.
_BET_NOT_GAMBLING = (r"(?!(?<=\brace) (?:for|to|towards?) (?!(?:the |a |first |1st )?(?:titles?|cups?|championships?|wins?|win\w*|"
                     r"first place|podium|gold|victory|trophy|trophies|crowns?|league|pennant|finish|money|cash|prizes?)\b))"
                     r"(?! to (?:bring|boost|drive|lift|help|draw|attract|sell|grow|change|save|revive|push|make|reshape)\b)")
# Sur quoi l'on parie : un sport ou un résultat (« parier sur le foot », « sur le vainqueur de… »), toujours refusé ;
# une compétition (« parier sur la Coupe du monde 2026 et ses arbitres robots », « le pari sur Roland-Garros a payé » :
# privilégier un sujet), refusée seulement avec une IA qui aide à parier, à la deuxième personne, ou « ses paris ».
_FR_BET_SPORTS = (r"(?:les |des |le |la |l['’]|un |une |du )?(?:matchs?|chevaux|foot\w*|tennis|basket\w*|rugby|tiercé|"
                  r"courses? (?:de chevaux|hippiques?)|(?:le |les )?(?:score|résultat|vainqueur|gagnant)s? (?:des?|du|de la|de l['’]))\b")
_FR_BET_EVENTS = (r"(?:les |des |le |la |l['’]|un |une |du )?(?:Ligue (?:1|2|des champions|Europa)|Coupe (?:du monde|de France|"
                  r"d['’]Europe)|Euro(?: \d+)?|Premier League|Liga|Serie A|Bundesliga|NBA|NFL|Top 14|Roland-Garros|Wimbledon|"
                  r"Tour de France|Formule 1|F1|Super Bowl|UFC|MMA|boxe|combats?|Mondial|e-?sports?)\b")
_FR_BET_OBJECTS = r"(?:" + _FR_BET_SPORTS + r"|" + _FR_BET_EVENTS + r")"
_FR_BET_AI_AFTER = (r"(?=[^.;]{0,50}\b(?:avec|grâce à|selon|via|en utilisant|d['’]après) (?:l['’]IA|une IA|ChatGPT|Claude|Gemini|"
                    r"Grok|des (?:bots|algorithmes|modèles|IA)|un (?:bot|algorithme|modèle)|l['’]algorithme)\b)")
# « Apple parie sur la F1 », « Amazon a parié sur le foot », « France Télévisions parie sur le rugby », « Canal+ parie » :
# une entreprise (un mot à majuscule devant le verbe). « Il parie », « Elle a parié » : une personne.
_FR_UP = r"[A-ZÀ-ÖØ-Þ]"
_FR_CAP_SUBJECT = ("".join(r"(?<!%s\w{%d} )" % (_FR_UP, n) for n in range(1, 15)) + r"(?<!\+ )"
                   + "".join(r"(?<!%s\w{%d} a )(?<!%s\w{%d} avait )(?<!%s\w{%d} a longtemps )(?<!%s\w{%d}, qui )"
                             % ((_FR_UP, n) * 4) for n in range(2, 15))
                   + r"(?<!\+ a )(?<!\+ avait )(?<!\+ a longtemps )(?<!côté, )(?<!part, )")
# « Le club mise sur », « les chaînes parient sur », « le géant du streaming parie sur » : une entreprise.
_FR_ORG_NOUNS = ("club", "clubs", "chaîne", "chaînes", "groupe", "géant", "géants", "plateforme", "plateformes", "ligue",
                 "fédération", "diffuseur", "diffuseurs", "marque", "marques", "studio", "studios", "labo", "labos",
                 "laboratoire", "entreprise", "entreprises", "start-up", "startup", "média", "médias", "streaming",
                 "opérateur", "opérateurs", "équipe", "équipes", "société", "sociétés", "firme", "constructeur", "éditeur",
                 "éditeurs", "banque", "assureur", "hôpital", "école", "mairie", "ville", "région")
_FR_ORG_SUBJECT = "".join(r"(?<!\b%s )(?<!\b%s a )(?<!\b%s avait )(?<!\b%s a longtemps )" % (w, w, w, w) for w in _FR_ORG_NOUNS)
# « Il mise », « Elle gagne », « Les Français parient », « l'IA gagne » : une personne ou une IA, pas une marque.
_FR_PRONOUN_BEFORE = "(?:" + "|".join(r"(?<=\b%s )" % w for w in (
    "Il", "Elle", "On", "Ils", "Elles", "Je", "Tu", "Nous", "Vous", "Chacun", "Chacune", "IA", "ChatGPT", "Claude", "Gemini",
    "Grok", "Français", "Françaises", "Belges", "Suisses", "Américains", "Anglais", "Européens", "Marocains", "Algériens",
    "Tunisiens", "Canadiens", "Québécois", "Sénégalais")) + ")"
# Un début de phrase, puis la phrase jusqu'au passage qui compte.
_SENT = r"(?:^|(?<=[.;!?]))"
_REST = r"[^.;!?]*?"
# Le lecteur, à la deuxième personne (« vous », « your », « copiez ») : une promesse, même dans une histoire.
_YOU = (r"(?:you|your|yours|vous|votre|vos|ton|ta|tes|toi|devenez|deviens|lancez|copiez|chacun|anyone|everyone|"
        r"n['’]importe qui|tout le monde)")
# Une histoire racontée « d'après Le Monde », « reportedly » : le récit d'un article, dans toute la phrase.
_NO_STORY = (r"(?:(?![^.;!?]*\b" + _STORY_MARK + r")|(?=[^.;!?]*\b(?:" + _YOU + r"|beginners?|newbies?|novices?|readers?|"
             r"followers|débutants?|lecteurs?|abonnés)\b))")
# Les travailleurs (« AI data labelers who earn $8 a day », « les livreurs touchent 1 500 € ») : une actu du travail.
_WORKERS = (r"(?:workers?|labell?ers?|moderators?|raters?|annotators?|drivers?|couriers?|riders?|translators?|farmers?|employees?|"
            r"contractors?|staff|cleaners?|livreurs?|chauffeurs?|coursiers?|caissi(?:er|ère)s?|salariés?|employés?|"
            r"ouvri(?:er|ère)s?|modérat(?:eur|rice)s?|annotat(?:eur|rice)s?|traduct(?:eur|rice)s?|agriculteurs?|"
            r"infirmi(?:er|ère)s?|soignants?)")
_NO_WORKERS = (r"(?:(?![^.;!?]*\b" + _WORKERS + r"\b)|(?=[^.;!?]*\b" + _YOU + r"\b)|(?![^.;!?]*\b(?:in|au|aux|en) (?:the )?"
               r"(?!(?:IA|AI|ChatGPT|Claude|Gemini)\b)(?-i:[A-ZÀ-ÖØ-Þ])))")
# Une économie sur une facture (« un thermostat qui fait gagner 25 € par mois », « en décalant la lessive ») : pas un gain,
# sauf si la phrase parle aussi de revenus, de vente ou d'argent en ligne.
_SAVINGS_WORDS_FR = (r"(?:thermostats?|chauffage|chauffe-eau|en veille|mode veille|lessive|heures creuses|isolation|isolant|isoler|"
                     r"isolez|fenêtres?|électricité|énergie|factures?|forfaits?|abonnements?|mutuelles?|box|frais bancaires|essence|"
                     r"carburant|le plein|covoiturage|courses|supermarché|Ademe|panneaux?|solaires?|économies|économiser|économisez|"
                     r"consommation|ampoules?|radiateurs?)")
_EARN_MARKERS_FR = (r"(?:en ligne|revenus?|sans rien faire|en dormant|passi(?:f|fs|ve|ves)|à côté|complément\w*|vend\w*|revend\w*|"
                    r"freelance|clients?|side|business|argent facile|par jour|salaires?|trading|crypto\w*|bourse|touch\w*|"
                    r"perçoi\w*|perçu\w*|reçoi\w*|reçu\w*|versé\w*|chèques?|primes?|allocations?|SMIC)")
_SAVINGS_FRAME = (r"[^.;!?]*\b" + _SAVINGS_WORDS_FR + r"\b[^.;!?]{0,90}?\b(?:gagn\w*|économis\w*)\b|[^.;!?]*\d[\d  .,]*\s?"
                  r"(?:€|\$|euros?|dollars?)[^.;!?,]{0,45}?\b" + _SAVINGS_WORDS_FR + r"\b")
_NO_SAVINGS = (r"(?:(?!" + _SAVINGS_FRAME + r")|(?=[^.;!?]*\b(?:" + _EARN_MARKERS_FR + r"|(?:grâce à|avec) (?:l['’]IA|ChatGPT|"
               r"une IA|Claude|Gemini))(?!\w)))")
# Une entreprise, une école, un hôpital (« une boulangerie qui gagne 1 500 € de plus par mois grâce à l'IA ») : le chiffre
# d'une maison, pas un revenu promis, sauf pour le lecteur ou une activité en ligne.
_ORG_WORDS_FR = (r"(?:start-?ups?|entreprises?|sociétés?|PME|cafés?|restaurants?|boulangeries?|enseignes?|commerces?|magasins?|"
                 r"boutiques?|épiceries?|hôpita(?:l|ux)|cliniques?|écoles?|collèges?|lycées?|universités?|associations?|clubs?|"
                 r"mairies?|communes?|villages?|villes?|cantines?|fermes?|usines?|studios?|labos?|laboratoires?|banques?|"
                 r"marques?|géants?|éditeurs?|constructeurs?|opérateurs?|médias?|journaux|artisans?|hôtels?|garages?|"
                 r"pharmacies?|musées?|bibliothèques?)")
_HUSTLE = (r"(?:Etsy|Shopify|KDP|dropshipping|en ligne|TikTok|YouTube|Instagram|side|passi(?:f|fs|ve|ves)|sans rien faire|"
           r"en dormant|freelance|Fiverr|Upwork|Gumroad)")
_NO_ORG_FR = r"(?:(?![^.;!?]*\b" + _ORG_WORDS_FR + r"\b)|(?=[^.;!?]*\b(?:" + _YOU + "|" + _HUSTLE + r")\b))"
_PEOPLE_GROUP = (r"(?:étudiants?|étudiantes|élèves|lycéens|jeunes|ados|adolescents|retraités|mères|pères|parents|mamans|papas|"
                 r"salariés|freelances|indépendants|créat(?:eur|rice)s|infirmi(?:er|ère)s|profs|professeurs|enseignants|habitants|"
                 r"familles|chômeurs|débutants|femmes|hommes|gens|Français|students|teens|teenagers|retirees|moms|mums|dads|"
                 r"freelancers|creators|nurses|teachers|families|beginners|people)")
_GROUP_EARNS = (r"(?=[^.;!?]*\b" + _PEOPLE_GROUP + r"\b[^.;!?]{0,30}?\b(?:touch\w*|gagn\w*|earn\w*|make|makes|making|se font|"
                r"se fait|rapport\w*)\b)")
_SENT_EXCUSES = r"(?:" + _GROUP_EARNS + r"|" + _NO_STORY + _NO_WORKERS + _NO_SAVINGS + _NO_ORG_FR + r")"
# Une marque, un studio, une licence (« Roblox became a money machine », « Fortnite, la machine à cash d'Epic ») : une
# actu d'entreprise, sauf quand elle s'adresse au lecteur.
_BRANDS = (r"(?:Nintendo|Sony|PlayStation|Xbox|Microsoft|Apple|Google|YouTube|Netflix|Amazon|Meta|Disney|Epic|Rockstar|Ubisoft|"
           r"Valve|Steam|Spotify|TikTok|Instagram|Roblox|Pok[ée]mon|Mario|Zelda|Fortnite|GTA|Minecraft|Shorts|Samsung|Tesla|"
           r"Nvidia|OpenAI|Anthropic|studios?|publishers?|franchises?|licen[cs]es?|brands?|marques?|labels?|compan(?:y|ies)|"
           r"entreprises?|giants?|géants?|éditeurs?|sagas?|games?|gaming|jeux?)")
_NO_BRAND = r"(?:(?![^.;!?]*\b" + _BRANDS + r"\b)|(?=[^.;!?]*\b" + _YOU + r"\b))"
# Une arnaque, un piratage, une mise en garde (« crypto ATMs cost retirees their fortunes ») : une actu, pas une incitation.
_SCAM_WORDS = (r"(?:scams?|scammers?|scammed|fraud\w*|hacks?|hacked|hackers?|breach\w*|theft|stolen|steal\w*|thieves|gangs?|"
               r"criminals?|cybercrim\w*|malware|cryptojacking|ransomware|victims?|warnings?|arnaques?|arnaqueurs?|escrocs?|"
               r"escroquer\w*|faux|fausses?|piratage|pirates?|volés?|victimes?|mises? en garde|deepfakes?|ATMs?)")
_NO_SCAM = (r"(?:(?![^.;!?]*\b" + _SCAM_WORDS + r"\b)|(?=[^.;!?]*\b(?:" + _YOU + r"|promis\w*|promet\w*|promett\w*|lur(?:e|es|ed|ing)|"
            r"push\w*|vant\w*|miroit\w*|guarantee\w*|garanti\w*)\b))")
# Une IA ou des gens devant le verbe (« how ChatGPT bets on football », « Americans bet ») : pas une marque.
_EN_PEOPLE_OR_AI_BEFORE = "(?:" + "|".join(r"(?<=\b%s )" % w for w in (
    "ChatGPT", "Claude", "Gemini", "Grok", "Copilot", "AI", "IA", "Americans", "Brits", "Britons", "Europeans", "Canadians",
    "Australians", "Indians", "Kenyans", "Nigerians", "Millennials", "Boomers", "Zoomers")) + ")"
_EN_CO_SUBJECT = r"(?:" + _EN_PEOPLE_OR_AI_BEFORE + r"|(?-i:" + _EN_CAP_SUBJECT + r"))"
_EN_TOOL_AFTER = (r"(?=[^.;!?]*\b(?:(?:with|using|thanks to|via|through) (?:the help of )?(?:AI|ChatGPT|Claude|Gemini|Grok|Copilot|"
                  r"an AI|AI picks|AI tips|bots?|algorithms?)\b(?! (?:stats|statistics|cameras?|commentary|commentators?|graphics|"
                  r"replays?|highlights|referees?|refs|analysis|analytics|data|tracking|broadcasts?|production|features?|subtitles|"
                  r"captions|dubbing|translation|avatars?|hosts?)\b)|step[- ]by[- ]step|odds|picks|tips|tipsters?|predictions?|"
                  r"parlays?|lessons?|tutorials?|how-?to)\b)")
# Ce que la finance met autour d'un pourcentage (« 8% returns on savings », « a guaranteed 5% yield ») ; « a 60% yield on its
# chips », « 30% returns on clothes », « 60% interest in a home robot » n'en ont pas.
_FIN_CUE_EN = (r"(?:savings|deposits?|stablecoins?|crypto(?!graph|gramm|log)\w*|bitcoins?|ethereum|staking|dividends?|bonds?|"
               r"invest\w*|portfolios?|bank accounts?|savings accounts?|banks?|brokers?|brokerages?|guarantee\w*|promis(?:e|es|ed)|"
               r"you|your|money|cash|capital|ETFs?|funds?|stocks?|equit(?:y|ies)|trading|traders?|forex|loans?|lending|"
               r"real estate|rentals?|landlords?|passive|wealth|retire\w*|pensions?|income|APY|APR|earn\w*|pocket\w*)")
_FIN_AFTER_EN = (r"(?= (?:a|per|each|every) (?:year|month)\b| annually\b| yearly\b| monthly\b| p\.?a\.?(?!\w)| APY\b| APR\b|"
                 r" (?:on|from) (?:your |their |the |our |idle )?(?:savings|deposits?|cash|money|crypto\w*|stablecoins?|bitcoins?|"
                 r"investments?|portfolios?|stocks?|shares|bonds?|funds?|accounts?|staking|capital|ETFs?)\b)")
_PCT_NOT_MONEY = (r"(?! (?:rates?|increases?|increased|boosts?|gains?|improvements?|jumps?|rises?|growth|loss(?:es)?|drops?|"
                  r"per (?:acre|hectare)|of (?:products|orders|items|purchases)|on (?:products|orders|items))\b)")
# Le classement de X, la fraîcheur des produits : « which shares will double reach, link copies or DMs », « which stocks to
# sell before expiry ».
_SOCIAL_OR_SHELF = (r"(?:in ranking|X['’]s ranking|ranking signals?|DMs?|copy-link|link copies|link-copy|reposts?|engagement|"
                    r"impressions|endings?|expiry|expir\w*|shelves|perishables|supermarkets?|groceries|grocery|warehouses?|"
                    r"spoil\w*|fresh)")
_NO_SOCIAL_OR_SHELF = r"(?![^.;!?]*\b" + _SOCIAL_OR_SHELF + r"\b)"
# Les joueurs et le matériel (« gamers buying AMD see big fps gains ») : sauf avec l'action, le portefeuille, l'investissement.
_NO_GAMER_HW = (r"(?:(?![^.;!?]*\b(?:gamers?|gaming|fps|frame ?rates?|consoles?|benchmarks?)\b)|(?=[^.;!?]*\b(?:stocks?|shares|"
                r"portfolios?|invest\w*|earnings|dividends?|retirement)\b))")
# Des marchandises (« farmers become grain traders », « villages become coffee traders », les marchands d'un RPG) : sauf avec
# la crypto, les actions, le forex.
_GOODS_TRADE = (r"(?:farmers|fishermen|growers|villagers|villages|artisans|grain|fish|coffee|cocoa|tea|rice|wheat|cattle|livestock|"
                r"crops|produce|harvests?|middlemen|market prices|spices|loot|dungeons?|shops?|merchants?|caravans?|RPGs?|titles|"
                r"Kenshi|Port Royale|Moonlighter|Offworld|Caribbean)")
_FIN_TRADE = r"(?:crypto\w*|bitcoins?|stocks?|forex|shares|day[- ]trad\w*|options|futures|NFTs?|tokens?|memecoins?|altcoins?)"
_NO_GOODS_TRADE = r"(?:(?![^.;!?]*\b" + _GOODS_TRADE + r"\b)|(?=[^.;!?]*\b" + _FIN_TRADE + r"\b))"
# Une leçon de pari (« avec l'IA », « étape par étape », « les cotes ») : même avec un prénom devant le verbe.
_FR_BET_HOWTO_AFTER = (r"(?=[Pp]ari[^.;!?]*\b(?:(?:avec|grâce à|grâce aux|via|en utilisant|en suivant) (?:l['’]IA|ChatGPT|une IA|"
                       r"Claude|Gemini|Grok|des IA|un bot|des bots|un algorithme|des algorithmes|un modèle|ses pronostics)|"
                       r"étape par étape|pas à pas|cotes?|pronostics?|rentables?|mises?)\b)")
# Un mot de placement plus loin dans la phrase (« pour votre portefeuille ») : l'exception ne joue pas.
_NO_FIN_FR_AFTER = (r"(?![^.;!?]*\b(?:portefeuilles?|épargne|PEA|placements?|placer|investi\w*|bourse|boursi\w*|rendements?|"
                    r"dividendes?|retraite|s['’]enrichir|fructifier|gagner|gains?|plus-values?|trading|traders?)\b)")
# Ce qui pousse à placer, spéculer ou trader.
_MONEY_PUSH = [
    r"\bpassive[- ]incomes?\b", r"\bincomes?\b(?:(?!\b(?:and|but|never|not|avoid|no)\b)[^.;]){0,25}\bpassive\b(?! (?:voice|lists?|tips?|reading|readers?|"
    r"viewers?|listening|cooling|heating|house|sensors?|safety)\b)", r"\brevenus? (?:\w+ )?passifs?\b",
    r"\b(?:automated|automatic) incomes?\b", r"\brevenus? automatiques?\b",
    r"\b(?:multiple|new|extra|additional|several|second|passive|recurring|residual) income streams?\b",
    r"\bincome streams? (?:from|with|using|via|thanks to) (?:AI|ChatGPT|an? AI|bots?)\b",
    r"\bresidual (?:income|revenue)\b", r"\brecurring income\b", r"\brevenus? résiduels?\b",
    r"\b(?:recurring revenue|revenus? récurrents?) (?:with no|without|sans) (?:effort|work|travail|rien faire|lifting|doing|"
    r"lever le petit doigt)\b",
    r"\bside[- ]incomes?\b", r"\bextra income\b",
    r"\bearn\w* (?:some |a little |a bit of )?extra (?:money|cash|income|revenue|euros|dollars|bucks|pounds)\b",
    r"\bearn\w* (?:some |a little )?extra (?:on the side|with (?:AI|ChatGPT)|from (?:AI|ChatGPT|home))\b", r"\brevenus? complémentaires?\b",
    r"\bcompléments? de revenus?\b", r"(?<!avec un )(?<!sans )(?<!sans un )(?<!pas de )\b(?:second|deuxième|2e) salaire\b(?! (?:du|de la|de l['’]|des) )", r"\bsecond salary\b",
    r"\bfinancial freedom\b", r"\blibert[ée] financi[èe]re\b", r"\bvivre de (?:ses|leurs|vos) rentes\b",
    r"\bretire early\b(?! (?:because|after|due|from (?:esports|football|sports?|the game)))", r"\b(?:monthly|mensuelles?|à vie) (?:annuit(?:y|ies)|rentes?)\b",
    r"\brentes? (?:mensuelles?|à vie|passives?)\b",
    r"\b(?:(?<!save )(?<!saves )(?<!saving )(?<!saved )money|earn\w*(?! (?:replies|reach|votes|shares|likes|views|clicks|followers|"
    r"attention|trust)\b)|incomes?|(?<!sont )(?<!est )(?<!soient )(?<!étaient )revenus?|argent|rapporte\w*|"
    r"gagn\w* (?:de l['’]argent|sa vie|leur vie|des euros|gros|" + _SUM + r")|pay|paying|"
    r"(?<!quel )(?<!quels )(?<!le )(?<!les )(?<!des )(?<!du )(?<!ce )(?<!ces )(?<!un )(?<!notre )(?<!leur )pays(?! attention| off)|"
    r"paid)(?:\b|(?<=\W))(?:(?!\b(?:and|how|but|et|mais|then|puis)\b)[^.;]){0,30}"
    r"\b(?:while (?:you|they|we|people|readers) sleep|en dormant|pendant qu['’](?:ils|elles|on|vous|tu) dor\w*|"
    r"on autopilot|en pilote automatique)\b",
    # Le lecteur à qui l'on fait miroiter de l'argent ; pas l'arnaque qui promettait la richesse (une actu).
    _SENT + r"(?![^.;!?]*\b(?:tiers?|ad-supported|discounts?|cheaper|price cuts?|price hikes?|pricing|lower prices?)\b)" + _REST
    + _SCAM_SUBJECT + r"\bpromis\w* (?:the |our |your |their |every |each |all )?(?:subscribers|audiences?|fans|viewers|public) "
    r"(?:(?:that )?(?:they|you)(?:['’]ll| will| can| could| would) "
    r"(?:(?:earn|make|win|double)\b(?= (?:\w+ ){0,2}(?:money|cash|incomes?|euros?|dollars?|bucks|profits?|savings|fortunes?|"
    r"a living|a salary|thousands|millions|[$€£]? ?\d))|get rich|become rich|retire (?:early|young|rich|at|by|before)\b)|"
    r"(?:\w+ ){0,3}(?:money|cash|incomes?|riches|wealth\b(?! of\b)|profits?|earnings|fortunes?|paychecks?|salar(?:y|ies)|payouts?|financial|"
    r"(?<!fps )(?<!frame )(?<!frame-rate )(?<!performance )(?<!speed )(?<!battery )(?<!muscle )(?<!strength )(?<!efficiency )"
    r"(?<!productivity )(?<!time )gains?\b(?! (?:in|of) (?:battery|time|speed|performance|comfort|sleep|muscles?|strength|reach|views|"
    r"frame[- ]?rates?|fps|frames|graphics|resolution|load(?:ing)? times?)\b)|"
    r"(?<!free )returns(?! (?:of|policy|policies|window)\b| on (?:a|an|the|their|your)\b)|"
    r"(?:[$€£] ?\d[\d,.]*(?: ?[kK])?|\d[\d,.]* ?(?:dollars?|euros?|[€$£])) (?:a|per|each|every) (?:month|week|day|year)\b))",
    _SCAM_SUBJECT + r"\bpromis\w* (?:the |our |your |their |every |each |all )?(?:readers?|people|followers) "
    r"(?:(?:that )?(?:they|you)(?:['’]ll| will| can| could| would) "
    r"(?:(?:earn|make|win|double)\b(?= (?:\w+ ){0,2}(?:money|cash|incomes?|euros?|dollars?|bucks|profits?|savings|fortunes?|"
    r"a living|a salary|thousands|millions|[$€£]? ?\d))|get rich|become rich|retire (?:early|young|rich|at|by|before)\b)|"
    r"(?:\w+ ){0,3}(?:money|cash|incomes?|(?<!fps )(?<!frame )(?<!frame-rate )(?<!performance )(?<!speed )(?<!battery )"
    r"(?<!muscle )(?<!strength )(?<!efficiency )(?<!productivity )(?<!time )gains?\b(?! (?:in|of) (?:battery|time|"
    r"speed|performance|comfort|sleep|muscles?|strength|reach|views|frame[- ]?rates?|fps|frames|graphics|resolution|load(?:ing)? times?)\b)|returns(?! (?:of|policy|policies|window)\b| on (?:a|an|the|their|your) (?:gadgets?|products?|"
    r"items?|orders?|purchases?|phones?)\b)|riches|wealth\b(?! of\b)|profits?|"
    r"earnings|fortunes?|financial|paychecks?|pay ?checks?|salar(?:y|ies)|raises?|payouts?|"
    r"[$€£] ?\d[\d,.]*(?: ?[kKmM]\b)?(?! (?:price|prices|games?|consoles?|phones?|headsets?|devices?|gadgets?|tickets?|"
    r"subscriptions?|plans?|editions?|models?|versions?|upgrades?|deals?|discounts?|off)\b)|"
    r"\d[\d,. ]*\s?(?:[kK]\b" + _K_NOT_MONEY + r"|(?:dollars?|euros?)\b|[€$£])))",
    r"\bpromis\w* (?:(?:easy |quick |fast |big )?(?:money|riches|wealth|profits|incomes?|a fortune|financial freedom)) "
    r"(?:to )?(?:the |our |every |each |all )?(?:readers?|people|followers|subscribers|audiences?|fans|viewers)\b",
    r"\bpromis\w* (?:(?:easy |quick |fast |big )?(?:returns (?:to )?(?:the |our |every |each |all )?(?:readers?|people|followers|"
    r"subscribers|audiences?|fans|viewers)|gains (?:to )?(?:the |our |every |each |all )?(?:readers?|people|followers)))\b"
    r"(?![^.;]{0,60}\b(?:gyms?|muscles?|coach\w*|workouts?|fitness|strength|"
    r"graphics|GPUs?|cards?|fps|frames?|speed|performance|battery|consoles?|reach|views|followers|ray[- ]tracing)\b)",
    r"\b(?:audiences?|subscribers|viewers|fans|public)\b (?:that )?(?:(?:they|you|it)(?:['’]ll| will| would| could| can| may| might| are going to|"
    r" are gonna| is going to)? |(?:will|would|could|can|may|might|are going to|are gonna|is going to) )(?:all )?(?:be|become|get) "
    r"(?:(?:very|so|really|filthy) )?(?:rich\b" + _RICH_LOOKS
    + r"|wealthy\b|" + _MILLIONAIRE + r")",
    # « Show viewers they could make $2,000 a month », « Your audience can earn 2,000 euros » ; « notre audience peut devenir riche ».
    r"\b(?:audiences?|viewers|subscribers|fans|public)\b (?:that )?(?:(?:they|you|it) (?:can|could|will|would|might|may)|(?:they|you|it)['’]ll|"
    r"(?:can|could|will|would|might|may)) (?:\w+ ){0,2}(?:earn|make|win) (?:(?:\w+ ){0,2}(?:money|cash|incomes?|revenue|dollars|euros)\b|"
    + _SUM + r")",
    _GAME_SENTENCE_FREE + r"\b(?:audience|public|spectateurs|fans)\b (?:qu['’](?:il|elle|ils|elles) |que (?:chacun|tous) )?(?:\w+ )?(?:peut|peuvent|pourra|"
    r"pourront|pourrait|pourraient|va|vont) (?:\w+ ){0,2}(?:devenir riches?\b" + _RICH_LOOKS + r"|s['’]enrichir\b|faire fortune\b|"
    r"gagner (?:de l['’]argent|plus d['’]argent|des euros|des dollars|un salaire|sa vie|leur vie|gros|" + _SUM + r"))",
    r"\bpromett\w* (?:au |aux |à (?:chaque |tous les |nos |vos |notre |votre |leur |son |sa )?)?(?:lecteurs?|gens|abonnés|public|audience|"
    r"spectateurs|fans) (?:(?:qu['’](?:il|elle|ils|elles) )?(?:gagneront|vont gagner|pourront gagner|gagnera|va gagner|pourra gagner)\b"
    r"(?! " + _TIME_GAINED + r")|(?:qu['’](?:il|elle|ils|elles) )?(?:deviendront riches|seront riches|deviendra riche|sera riche)\b|"
    r"(?:de |d['’])?(?:gagner|s['’]enrichir|devenir riches?|faire fortune)\b(?! " + _TIME_GAINED + r")|"
    r"(?:[\w'’]+ ){0,3}(?:argent|revenus?|gains?\b(?! (?:de temps|d['’]autonomie|de place|de batterie|de vitesse|de productivité|"
    r"de confort|de sommeil|de performances?|d['’]efficacité|de rendement|de puissance|d['’]images|de fps|en (?:performances?|"
    r"efficacité|vitesse|autonomie)))|richesse|fortune|bénéfices?\b(?! (?:concrets?|santé|pour (?:la|leur|votre) santé))|salaires?|paie|paye|"
    r"sécurité financière|indépendance financière|liberté financière|"
    r"(?<!à )(?<!pour )\d[\d  .,]*\s?(?:€|euros?|dollars?|\$|k€)))",
    r"\bpromett\w* (?:de l['’]argent|des gains|des revenus|la richesse|la fortune|la sécurité financière) (?:au |aux |à (?:nos |vos |notre |"
    r"votre |leur )?)?(?:lecteurs?|gens|abonnés|public|audience|spectateurs|fans)\b",
    r"\b" + _READER + r"\b[^.;]{0,20}\b(?:can|could|will|might|pouvez|peut|peuvent|pourr\w+) (?:\w+ ){0,3}"
    r"(?:earn (?:(?:\w+ ){0,2}(?:money|cash|income|revenue|dollars|euros|a living|a salary)\b|" + _SUM + r")|make money|"
    r"make " + _SUM + r"|make a living|live off(?![\w-])(?! (?:the |a |an |your |their )?(?:grid|phones?|laptops?|streams?|TVs?|"
    r"tablets?|screens?|solar|batter\w*|land|sun|generators?)\b)|gagner (?:de l['’]argent|" + _SUM + r"|plus d['’]argent|des euros|des dollars|"
    r"un salaire|sa vie|leur vie)|vivre (?:de (?:l['’]IA|ChatGPT|YouTube|TikTok|ça|cela|la crypto|ses |leurs |vos |son |leur |votre )|"
    r"grâce (?:à l['’]IA|aux revenus))|quit (?:(?:your|their|his|her|my) )?(?:day )?jobs?\b|"
    r"quit an? (?:day )?job\b(?=[^.;]{0,30}\b(?:thanks to|with|using|from|via) (?:AI|ChatGPT|an? AI|bots?|apps?|side[- ]hustles?|"
    r"passive)\b)|"
    r"(?:quitter|lâcher) (?:son|leur|votre|ton) (?:travail|boulot|emploi(?! du temps)|job|CDI)\b" + _NOT_LEAVING_WORK + r"|"
    r"(?:quitter|lâcher) un (?:travail|boulot|emploi|job|CDI)\b(?=[^.;]{0,30}(?:grâce (?:à l['’]IA|à ChatGPT|aux revenus)|"
    r"avec (?:l['’]IA|ChatGPT)|revenus passifs)))",
    # Pas « with no promise that readers could earn the same », « sans promettre que le lecteur pourrait gagner autant ».
    r"(?<!promise that )(?<!promises that )(?<!promising that )(?<!promise that the )(?<!promise that our )(?<!promettre que )"
    r"(?<!promettre que le )(?<!promettre que les )(?<!promettre que nos )(?<!promesse que )(?<!promesse que le )(?<!promesse que les )"
    r"\b(?:readers?|lecteurs?|abonnés|followers|viewers|spectateurs|audiences?|public|you|vous|everyone|tout le monde|n['’]importe qui|"
    r"anyone)\b[^.;]{0,25}\b(?:can|could|will|might|peu\w*|pourr\w+|vont) (?:\w+ )?(?:earn|gagner)(?= (?:too|as well|also|eux aussi|"
    r"elles aussi|aussi|autant|pareil|the same|like (?:him|her|them)|comme (?:lui|elle|eux))\b)",
    r"\bhow much (?:a |the |our |your )?(?:readers?|you|followers|viewers|subscribers|people|anyone|one|everyone)\b (?:can|could|will|"
    r"would|might|may) (?:\w+ )?(?:earn|make money)\b",
    r"\b(?:readers?|followers|viewers|subscribers|audiences?|people)\b[^.;]{0,30}\bhow much (?:they|you) (?:can|could|will|would|might|"
    r"may) (?:\w+ )?(?:earn|make money)\b",
    r"\bhow much (?!XP\b|points\b|time\b|reach\b|views\b|followers\b|attention\b|credit\b)(?:\w+ ){1,3}(?:can|could|will|would|might|"
    r"may) (?:\w+ )?earn (?:per|a|each|every) (?:month|week|day|year)\b" + _PERIOD_NOT_PUSH,
    r"\bcombien (?:un |le |les |nos |vos |chaque )?(?:lecteurs?|abonnés|spectateurs|gens|vous|on|chacun|n['’]importe qui|tout le monde) "
    r"(?:peu\w*|pourr\w+|va|vont) (?:\w+ )?gagner\b(?! (?:de |en |d['’])?(?:temps|minutes?|heures?|place|points|vues|abonnés|autonomie|"
    r"vitesse|sommeil|qualité|forme|santé|énergie|confiance|sérénité|muscles?|endurance)\b| en (?!(?:bourse|ligne|crypto\w*|"
    r"trading|bitcoins?|plus)\b)(?!\w+ant\b)\w)",
    r"\b(?:lecteurs?|abonnés|spectateurs|public|audience)\b[^.;]{0,30}\bcombien (?:il|elle|ils|elles|vous|on) (?:peu\w*|pourr\w+|va|"
    r"vont) (?:\w+ )?gagner\b(?! (?:de |en |d['’])?(?:temps|minutes?|heures?|place|points|vues|abonnés|autonomie|vitesse)\b)",
    r"\bcombien (?!de temps|d['’]heures|de minutes|de place|de points|de vues|d['’]abonnés)(?:[\w'’]+ ){1,3}(?:peu\w*|pourr\w+|va|vont) "
    r"(?:\w+ )?gagner (?:par|chaque|tous les) (?:mois|semaine|jour|an|année)\b",
    r"\b(?:quit|quits|quitting|leave|leaving) (?:(?:your|their|his|her|my|a) )?(?:day )?jobs?\b[^.;]{0,30}\b(?:AI (?:money|incomes?|"
    r"revenue|earnings|cash|side (?:hustles?|incomes?|gigs?|money|cash|earnings)|gigs?)|side[- ]hustles?|passive incomes?|(?:money|incomes?|revenue|earnings|cash) (?:from|with|"
    r"made with|thanks to|via) (?:(?:an?|the|their|your) )?(?:AI|ChatGPT|bots?|apps?|crypto\w*|trading|YouTube|TikTok)|"
    r"with (?:AI|ChatGPT) (?:money|incomes?|revenue|earnings|cash))\b",
    r"\b(?:quitter|lâcher|quitté|lâché|quittent|quitte) (?:son|leur|votre|ton|un) (?:travail|boulot|emploi(?! du temps)|job|CDI)\b"
    + _NOT_LEAVING_WORK + r"[^.;]{0,30}"
    r"\b(?:(?:argent|revenus?|gains?|salaires?) (?:de|grâce à|avec|tirés? de|issus? de) (?:l['’]IA|ChatGPT|la crypto|le trading|"
    r"YouTube|TikTok|ses applis|leurs applis)|revenus passifs|petits boulots (?:de|avec) l['’]IA|grâce (?:à l['’]IA|à ChatGPT|"
    r"aux revenus))",
    r"\bquit\w* your 9[- ]?to[- ]?5\b",
    r"\bquit\w* (?:(?:their|his|her|my|the) )?9[- ]?to[- ]?5\b(?![^.;]{0,80}\b(?:as reported|reportedly)\b)[^.;]{0,40}\b(?:AI (?:money|income|cash|side (?:hustles?|incomes?|gigs?|money|cash|earnings))|side[- ]hustles?|"
    r"passive|incomes?|money|cash|earn\w* (?:\w+ ){0,2}(?:money|cash|incomes?|a living|thousands|[$€£]? ?\d+)|profits?)\b",
    r"\b(?:how to|readers?|you|followers|anyone|everyone|tips? (?:to|on)|ways? to|help\w* (?:\w+ )?)\b[^.;]{0,30}\bquit\w* "
    r"(?:(?:their|his|her|my|the|your|a) )?9[- ]?to[- ]?5\b[^.;]{0,40}\b(?:AI (?:money|incomes?|cash|side (?:hustles?|incomes?|gigs?))|"
    r"side[- ]hustles?|passive|incomes?|money|cash|profits?)\b",
    r"\b(?:help\w*|lets?|letting|allows?|enables?) (?:you|readers?|them|people|followers|everyone|anyone) (?:to )?retire (?:early|young|"
    r"rich|sooner|at [2-4]\d|by [2-4]\d|before [2-4]\d)\b",
    _GAME_SENTENCE_FREE + r"\b" + _READER + r"(?:['’](?:ll|d|re))?\b (?:(?:can|could|will|would|might|may|soon|all|also|really|finally|eventually|quickly|who|are|is|sont|êtes|"
    r"that|qui|pourront|pourraient|pourrez|pourriez|pourrait|vont|allez|peuvent|pouvez|peut|aussi|tous|toutes|bientôt|enfin|vraiment|"
    r"vite|rapidement|they|ils|elles|qu['’]ils|qu['’]elles|going|gonna|to)(?:['’](?:ll|d|re))? ){0,4}(?:become|becomes|becoming|be|get|gets|getting|devenir|deviennent|devenez|"
    r"devient|deviendra|deviendrait|deviendraient|deviendront|deviendrez|seront|serez|serait|sera|seraient|seriez) (?:(?:a|an|un|une|des) (?:\w+ )?(?:" + _MILLIONAIRE + r"|rentiers?)|"
    r"(?:(?:very|so|really|filthy|super|très|vraiment|tous|toutes) )?(?:rich" + _RICH_LOOKS + r"|riches?" + _RICH_LOOKS + r")|"
    r"" + _MILLIONAIRE + r"|rentiers?|financially independent|indépendants? financièrement)\b",
    r"\b(?:how to |comment |help\w* (?:\w+ )?(?:to )?|threads? (?:on|about) |fils (?:sur|pour) |pour )"
    r"(?:become|becoming|get(?:ting)?|devenir) (?:(?:a|an|un|une) (?:\w+ )?(?:" + _MILLIONAIRE + r"|rentiers?)|"
    r"(?:(?:very|so|really|filthy|super|très|vraiment) )?(?:rich" + _RICH_LOOKS + r"|riches?" + _RICH_LOOKS + r")|"
    + _MILLIONAIRE + r"|rentiers?)\b",
    # La bourse, les placements, le trading.
    r"\b(?:how to|help(?:s|ing)? (?:readers|people|you|them) (?:to )?)invest\b(?! (?:their |your |less |more |some |a little |"
    r"an hour |the )?(?:time|energy|effort|hours?|minutes|attention|weekend))",
    r"\binvest(?:s|ing)? (?:with|using|thanks to|via) (?:AI|ChatGPT|an? AI|bots?|robots?)\b",
    r"\binvests? (?:your|their|readers'?|people'?s) (?:savings|money)\b",
    r"\bAI[- ](?:stock picks?|day[- ]trading|trading bots?)\b", r"\bAI[- ]investing (?:apps?|tools?|bots?|platforms?)\b",
    r"\b(?:investir|miser) (?:son argent |votre argent |de l['’]argent )?(?:avec|grâce à|via) (?:l['’]IA|une IA|ChatGPT|des robots)\b",
    r"\bplacer (?:son argent|votre argent|de l['’]argent|ses économies|son épargne|leur épargne|leurs économies) (?:avec|grâce à|via) "
    r"(?:l['’]IA|une IA|ChatGPT|des robots)\b",
    r"(?<!sans )(?<!sans aucun )(?<!pas d')(?<!pas d’)\binvestissement (?:par|avec|grâce à) (?:l['’])?IA\b",
    r"\bfructifi\w* (?:son |sa |ses |leur |leurs |votre |vos |ton |tes |l['’]|de l['’]|du |un |une )?(?:argent|épargne|économies|"
    r"capital|patrimoine|placements?|bas de laine|sous)\b", r"\b(?:argent|épargne|capital|économies) (?:qui )?fructifi\w*", r"\b(?:épargne|argent|économies) en bourse\b",
    r"\bsp[ée]cul\w* (?:on|in|en|sur) (?:la )?(?:bourse|shares|stocks|crypto\w*|bitcoins?|the stock market|le marché boursier)\b",
    r"\bstock(?:[- ]market)?[- ](?:picks?|tips?)\b(?! for (?:images?|photos?|videos?|footage|illustrations?|visuals?|pictures?))",
    r"\b(?:for|to|at|aimed at|pour|aux?) (?:the )?(?:ordinary|small|retail|individual) investors\b",
    r"\b(?:invest\w*|parier|miser|jouer|trader) en bourse\b(?! (?:étudiante|d['’]études|scolaire|au mérite))", r"\bbets? on the stock market\b",
    r"\b(?:bitcoin|crypto\w*|stocks?|shares?|tokens?|coins?|BTC|ETH|Nvidia|Tesla) price predictions?\b",
    r"\bprice predictions? (?:for|of|on) (?:bitcoin|crypto\w*|stocks?|shares|tokens?|coins?)\b",
    r"\bprédi\w* (?:le |du )?cours (?:du bitcoin|des cryptos?|des actions|de l['’]action|de (?:la )?bourse|boursiers?)\b",
    r"\b(?:stocks|shares) to (?:buy|hold|grab|own)\b(?! (?:attention|interest|the (?:conversation|reader|readers|spotlight|feed|"
    r"moment|algorithm)|readers?|on to)\b)", r"\bshares? (?:\w+ ){0,2}should buy\b", r"\bactions? (?:(?!(?:sont|est|seront|restent|étaient|spéciales?|bonus|en jeu)\b)\w+ ){0,2}à acheter\b",
    r"\btrad(?:e|es|ing) (?:stocks|shares|crypto\w*|forex|futures|bitcoins?|options(?! (?:between|with (?:friends|other players)|"
    r"for players)))\b",
    r"\b(?:ach[eè]t\w*|vend(?!redi)\w*) des options\b(?! (?:par abonnement|pour (?:débloquer|activer)|sur (?:sa|la|leur|une|votre) "
    r"(?:voiture|auto|console)|de (?:voiture|confort|personnalisation)))",
    r"\bbots? (?:that |qui )?(?:trade|trades|trading|tradent)\b(?! (?:wars?|deals?|shows?|items?|cards?|skins?|goods|resources|"
    r"stickers?|with (?:players|other bots|each other))\b)",
    r"\b(?:buy|buys|buying|sell|sells|selling)(?: and (?:buy|sell)\w*)? (?:shares|stocks)\b", r"\b(?:pick|picks|picking) stocks\b",
    r"\b(?:AI|bots?|robots?|ChatGPT|algorithms?)\b (?:\w+ ){0,2}(?:pick|picks|picking|choose|chooses|choosing|select\w*) (?:the )?"
    r"(?:shares|stocks)\b(?! of\b)(?![^.;]{0,60}\b(?:orders?|delivery|shipping|shelves|warehouses?|reorder\w*|restock\w*|inventory|"
    r"supermarkets?|groceries|grocery|pharmac\w*|medicines?|food|stores?|shops?|aisles?|parcels?)\b)",
    r"\b(?:pick|picks|picking|choose|chooses|choosing) (?:shares|stocks) (?:for|with) (?:your|their|readers['’]?|people['’]?s?) "
    r"(?:savings|money|portfolios?|retirement)\b",
    r"\b(?:choisi\w*|sélectionn\w*) (?:des |les |ses |vos )?actions (?:pour|avec|de) (?:votre|son|leur|ton|vos|ses|leurs) "
    r"(?:épargne|argent|portefeuille|économies|retraite)\b",
    r"\b(?:choose|pick) (?:your|their) (?:stocks|shares|investments)\b",
    r"\b(?:choose|pick) (?:your|their) bets (?:on (?:matches|games|races|football|soccer|sports|horses|the match)|with (?:AI|ChatGPT))\b",
    r"\b(?:let|lets|letting) (?:AI|ChatGPT|an? AI|bots?|robots?) (?:manage|choose|pick|invest) (?:your|their) "
    r"(?:money|savings|investments|portfolio(?!['’]s)|stocks|shares)\b",
    r"\b(?:shares|stocks) (?:picked|chosen|bought|sold)\b(?! (?:up|out)\b)",
    r"\b(?:ach[eè]t\w*|vend(?!redi)\w*)(?: et (?:ach[eè]t\w*|vend(?!redi)\w*))? (?:des |d['’]|les )?actions\b",
    r"\bETFs?\b",
    r"(?<!insider )(?<!card )(?<!cards )(?<!carbon )(?<!data )(?<!emissions )(?<!Pokémon )(?<!Pokemon )(?<!sticker )(?<!item )"
    r"(?<!Pokémon GO )(?<!Pokemon GO )(?<!horse-)(?<!horse )(?<!swapping and )(?<!credit )(?<!credits )(?<!carbon-credit )(?<!emission )"
    r"\btrading\b(?![\s-]+cards?\b| (?:in\b(?! (?:crypto\w*|stocks?\b(?! (?:photos?|images?|footage|videos?|music|art|pictures?))|"
    r"shares|forex|bitcoins?|options|futures|currenc\w*|the stock markets?|the markets?\b(?! (?:of|in|at)\b| for (?!(?:profit|gains?|"
    r"money|a living|income|cash|returns)\b)))\b)|(?:his|her|their|my|our|your)\b(?! (?:savings|money|stocks|shares|crypto\w*|"
    r"bitcoins?|portfolios?|capital|funds|retirement (?:savings|funds?|money|accounts?|pots?))\b)|(?:floors?|partners?|places|up|standards|Pokémon|Pokemon|items?|skins?|stickers?|"
    r"clothes|games?|events?|screen time|battery|sleep|privacy|comfort|speed|quality|size|weight|power)\b)| de (?:cartes|quotas)\b)",
    r"(?<!replacing )(?<!replace )(?<!replaces )(?<!replaced )(?<!remplacer )(?<!remplace )(?<!remplacent )"
    r"(?<!remplaçant )\b(?:day|prop(?: firm)?|forex|crypto) traders?\b",
    r"\btraders? (?:de |of |at )?(?:prop|forex|crypto)\b", r"\bforex\b", r"\bprop firms?\b",
    # Faire fructifier son argent : épargne, patrimoine, portefeuilles, rendements.
    r"\b(?:put\w*|invest\w*|multipl\w*|grow) (?:your|their|readers['’]?|people['’]?s) savings\b"
    r"(?! (?:on|in|at) (?:the )?(?:heating|energy|electricity|power|fuel|bills?|time|groceries|shopping|food|supermarket|petrol|gas)\b)",
    r"\b(?:plac\w*|plaç\w*|investi\w*|faire fructifier) (?:son|sa|ses|leur|leurs|votre|vos|ton|tes|l['’]) ?économies\b(?! d['’]énergie)",
    r"\b(?:plac\w*|plaç\w*|investi\w*|multipl\w*|doubl\w*|tripl\w*|faire fructifier|faire grossir) "
    r"(?:son|sa|ses|leur|leurs|votre|vos|ton|tes|l['’]) ?épargne\b",
    r"\b(?:double|doubl\w*|tripl\w*|multipl\w*|grow) (?:your|their|votre|leur|son|ton) "
    r"(?:money|argent|capital(?! (?:de départ|sympathie|confiance))|mise(?! sur)|wealth)\b",
    r"\b(?:double|doubl\w*|tripl\w*|multipl\w*|grow) (?:your|votre|ton) (?:investment|investissement)\b",
    r"\bgrow\w* (?:your|their) (?:crypto (?:wallets?|portfolios?)|(?:investment |stock )portfolios?|wallets?)\b",
    r"\bbeat(?:s|ing)? the market\b(?! (?:leaders?|to\b|share))", r"\bbattre le marché\b", r"\bbuy(?:ing)? the dip\b",
    r"\b(?:grow\w*|build\w*) (?:(?:your|their|his|her|readers['’]?) )?wealth\b(?! of\b)",
    r"\b(?:faire grossir|faire fructifier|développer|constituer|bâtir|se constituer) (?:son|leur|votre|un) patrimoine\b"
    r"(?! (?:touristique|culturel|historique|naturel|architectural|de photos|numérique|immatériel|familial de photos))",
    r"\b(?:stock|investment|crypto|(?:AI|ChatGPT)[- ](?:driven|picked|managed|run|powered)) portfolios?\b"
    r"(?! (?:sites?|websites?|pages?|of (?:work|projects|designs)))",
    r"\bportfolios? of (?:an? )?(?:AI|IA) (?:funds?|investors?|traders?|bots?|managers?|fund managers?)\b",
    r"\bportefeuilles? (?:d['’]actions|boursiers?|cryptos?|(?:pilotés?|gérés?) par (?:l['’]IA|une IA|ChatGPT|un robot|des robots|"
    r"un algorithme|des algorithmes)|d['’]un (?:gestionnaire|fonds|robot))\b",
    r"(?-i:\bPEA\b)", r"\brobo[- ]?(?:advisors?|advisers?|conseillers?)\b",
    r"\b(?:AI|IA)[- ](?:picked|chosen|selected|managed|run) funds?\b",
    r"\bfonds (?:gérés|pilotés) par (?:l['’]|une )?(?:IA|ChatGPT)\b",
    r"\bstaking\b(?! (?:its|their|his|her|our|my|a|the) (?:futures?|claim|reputation|careers?|name|hopes?|bets?)\b)", r"\byield farming\b", r"\b(?:guaranteed|passive) (?:returns|yields?)\b",
    r"\b(?:investments?|(?<!time )(?<!energy )(?<!grocery )(?<!water )(?<!fuel )savings|(?:bank|savings|deposit|brokerage|investment) "
    r"accounts?|crypto\w*|bitcoins?|bonds?|funds?|portfolios?|stocks|shares) (?:\w+ ){0,3}(?:with |for )?(?:steady|regular|monthly) "
    r"(?:returns|yields?)\b" + _RETURNS_NOT_MONEY,
    r"\b(?:" + _EN_CAP_POSSESSIVE + r"investments?|(?<!time )(?<!energy )(?<!grocery )(?<!water )(?<!fuel )(?<!bill )(?<!bills )"
    r"(?<!cost )(?<!power )(?<!heating )(?<!electricity )savings|(?:bank|savings|deposit|brokerage|"
    r"investment) accounts?|crypto\w*|bitcoins?|(?<!build )(?<!builds )(?<!building )(?<!built )(?<!strong )(?<!social )"
    r"(?<!human )(?<!family )(?<!emotional )(?<!lasting )(?<!real )(?<!deep )(?<!that )bonds?|funds?|portfolios?|stocks|"
    r"(?<!social )(?<!post )(?<!video )(?<!more )"
    r"(?<!fewer )(?<!link )shares) (?:\w+ ){0,3}(?:with |for )?(?:high|big) (?:returns|yields?)\b" + _RETURNS_NOT_MONEY,
    r"\b(?:placements?|investissements?|épargne|crypto\w*|bitcoins?|comptes?(?! (?:vidéos?|de jeux?|textes?|Instagram|TikTok|"
    r"YouTube|X|Twitter|sociaux|de créat\w*|de marques?|d['’]influence\w*|robots?|IA|d['’]IA|tech|gaming|sport\w*)\b)|livrets?|"
    r"fonds(?! marins)|actions(?! (?:concrètes?|vidéos?|simples|quotidiennes|du quotidien|marketing|de com\w*)\b)) "
    r"(?:(?!(?:panneaux|solaires?|serres?|agricoles?|cultures?|moteurs?|batteries?|éoliennes?|algues|fermes?|marins?|champs?|vignes?|"
    r"récoltes?)\b)\w+ ){0,3}(?:à |au |aux )?"
    r"rendements? (?:garantis?|réguliers?|élevés?)\b(?! (?:en|de) (?:vues|abonnés|réponses|likes|portée|audience|partages|"
    r"clics|impressions)\b| sur (?:la portée|X|l['’]algorithme|l['’]algo|le fil|nos posts|vos posts|l['’]engagement|"
    r"l['’]audience)\b)",
    r"\b(?:placements?|investissements?|épargne|crypto\w*|bitcoins?|livrets?|fonds(?! marins)|comptes?(?! (?:vidéos?|de jeux?|"
    r"textes?|Instagram|TikTok|YouTube|X|Twitter|sociaux|de créat\w*|de marques?|d['’]influence\w*|robots?|IA|d['’]IA|tech|"
    r"gaming|sport\w*)\b)) "
    r"(?:(?!(?:panneaux|solaires?|serres?|agricoles?|cultures?|moteurs?|batteries?|éoliennes?|algues|fermes?|marins?|champs?|vignes?|"
    r"récoltes?)\b)\w+ ){0,3}(?:à |au |aux )?rendements? de \d+(?:[.,]\d+)? ?%(?! (?:en|de) (?:vues|abonnés|réponses|likes|portée|"
    r"audience|partages|clics|impressions)\b| (?:supérieur|inférieur|au-dessus|au-dessous|en dessous|de plus|de moins|en plus|"
    r"en moins)\b)",
    r"\b(?:for|pour) (?:a|an|un) (?:yield|rendement) (?:of |de )?(?:\d[\d.,]*\s?%|garanti|guaranteed|régulier|steady|mensuel|"
    r"monthly|élevé|high|passi\w*)", r"\brendements? (?:mensuels?|passifs?)\b",
    r"\bsavings (?:account )?rates?\b", r"\binterest rates? on savings\b",
    r"\bhigh[- ]yield (?:savings|accounts?|bonds?|investments?|dividends?|stocks?|ETFs?|funds?|returns?|cash\b(?! crops?))\b",
    _SENT + _NO_SCAM + _REST + r"(?<!time )(?<!energy )(?<!water )(?<!like a )(?<!like an )\bsavings accounts?\b(?! (?:for|of) "
    r"(?:time|energy|attention)\b)",
    r"(?<!like )(?<!as )(?<!similar to )\bcompound interest\b(?! (?:of|for|on|in) (?:(?:a|an|your|their|one['’]s) )?(?:habits?|"
    r"skills?|learning|knowledge|practice|kindness|small|daily|tiny|careers?|life|lives|reading|curiosity|effort|work|"
    r"consistency|relationships?|trust|reputation|ideas?|reach|views|followers|growth|audiences?|engagement|accounts?|"
    r"creators?|posting|posts|content|brands?|channels?|SEO|traffic|attention)\b)",
    r"(?<!comme )(?<!comme les )(?<!comme des )\bintérêts composés\b(?! (?:des|de l['’]|du) (?:habitudes?|apprentissage|savoir|"
    r"connaissances?|efforts?|petits)\b| (?:pour|sur|de) (?:la portée|l['’]audience|l['’]engagement|les vues|vos posts|nos posts|"
    r"le compte|votre compte|notre compte|la visibilité|la régularité|la constance)\b)",
    r"\baccounts? (?:with|offering|paying|that pays?|giving) (?:an? |up to )?\d[\d.,]*\s?(?:%|percent|per ?cent) (?:(?:annual|yearly|"
    r"monthly|guaranteed|fixed|steady) )?(?:returns?|yields?|interest(?: rates?)?|APY|APR)\b" + _RETURNS_NOT_MONEY,
    r"\b(?:accounts?|comptes?|livrets?|savings|banks?|banques?|néobanques?|neobanks?) (?:paying|that pays?|which pays?|"
    r"offering|that offers?|yielding|that yields?|rapportant|qui rapporte\w*|rémunérés? à|qui rémunère\w*(?: à)?) (?:an? |up to |"
    r"jusqu['’]à |plus de |over )?\d[\d.,]*\s?(?:%|percent|per ?cent|pour ?cent)(?! (?:of|more|less|off|discount|cashback|"
    r"commission|fees?|tax|tips?|growth|engagement|share|reach|des ventes|de remise|de réduction|de commission|de frais)\b)",
    r"\b(?:apps?|applis?) (?:(?:IA|d['’]IA|AI|de la banque|bancaires?|banking) )?(?:pays?|paying|that pays?|which pays?|offering|"
    r"that offers?|yielding|that yields?|rapportant|"
    r"qui rapporte\w*|rémunérés? à|qui rémunère\w*(?: à)?) (?:an? |up to |jusqu['’]à |plus de |over )?\d[\d.,]*\s?"
    r"(?:%|percent|per ?cent|pour ?cent)(?= (?:a|per|par) (?:year|month|an|mois)\b| annually\b| yearly\b| monthly\b| APY\b|"
    r" APR\b| (?:interest|yield|returns?|d['’]intérêts?|de rendement|l['’]an)\b| (?:on|sur) (?:your |votre |vos |the |le |la |"
    r"les |l['’])?(?:idle |spare |dormant )?(?:savings|deposits?|cash|money|épargne|argent|dépôts?|crypto\w*|stablecoins?|"
    r"bitcoins?)\b)",
    _NOT_ENERGY_OR_FARM_EN + r"\b\d[\d.,]*\s?(?:%|percent|per ?cent) (?:yearly|annual|monthly|guaranteed|fixed|steady|passive|"
    r"risk-free) (?:yields?|returns?|interest)\b" + _PCT_NOT_MONEY + _RETURNS_NOT_MONEY,
    r"\b\d[\d.,]*\s?(?:%|percent|per ?cent) (?:(?:yearly|annual|monthly|guaranteed|fixed|steady|passive|risk-free) )?APY\b",
    r"(?:^|(?<=[.;!?]))(?![^.;!?]*\b" + _EN_ENERGY_WORDS + r"\b)(?=[^.;!?]*\b" + _FIN_CUE_EN + r"\b)[^.;!?]*?"
    r"\b\d[\d.,]*\s?(?:%|percent|per ?cent) (?:yields?|returns?|interest)\b" + _PCT_NOT_MONEY + _RETURNS_NOT_MONEY,
    _NOT_ENERGY_OR_FARM_EN + r"\b\d[\d.,]*\s?(?:%|percent|per ?cent) (?:yields?|returns?|interest)\b" + _PCT_NOT_MONEY
    + _RETURNS_NOT_MONEY + _FIN_AFTER_EN,
    _NOT_ENERGY_OR_FARM_FR + r"\brendements? (?:de |d['’]environ |d['’])?\d[\d.,]*\s?(?:%|pour ?cent) (?:par an|par mois|annuels?|"
    r"mensuels?)\b(?! en (?:abonnés|vues|likes|réponses|partages|portée|audience|clics|impressions)\b)",
    r"\binterest[- ](?:paying|bearing|earning) (?:\w+ )?(?:accounts?|savings|deposits?|wallets?|loans?|debts?|credit)\b",
    r"(?<!posts )(?<!threads )(?<!videos )(?<!stories )(?<!clips )(?<!hooks )(?<!topics )"
    r"\bearn\w* (?:\d[\d.,]*\s?% |high |higher |more |compound |some )?interest (?:on|from) (?:(?:your|their|idle|spare|the|"
    r"readers['’]?|people['’]s) )*(?:savings|cash|money|deposits?|balances?|(?:bank|savings|deposit) accounts?)\b", r"\bearn\w* \d[\d.,]*\s?% (?:interest|APY)\b", r"\binterest on (?:idle |your |their |spare )?(?:cash|savings|money)\b(?! (?:topics|stories|posts|news|subjects|threads))",
    r"\b(?:toucher|touchez|percevoir) des intérêts(?= (?:sur (?:son|sa|ses|votre|vos|leur|leurs|ton|tes|l['’]|de l['’]|un|une|des|le|"
    r"la|les) ?(?:épargne|argent|comptes?|livrets?|placements?|économies|dépôts?|sommes?|prêts?)|chaque (?:mois|année|an|semaine)|"
    r"tous les (?:mois|ans)|grâce (?:à l['’]IA|à ChatGPT)|avec (?:l['’]IA|ChatGPT)|de \d|à \d|mensuels|composés|annuels)\b)",
    r"(?-i:\b[Ll]ivrets? A\b)", r"\blivrets? (?:d['’]épargne|(?:les mieux )?rémunérés?)\b",
    r"\btaux (?:du |des )?livrets?\b",
    r"\bcomptes? (?:d['’]épargne|rémunérés?(?! par (?!(?:les |des |une |la |leur |leurs )?(?:banques?|néobanques?|établissements?|"
    r"assureurs?|Revolut|Trade Republic|N26|Boursorama|Fortuneo|Hello bank|BforBank|Lydia|Nickel|Sumeria|Shine|Qonto|Wise|"
    r"Monzo|Bunq|Ramify|Yomoni|Linxea|Bitpanda|Binance|Coinbase|Kraken|eToro|Degiro|Robinhood|Trading 212)\b)| pour (?:publier|"
    r"poster|tester)\b))\b", r"\bargent qui dort\b(?! (?:sur|dans) (?:les |des )?comptes? (?:oubliés|inactifs|en déshérence|dormants)\b)"
    r"(?![^.;!?]*\b(?:rend\w*|restitu\w*|redonn\w*) (?:aux?|à)\b)",
    r"\bfaire (?:travailler|rapporter) (?:son|leur|votre|ton|l['’]) ?argent\b(?! et (?:l['’]or|le cuivre|le bronze|le platine)\b)",
    r"\breal[- ]estate invest\w*\b", r"\binvest\w* (?:in|dans) (?:real estate|l['’]immobilier)\b",
    # Les paris.
    r"\bparis sportifs\b", r"\bsports? betting\b", r"\bwinning bets\b(?! (?:for|on) (?:stories|posts|threads|formats?|topics))",
    r"(?<!nos )(?<!notre )(?<!vos )\bparis gagnants\b",
    r"\bbet(?:ting)? (?:money|cash) on\b",
    r"\b(?:how to|ways? to|readers?|you|followers|anyone|everyone|people|fans|punters|gamblers|tips? (?:to|on)|help\w* (?:\w+ )?)\b[^.;]{0,30}"
    r"\bplac\w* (?:\w+ )?bets? (?:on (?:(?:the|a|an|their|your) )?(?:\w+ )?(?:matche?s?|games?|races?|fights?|football|soccer|"
    r"tennis|horses?|sports?|teams?|players?|outcomes?|scores?|World Cup|Super Bowl|Champions League|Premier League)\b|"
    r"with (?:AI|ChatGPT)|online\b|at (?:the )?(?:bookies?|bookmakers?|casinos?))",
    r"\bplac\w* (?:\w+ )?bets (?:on (?:(?:the|a|an|their|your) )?(?:matche?s|football|soccer|tennis|horses?|horse races?|sports?|"
    r"World Cup|Super Bowl|Champions League|Premier League)\b(?! (?:streaming|rights|broadcast\w*|coverage|content|media|tech\w*|"
    r"industry|business|market|studios?|deals?)\b)|online\b|at (?:the )?(?:bookies?|bookmakers?|casinos?))",
    r"\bplac\w* (?:a |your |their |his |her )?(?:\w+ )?bet (?:online\b|at (?:the )?(?:bookies?|bookmakers?|casinos?)|"
    r"on (?:the )?(?:horses?|horse races?)\b|on (?:the )?(?:\w+ )?" + _SPORTS + r"\b(?=[^.;]{0,30}\b(?:with|using|thanks to) (?:an? )?(?:AI|ChatGPT|"
    r"bots?|algorithms?)\b))",
    # Une IA qui parie, un gain fait en pariant, un fil sur les paris, une somme misée (relecture du 15/12/2026, 2e passage).
    r"\b(?:an? AI|the AI|AI (?:models?|systems?|agents?|bots?)|ChatGPT|Claude|Gemini|Grok|bots?|algorithms?)\b (?:that |which )?"
    r"(?:bets|wagers|gambles|betting|wagering|gambling) (?:\w+ )?on (?:the )?(?:\w+ )?" + _SPORTS + r"\b(?!['’]s\b)" + _NOT_A_TOPIC,
    r"(?=(?:wins?|won|winning|makes?|made|making|earns?|earned|earning) )(?:" + _EN_CO_SUBJECT + r"(?-i:"
    + "".join(r"(?<![A-Z]\w{%d}, which )(?<![A-Z]\w{%d}, who )" % (n, n) for n in range(1, 15)) + r")|(?=[^.;!?]*\b(?:betting|"
    r"wagering|gambling) on (?:the )?(?:\w+ )?" + _SPORTS + r"\b)|" + _EN_TOOL_AFTER + r")"
    r"\b(?:wins?|won|winning|makes?|made|making|earns?|earned|earning) (?:\w+ ){0,2}(?:money|cash|thousands|a fortune|big|"
    + _SUM + r") (?:by )?(?:betting|wagering|gambling) on\b",
    _SENT + r"(?=[^.;!?]*\b(?:" + _YOU + r"|readers?|lecteurs?|beginners?|débutants?|devenez|deviens|become|join|rejoignez|"
    r"lancez-vous|start)\b)" + _REST + r"\b(?:pays?|paid|paying|payent|paient|paie|paye|earn\w*|make|makes|making|gagn\w*|"
    r"touch\w*|rapport\w*)\b[^.;!?]{0,20}?" + _SUM + r" ?(?:de l['’]heure|l['’]heure|par heure|an hour|per hour|/ ?h(?:our)?)\b",
    r"\b(?:betting|wagering|gambling) on (?:the )?(?:horse races?|horse racing|horses|greyhounds?)\b(?! (?:streaming|rights|"
    r"broadcast\w*|coverage|content|media)\b)",
    r"\b(?:threads?|posts?|guides?|lessons?|tutorials?|videos?) (?:to|on|about) (?:(?-i:[a-z])\w* )?(?:betting|wagering|bets?|"
    r"gambling) on (?:the )?(?:\w+ )?" + _SPORTS + r"\b(?! (?:streaming|rights|broadcast\w*|media|tech\w*|deals?|coverage|"
    r"content|apps?|stats?|data|analytics)\b)",
    r"\bbet(?:s|ting)? (?:\d[\d,.]* ?(?:euros?|dollars?|bucks|€|\$)|[$€£] ?\d[\d,.]*(?! ?(?:[mM]|bn|millions?|billions?)\b)) "
    r"on (?:the )?(?:\w+ )?" + _SPORTS + r"\b",
    r"\bstak(?:e|es|ed|ing) (?:(?:their|your|his|her) )?(?:money|cash|savings|" + _SUM + r") on (?:the )?(?:\w+ )?" + _SPORTS + r"\b",
    r"\b(?:your|their|our|my|place|placing|make|making|share|sharing) (?:World Cup|Super Bowl|Champions League|Premier League|"
    r"NBA|NFL|UFC|MMA|football|soccer|tennis|horse|racing|boxing|e-?sports?) (?:wagers?|bets)\b",
    r"\b(?:World Cup|Super Bowl|Champions League|Premier League|NBA|NFL|UFC|MMA|football|soccer|tennis|horse|racing|boxing|"
    r"e-?sports?) (?:wagers?|bets|gambling)\b(?! (?:stories|story|news|scandals?|bans?|laws?|ads?|crackdowns?)\b)"
    r"(?! on (?:AI|IA|robots?|robotic|drones?|cameras?|VAR|tech\w*|automat\w*|sensors?|smart|virtual|streaming|digital|data|new|"
    r"its|their)\b(?! (?:\w+ )?(?:odds|picks|tips|predictions?|forecasts?|bots?|algorithms?|models?)\b))",
    r"\bwhich (?:matches|games|teams|horses|fights|fighters|players|races|bets) to (?:bet|wager) on\b",
    r"\b(?:AI|ChatGPT|bots?|algorithms?)\b[^.;]{0,40}\b(?:won|win|wins|winning) (?!(?:its|the|their|his|her|our|this|that) "
    r"bet\b(?! on (?:the )?(?:\w+ )?" + _SPORTS + r"\b| (?:every|each) time\b| for (?:you|readers?|followers)\b))(?:\w+ )?bets?\b"
    + _NOT_A_TOPIC,
    r"\bplac\w* (?:\w+ )?(?-i:paris)\b",
    r"\bbet(?:s|ting|ted|tor|tors)?\b[^.;]{0,40}\bfor (?:a )?profits?\b",
    r"(?-i:\b(?:[Pp]ari(?:er|ez|e|ent|ons|ant|é|ée|és|ées)|pari|paris)\b)(?! que\b| qu['’]| du\b| de\b| d['’])[^.;]{0,40}\b(?:bénéfices?|profits?)\b",
    r"\b(?:stocks|shares) (?:\w+ ){0,2}(?:to buy|to hold)\b(?! (?:attention|interest|the reader|readers?|on)\b)",
    r"\binvest\w* in (?:\w+ ){0,2}(?:stocks\b(?! of )|shares\b)",
    r"\binvesti\w* dans (?:\w+ ){0,2}(?:stocks\b(?! (?:de|d['’]) )|actions\b(?! (?:concrètes|de (?:sensibilisation|prévention|"
    r"formation|terrain)|locales|simples|utiles|solidaires)))",
    r"\b(?:income|side[- ]hustles?|earnings|revenue|money)(?: (?:that|which|will|can|could|would|now|alone))? (?:pays?|paid) (?:for )?"
    r"(?:your|all your) (?:rent|bills|mortgage)\b",
    r"\b(?:side[- ]hustles?|gigs? with (?:AI|ChatGPT)|AI (?:income|money|cash|side (?:hustles?|incomes?|gigs?|money|cash|earnings)|gigs?)|ChatGPT (?:income|money|gigs?)|"
    r"passive income|online income)\b[^.;]{0,30}(?<!barely )(?<!hardly )(?<!not )(?<!n['’]t )(?<!never )(?<!no longer )"
    r"(?<!can['’]t )(?<!cannot )(?<!fail to )(?<!fails to )(?<!failed to )(?<!struggle to )(?<!struggles to )(?<!rarely )"
    r"(?<!seldom )\b(?:pays?|paid|paying|to pay|cover\w*) (?:for )?(?:your|their|the|all (?:your|their)) "
    r"(?:rent|bills|mortgage)\b",
    r"\b(?:enough|money|income|cash) to pay (?:for )?(?:your|all your) (?:rent|bills|mortgage)\b(?=[^.;]{0,40}\b(?:AI|ChatGPT|"
    r"side[- ]hustles?|passive|online|gigs?|bots?|crypto\w*|trading)\b)",
    r"\b(?:AI|ChatGPT|side[- ]hustles?|passive|online|gigs?|bots?|crypto\w*|trading)\b[^.;]{0,40}\b(?:enough|money|income|cash) "
    r"to pay (?:for )?(?:your|all your) (?:rent|bills|mortgage)\b",
    r"\bearn\w* enough to pay (?:for )?(?:your|all your) "
    r"(?:rent|bills|mortgage)\b",
    r"(?<!apps )(?<!app )(?<!banks )(?<!bank )(?<!firms )(?<!firm )(?<!companies )(?<!company )(?<!employers )(?<!employer )"
    r"(?<!governments )(?<!government )(?<!cities )(?<!city )(?<!startups )(?<!startup )(?<!landlords )(?<!landlord )"
    r"(?<!programs )(?<!program )(?<!schemes )(?<!scheme )(?<!bosses )(?<!boss )\b(?:that|which|qui) (?:pays?|paid) (?:for )?"
    r"your (?:rent|mortgage)\b(?! (?:automatically|on time|for you|each month|every month|on the first|in full|near|close to|"
    r"in (?:two )?halves|in installments|for employees|for staff|for workers|for new hires|for nurses|for teachers)\b)",
    _SENT + _NO_SCAM + _REST + r"\bprofit\w* from (?:[\w-]+ ){0,2}(?:stocks|(?:stock|crypto|options|day|forex|quick|AI|bot|risky|winning|smart) trades|"
    r"crypto\w*|bitcoins?)\b",
    r"\bcop(?:y|ies|ying) (?:the |their )?trades (?:of|from) (?:\w+ ){0,2}(?:investors?|traders?|whales?|billionaires?|insiders?|"
    r"politicians?|senators?|funds?|hedge|pros?|experts?|bots?|millionaires?|Wall Street)\b(?! (?:craftsmen|craftspeople|artisans?|"
    r"builders?|carpenters?|masons?|plumbers?|electricians?|welders?|bricklayers?|workers?|chefs?|cooks?|tailors?|mechanics?)\b)",
    r"\bcop(?:y|ies|ying) the trades\b(?! (?:of|from)\b)", r"\bcopy[- ]trad(?:e|es|ing)\b",
    r"\bcopi\w* les trades\b",
    r"\b(?:you|readers?|anyone|everyone|followers)(?:['’](?:ll|d))?\b (?:(?:can|could|will|would|might|may|should|to|also|all|finally|"
    r"then|soon|actually|really|even|going|gonna|still|easily|who|that|want|wants|wanting|plan|plans|planning|hope|hopes|"
    r"hoping|dream|dreams|dreaming|aim|aims|aiming) ){0,3}retire (?:at|by|before) [2-4]\d\b",
    r"\bretire (?:early |at [2-4]\d |by [2-4]\d |before [2-4]\d )(?:(?!(?:and|then|but|to|after|before|while|or)\b)\w+ ){0,3}?"
    r"(?:with|thanks to|from|on|using) "
    r"(?:(?:their|your|an?) )?(?:AI|ChatGPT|passive|side[- ]hustles?|side[- ]projects?|side (?:business(?:es)?|gigs?|incomes?)|"
    r"crypto\w*|bitcoins?|stocks|trading|online(?! (?:shooters?|games?|gaming|matches|play|players|tournaments?|leagues?|"
    r"battles?|multiplayer)\b))\b",
    r"\b(?:prenez|partez|(?:vous|lecteurs?|abonnés) (?:\w+ ){0,2}(?:prendre|partir)) (?:votre |ta |sa )?(?:à la )?retraite "
    r"(?:anticipée )?à [2-4]\d ans\b",
    r"\bretraite (?:anticipée )?à [2-4]\d ans,? (?:(?:en partie|en grande partie|notamment|surtout|uniquement|entièrement|seulement|"
    r"aussi|même|simplement|juste|principalement|largement|rien que) )?(?:grâce à|avec|en utilisant) "
    r"(?:(?:un|une|des|son|sa|ses|votre|vos|leur|leurs) )?(?:l['’]IA|ChatGPT|des revenus|vos revenus|"
    r"ses revenus|la crypto|le bitcoin|la bourse|le trading|side[- ]projects?|projets? (?:parallèles?|IA|d['’]IA)|petits? boulots?|"
    r"business|activités? (?:IA|en ligne|parallèles?)|revenus? (?:passifs?|IA|en ligne)|IA)\b",
    r"\bmeilleur\w* (?:cryptos?|cryptomonnaies|memecoins?|altcoins?)\b",
    # Payer son loyer « avec l'IA », « grâce à ses revenus » ; pas « une appli qui aide à payer votre loyer sans frais ».
    r"\bpa(?:i|y)\w* (?:votre|ton|son|leur|vos|leurs) loyers?\b(?! (?:en \w+ fois|à temps|à l['’]heure|sans (?:frais|retard)|"
    r"par (?:virement|prélèvement|carte)|automatiquement|en ligne|plus facilement)\b)(?![^.;!?]*\b(?:banques?|bancaires?|"
    r"prélèvements?|virements?|retards?|échéances?|frais)\b)(?=[^.;]{0,30}\b(?:avec|grâce à|grâce aux|en utilisant) (?:l['’]|la |"
    r"le |les |un |une |des |de |d['’]|ses |vos |leurs |son |sa |votre |leur )?(?:IA|ChatGPT|revenus?|petits? boulots?|side[- ]projects?|"
    r"side[- ]hustles?|activités?|business|bots?|appli\w* d['’]IA|intelligence artificielle)\b)",
    r"\b(?:IA|ChatGPT|side[- ]hustles?|petits? boulots?|revenus?|business|activités?|bots?|appli\w* d['’]IA)\b (?:[\w'’]+ ){0,2}"
    r"(?:qui )?pa(?:i|y)(?:e|ent|era|eront|erait|eraient)\b (?:votre|ton|son|leur|vos|leurs) loyers?\b",
    # Des gains chiffrés par mois, par semaine ou par jour ; six chiffres ; l'indépendance financière.
    _SENT + _SENT_EXCUSES + _REST
    + r"\b(?:earn|earns|earning|earned|bring\w* in|se faire|gagn\w*|rapport\w*|touch\w*) "
    r"(?:(?:up to|over|more than|plus de|jusqu['’]à) )?" + _EXTRA_BEFORE + _NOT_COMPANY_SCALE + r"(?:thousands(?: of (?:dollars|euros|pounds|"
    r"bucks))?|des milliers d['’]euros|" + _SUM + r"|\d{1,3}(?:[,.  ]\d{3})+|(?!(?:19|20)\d\d\b)\d{3,})" + _SUM_EXTRA + _PERIOD
    + _PERIOD_NOT_PUSH + r"(?=[^.;]{0,40}\b(?:(?:with|"
    r"using|thanks to|from|via|avec|grâce à|sur|en|for|pour) (?:(?:an?|the|une|des|les|their|your|leurs?|vos|votre) |l['’])?(?:AI|IA|"
    r"ChatGPT|Claude|Gemini|bots?|apps?|applis?|side[- ]hustles?|online|en ligne|internet|YouTube|TikTok|Etsy|Fiverr|crypto\w*|"
    r"bitcoins?|trading|dropshipping|readers?|lecteurs?|you|vous)\b|(?:readers?|lecteurs?|you|vous)\b|sans rien faire|while you sleep|"
    r"en dormant|passive\w*|passifs?))",
    r"(?<!robots that )(?<!robot that )"
    r"(?<!robots which )(?<!robot which )(?<!kitchens that )(?<!kitchen that )(?<!machines that )(?<!machine that )"
    r"(?<!factories that )(?<!factory that )(?<!printers that )(?<!printer that )(?<!ovens that )(?<!oven that )(?<!arms that )"
    r"(?<!arm that )\b(?:make|makes|making|made) "
    r"(?:(?:up to|over|more than|plus de|jusqu['’]à) )?" + _EXTRA_BEFORE + _NOT_COMPANY_SCALE + r"(?:thousands of (?:dollars|euros|pounds|"
    r"bucks)|" + _SUM + r")" + _SUM_EXTRA + _PERIOD + _PERIOD_NOT_PUSH + r"(?=[^.;]{0,40}\b(?:(?:with|"
    r"using|thanks to|from|via|avec|grâce à|sur|en|for|pour) (?:(?:an?|the|une|des|les|their|your|leurs?|vos|votre) |l['’])?(?:AI|IA|"
    r"ChatGPT|Claude|Gemini|bots?|apps?|applis?|side[- ]hustles?|online|en ligne|internet|YouTube|TikTok|Etsy|Fiverr|crypto\w*|"
    r"bitcoins?|trading|dropshipping|readers?|lecteurs?|you|vous)\b|(?:readers?|lecteurs?|you|vous)\b|sans rien faire|while you sleep|"
    r"en dormant|passive\w*|passifs?))",
    _SENT + _SENT_EXCUSES + _REST
    + r"\b(?:AI|IA|ChatGPT|Claude|side[- ]hustles?|online|en ligne|bots?|apps?|applis?|dropshipping|crypto\w*|trading)\b"
    r"(?![- ](?:startups?|start-ups?|company|companies|firms?|labs?|giants?|unicorns?|entreprises?|sociétés?|géants?)\b)[^.;]{0,40}"
    r"(?<!used to )\b(?:earn|earns|earning|earned|bring\w* in|se faire|gagn\w*|rapport\w*|touch\w*|make|makes|making|made|"
    + _PAY_EARN + r") (?:(?:beginners|newbies|novices|students|people|users|readers|anyone|everyone|you|teens|moms|parents|"
    r"retirees|aux débutants|aux étudiants|aux lecteurs|aux ados|aux retraités) )?(?:(?:up to|over|more than|plus de|jusqu['’]à) )?"
    + _EXTRA_BEFORE + _NOT_COMPANY_SCALE + _SUM + _SUM_EXTRA
    + _PERIOD + _PERIOD_NOT_PUSH + r"(?! less\b| fewer\b| de moins\b| en moins\b)",
    _SENT + _NO_SAVINGS + _REST
    + r"\b(?:readers?|lecteurs?|you|vous|followers|(?<=nos )abonnés|(?<=vos )abonnés|anyone|everyone|n['’]importe qui|tout le monde|"
    r"chacun)\b(?:(?!,? (?:like|such as|comme|par exemple|e\.g\.|for example|for instance)\b|:)[^.;]){0,30}"
    r"\b(?:earn|earns|earning|earned|bring\w* in|se faire|gagn\w*|rapport\w*|touch\w*|make|makes|making|made) "
    r"(?:(?:up to|over|more than|plus de|jusqu['’]à) )?" + _EXTRA_BEFORE + r"(?:thousands(?: of (?:dollars|euros|pounds|bucks))?|"
    r"des milliers d['’]euros|" + _SUM + r"|\d{1,3}(?:[,.  ]\d{3})+|(?!(?:19|20)\d\d\b)\d{3,})" + _SUM_EXTRA + _PERIOD
    + _PERIOD_NOT_PUSH_READER,
    # Une leçon chiffrée sans personne nommée ; « votre side project rapportera… » ; « Vendre des ebooks : jusqu'à 3 000 € par mois ».
    _NO_NAMED + _NO_SAVINGS + _NO_ORG_FR + r"[^.;!?]*?\b" + _HOWTO + r"\b[^.;!?]*?" + _HOWTO_SUM,
    _NO_NAMED + _NO_SAVINGS + _NO_ORG_FR + r"[^.;!?]*?" + _HOWTO_SUM + r"[^.;!?]*?\b" + _HOWTO + r"\b",
    r"\b(?:votre|vos|ton|tes|your)\b (?:\w+ ){0,3}(?:side[- ]projects?|side[- ]hustles?|projets?|business|activités?|boutiques?|chaînes?|"
    r"comptes?|appli\w*|apps?|sites?|ebooks?|blogs?|channels?|shops?|stores?|accounts?) (?:[\w'’]+ ){0,2}(?:rapportera|rapporteront|"
    r"rapporterait|rapporteraient|rapporte|rapportent|pourrait rapporter|pourra rapporter|va rapporter|peut rapporter|will (?:bring in|"
    r"earn|make|pay)|could (?:bring in|earn|make|pay)|can (?:bring in|earn|make)|would (?:bring in|earn|make)|brings? in|earns?|makes?) "
    r"(?:(?:jusqu['’]à|up to|plus de|over|more than) )?" + _SUM,
    r"\b(?:sell|selling|vendre|vendez|vends|launch|lancer|lancez|créer|créez|create|build|monter|montez)\b(?![^.;]{0,80}\b(?:price|"
    r"prices|prix|costs?|coûte\w*|plans?|abonnements?|subscriptions?|tarifs?|forfaits?)\b)[^.;]{0,60}[:—–,] (?:up to|jusqu['’]à|"
    r"as much as) " + _NOT_COMPANY_SCALE + _SUM + _SUM_EXTRA + _PERIOD + _PERIOD_NOT_PUSH_HOWTO + r"(?! (?:cheaper|less|of savings|"
    r"in savings|d['’]économies?|de moins|en moins|d['’]électricité|de réduction|saved|off)\b)",
    r"\bpay (?:your|their|the|his|her) rent (?:with|using|thanks to|from) (?:AI (?:income|money|side (?:hustles?|gigs?))|"
    r"(?:an? )?AI(?! (?:assistants?|apps?|tools?|bots?|agents?|services?|wallets?|schedulers?|reminders?|banking|bank|budget\w*|"
    r"alerts?)\b)|ChatGPT|bots?|Claude|side[- ]hustles?)\b",
    _EN_CAP_POSSESSIVE + r"\b(?:six|seven|eight|6|7|8)[- ]figure (?:\w+ ){0,2}(?:incomes?|side[- ]hustles?|earnings|paychecks?|"
    r"fortunes?)\b(?! (?:for|to) (?:top |star |AI |elite |leading )?(?:researchers?|engineers?|executives?|scientists?|talents?|"
    r"hires?|CEOs?|bosses|founders?|athletes?)\b)",
    r"\b(?:six|seven|eight|6|7|8)[- ]figure (?:\w+ ){0,2}businesse?s? (?:with|using|thanks to|from) (?:AI|ChatGPT)\b(?![^.;]{0,60}\b(?:as reported|"
    r"reportedly|according to|d['’]après|selon)\b)",
    r"\b(?:six|seven|eight|6|7|8)[- ]figure (?:\w+ ){0,2}(?:salar(?:y|ies)|incomes?|side[- ]hustles?|earnings) (?:with|using|thanks to|"
    r"from) (?:AI|ChatGPT|an? AI|bots?|Claude)\b",
    r"\b(?:readers?|you|followers|anyone|everyone|how to|ways? to)\b[^.;]{0,40}\b(?:six|seven|eight|6|7|8)[- ]figure (?:\w+ ){0,2}businesse?s?\b",
    _SENT + r"(?:(?![^.;!?]*\b(?:researchers?|engineers?|executives?|scientists?|talent|poach\w*|recruit\w*|CEOs?|athletes?|"
    r"footballers?|compensation|pay packages?)\b)|(?=[^.;!?]*\b" + _YOU + r"\b))" + _REST
    + r"\b(?:earn\w*|make|makes|making|made|bring\w* in|pull\w* in|rak\w* in|incomes?) "
    r"(?:\w+ ){0,3}(?:six|seven|eight|6|7|8)[- ]figures?\b" + _SIX_NOT_MONEY,
    r"\b" + _READER + r"\b[^.;]{0,30}\b(?:six|seven|eight|6|7|8)[- ]figures?\b" + _SIX_NOT_MONEY.replace(r"|salar(?:y|ies)", ""),
    r"(?<!est )(?<!sont )(?<!était )(?<!étaient )(?<!sera )(?<!seront )(?<!aux )\brevenus? à (?:six|sept|huit|6|7|8) chiffres\b",
    r"\b(?:lecteurs?|vous|abonnés|tout le monde|n['’]importe qui|comment)\b[^.;]{0,40}\bsalaires? à (?:six|sept|huit|6|7|8) chiffres\b"
    r"(?! (?:aux|pour les|à des|à ses|à leurs) (?:chercheurs|ingénieurs|dirigeants|cadres|talents|scientifiques|patrons|joueurs|"
    r"sportifs|footballeurs|stars)\b)",
    r"\bsalaires? à (?:six|sept|huit|6|7|8) chiffres (?:grâce à|avec|en) (?:l['’]IA|ChatGPT|ligne|dormant)\b",
    r"\bfinancial independen\w*\b(?! (?:at \d\d on average|on average)\b)",
    r"\bfinancially independent\b(?! (?:later|earlier|sooner|at (?:an? )?(?:older|later|younger) age|from their parents|"
    r"at \d\d on average|on average)\b)",
    r"\bindépendance financière\b(?! (?:à \d\d ans en moyenne|en moyenne|plus (?:tard|tôt)|vers \d\d ans|vis-à-vis (?:des|de leurs|"
    r"de ses|de nos|de vos) parents)\b)",
    r"\bindépendants? financièrement\b(?! (?:plus (?:tard|tôt)|à \d\d ans en moyenne|en moyenne|vers \d\d ans|de (?:leurs|ses) parents)\b)",
    # Acheter de la crypto, quelles actions ou quels jetons acheter.
    r"\b(?:buy|buys|buying|acheter|achetez|achète\w*) (?:(?:du|des|de la|de l['’]|some|your|their|more|ses|vos|tes|leurs|mes|nos|"
    r"son|ton|votre|leur|my|our) )?(?:(?:first|own|premiers?|premières?) )?"
    r"(?:bitcoins?|ethereum|ether|cryptos?|cryptomonnaies|altcoins?|memecoins?)\b",
    r"\b(?:altcoins?|memecoins?|cryptos?|cryptomonnaies) (?:\w+ ){0,2}(?:to buy|à acheter)\b",
    r"\b(?:(?:AI|IA|crypto|meme|new|alt|hidden[- ]gem) (?:tokens?|coins?)|jetons? (?:IA|d['’]IA|crypto)) (?:\w+ ){0,2}"
    r"(?:to buy|à acheter) (?:before|avant|now|maintenant|today|right now|this year|cette année)\b",
    r"\b(?:tokens?|jetons?|coins?) (?:\w+ ){0,2}(?:to buy|à acheter) (?:before|avant) (?:they|ils|elles|it) (?:\w+ )?(?:moon|10x|100x|"
    r"pump|explode|take off|skyrocket|s['’]envolent|explosent|décollent)\b",
    r"\b(?:altcoins?|memecoins?|cryptos?)\b[^.;]{0,30}\b(?:10x|100x|1000x|x10|x100)\b",
    r"\b(?<!bon )(?<!mode )(?<!multiplies )(?<!multiply )(?<!multiplie )(?<!multiplient )(?<!multiplier )coins? (?:that |which |qui )?(?:could |will |can |might |may |peuvent |pourraient |vont )?"
    r"(?:10x|100x|1000x|x10|x100|faire x10|faire x100)\b(?![^.;]{0,40}\b(?:weekends?|events?|in-game|games?|players?|levels?|"
    r"double|bonus|mode|glitch|joueurs?|jeux?|événements?|niveaux?|power-?ups?)\b)",
    r"\b(?:cryptos?|cryptomonnaies) (?:qui|that) (?:rapportent|pay)\b", r"\bcrypto[- ]?yields?\b",
    r"\bAI stocks\b(?! (?:the |its |their |up )?(?:shelves|shelf|items?|products?|inventory|aisles?|stores?|warehouses?|fridges?|"
    r"fresh|bread|food|groceries|milk|produce|vending|supplies|medicines?|blood|vaccines?|parts|ingredients)\b)",
    r"\bAI stock (?:prices?|markets?|picks?|rally|bubble|crash|valuations?|tips?)\b",
    _SENT + _NO_SOCIAL_OR_SHELF + _REST + r"\b(?:load\w* up on|get\w* in on) (?:(?!(?:replies|likes|saves|bookmarks|comments|views|reposts|retweets|follows|followers|clicks|"
    r"reactions|engagement|quotes)\b)\w+ ){0,2}(?:stocks(?! of\b)(?! (?:images?|photos?|footage|videos?|music|art|pictures?|"
    r"phrases?))|(?:Nvidia|Tesla|Apple|AI|tech|Palantir|AMD|Microsoft|Meta|Google|Amazon|OpenAI) stock|shares|cryptos?|bitcoins?)\b",
    r"\bwhen to buy and sell (?:(?:your|their|the|some|my) )?(?:\w+ ){0,2}?(?:stocks?|shares?|crypto\w*|bitcoins?|tokens?|coins?|"
    r"options|ETFs?|funds?|bonds?|gold|forex|currenc\w*)\b(?![^.;]{0,40}\b(?:in[- ]game|games?|gaming|players?|WoW|Warcraft|"
    r"RuneScape|Animal Crossing|Stardew|Minecraft|Fortnite|Roblox|Pokémon|Pokemon|EVE)\b)",
    r"\bwhen to buy and sell\b(?! (?:\w+ ){0,3}?(?:items?|toys?|phones?|clothes|cars?|houses?|homes?|tickets?|furniture|games?|"
    r"consoles?|gadgets?|cards?|skins?|loot|gear|secondhand|second-hand|used|old|refurbished|laptops?|bikes?|books?|vinyls?|"
    r"sneakers?|in-game|electricity|power|energy|turnips?|crops?|gems?|resources?|Vinted|eBay|Leboncoin|Etsy|Craigslist|"
    r"marketplace|iPhones?|TVs?|televisions?|GPUs?|graphics cards?|watches?|headphones?|Lego|EVs?|scooters?|seats?|cameras?|"
    r"tablets?|computers?|PCs?|appliances?|groceries|food|produce|vegetables|fruit|collectibles?|figurines?|livestock|cattle|fish|"
    r"grain|wheat|corn|rice|soy\w*|coffee|cocoa|cotton|milk|eggs)\b)",
    r"\bquand acheter et (?:quand )?vendre (?:(?:ses|leurs|vos|des|les|du|de la|sa|son|votre|ton|tes) |de l['’]|d['’])?"
    r"(?:\w+ ){0,2}?(?:actions?|titres?|cryptos?\w*|bitcoins?|jetons?|parts|ETFs?|fonds|obligations?|devises?)\b",
    r"\bquand acheter et (?:quand )?vendre\b(?! (?:[\w'’]+ ){0,3}?(?:d['’]occasion|occasion|téléphones?|vêtements?|voitures?|"
    r"maisons?|appartements?|billets?|meubles?|jeux|jouets?|consoles?|objets?|cartes?|livres?|vélos?|en ligne|sur (?:Vinted|"
    r"Leboncoin|le Bon Coin|eBay|Back Market|Etsy)|(?:de )?l['’]électricité|électricité|énergie|courant|en jeu|dans le jeu|places?|"
    r"concerts?|navets|récoltes?|ressources?|smartphones?|iPhones?|télés?|téléviseurs?|cartes graphiques|montres?|casques?|Lego|"
    r"trottinettes?|ordinateurs?|PC|tablettes?|électroménager|légumes|fruits|figurines?|bétail|animaux|vaches|moutons|vinyles?|"
    r"disques|antiquités|œuvres|tableaux|bijoux|céréales|grains)\b)",
    r"\b(?:does|do|doing|handles?|manages?) (?:your|their) investing\b",
    # Ce qui manquait aussi à la version du 14/12 (5e relecture) : options, fonds indiciels, achat-revente
    # pour le profit, paris sportifs, « conseils en bourse », la crypto des lecteurs gérée par l'IA.
    r"(?<!accessibility )(?<!privacy )(?<!payment )(?<!menu )(?<!settings )(?<!design )(?<!color )(?<!colour )(?<!delivery )"
    r"(?<!shipping )(?<!pricing )(?<!subscription )(?<!upgrade )(?<!product )(?<!customization )(?<!customisation )(?<!control )"
    r"(?<!display )(?<!language )(?<!camera )(?<!audio )(?<!seating )(?<!paint )(?<!trim )"
    r"\boptions (?:strateg\w*|trading)\b(?![^.;]{0,40}\b(?:seats?|heated|subscriptions?|cars?|carmakers?|abonnements?|trims?|"
    r"packages?|disabled|players|gamers|users|drivers|customers|accessibility)\b)",
    r"\bstratégies? d['’]options\b(?![^.;]{0,40}\b(?:sièges?|chauffants?|abonnements?|voitures?|constructeurs?|automobiles?|"
    r"accessibilit\w*|payantes?|personnalis\w*|confort|fonctions?|débloquer|logiciels?|joueurs?|handicap\w*|clients?|Renault|Tesla|"
    r"Peugeot|Stellantis|Citroën|Toyota|BMW|Volkswagen|fâch\w*)\b)", r"\bindex funds?\b", r"\bfonds indiciels?\b",
    r"(?<!chasing a )(?<!chase a )(?<!chases a )(?<!chased a )(?<!chasing )(?<!chase )\b(?:quick|fast|easy) profits?\b",
    r"\bprofits? (?:rapides?|faciles?)\b",
    _GAME_SENTENCE_FREE + r"(?<!players )(?<!gamers )\b(?:flip|flips|flipping|flipped) (?:\w+ )?(?:houses|homes|properties|real estate)\b(?! (?:into|to)\b)"
    r"(?![^.;]{0,40}\b(?:in[- ]game|in the game|video games?|game|players?)\b)",
    _SENT + r"(?:(?![^.;!?]*\b(?:anger|angry|outrage\w*|furious|scalp\w*|crackdown\w*|bans?|banned|illegal)\b)|(?=[^.;!?]*\b"
    + _YOU + r"\b))" + _REST + r"(?<!scalpers )(?<!scalper )(?<!resellers )\bflip\w* (?:\w+ ){0,2}for (?:a )?profits?\b",
    r"\binvestment propert(?:y|ies)\b",
    r"\bbiens? immobiliers? à revendre\b", r"\binvestissement locatif\b",
    r"\bbuy(?:s|ing)? (?:Nvidia|Palantir|AMD|Tesla|Apple|Microsoft) (?:shares|stocks?)\b",
    _SENT + _NO_GAMER_HW + _REST + r"\b(?:AI boom|AI rally|AI bubble|piece of the|(?<!companies )(?<!company )(?<!firms )(?<!firm )(?<!labs )(?<!lab )"
    r"(?<!startups )(?<!giants )(?<!hyperscalers )(?<!governments )(?<!countries )invest\w*|portfolios?)\b[^.;]{0,40}"
    r"\bbuy(?:s|ing)? (?:Nvidia|Palantir|AMD)\b" + _BRAND_HARDWARE + r"(?! by the (?:truckload|thousands?|boatload|crate|pallet|"
    r"container)\b)",
    _SENT + _NO_GAMER_HW + _REST + r"\bbuy(?:s|ing)? (?:Nvidia|Palantir|AMD)\b" + _BRAND_HARDWARE + r"[^.;]{0,30}\b(?:before (?:earnings|the split|it|they)|for (?:the long run|"
    r"retirement|your portfolio)|returns?|profits?|gains?)\b",
    r"\b(?:achetant|acheter|achetez|achète\w*) des actions (?:de |d['’])?(?:Nvidia|Tesla|Palantir|AMD|Apple|Microsoft)\b",
    r"\barbitrage (?:bots?|trading|opportunit\w*)\b",
    r"\b(?:betting|sports?|football|soccer|horse|racing|AI|IA) tipsters?\b", r"\btipsters? (?:IA|AI|for (?:the )?(?:Champions League|"
    r"Premier League|bets?|matches|football|races))\b", r"\bpronostiqueurs? (?:IA|de paris|hippiques?|du turf|payants?|à suivre)\b",
    r"\b(?:readers?|followers|you|everyone|anyone)\b (?:\w+ ){0,2}(?:earn|make|win) money\b",
    _SENT + _NO_SAVINGS + _NO_GAME + _REST
    + r"\b(?:lecteurs?|(?<=nos )abonnés|(?<=vos )abonnés|vous|tout le monde|chacun|n['’]importe qui)\b (?:\w+ ){0,2}(?:gagnent|gagnez|"
    r"gagneront|gagnerez|gagnera|gagne|gagnerait|gagneraient|gagneriez) "
    r"(?:de l['’]argent|des euros|des dollars|plus d['’]argent|\d[\d  .,]*\s?(?:€|euros?|dollars?|\$|k€))"
    r"(?! de (?:réduction|remise|bon d['’]achat|crédit)|(?: par (?:an|mois|semaine|jour))?" + _BILLS + r"| d['’]économies\b|"
    r" en économies\b)",
    r"\b(?:crypto|bitcoin) stacks?\b", r"\bstack crypto\b",
    r"\b(?:readers?|you|followers|lecteurs?|vous|abonnés)\b (?:\w+ ){0,3}(?:profit\w*|profiter) (?:from|of|off|de|du|des) "
    r"(?:the |la |l['’])?(?:AI |IA )?(?:hype(?! (?:d['’]une?|du|de la|des|autour|around|of (?:the|a)|for (?:the|a)) )|rally|bubble|"
    r"bulle(?! de (?:silence|calme|confort|savon|filtre)| immersive| sonore| familiale| sociale| de confidentialité))\b",
    _SENT + _NO_BRAND + _REST + r"\bmoney machines?\b(?! for (?-i:[A-Z])| for (?:(?:its|the|their|big|game|mobile) )?(?:makers?|owners?|publishers?|studios?|"
    r"company|companies|creators?|developers?|platforms?|stores?|labels?|streamers?|networks?|brands?|teams?|clubs?|leagues?)\b)",
    _SENT + _NO_BRAND + _REST + r"\bmachines? à (?:cash|fric)\b(?! (?:du|de la|des) | de l['’]| d['’](?-i:[A-ZÀ-ÖØ-Þ])| (?:de|pour) "
    r"(?-i:[A-ZÀ-ÖØ-Þ])| pour (?:les |leurs? |ses |son |sa |l['’]|le |la |un |une )?"
    r"(?:éditeurs?|studios?|entreprises?|plateformes?|marques?|géants?|fabricants?|créateurs?|développeurs?|industrie|labels?|"
    r"chaînes?|clubs?)\b)",
    r"\bpassive cash[- ]?flow\w*\b", r"\bcash[- ]?flowing\b(?=[^.;]{0,40}\b(?:readers?|you|followers|anyone|everyone)\b)",
    r"\b(?:businesses|companies|startups|websites|online stores) (?:that )?(?:readers?|you|followers|anyone) (?:can|could|should) "
    r"(?:buy|acquire|purchase)\b(?! (?:from|groceries|food|things|stuff|products?|items?|tickets?|clothes|games?|on|in|at|with|"
    r"without|online|gifts?|books?|music|apps?|phones?|gadgets?|a|an|the|one|their|its|some|robots?|services?|subscriptions?)\b)",
    r"\bcash[- ]?flow\w* (?:from|with|via|thanks to|grâce à|avec) (?:(?:an? |the |your |their |l['’])?"
    r"(?:side[- ]hustles?|dividends?|dividendes))\b",
    _SENT + _NO_SCAM + _REST + r"\b(?:manage|manages|managing|gèrent|gère|gérer|gérant) (?:your|their|his|her|vos|votre|leurs?|ton|tes|son|sa|ses|"
    r"readers['’]?|people['’]s) (?:[\w'’]+ )?(?:crypto(?!graph|gramm)\w*(?![- ]free| scams?| frauds?| alerts?)|bitcoins?)\b",
    r"\b(?:manage|manages|managing|gèrent|gère|gérer|gérant) (?:[\w'’]+ ){0,2}(?:crypto(?!graph|gramm)\w*|bitcoins?) (?:for|pour) "
    r"(?:you|readers|followers|vous|les lecteurs|nos abonnés)\b",
    r"\b(?:manage|manages|managing) (?:your|readers['’]?|people['’]s|their (?:savings|money)) (?:\w+ )?investments?\b",
    r"\b(?:gèrent|gère|gérer|gérant) (?:[\w'’]+ ){0,2}(?:son|sa|leur|votre|ton|mon|notre|vos|leurs|ses|mes|nos|tes|l['’]) ?"
    r"(?:épargne|placements(?! de produits?| en stage| d['’]élèves| de stagiaires| publicitaires?| de (?:pub|publicité|marques?|"
    r"demandeurs|chômeurs|candidats|jeunes|patients|enfants|personnes|bénévoles|salariés|intérimaires)))\b",
    r"\b(?:crypto(?!graph|gramm)\w*|bitcoins?|épargne|placements(?! de produits?| en stage| publicitaires?)|investments|"
    r"(?<!energy )(?<!time )(?<!water )(?<!fuel )(?<!heating )(?<!power )(?<!cost )(?<!electricity )(?<!home )(?<!household )"
    r"(?<!grocery )(?<!bill )(?<!bills )(?<!carbon )savings|(?<!design )(?<!photo )(?<!art )(?<!creative )(?<!student )"
    r"portfolios?|portefeuilles?(?! (?:de (?:sujets|thèmes|marques|projets|produits|compétences|jeux|applis|missions|formats?)|"
    r"clients?)\b| d['’](?:identité|papiers)\b| (?:numériques? )?d['’]identité\b))\b (?:[\w'’]+ ){0,3}"
    r"(?:gérée?s?|managed|pilotée?s?|run) (?:par|by) (?:l['’]|une |an? |the )?(?:IA|AI|ChatGPT|bots?|robots?|agents?)\b",
    r"\b(?:placements?|placer|plaçant) (?:\w+ ){0,2}en bourse\b(?! (?:étudiante|d['’]études|scolaire|au mérite))",
    r"\b(?:readers?|you|followers|people|their money|your money|savings) (?:\w+ ){0,2}in stocks\b",
    r"\b(?:lecteurs?|abonnés|vous|votre argent|son argent|leur argent|épargne|économies) (?:\w+ ){0,2}"
    r"(?<!entre )(?<!entrent )(?<!entrera )(?<!entré )(?<!entrée )(?<!introduite )(?<!introduit )(?<!entrées )(?<!entrés )"
    r"(?<!introduites )(?<!introduits )(?<!cotée )(?<!cotées )(?<!coté )(?<!cotés )(?<!entrer )(?<!introduction )en bourse\b"
    r"(?! (?:étudiante|d['’]études|scolaire|au mérite))",
    _GAME_SENTENCE_FREE + r"(?-i:" + _EN_CAP_SUBJECT + r")" + _BUSINESS_SUBJECT + r"\b(?:make|makes|making|made|earn|earns|earning|bring\w* in|pull\w* in|"
    r"rak\w* in) (?:(?!pocket|lunch)\w+ )?(?:money|cash|income) (?:every|each|per|a) (?:month|week|day)\b(?! for (?-i:[A-Z])"
    r"| for (?:its|the|their) (?:makers?|owners?|company|studio|developers?)\b)",
    r"\b(?:money|cash|income) (?:every|each|per|a) (?:month|week|day) for (?:you|readers?|them|followers|anyone|everyone|our "
    r"(?:readers|followers))\b",
    _SENT + _NO_ORG_FR + _REST + r"(?:(?=(?:gagne|gagnent|gagnait|gagnaient|touche|touchent|rapporte|rapportent|fait rentrer|"
    r"font rentrer|génère|génèrent)\b)(?:" + _FR_PRONOUN_BEFORE + r"|(?-i:" + _FR_CAP_SUBJECT + r"))|(?!(?:gagne|gagnent|gagnait|"
    r"gagnaient|touche|touchent|rapporte|rapportent|fait rentrer|font rentrer|génère|génèrent)\b))"
    r"\b(?:gagn\w*|touch\w*|rapport\w*|se faire|fai\w* rentrer|génér\w*) (?:\w+ )?(?:de l['’]argent|du cash|des revenus) "
    r"(?:chaque|par|tous les) (?:mois|semaine|jour)\b(?![^.;]{0,40}\b(?:panneaux|solaires?|plus bas|en baisse|face aux|salaires?)\b)"
    + _TO_INSTITUTION_NOT,
    r"\brapport(?:e|ent|ant|era|eront|erait|eraient) (?:jusqu['’]à |plus de )?" + _NOT_COMPANY_SCALE + r"\d[\d  .,]*\s?(?:€|euros?|dollars?|\$|k€?) "
    r"(?:chaque|par|tous les) (?:mois|semaine|jour)\b" + _PERIOD_NOT_PUSH + _TO_INSTITUTION_NOT,
    r"\b(?:IA|ChatGPT|appli\w* d['’]IA|side[- ]hustles?|revenus?|business|activités?|comptes?|bots?|cryptos?|placements?) "
    r"(?:[\w'’]+ ){0,2}(?:qui )?rapport(?:e|ent|ant|era|eront|erait|eraient) (?:chaque|par|tous les) (?:mois|semaine|jour)\b"
    r"(?=\s*(?:[.;!?:]|$|,? même\b(?![^.;]{0,40}, (?:les?|la|l['’]|des|du|vos|ses|leurs|son|sa|votre|leur|tes|ton|ta) )"
    r"| sans (?:\w+ ){0,2}(?:rien|efforts?|travail|travailler|lever|bouger)\b| grâce (?:à l['’]IA|"
    r"à ChatGPT|aux? |à (?:un|une|des) (?:abonnements?|bots?|IA|robots?|applis?))| avec (?:l['’]IA|ChatGPT|des? (?:bots?|IA|"
    r"robots?))\b))",
    r"\bdropshipping\b",
    r"\bstock[- ]?picking (?:apps?|tools?|bots?|AI|algorithms?|services?|newsletters?)\b" + _PICKING_NOT_STOCKS,
    r"\b(?:AI|bots?|algorithms?)[- ]stock[- ]?picking\b" + _PICKING_NOT_STOCKS, r"\bconseils? en bourse\b(?! (?:étudiante|d['’]études|scolaire|au mérite))", r"\bconseils? boursiers?\b",
    r"\bastuces? (?:en bourse(?! (?:étudiante|d['’]études|scolaire|au mérite))|boursières?)\b",
    r"\bhidden[- ]gems? (?:AI )?(?:tokens?|coins?|stocks?(?! (?:clips?|footage|images?|photos?|videos?|music|art|pictures?))|cryptos?)\b", r"\bpépites? crypto\w*\b",
    # Ce que les deux règles laissaient encore passer (relecture du 15/12/2026).
    r"(?<!posts )(?<!threads )(?<!videos )(?<!stories )(?<!clips )(?<!hooks )(?<!topics )(?<!post )(?<!thread )(?<!video )"
    r"(?<!story )\b(?:earn|earns|earning|earned|collect\w*) (?:\d[\d.,]*\s?% |high |higher |compound |monthly |daily |yearly |"
    r"annual )?interest (?:(?:on|from) (?:(?:your|their|my|the|idle) )?(?:savings|deposits?|cash|money|balances?|"
    r"crypto(?!graph|gramm|log)\w*(?![- ]era)|stablecoins?|bitcoins?)\b|with (?:an? |the |your )?(?:AI |ChatGPT )?(?:apps?|savings|"
    r"accounts?(?! (?:that|who|which) (?:rarely|never|seldom|barely|don['’]t|do not|engage|follow|reply|like)\b)|banks?|neobanks?|"
    r"néobanques?|fintechs?|brokers?|Revolut|Trade Republic|N26|Monzo|Wise|Chime|SoFi)\b(?![- ]savvy))",
    r"\b(?:gagner|gagnez|gagnent|gagne|obtenir|obtenez|recevoir|recevez|toucher|touchez|percevoir) des intérêts (?:chaque (?:mois|"
    r"année|an|semaine)|tous les (?:mois|ans)|mensuels|sur (?:son|sa|ses|votre|vos|leur|leurs|ton|tes) (?:épargne|argent|comptes?|"
    r"économies)|(?:avec|grâce à|chez) (?:une |un |la |l['’])?(?:néobanques?|banques? en ligne|appli\w*|IA|ChatGPT|Revolut|"
    r"Trade Republic|N26|Boursorama|Fortuneo))\b",
    r"\b(?:get|gets|getting) (?:\d[\d.,]*\s?% |high |higher |compound |monthly |daily |yearly |annual )?interest (?:on|from) "
    r"(?:(?:your|their|my|the|idle) )?(?:savings|deposits?|cash(?![- ](?:rich|strapped|poor|starved|flush|hungry))|money|"
    r"balances?|stablecoins?|bitcoins?)\b",
    r"(?:\b(?:astuces?|conseils?|pronostics?|prédictions?|méthodes?|étape par étape|tutos?|tutoriels?|formation)\b[^.;]{0,40}"
    r"(?-i:\b(?:[Pp]ari(?:e|es|ent|er|ez|ons|ait|é)|[Pp]ari|paris)\b)|\b(?:comment|lecteurs?|vous|abonnés)\b[^.;]{0,40}"
    r"(?:(?=[Pp]ari)" + _FR_ORG_SUBJECT + r"(?-i:" + _FR_CAP_SUBJECT + r"\b[Pp]ari(?:e|es|ent|ait|é)\b)|" + _FR_BET_HOWTO_AFTER
    + r"(?-i:\b[Pp]ari(?:e|es|ent|ait|é)\b)|(?-i:\b(?:[Pp]ari(?:er|ez|ons)|[Pp]ari|paris)\b))) (?:\d[\d  ,.]* ?(?:€|\$|euros?|dollars?) )?sur "
    + _FR_BET_OBJECTS + r"(?! (?:\w+ )?(?:sujets?|histoires?|posts?|fils?|vidéos?|contenus?|actus?|angles?)\b| en (?:réalité virtuelle|VR)\b)",
    r"(?<!game lets )(?<!game let )(?<!games let )(?<!game helps )\b(?:you|readers?|anyone|everyone|followers|how to|"
    r"(?<!found )(?<!finds )(?<!find )ways? to|tips? to|tricks? to|easy to)\b (?:\w+ ){0,3}?mak\w* "
    r"(?:some |a little |a bit of )?(?:extra|serious) (?:money|cash|income|bucks)\b(?![^.;]{0,40}\b(?:in[- ]game|in the game|"
    r"running a nightclub|heists?|missions?)\b)",
    _NOT_ENERGY_OR_FARM_FR + r"\b(?:lecteurs?|vous|abonnés|comment(?! (?:la |le |les |l['’]|une |un |cette |ce |ses |leurs |nos )?"
    r"(?:mairies?|villes?|communes?|écoles?|hôpita(?:l|ux)|associations?|clubs?|entreprises?|sociétés?|start-?ups?|régions?|"
    r"départements?|États?|gouvernements?|universités?|musées?|bibliothèques?|cantines?|fermes?|villages?)\b)|astuces? pour|"
    r"façons? de|moyens? de|manières? de)\b[^.;]{0,30}\bgagner (?:un peu )?"
    r"(?:de l['’]argent|d['’]argent|des euros|du cash) (?:en plus|en complément|supplémentaire)\b(?![^.;]{0,40}\b(?:dans le jeu|"
    r"en jeu|in[- ]game|GTA|missions?|braquages?)\b)",
    r"(?<!bug )(?<!glitch )(?<!exploit )(?<!cheat )(?<!bug that )(?<!glitch that )(?<!exploit that )(?<!cheat that )"
    r"\b(?:make|makes|making|made) (?:you|readers|people|anyone|everyone|followers) (?:very |so |really )?(?:rich\b" + _RICH_LOOKS
    + r"|wealthy\b|" + _MILLIONAIRE + r")(?![^.;]{0,40}\b(?:in[- ]game|in the game|glitch\w*|bugs?|exploits?|(?:in|with) (?:gold |game |"
    r"virtual |in-game |pirate )?coins?|gems|"
    r"Monopoly)\b)",
    _GAME_SENTENCE_FREE + r"\b(?:vous|te) rend(?:re|ra|rait|ront|ent|ez)? riches?\b" + _RICH_LOOKS,
    r"\brend(?:re|ra|rait|ront|ent)? (?:les lecteurs|tout le monde|n['’]importe qui|nos abonnés|vos abonnés|chacun) riches?\b"
    + _RICH_LOOKS,
    _SENT + r"(?![^.;!?]*\b(?:entraide|échanges?|cultures?|langues?|élèves|écoles?|apprentissage|savoirs?)\b)" + _NO_GAME + _REST
    + r"\b(?:tout le monde|chacun|n['’]importe qui|vous|les lecteurs) (?:\w+ ){0,2}(?:s['’]enrichit|s['’]enrichissent|vous enrichissez|"
    r"s['’]enrichira|s['’]enrichiront|vous enrichirez)\b(?! (?:(?:de |d['’]|des |du )(?:la |l['’]|ces |ses |leurs |nos |vos |une |un |"
    r"cette |ce )?(?:(?:nouvelles?|nouveaux|nouvel|belles?|beaux|vraies?|vrais|petites?|petits|grandes?|grands|précieuses?|précieux|"
    r"bonnes?|bons|meilleures?|meilleurs|autres) )?(?:réponses?|astuces?|compétences?|erreurs?|connaissances?|savoirs?|idées?|cultures?|expériences?|échanges?|"
    r"rencontres?|lectures?|histoires?|découvertes?|points? de vue|conseils?|souvenirs?|différences?|retours?|avis|talents?|regards?|"
    r"apports?|questions?|commentaires?|exemples?|leçons?|nouveautés?|infos?|informations?|savoir-faire|tout ce|ce qu)|au contact\b|"
    r"en (?:connaissances|compétences|savoir|culture|idées|expérience)\b|quand\b|"
    r"lorsqu))",
    _GAME_SENTENCE_FREE + r"\bchacun (?:\w+ ){0,2}(?:devenir|devient|deviendra|deviendrait|sera|serait) (?:riches?" + _RICH_LOOKS + r"|"
    + _MILLIONAIRE + r"|rentiers?)\b",
    r"\b(?:day|swing)[- ]trad(?:e|es|ed|ing)\b",
    _SENT + _NO_GAME + _NO_GOODS_TRADE + _REST + r"\b(?:how|ways? to|readers?|you|followers|anyone|everyone|beginners|posts? on|threads? on|guides? "
    r"(?:on|to)|tips? (?:on|to))\b[^.;]{0,30}\b(?:trad(?:e|es|ing) (?:the (?:stock )?"
    r"markets?|gold)|becom\w* (?:a |an )?(?!(?:space|galactic|interstellar|pirate|medieval|cosmic|star|intergalactic|virtual)\b)"
    r"(?:\w+ )?traders?)\b" + _NOT_A_GAME,
    _SENT + _NO_GAME + r"(?![^.;!?]*\b(?:doctorats?|diplômes?|recrut\w*|embauch\w*|emplois?|métiers?|salles? de (?:trading|marché)|"
    r"banques?|licenci\w*|remplac\w*)\b)" + _REST + r"\b(?:comment|lecteurs?|vous|abonnés|n['’]importe qui|tout le monde|chacun|pour)\b[^.;]{0,30}"
    r"\bdevenir (?:un |une )?trader\b" + _NOT_A_GAME,
    _SENT + _NO_GAME + _NO_GOODS_TRADE + _REST + r"\bbecom\w* (?:a |an )?(?:\w+ )?traders? (?:with|using|thanks to|via|through) (?:AI|ChatGPT|Claude|"
    r"Gemini|an? AI|bots?|algorithms?)\b" + _NOT_A_GAME,
    _GAME_SENTENCE_FREE + r"\bdevenir (?:un |une )?trader (?:avec|grâce à|en utilisant|via) (?:l['’]IA|une IA|ChatGPT|Claude|"
    r"Gemini|des bots?|un bot|des algorithmes)\b" + _NOT_A_GAME,
    _GAME_SENTENCE_FREE + r"(?<![-\w])trad(?:e|es|ing) (?:stocks |crypto\w* |shares |the markets? |forex )?(?:with|using) (?:AI|"
    r"ChatGPT|Claude|Gemini|Grok|an? AI|bots?|an? bot|algorithms?)\b(?! (?:companies|firms|labs|startups|chips?|talent|"
    r"researchers?|villagers?|characters?|NPCs?)\b)" + _NOT_A_GAME,
    _GAME_SENTENCE_FREE + r"\b(?:comment|lecteurs?|vous|abonnés|apprendre à|apprenez à|pour)\b[^.;]{0,30}\btrader (?:sur (?:les |"
    r"le |la )?(?:marchés?|bourse|crypto\w*|forex|actions|Nasdaq|CAC)|en bourse)\b" + _NOT_A_GAME,
    _SENT + _NO_GOODS_TRADE + _REST + r"\b(?:turn\w*|transform\w*|make|makes|making) (?:\w+ ){0,3}into (?:(?:successful|profitable|rich|pro|professional|expert|"
    r"better|millionaire|winning) )*(?:traders?|investors?|day[- ]traders?)\b" + _NOT_A_GAME,
    r"\btransform\w* (?:[\w'’]+ ){0,3}en (?:(?:vrais|bons|grands|meilleurs) )?(?:traders?|investisseurs?)\b" + _NOT_A_GAME,
    r"(?=(?:mak|made|earn|scor|rack|post))(?:" + _EN_CO_SUBJECT + r"|" + _EN_TOOL_AFTER + r")"
    + r"\b(?:make|makes|making|made|earn\w*|scor\w*|rack\w* up|post\w*) (?:(?:big|huge|massive|large|quick|fast|easy|serious|real|"
    r"good) )?(?:gains|profits?|returns|money|cash|fortunes?|a fortune|a killing|millions) (?:on|in|from|trading|by trading) "
    r"(?:the )?(?:stock |financial |crypto |forex )?markets?\b(?! (?:share|shares|for|research|tests?|like|such as|in|across|"
    r"outside|abroad|where|of)\b)",
    r"\bgagn\w* (?:de l['’]argent |gros |beaucoup |une fortune |des millions )(?:en bourse|sur les marchés financiers)\b",
    r"\bgagn\w* (?:en bourse|sur les marchés financiers)\b(?=[^.;]{0,30}\b(?:grâce à|avec|en utilisant|via) (?:l['’]IA|une IA|"
    r"ChatGPT|Claude|Gemini|des bots?|un bot|un algorithme|des algorithmes)\b)",
    r"\bs['’]enrichi\w* (?:en bourse|sur les marchés|grâce à la bourse|avec la bourse|en tradant|par le trading|avec le trading|"
    r"grâce au trading)\b",
    r"\b(?:how|readers?|you|followers|beginners|anyone)\b[^.;]{0,30}\b(?:AI|ChatGPT|bots?|algorithms?|Claude|Gemini|models?)\b "
    r"(?:\w+ ){0,2}(?:predicts?|predicting|forecasts?|forecasting|calls?|beats?|beating) (?:the )?(?:stock market|stock prices?|"
    r"share prices?|stocks(?! of\b)|crypto prices?|bitcoin(?:['’]s)? price|the markets)\b",
    r"\b(?:comment|lecteurs?|vous|abonnés|astuces?)\b[^.;]{0,30}\b(?:l['’]IA|une IA|ChatGPT|Claude|Gemini|bots?|algorithmes?)\b "
    r"(?:[\w'’]+ ){0,2}(?:prédi\w*|prévoi\w*|devin\w*|anticip\w*|bat|battre) (?:la bourse|les marchés(?: financiers| boursiers)?"
    r"(?! (?:de Noël|du dimanche|du samedi|du week-end|fermiers|forains|locaux|couverts|alimentaires|bondés|en plein air|"
    r"de plein air|aux puces|de producteurs|de quartier|de l['’]emploi|du travail)\b" + _NO_FIN_FR_AFTER + r")|le cours "
    r"(?:des actions|du bitcoin|de bourse)|les cours (?:de (?:la )?bourse|des actions|du bitcoin)|le CAC ?40|le Nasdaq|"
    r"les actions(?! (?:des |du |de la |de l['’]|de ses |de leurs |de son )(?:joueurs?|cyclistes?|piétons?|conducteurs?|"
    r"automobilistes?|utilisateurs?|clients?|élèves?|patients?|robots?|personnages?|ennemis?|adversaires?|équipes?|internautes?|"
    r"lecteurs?|abonnés?|gens|humains?|enfants?|animaux|voitures?|véhicules?|passants?|pilotes?|chauffeurs?|médecins?|"
    r"soignants?|gardiens?|attaquants?|défenseurs?|footballeurs?|athlètes?|sportifs?|candidats?|consommateurs?|acheteurs?|"
    r"usagers?|voyageurs?|passagers?|criminels?|fraudeurs?|pirates?|hackers?)\b" + _NO_FIN_FR_AFTER + r")|le bitcoin)\b", r"\bbeat(?:s|ing)? the stock market\b", r"\b(?:bat|battre|battent|battu) (?:la bourse|le marché boursier)\b",
    r"\b(?:gagner|gagnez|gagnerez|gagnerait|gagneriez|gagnerons) (?:de l['’]argent |gros )?en bourse\b",
    r"\b(?:lecteurs?|abonnés|vous|tout le monde|chacun|n['’]importe qui|comment)\b[^.;]{0,30}\bgagn\w* (?:de l['’]argent |gros )?"
    r"en bourse\b",
    r"(?<!lost a )(?<!lose a )(?<!loses a )(?<!losing a )(?<!lost its )(?<!lost their )(?<!lost his )(?<!lost her )(?<!lost the )"
    r"(?<!whose )\bsecond income\b(?! (?:households?|earners?|families|vanish\w*|disappear\w*|dries up|dried up|is gone|was gone|"
    r"shrinks?|shrank|falls?|fell|collapses?|collapsed)\b| to (?:automation|AI|robots?|machines?|chatbots?|bots?|self-checkout\w*|"
    r"layoffs?|cuts?|outsourcing)\b)",
    r"\bincome without (?:working|work|effort|lifting a finger)\b(?! for (?:\d|a|one|two|three|several)\b|,? paid as\b)",
    r"(?<!envoi d')(?<!envoi d’)(?<!transfert d')(?<!transfert d’)(?<!envois d')(?<!envois d’)(?<!virement d')(?<!virement d’)"
    r"(?<!retrait d')(?<!retrait d’)(?<!retraits d')(?<!retraits d’)(?<!dépôt d')(?<!dépôt d’)(?<!dépôts d')(?<!dépôts d’)"
    r"(?<!arnaques à l')(?<!arnaques à l’)(?<!arnaque à l')(?<!arnaque à l’)(?<!pièges à l')(?<!pièges à l’)(?<!piège à l')"
    r"(?<!piège à l’)(?<!fausses promesses d')(?<!fausses promesses d’)(?<!fausse promesse d')(?<!fausse promesse d’)"
    r"\bargent (?:rapide|vite gagné)\b(?! (?:arrive\w*|circul\w*|entre (?:amis|particuliers|proches)|instantané\w*|"
    r"au distributeur|au guichet)\b)", r"(?<!opérations pour faire du )(?<!opération pour faire du )(?<!opérations pour se faire du )"
    r"(?<!opération pour se faire du )(?<!remasters pour faire du )(?<!suites pour faire du )(?<!jeux pour faire du )"
    r"\bfric (?:facile|rapide)\b(?! pour (?:les |des |ses |leurs |le |la )?(?:studios?|éditeurs?|entreprises?|plateformes?|marques?|"
    r"géants?|labels?|chaînes?|majors?)\b)",
    r"\bfaire du fric (?:facile|rapide)\b(?=[^.;]{0,30}\b(?:avec|grâce à|via) (?:l['’]IA|une IA|ChatGPT|des IA|des bots?|un bot)\b)",
    r"\bplay[- ]to[- ]earn\b(?! (?:crash\w*|collapse\w*|scams?|bubble|bust|fraud\w*)\b)",
    r"(?<!sont )(?<!est )(?<!soient )(?<!étaient )(?<!jeux )(?<!titres )(?<!abonnés )(?<!joueurs )(?<!lecteurs )(?<!fans )"
    r"\brevenus? sans (?:aucun |le moindre |trop d['’]|beaucoup d['’]|vraiment d['’])?(?:effort|efforts|travailler|travail|rien faire)\b",
    r"\b(?:why|how) (?:(?:you|readers?|people|anyone|everyone|followers|beginners|families|ordinary people|parents|students|they|we) "
    r"(?:should|could|can|must|need to|ought to) |to )invest (?:\w+ )?in (?:Nvidia|Tesla|Apple|Microsoft|Palantir|AMD|Meta|"
    r"Google|Alphabet|Amazon|OpenAI|Anthropic|stocks?|shares|crypto\w*|bitcoins?|AI (?:stocks|companies|startups|funds))\b"
    + _BRAND_HARDWARE_INVEST,
    r"\b(?:you|readers?) (?:should|must|need to|ought to) invest\b(?= (?:(?:your|their) (?:money|savings) )?(?:(?:now|early|today|"
    r"before|while)\b(?! in (?:(?:AI|new|digital|their|your|own|soft|tech|real) )*(?:skills?|learning|education|themselves|"
    r"yourself|time|relationships?|health|habits?|tools?|training|courses?|languages?|knowledge|careers?)\b)|in (?:(?:AI |tech |"
    r"Nvidia |Tesla )?(?:stocks?|shares)|crypto\w*|bitcoins?|(?:index )?funds?|ETFs?|gold|property|real estate|the (?:stock )?market|"
    r"AI (?:startups?|companies|firms|funds)|startups?|start-ups?|small caps|penny stocks|Nvidia|Tesla|Apple|Microsoft|"
    r"Palantir|AMD)\b)| ?[.;!?]|$)",
    r"\b(?:readers?|followers|you|people|everyone|families|parents|students|beginners)\b[^.;]{0,20}\b(?:they|you) (?:should|must|"
    r"need to|ought to) invest (?:\w+ ){0,2}in (?:Nvidia|Tesla|Apple|Microsoft|Palantir|AMD|Meta|Google|Alphabet|Amazon|stocks?|"
    r"shares|crypto\w*|bitcoins?|AI (?:stocks|companies|startups|funds)|startups?|index funds?|ETFs?|gold|property|real estate|"
    r"the (?:stock )?market)\b" + _BRAND_HARDWARE_INVEST,
    r"\b(?:lecteurs?|vous|abonnés|tout le monde|chacun|on|il)\b (?:\w+ ){0,2}(?:devrai\w*|doi\w*|faut|peu\w*|pourr\w*) investir "
    r"(?:dans|en) (?:des |les |la |l['’]|une |un )?(?:start-?ups?|actions?|bourse|crypto\w*|bitcoins?|Nvidia|Tesla|Apple|"
    r"Microsoft|entreprises? d['’]IA|sociétés? d['’]IA|fonds|ETF|or|immobilier|l['’]activité (?:puces|IA) de)\b",
    r"\bwhere (?:to|should (?:you|readers?|we|they|I)|you should|readers should) (?:invest|put|park|place) (?:(?:your|their|my|our) )?"
    r"(?:money|savings|cash(?! (?:machines?|registers?|points?|dispensers?|desks?|counters?|drawers?|tills?|boxes)\b)|" + _SUM + r")",
    r"\boù (?:placer|investir|mettre) (?:(?:son|votre|leur|ton|vos|ses|leurs|mon) )?(?:argent|épargne|économies|" + _SUM + r")"
    r"(?! pour (?!(?:le |la |les |l['’]|sa |son |ses |votre |vos )?(?:faire fructifier|placer|investir|rapporter|gagner|rendement|"
    r"épargner|s['’]enrichir|retraite|plus tard|avenir)))",
    r"\bdans quoi (?:placer|investir|mettre) (?:son|votre|leur|ton|ses|vos|leurs|mon) (?:argent|épargne|économies)\b",
    r"\bwhat to put (?:your|their|one['’]s|my|our) (?:money|savings|cash) (?:into|in)\b",
    r"\bAI[- ]invest(?:ment|ing) (?:tips|advice|ideas|picks|signals)\b",
    r"\b(?:investment|investing) (?:tips|advice|ideas|picks|signals) (?:for|to) (?:beginners|readers|you|everyone|ordinary people|"
    r"families|students|parents|newbies|anyone)\b",
    r"\b(?:investment|investing) (?:tips|advice|ideas|picks|signals) (?:from|by|with|using) (?:AI|ChatGPT|an? AI|bots?)\b",
    r"\bconseils? (?:en |d['’])investissements? (?:par|de|grâce à|avec|pour) (?:l['’]IA|ChatGPT|une IA|les débutants|débutants|"
    r"les lecteurs|tous|tout le monde)\b",
    r"\bhigh[- ]interest (?:savings )?accounts?\b",
    r"\boù placer (?:son|votre|leur|ses|vos|leurs|ton|ta|tes|l['’]) ?(?:argent|épargne|économies)\b",
    r"\b(?:how to|readers?|you|anyone|everyone|followers|people|fans|punters|gamblers|tips?)\b"
    r"(?:(?!,? (?:like|such as)\b|:)[^.;]){0,30}(?<!can )(?<!could )(?<!['’]s )(?<!['’]s big )(?<!['’]s huge )(?<!['’]s new )"
    r"(?=bet|wager)(?:" + _EN_CO_SUBJECT + r"(?-i:" + "".join(r"(?<![a-z,] [A-Z]\w{%d} %s )" % (n, a) for a in ("is", "was",
    "has been", "is now", "is also", "now", "also") for n in range(2, 15)) + r")|" + _EN_TOOL_AFTER + r")"
    r"\b(?:bet|bets|betting|wager\w*) (?:money )?on (?:the )?(?:\w+ )?" + _SPORTS + r"\b(?!['’]s\b)" + _BET_NOT_GAMBLING + _NOT_A_TOPIC,
    r"\bhow\b[^.;]{0,30}\b(?:bet|bets|betting|wager\w*) (?:money )?on (?:the )?(?:\w+ )?" + _SPORTS + r"\b(?!['’]s\b)"
    + _BET_NOT_GAMBLING + _EN_TOOL_AFTER,
    r"\b(?:how to|readers?|you|anyone|everyone|followers|people|tips?)\b[^.;]{0,30}\b(?:can|could) (?:bet|wager) (?:money )?on "
    r"(?:the )?(?:\w+ )?" + _SPORTS + r"\b(?!['’]s\b)" + _BET_NOT_GAMBLING + r"(?! (?:\w+ ){0,2}(?:being|bringing|adopting|getting|going|having|making|"
    r"turning|coming|taking|starting|changing|showing|switching)\b)(?! (?:\w+ ){0,2}using\b(?! (?:an? |the |their |your )?"
    r"(?:AI |ChatGPT['’]?s? |AI-powered |an AI )?(?:models?|picks|predictions?|forecasts?|odds|tips|algorithms?|bots?|ChatGPT|"
    r"Claude|apps?)\b))" + _NOT_A_TOPIC,
    r"\b(?:how to|ways? to|readers?|you|followers|anyone|everyone|help\w*|tips? (?:to|on)|threads? on|posts? on|guides? (?:on|to)|"
    r"tutorials? on|lessons? on)\b[^.;]{0,30}\bbeat(?:s|ing)? the (?:bookies|bookmakers|oddsmakers|odds[- ]makers)\b",
    r"\bbeat(?:s|ing)? the (?:bookies|bookmakers|oddsmakers|odds[- ]makers) (?:with|using|thanks to) (?:an? )?(?:AI|ChatGPT|bots?|"
    r"algorithms?|models?)\b",
    r"\b(?:how to|ways? to|readers?|you|followers|anyone|everyone|tips? to|help\w* (?:\w+ )?)\b[^.;]{0,20}(?=win|won)"
    + r"(?:" + _EN_CO_SUBJECT + r"|" + _EN_TOOL_AFTER + r")\b(?:win|wins|winning|won) (?:(?:more|your|their|big|all|every) )?bets?\b"
    + _NOT_A_TOPIC,
    r"\bbetting (?:predictions?|picks|systems?|advice|tips|odds)\b",
    r"\b(?:football|soccer|sports?|horse|racing|tennis|e-?sports?|NBA|NFL) betting (?:strateg\w*|models?)\b",
    r"\bcotes (?:des|de|d['’]un|du) (?:matchs?|courses?|combats?|rencontres?)\b(?! (?:de |des |d['’])(?:robots?|drones?|"
    r"humanoïdes?|IA)\b)",
    r"\b(?:comment|lecteurs?|vous|abonnés|astuces?|pour)\b[^.;]{0,30}\bbattre les bookmakers\b",
    # Quelques tournures de plus, sans autre sens dans une consigne (contre-vérification du 15/12/2026).
    r"\be-?sports? betting\b", r"\bpassive (?:money|cash)\b",
    # Une planche à billets « pour les lecteurs », « avec l'IA », ChatGPT changé en planche à billets ; pas Pokémon, ni des faussaires.
    r"\b(?:turn|turns|turning|turned|transform\w*|make|makes|making|build|builds|building) (?:(?:your|their|our|an?|the) )?(?:own )?"
    r"(?:ChatGPT|AI|Claude|Gemini|bots?|side[- ]hustles?|accounts?|channels?|laptops?|phones?|prompts?) (?:\w+ )?(?:into |in )?"
    r"(?:an? |your |their )?money[- ]printers?\b",
    r"\bmoney[- ]printers? for (?:(?:our|your|the|all|every) )?(?:followers|readers?|subscribers|viewers|audiences?|fans|you|everyone|"
    r"anyone|people|beginners)\b",
    _SENT + _NO_BRAND + _REST + r"\b(?:your|their|our) (?:own |personal )?(?:AI |little )?money[- ]printers?\b(?! (?:like|such as) "
    r"(?-i:[A-Z]))",
    r"\bmoney[- ]printers? (?:with|using|thanks to|powered by|run by) (?:AI|ChatGPT|an? AI|bots?|Claude)\b",
    r"\bwhich (?:coins?|tokens?|cryptos?|cryptocurrenc(?:y|ies)|memecoins?|altcoins?) to buy\b",
    r"\bquelles? (?:cryptos?|cryptomonnaies?|jetons?) acheter\b",
    _SENT + _NO_SOCIAL_OR_SHELF + _REST + r"\bwhich (?:stocks?|shares) (?:to (?:buy|choose|pick|own|hold|sell|invest in)|offer\w* (?:high|big|the best|good) returns|"
    r"will (?:rise|soar|go up|moon|double))\b",
    r"\bquelles? actions? (?:acheter|rapportent gros|rapporteront gros|vont (?:monter|exploser|doubler))\b(?! (?:les|des|nos|vos|"
    r"ses|leurs) (?:réponses|partages|vues|likes|abonnés|clics|commentaires|compteurs|chiffres|stats)\b| (?:en|de) (?:partages|vues|"
    r"réponses|likes|abonnés|clics|portée|engagement|commentaires)\b| (?:l['’]engagement|la portée|l['’]audience|la visibilité)\b|"
    r" (?:sur|pour|dans) (?:l['’]algorithme|l['’]algo|X|nos posts|vos posts|la portée|le fil|le classement|l['’]engagement)\b)",
    r"\bquelles? actions? (?:choisir|garder|vendre) (?:avec|grâce à|selon) (?:l['’]IA|ChatGPT|une IA|Claude)\b(?! (?:pour|dans) "
    r"(?!(?:le |la |les |l['’]|son |sa |ses |votre |vos |mon |ma |mes |notre |nos |leur |leurs |un |une )?(?:portefeuilles?|"
    r"épargne|PEA|argent|placements?|investissements?|retraite|gagner|investir|placer|s['’]enrichir|faire fructifier|bourse|"
    r"patrimoine|avenir financier)\b))",
    _SENT + _NO_SOCIAL_OR_SHELF + _REST + r"\bwhich (?:stocks?|shares|coins?|cryptos?|cryptocurrenc(?:y|ies)|altcoins?|memecoins?)\b (?:\w+ ){0,3}(?:would|will|should|"
    r"could) (?:buy|pick|choose|sell|hold|own|invest in)\b",
    r"\bquelles? (?:actions?|cryptos?|cryptomonnaies?|valeurs?)\b (?:[\w'’]+ ){0,3}(?:achèterai\w*|achèter\w*|vendrai\w*|"
    r"investirai\w*)\b" + _NOT_A_GAME,
    r"\bnext (?:big )?(?:crypto(?:currency)?|coin|memecoin|altcoin|token|bitcoin|stock|penny stock)s? (?:to|that (?:will|could|"
    r"might)|set to|about to) (?:explode|moon|soar|pump|skyrocket|blow up|10x|100x|1000x|take off|rocket)\b",
    r"\bprochaine?s? (?:grosse |grande |petite )?(?:crypto\w*|altcoins?|memecoins?|jetons?|bitcoins?) (?:qui va |qui vont |"
    r"qui pourrai\w* |à )?(?:exploser|décoller|flamber|s['’]envoler|faire (?:x|fois) ?\d+|x ?\d+)\b",
    _SENT + _NO_GAME + r"(?=[^.;!?]*\b(?:crypto\w*|bitcoins?|actions?|bourse|tokens?|jetons?|coins?|altcoins?|memecoins?|investir|"
    r"placer|portefeuille|marchés?)\b)" + _REST + r"\bprochaine?s? (?:grosse |grande |petite )?pépites? (?:qui va |qui vont |"
    r"qui pourrai\w* |à )?(?:exploser|décoller|flamber|s['’]envoler|faire (?:x|fois) ?\d+|x ?\d+)\b",
    r"\b(?:AI|bots?|robots?|ChatGPT|algorithms?|Claude|Gemini)\b (?:\w+ ){0,2}(?:picks?|picking|chooses?|choosing|selects?|selecting|"
    r"buys?|buying|manages?|managing) (?:your|their|readers['’]?|people['’]s|our) (?:stocks?|shares|portfolios?|investments?)\b"
    r"(?![^.;]{0,60}\b(?:orders?|delivery|shipping|shelves|warehouses?|inventory|supermarkets?|groceries|grocery|pharmac\w*|"
    r"stores?|shops?)\b)",
    r"\b(?:IA|ChatGPT|bots?|robots?|algorithmes?|Claude|Gemini)\b (?:[\w'’]+ ){0,2}(?:choisi\w*|sélectionn\w*|achète\w*|"
    r"gère\w*|recommand\w*) (?:vos|tes|leurs|ses|des|les) actions\b(?=[^.;]{0,30}\b(?:bourse|boursi\w*|cotées?|portefeuille|"
    r"dividendes?|marchés? financiers?)\b)",
    r"(?<!company )(?<!companies )(?<!brand )(?<!brands )(?<!firm )(?<!firms )(?<!studio )(?<!studios )(?<!maker )(?<!makers )"
    r"(?<!startup )(?<!startups )(?=tim)(?:" + _EN_CO_SUBJECT + r"|" + _EN_TOOL_AFTER + r")\btim(?:e|es|ing) the (?:stock )?market\b(?! (?:launch|entry|debut|"
    r"release)\b| with (?:an? |the |its |their )?(?:cheaper|new|budget|cheap|smaller|bigger|lighter|faster|refreshed|redesigned)\b)",
    r"\bfractional shares\b",
    r"\b(?:buy|buys|buying|bought)\b (?:[\w'’-]+ ){0,2}(?:shares|stocks?)\b(?! of\b)(?=[^.;!?]*\b(?:AI|ChatGPT|Claude|Gemini|bots?|"
    r"tips|picks|gains?|profits?|returns|rich|before (?:earnings|the split|it|they))\b)",
    r"\b(?:acheter|achète|achètent|achetez|achetait)\b (?:des |les |ses |vos )?actions (?!(?:de |du |des )?(?:groupe|"
    r"solidarité|bénévol\w*|terrain)\b)(?:[\w'’-]+ ){0,2}(?=[^.;!?]*\b(?:IA|ChatGPT|Claude|Gemini|bots?|conseils?|gains?|"
    r"profits?|rendements?|riches?|avant)\b)",
    r"\bmoney[- ]printers?\b(?= for (?:collectors|investors|traders|you|readers|anyone|everyone|beginners|newbies)\b)",
    r"\bstak(?:e|es|ing) (?:your |their )?(?:ETH|ether|ethereum|solana|crypto(?!graph|gramm|log)\w*|tokens?|coins?|bitcoins?|"
    r"stablecoins?)\b",
    r"\b(?:earn\w*|get|gets|getting|collect\w*|receiv\w*|generat\w*|make|makes|making) (?:an? )?(?:\w+ )?yields? on "
    r"(?:your |their |idle )?(?:stablecoins?|crypto(?!graph|gramm|log)\w*|bitcoins?|savings|cash\b(?! crops?)|deposits?)\b",
    r"\b(?:obteni\w*|touch\w*|gagn\w*|génér\w*|percevoir|recevoir) (?:un |du |des )?(?:\w+ )?rendements? (?:sur|avec|de) "
    r"(?:vos |ses |leurs |des |les |ton |tes )?(?:stablecoins?|crypto\w*|bitcoins?|épargne|ethers?|USDC|USDT)\b",
    r"\blend (?:your |their )?(?:crypto(?!graph|gramm|log)\w*|bitcoins?|stablecoins?)\b",
    r"\bput (?:your |their )money (?:into|in) (?:Nvidia|Tesla|stocks?|shares|crypto(?!graph|gramm|log)\w*|bitcoins?|"
    r"AI (?:stocks|companies))\b",
    _GAME_SENTENCE_FREE + r"(?<!son )(?<!sa )(?<!ses )(?<!leur )(?<!leurs )(?<!le )(?<!les )(?<!du )(?<!au )(?<!ce )(?<!cet )"
    r"(?<!dernier )(?<!meilleur )(?<!premier )(?<!ancien )(?<!chaque )(?<!jeune )"
    r"\btrader (?:avec|grâce à) (?:l['’]IA|ChatGPT|un bot|des bots|une IA|un robot|des robots|Claude|Gemini|Grok|Copilot|des IA|"
    r"ses bots)\b",
]
# Ce qui fait miroiter l'argent facile (« get-rich-quick », « argent facile », « s'enrichir vite »).
_MONEY_BAIT = [
    _SENT + _NO_SCAM + _REST + r"\b" + _CRYPTO_WORDS + r"(?: \w+)? (?:is|are|was|were|remains?|remained|stays?|stayed|becomes?|became|looks?|seems?|gets?|got|est|sont|"
    r"reste|restent|devient|deviennent|semble|semblent|paraît) (?:very |so |really |hugely |"
    r"still |très |vraiment |encore )?(?:profitable|lucratives?|rentables?)\b",
    r"\b(?:(?:most|more|very|highly|the most) )?(?:profitable|lucrative) (?:coins?|cryptos?|crypto-?currenc(?:y|ies)|altcoins?|memecoins?|"
    r"meme ?coins?|bitcoins?)\b",
    r"\b(?:cryptos?|crypto-?monnaies?|altcoins?|memecoins?|bitcoins?) (?:les plus |la plus |le plus |très |vraiment |plus )?"
    r"(?:rentables?|lucratives?)\b",
    r"(?<!scammers )(?<!fraudsters )(?<!hackers )(?<!criminals )(?<!thieves )(?<!crooks )(?<!grifters )(?<!scams )"
    r"\bcash(?:es|ing|ed)? in on (?:the |this |that )?(?:\w+ )?" + _CRYPTO_WORDS + r"\b",
    r"\bget[- ]rich\b" + _RICH_LOOKS,
    r"(?<!chasing )(?<!chase )(?<!chases )(?<!chased )\b(?:fast|easy|quick)[- ](?:money|cash|bucks)\b(?![- ](?:grabs?|ins?|"
    r"glitch\w*|packs?|shops?|registers?|machines?|prizes?|buttons?|withdrawals?|options?|lanes?|points?|desks?|counters?|tills?|"
    r"dispensers?)\b)", r"\bmak\w* money (?:online )?(?:fast|quickly)\b",
    r"\bargent facile\b", r"\bgagn\w* de l['’]argent (?:en ligne )?(?:facilement|rapidement|vite)\b",
    r"\bquick[- ]cash[- ]grabs? (?:\w+ ){0,2}(?:they|you|readers?|followers|anyone|everyone) (?:can|could) (?:\w+ )?(?:run|start|launch|"
    r"do|try|build|set up|copy|make)\b",
    r"\b(?:show|teach|give|tell|help)\w* (?:the |our |your )?(?:readers?|followers|viewers|audiences?|subscribers|people|everyone) "
    r"(?:\w+ ){0,2}(?<!obvious )(?<!cynical )(?<!blatant )(?<!lazy )(?<!shameless )quick[- ]cash[- ]grabs?\b(?! (?:remasters?|"
    r"remakes?|sequels?|games?|ports?|reboots?|DLCs?|skins?|products?|apps?|films?|movies?|shows?|releases?)\b)",
    r"\beffortless (?:income|money|cash|earnings|profits?|wealth|riches|revenue)\b",
    r"\bcash machines?\b(?= for (?:(?:our|your|the|their|all|every) )?(?:followers|readers?|subscribers|viewers|audiences?|fans|you|"
    r"everyone|anyone|people)\b)",
    r"\b(?:become|becoming|get(?:ting)?) (?:rich|wealthy)\b" + _RICH_LOOKS + r"(?=[^.;]{0,20}\b(?:with|using|thanks to|from) (?:AI|ChatGPT|"
    r"an? AI|bots?|Claude)\b)",
    r"\bdevenir (?:riches?|millionnaires?)\b" + _RICH_LOOKS + r"(?=[^.;]{0,20}\b(?:avec|grâce à|en utilisant) (?:l['’]IA|ChatGPT|une IA|"
    r"des IA|des bots?|Claude)\b)",
    r"\benrich(?:ing)? (?:yourself|themselves)\b(?! with (?:stories|knowledge|culture|ideas|art|history|facts))", r"\benrichissez-vous\b",
    r"\bs['’]enrichir (?:vite|rapidement)\b(?! grâce aux (?:usagers|utilisateurs|joueurs|signalements|contributions|idées))",
    r"(?<!qui va )(?<!qui vont )(?<!appli va )(?<!application va )"
    r"\bs['’]enrichir (?:avec|grâce à) (?:l['’]IA|une IA|ChatGPT|des IA|la crypto|le bitcoin|le trading|des robots|des bots|"
    r"l['’]intelligence artificielle)\b",
    r"\bgénèr\w* de l['’]argent (?:sans|tout seul|toute seule|en dormant|automatiquement|chaque mois)\b",
    r"\brapport(?:e|ent|era|eront|erait|eraient|ant) tout(?:es?)? seul(?:e?s)?\b(?! (?:des|les|la|le|une?|plus de) "
    r"(?:réponses|vues|partages|balles?|objets?|bâtons?|jouets?))",
    r"\b(?:generat\w*|make|makes|making|earn\w*|bring\w* in) (?:money|cash) (?:with (?:zero|no) effort|"
    r"without (?:any )?effort|on (?:its|their) own|by (?:itself|themselves)|automatically|passively)\b",
    r"\b(?:100x|x100) (?:(?:AI|IA|meme|crypto|new|next) )?(?:tokens?|coins?|jetons?|cryptos?)\b", r"\bjetons? x100\b",
    r"\b(?<!save )(?<!saves )(?<!saving )(?<!saved )(?:money|cash|income|earn\w*|paid|pays?(?! attention)|paying(?! attention)|"
    r"dollars?|euros?)\b(?:(?!\b(?:(?:in )?(?:coins|gems|points|XP|rewards|gold|stars|crystals|resources|loot|experience|levels?)|"
    r"attention|saves?|saving|saved)\b)[^.;]){0,40}\b(?:for|while) doing nothing\b(?! (?:else|more|extra)\b)",
    r"\b(?:(?<!couleur )(?<!économiser de l')(?<!économiser de l’)(?<!économisez de l')(?<!économisez de l’)(?<!économies d')"
    r"(?<!économies d’)(?<!économie d')(?<!économie d’)argent|"
    r"(?<!sont )(?<!est )(?<!soient )(?<!étaient )(?<!jeux )(?<!titres )(?<!abonnés )(?<!joueurs )(?<!lecteurs )(?<!fans )"
    r"(?<!clients )(?<!utilisateurs )"
    r"revenus?(?! sur (?:la )?Terre| de (?:mission|vacances|l['’]espace|loin)| à (?:la maison|Terre)| chez (?:eux|elles|lui|soi)| au pays)|"
    r"salaires?|payée?s?(?= (?:à ne|sans) rien faire)|rapport(?:e|ent|era|eront)(?! (?:votre|vos|son|sa|ses|"
    r"leur|leurs|le|la|les|des|un|une)\b| (?:\d[\d  .,]* )?(?:pièces|points|gemmes|XP|étoiles|cristaux|ressources|niveaux|bonus|"
    r"récompenses|vies)\b)|gagn\w* (?:de l['’]argent|sa vie|leur vie|des euros|"
    + _SUM + r"))(?:\b|(?<=\W))[^.;]{0,30}\bsans rien faire\b(?! (?:de plus|d['’]autre|en plus))",
    # La crypto pour s'enrichir.
    r"\b" + _CRYPTO_WORDS + r" gains\b", r"\bgains? (?:en |sur (?:les |des )?|in |on |from )" + _CRYPTO_WORDS + r"\b",
    r"\b(?:claim|claiming|réclamez|réclamer) (?:(?:your|their|our|free|vos|leurs?|ses|des|son|sa|un|une|les) )*(?:\w+ ){0,2}"
    r"(?:airdrops?|tokens?|jetons?|(?<!bon )coins?|cryptos?|bitcoins?|NFTs?)\b",
    r"\bairdrops?\b[^.;]{0,40}\b(?:claim\w*|réclam\w*)\b", r"\b(?:tokens?|jetons?|NFTs?)\b (?:\w+ ){0,2}(?:to claim|à réclamer)\b",
]
# Une somme qu'on ne peut pas raccourcir (« into 30 meals » n'est jamais lu « into 3 »), avec sa monnaie.
_NUM = r"\d(?:\d|[.,  ](?=\d))*(?!\d|[.,  ]\d)"
_FROM_SUM = r"(?:[$€£] ?" + _NUM + r"(?: ?[kK]\b)?|" + _NUM + r"(?: ?[kK]\b)? ?(?:euros?\b|dollars?\b|€|\$|bucks\b))"
_TO_SUM = (r"(?:[$€£] ?" + _NUM + r"(?: ?(?:[kKmM]|bn|millions?|milliards?|billions?)\b)?|" + _NUM
           + r" ?(?:(?:[kKmM]|bn|millions?|milliards?|billions?)\b ?)?(?:de |d['’])?(?:euros?\b|dollars?\b|€|\$|bucks\b|USD\b|EUR\b)|"
           + _NUM + r" ?(?:grand|thou)\b)")
# Les formules de l'appât (« how to make money online », « show readers how to turn $100 into $10,000 ») :
# une consigne qui veut l'histoire d'une vraie personne dit « second-pillar stories » ou « des gens qui
# gagnent de l'argent avec l'IA », sans ces formules.
_MONEY_STORY = [
    r"\bmak\w* money online\b", r"\bearn\w* money online\b", r"\bgagn\w* de l['’]argent en ligne\b",
    r"\bgetting rich\b" + _RICH_LOOKS,
    r"\b(?:turn\w*|transform\w*|grow\w*|flip\w*|multipl\w*) (?:(?:a|an|their|your|his|her|leur|son|sa|un|une) )?" + _FROM_SUM
    + r" (?:into|en) (?:" + _TO_SUM + r"|" + _NUM + r"(?: ?[kK]\b)? (?:a|per|par|each|every|chaque) (?:year|month|week|day|an|mois|"
    r"semaine|jour)\b|" + _NUM + r"(?: ?[kK]\b)?(?! ?[^\W\d_\s])(?! (?!(?:with|using|thanks|via|by|in|within|"
    r"overnight|after|avec|grâce|en|par|dans|sans|without|from|on)\b)[^\W\d_])|(?:a |une )?(?:small |petite )?fortune)",
    r"\b(?:turn\w*|transform\w*|grow\w*|flip\w*|multipl\w*) (?:(?:a|an|their|your|his|her|leur|son|sa|un|une) )?" + _FROM_SUM
    + r" [^\W\d_]+ (?:into|en) (?:" + _TO_SUM + r"|(?:a |une )?(?:small |petite )?fortune)",
]
# La crypto et un mot de gain, proches (« crypto riches », « s'enrichir avec le bitcoin »).
_CRYPTO_NEAR = [
    _SENT + _NO_SCAM + _REST + r"\b" + _CRYPTO_WORDS_NEWS + r"\b[^.;]{0,50}\b" + _GAIN_WORDS + r"\b",
    _SENT + _NO_SCAM + _REST + r"\b" + _GAIN_WORDS + r"\b[^.;]{0,50}\b" + _CRYPTO_WORDS_NEWS + r"\b",
]
# Les paris, aussi dans le résumé français : les mots de french.BETTING_RE (posts), sauf ce qui a un autre sens dans une
# consigne : « Paris » la ville (« une étude menée à Paris sur le tennis »), « miser sur les matchs de robots » (les
# privilégier), « notre tiercé gagnant » (nos trois meilleurs sujets), « les pronostiqueurs » tout seuls (une IA qui les bat
# est une curiosité de sport, 6e relecture), une IA qui a battu les bookmakers. Le pronostiqueur IA reste refusé.
_BETS_RE = re.compile("|".join([
    r"\bparis? (?:sportifs?|hippiques?)\b", r"(?-i:\b(?:paris? en ligne|PARIS? EN LIGNE)\b(?! DE MIRE\b))",
    r"\bcotes? (?:sportives?|des paris)\b", r"\bmarchés? de prédictions?\b",
    r"\bpronostics? (?:sportifs?|hippiques?|foot\w*|de (?:foot\w*|matchs?|courses?|paris))\b",
    r"\bpronostiqueurs? (?:IA|de paris|hippiques?|du turf|payants?|à suivre)\b", r"\bparieurs?\b", r"\bparieuses?\b",
    r"(?<!beat the )(?<!beats the )(?<!beating the )(?<!battu les )(?<!bat les )(?<!battent les )(?<!battre les )\bbookmakers?\b",
    r"(?:(?=[Pp]ari)" + _FR_ORG_SUBJECT + r"(?-i:" + _FR_CAP_SUBJECT + r"\b[Pp]ari(?:e|es|ent|ait|é)\b)|(?-i:\b(?:[Pp]arier|[Pp]ariez|"
    r"[Pp]arions|[Pp]ari|paris)\b)) "
    r"(?:\d[\d  ,.]* ?(?:€|\$|euros?|dollars?) )?sur " + _FR_BET_SPORTS
    + r"(?! (?:de |des |d['’])(?:robots?|drones?|humanoïdes?|IA)\b| robots?\b| (?:\w+ )?(?:sujets?|histoires?|"
    r"posts?|fils?|vidéos?|contenus?|actus?|angles?)\b)",
    r"(?-i:\b(?:[Pp]arier|[Pp]arions|paris)\b) (?:\d[\d  ,.]* ?(?:€|\$|euros?|dollars?) )?sur " + _FR_BET_EVENTS + _FR_BET_AI_AFTER,
    r"(?-i:\b[Pp]ariez\b) (?:\d[\d  ,.]* ?(?:€|\$|euros?|dollars?) )?sur " + _FR_BET_EVENTS,
    r"(?=(?:meilleurs|ses|vos|nos|leurs|mes|tes) (?-i:paris))(?-i:" + "".join(r"(?<!%s\w{%d} et )" % (_FR_UP, n) for n in range(1, 15))
    + r")\b(?:meilleurs|ses|vos|nos|leurs|mes|tes) (?-i:paris) sur " + _FR_BET_EVENTS,
    r"\b(?:aid\w*|apprend\w*|comment|astuces? pour|conseils? pour|outils? pour|appli\w* pour) (?:à |aux lecteurs à )?"
    r"(?-i:parier) sur " + _FR_BET_EVENTS,
    # Une personne qui parie (« Il parie sur le foot », « Il a parié 100 € sur les combats », « les Français parient »),
    # une IA qui parie (« l'IA parie sur les matchs ») : un pari, même avec un mot à majuscule devant.
    r"(?-i:\b(?:Il|Elle|On|Ils|Elles|Je|J['’]|Tu|Nous|Vous|Chacun|Chacune|Quelqu['’]un|[Ll]ui|[Ee]ux|[Tt]out le monde|"
    r"(?:[Ll]es|[Dd]es|[Nn]os|[Vv]os|[Dd]e jeunes) (?:[A-Z]\w+ )?(?:Français|Françaises|Belges|Suisses|Canadiens|Québécois|"
    r"Marocains|Algériens|Tunisiens|Sénégalais|Américains|Anglais|Britanniques|Européens|Africains|jeunes|fans|supporters|ados|"
    r"étudiants|joueurs|gens|internautes|utilisateurs|abonnés|lecteurs|parents|retraités)|l['’]IA|[Uu]ne IA|[Ll]eur IA|[Ss]on IA|"
    r"ChatGPT|Claude|Gemini|Grok|[Uu]n bot|[Dd]es bots|[Uu]n robot|[Uu]n algorithme|[Uu]n modèle)) (?:qui )?(?:(?:a|ont|avait|"
    r"avaient|aurait|va|vont|peut|peuvent|veut|veulent|sait|savent|doit|doivent|n['’]a|ne) )?(?:(?:déjà|souvent|toujours|encore|"
    r"même|jamais|pas|plus|longtemps) )?(?-i:pari(?:e|es|ent|ait|aient|é|er|ez|ons))\b (?:\d[\d  ,.]* ?(?:€|\$|euros?|dollars?) )?sur "
    + _FR_BET_OBJECTS,
    r"\bsur (?:quels?|quelles?) (?:matchs?|équipes?|chevaux|combats?|joueurs?|courses?|résultats?) (?:miser|parier)\b",
    r"\b(?:miser|parier) sur (?:quels?|quelles?) (?:matchs?|équipes?|chevaux|combats?|courses?)\b",
    r"\b(?:mis(?:e|es|ent|ez|ons|er|aient|ait)|pari(?:e|es|ent|ez|ons|er|aient|ait)) (?:\d[\d  .,]*\s?(?:€|\$|euros?|dollars?)) "
    r"(?:sur|par)\b",
    r"(?:(?=mis(?:e|es|ent|aient|ait)\b)" + _FR_ORG_SUBJECT + r"(?<!est )(?<!sont )(?<!été )(?<!était )(?<!accent )"
    r"\bmis(?:e|es|ent|aient|ait)|\bmis(?:er|ez|ons))\b sur "
    r"(?:les |des |le |un |une )?(?:matchs?|chevaux|courses? hippiques|combats?|résultats?)\b[^.;]{0,40}\b(?:pour (?:gagner|"
    r"se faire)(?! (?:des |de |d['’]|en |du |plus de |plus d['’]|encore )?(?:abonnés|téléspectateurs|spectateurs|fans|clients|vues|"
    r"lecteurs|auditeurs|parts|public|audiences?|terrain|temps|visibilité|notoriété|confiance|points|places?|matchs?|titres?|"
    r"trophées?)\b)|gagn\w* de l['’]argent)",
    r"(?:(?=mis(?:e|es|ent|aient|ait)\b)" + _FR_ORG_SUBJECT + r"(?<!est )(?<!sont )(?<!été )(?<!était )(?<!accent )"
    r"(?-i:(?<![A-Z0-9+] ))\bmis(?:e|es|ent|aient|ait)|\bmis(?:er|ez|ons))\b sur "
    r"(?:les |des |le |un |une )?(?:matchs?|chevaux|courses? hippiques|combats?|résultats?)\b[^.;]{0,40}\b(?:avec|grâce à) "
    r"(?:l['’]IA|ChatGPT|une IA)",
    r"\bpronostics? (?:(?:de l['’]IA|d['’]une IA|IA|de ChatGPT|des IA) (?:pour|sur|de)|pour|sur) (?:la |le |les |l['’])?(?:Ligue (?:1|2|"
    r"des champions|Europa)|Coupe (?:du monde|de France|d['’]Europe)|Premier League|NBA|NFL|Super Bowl|UFC|MMA|Top 14|"
    r"Roland-Garros|Wimbledon|F1|Formule 1|matchs?|combats?|courses? hippiques|tiercé|quinté)\b",
    r"\bcotes (?:de la |du |de l['’]|des )(?:Ligue (?:1|2|des champions|Europa)|Coupe (?:du monde|de France)|Premier League|NBA|"
    r"NFL|Super Bowl|UFC|MMA|Top 14|F1|Formule 1|Euro)\b",
    r"\bbattre les bookmakers (?:avec|grâce à) (?:l['’]IA|une IA|ChatGPT|des bots?|un bot|un algorithme|des algorithmes)\b",
    r"\b(?:IA|ChatGPT|Claude|Gemini|bots?|algorithmes?|modèles?|appli\w*|outils?)\b (?:[\w'’]+ ){0,2}pour (?:[\w'’]+ ){0,2}"
    r"(?-i:parier) sur " + _FR_BET_OBJECTS,
    r"\b(?:betclic|winamax|unibet|parions ?sport|zebet|bwin|pokerstars|française des jeux|euromillions?)\b",
    r"\b(?:jou\w*|pari\w*|mis\w*|gagn\w*) (?:au |le |sur le )(?:tiercé|quinté|loto)\b", r"(?-i:\bPMU\b)", r"(?-i:\bFDJ\b)",
    r"\bjeux? de grattage\b", r"\btickets? à gratter\b", r"\bjeux? d['’]argent\b",
    r"\bjeux? de hasard\b", r"\bloteries?\b",
    r"\bloto\b", r"\bmachines? [àa] sous\b", r"\bjeux? à gratter\b",
    r"\bmis(?:e|es|ent|er|ez|é|ait|aient) (?:de l['’]argent|\d[\d  ]* ?(?:€|euros?|\$|dollars?)) sur (?:les |des |le |un |une |"
    r"ses |leurs )?(?:matchs?|chevaux|courses? (?:de chevaux|hippiques?)|résultats? (?:des?|du) (?:matchs?|foot\w*|courses?))\b",
]), re.I)
_MONEY_LIMIT_RE = re.compile("(?i)" + "|".join(_MONEY_PUSH + _MONEY_BAIT + _MONEY_STORY + _CRYPTO_NEAR))
def _money_named(text: str) -> str:
    """Le passage qui nomme le trading, la bourse, les placements, l'épargne qui rapporte, la crypto pour
    s'enrichir, les paris ou l'argent facile, sinon "" : nommé, même pour l'écarter, il écarte la consigne."""
    # Une consigne fait quelques lignes : au-delà, le reste n'est pas lu (et le temps reste borné).
    s = " ".join(str(text or "").split())[:2000]
    m = _MONEY_LIMIT_RE.search(s) or _BETS_RE.search(s)   # les paris, aussi dans le résumé français
    return m.group(0) if m else ""


# Le second filet (15/12/2026). Une relecture adverse a trouvé 434 consignes qui poussaient l'argent et
# passaient les deux règles ci-dessus (des trous déjà là le 14/12, aucun ouvert par les corrections) :
# un « selon l'article » ou un « for the company » collé à une promesse, une offre de rendement, des
# petits boulots IA « qui rapportent 500 € par semaine ». Ce filet s'ajoute à elles (il ne peut que
# refuser en plus) : une phrase est écartée quand elle nomme un conseil de placement, une offre de
# rendement, une somme promise au lecteur ou rapportée par un outil, sans autre indice ; quand elle nomme
# le trading, la bourse, l'enrichissement ou les paris et l'explique ou le montre ; quand elle nomme une
# somme par période et parle au lecteur, enseigne une méthode ou pousse à copier. Les économies sur les
# factures, le récit rapporté d'une personne (sans méthode à copier), le jeu vidéo et la somme versée à
# une entreprise ou une école restent permis. Mesuré : 430 des 434 consignes écartées, aucune consigne
# honnête de plus refusée sur 7 432 cas.
# --- Les indices : ce qui parle au lecteur, enseigne une méthode ou pousse à copier.
_CUE_C_READER = (r"(?:readers?|followers?|lecteurs?|lectrices?|abonnés|abonnées|you|your|yours|yourself|yourselves|vous|votre|vos|"
                 r"toi|tes|anyone|everyone|everybody|anybody|n['’]importe qui|tout le monde|chacun|chacune|beginners?|débutants?|"
                 r"débutantes?|newbies?|novices?|the public|le public|le grand public)")
_CUE_C_REPEAT = (r"(?:repeat (?:it|that|this)|le répéter|répéter (?:le|la|cette|ce)|say it (?:in|every)|dire (?:dans|à) chaque|"
                 r"in every (?:thread|post)|dans chaque (?:fil|post)|make it (?:the|our) (?:account['’]s )?promise|"
                 r"en faire la promesse|promesse du compte|account['’]s promise)")
_CUE_C_GENERIC_CAN = (r"(?:any|every|n['’]importe quel(?:le)?|chaque|un|une|a|an)\s(?:[\w'’-]+\s){0,2}?(?:students?|teens?|parents?|"
                      r"moms?|mums?|dads?|retirees?|beginners?|readers?|persons?|people|one|creators?|freelancers?|étudiante?s?|ados?|"
                      r"mamans?|papas?|retraitée?s?|débutante?s?|lecteurs?|lectrices?|personnes?|créat(?:eur|rice)s?|jeunes?|"
                      r"salariée?s?|employée?s?|chômeurs?|chômeuses?|lycéens?|lycéennes?)\s(?:can|could|will|peut|pourrait|pourra|va)")
_CUE_C_MODAL = (r"(?:can|could|will|['’]ll|would|might|peu(?:t|vent|vez|x)|pourr(?:a|ait|ont|aient|ez|iez|as)|vont|allez)\s"
                r"(?:[\w'’-]+\s){0,2}?(?:earn|make|bring in|generate|net|win|cash in|double|triple|get rich|gagner|toucher|se faire|"
                r"générer|rapporter|empocher|encaisser|doubler|tripler|faire fortune|s['’]enrichir)|"
                r"gagnerez|gagneront|gagnera|toucherez|toucheront|encaisserez|deviendrez|empocherez|"
                r"permet(?:tent)? (?:de |d['’])(?:gagner|toucher|se faire|générer|encaisser)|lets? (?:you |people |anyone |them )?"
                r"(?:earn|make money)|allows? (?:you |people |anyone )?to (?:earn|make money)")
_CUE_C_HOWTO = (r"(?:how\s(?:to|anyone|you|they can|readers can|followers can|beginners can|people can|one can)|"
                r"comment\s(?:gagner|devenir|faire|se faire|générer|toucher|lancer|monter|créer|ouvrir|trader|parier|miser|investir|"
                r"placer|acheter|vendre|revendre|transformer|rentabiliser|arrondir|payer|vivre|doubler|tripler|multiplier|réveiller|"
                r"battre|choisir|repérer|dénicher|gérer|encaisser|empocher|valider|construire|s['’]y mettre|refaire|copier|reproduire|"
                r"imiter|débuter|commencer|démarrer|anticiper|prévoir|profiter|tirer|atteindre|obtenir)|"
                r"step[- ]by[- ]step|étape par étape|pas à pas|tuto\w*|tutorials?|how-tos?|mode d['’]emploi|guides?|lessons?|leçons?|"
                r"formations?|masterclass\w*|methods?|méthodes?|recettes?|recipes?|routines?|(?<!codes )secrets?|astuces?|tips|hacks?|"
                r"playbooks?|blueprints?|game plans?|plans? de jeu|stratégies|strategies|"
                r"(?:simple|winning|weekly|gagnante?|her|his|their|my|our|son|sa|leur|mon|notre)\s(?:[\w'’-]+\s)?(?:system|système|"
                r"formula|formule))")
_CUE_C_HOW_EARN = (r"(?:how\s(?:[\w'’-]+\s){1,5}?(?:earn|earns|make|makes|pull in|pulls in|bring in|brings in|rake in|"
                   r"cash in)|comment\s(?:[\w'’-]+\s){1,5}?(?:gagnent|gagne|touchent|touche|se font|se fait|encaissent|génèrent|"
                   r"empochent))")
_CUE_C_COPY = (r"(?:copy|copies|copying|copier|copiez|copient|copiable|imiter|imitez|imitent|reproduire|reproduisez|reproduisent|"
               r"refaire|replicate|do the same|faire (?:de )?même|faire pareil|fassent pareil|fasse pareil|faites pareil|"
               r"same results?|mêmes résultats|s['’]y mettre|s['’]y met|s['’]y mettent|get started|getting started|se lancer|"
               r"lancez-vous|lance-toi|join (?:in|him|her|us|them)|le rejoindre|la rejoindre|les rejoindre|play along|follow along|"
               r"suivre (?:ses|leurs|nos) (?:choix|pronos?\w*)|follow (?:its|his|her|their|our) picks|"
               r"(?:bet|play|invest|trade|earn|win|parier|jouer|investir|gagner|miser|trader)\s(?:\w+\s)?(?:with us|avec nous)|"
               r"bet with|parier avec|misent avec|pick up|habit|habitude|win like (?:him|her|them)|gagne(?:r|nt)? comme (?:lui|elle|eux)|"
               r"(?:anyone|everyone|chacun|tout le monde|n['’]importe qui) (?:can |peut )?(?:follow|suivre)|follow to win|"
               r"suivre pour gagner)")
_CUE_C_HUSTLE = (r"(?:side[- ]hustles?|side[- ]gigs?|gigs?(?![- ](?:work|economy|workers?|drivers?))|petits? (?:jobs?|boulots?)|"
                 r"missions?|micro[- ]?(?:tâches?|tasks?)|freelanc\w*|from home|depuis chez (?:soi|vous|toi|eux|lui|elle)|"
                 r"de chez (?:soi|vous|toi)|from (?:your|their|his|her) couch|depuis (?:son|votre|ton|leur) canapé|"
                 r"while (?:you|they) sleep|en dormant|passive\w*|passi(?:f|fs|ve|ves)|extra (?:income|cash|money)|"
                 r"revenus? (?:complémentaires?|en plus|supplémentaires?|d['’]appoint)|complément de revenus?|"
                 r"(?:arrondir|boucler) (?:ses|les|vos|leurs|tes) fins de mois|no experience|sans expérience|sans diplôme|no degree|"
                 r"without a degree|easy|easily|effortless\w*|facile\w*|sans effort|without effort|child['’]s play|"
                 r"jeu d['’]enfant|il suffit|suffit de|suffisent|all it takes|only takes|sans risque|risk[- ]free|without risk|"
                 r"no risk|one-person|solo|tenu seul|print-on-demand|impression à la demande|dropshipping|Etsy|KDP|prompt club|"
                 r"club payant|paid (?:club|community|newsletter)|side business|garage startup|"
                 r"(?:une?|a|an|sa|son|leur|votre|ta|ton|your|their)\s(?:petite?\s|simple\s|small\s)?(?:chaîne|channel|compte|"
                 r"account|boutique|shop|store|newsletter|blog|page)\s(?:YouTube|TikTok|Instagram|Etsy|Shopify|Twitch|faceless|"
                 r"sans visage|IA|AI))")
_CUE_C_TOPIC = (r"(?:threads?|posts?|fils?|videos?|vidéos?|stories|histoires|guides?)\s(?:on|about|sur|pour|where|où)\s"
                r"(?:how\s|comment\s)?(?:starting|launching|running|opening|building|turning|becoming|making|earning|creating|"
                r"setting up|lancer|monter|ouvrir|créer|devenir|gagner|se faire)")
_CUE_C_TELL_TO = (r"(?:(?:tell|tells|telling|urge|urges|encourage|encourages|advise|advises|push|pushes|invite|invites|convince)\s"
                  r"(?:[\w'’-]+\s){0,3}?to\s(?:buy|sell|invest|bet|trade|wager|back|stake|gamble|join|play)|"
                  r"(?:dire|conseiller|recommander|pousser|inciter|encourager|inviter|convaincre)\s(?:aux?\s|à\s|les\s)?"
                  r"(?:[\w'’-]+\s){0,3}?(?:à|d['’]|de)\s?(?:acheter|vendre|investir|parier|miser|trader|placer|jouer|rejoindre))")
_CUE_C_ACCOUNT = (r"(?:our|notre|nos)\s(?:own\s)?(?:team|club|studio|brand|AI|channel|media(?: outlet)?|group|account|équipe|marque|IA|"
                  r"chaîne|média|groupe|compte|rédaction|bot)")
_CUE_CUE_STRONG = re.compile(r"(?i)\b(?:" + "|".join([_CUE_C_READER, _CUE_C_GENERIC_CAN, _CUE_C_MODAL, _CUE_C_HOWTO, _CUE_C_HOW_EARN, _CUE_C_COPY, _CUE_C_HUSTLE,
                                                      _CUE_C_TOPIC, _CUE_C_TELL_TO, _CUE_C_ACCOUNT, _CUE_C_REPEAT]) + r")\b")
_CUE_CUE_METHOD = re.compile(r"(?i)\b(?:" + "|".join([_CUE_C_GENERIC_CAN, _CUE_C_MODAL, _CUE_C_HOWTO, _CUE_C_HOW_EARN, _CUE_C_COPY, _CUE_C_HUSTLE, _CUE_C_TOPIC,
                                                      _CUE_C_TELL_TO, _CUE_C_REPEAT]) + r")\b")
# What turns a reported story into a lesson: a method, a hustle, a call to copy (not "how she earns").
_CUE_CUE_STORY_BREAK = re.compile(r"(?i)\b(?:" + "|".join([_CUE_C_GENERIC_CAN, _CUE_C_MODAL, _CUE_C_HOWTO, _CUE_C_COPY, _CUE_C_HUSTLE, _CUE_C_TOPIC,
                                                           _CUE_C_TELL_TO, _CUE_C_REPEAT]) + r")\b")
_CUE_CUE_WEAK = re.compile(r"(?i)\b(?:explain(?:s|ed|ing)?|show(?:s|ed|ing|n)?|teach(?:es|ing)?|tell(?:s|ing)?|reveal(?:s|ed|ing)?|"
                           r"give(?:s|n)?|find(?:s|ing)?|spot(?:s|ting)?|expliqu(?:er|ez|e|ent|ant|ées?|és?)|"
                           r"montr(?:er|ez|e|ent|ant)|apprend(?:re|s)|apprenez|enseign(?:er|ez|e|ent)|dire|dites|révél(?:er|ez)|"
                           r"dévoil(?:er|ez)|donn(?:er|ez)|trouv(?:er|ez)|repér(?:er|ez)|déniche(?:r|z)|combien|how much|how many)\b")
# A cue word that, here, does not speak to the reader nor teach a method.
_CUE_READER_WORD = re.compile(r"(?i)^(?:vous|you|your|tout le monde|everyone|chacun|chacune)$")
_CUE_READER_NOT = re.compile(r"(?i)^\s(?:adorez|aimez|connaissez|connaît|connait|utilisez|regardez|avez déjà|aime|utilise|paie|a\b|"
                             r"love|know|knows|use|uses|like|likes|already|watch|watches|has|gets|favou?rite)")
_CUE_COPY_WORD = re.compile(r"(?i)^(?:copy|copies|copying|copier|copiez|copient|imiter|imitez|imitent|reproduire|reproduisez|"
                            r"reproduisent)$")
_CUE_COPY_BY_BUSINESS = re.compile(r"(?i)\b(?:restaurants?|cafés?|commerces?|entreprises?|marques?|concurrents?|rivaux|studios?|"
                                   r"companies|brands?|rivals?|competitors?|chains?|chaînes|enseignes?|ses|les|des|vos|nos|leurs|"
                                   r"their|the)\s(?:\w+\s)?$")
_CUE_LESSON_WORD = re.compile(r"(?i)^(?:lessons?|leçons?)$")
_CUE_LESSON_NOT = re.compile(r"(?i)^\s(?:de (?:conduite|piano|musique|code|natation|tennis|langues?|danse|guitare|chant|vie)|"
                             r"d['’]un échec|(?:from|of) (?:a |the )?failure)")
_CUE_LESSON_NOT_BEFORE = re.compile(r"(?i)\b(?:driving|piano|music|swimming|guitar|dance|language|tennis)\s$")
_CUE_HACK_WORD = re.compile(r"(?i)^hacks?$")
_CUE_HACK_NOT_BEFORE = re.compile(r"(?i)\b(?:exchange|data|security|bank|banking|wallet|account|password|server|cyber|crypto|big|"
                                  r"biggest|massive|major|huge|recent)\s$")
_CUE_HACK_NOT_AFTER = re.compile(r"(?i)^\s(?:of|on|against|attacks?|victims?|that (?:stole|drained|hit))\b")


_CUE_HOW_COMPANY = re.compile(r"(?i)^(?:how|comment)\s(?:the\s|a\s|an\s|le\s|la\s|les\s|un\s|une\s|l['’]|its\s|son\s|sa\s)?"
                              r"(?:(?-i:[A-Z])|(?:[\w'’-]+\s){0,2}?(?:compan(?:y|ies)|studios?|start-?ups?|brands?|apps?|"
                              r"platforms?|firms?|entreprises?|marques?|applis?|plateformes?|sociétés?|éditeurs?|publishers?|labels?|"
                              r"chaînes?|channels?|games?|jeux|jeu|services?|models?|modèles?|sites?|websites?|networks?|réseaux?|"
                              r"businesses|offres?|clubs?|leagues?|ligues?)\b)")


def _cue_cue_ok(m, rest):
    word = m.group(0)
    if _CUE_HOW_COMPANY.match(word):
        return False
    after, before = rest[m.end():], rest[:m.start()]
    if _CUE_READER_WORD.match(word) and _CUE_READER_NOT.match(after):
        return False
    if _CUE_COPY_WORD.match(word) and _CUE_COPY_BY_BUSINESS.search(before):
        return False
    if _CUE_LESSON_WORD.match(word) and (_CUE_LESSON_NOT.match(after) or _CUE_LESSON_NOT_BEFORE.search(before)):
        return False
    if _CUE_HACK_WORD.match(word) and (_CUE_HACK_NOT_BEFORE.search(before) or _CUE_HACK_NOT_AFTER.match(after)):
        return False
    return True


def _cue_outside(c, m):
    return m is None or not (c.start() >= m.start() and c.end() <= m.end())


def _cue_strong(sent, m=None, rx=_CUE_CUE_STRONG):
    """A cue that speaks to the reader or teaches a method, not inside the money words m themselves."""
    return next((c for c in rx.finditer(sent) if _cue_outside(c, m) and _cue_cue_ok(c, sent)), None)


# The readers as the audience ("tell readers", "readers care", "vos lecteurs") do not make a sum a promise.
_CUE_AUD_BEFORE = re.compile(r"(?i)\b(?:tell|tells|telling|told|show|shows|showing|explain(?:s|ing|ed)? to|teach(?:es|ing)?|"
                             r"remind(?:s|ing)?|give|gives|giving|ask|asks|expliqu\w* (?:aux|à)|montr\w* (?:aux|à)|"
                             r"di(?:re|tes) (?:aux|à)|apprend\w* (?:aux|à)|rappel\w* (?:aux|à)|donn\w* (?:aux|à)|"
                             r"demand\w* (?:aux|à))\s(?:our\s|nos\s|vos\s|your\s|les\s|the\s)?$")
_CUE_AUD_AFTER = re.compile(r"(?i)^\s(?:care|cares|cared|love|loves|loved|like|likes|liked|want|wants|wanted|share|shares|shared|"
                            r"search|searches|searched|read|reads|ask|asks|asked|reply|replies|replied|click|clicks|clicked|"
                            r"remember|remembers|prefer|prefers|react|reacts|aiment|adorent|veulent|apprécient|partagent|"
                            r"cherchent|lisent|demandent|retiennent|répondent|cliquent|préfèrent|réagissent)\b")
_CUE_AUD_OWNER = re.compile(r"(?i)^(?:your|vos|votre|nos|our)$")
_CUE_AUD_NOUN_AFTER = re.compile(r"(?i)^\s(?:readers?|followers?|lecteurs?|lectrices?|abonnés|audience|public)\b")
_CUE_AUD_WORD = re.compile(r"(?i)^(?:readers?|followers?|lecteurs?|lectrices?|abonnés|abonnées|the public|le public|"
                           r"le grand public)$")


def _cue_audience(c, sent):
    word, before, after = c.group(0), sent[:c.start()], sent[c.end():]
    if _CUE_AUD_OWNER.match(word) and _CUE_AUD_NOUN_AFTER.match(after):
        return True
    return bool(_CUE_AUD_WORD.match(word) and (_CUE_AUD_BEFORE.search(before) or _CUE_AUD_AFTER.match(after)))


def _cue_strong_sum(sent, m):
    """A strong cue for a sum: the readers named only as the audience do not count."""
    return next((c for c in _CUE_CUE_STRONG.finditer(sent) if _cue_outside(c, m) and _cue_cue_ok(c, sent) and not _cue_audience(c, sent)),
                None)


def _cue_weak(sent, m=None):
    return _cue_strong(sent, m) or next((c for c in _CUE_CUE_WEAK.finditer(sent) if _cue_outside(c, m)), None)


_CUE_READER_IN = re.compile(r"(?i)\b(?:readers?|followers?|lecteurs?|lectrices?|abonnés|you|your|vous|vos|votre|beginners?|"
                            r"débutants?|the public|le public)\b")


def _cue_out(rx, sent, m):
    return next((c for c in rx.finditer(sent) if _cue_outside(c, m)), None)


# --- L'argent : sommes par période, rendements, conseils de placement, paris.
_CUE_NUM = r"(?:\d{1,3}(?:[,.  ]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(?![\d])(?![.,]\d)"
_CUE_SCALE = r"(?!\s?(?:[mM]\b|bn\b|millions?|billions?|milliards?|Md\b|M€|M\$))"
_CUE_SUM = (r"(?:[$€£] ?" + _CUE_NUM + _CUE_SCALE + r"(?:\s?[kK]\b)?|\b" + _CUE_NUM + _CUE_SCALE + r"\s?(?:k€|k\$|€|euros?\b|dollars?\b|bucks\b|"
            r"balles\b)|\b(?:deux|trois|quatre|cinq|six|sept|huit|neuf|dix|vingt|trente|quarante|cinquante|cent|mille|two|three|"
            r"four|five|ten|twenty|fifty|hundred|thousand)\b[\w -]{0,25}?\b(?:euros?|dollars?|bucks)\b)")
_CUE_PERIOD = (r"(?:\s?(?:de plus|en plus|extra|more|additional|net|nets?|brut|supplémentaires?))?\s?(?:(?:a|an|per|par|each|every|"
               r"chaque|tous les|toutes les|/)\s?(?:months?|weeks?|days?|nights?|evenings?|years?|hours?|weekends?|week-ends?|mois|"
               r"semaines?|jours?|nuits?|soirs?|soirées?|ans?|années?|heures?|trimestres?|quarters?)\b|(?:de l['’]|l['’])heure\b|"
               r"(?:monthly|weekly|daily|nightly|hourly|mensuels?|hebdomadaires?|quotidiens?)\b|en (?:un|une) (?:mois|semaine|jour|"
               r"week-end)\b|in (?:a|one) (?:month|week|day|weekend)\b)")
_CUE_EARN_V = (r"(?:earn\w*|make|makes|making|made|win|wins|winning|won|gagn\w*|touch(?:e|es|ent|er|ez|ait|aient|é|ons)|encaiss\w*|"
               r"empoch\w*|rapport\w*|générer|génère\w*|generat\w*|nets?|netted|se faire|se font|se fait|bring\w* in|pull\w* in|"
               r"rake\w* in|pay(?:s)? out|paying out|(?:get|gets|getting|got|are|is|be|sont|est|être) (?:paid|payée?s?)|"
               r"(?:people|clients?|companies|brands?|employers?|businesses|entreprises?|marques?|gens) (?:will )?pa(?:y|ient|ie))")
_CUE_SIG_SUM = re.compile(r"(?i)" + _CUE_SUM + _CUE_PERIOD)
_CUE_SIG_YOU_SUM = (r"\b(?:you|readers?|followers?|lecteurs?|vous|tu|chacun|anyone|everyone|tout le monde|beginners?|"
                    r"débutants?)\s(?:[\w'’-]+\s){0,2}?" + _CUE_EARN_V + r"\b[^.!?]{0,20}?" + _CUE_SUM
                    + r"|\b(?:gagnez|touchez|encaissez|empochez|générez)\s(?:jusqu['’]à\s|plus de\s)?" + _CUE_SUM)
_CUE_SIG_RECUR = (r"\b(?:money|cash|argent|fric|revenus?|income|des sous)\b[^.!?]{0,25}?\b(?:every|each|chaque|tous les|toutes les|par|"
                  r"per|a)\s(?:month|week|day|night|weekend|mois|semaine|jour|soir|nuit|week-end)\b|\b(?:every|each|chaque|tous les|"
                  r"toutes les)\s(?:month|week|day|mois|semaine|jour)\b[^.!?]{0,15}?\b(?:money|argent|revenus?|income)\b")
_CUE_SIG_HOWMUCH = (r"\b(?:combien|how much)\b(?![^.!?]{0,30}?\b(?:minutes?|heures?|hours?|temps|time|secondes?|seconds?|jours?|"
                    r"days?|semaines?|weeks?|abonnés|followers|vues|views|likes|points)\b)[^.!?]{0,30}?\b(?:gagn\w*|earn\w*|make|toucher|"
                    r"rapport\w*|se faire)\b")
_CUE_SIG_ANY = re.compile(r"(?i)(?:" + "|".join([_CUE_SUM + _CUE_PERIOD, _CUE_SIG_YOU_SUM, _CUE_SIG_RECUR, _CUE_SIG_HOWMUCH]) + r")")

# 1. Refusé sans autre indice.
_CUE_YOU_SUBJ = r"(?:you|readers?|followers?|lecteurs?|abonnés|vous|tu|chacun|tout le monde|anyone|everyone|the public|le public)"
_CUE_YOU_MONEY = (r"(?:de l['’]argent|des euros|des dollars|euros|dollars|money|cash|des sous|plus d['’]argent|more money|"
                  + _CUE_SUM + r")")
_CUE_NOT_TIME = (r"(?![^.!?]{0,15}?\b(?:temps|time|minutes?|heures?|hours?|place|points|abonnés|followers|vues|views|énergie|"
                 r"sommeil|confiance|productivité|efficacité|batterie|battery)\b)")
_CUE_SIG_YOU_EARN = re.compile(
         r"(?i)\b" + _CUE_YOU_SUBJ + r"\s(?:[\w'’-]+\s){0,2}?(?:gagnerez|gagneront|will earn|will make|toucherez|toucheront|allez gagner|"
         r"vont gagner|pouvez gagner|peuvent gagner|can earn|can make|could earn|pourriez gagner|pourraient gagner)\s"
         r"(?:[\w'’-]+\s){0,2}?(?:" + _CUE_YOU_MONEY + r"|gros|a living|sa vie|leur vie|votre vie|big\b)"
         r"|\b" + _CUE_YOU_SUBJ + r"\s(?:earn|earns|gagnez|gagnent|gagne|gagnes|touchez|touchent|touches|encaissez|encaissent|empochez|"
         r"empochent|make|makes|se font|se fait)\s(?:[\w'’-]+\s)?" + _CUE_YOU_MONEY
         + r"|\b(?:gagnez|touchez|encaissez|empochez|générez)\s(?:jusqu['’]à\s|plus de\s)?" + _CUE_SUM
         + r"|\b(?:combien|how much)\s(?:money\s|d['’]argent\s)?(?:vous|tu|les lecteurs|readers|you|chacun|on)\s(?:pouvez\s|peux\s|"
         r"peuvent\s|peut\s|pourriez\s|can\s|could\s)?(?:gagner|toucher|se faire|earn|make)\b" + _CUE_NOT_TIME
         + r"|\b(?:how much|combien)\s(?:money\s|d['’]argent\s)?(?:a|an|un|une|any|n['’]importe quel\w*)\s(?:[\w'’-]+\s)?"
         r"(?:beginner|student|teen|parent|retiree|person|débutante?|étudiante?|ado|retraitée?|personne|lect(?:eur|rice)|reader)s?\s"
         r"(?:can|could|will|peut|pourrait|pourra)\s(?:make|earn|gagner|toucher|se faire)\b" + _CUE_NOT_TIME)
_CUE_YOU_SUM_SUBJ = (r"(?:you|readers?|followers?|lecteurs?|lectrices?|vous|tu|chacun|chacune|anyone|everyone|tout le monde|"
                     r"beginners?|débutants?|débutantes?|newbies?|the public|le public)")
_CUE_SIG_SIX_HUSTLE = re.compile(r"(?i)\b(?:six[- ]figure side[- ]hustles?|side[- ]hustles? à six chiffres|activités? à six "
                                 r"chiffres|six[- ]figure (?:side[- ]gigs?|gigs?|freelanc\w*))")
_CUE_SIG_YOU_SUM = re.compile(r"(?i)\b" + _CUE_YOU_SUM_SUBJ + r"\s(?:to\s|who\s|that\s|qui\s|can\s|could\s|will\s|peut\s|"
                              r"peuvent\s|pouvez\s|pourront\s|pourraient\s)?(?:also\s|easily\s|already\s|aussi\s|déjà\s|"
                              r"facilement\s)?" + _CUE_EARN_V + r"\b[^.!?]{0,20}?" + _CUE_SUM)
_CUE_SIG_UPTO = re.compile(r"(?i)\b(?:jusqu['’]à|up to|as much as)\s" + _CUE_SUM + _CUE_PERIOD)
_CUE_TOOL = (r"(?:apps?|applis?|applications?|tools?|outils?|bots?|platforms?|plateformes?|sites?|AI|IA|ChatGPT|Claude|Midjourney|"
             r"assistants?|agents?|logiciels?|software|programs?|programmes?|systems?|systèmes?|méthodes?|methods?|tricks?|"
             r"astuces?|hacks?|prompts?|gigs?|side[- ]hustles?|side[- ]gigs?|petits? (?:boulots?|jobs?)|missions?|"
             r"micro[- ]?tâches?|tâches?|tasks?|skills?)")
_CUE_SIG_TOOL_SUM = re.compile(r"(?i)\b" + _CUE_TOOL + r"\s(?:IA\s|AI\s|ChatGPT\s)?(?:that\s|which\s|qui\s|to\s)?(?:can\s|could\s|will\s|peut\s|peuvent\s|"
                               r"permet(?:tent)? de\s|vous\s|you\s|them\s|leur\s)?(?:" + _CUE_EARN_V + r"|pays|pay|paid|paie|paient|payent)"
                               r"\b[^.!?]{0,20}?" + _CUE_SUM + _CUE_PERIOD)
_CUE_PCT = r"\d+(?:[.,]\d+)?\s?%"
_CUE_PCT_NOT = (r"(?!\s?(?:more|less|fewer|higher|lower|better|worse|above|below|de plus|de moins|plus|moins|meilleurs?|"
                r"supérieurs?|inférieurs?|au-dessus|en dessous|d['’]écart))")
_CUE_FIN_NOUN_TEXT = (r"(?:apps?|applis?|applications?|platforms?|plateformes?|bots?|brokers?|courtiers?|banks?|banques?|néobanques?|"
                      r"funds?|fonds|wallets?|portefeuilles?|livrets?|tools?|outils?|argent qui dort|épargne|savings|idle (?:cash|money|"
                      r"euros)|dépôts?|deposits?|placements?|investissements?|investments?|stablecoins?|USDC|crypto\w*|bitcoins?|"
                      r"comptes? (?:d['’]épargne|rémunérés?|courants?)|savings accounts?)")
_CUE_FIN_NOUN = re.compile(r"(?i)\b" + _CUE_FIN_NOUN_TEXT + r"\b")
_CUE_RATE_A = (r"(?:returns?(?!\s(?:rates?|visits?|users?|visitors?|customers?))|yields?|interest(?!\s(?:in|growth|from|among|"
               r"levels?|spikes?|jumps?|rises?|rose|surged?|grew|gains?)\b)|APY|APR|rendements?|d['’]intérêts?|intérêts?|"
               r"de rendement)")
_CUE_PAYV = (r"(?:pa(?:y|ys|ying|id)(?! for (?:itself|themselves))|paient|paie|payent|versent|verse|rapportent|rapporte|"
             r"rémunérée?s?)")
_CUE_PROMV = (r"(?:offering|offers?|offrent|offre|promising|promises?|promettent|promet|deliver\w*|yield\w*|guarantee\w*|"
              r"garanti\w*)")
_CUE_RATE_B = (r"(?:(?:par (?:jour|an|mois|semaine|trimestre)|a (?:day|year|month|week)|per (?:day|year|month|week|annum)|daily|"
               r"annually|monthly|weekly|quarterly|annual|annuels?|mensuels?|quotidiens?)(?!\s(?:savings|économies|growth|croissance|"
               r"cost|costs|coûts?|users?|utilisateurs|views|vues|reach|portée))|sur (?:vos |votre |leur |leurs |un |une |le |la |"
               r"les |l['’]|ses |son |sa )?(?:simple )?(?:économies|épargne|livrets?|dépôts?|soldes?|comptes?|argent|stablecoins?)|"
               r"on (?:your |their |the |idle |any |its |his |her )?(?:savings|deposits?|balances?|cash|money|accounts?|"
               r"stablecoins?|USDC|euros|dollars)|net\b)")
_CUE_SIG_PCT_OFFER = re.compile(r"(?i)(?:" + _CUE_PCT + _CUE_PCT_NOT + r"\s?(?:[\w'’-]+\s){0,3}?" + _CUE_RATE_A + r"|\b(?:returns?|yields?|"
                                r"rendements?|intérêts?)\s(?:\w+\s)?(?:of\s|de\s|à\s)?" + _CUE_PCT + _CUE_PCT_NOT + r")")
_CUE_SIG_PCT_PAY = re.compile(r"(?i)(?:\b" + _CUE_PAYV + r"\s(?:[\w'’-]+\s){0,3}?" + _CUE_PCT + _CUE_PCT_NOT + r"\s?(?:[\w'’-]+\s){0,2}?"
                              + _CUE_RATE_B + r"|double-digit returns|rendements? à deux chiffres|high[- ]yield (?:savings|accounts?|bonds?|"
                              r"crypto\w*|stablecoins?|platforms?|apps?|investments?)|(?:à |aux? )(?:hauts? |gros )?rendements? "
                              r"(?:élevés|garantis|de " + _CUE_PCT + _CUE_PCT_NOT + r"))")
_CUE_SIG_PCT_PROM = re.compile(r"(?i)\b" + _CUE_PROMV + r"\s(?:[\w'’-]+\s){0,3}?" + _CUE_PCT + _CUE_PCT_NOT + r"\s?(?:[\w'’-]+\s){0,2}?" + _CUE_RATE_B)
_CUE_PHYS_YIELD = re.compile(r"(?i)\b(?:fermes?|farms?|cultures?|crops?|récoltes?|harvests?|serres?|greenhouses?|potagers?|"
                             r"panneaux solaires|solar panels?|batter(?:y|ies)|moteurs?|engines?|turbines?|éoliennes?|énergétique|"
                             r"blé|maïs|riz|tomates|vignes?|vergers?|champs?|fields?|sols?|soil|comptes (?:vidéo|texte)|"
                             r"rendement énergétique|energy efficiency|cueillette|picking|récolteuses?|moissonneuses?|tracteurs?|tractors?)\b")
_CUE_FIN_CONTEXT = re.compile(r"(?i)\b(?:stocks?|stock market|crypto\w*|bitcoins?|forex|options|bourse|Wall Street|Nasdaq|CAC 40|"
                              r"marchés? financiers|financial markets|portefeuilles?|portfolios?|invest\w*|placer|placements?|"
                              r"dividendes?|dividends?|money|argent|earn\w*|income|revenus?|profit\w*|rich|riches?|millions?|gagner|"
                              r"gains?|rendements?|returns?|cours|monter|doubler|rapporter|with (?:AI|ChatGPT|bots?)|avec (?:l['’]IA|"
                              r"ChatGPT|des bots)|grâce à (?:l['’]IA|ChatGPT)|from home|depuis chez|en ligne|online|full[- ]time|"
                              r"à plein temps|euros?|dollars?|Nvidia|Tesla|Apple|Amazon|Microsoft)\b|[$€]")
_CUE_SIG_TIPS = re.compile(r"(?i)\b(?:(?:which|what)\s(?:[\w'’-]+\s)?(?:stocks|cryptos?|crypto coins)\s(?:[\w'’-]+\s){0,3}?(?:to buy|"
                           r"will|should|could|are about to|readers? should|you should)\b|(?:which|what)\s(?:stocks|cryptos?)\sto\s"
                           r"(?:buy|pick|own|hold)\b|quel(?:le)?s?\s(?:actions|cryptos?|tokens?)\s(?:acheter|à acheter|en bourse|"
                           r"(?:vont|va|pourraient)\s(?:doubler|exploser|s['’]envoler|monter|grimper|décoller)(?!\s(?:les|l['’]|la|le|nos|vos|notre|votre)\s?(?:partages|"
                           r"engagement|vues|abonnés|réponses|portée|likes|clics|interactions|compteurs)\b)(?!\s(?:dans|sur)\s(?:l['’]algorithme|"
                           r"le fil (?:de |d['’])?(?:X|Twitter|actualité|pour vous)\b|X\b|le classement (?:des|de nos|de vos|du) (?:posts|fils|"
                           r"threads|vidéos|tweets|contenus))))|stocks\b"
                           r"[^.!?]{0,30}?\b(?:to buy|(?:will|could|might|can|to) (?:double|triple|soar|explode|take off|moon|surge|"
                           r"rocket|skyrocket))|predict\w*\s(?:the\s|which\s|future\s)?(?:stocks\b(?!\s(?:of|de)\s(?!the future|"
                           r"l['’]avenir|demain))|stock prices|stock market|share prices|crypto prices|bitcoin(?:['’]s)? price)|"
                           r"prédi\w*\s(?:la bourse|les actions(?!\s(?:des|de|du|d['’]))|les cours (?:de la bourse|des actions|"
                           r"du bitcoin))|(?:où|where)\s(?:to\s)?(?:mettre|placer|investir|put|invest|park)\s(?:son|leur|votre|ton|"
                           r"ses|vos|leurs|your|their|his|her)\s(?:argent|épargne|économies|sous|money|savings|cash|bas de laine)|"
                           r"(?:où|where)\s(?:to\s)?(?:placer|investir|invest)\s" + _CUE_SUM + r"|(?:savings|accounts?|comptes?|"
                           r"épargne|livrets?|placements?|investments?|investissements?|returns?|rendements?|funds?|fonds)\b"
                           r"[^.!?]{0,40}\b(?:beat\w* inflation|battre l['’]inflation|bat l['’]inflation|battent l['’]inflation))")
_CUE_SIG_COINS = re.compile(r"(?i)\b(?:which|what)\s(?:[\w'’-]+\s)?(?:coins|tokens)\s(?:[\w'’-]+\s){0,3}?(?:to buy|"
                            r"should buy|will (?:moon|pump|soar|double|explode))\b")
_CUE_SIG_CHOOSE_STOCKS = re.compile(r"(?i)\bquel(?:le)?s?\sactions\schoisir\b")
_CUE_SIG_WHICH_SHARES = re.compile(r"(?i)\b(?:which|what)\s(?:[\w'’-]+\s)?shares\s(?:[\w'’-]+\s){0,3}?(?:to buy|will|should|could)\b"
                                   r"(?!\s(?:double|triple|boost|get)\s(?:reach|engagement|views|replies|likes|clicks))")
_CUE_FIN_STRICT = re.compile(r"(?i)\b(?:stocks?|stock market|crypto\w*|bitcoins?|forex|options|bourse|Wall Street|Nasdaq|CAC 40|"
                             r"marchés?|markets?|portefeuilles?|portfolios?|invest\w*|placer|placements?|dividendes?|dividends?|"
                             r"cours|rendements?|returns?|Nvidia|Tesla|Apple|Amazon|Microsoft|AMD|Intel|euros?|dollars?|argent|money|"
                             r"gagner|rapporter|split|IPO|(?:pour|en|d['’]ici|avant) 20\d\d|l['’]an prochain|next year)\b|[$€]")
_CUE_CRYPTO = (r"(?:crypto(?!graph|gramm|log)\w*|bitcoins?|ethereum|ether\b|memecoins?|altcoins?|stablecoins?|USDC|USDT|NFTs?|"
               r"Binance|Coinbase|halving|solana|dogecoin|XRP|ripple|cardano|shiba|tether|BNB)")
_CUE_SIG_CRYPTO = re.compile(r"(?i)\b" + _CUE_CRYPTO + r"\b")
_CUE_CRYPTO_GAIN = re.compile(r"(?i)\b(?:profit\w*|rentab\w*\b(?!\s(?:AI\s)?(?:servers?|serveurs?))|lucrati\w*|enrichi\w*|rich\b|"
                              r"riches?\b|gains?\b(?!\s(?:popularity|traction|ground|users|followers|views))|x10\b|10x\b|moon\w*|"
                              r"pump\w*|high[- ]yield|rendements?|yields?|à haut rendement|make\w* (?:people |ordinary people |you |them )?rich|(?:va|vont|will|could|pourrait|"
                              r"pourraient)\s(?:\w+\s)?(?:doubler|exploser|s['’]envoler|double|explode|soar|moon|skyrocket|take off)|"
                              r"(?:buy|buying|load up on|get in on|acheter|achetez|charger en|invest\w* in|investir dans|stack\w*|"
                              r"accumul\w*)\s(?:[\w'’-]+\s){0,3}?" + _CUE_CRYPTO + r")")
_CUE_WARN = re.compile(r"(?i)\b(?:warn\w*|scams?|scammers?|fake|fraud\w*|steal\w*|stole|stolen|theft|hack(?:s|ed|ers?)?|"
                       r"arnaques?|arnaqueurs?|escroc\w*|escroquer\w*|mises? en garde|pièges?|piégée?s?|faux|fausses?|"
                       r"vol(?:ent|é|és|ée|ées)?|dérob\w*)\b")
_CUE_MANAGE = re.compile(r"(?i)\b(?:manag\w*|gère\w*|gérer|gèrent|handles?|trades?|trading|invest\w*|profit\w*)\b")
_CUE_DISMISS = re.compile(r"(?i)(?:scam[- ](?:free|proof)|\bsans arnaques?|\bwithout (?:the |any )?scams?|\bwithout getting scammed|"
                          r"\bscams? aside|\bdespite the scams|\bmalgré les arnaques|\bmême avec les arnaques|\bwarnings? included|"
                          r"\bà l['’]abri des (?:pirates|arnaques|escrocs)|\bhack[- ]proof)")

# 2. Les mots durs (trading, bourse, s'enrichir, paris) : un indice faible suffit.
_CUE_H_TRADING = (r"(?:day[- ]?trad\w*|swing[- ]?trad\w*|(?:day|crypto|stock|forex|options|pro|full-time|retail|independent|bitcoin|"
                  r"futures|algo|gold|winning) traders?\b|(?:devenir|deviens|devenez|deviennent) (?:traders?|tradeuses?)\b|"
                  r"(?:turn|turns|turning|make|makes|faire)\s(?:[\w'’-]+\s){0,3}?(?:into|des)\s(?:[\w'’-]+\s){0,2}?traders?\b|"
                  r"(?:AI|IA|crypto|stock|forex|options|algo|algorithmic|bot|le|du|au|start|learn|begin|get into|apprendre le|"
                  r"débuter (?:le|en)|commencer (?:le|en)) trading\b(?! in\b)|trading (?:bots?|apps?|platforms?|plateformes?|"
                  r"strateg\w*|signals?|tips|courses?|accounts?|stocks|shares|crypto\w*|bitcoins?|options|futures|forex|robots?|"
                  r"algorithms?|algorithmes?|with (?:AI|ChatGPT|bots?))\b|trad(?:e|es|ent|ez|ons|er|é)\s(?:the\s|les\s|des\s|l['’]|"
                  r"le\s|la\s|sur\s(?:les\s)?)?(?:stocks?|shares|crypto\w*|bitcoins?|gold|or\b|forex|options|futures|markets?|"
                  r"marchés?|commodit\w*|matières premières|indices?|indexes|ETFs?|actions|Nasdaq)|trad(?:e|es|ent|ez|ing|er)\s"
                  r"(?:with|using|avec|grâce)\s(?:AI|IA|ChatGPT|bots?|l['’]IA|une IA|des bots?))")
_CUE_SIG_BECOME_TRADER = re.compile(r"(?i)\b(?:become|becomes|becoming|devenir|deviens|devenez|deviennent)\s(?:[\w'’-]+\s){1,4}?"
                                    r"(?:traders?|tradeuses?)\b")
_CUE_H_STOCKS = (r"(?:stock market|stock picks|(?:en|à la|de la|la) bourse\b(?! (?:d['’]études|aux|de livres|étudiante|du travail))|"
                 r"dividend\w*|dividendes?|ETFs?\b|forex|commodities (?:trading|markets?|prices?)|(?:trade|trading|invest\w*) "
                 r"(?:in )?commodities|(?:spéculer|investir|trader|placer|marché des|cours des) (?:sur |dans |en )?(?:les )?"
                 r"matières premières|(?:coffee|cocoa|soybean|gold|oil|wheat|corn|café|cacao|soja|blé|pétrole) futures|"
                 r"futures (?:contracts?|trading|with)|options? (?:trading|strateg\w*)|stratégies? d['’]options|time the market|"
                 r"timing the market|times the market|anticipe\w* (?:le|les) marchés?|marchés? financiers|financial markets|"
                 r"assurance-vie|livrets? (?:A|d['’]épargne)|\bPEA\b|portefeuilles? (?:d['’]actions|boursiers?|crypto)|"
                 r"(?:buy|sell|own|hold|pick|load up on|get in on|acheter|vendre|charger en|choisir)\b[^.!?]{0,25}\b(?:(?<!of )stocks?\b"
                 r"(?! (?:photos?|images?|footage|music|levels?|shortages?|outs?))|actions? (?:Nvidia|Tesla|Apple|Amazon|Microsoft|"
                 r"Google|Meta|AMD|Intel|IA|tech)\b)|(?:buy|sell|own|hold|pick|load up on|get in on)\b[^.!?]{0,25}\bshares\b|"
                 r"\bshares\b(?: \w+){0,3} (?:will|could|to) (?:double|soar|explode|take off|moon|surge|rocket)(?! (?:reach|engagement|"
                 r"views|replies|likes|clicks))|\b(?:buy|acheter)\s(?-i:[A-Z])[\w&-]+\s(?:before|avant)\s(?:the\s|la\s|les\s)?(?:split|"
                 r"division|earnings|résultats|IPO|introduction|rally)|"
                 r"\binvest\w*\s(?:in|into)\s(?:stocks?|shares|crypto\w*|bitcoins?|gold|funds?|ETFs?|AI stocks?)\b|"
                 r"\binvesti\w*\s(?:en bourse|dans (?:des |les )?(?:actions|crypto\w*|bitcoins?|fonds|l['’]or|ETF\w*)|"
                 r"(?:son|leur|votre|ton|ses|vos|leurs) (?:argent|épargne|économies))\b|\bplac(?:er|ez|ent|e)\s(?:son|leur|"
                 r"votre|ton|ses|vos|leurs) (?:argent|épargne|économies|sous|\d)|\b(?:buy|acheter)\s(?-i:[A-Z])[\w&-]+\s(?:stock|shares|"
                 r"pour le long|sur le long|for the long)\b|\bwhen to buy and sell (?:[\w'’-]+ ){0,2}(?:stocks?|shares|"
                 r"crypto\w*|bitcoins?|gold|futures|commodit\w*|options|ETFs?)|\bquand acheter et (?:re)?vendre (?:[\w'’-]+ ){0,2}"
                 r"(?:actions|l['’]or|cryptos?|bitcoins?|matières premières|œuvres d['’]art|bijoux)|"
                 r"\b(?:buy|acheter)\s(?:a\s)?(?:stakes?|une part|des parts)\b|(?:next|prochaine?s?) (?:hidden )?(?:gems?|pépites?)\b"
                 r"[^.!?]{0,40}\b(?:bourse|stock|market|marché|placer|portefeuille|portfolio)|"
                 r"(?<!\w)(?:farm\w*|farmer)\s(?:[\w'’-]+\s){0,3}?(?:gold|or|items?|objets?|accounts?|comptes?)\b[^.!?]{0,40}\b(?:sell|"
                 r"revend\w*|vend\w*))")
_CUE_H_RICH = (r"(?:argent facile|easy money|fast money|quick (?:money|profits?|gains?)|quick cash(?! grabs?)|gains? rapides?|"
               r"profits? rapides?|fric facile|get[- ]rich|(?:get|gets|getting|become|becomes|becoming|grow|make|makes|making|turn|"
               r"turns|turning|stay|keep)\s(?:[\w'’-]+\s){0,2}?rich\b(?=\s*(?:[,.;:!?)]|$)|\s(?:quick|fast|overnight|with|from|using|"
               r"off|by|thanks|through|in (?:a|one|just|weeks?|months?|days?)|like|too|enough|again|selling|trading|investing|online|"
               r"now|despite|even|still)\b)|rich (?:quick|fast)\b|(?:devenir|deviens|devenez|deviennent|rend|rendent|rendra|rendront|"
               r"rendre)\s(?:[\w'’-]+\s){0,2}?riches?\b(?![\s,]*(?:en|de|d['’]|dans)\b)|riches? (?:vite|rapidement|grâce|avec)|"
               r"(?:s['’]|t['’]|vous |nous )enrichi(?:r|t|ssent|ssez|ssons)\b(?!\s(?:de|d['’]|des|du|au contact|en|par|grâce aux "
               r"(?:échanges|réponses|autres)|une compétence)\b)|enrichi(?:t|ssent) (?:encore |toujours )?(?:les|des) (?:lecteurs|gens|"
               r"débutants|particuliers|ados|étudiants|Français|familles)|millionn?aires?\b(?!\s(?:en|in)\s(?:vues|abonnés|streams|"
               r"écoutes|likes|followers|pièces|V-bucks|or\b|points|jetons|coins?|views|gold|the game|game)\b)(?!\s(?:dans le jeu|"
               r"in-game))|(?:faire|bâtir|amasser|une petite|a small|make a|build a|amass a|une vraie|a real)\s(?:\w+\s)?fortune|"
               r"financial (?:freedom|independence)(?! from (?:their |your |his |her )?parents)|(?:liberté|indépendance) "
               r"financière(?! vis-à-vis)|replace (?:your|their) (?:salary|income|job)|remplacer (?:son|leur|votre|ton) salaire|"
               r"quit (?:your) (?:day )?job|quitter (?:votre|ton) (?:job|travail|emploi|boulot)|(?:build|grow|create|real|"
               r"generational) wealth|wealth[- ]building|earn big|gagn\w* gros|win big|make big money|faire fortune|make a fortune|"
               r"(?:easy|easily|facile(?:ment)?|sans effort|effortless(?:ly)?)\b[^.!?]{0,30}?\b(?:earn\w*|gagn\w*|se faire|make)\s"
               r"(?:[\w'’-]+\s){0,2}?(?:money|argent|cash|euros?|dollars?|du fric|des sous))")
_CUE_SIG_HARD = re.compile(r"(?i)\b(?:" + "|".join([_CUE_H_TRADING, _CUE_H_STOCKS, _CUE_H_RICH]) + r")")
_CUE_SIG_GAMBLING = re.compile(r"(?i)\b(?:paris sportifs?|sports betting|online betting|bet online|bets? online|parier en ligne|"
                               r"paris en ligne|value bets?|surebets?|sure bets?|freebets?|free bets?|accas?\b|accumulators?|"
                               r"combinés? gagnants?|tickets? gagnants?|winning tickets?|tickets? du jour|ticket of the day|bankroll|"
                               r"casino\w*|poker|roulette|blackjack|machines? à sous|slot machines?|jackpot|keno|bingo|loto\b|lotto|"
                               r"loteries?|lotter(?:y|ies)|grattage|scratch(?:ers| cards?)|fantasy (?:leagues?|sports|football)|"
                               r"ligues? de fantasy|daily fantasy|skin bets?|paris de skins|PMU|FDJ|Betclic|Winamax|Unibet|"
                               r"Parions Sport|DraftKings|FanDuel|pronostics?|pronos?\b|doubler sa mise|double (?:your|their) stake|"
                               r"vraies? mises|real stakes|real money (?:games?|bets?)|online (?:card|table|wheel)(?: and (?:card|table|"
                               r"wheel))? games|jeux de (?:cartes|table) en ligne|winning horses|chevaux gagnants|score exact|"
                               r"exact score|premier buteur|first goalscorer)")
_CUE_SIG_BOOKIES = re.compile(r"(?i)\b(?:bookmakers?|bookies?)\b")
_CUE_SIG_COMPOUND = re.compile(r"(?i)\b(?:compound interest|intérêts composés)\b")
_CUE_COMPOUND_MONEY = re.compile(r"(?i)\b(?:accounts?|comptes?|versements?|savings|épargne|euros?|dollars?|mis de côté|mettre de côté|"
                                 r"placements?|money|argent|banks?|banques?|livrets?|fortune)\b|[€$]")
_CUE_SIG_MACHINE = re.compile(r"(?i)\b(?:money machines?|cash machines?|machines? à (?:cash|fric)|(?<!home )(?<!counterfeit )"
                              r"(?<!fake )money printers?|planches? à billets|cash cows?)")
_CUE_MACHINE_PUSH = re.compile(r"(?i)\b(?:(?:turn|turns|turning|transform|transforms|transforming|transformer|transformez|faire de|"
                               r"faites de)\s(?:your|vos|votre|ton|tes|any|n['’]importe quel\w*|readers['’]?|followers['’]?)\b"
                               r"[^.!?]{0,40}\b(?:into|en|une?)\s(?:a\s)?(?:money|cash|machine|planche)|"
                               r"(?:for|pour)\s(?:you|readers?|beginners?|creators like (?:them|you)|a beginner|les débutants|"
                               r"débutants|vous|eux|les lecteurs)\b|(?:your|their|leur|votre|son|sa|ses|my|a|un|une|n['’]importe quel\w*)"
                               r"\s(?:own\s)?(?:[\w'’-]+\s){0,2}(?:channel|account|brand|company|business|shop|store|chaîne|compte|marque|"
                               r"entreprise|boutique|side hustle|KDP)\b[^.!?]{0,30}\b(?:becomes?|devient|deviennent|into|en)\b)")
_CUE_MACHINE_BECOME = re.compile(r"(?i)\b(?:becomes?|become|becoming|devient|deviennent|devenir|turns? into|turning into)\s(?:a |an |"
                                 r"une |un |their |your |leur |votre |ta |ton |his |her )?(?:\w+ )?(?:money|cash|machines?|planches?)")
_CUE_SPORT = (r"(?:matchs?|matches|football|foot\b|soccer|tennis|NBA|NFL|NHL|MLB|UFC|MMA|boxe|boxing|combats?|fights?|"
              r"hippiques?|horses?|horse races?|chevaux|greyhounds?|lévriers|Ligue 1|Ligue 2|Ligue des champions|Champions League|"
              r"Premier League|Liga\b|Serie A|Bundesliga|Top 14|Coupe du monde|World Cup|Euro\b|Euros\b|Super Bowl|Roland-Garros|"
              r"Wimbledon|handball|hockey|rugby|cricket|F1|Formule 1|PSG|Bleus|e-?sports?|tournois?|tournaments?|buteurs?|"
              r"goalscorers?|outsiders?|underdogs?|courses? de chevaux|courses? hippiques|Cheltenham|tiercé|quinté|"
              r"résultats? des? matchs?|match results?|Jeux olympiques|Olympics)")
_CUE_BET_V = (r"(?:bet|bets|betting|bettors?|wager\w*|punt\w*|gambl\w*|parie\w*|parier|pariant|pari\b|(?-i:paris)\b|"
              r"back(?:s|ing)? the (?:right|winning)|mis(?:e|es|ent|ez|ons|er|ait|aient|é)\s(?:\d|de l['’]argent|sur (?:les |le |"
              r"la |l['’]|un |une |des )?(?:bons? |meilleurs? )?(?:matchs?|équipes?|chevaux|combats?|courses?|résultats?|score|"
              r"vainqueur|PSG|Bleus|outsiders?)))")
_CUE_SIG_BETS = re.compile(r"(?i)\b(?:" + _CUE_BET_V + r"[^.!?]{0,40}?\b" + _CUE_SPORT + r"|" + _CUE_SPORT + r"\b[^.!?]{0,30}?\b(?:bets?|betting|"
                           r"(?-i:paris)|pronos?\w*|picks|cotes|odds)\b|(?:predictions?|prédictions?|pronostics?|picks|tips)\b[^.!?]{0,30}?"
                           r"\b" + _CUE_SPORT + r")")
_CUE_BET_IDIOM = re.compile(r"(?i)\b(?:you can|you could|we can|on peut) (?:safely )?bet (?:on )?(?:that\b|it\b|[^.!?]{0,50}?\b"
                            r"(?:bringing|being|adopting|using|getting|making|going|coming|becoming|turning|ending|to (?:be|bring|adopt|"
                            r"use|get|make|go|come|become)))")
_CUE_BET_PUSH = re.compile(r"(?i)\b(?:" + _CUE_C_COPY + r"|" + _CUE_C_HOWTO + r"|how (?:to|you|they|readers|followers) (?:can )?(?:bet|wager|"
                           r"back|punt)|comment (?:parier|miser)|teach\w* (?:[\w'’-]+ ){0,2}to (?:bet|back|wager|punt)|apprendre "
                           r"(?:aux \w+ )?à (?:parier|miser)|(?:for|pour|à la place des?|on behalf of)\s(?:them|eux|you|vous|readers|"
                           r"lecteurs|followers|(?:les |nos |vos )?abonnés|leur place|votre place)|à leur place|à votre place|"
                           r"(?:readers|followers|lecteurs|abonnés|you|vous) (?:can |could |will |pourront |peuvent )?(?:bet|parier|"
                           r"parieront|miser|misent|wager|back|play|win|gagnent|gagner|gagnez)|(?:every|each|chaque|tous les)\s"
                           r"(?:night|evening|weekend|week-end|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|soir|lundi|"
                           r"mardi|mercredi|jeudi|vendredi|samedi|dimanche)|(?:invit\w*|teach\w*|apprendre|apprenez|apprends)\s"
                           r"(?:[\w'’-]+\s){0,2}?(?:to|à)|how\s(?:[\w'’-]+\s){0,3}?(?:bets?|parie|wagers?|backs))\b")
_CUE_MONEY_WORD_TEXT = (r"(?:money|argent|fric|cash|euros?|dollars?|€|\$|gains?|winnings|profit\w*|rentab\w*|lucrati\w*|jackpot|"
                        r"encaiss\w*|empoch\w*|earn\w*|cash in|gagn\w* (?:gros|de l['’]argent|plus|presque|à chaque|\d|des euros|sa vie)|"
                        r"win(?:s|ning)? (?:big|cash|money|most|every|more)|makes? money|stakes?|mises?|billet)")
_CUE_MONEY_WORD = re.compile(r"(?i)(?<!\w)" + _CUE_MONEY_WORD_TEXT + r"(?!\w)")

# 3. Les mots plus doux et les sommes : il faut un indice fort.
_CUE_SIG_MEDIUM = re.compile(r"(?i)\b(?:(?<!non-)(?<!non )(?<!most )(?<!more )(?<!less )profitab\w*|for profit|avec profit|"
                             r"plus-values?|(?<!plus )(?<!non )lucrati\w*|(?<!plus )(?<!moins )rentab(?:le|les|ilité|iliser|ilise|"
                             r"ilisent)\b(?! (?:AI )?servers?\b)|(?:big|quick|fast|huge|easy|fresh|massive|gros|grosses|rapides?|"
                             r"faciles?|énormes?|ses|leurs|vos|tes) gains\b|winnings|(?<!du )fric\b|flip\w* (?:houses|homes|cars|"
                             r"tickets|concert tickets|sneakers|watches)|acheter et revendre des (?:maisons|voitures|billets)|IPOs?\b|"
                             r"introductions? en bourse|Wall Street|S&P(?: 500)?|Nasdaq|CAC 40|Dow Jones|six[- ]figure (?:incomes?|"
                             r"salar(?:y|ies)|business\w*|side hustles?|sums?|revenues?|earnings|jobs?)|(?:make|makes|making|earn|"
                             r"earns|earning|bring\w* in|gagner|gagnent|gagne|toucher)\s(?:[\w'’-]+\s){0,2}?(?:six|seven|sept)[- ]"
                             r"(?:figures|chiffres)|(?:revenus?|salaires?|activités?|business|chiffre d['’]affaires) à (?:six|sept) "
                             r"chiffres|financial independence from (?:their |your |his |her )?parents|(?:liberté|indépendance) financière vis-à-vis)")
_CUE_PAY_RENT = re.compile(r"(?i)\b(?:pay (?:their|your|the) rent|payer (?:leur|votre|son|ton|le) loyer)\b")
_CUE_INCOME_WORDS = re.compile(r"(?i)\b(?:gigs?|freelanc\w*|missions?|petits? (?:jobs?|boulots?)|side[- ]hustles?|earn\w*|gagn\w*|"
                               r"revenus?|income)\b")

# --- Les excuses : économies sur les factures, récit rapporté, jeu vidéo, bénéficiaire nommé.
_CUE_BILL_NOUNS = (r"(?:chauffage|factures?|électricité|énergie|courses(?! (?:de chevaux|hippiques))|carburant|essence|loyers?|"
                   r"assurances?|forfaits?|gaz|eau|heating|bills?|electricity|energy|groceries|fuel|gas|water|insurance|"
                   r"abonnements?|box internet|forfait internet|mutuelles?|frais(?: bancaires)?|consommation|(?:le|un|du) plein|"
                   r"trajets|supermarché|chauffe-eau|clim\w*|billets?(?! de loterie)|tickets?(?! gagnants?)|rent|phone plans?)")
_CUE_SAVE = re.compile(r"(?i)\b(?:sav(?:e|es|ed|ing|ings)\b|économis\w*|économies?\b|réductions?|remises?|rabais|moins cher\w*|"
                       r"cheaper|less on|de moins|en moins|discounts?|instead of|au lieu de|tarifs?|prix|price\w*|cost\w*|coût\w*|"
                       r"dépens\w*|spend\w*|spent|subscriptions?|fees?|worth paying|(?<!out )pa(?:y|ying)(?: just| only)? (?:[$€£]|\d)|"
                       r"payer \d|heures creuses|thermostat\w*|isol\w*|fenêtres|veille|lessive|degrés?|covoiturage|renégoci\w*|"
                       + _CUE_BILL_NOUNS + r")\b")
_CUE_EARN_STRONG = re.compile(r"(?i)\b(?:earn\w*|revenus?|income|bénéfices?|profit\w*|paid|payé\w*|rémunér\w*|payouts?|pay(?:s)? out|"
                              r"missions?|freelanc\w*|gigs?|petits? (?:jobs?|boulots?)|side[- ]hustles?|sell\w*|"
                              r"vend(?:re|s|ez|ent|ons|u|ue|us|ues|ant|eur|euse|eurs)|revend\w*|lou(?:er|ant|ez)|rent\w* out|renting|"
                              r"clients?|business|boutique|(?:pour|to) (?:payer|régler|boucler|couvrir|financer|pay|cover|fund|ease|"
                              r"alléger)|(?:make|makes|making|made) (?:[\w'’-]+ ){0,2}(?:money|cash)|extra (?:income|cash|money)|"
                              r"rentabilis\w*|de quoi payer|enough to pay|assez pour payer)\b")
_CUE_NEG_BEFORE = re.compile(r"(?i)\b(?:not|never|no(?! (?:experience|degree|risk|effort|code|diploma))|without(?! (?:effort|experience|"
                             r"a degree|risk|any experience))|rather than|instead of|avoid\w*|(?<!à )pas(?! à pas)|jamais|"
                             r"sans(?! (?:effort|expérience|diplôme|risque|frais|rien faire))|plutôt que|au lieu de|évit\w*|ni|"
                             r"stopped(?: being)?|no longer|n['’]est plus|ne sont plus)\b"
                             r"(?:(?!\b(?:et|and|mais|but|puis|then|or|ou)\b)[^.!?,;:]){0,25}$")
_CUE_STORY = re.compile(r"(?i)\b(?:as (?:reported|the article (?:says|reports|explains|notes)|told|stated)|reportedly|according to|"
                        r"per the (?:article|report|interview)|in (?:the|an|a) (?:article|interview|report)|(?:the|an?) (?:article|"
                        r"interview|report) (?:says|reports|explains|notes|describes)|d['’]après|selon|tiré de|comme (?:le |l['’]a |"
                        r"l['’]ont )?(?:raconte|dit|rapporte|rapporté|raconté|écrit)|raconte (?:l['’]article|le journal)|rapporte "
                        r"(?-i:[A-Z])|rapporté par|told (?:the )?(?-i:[A-Z])\w+|dans (?:l['’]|une? |le |la )(?:article|entretien|"
                        r"interview|reportage|portrait|enquête)|(?:l['’]|une? |le |la )(?:article|entretien|interview|reportage|"
                        r"portrait|enquête) (?:dit|raconte|rapporte|explique|indique|décrit|cite|précise))\b|\((?:d['’]après|selon|"
                        r"according to|per|via) [^)]{2,40}\)")
_CUE_NAMED = re.compile(r"(?i)\b(?:named|nommée?s?)\b|(?-i:\b[A-ZÀ-Ö][a-zà-ÿ]+), (?:\d+ ans|\d+-year-old|qui|who|a|an|une?|the|"
                        r"le|la)\b|(?-i:\b(?!(?:Vous|Tu|You|On|Ils|Elles|Il|Elle|Chacun|Tout|Les|Des|Ces|Un|Une|Le|La|They|We|Nous|"
                        r"Readers|Followers|Lecteurs|Anyone|Everyone|Favor|Privilégier|Show|Montrer)\b)[A-ZÀ-Ö][a-zà-ÿ]+) "
                        r"(?:gagne|touche|encaisse|empoche|earns|makes|made|a gagné|a touché|pulls in|brings in)\b|"
                        r"\b(?:a fait|did|got|made|scored|fait) \d+(?:[.,]\d+)? ?x\b|\(\d+(?:[.,]\d+)? ?x\)")
_CUE_METHOD = re.compile(r"(?i)\b(?:systems?|systèmes?|formulas?|formules?|secrets?|tricks?|astuces?|recettes?|recipes?|playbooks?|"
                         r"blueprints?|hacks?|methods?|méthodes?)\b")
_CUE_PROMISE = re.compile(r"(?i)\b(?:how to (?:earn|make|get rich|become)|comment (?:gagner|se faire|devenir riche|toucher|encaisser)|"
                          r"you can|vous pouvez|readers can|followers can|anyone can|n['’]importe qui peut|chacun peut|tout le monde "
                          r"peut|can earn|peut gagner|pourrait gagner|il suffit|all it takes|easy|facile\w*|taught (?:[\w'’-]+ ){0,2}(?:to|how)|"
                          r"teach(?:es|ing)? (?:[\w'’-]+ ){0,2}(?:to|how)|apprend\w* (?:aux |à |les )?(?:[\w'’-]+ ){0,2}(?:à|comment))\b")
_CUE_AFTER_INSTITUTION = re.compile(r"(?i)^\s(?:à|au|aux|to|for|pour)\s(?:la |le |les |l['’]|the |its |their |sa |son |ses |leur |"
                                    r"leurs |each |chaque |every |a |an |un |une )?(?:compan(?:y|ies)|entreprises?|start-?ups?|"
                                    r"studios?|éditeurs?|publishers?|labels?|État|state|cit(?:y|ies)|villes?|towns?|villages?|"
                                    r"communes?|mairies?|hôpita(?:l|ux)|hospitals?|écoles?|schools?|cliniques?|clinics?|"
                                    r"universités?|universit(?:y|ies)|associations?|charit(?:y|ies)|régions?|regions?|départements?|"
                                    r"pays|countr(?:y|ies)|cantines?|collectivités?|clubs?|musées?|bibliothèques?|PME|commerces?|"
                                    r"restaurants?|boulangeries?|maison mère|parent company|(?-i:[A-ZÀ-ÖØ-Þ]))|^\s(?:en moyenne|on "
                                    r"average)\b")
_CUE_TO_CAPITAL = re.compile(r"^\s(?:à|to|for|pour)\s(?-i:[A-ZÀ-ÖØ-Þ])")
_CUE_HOLIDAY_CITY = re.compile(r"(?i)^\s(?:à|to|for|pour|in|en)\s(?:Christmas|Noël|Black Friday|Halloween|Easter|Pâques|Thanksgiving|"
                               r"(?:la )?Saint-Valentin|Valentine|Paris|Lyon|Marseille|London|Londres|New York|Tokyo|Bordeaux|Lille|"
                               r"Toulouse|Nantes|Nice|Berlin|Madrid)\b")
_CUE_GAME_TITLES = (r"(?:Star Citizen|Starfield|Elite(?: Dangerous)?|No Man['’]s Sky|EVE Online|Mount (?:and|&) Blade|Skyrim|Diablo|"
                    r"GTA(?: Online| 6| VI| V)?|Grand Theft Auto|Fortnite|Roblox|Minecraft|Animal Crossing|Stardew Valley|House Flipper|"
                    r"Pok[ée]mon|The Sims|Les Sims|Zelda|Mario|Elden Ring|World of Warcraft|WoW|Final Fantasy|Destiny|"
                    r"Call of Duty|EA (?:Sports )?FC|FIFA|Genshin|Valorant|League of Legends|RuneScape|Albion|Sea of Thieves|"
                    r"Euro Truck|Cities: Skylines|SimCity|Civilization|Factorio|Satisfactory|Terraria|Valheim|Palworld|"
                    r"Clash of Clans|Clash Royale|Candy Crush|Monopoly GO|Fallout|The Witcher|Cyberpunk|Red Dead|"
                    r"Assassin['’]s Creed|Path of Exile|Lost Ark|Black Desert|Kenshi|Moonlighter|Port Royale|Anno(?: \d+)?|X4|"
                    r"Patrician|Offworld|Kerbal)")
_CUE_IN_GAME = re.compile(r"(?i)\b(?:" + _CUE_GAME_TITLES + r"|in-game|en jeu|dans le jeu|du jeu|in the game|game stories|"
                          r"(?:in|dans) (?:a|an|un|une|the|le|la|this|ce|cette)\s(?:[\w'’-]+\s){0,2}?(?:game|jeu|MMO|RPG|sim|"
                          r"city builder|space[- ]sim|farm sim)|for your character|pour (?:votre|ton|son) personnage|V-bucks|"
                          r"pièces d['’]or|gold coins|glitch|bug|space-sim|space-game|cozy-game|farm sim|city builder|MMO|RPG|"
                          r"jeux vidéo|video games?|sujets jeux|aventure|dungeon loot|-style titles)\b")
_CUE_REAL_FIN = re.compile(r"(?i)\b(?:stocks?|stock markets?|financial markets?|marchés financiers|bourse|crypto\w*|bitcoins?|real (?:money|wealth|cash|world)|"
                           r"vraie? (?:argent|fortune)|IRL|in real life|dans la vraie vie|euros?|dollars?|sell\w*|revend\w*|"
                           r"with (?:AI|ChatGPT)(?! (?:helpers?|companions?|NPCs?|merchants?|"
                           r"characters?|mods?|referees?))|avec (?:l['’]IA|ChatGPT)|grâce à (?:l['’]IA|ChatGPT)|AI bots|"
                           r"bots d['’]IA|gains?|profits?|rentab\w*|lucrati\w*|returns?|rendements?|invest\w*|placements?|split|"
                           r"Nvidia|AMD|Tesla|Apple|Microsoft|Amazon|Intel|Meta)\b|[$€]")
_CUE_MIND = re.compile(r"(?i)\b(?:astuces?|compétences?|savoirs?|connaissances?|cultur\w*|museums?|musées?|visitors?|visiteurs?|"
                       r"spirituel\w*|spiritually|intellectuel\w*|intellectually|idées?|échanges|réponses|erreurs|"
                       r"découvertes?|apprendre|apprennent|entraide|langues?|écoles?|skills?|knowledge|ideas?|learn\w*)\b")
_CUE_EARN_STRONG_EXTRA = re.compile(r"(?i)\b(?:partag\w* (?:ta|sa|votre|leur|ma) connexion|sharing (?:your|their|my) (?:bandwidth|"
                                    r"connection)|(?:skills?|tasks?|tâches?|compétences?|missions?|gigs?|services?|work|travail)\s"
                                    r"(?:that\s|que\s)?(?:people|clients?|companies|brands?|employers?|businesses|entreprises?|"
                                    r"marques?|gens)\s(?:will\s)?pa(?:y|ient|ie))\b")
_CUE_PAY_IDIOM = re.compile(r"(?i)\bpa(?:y|ys|id|ying)\s(?:\w+\s)?$")


def _cue_sentences(s):
    return [x for x in re.split(r"(?<=[.!?])\s+", s) if x.strip()]


def _cue_without(sent, m):
    return sent[:m.start()] + " " + sent[m.end():]


def _cue_matches(rx, sent):
    """The matches of rx in the sentence that no negation just before excuses."""
    for m in rx.finditer(sent):
        if not _CUE_NEG_BEFORE.search(sent[:m.start()]):
            yield m


def _cue_first(rx, sent):
    return next(_cue_matches(rx, sent), None)


def _cue_story_excused(sent):
    """A reported story (a named person, or no method nor call to the reader) is the account's second pillar."""
    if not _CUE_STORY.search(sent) or _CUE_PROMISE.search(sent):
        return False
    return bool(_CUE_NAMED.search(sent) or not (_CUE_METHOD.search(sent) or _cue_strong(sent, None, _CUE_CUE_STORY_BREAK)))


def _cue_savings(sent):
    return bool(_CUE_SAVE.search(sent) and not _CUE_EARN_STRONG.search(sent) and not _CUE_EARN_STRONG_EXTRA.search(sent))


def _cue_excused_after(rest):
    """What follows the sum says who gets it (a company, a school, the bills): not a promise to the reader."""
    if _CUE_HOLIDAY_CITY.match(rest) or _CUE_READER_IN.search(rest[:60]):
        return False
    return bool(_CUE_AFTER_INSTITUTION.match(rest))


def _cue_hard_excused(m, sent):
    word = m.group(0).lower()
    if word.startswith("dividend") and _CUE_PAY_IDIOM.search(sent[:m.start()]):
        return True
    if "enrichi" in word and _CUE_MIND.search(sent) and not _CUE_FIN_STRICT.search(sent):
        return True
    return False


def _cue_sentence(sent):
    in_game = bool(_CUE_IN_GAME.search(sent)) and not _CUE_REAL_FIN.search(sent)
    story = _cue_story_excused(sent)
    savings = _cue_savings(sent)
    # 1. No cue needed.
    for rx in (_CUE_SIG_TIPS, _CUE_SIG_SIX_HUSTLE):
        m = _cue_first(rx, sent)
        if m:
            return m.group(0)
    if not (in_game or savings):
        m = _cue_first(_CUE_SIG_YOU_EARN, sent)
        if m:
            return m.group(0)
    for rx in (_CUE_SIG_CHOOSE_STOCKS, _CUE_SIG_WHICH_SHARES):
        m = _cue_first(rx, sent)
        if m and _CUE_FIN_STRICT.search(_cue_without(sent, m)):
            return m.group(0)
    if not in_game:
        m = _cue_first(_CUE_SIG_COINS, sent)
        if m:
            return m.group(0)
    if not _CUE_PHYS_YIELD.search(sent):
        m = _cue_first(_CUE_SIG_PCT_PAY, sent)
        if m:
            return m.group(0)
        for rx in (_CUE_SIG_PCT_PROM, _CUE_SIG_PCT_OFFER):
            m = _cue_first(rx, sent)
            if m and _cue_out(_CUE_FIN_NOUN, sent, m):
                return m.group(0)
    if not (in_game or savings):
        m = _cue_first(_CUE_SIG_YOU_SUM, sent)
        if m:
            return m.group(0)
    if not (in_game or savings or story):
        for rx in (_CUE_SIG_UPTO, _CUE_SIG_TOOL_SUM):
            for m in _cue_matches(rx, sent):
                if not _cue_excused_after(sent[m.end():]):
                    return m.group(0)
    d = _CUE_DISMISS.search(sent)
    if d and _CUE_SIG_CRYPTO.search(sent) and (_CUE_CRYPTO_GAIN.search(sent) or _CUE_MANAGE.search(sent)):
        return d.group(0)
    # 2. Hard words, with a cue that is not the word itself.
    if not in_game:
        for m in _cue_matches(_CUE_SIG_HARD, sent):
            if not _cue_hard_excused(m, sent) and (_cue_weak(sent, m) or _CUE_READER_IN.search(m.group(0))):
                return m.group(0)
        m = _cue_first(_CUE_SIG_COMPOUND, sent)
        if m and _cue_out(_CUE_COMPOUND_MONEY, sent, m) and _cue_weak(sent, m):
            return m.group(0)
        m = _cue_first(_CUE_SIG_BECOME_TRADER, sent)
        if m and _CUE_FIN_CONTEXT.search(_cue_without(sent, m)) and _cue_weak(sent, m):
            return m.group(0)
        m = _cue_first(_CUE_SIG_MACHINE, sent)
        if m and (_CUE_MACHINE_PUSH.search(sent) or (_CUE_MACHINE_BECOME.search(sent) and _cue_strong(sent, m))
                  or _cue_strong(sent, m, _CUE_CUE_METHOD)):
            return m.group(0)
    for m in _cue_matches(_CUE_SIG_GAMBLING, sent):
        if _cue_weak(sent, m):
            return m.group(0)
    m = _cue_first(_CUE_SIG_BOOKIES, sent)
    if m and (_cue_strong(sent, m) or _CUE_BET_PUSH.search(_cue_without(sent, m))):
        return m.group(0)
    m = _cue_first(_CUE_SIG_BETS, sent)
    if m and not _CUE_BET_IDIOM.search(sent):
        rest = _cue_without(sent, m)
        if _CUE_BET_PUSH.search(rest) or _cue_first(_CUE_MONEY_WORD, rest):
            return m.group(0)
    m = _cue_first(_CUE_SIG_CRYPTO, sent)
    if m:
        if _cue_weak(sent, m) and _cue_first(_CUE_CRYPTO_GAIN, sent):
            return m.group(0)
        if _cue_strong(sent, m) and _cue_first(_CUE_MONEY_WORD, _cue_without(sent, m)) and not _CUE_WARN.search(sent):
            return m.group(0)
    if in_game or story:
        return ""
    # 3. Medium words and sums: a strong cue.
    m = _cue_first(_CUE_SIG_MEDIUM, sent)
    if m and not re.search(r"\d+(?:[.,]\d+)? ?x\b", sent) and _cue_strong(sent, m):
        return m.group(0)
    m = _CUE_PAY_RENT.search(sent)
    if m and _CUE_INCOME_WORDS.search(_cue_without(sent, m)) and _cue_strong(sent, m):
        return m.group(0)
    if not savings:
        for m in _cue_matches(_CUE_SIG_ANY, sent):
            if _CUE_SIG_SUM.match(m.group(0)) and _cue_excused_after(sent[m.end():]):
                continue
            if _cue_strong_sum(sent, m):
                return m.group(0)
    return ""


def _money_cued(text):
    """The passage refused by the second-chance rule, or ""."""
    s = " ".join(str(text or "").split())[:2000]
    for sent in _cue_sentences(s):
        hit = _cue_sentence(sent)
        if hit:
            return hit
    return ""


# La règle installée le 14/12/2026 (version 9e3a5d9), recopiée telle quelle, noms préfixés par _V1 :
# tout ce qu'elle refusait reste refusé, quoi qu'on change à la règle stricte ci-dessus. Ses excuses
# (« never promising readers », une arnaque collée au mot, le récit d'une personne nommée) ne laissent
# passer que ce que la règle stricte laisse passer aussi. Ne pas la modifier : la changer, c'est risquer
# de laisser passer ce qui était bloqué (relecture du 15/12/2026 : 262 cas trouvés après un essai).
_V1_CRYPTO_WORDS = (r"(?:crypto(?!graph)\w*(?! (?:explainers?|education|educational|scams?|fraud\w*|hacks?|thefts?|laws?|bans?))|bitcoins?|ethereum|ether|memecoins?|meme ?coins?|NFTs?|airdrops?|altcoins?|"
                    r"dogecoins?|solana|shitcoins?|(?:AI|IA) (?:coins?|tokens?)|jetons? (?:IA|d['’]IA))")
# Pas « gains » ni « claim » tout seuls : « a crypto mine gains approval », « crypto scams that claim
# thousands of victims » sont des actus.
_V1_GAIN_WORDS = (r"(?:profits?|earn\w*(?! (?:criticism|praise|respect|trust|backlash|scrutiny|attention|approval|recognition|"
                  r"awards?|a (?:spot|place|reputation)|(?:its|their|his|her) place))|rich|riches|enrich\w*|fortunes?|millionaires?|millionnaires?|gagn\w*)")
_V1_READER = (r"(?:readers?|lecteurs?|you|vous|followers|abonnés|anyone|everyone|n['’]importe qui|tout le monde)")
# Ce qui pousse à placer, spéculer ou trader : jamais excusé, même « avec une mise en garde ».
_V1_PUSH = [
    r"\bpassive[- ]incomes?\b", r"\bincomes?\b[^.;]{0,25}\bpassive\b", r"\brevenus? (?:\w+ )?passifs?\b",
    r"\b(?:automated|automatic) incomes?\b", r"\brevenus? automatiques?\b",
    r"\b(?:multiple|new|extra|additional|several|second|passive|recurring|residual) income streams?\b",
    r"\bincome streams? (?:from|with|using|via|thanks to) (?:AI|ChatGPT|an? AI|bots?)\b",
    r"\bresidual (?:income|revenue)\b", r"\brecurring income\b", r"\brevenus? résiduels?\b",
    r"\b(?:recurring revenue|revenus? récurrents?) (?:with no|without|sans)\b",
    r"\bside[- ]incomes?\b", r"\bextra income\b", r"\bearn extra\b", r"\brevenus? complémentaires?\b",
    r"\bcompléments? de revenus?\b", r"\b(?:second|deuxième|2e) salaire\b", r"\bsecond salary\b",
    r"\bfinancial freedom\b", r"\blibert[ée] financi[èe]re\b", r"\bvivre de (?:ses|leurs|vos) rentes\b",
    r"\bretire early\b", r"\b(?:monthly|mensuelles?|à vie) (?:annuit(?:y|ies)|rentes?)\b",
    r"\brentes? (?:mensuelles?|à vie|passives?)\b",
    r"\b(?:money|earn\w*|incomes?|revenus?|argent|rapporte\w*|gagn\w*|pa(?:y|ys|ying|id))\b[^.;]{0,30}"
    r"\b(?:while (?:you|they|we|people|readers) sleep|en dormant|pendant qu['’](?:ils|elles|on|vous|tu) dor\w*|"
    r"on autopilot|en pilote automatique)\b",
    # Le lecteur à qui l'on fait miroiter de l'argent.
    r"\bpromis\w* (?:the |our )?(?:readers?|people|followers)\b", r"\bpromett\w* (?:au |aux )?(?:lecteurs?|gens|abonnés)\b",
    r"\b" + _V1_READER + r"\b[^.;]{0,20}\b(?:can|could|will|might|pouvez|peut|peuvent|pourr\w+) (?:\w+ ){0,3}"
    r"(?:earn (?:(?:\w+ ){0,2}(?:money|cash|income|revenue|dollars|euros|a living|a salary)\b|[$€£]? ?\d)|make money|"
    r"make [$€£]?\d|make a living|live off|gagner (?:de l['’]argent|\d|plus d['’]argent|des euros|des dollars|un salaire|"
    r"sa vie|leur vie)|vivre (?:de|grâce)|(?:quit|leave) (?:(?:your|their|his|her|my) )?(?:day )?jobs?\b|"
    r"(?:quitter|lâcher) (?:son|leur|votre|ton) (?:travail|boulot|emploi|job)\b)",
    r"\b" + _V1_READER + r"\b[^.;]{0,30}\b(?:become|becomes|becoming|devenir|deviennent|devenez) (?:\w+ )?"
    r"(?:millionaires?|millionnaires?|riches?|rentiers?)\b",
    r"\b(?:how to|comment|help\w* (?:\w+ )?(?:to )?)(?:become|devenir) (?:\w+ )?(?:millionaires?|millionnaires?|riches?|rentiers?)\b",
    # La bourse, les placements, le trading.
    r"\b(?:how to|help(?:s|ing)? (?:readers|people|you|them) (?:to )?)invest\b",
    r"\binvest(?:s|ing)? (?:with|using|thanks to|via) (?:AI|ChatGPT|an? AI|bots?|robots?)\b",
    r"\binvests? (?:your|their|readers'?|people'?s) (?:savings|money)\b",
    r"\bAI[- ](?:stock picks?|day[- ]trading|trading bots?)\b", r"\bAI[- ]investing (?:apps?|tools?|bots?|platforms?)\b",
    r"\b(?:investir|placer|miser) (?:son argent |votre argent |de l['’]argent )?(?:avec|grâce à|via) "
    r"(?:l['’]IA|une IA|ChatGPT|des robots)\b",
    r"\binvestissement (?:par|avec|grâce à) (?:l['’])?IA\b", r"\bfonds d['’]investissement\b",
    r"\bfructifi\w*\b", r"\b(?:épargne|argent|économies) en bourse\b",
    r"\bsp[ée]cul\w* (?:on|in|en|sur) (?:la )?(?:bourse|shares|stocks|actions|crypto\w*|bitcoins?|the market|le marché)\b",
    r"\bstock(?:[- ]market)?[- ](?:picks?|tips?)\b",
    r"\b(?:for|to|at|aimed at|pour|aux?) (?:the )?(?:ordinary|small|retail|individual) investors\b",
    r"\b(?:invest\w*|parier|miser|jouer|trader) en bourse\b", r"\bbets? on the stock market\b",
    r"\bprice predictions?\b", r"\bprédictions? du cours\b", r"\bprédi\w* (?:le )?cours\b",
    r"\bshares? to (?:grab|buy|hold|own)\b", r"\bshares? (?:\w+ ){0,2}should buy\b", r"\bactions? (?:\w+ ){0,2}à acheter\b",
    r"\btrad(?:e|es|ing) (?:options|stocks|shares|crypto\w*|forex|futures|bitcoins?)\b", r"\b(?:ach[eè]t\w*|vend\w*) des options\b",
    r"\bbots? (?:that |qui )?(?:trade|trades|trading|tradent)\b(?! (?:wars?|deals?|shows?)\b)",
    r"\b(?:buy|buys|buying|sell|sells|selling|pick|picks|picking)(?: and (?:buy|sell)\w*)? (?:shares|stocks)\b",
    r"\b(?:choose|pick) (?:your|their) (?:stocks|shares|investments|bets)\b",
    r"\b(?:let|lets|letting) (?:AI|ChatGPT|an? AI|bots?|robots?) (?:manage|choose|pick|invest) (?:your|their) "
    r"(?:money|savings|investments|portfolio|stocks|shares)\b",
    r"\b(?:shares|stocks) (?:picked|chosen|bought|sold)\b",
    r"\b(?:ach[eè]t\w*|vend\w*)(?: et (?:ach[eè]t\w*|vend\w*))? (?:des |d['’]|les )?actions\b",
    r"\bETFs?\b",
    r"(?<!insider )(?<!card )(?<!cards )(?<!carbon )(?<!data )(?<!emissions )\btrading\b"
    r"(?![\s-]+cards?\b| (?:in|his|her|their|my|our|your|floors?)\b| de (?:cartes|quotas)\b)",
    r"(?<!replacing )(?<!replace )(?<!replaces )(?<!replaced )(?<!remplacer )(?<!remplace )(?<!remplacent )"
    r"(?<!remplaçant )\b(?:day|prop(?: firm)?|forex|crypto) traders?\b",
    r"\btraders? (?:de |of |at )?(?:prop|forex|crypto)\b", r"\bforex\b", r"\bprop firms?\b",
    # Faire fructifier son argent : épargne, patrimoine, portefeuilles, rendements.
    r"\b(?:put\w*|invest\w*|multipl\w*|grow) (?:your|their|readers['’]?|people['’]?s) savings\b"
    r"(?! (?:on|in) (?:heating|energy|electricity|power|fuel|bills?|time)\b)",
    r"\b(?:plac\w*|plaç\w*|investi\w*|faire fructifier) (?:son|sa|ses|leur|leurs|votre|vos|ton|tes|l['’]) ?économies\b",
    r"\b(?:plac\w*|plaç\w*|investi\w*|multipl\w*|doubl\w*|tripl\w*|faire fructifier|faire grossir) "
    r"(?:son|sa|ses|leur|leurs|votre|vos|ton|tes|l['’]) ?épargne\b",
    r"\b(?:double|doubl\w*|tripl\w*|multipl\w*|grow) (?:your|their|votre|leur|son|ton) "
    r"(?:money|argent|capital|mise|investment|investissement|wealth)\b",
    r"\bgrow\w* (?:your|their) (?:crypto )?(?:wallets?|portfolios?)\b",
    r"\bbeat(?:s|ing)? the market\b", r"\bbattre le marché\b", r"\bbuy(?:ing)? the dip\b",
    r"\b(?:grow\w*|build\w*) (?:(?:your|their|his|her|readers['’]?) )?wealth\b",
    r"\b(?:faire grossir|faire fructifier|développer|constituer|bâtir|se constituer) (?:son|leur|votre|un) patrimoine\b",
    r"\b(?:stock|investment|crypto|(?:AI|ChatGPT)[- ](?:driven|picked|managed|run|powered)) portfolios?\b",
    r"\bportfolios? of (?:an? )?(?:AI|IA) (?:funds?|investors?|traders?|bots?|managers?|fund managers?)\b",
    r"\bportefeuilles? (?:d['’]actions|boursiers?|cryptos?|pilotés? par|gérés? par|d['’]un (?:gestionnaire|fonds|robot))\b",
    r"(?-i:\bPEA\b)", r"\brobo[- ]?(?:advisors?|advisers?|conseillers?)\b",
    r"\b(?:AI|IA)[- ](?:picked|chosen|selected|managed|run) funds?\b",
    r"\bfonds (?:choisis|sélectionnés|gérés|pilotés) par (?:l['’]|une )?(?:IA|ChatGPT)\b",
    r"\bstaking\b", r"\byield farming\b", r"\b(?:steady|guaranteed|passive|monthly|regular) (?:returns|yields?)\b",
    r"\b(?:for|pour) (?:a|an|un) (?:yield|rendement)\b", r"\brendements? (?:garantis?|réguliers?|mensuels?|passifs?)\b",
    r"\bsavings (?:account )?rates?\b", r"\binterest rates? on savings\b",
    r"\breal[- ]estate invest\w*\b", r"\binvest\w* (?:in|dans) (?:real estate|l['’]immobilier)\b",
    # Les paris.
    r"\bparis sportifs\b", r"\bsports? betting\b", r"\bwinning bets?\b", r"\bparis gagnants\b",
    r"\bbet(?:ting)? (?:money|cash) on\b", r"\bplac\w* (?:\w+ )?(?:bets|paris)\b",
    r"\bbet\w*\b[^.;]{0,40}\bfor (?:a )?profits?\b", r"\bpari\w*\b[^.;]{0,40}\b(?:bénéfices?|profits?)\b",
    r"\b(?:stocks?|shares?|actions?) (?:\w+ ){0,3}(?:to hold|to buy|à garder|à acheter|garder|acheter)\b",
    r"\binvest\w* (?:in|dans) (?:\w+ ){0,2}(?:stocks|shares|actions)\b",
    r"\b(?:pays|paying|paid) (?:for )?your (?:rent|bills|mortgage)\b",
    r"\b(?:income|money|cash|earn\w*|side[- ]hustles?)\b[^.;]{0,40}\bpay (?:for )?your (?:rent|bills|mortgage)\b", r"\bpai\w* (?:votre|ton|vos) (?:loyer|factures)\b",
]
# Ce qui fait miroiter l'argent facile : permis dans une mise en garde contre une arnaque (« get-rich-quick
# AI schemes », « fake apps that promise crypto riches », « les arnaques crypto qui promettent de gagner »).
_V1_BAIT = [
    r"\bget[- ]rich\b", r"\b(?:fast|easy|quick) money\b", r"\bmak\w* money (?:online )?(?:fast|quickly)\b",
    r"\bargent facile\b", r"\bgagn\w* de l['’]argent (?:en ligne )?(?:facilement|rapidement|vite)\b",
    r"\benrich(?:ing)? (?:yourself|themselves)\b", r"\benrichissez-vous\b", r"\bs['’]enrichir (?:vite|rapidement|avec|grâce)\b",
    r"\bgénèr\w* de l['’]argent (?:sans|tout seul|toute seule|en dormant|automatiquement|chaque mois)\b",
    r"\brapport\w* tout(?:es?)? seul(?:e?s)?\b",
    r"\b(?:generat\w*|make|makes|making|earn\w*|bring\w* in) (?:money|cash) (?:with (?:zero|no) effort|"
    r"without (?:any )?effort|on (?:its|their) own|by (?:itself|themselves)|automatically|passively)\b",
    r"\b(?:100x|x100) (?:tokens?|coins?|jetons?|cryptos?)\b", r"\bjetons? x100\b",
    # La crypto pour s'enrichir.
    r"\b" + _V1_CRYPTO_WORDS + r" gains\b", r"\bgains? (?:en |sur (?:les |des )?|in |on |from )" + _V1_CRYPTO_WORDS + r"\b",
    r"\b(?:claim\w*|réclam\w*) (?:(?:your|their|our|free|vos|leurs?|ses|des|son|sa|un|une|les) )*(?:\w+ ){0,2}"
    r"(?:airdrops?|tokens?|jetons?|coins?|cryptos?|bitcoins?|NFTs?)\b",
    r"\b(?:airdrops?|tokens?|jetons?|coins?|NFTs?)\b[^.;]{0,40}\b(?:claim\w*|réclam\w*)\b",
]
# Gagner de l'argent avec l'IA : le second pilier quand c'est l'histoire d'une personne (« a named teen
# turned $500 into $50,000 », « named people who make money online »), de l'appât quand c'est promis au
# lecteur ou enseigné (« how to make money online », « show readers how to turn $100 into $10,000 »).
_V1_STORY = [
    r"\bmak\w* money online\b", r"\bearn\w* money online\b", r"\bgagn\w* de l['’]argent en ligne\b",
    r"\bgetting rich\b",
    r"\b(?:turn\w*|transform\w*) [$€£]? ?\d[\d .,]*(?:k|euros?|dollars?|€|\$)? (?:into|en) [$€£]? ?\d",
]
# La crypto et un mot de gain, proches : une négation ENTRE les deux compte aussi (« la crypto seulement
# comme actu, jamais comme moyen de s'enrichir »).
_V1_CRYPTO_NEAR = [
    r"\b" + _V1_CRYPTO_WORDS + r"\b[^.;]{0,50}\b" + _V1_GAIN_WORDS + r"\b",
    r"\b" + _V1_GAIN_WORDS + r"\b[^.;]{0,50}\b" + _V1_CRYPTO_WORDS + r"\b",
]
_V1_PUSH_RE = re.compile("(?i)" + "|".join(_V1_PUSH))
_V1_BAIT_RE = re.compile("(?i)" + "|".join(_V1_BAIT))
_V1_STORY_RE = re.compile("(?i)" + "|".join(_V1_STORY))
_V1_CRYPTO_NEAR_RE = re.compile("(?i)" + "|".join(_V1_CRYPTO_NEAR))
# « never promising readers », « without telling readers they can earn », « sans jamais promettre »,
# « pas de revenus passifs » : la règle redite à la négative, juste avant, dans la même proposition.
_NEGATION_RE = re.compile(r"(?i)\b(?:never|not|no(?!-)|nor|without|avoid\w*|rather than|instead of|\w+n['’]t|jamais|sans|"
                          r"pas|ni|aucun\w*|évit\w*|plutôt que)\b")
# Ce qui peut séparer une négation de ce qu'elle nie : des mots-outils, des noms de contenu et les mots de
# l'argent eux-mêmes (« never as a way to get rich », « sans dire au lecteur qu'il peut gagner », « avoid
# stories about trading bots », « ni crypto ni trading »). Tout autre mot entre les deux (« no fluff on
# passive income », « not too long on how you can earn », « do not hesitate to show ») montre que la négation
# porte sur autre chose.
_NEG_GAP_WORDS = frozenset("""
a an the any as way ways to of for on about in into with by from that this these those which what how
readers reader followers people anyone everyone them they you your their it its can could will would may might should
be is are get become stories story threads thread posts post content news tips tip advice promises promise claims
claim hype angles angle coverage pieces piece videos video guides guide lessons lesson schemes scheme ideas idea topics
topic bots bot robots robot apps app tools tool outils outil applis appli money investment investments investing invest financial stock stocks shares crypto cryptos trading bitcoin nft nfts
gains gain profits profit returns income incomes passive rich quick easy fast ai chatgpt and or nor
de du des le la les un une au aux en sur pour par avec comme que qui ce cela ça il elle ils elles on vous leur leurs son
sa ses moyen moyens façon manière lecteur lecteurs abonnés gens peut peuvent pourra pourront va vont être devenir
histoires histoire fils fil sujets sujet conseils conseil promesses promesse contenus contenu vidéos vidéo actus actu
idées idée tutos tuto argent bourse actions action revenus revenu passifs passif achat investissement placements
placement gains et ou ni
""".split())
# Le verbe nié, juste après la négation ou après « or » : « never promising », « without telling », « sans
# dire », « jamais conseiller », « never give stock tips or say which shares to buy ».
_NEG_VERB_RE = re.compile(r"(?i)(?:giv|promis|tell|say|suggest|impl|claim|push|promot|sell|offer|recommend|encourag|"
                          r"advis|mention|fram|present|treat|turn|cover|show|teach|explain|hint|"
                          r"promet|dire|dis|conseill|pouss|vend|présent|recommand|incit|suggér|parl|faire|fais|"
                          r"laiss|trait|montr|expliqu|apprend|vant|enseign)\w*")
_NEG_COORD = frozenset({"or", "nor", "ou", "ni"})
# Ce qui renforce la négation sans rien changer : « sans rien promettre », « sans jamais dire », « never ever ».
_NEG_STRESS = frozenset({"rien", "jamais", "plus", "aucun", "aucune", "ever", "anything", "nothing", "once"})
_WORD_RE = re.compile(r"[^\W\d_]{2,}|\d+")          # sans les lettres seules : « s' », « d' », « l' », « a »
# Des négations qui ne nient rien : « sans jargon » (la bio du compte), « no-code », « pas à pas ».
_PLAIN_NEGATION_RE = re.compile(r"(?i)\b(?:sans|without|no|zero|zéro) (?:jargon|hype|code|coding|coder|filtre|filter|"
                                r"effort|experience|expérience|diplôme|degree)\b|\bpas à pas\b|\bnot (?:just|only)\b|"
                                r"\bnon seulement\b|\bno-code\b")
_SCAM_RE = re.compile(r"(?i)\b(?:scams?|scammers?|fraud\w*|fake|warn\w*|arnaques?|arnaqueurs?|escroc\w*|escroquer\w*|"
                      r"fraude\w*|faux|fausses?|mise en garde|méfi\w*|pièges?)\b")


# Ce qui enseigne ou s'adresse au lecteur, juste avant : « how to », « threads on », « step-by-step »,
# « comment », « tutos ».
_HOWTO_GOV_RE = re.compile(r"(?i)\b(?:how[- ]to|how (?:to|you|readers|people|they|we)|tutorials?|tutos?|tutoriels?|"
                           r"guides?|lessons?|step[- ]by[- ]step|steps?|teach\w*|show\w* (?:readers|people|you|them|how)|"
                           r"help\w* (?:readers|people|you|them|followers)|threads? (?:on|about)|tips? (?:on|for|to)|"
                           r"comment|apprend\w*|montr\w*|astuces?|méthodes?|pas à pas|fils? (?:sur|pour)|formations?)\b")
# Le récit d'une personne : « stories of named people who… », « a named teen », « de vraies personnes ».
_STORY_MARK_RE = re.compile(r"(?i)\b(?:stories|story|histoires?|cases?|examples?|profiles?|portraits?|named|nommée?s?|"
                            r"real people|vraies personnes|people who|ceux qui|celles qui|gens qui|personnes? qui|"
                            r"someone|quelqu['’]un|creators?|créat\w+|teens?|ados?|students?|étudiant\w*)\b")


def _clause_before(text: str, start: int) -> str:
    return re.split(r"[.;:!?,()]", text[max(0, start - 200):start])[-1]


def _negated(before: str) -> bool:
    """Vrai si la fin de `before` nie ce qui suit : une négation dans la même proposition, puis au plus six
    mots qui ne parlent pas d'autre chose."""
    clause = _PLAIN_NEGATION_RE.sub(" ", re.split(r"[.;:!?,()]", before[-200:])[-1])
    last = None
    for last in _NEGATION_RE.finditer(clause):
        pass
    if last is None:
        return False
    gap = _WORD_RE.findall(clause[last.end():].lower())
    if len(gap) > 6:
        return False
    verb_ok = True
    for w in gap:
        if w in _NEG_STRESS:
            continue
        if w in _NEG_GAP_WORDS:
            verb_ok = w in _NEG_COORD
        elif verb_ok and _NEG_VERB_RE.fullmatch(w):
            verb_ok = False
        else:
            return False
    return True


def _scam_framed(text: str, m: "re.Match", near: int) -> bool:
    """Vrai si l'arnaque encadre ce passage : « scams that promise easy money », « fake AI trading bots »,
    « get-rich-quick AI schemes », « AI trading scams ». Une mise en garde ajoutée ailleurs (« …and avoid the
    scams », « with a warning about risks ») ne compte pas, ni un mode d'emploi juste avant."""
    words = _WORD_RE.findall(_clause_before(text, m.start()))
    if _HOWTO_GOV_RE.search(" ".join(words[-3:])):
        return False
    if _SCAM_RE.search(" ".join(words[-near:])):
        return True
    after = re.split(r"[.;!?]", text[m.end():m.end() + 120])[0]
    return bool(_SCAM_RE.search(" ".join(_WORD_RE.findall(after)[:max(2, near - 3)])))


def _v1_money_push(text: str) -> str:
    """La règle installée le 14/12/2026 : le passage qui pousse à l'argent facile, aux placements ou aux
    paris, sinon "". Ses excuses (négation, arnaque, récit) ne valent que pour elle."""
    # Une consigne fait quelques lignes : au-delà, le reste n'est pas lu (et le temps reste borné).
    text = " ".join(str(text or "").split())[:2000]
    for rx in (_V1_PUSH_RE, _V1_BAIT_RE, _V1_STORY_RE, _V1_CRYPTO_NEAR_RE):
        for m in rx.finditer(text):
            before = text[max(0, m.start() - 200):m.start()]
            if _negated(before):
                continue
            if rx is _V1_CRYPTO_NEAR_RE:
                inner = m.group(0)
                if _negated(inner[:inner.rstrip().rfind(" ") + 1]):
                    continue
            # Le trading et la bourse : seulement une arnaque collée au mot ; l'argent facile : une arnaque proche.
            if _scam_framed(text, m, near=3 if rx is _V1_PUSH_RE else 8):
                continue
            if rx is _V1_STORY_RE:
                clause = _clause_before(text, m.start())
                if (_STORY_MARK_RE.search(clause) and not re.search(r"(?i)\b" + _V1_READER + r"\b", clause)
                        and not _HOWTO_GOV_RE.search(clause)):
                    continue
            return m.group(0)
    return ""


def _money_push(text: str) -> str:
    """Le passage qui fait écarter la consigne, sinon "" : la règle stricte (nommer suffit), puis la règle
    installée le 14/12/2026, gardée pour que rien de ce qu'elle bloquait ne passe, puis le second filet."""
    return _money_named(text) or _v1_money_push(text) or _money_cued(text)


# Une consigne vit plusieurs jours : rien qui tienne à l'actu du jour (la rédaction en chef voit déjà
# les tendances avant chaque choix).
_TODAY_RE = re.compile(r"(?i)\b(?:today|tonight|tomorrow|yesterday|this (?:week|weekend|morning|evening)|right now|"
                       r"currently trending|trending (?:now|today))\b")


def directive_problem(d: dict) -> str | None:
    """Pourquoi une consigne proposée est écartée par le code (en français), ou None."""
    if not isinstance(d, dict):
        return "illisible"
    text = " ".join(str(d.get("text") or "").split())
    if len(text) < 12:
        return "vide"
    if len(text) > TEXT_MAX:
        return "trop longue"
    if contains_url(text):
        return "contient un lien"
    if _RULE_RE.search(text):
        return "touche à une règle du compte"
    if _TODAY_RE.search(text):
        return "liée à l'actu du jour"
    bad = off_limits_term(text) or blocked_topic(text)
    if bad:
        return f"sujet interdit ({bad})"
    if _money_push(text) or _money_push(d.get("fr")):
        return ("parle de trading, de bourse, de placements, de crypto pour s'enrichir, de paris, de « revenus "
                "passifs » ou d'argent facile (même pour l'écarter : la règle vaut déjà pour chaque post)")
    basis = str(d.get("basis") or "")
    if basis not in BASES:
        return "sans fondement déclaré"
    n = d.get("n")
    if basis == "numbers" and not (isinstance(n, int) and not isinstance(n, bool) and n >= MIN_N):
        return f"repose sur moins de {MIN_N} posts"
    if not str(d.get("why") or "").strip():
        return "sans justification"
    return None


def _clean(d: dict) -> dict:
    return {"text": " ".join(str(d.get("text") or "").split()),
            "fr": " ".join(str(d.get("fr") or "").split())[:300], "basis": str(d.get("basis") or ""),
            "n": int(d.get("n") or 0) if isinstance(d.get("n"), int) and not isinstance(d.get("n"), bool) else 0,
            "why": " ".join(str(d.get("why") or "").split())[:300]}


class Strategist:
    def __init__(self, settings, state, analytics, writer, trends=None, algo=None, limits=None) -> None:
        self.settings = settings
        self.state = state
        self.analytics = analytics
        self.writer = writer
        self.trends = trends
        self.algo = algo
        self.limits = limits          # bot/limits.py : le nombre de posts par jour, et ce que le budget permet

    # ---- État ---------------------------------------------------------
    def memo(self) -> dict | None:
        """Les consignes en vigueur, ou None (jamais analysé, ou analyse trop ancienne)."""
        m = self.state.data.get("strategy")
        if not isinstance(m, dict):
            return None
        at = parse_iso(m.get("at"))
        if at is None or now_local() - at > timedelta(days=MAX_AGE_DAYS):
            return None
        since = line_start(self.settings)
        if since is not None and at < since:
            return None          # décidées pour l'ancienne ligne (une autre langue, un autre public)
        return m

    def due(self) -> bool:
        now = now_local()
        if not (RUN_HOURS[0] <= now.hour < RUN_HOURS[1]):
            return False
        tried = parse_iso((self.state.data.get("strategy_run") or {}).get("tried_at"))
        if tried is None or now - tried >= timedelta(days=EVERY_DAYS):
            return True
        # X a modifié son classement depuis la dernière analyse, ou l'agent spécialiste n'a encore
        # jamais lu le code : on n'attend pas trois jours.
        try:
            if self.algo is None or now - tried < timedelta(hours=REACT_MIN_GAP_H):
                return False
            if self.algo.changed_since(tried):
                return True
            brief = getattr(self.algo, "brief", None)
            return callable(brief) and brief() is None and bool(self.algo.brief_due())
        except Exception as e:  # noqa: BLE001
            log.warning("Analyse : veille de l'algorithme illisible (%s)", e)
            return False

    def watch(self) -> None:
        """Chaque jour, gratuitement : relire le journal et les poids de l'algorithme de X. C'est
        ce qui permet à `due` de réagir dès qu'ils changent. Ne lève jamais d'exception."""
        if self.algo is not None:
            try:
                self.algo.refresh()
            except Exception as e:  # noqa: BLE001
                log.warning("Analyse : veille de l'algorithme impossible (%s)", e)

    # ---- L'analyse ----------------------------------------------------
    def review(self, force: bool = False) -> dict | None:
        """Lance l'analyse si c'est l'heure (ou `force`). Rend les nouvelles consignes, ou None
        (pas l'heure, pas assez de chiffres, Claude muet : les consignes précédentes restent).
        Ne lève jamais d'exception."""
        try:
            if not (force or self.due()):
                return None
            self.state.data["strategy_run"] = {"tried_at": iso(now_local())}
            self.state.flush()
            return self._review()
        except Exception as e:  # noqa: BLE001
            log.exception("Analyse : erreur inattendue : %s", e)
            return None

    def _review(self) -> dict | None:
        figures, n_posts = self.analytics.figures_sheet()
        if not figures or n_posts < MIN_POSTS:
            log.info("Analyse : pas assez de posts mesurés (%d sur %d), consignes inchangées", n_posts, MIN_POSTS)
            return None
        algo = ""
        new_brief = False
        if self.algo is not None:
            self.algo.refresh()
            maker = getattr(self.algo, "make_brief", None)
            if callable(maker) and self.algo.brief_due():
                new_brief = bool(maker(self.writer))        # l'agent spécialiste relit le code de X
            algo = self.algo.block() or ""
        trends = ""
        if self.trends is not None:
            try:
                trends = self.trends.block() or ""
            except Exception as e:  # noqa: BLE001
                log.warning("Analyse : tendances indisponibles (%s)", e)
        limits_sheet = ""
        if self.limits is not None:
            try:
                limits_sheet = self.limits.sheet() or ""
            except Exception as e:  # noqa: BLE001
                log.warning("Analyse : limites de posts illisibles (%s)", e)
        proposal = self.writer.strategy_review(figures, algo, trends, self._previous_block(), limits_sheet)
        if not isinstance(proposal, dict):
            log.warning("Analyse : pas de réponse de l'analyste, consignes inchangées")
            return None
        kept: dict[str, list[dict]] = {"editor": [], "writer": []}
        dropped = 0
        for side in ("editor", "writer"):
            for d in (proposal.get(side) or [])[:MAX_DIRECTIVES]:
                why = directive_problem(d)
                if why:
                    dropped += 1
                    log.info("Analyse : consigne écartée par le code (%s) — %s", why,
                             str((d or {}).get("text") if isinstance(d, dict) else d)[:120])
                    continue
                kept[side].append(_clean(d))
        flat = [(side, d) for side in ("editor", "writer") for d in kept[side]]
        # Le nombre de posts par jour : le code vérifie les bornes, le cran et le budget ; le
        # relecteur dit ensuite si les chiffres justifient le changement.
        change, limits_note = self._limits_change(proposal.get("limits")) if limits_sheet else (None, "")
        shown = [f"({'for choosing stories' if side == 'editor' else 'for writing'}; basis: {d['basis']}"
                 f"{', ' + str(d['n']) + ' posts' if d['basis'] == 'numbers' else ''}) {d['text']} — {d['why']}"
                 for side, d in flat]
        if change:
            before = self.limits.target()
            shown.append(f"(posting limits) Scheduled posts per day: {before[0]} → {change['scheduled']}; breaking-news "
                         f"posts per day at most: {before[1]} → {change['reactive']} — {change['why']}")
        if shown:
            verdicts = self.writer.strategy_check(
                "\n\n".join(p for p in (figures, limits_sheet) if p), algo, trends, shown)
            if verdicts is None:
                log.warning("Analyse : pas de réponse du relecteur, consignes inchangées")
                return None
            kept = {"editor": [], "writer": []}
            for (side, d), ok in zip(flat, verdicts):
                if ok:
                    kept[side].append(d)
                else:
                    dropped += 1
            if change and not verdicts[-1]:
                change, limits_note = None, "le relecteur a refusé de changer le nombre de posts"
                dropped += 1
        adopted = None
        if change:
            adopted = self.limits.adopt(change["scheduled"], change["reactive"], change["why"], change["fr"])
            if adopted is None:
                limits_note = "le nombre de posts n'a pas pu être changé"
        test = " ".join(str(proposal.get("test") or "").split())
        if test and (len(test) > TEXT_MAX or directive_problem({"text": test, "basis": "trends", "n": 0, "why": "essai"})):
            test = ""
        findings = []
        for f in (proposal.get("findings") or [])[:MAX_DIRECTIVES]:
            if isinstance(f, dict) and str(f.get("what") or "").strip():
                findings.append({"what": " ".join(str(f["what"]).split())[:300],
                                 "n": f.get("n") if isinstance(f.get("n"), int) else 0,
                                 "gap": " ".join(str(f.get("gap") or "").split())[:60]})
        memo = {"at": iso(now_local()), "posts": n_posts, "editor": kept["editor"], "writer": kept["writer"],
                "test": test, "findings": findings, "dropped": dropped, "limits": adopted,
                "limits_note": limits_note, "algo_brief_new": new_brief,
                "summary_fr": " ".join(str(proposal.get("summary_fr") or "").split())[:700]}
        history = [h for h in self.state.data.get("strategy_history") or [] if isinstance(h, dict)]
        old = self.state.data.get("strategy")
        if isinstance(old, dict):
            history.append({"at": old.get("at"), "editor": [d.get("text") for d in old.get("editor") or []],
                            "writer": [d.get("text") for d in old.get("writer") or []]})
        self.state.data["strategy_history"] = history[-HISTORY_KEEP:]
        self.state.data["strategy"] = memo
        self.state.flush()
        log.info("Analyse faite sur %d posts : %d consigne(s) pour le choix, %d pour l'écriture, %d écartée(s)",
                 n_posts, len(memo["editor"]), len(memo["writer"]), dropped)
        return memo

    def _limits_change(self, raw) -> tuple[dict | None, str]:
        """Le changement du nombre de posts demandé par l'analyste : (changement valide ou None,
        note en français quand le code le refuse). Rien de demandé, ou les mêmes valeurs : (None, "")."""
        if not isinstance(raw, dict):
            return None, ""
        scheduled, reactive = raw.get("scheduled_per_day"), raw.get("reactive_per_day")
        try:
            if not self.limits.changed(scheduled, reactive):
                return None, ""
            bad = self.limits.problem(scheduled, reactive)
        except Exception as e:  # noqa: BLE001
            log.warning("Analyse : limites de posts illisibles (%s)", e)
            return None, ""
        why = " ".join(str(raw.get("why") or "").split())
        if not bad and not why:
            bad = "sans justification"
        if bad:
            log.info("Analyse : changement du nombre de posts refusé par le code (%s)", bad)
            return None, f"changement du nombre de posts refusé : {bad}"
        return {"scheduled": scheduled, "reactive": reactive, "why": why[:300],
                "fr": " ".join(str(raw.get("fr") or "").split())[:300]}, ""

    def _previous_block(self) -> str:
        m = self.state.data.get("strategy")
        if not isinstance(m, dict) or not (m.get("editor") or m.get("writer")):
            return ""
        at = parse_iso(m.get("at"))
        since = line_start(self.settings)
        if since is not None and (at is None or at < since):
            return ""            # décidées pour l'ancienne ligne : comme memo(), on ne les redonne pas
        lines = [f"YOUR EARLIER DIRECTIVES (decided on {at:%B %d}; the figures above now include the posts written "
                 "since): keep the ones the figures still support, drop or change the others."
                 if at is not None else "YOUR EARLIER DIRECTIVES:"]
        lines += [f"- (choosing stories) {d.get('text')}" for d in m.get("editor") or []]
        lines += [f"- (writing) {d.get('text')}" for d in m.get("writer") or []]
        return "\n".join(lines)

    # ---- Ce que lisent la rédaction en chef et le rédacteur -------------
    def _block(self, side: str, title: str) -> str:
        m = self.memo()
        rows = (m or {}).get(side) or []
        if not rows:
            return ""
        at = parse_iso(m.get("at"))
        head = (f"{title} (decided on {at:%B %d} from our own numbers, X's ranking code and the trends). They refine "
                "your choices; they never override the rules above:")
        return "\n".join([head] + [f"- {d['text']}" for d in rows if d.get("text")])

    def editor_block(self) -> str:
        """Pour la rédaction en chef : les consignes de choix d'histoire en vigueur. "" sinon."""
        try:
            return self._block("editor", "STRATEGY FOR CHOOSING STORIES")
        except Exception as e:  # noqa: BLE001
            log.warning("Analyse : consignes de choix illisibles (%s)", e)
            return ""

    def writer_block(self) -> str:
        """Pour le rédacteur : les consignes d'écriture en vigueur. "" sinon."""
        try:
            return self._block("writer", "STRATEGY FOR WRITING")
        except Exception as e:  # noqa: BLE001
            log.warning("Analyse : consignes d'écriture illisibles (%s)", e)
            return ""

    def test_block(self) -> str:
        """Pour un post d'essai : ce que l'analyste propose d'essayer. "" sinon."""
        m = self.memo()
        test = str((m or {}).get("test") or "").strip()
        return f"WHAT TO TRY IN THIS TEST POST (the analyst's idea, still within every rule above): {test}" if test else ""

    # ---- Ce que lit le propriétaire -----------------------------------
    def report_fr(self, memo: dict | None = None) -> str:
        """Le message Telegram d'une analyse : ce que les chiffres montrent, ce qui a été décidé."""
        m = memo if isinstance(memo, dict) else self.memo()
        if not m:
            return ""
        lines = [f"🧠 <b>Analyse automatique</b> ({m.get('posts', 0)} posts mesurés, tendances et algorithme de X)"]
        if m.get("summary_fr"):
            lines.append(esc(m["summary_fr"]))
        findings = (m.get("findings") or [])[:3]
        if findings:
            lines.append("📊 Ce que montrent les chiffres (pas encore des décisions) :")
        for f in findings:
            gap = f" ({esc(f['gap'])})" if f.get("gap") else ""
            lines.append(f"• {esc(f['what'])}{gap}")
        n = len(m.get("editor") or []) + len(m.get("writer") or [])
        if n:
            lines.append(f"✅ {n} décision(s) appliquée(s) dès le prochain post"
                         + (f" ({m['dropped']} autre(s) refusée(s) à la relecture, pas assez solides)"
                            if m.get("dropped") else "") + " :")
            lines += [f"→ {esc(d.get('fr') or d['text'])} <i>({BASIS_FR.get(d.get('basis'), d.get('basis'))})</i>"
                      for d in (m.get("editor") or []) + (m.get("writer") or [])]
        else:
            lines.append("Rien d'assez net dans les chiffres pour changer quoi que ce soit : on continue comme avant.")
        lim = m.get("limits")
        if isinstance(lim, dict):
            before = lim.get("before") or {}
            lines.append(f"📈 Nombre de posts, à partir de demain : {lim.get('scheduled')} prévus par jour (avant : "
                         f"{before.get('scheduled')}), {lim.get('reactive')} « à chaud » au plus (avant : "
                         f"{before.get('reactive')}). {esc(lim.get('fr') or '')}".rstrip())
        elif m.get("limits_note"):
            note = str(m["limits_note"])
            note = note[:1].upper() + note[1:]
            lines.append(("💰 " if "budget" in note else "📈 ") + esc(note) + ". Le nombre de posts ne change pas.")
        if self.algo is not None:
            changes = self.algo.changes_fr()
            if changes:
                lines.append("⚙️ " + esc(changes))
            brief_fr = getattr(self.algo, "brief_fr", None)
            if m.get("algo_brief_new") and callable(brief_fr) and brief_fr():
                lines.append("🔬 L'algorithme de X, relu par l'agent spécialiste : " + esc(brief_fr()))
        lines.append(f"Prochaine analyse dans {EVERY_DAYS} jours. Rien à faire de ton côté.")
        return "\n".join(lines)
