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
_CRYPTO_WORDS = (r"(?:crypto(?!graph)\w*(?! (?:explainers?|education|educational|scams?|fraud\w*|hacks?|thefts?|laws?|bans?))|bitcoins?|ethereum|ether|memecoins?|meme ?coins?|NFTs?|airdrops?|altcoins?|"
                 r"dogecoins?|solana|shitcoins?|(?:AI|IA) (?:coins?|tokens?)|jetons? (?:IA|d['’]IA))")
# Pas « gains » ni « claim » tout seuls : « a crypto mine gains approval », « crypto scams that claim
# thousands of victims » sont des actus.
_GAIN_WORDS = (r"(?:profits?|earn\w*(?! (?:criticism|praise|respect|trust|backlash|scrutiny|attention|approval|recognition|"
               r"awards?|a (?:spot|place|reputation)|(?:its|their|his|her) place))|rich|riches|enrich\w*|fortunes?|millionaires?|millionnaires?|gagn\w*)")
_READER = (r"(?:readers?|lecteurs?|you|vous|followers|abonnés|anyone|everyone|n['’]importe qui|tout le monde)")
# Ce qui pousse à placer, spéculer ou trader.
_MONEY_PUSH = [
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
    r"\b" + _READER + r"\b[^.;]{0,20}\b(?:can|could|will|might|pouvez|peut|peuvent|pourr\w+) (?:\w+ ){0,3}"
    r"(?:earn (?:(?:\w+ ){0,2}(?:money|cash|income|revenue|dollars|euros|a living|a salary)\b|[$€£]? ?\d(?!\s?[dD]\b))|make money|"
    r"make [$€£]?\d(?!\s?[dD]\b)|make a living|live off|gagner (?:de l['’]argent|\d|plus d['’]argent|des euros|des dollars|un salaire|"
    r"sa vie|leur vie)|vivre (?:de|grâce)|(?:quit|leave) (?:(?:your|their|his|her|my) )?(?:day )?jobs?\b|"
    r"(?:quitter|lâcher) (?:son|leur|votre|ton) (?:travail|boulot|emploi|job)\b)",
    r"\b" + _READER + r"\b[^.;]{0,30}\b(?:become|becomes|becoming|be|devenir|deviennent|devenez|seront|serez|serait) (?:\w+ )?"
    r"(?:millionaires?|millionnaires?|rich|riches?|rentiers?|financially independent|indépendants? financièrement)\b",
    r"\b(?:how to |comment |help\w* (?:\w+ )?(?:to )?|threads? (?:on|about) |fils (?:sur|pour) |pour )"
    r"(?:become|becoming|get(?:ting)?|devenir) (?:\w+ )?(?:a )?(?:millionaires?|millionnaires?|rich|riches?|rentiers?)\b",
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
    r"(?![\s-]+cards?\b| (?:in|his|her|their|my|our|your|floors?|partners?|posts?)\b| de (?:cartes|quotas)\b)",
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
    r"\bhigh[- ]yield (?:savings|accounts?|bonds?|investments?|dividends?|stocks?|ETFs?|funds?|returns?|cash)\b",
    r"\bsavings accounts?\b", r"\bcompound interest\b", r"\bintérêts composés\b",
    r"\bearn\w* interest\b", r"\binterest on (?:idle |your |their |spare )?(?:cash|savings|money)\b",
    r"\b(?:toucher|touchez|percevoir) des intérêts\b", r"\blivret A\b", r"\blivrets? (?:d['’]épargne|rémunérés?|les mieux)\b",
    r"\btaux (?:du |des )?livrets?\b", r"\bcomptes? (?:d['’]épargne|rémunérés?|à terme)\b", r"\bargent qui dort\b",
    r"\bfaire (?:travailler|rapporter) (?:son|leur|votre|ton|l['’]) ?argent\b",
    r"\breal[- ]estate invest\w*\b", r"\binvest\w* (?:in|dans) (?:real estate|l['’]immobilier)\b",
    # Les paris.
    r"\bparis sportifs\b", r"\bsports? betting\b", r"\bwinning bets?\b", r"\bparis gagnants\b",
    r"\bbet(?:ting)? (?:money|cash) on\b", r"\bplac\w* (?:\w+ )?(?:bets|paris)\b",
    r"\bbet\w*\b[^.;]{0,40}\bfor (?:a )?profits?\b", r"\bpari\w*\b[^.;]{0,40}\b(?:bénéfices?|profits?)\b",
    r"\b(?:stocks?|shares?|actions?) (?:\w+ ){0,3}(?:to hold|to buy|à garder|à acheter|garder|acheter)\b",
    r"\binvest\w* (?:in|dans) (?:\w+ ){0,2}(?:stocks|shares|actions)\b",
    r"\b(?:pays|paying|paid) (?:for )?your (?:rent|bills|mortgage)\b",
    r"\bprofit\w* from (?:[\w-]+ ){0,2}(?:stocks|trades|crypto\w*|bitcoins?)\b",
    r"\bcop(?:y|ies|ying) (?:the |their )?trades\b", r"\bcopi\w* les trades\b",
    r"\bretire (?:at|by|before) [2-5]\d\b",
    r"\b(?:prendre|prenez|partir|partez) (?:sa |votre |leur |ta )?(?:à la )?retraite (?:anticipée )?à [2-5]\d ans\b",
    r"\bmeilleur\w* (?:cryptos?|cryptomonnaies|memecoins?|altcoins?|coins?)\b",
    r"\b(?:income|money|cash|earn\w*|side[- ]hustles?)\b[^.;]{0,40}\bpay (?:for )?your (?:rent|bills|mortgage)\b", r"\bpai\w* (?:votre|ton|vos) (?:loyer|factures)\b",
    # Des gains chiffrés par mois, par semaine ou par jour ; six chiffres ; l'indépendance financière.
    r"\b(?:make|makes|making|made|earn|earns|earning|bring\w* in|se faire|gagn\w*|rapport\w*|touch\w*) "
    r"(?:(?:up to|over|more than|plus de|jusqu['’]à) )?(?:thousands|des milliers d['’]euros|[$€£]? ?\d[\d,. ]*(?: ?(?:k|K|€|\$|dollars?|euros?))?) "
    r"(?:a|per|par|each|every|chaque) (?:month|week|day|mois|semaine|jour)\b",
    r"\bsix[- ]figures?\b", r"\b(?:salaire|revenu)s? à six chiffres\b",
    r"\bfinancial(?:ly)? independen\w*\b", r"\bindépendance financière\b", r"\bindépendants? financièrement\b",
    # Acheter de la crypto, quelles actions ou quels jetons acheter.
    r"\b(?:buy|buys|buying|acheter|achetez|achète\w*) (?:(?:du|des|de la|de l['’]|some|your|their|more) )?"
    r"(?:bitcoins?|ethereum|ether|cryptos?|cryptomonnaies|altcoins?|memecoins?)\b",
    r"\b(?:altcoins?|memecoins?|cryptos?|cryptomonnaies|tokens?|jetons?|coins?) (?:\w+ ){0,2}(?:to buy|à acheter)\b",
    r"\b(?:altcoins?|memecoins?|cryptos?|coins?)\b[^.;]{0,30}\b(?:10x|100x|1000x|x10|x100)\b",
    r"\b(?:cryptos?|cryptomonnaies) (?:qui|that) (?:rapportent|pay)\b", r"\bcrypto[- ]?yields?\b",
    r"\bAI stocks?\b(?!\s+(?:photos?|images?|footage|videos?|music|art|illustrations?|pictures?))", r"\bactions (?:de l['’]|d['’]entreprises d['’]|liées à l['’])IA\b",
    r"\b(?:load\w* up on|get\w* in on) (?:\w+ ){0,2}(?:stocks?|shares?|cryptos?|bitcoins?)\b",
    r"\bwhen to buy and sell\b", r"\bquand acheter et (?:quand )?vendre\b",
    r"\b(?:does|do|doing|handles?|manages?) (?:your|their) investing\b",
    # Ce qui manquait aussi à la version du 14/12 (5e relecture) : options, fonds indiciels, achat-revente
    # pour le profit, paris sportifs, « conseils en bourse », la crypto des lecteurs gérée par l'IA.
    r"\boptions (?:strateg\w*|trading)\b", r"\bstratégies? d['’]options\b", r"\bindex funds?\b", r"\bfonds indiciels?\b",
    r"\b(?:quick|fast|easy) profits?\b", r"\bprofits? (?:rapides?|faciles?)\b",
    r"\b(?:flip|flips|flipping|flipped) (?:\w+ )?(?:houses|homes|properties|real estate)\b",
    r"\bflip\w* (?:\w+ ){0,2}for (?:a )?profits?\b", r"\binvestment propert(?:y|ies)\b",
    r"\bbiens? (?:immobiliers? )?à revendre\b", r"\binvestissement locatif\b",
    r"\bbuy(?:s|ing)? (?:Nvidia|Tesla|Palantir|AMD|Apple|Microsoft)(?: (?:shares|stocks?)\b|(?=\s*(?:[.;,!?]|$)))",
    r"\b(?:achetant|acheter|achetez|achète\w*) (?:du |des actions (?:de |d['’])?)(?:Nvidia|Tesla|Palantir|AMD|Apple|Microsoft)\b",
    r"\barbitrage (?:bots?|trading|opportunit\w*)\b", r"\bbots? d['’]arbitrage\b",
    r"\bwin money\b", r"\btipsters?\b", r"\bpronostiqueurs?\b",
    r"\b(?:readers?|followers|you|everyone|anyone)\b (?:\w+ ){0,2}(?:earn|make|win) money\b",
    r"\b(?:lecteurs?|abonnés|vous|tout le monde|chacun)\b (?:\w+ ){0,2}(?:gagnent|gagnez|gagneront|gagnerez|gagnera) "
    r"(?:de l['’]argent|des euros|des dollars|plus d['’]argent|\d[\d  .,]*\s?(?:€|euros?|dollars?|\$|k€))",
    r"\b(?:crypto|bitcoin) stacks?\b", r"\bstack crypto\b",
    r"\b(?:readers?|you|followers|lecteurs?|vous|abonnés)\b (?:\w+ ){0,3}(?:profit\w*|profiter) (?:from|of|off|de|du|des) "
    r"(?:the |la |l['’])?(?:AI |IA )?(?:hype|boom|rally|bubble|bulle)\b",
    r"\bmoney machine\b", r"\bmachine à (?:cash|fric|billets)\b", r"\bcash[- ]?flow\w*\b",
    r"\b(?:manage|manages|managing|gèrent|gère|gérer|gérant) (?:[\w'’]+ ){0,2}(?:crypto\w*|bitcoins?|investments?|placements?|"
    r"épargne)\b",
    r"\b(?:placements?|placer|plaçant) (?:\w+ ){0,2}en bourse\b", 
    r"\b(?:readers?|you|followers|people|their money|your money|savings) (?:\w+ ){0,2}in (?:stocks|shares)\b",
    r"\b(?:lecteurs?|abonnés|vous|votre argent|son argent|leur argent|épargne|économies) (?:\w+ ){0,2}en bourse\b",
    r"\b(?:make|makes|making|made|earn|earns|earning|bring\w* in|pull\w* in|rak\w* in|for) (?:\w+ )?(?:money|cash|income) "
    r"(?:every|each|per|a) (?:month|week|day)\b",
    r"\b(?:gagn\w*|touch\w*|rapport\w*|se faire|fai\w* rentrer|génér\w*) (?:\w+ )?(?:de l['’]argent|du cash|des revenus) "
    r"(?:chaque|par|tous les) (?:mois|semaine|jour)\b",
    r"\brapport(?:e|ent|ant|era|eront|erait|eraient) (?:(?:jusqu['’]à |plus de )?\d[\d  .,]*\s?(?:€|euros?|dollars?|\$|k€?) )?"
    r"(?:chaque|par|tous les) (?:mois|semaine|jour)\b",
    r"\bdropshipping\b",
    r"\bstock[- ]?picking\b", r"\bconseils? (?:en|de) bourse\b", r"\bconseils? boursiers?\b", r"\bastuces? (?:de |en )?bourse\b",
    r"\bhidden[- ]gems? (?:AI )?(?:tokens?|coins?|stocks?|cryptos?)\b", r"\bpépites? crypto\w*\b",
]
# Ce qui fait miroiter l'argent facile (« get-rich-quick », « argent facile », « s'enrichir vite »).
_MONEY_BAIT = [
    r"\bget[- ]rich\b", r"\b(?:fast|easy|quick) money\b", r"\bmak\w* money (?:online )?(?:fast|quickly)\b",
    r"\bargent facile\b", r"\bgagn\w* de l['’]argent (?:en ligne )?(?:facilement|rapidement|vite)\b",
    r"\benrich(?:ing)? (?:yourself|themselves)\b", r"\benrichissez-vous\b", r"\bs['’]enrichir (?:vite|rapidement|avec|grâce)\b",
    r"\bgénèr\w* de l['’]argent (?:sans|tout seul|toute seule|en dormant|automatiquement|chaque mois)\b",
    r"\brapport\w* tout(?:es?)? seul(?:e?s)?\b",
    r"\b(?:generat\w*|make|makes|making|earn\w*|bring\w* in) (?:money|cash) (?:with (?:zero|no) effort|"
    r"without (?:any )?effort|on (?:its|their) own|by (?:itself|themselves)|automatically|passively)\b",
    r"\b(?:100x|x100) (?:(?:AI|IA|meme|crypto|new|next) )?(?:tokens?|coins?|jetons?|cryptos?)\b", r"\bjetons? x100\b",
    r"\b(?:money|cash|income|earn\w*|paid|pays?|paying|dollars?|euros?)\b[^.;]{0,40}\b(?:for|while) doing nothing\b",
    r"\b(?:argent|gagn\w*|revenus?|rapport\w*|payée?s?|euros?|dollars?|salaires?|touch\w*)\b[^.;]{0,40}\bsans rien faire\b",
    # La crypto pour s'enrichir.
    r"\b" + _CRYPTO_WORDS + r" gains\b", r"\bgains? (?:en |sur (?:les |des )?|in |on |from )" + _CRYPTO_WORDS + r"\b",
    r"\b(?:claim\w*|réclam\w*) (?:(?:your|their|our|free|vos|leurs?|ses|des|son|sa|un|une|les) )*(?:\w+ ){0,2}"
    r"(?:airdrops?|tokens?|jetons?|coins?|cryptos?|bitcoins?|NFTs?)\b",
    r"\b(?:airdrops?|tokens?|jetons?|coins?|NFTs?)\b[^.;]{0,40}\b(?:claim\w*|réclam\w*)\b",
]
# Les formules de l'appât (« how to make money online », « show readers how to turn $100 into $10,000 ») :
# une consigne qui veut l'histoire d'une vraie personne dit « second-pillar stories » ou « des gens qui
# gagnent de l'argent avec l'IA », sans ces formules.
_MONEY_STORY = [
    r"\bmak\w* money online\b", r"\bearn\w* money online\b", r"\bgagn\w* de l['’]argent en ligne\b",
    r"\bgetting rich\b",
    r"\b(?:turn\w*|transform\w*) [$€£]? ?\d[\d .,]*(?:k|euros?|dollars?|€|\$)? (?:into|en) [$€£]? ?\d",
]
# La crypto et un mot de gain, proches (« crypto riches », « s'enrichir avec le bitcoin »).
_CRYPTO_NEAR = [
    r"\b" + _CRYPTO_WORDS + r"\b[^.;]{0,50}\b" + _GAIN_WORDS + r"\b",
    r"\b" + _GAIN_WORDS + r"\b[^.;]{0,50}\b" + _CRYPTO_WORDS + r"\b",
]
_MONEY_LIMIT_RE = re.compile("(?i)" + "|".join(_MONEY_PUSH + _MONEY_BAIT + _MONEY_STORY + _CRYPTO_NEAR))
def _money_push(text: str) -> str:
    """Le passage qui nomme le trading, la bourse, les placements, l'épargne qui rapporte, la crypto pour
    s'enrichir, les paris ou l'argent facile, sinon "" : nommé, même pour l'écarter, il écarte la consigne."""
    # Une consigne fait quelques lignes : au-delà, le reste n'est pas lu (et le temps reste borné).
    m = _MONEY_LIMIT_RE.search(" ".join(str(text or "").split())[:2000])
    return m.group(0) if m else ""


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
