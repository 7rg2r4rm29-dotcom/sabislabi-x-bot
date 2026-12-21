"""Collecte de l'actu IA/tech pour nourrir Claude : flux RSS/Atom, Hacker News
(API Algolia, JSON) et posts des comptes officiels lus via l'API X OFFICIELLE.

Jamais de lecture de x.com par HTTP ou navigateur : les posts X passent
uniquement par `XClient.user_posts` (0,005 $ le post lu, lecture « optionnelle »
bloquée dès que le budget du jour est consommé). Un flux configuré sur x.com /
twitter.com est refusé.

`NewsHub.collect()` renvoie une liste de `NewsItem` :
  - filtrée : trop vieux, hors ligne éditoriale (crypto, politique, drames,
    foi…), sujets bloqués, bruit (giveaways…), mots-clés de la liste noire ;
  - dédoublonnée : même URL, ou titres qui se recouvrent à ≥ 80 % (on garde le
    meilleur score) ;
  - triée par score décroissant :
        score = fraîcheur (demi-vie 10 h) × poids de la source × (1 + log1p(engagement) / 3)

Économies :
  - résultat complet gardé 20 min en mémoire (mêmes arguments) ;
  - chaque flux gardé 20 min en mémoire ; s'il tombe, on réutilise sa dernière
    version valide (≤ 6 h) ;
  - ces 20 min tombent juste sous l'intervalle des vérifications « à chaud » quand il
    est plus court (REACTIVE_CHECK_EVERY_MINUTES=15 -> 13 min), jamais sous 5 min :
    sinon une vérification sur deux relirait le cache au lieu des flux ;
  - posts X : `since_id` par compte (state.data["news_since"]), cache glissant de
    48 h (state.data["news_x_cache"]), chaque compte relu au plus toutes les
    2 h (state.data["news_x_fetched_at"]), ids des comptes partagés avec le radar
    (state.data["radar"]["user_ids"]).

`top_for(kind, items, n)` choisit ce qu'on montre à Claude selon le type de
contenu (frais pour l'actu et le réactif, mélange plus large pour le reste).
"""
from __future__ import annotations

import codecs
import html
import io
import json
import logging
import math
import re
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from . import filters
from .french import is_french
from .models import NewsItem, stable_id
from .utils import iso, now_local, parse_iso, tz
from .x_api import XError

log = logging.getLogger("xbot.sources")

HttpGet = Callable[[str], tuple[int, str]]

# --- Textes ---
SUMMARY_MAX = 600
TITLE_MAX = 200
X_TITLE_MAX = 120

# --- Score ---
HALF_LIFE_HOURS = 10.0
SLOW_HALF_LIFE_HOURS = 48.0     # « le futur arrive » et les threads : une belle histoire ne périme pas en un jour
DAY_HALF_LIFE_HOURS = 24.0      # « l'histoire du jour » : parmi le frais, l'intérêt compte plus que l'heure
LESSON_HALF_LIFE_HOURS = 168.0  # histoires « formation » (compte en français) : bonnes toute la semaine
UNDATED_AGE_HOURS = 24.0        # un article sans date compte comme vieux d'un jour
X_ACCOUNT_WEIGHT = 2.0          # comptes officiels lus via l'API X
DEFAULT_WEIGHT = 1.0
DEFAULT_OFFICIAL_WEIGHT = 2.0   # flux officiel sans poids explicite
DUP_TITLE_THRESHOLD = 0.8
FRESH_HOURS = 24                # « frais » pour l'actu et le réactif
FRENCH_SHARE = 0.7              # compte en français : part des titres français dans la liste de la rédaction en chef

# --- Flux ---
MAX_ENTRIES_PER_FEED = 30
UNDATED_PER_FEED = 5            # sans date, on ne garde que les premiers (les plus récents en général)
FUTURE_TOLERANCE = timedelta(hours=1)
HTTP_TIMEOUT = 15
HTTP_MAX_SECONDS = 40           # durée totale max d'un téléchargement (serveur qui distille)
MAX_REDIRECTS = 5
FEEDS_MAX_SECONDS = 120         # tous les flux : au-delà, les retardataires sont ignorés pour cette fois
MAX_FEED_BYTES = 5 * 1024 * 1024
MAX_WORKERS = 6
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/129.0.0.0 Safari/537.36")

# --- Caches ---
RESULT_TTL = timedelta(minutes=20)
FEED_TTL = timedelta(minutes=20)
VERDICTS_MAX = 6000             # articles dont le verdict des filtres est gardé en mémoire
CACHE_TTL_MIN = timedelta(minutes=5)       # jamais moins : on ne relit pas tous les flux à chaque tour
CACHE_TTL_MARGIN = timedelta(minutes=2)    # le cache expire un peu avant la vérification suivante
FEED_STALE_OK = timedelta(hours=6)
X_CACHE_HOURS = 48
X_REFRESH_MINUTES = 120
RADAR_SHARE_FRESH_MIN = 90     # compte lu par le radar il y a moins de 90 min : pas relu ici
X_UNRESOLVED_RETRY = timedelta(hours=6)
X_MAX_RESULTS = 5

# Erreurs X qui touchent tous les comptes : inutile d'insister pendant ce passage.
X_STOP_KINDS = {"budget", "rate_limited", "credits", "auth", "network", "server", "dry_run"}

# Hôtes qu'on ne lit JAMAIS en HTTP (règle X : pas de scraping, API officielle uniquement).
_X_HOSTS = ("x.com", "twitter.com", "t.co", "nitter.net")

# Hacker News : on ne garde que ce qui touche à l'IA / la tech grand public / les startups.
_HN_RELEVANT_RE = re.compile(r"\b(?:" + "|".join([
    r"A\.?I\.?", r"AGI", r"artificial intelligence", r"machine learning", r"deep learning",
    r"neural (?:net|network)s?", r"LLMs?", r"GPT[\w.-]*", r"ChatGPT", r"Claude", r"Anthropic", r"OpenAI",
    r"Gemini", r"Gemma", r"DeepMind", r"Llama", r"Mistral", r"DeepSeek", r"Qwen", r"Grok", r"xAI",
    r"Copilot", r"Perplexity", r"Hugging ?Face", r"Midjourney", r"Stable Diffusion", r"diffusion models?",
    r"Sora", r"chatbots?", r"transformers?", r"prompts?", r"prompt injection", r"inference", r"fine-?tun\w*",
    r"embeddings?", r"models?", r"agents?", r"agentic", r"MCP", r"vibe[- ]?cod\w*", r"Codex",
    r"Cursor", r"Windsurf", r"Replit", r"Lovable", r"Ollama", r"llama\.cpp", r"ElevenLabs", r"NotebookLM",
    r"Cohere", r"Groq", r"Cerebras",
    r"Nvidia", r"GPUs?", r"TPUs?", r"chips?", r"semiconductors?", r"TSMC", r"Intel", r"AMD", r"Qualcomm",
    r"Samsung", r"startups?", r"founders?", r"Y ?Combinator", r"YC", r"venture capital", r"VCs?", r"IPO",
    r"Apple", r"iPhone", r"iOS", r"macOS", r"Google", r"Microsoft", r"Meta", r"Amazon", r"AWS", r"Tesla",
    r"robots?", r"robotics", r"humanoids?", r"self-driving", r"Waymo", r"SaaS",
]) + r")(?!\w)", re.I)

# Flux généralistes ("filter": "ai" dans settings.json) : on ne garde que ce qui parle d'IA.
_AI_TOPIC_RE = re.compile(r"\b(?:A\.?I\.?(?! weiwei)|artificial intelligence|ChatGPT|GPT[\w.-]*|OpenAI|(?<!-)Claude|"
                          r"Anthropic|"
                          r"Gemini|Copilot|Perplexity|NotebookLM|chatbots?|Siri|Alexa|Grok|deepfakes?|"
                          r"voice (?:assistant|clone|cloning)s?|generative|machine learning|Midjourney|Sora)(?!\w)",
                          re.I)

# "filter": "tech" : tout ce qui touche à la technologie et au futur (IA, robots, jeux
# vidéo, gadgets, véhicules, espace…). Sert aux flux qui parlent aussi de nature, de
# santé ou de politique.
_TECH_TOPIC_RE = re.compile(r"\b(?:" + "|".join([
    r"robots?", r"robotic\w*", r"humanoids?", r"drones?", r"exoskeletons?", r"cyborgs?", r"bionic\w*",
    r"prosthe\w+", r"brain[- ](?:computer|implant|chip|interface)\w*", r"neuralink", r"(?:neural|cochlear|retinal|bionic|eye|brain) implants?",
    r"wearables?", r"smart ?(?:glasses|watch\w*|rings?|homes?|speakers?)", r"VR", r"AR glasses",
    r"virtual reality", r"augmented reality", r"mixed reality", r"headsets?", r"holograms?",
    r"video ?games?", r"gaming", r"gamers?", r"consoles?", r"controllers?", r"playstation", r"xbox",
    r"nintendo", r"game ?boy", r"arcade", r"steam deck", r"handhelds?", r"smartphones?", r"phones?", r"iphones?", r"android",
    r"foldables?", r"gadgets?", r"laptops?", r"batter(?:y|ies)", r"electric (?:car|vehicle|truck|bike|plane)s?",
    r"EVs?", r"self[- ]driving", r"driverless", r"autonomous", r"robotaxis?", r"tesla", r"waymo",
    r"flying cars?", r"eVTOLs?", r"air tax(?:i|is)", r"jetpacks?", r"rockets?", r"spacex", r"starship",
    r"satellites?", r"starlink", r"moon (?:base|landings?|landers?|missions?|rovers?|rockets?)",
    r"lunar (?:landers?|rovers?|bases?|missions?|surface|orbit\w*|modules?)",
    r"mars (?:rovers?|missions?|bases?|colon\w+|landers?|samples?)", r"(?:on|to) (?:the moon|mars)", r"red planet", r"space station", r"telescopes?", r"fusion",
    r"reactors?", r"quantum", r"supercomputers?", r"3d[- ]print\w*", r"lasers?", r"internet", r"wi-?fi",
    r"6g", r"apps?", r"tiktok", r"instagram", r"whatsapp", r"youtube", r"hack(?:ed|ers?|ing)?",
    r"cyberattacks?", r"scams?", r"passwords?", r"technology", r"technologies", r"engineers?",
    r"(?<!texas )(?<!virginia )(?<!georgia )(?<!louisiana )(?<!tennessee )tech",     # pas les équipes universitaires
    r"inventions?", r"invent(?:s|ed|ors?)", r"prototypes?", r"cameras?", r"screens?", r"displays?", r"OLED",
    r"computers?", r"processors?", r"microchips?", r"software", r"solar (?:panels?|cells?|power\w*|planes?|cars?|farms?)",
    r"aircraft", r"planes?", r"jets?", r"maglev", r"hyperloop", r"(?:bullet|high[- ]speed) trains?", r"headphones",
    r"earbuds", r"TVs?", r"devices?", r"sensors?",
    r"(?:[AM]\d+(?: (?:pro|max|ultra))?|AI|computer|phone|silicon|processor|quantum|brain) chips?", r"chipsets?",
    r"macbooks?", r"ipads?", r"imacs?", r"vision pro",
]) + r")(?!\w)", re.I)

_MONEY = (r"(?:[$£€]\s?\d[\d\s.,]*(?:k|m|bn|million|thousand)?|\d[\d\s.,]*\s?(?:k|m|millions?|milliers?)?\s?"
          r"(?:€|\$|£|euros?|dollars?)|\d[\d\s.,]*\s?(?:millions?|milliers?)\s+d(?:e\s+|')(?:dollars|euros))")
# Les formes resserrées du second pilier (PILLAR_RE, et le coup de pouce du compte en français).
# De l'argent gagné par quelqu'un : une PERSONNE juste avant le verbe (il, elle, un ado, cette
# créatrice, « Julie, 34 ans, », ce Français…), un montant juste après, et pas les résultats d'une
# entreprise. Jamais une marque ou une entreprise : « OpenAI gagne 500 millions de dollars par
# mois », « Apple gagne 30 € sur chaque iPhone », « Microsoft a gagné 30 milliards au dernier
# trimestre », « 2 000 € par action ».
_PERSON_NOUN_FR = (r"(?:ado(?:lescent)?e?|étudiante?|lycéen(?:ne)?|collégien(?:ne)?|garçon|fille|"
                   r"jeune\s+(?:homme|femme|fille|mère|père)|homme|femme|retraitée?|mère|père|maman|papa|"
                   r"créat(?:eur|rice)|influenceu(?:r|se)|youtubeu(?:r|se)|tiktokeu(?:r|se)|streameu(?:r|se)|"
                   r"développeu(?:r|se)|infirmi(?:er|ère)|enseignante?|professeure?|artiste|illustrat(?:eur|rice)|"
                   r"graphiste|auteure?|autrice|écrivaine?|freelance|entrepreneu(?:r|se)|chauffeur|salariée?|"
                   r"Français(?:e)?|Américaine?|Britannique|Belge|Suisse|Canadienne?|Québécoise?)")
_PERSON_FR = (r"(?:\b(?:il|elle|ils|elles)|\b(?:un|une|ce|cet|cette|le|la|l')\s?" + _PERSON_NOUN_FR +
              r"(?:\s+de\s+(?:famille|\d{1,2}\s+ans))?|"
              r"\b[A-ZÉ][a-zéèëïî-]+,\s+\d{1,2}\s+ans,)")
# « Claude » l'outil d'IA, pas un homonyme : ni « Jean-Claude », ni « Claude Lelouch » (un nom de famille
# juste après, sauf les noms des modèles et des produits : « Claude Code », « Claude Opus »), ni
# « selon Claude, chef étoilé ».
_CLAUDE = (r"(?<!-)Claude(?!,\s+chef\b)(?!\s+(?-i:(?!(?:Code|Opus|Sonnet|Haiku|Pro|Max|Team|Enterprise|Desktop|"
           r"Cowork|Chrome|Design|Agent|Skills|Projects|Artifacts|Fable|Mythos|Gov)\b)[A-ZÉ][a-zéèêëàâîïôöûüç]+))")
_AI_TOOL_FR = r"(?:IA|intelligence artificielle|ChatGPT|" + _CLAUDE + r"|Gemini|Copilot|Midjourney|Sora|Grok|Perplexity)"
# L'IA dans la même phrase, plus loin (un point entre deux chiffres, « 12.000 € », ne coupe pas la phrase).
_AI_AHEAD_FR = r"(?=(?:[^.!?]|\.(?=\d)){0,200}?\b" + _AI_TOOL_FR + r"\b)"
# … et avec l'IA dans le même titre, avant ou après : pas un salaire (« Une infirmière gagne 1 900 € »),
# pas un footballeur, pas un patron.
_EARN_CORE_FR = (_PERSON_FR + r"\s+(?:(?:a|ont|avait|avaient)\s+gagné|gagnen?t?)(?=\s+(?:déjà\s+|plus\s+de\s+|"
                 r"près\s+de\s+|jusqu'à\s+|environ\s+)?" + _MONEY + r")(?![^.]{0,80}(?:trimestre|semestre|exercice|"
                 r"par action|en bourse|à wall street|capitalisation|chiffre d'affaires|bénéfices?\b|résultats))")
_EARN_FR = (r"(?:" + _EARN_CORE_FR + _AI_AHEAD_FR + r"|\b" + _AI_TOOL_FR + r"\b[^.!?]{0,100}?" + _EARN_CORE_FR + r")")
# Un âge, seulement pour UNE personne (« un ado de 14 ans », « une étudiante âgée de 20 ans »,
# « À 17 ans, elle… » en tout début de titre), et seulement avec, dans la même phrase, une audience,
# une création faite avec l'IA, ou de l'argent GAGNÉ avec l'IA (un montant après « gagne », « a fait »,
# « empoche »… ; pas « arnaqué de 5 000 € », « perd 40 000 € », ni « 3 millions à la Coupe du monde de
# Fortnite »). Jamais une classe d'âge (« les ados de 15 ans », « les enfants de 3 ans »), ni « à 18 ans,
# ce sera interdit », ni un âge seul (« un garçon de 12 ans sauvé par ChatGPT »), ni « un contrat de 10 ans ».
_AGE_ONE_FR = (r"(?:\b(?:un|une|ce|cet|cette|le|la|l')\s?(?:ado(?:lescent)?e?|étudiante?|lycéen(?:ne)?|"
               r"collégien(?:ne)?|garçon|fille|retraitée?|youtubeu(?:r|se)|créat(?:eur|rice))\s+de\s+\d{1,2}\s+ans|"
               r"\bâgée?\s+de\s+\d{1,2}\s+ans|^\s*[àa]\s+\d{1,2}\s+ans\s*,\s*(?:il|elle)\b)")
_AGE_MONEY_FR = (r"(?:\b(?:fortune|millionnaire|milliardaire)\b|\b(?:(?:a|ont|avait|avaient)\s+(?:gagné|empoché|"
                 r"touché|fait)|gagnen?t?|empochen?t?|touchen?t?|rapporten?t?)\s+(?:déjà\s+|plus\s+de\s+|près\s+de\s+|"
                 r"jusqu'à\s+|environ\s+)?" + _MONEY + r")")
_AGE_SIGNAL_WORDS_FR = (r"(?:\b(?:abonnés|followers|vues|viral\w*|buzz|cartonne\w*)\b|\b(?:crée|créé\w*|créent|conçu\w*|conçoit|lance|lancé\w*|code|codé\w*|"
                        r"fabrique|fabriqué\w*|développe|développé\w*|réalise|réalisé\w*|invente|inventé\w*|écrit\w*|"
                        r"programmé\w*|fait|faite?s|généré\w*)\b[^.!?]{0,60}?\b(?:avec|grâce à|par|via)\s+"
                        r"(?:l'\s?|une?\s+|des\s+)?" + _AI_TOOL_FR + r"\b)")
# Le montant seulement APRÈS l'âge : essayé à chaque chiffre d'un titre, il serait trop lent.
_AGE_FR = (r"(?:" + _AGE_ONE_FR + r"(?=[^.!?]{0,150}?" + _AGE_SIGNAL_WORDS_FR + r")|" +
           _AGE_ONE_FR + r"(?=[^.!?]{0,150}?" + _AGE_MONEY_FR + r")" + _AI_AHEAD_FR + r"|" +
           _AGE_SIGNAL_WORDS_FR + r"[^.!?]{0,150}?" + _AGE_ONE_FR + r"|" +
           _AGE_MONEY_FR + _AI_AHEAD_FR + r"[^.!?]{0,150}?" + _AGE_ONE_FR + r")")
# Une audience, seulement celle d'un créateur : « son compte TikTok », « cette chaîne YouTube »
# (ou un compte « 100 % IA »), un créateur ou une influenceuse (au singulier), « il/elle … abonnés …
# l'IA », « abonnés sur sa chaîne ». Jamais une plateforme, une entreprise ou une institution
# (« TikTok compte 1,5 milliard d'abonnés », « Netflix a gagné 9 millions d'abonnés sur YouTube »,
# « le compte X de la Maison-Blanche »), ni « les influenceurs » en général.
_CREATOR_FR = r"(?:créat(?:eur|rice)|influenceu(?:r|se)|youtubeu(?:r|se)|tiktokeu(?:r|se)|streameu(?:r|se))"
# Une audience qui GRANDIT (« atteint », « dépasse », « compte », « a 3 millions d'abonnés ») ; pas
# « perd », « banni », « ses abonnés furieux » (voir aussi _PILLAR_TROUBLE_RE).
_GROWTH_FR = (r"\b(?:atteint|atteignent|dépassen?t?|(?:a|ont|avait|avaient)\s+(?:gagné|atteint|dépassé|franchi)|"
              r"gagnen?t?|compten?t?|réunit|réunissent|rassemblen?t?|cartonnen?t?|grimpen?t?|passen?t?\s+la\s+barre|"
              r"franchit|(?:a|ont|avait|avaient)(?=\s+(?:déjà\s+|plus\s+de\s+|près\s+de\s+|environ\s+)?\d))\b")
_GROWN_FR = r"[^.!?]{0,60}?" + _GROWTH_FR + r"[^.!?]{0,40}?\babonnés"
_AUDIENCE_FR = (r"(?:\b(?:son|sa|ce|cette)\s+(?:compte|chaîne)\s+(?:(?:TikTok|YouTube|Instagram|Twitch|Snapchat)\b"
                # pas le compte d'une institution ou d'une marque : « Ce compte TikTok de McDonald's »
                r"(?!\s+(?:de\b|d'|du\b|des\b))|"
                r"[^.!?]{0,30}?\b(?:IA|intelligence artificielle)\b)" + _GROWN_FR + r"|"
                r"\b(?:un|une|ce|cet|cette|le|la|l')\s?" + _CREATOR_FR + r"(?:\s+(?:IA|virtuel(?:le)?))?\b" +
                _GROWN_FR + r"|"
                r"\b(?:il|elle)\b" + _GROWN_FR + r"\b[^.!?]{0,80}?\b" + _AI_TOOL_FR + r"\b|"
                r"\b" + _AI_TOOL_FR + r"\b[^.!?]{0,40}?\b(?:il|elle)\b" + _GROWN_FR + r"|" +
                _GROWTH_FR + r"[^.!?]{0,40}?\babonnés\s+sur\s+(?:sa|son)\s+(?:chaîne|compte))")
_AI_WORD_EN = r"(?:AI|ChatGPT|" + _CLAUDE + r"|Gemini|Copilot|Midjourney|Sora|Grok)"
_GROWTH_EN = (r"\b(?:hits?|passe[sd]|reache[sd]|gain(?:s|ed)|grew|grows|tops|topped|surpasse[sd]|crosse[sd]|"
              r"(?:has|have|had|now\s+has)(?=\s+(?:over\s+|more\s+than\s+|nearly\s+|about\s+|almost\s+)?\d))\b")
_GROWN_EN = r"[^.!?]{0,60}?" + _GROWTH_EN + r"[^.!?]{0,40}?\b(?:followers|subscribers)"
_AUDIENCE_EN = (r"(?:\b(?:his|her|their)\s+(?:(?:AI[- ]\w+|YouTube|TikTok|Instagram|Twitch)\s+){0,2}(?:channel|account)\b" +
                _GROWN_EN + r"|"
                r"\b(?:an?|this|the)\s+(?:(?:AI(?:[- ]generated)?|virtual)\s+(?:creator|influencer|YouTuber|TikToker|"
                r"streamer|band|artist|singer|musician|model)|creator|influencer|YouTuber|TikToker|streamer)\b" +
                _GROWN_EN + r"|"
                r"\b(?:he|she)\b" + _GROWN_EN + r"\b[^.!?]{0,80}?\b" + _AI_WORD_EN + r"\b)")
_AI_TOOL = r"(?:AI|ChatGPT|" + _CLAUDE + r"|Gemini|Copilot|Midjourney|Grok|Perplexity|Sora)"
# Le compte doit INTRIGUER le grand public : coup de pouce aux actus qui font dire
# « attends, quoi ? » (un robot, une première mondiale, quelque chose qui remplace un
# geste de tous les jours, un nom que tout le monde connaît), frein à celles pour
# initiés (bourse, entreprises, développeurs) et aux bons plans. Les histoires du second
# pilier (PILLAR_RE) ont aussi le coup de pouce, mais seulement pour le compte en français
# (voir audience_factor) : le compte en anglais garde les scores d'avant.
_WOW_RE = re.compile(r"\b(?:" + "|".join([
    r"robots?", r"humanoids?", r"robot ?dogs?", r"brain", r"telepath\w*", r"mind[- ]read\w*", r"implants?",
    r"bionic", r"cyborgs?", r"exoskeletons?", r"prosthe\w+", r"video ?games?", r"gaming", r"gamers?",
    r"controllers?", r"consoles?", r"playstation", r"xbox", r"nintendo", r"smart ?glasses", r"AR glasses",
    r"headsets?", r"holograms?", r"self[- ]driving", r"driverless", r"robotaxis?", r"flying cars?",
    r"air tax(?:i|is)", r"jetpacks?", r"world'?s first", r"first[- ]ever", r"for the first time",
    r"breakthroughs?", r"record[- ]breaking", r"world record", r"unveil(?:s|ed)?", r"reveal(?:s|ed)?",
    r"can now", r"no longer need", r"without (?:a|an|any) (?:human|driver|pilot|controller|screen|keyboard)\w*",
    r"replac(?:e|es|ed|ing)", r"clon(?:e|es|ed|ing)", r"deepfakes?", r"your (?:phone|voice|face|car|home|job|kids)",
    r"iphones?", r"whatsapp", r"instagram", r"youtube", r"tiktok", r"chatgpt", r"claude", r"gemini",
    r"siri", r"alexa", r"sora", r"tesla", r"optimus", r"neuralink", r"starship", r"scams?",
    r"hollywood", r"invent(?:s|ed|ions?|ors?)", r"prototypes?", r"science fiction", r"sci-fi",
    r"terrifying", r"scary", r"creepy", r"lab[- ]grown", r"3d[- ]print\w*", r"teleport\w*", r"invisib\w+",
    r"fusion", r"quantum", r"lasers?", r"drones?", r"supersonic", r"underwater", r"moon", r"mars",
    r"hack(?:ed|ers?|ing)(?! news)", r"rogue", r"spy(?:ing|ware)?", r"spies", r"secretly", r"fooled", r"tricked",
    # Les mêmes mots, dans les flux en français.
    r"jeux? vidéo", r"manettes?", r"lunettes connectées", r"casques?", r"hologrammes?", r"sans (?:chauffeur|pilote)",
    r"voitures? (?:autonomes?|volantes?)", r"taxis? (?:autonomes?|volants?)", r"première mondiale",
    r"pour la première fois", r"peut désormais", r"peuvent désormais", r"plus besoin",
    r"dévoil(?:e|ent|é|ée|és|ées)", r"remplac(?:e|ent|er|é|ée|és|ées)", r"cerveau", r"implants?", r"prothèses?",
    r"arnaques?", r"piratée?s?", r"imprim\w+ en 3D",
    r"science-fiction", r"prototypes?", r"votre (?:téléphone|voix|visage|voiture|maison|travail)", r"vos enfants",
    # (pas « voici comment », « astuces », « étape par étape », « généré par l'IA » : sur le compte en
    # français, le coup de pouce de ces histoires vient de PILLAR_RE, avec un outil d'IA et une personne)
    r"influenceu\w+ (?:IA|virtuel\w*)",
    r"impression 3D", r"record du monde", r"quantiques?", r"exosquelettes?", r"humanoïdes?",
]) + r")\b", re.I)
_INSIDER_RE = re.compile(r"\b(?:" + "|".join([
    r"APIs?", r"SDKs?", r"developers?", r"devs", r"enterprises?", r"benchmarks?", r"funding",
    r"rais(?:es|ed|ing) (?:\$|£|€)?\d", r"valuation", r"series [a-f]", r"IPO", r"flotation", r"stock market",
    r"shares (?:fell|rose|jumped|slid|dropped|soared|plunged|tumbled|surged)", r"share price", r"investors?",
    r"acqui(?:res?|red|sition)", r"merger", r"CEO", r"executives?", r"(?:AI|GPU|data[- ]cent(?:er|re)) chips?",
    r"chipmakers?", r"GPUs?",
    r"data cent(?:er|re)s?", r"open[- ]source", r"open[- ]weights?", r"regulat\w+", r"senate", r"congress",
    r"parliament", r"earnings", r"revenue", r"layoffs?", r"antitrust", r"research paper", r"arxiv",
    r"cloud", r"B2B", r"SaaS", r"startups?", r"partnerships?", r"integrations?", r"roadmap", r"tariffs?",
    r"compliance", r"procurement", r"governance",
    # … et en français.
    r"levée de fonds", r"lève \d", r"lève\s+(?:plus\s+de\s+|près\s+de\s+)?\d[\d\s.,]*?\s?(?:Md|M|millions?|milliards?)",
    # « start-up » seulement dit en français : en anglais, « a start-up in Shenzhen » garde son score.
    r"(?:une|la|les|des|cette|sa|leur|jeunes?) start-ups?",
    r"start-ups?\s+(?:français|américain|chinois|européen|parisien|lyonnais|britannique|allemand|israélien)\w*",
    r"valorisation", r"développeurs?", r"investisseurs?", r"en bourse",
    r"rachat", r"rachète", r"régulat\w+", r"PDG", r"chiffre d['’]affaires", r"licenciements?", r"jeunes? pousses?",
    r"partenariats?", r"centres? de données", r"souveraineté",
]) + r")\b", re.I)
# Le « second pilier » du compte (03/12/2026) : une vraie personne qui gagne de l'argent ou une
# audience avec l'IA, et les modes d'emploi. Lu sur le titre et le début du résumé (300 caractères).
# Sert à réserver une part de la liste des threads et des vidéos du compte en français à ces
# histoires, rares, qui restent bonnes une semaine (top_for("lesson", …)).
# Les métiers au singulier seulement : « Nurses earn $90,000 a year » parle d'un salaire moyen.
_PERSON_EN = (r"(?:I|I'm|he|she|teens?|teenagers?|student|moms?|dads?|mothers?|fathers?|creator|"
              r"influencer|YouTuber|freelancer|retiree|grandmas?|grandpas?|nurse|teacher|"
              r"(?:this|a|an|one)\s+(?:man|woman|guy|girl|boy|dad|mom|teen|student|creator|retiree|nurse|teacher)|"
              r"\d{1,2}[- ]year[- ]olds?)")
# Une audience, ou l'IA : un montant seul ne suffit pas (« made $3 million at the Fortnite World Cup »).
_EN_SIGNAL = (r"(?:\b(?:followers|subscribers)\b|\bwent viral\b|"
              r"\b(?:with|using)\s+(?:AI|ChatGPT|" + _CLAUDE + r"|Gemini|Midjourney)\b)")
# Les modes d'emploi à part : une histoire d'arnaque ou de perte n'est pas une histoire « formation »,
# mais « comment repérer une arnaque avec ChatGPT » reste un mode d'emploi.
_PILLAR_HOWTO_PARTS = [
    # Un mode d'emploi anglais, seulement avec un outil d'IA dans la même phrase.
    r"\b(?:how to (?:use|get|try|turn on|enable|set up|access|activate)|here'?s how|step[- ]by[- ]step|"
    r"\d+ ways to use)\b[^.]{0,80}?\b" + _AI_TOOL + r"\b",
    r"\b" + _AI_TOOL + r"\b[^.]{0,80}?\b(?:how to use|here'?s how|step[- ]by[- ]step|\d+ ways to use)\b",
    # Un mode d'emploi, seulement avec l'IA ou un outil d'IA dans la même phrase (pas « voici comment
    # acheter votre billet », « comment faire plaisir à Noël »).
    r"\b(?:comment (?:utiliser|se servir|créer|faire|activer|essayer|installer|obtenir)|voici comment|"
    r"étape par étape|mode d'emploi|tutoriel|pas à pas)\b[^.!?]{0,80}?\b" + _AI_TOOL_FR + r"\b",
    r"\b" + _AI_TOOL_FR + r"\b[^.!?]{0,80}?\b(?:comment (?:utiliser|se servir|créer|faire|activer|essayer|installer|"
    r"obtenir)|voici comment|étape par étape|mode d'emploi|tutoriel|pas à pas)\b",
]
# Les histoires de personnes : argent, audience, créations.
_PILLAR_STORY_PARTS = [
    # En anglais (sources anglaises lues par le compte en français)
    r"\bside (?:hustles?|gigs?)\b[^.!?]{0,80}?\b(?:" + _AI_TOOL + r"|" + _AI_TOOL_FR + r")\b",
    r"\b(?:" + _AI_TOOL + r"|" + _AI_TOOL_FR + r")\b[^.!?]{0,80}?\bside (?:hustles?|gigs?)\b",
    # Un âge : la personne qui RÉUSSIT quelque chose (« a 15-year-old has 2 million followers », « built
    # an app with ChatGPT »), avec une audience ou l'IA dans la même phrase ; pas « a 9-year-old girl »,
    # « his 5-year-old daughter », « a 50-year-old puzzle solved with AI », ni « a 9-year-old has gone
    # missing after chatting with ChatGPT ».
    r"\b\d{1,2}[- ]year[- ]olds?(?:\s+(?:boy|girl|kid|teen|student|creator|YouTuber|TikToker|influencer))?"
    r"(?:\s+(?:now\s+)?(?:has|have)\s+(?:over\s+|more\s+than\s+|nearly\s+|about\s+|almost\s+)?\d[\d.,]*\s*"
    r"(?:k|m|million|thousand)?\s+(?:followers|subscribers)\b|"
    r"(?:'s\b|\s+(?:gained|grew|built|builds|made|makes|earns?|earned|created|launched|coded|sold)\b)"
    r"(?=[^.!?]{0,150}?" + _EN_SIGNAL + r"))",
    # De l'argent gagné par une personne (pas « Nvidia makes $30bn »), avec l'IA dans la même phrase,
    # avant ou après (pas « She earned $40,000 on Jeopardy », « He made $2 million selling NFTs »).
    r"\b" + _PERSON_EN + r"\s+(?:\w+\s+){0,2}?(?:makes?|made|earns?|earned|brings? in|pulls? in)\s+"
    r"(?:over |more than |nearly |about |up to )?[$£€]\s?\d[\d.,]*(?=[^.!?]{0,150}?\b(?:" + _AI_TOOL + r"|" +
    _AI_TOOL_FR + r")\b)",
    r"\b(?:" + _AI_TOOL + r"|" + _AI_TOOL_FR + r")\b[^.!?]{0,100}?\b" + _PERSON_EN + r"\s+(?:\w+\s+){0,2}?"
    r"(?:makes?|made|earns?|earned|brings? in|pulls? in)\s+(?:over |more than |nearly |about |up to )?[$£€]\s?\d",
    r"\bhow (?:I|she|he) (?:built|made|makes|grew|uses?|used|turned|earns?|earned)\b[^.!?]{0,80}?"
    r"\b" + _AI_TOOL + r"\b",
    # Une personne qui a fait quelque chose avec l'IA (pas « content made or edited with AI »).
    r"\b" + _PERSON_EN + r"\s+(?:built|made|created|launched|coded|wrote)\s+(?:an? |his |her |their |my )?"
    r"[\w-]+(?:\s[\w-]+){0,2}\s+(?:with|using)\s+(?:AI|ChatGPT|" + _CLAUDE + r"|Gemini|Midjourney)\b",
    r"\b(?:I'm|I am|he's|he is|she's|she is|I|he|she)\s+(?:been\s+)?using (?:ChatGPT|" + _CLAUDE + r"|Gemini|AI) to\b",
    r"\b" + _AUDIENCE_EN + r"\b",
    r"\b" + _AI_TOOL + r"\b[^.!?]{0,80}?\bwent viral\b", r"\bwent viral\b[^.!?]{0,80}?\b" + _AI_TOOL + r"\b",
    r"\b(?:AI|virtual) influencers?\b",
    r"\bAI[- ]generated (?:influencers?|creators?|accounts?|bands?|artists?|musicians?|channels?)\b",
    r"\b(?:I|he|she|they)\s+vibe[- ]coded\b",
    # En français
    _EARN_FR, _AGE_FR, r"\b" + _AUDIENCE_FR + r"\b",
    # « comment il a… », seulement avec l'IA dans la même phrase (pas « Claude Lelouch : voici comment il a
    # tourné son dernier film », ni « Mbappé : voici comment il a… »).
    r"\bcomment (?:il|elle|(?:ce|cet|cette)\s+" + _PERSON_NOUN_FR + r") (?:a|gagne|utilise|s'est|se sert)\b" +
    _AI_AHEAD_FR,
    r"\b" + _AI_TOOL_FR + r"\b[^.!?]{0,80}?\bcomment (?:il|elle|(?:ce|cet|cette)\s+" + _PERSON_NOUN_FR +
    r") (?:a|gagne|utilise|s'est|se sert)\b",
    # Fait avec l'IA, et qui a du succès : un artiste, une chanson, un compte (« Cette chanson créée avec
    # l'IA est numéro 1 des ventes ») ; pas « des images générées par IA », ni « conçu avec l'IA de
    # Nvidia ». Ou c'est une personne qui l'a fait (« Elle a créé une appli avec ChatGPT »).
    r"\b(?:chansons?|chanteu(?:r|se)s?|groupes?|artistes?|influenceu(?:r|se)s?|mannequins?|comptes?|chaînes?|"
    r"albums?|clips?|tubes?)\s+(?:100\s?%\s+)?(?:créé|généré|conçu|fabriqué|réalisé|composé|écrit)(?:e|s|es)?\s+"
    r"(?:avec|par|grâce à)\s+(?:l'\s?|une?\s+)?" + _AI_TOOL_FR + r"\b(?!\s*(?:de\b|d'|du\b|des\b))"
    r"(?=[^.!?]{0,80}?(?:" + _MONEY + r"|\b(?:numéro\s+(?:1|un)|n°\s?1|top|carton\w*|succès|tubes?|vira(?:l|le|ux|les)|"
    r"buzz|abonnés|vues|écoutes|millions?|contrat)\b))",
    r"\b(?:il|elle|ils|elles)\s+(?:a|ont)\s+(?:créé|conçu|fabriqué|lancé|codé|réalisé|monté|écrit|développé)\b"
    r"[^.]{0,60}?\b(?:avec|grâce à|par)\s+(?:l'\s?|une?\s+)?(?:IA|intelligence artificielle|ChatGPT|" + _CLAUDE + r"|Gemini|"
    r"Midjourney)\b",
    r"\b(?:comptes?|chaînes?|influenceu(?:r|se)s?|chanteu(?:r|se)s?|groupes?|artistes?)\s+(?:\w+\s+)?"
    r"100\s?%\s+(?:IA|généré\w*)",
    r"\binfluenceu\w+\s+(?:IA|virtuel\w*)\b",
    r"\b(?:devenue?s?\s+vira(?:l|le|ux|les)|fait le buzz|compléments? de revenus?)\b[^.!?]{0,80}?\b" + _AI_TOOL_FR + r"\b",
    r"\b" + _AI_TOOL_FR + r"\b[^.!?]{0,80}?\b(?:devenue?s?\s+vira(?:l|le|ux|les)|fait le buzz|compléments? de revenus?)\b",
]
PILLAR_RE = re.compile("|".join(_PILLAR_STORY_PARTS + _PILLAR_HOWTO_PARTS), re.I)
_PILLAR_STORY_RE = re.compile("|".join(_PILLAR_STORY_PARTS), re.I)
_PILLAR_HOWTO_RE = re.compile("|".join(_PILLAR_HOWTO_PARTS), re.I)
# Pas un mode d'emploi pour S'EN DÉBARRASSER (« How to get rid of Copilot », « here's how to turn it
# off », « voici comment le désactiver »), ni pour accéder à une fuite (« the Claude Code leak »).
_HOWTO_VETO_RE = re.compile(
    r"\bhow\s+to\s+(?:get\s+rid\s+of|turn\s+(?:\w+\s+){0,2}?off|disable|remove|uninstall|delete)\b|"
    r"\bcomment\s+(?:le\s+|la\s+|les\s+|l')?(?:désactiver|supprimer|désinstaller|retirer|enlever|"
    r"s'en\s+débarrasser|se\s+débarrasser)\b|\bleak(?:s|ed)?\b|\bfuites?\b", re.I)
# Une perte, une arnaque, un vol, une réclamation : jamais une histoire de réussite (« Un ado de 17 ans
# arnaqué de 5 000 € par une fausse IA », « ses 2 000 € volés », « réclame 3 000 € à son école »).
# Perdre son emploi, en revanche, est souvent le début de l'histoire (« après avoir perdu son emploi »).
# Pareil pour une audience : banni, condamné, harcelé, un scandale, un procès.
_PILLAR_TROUBLE_RE = re.compile(
    r"\b(?:arnaqu\w*|escroqu\w*|perd|perdent|perdu(?!e?s?\s+(?:son|sa|leur)\s+(?:emploi|travail|job|poste)\b)|"
    r"volée?s?|dérobée?s?|piratée?s?|réclam\w*|banni\w*|condamné\w*|harcel\w*|harcèlement|victimes?|insult\w*|"
    r"scandal\w*|procès|plainte|"
    r"lost(?!\s+(?:his|her|their|my)\s+(?:job|work)\b)|loses|losing|banned|sued|suing|lawsuit|scam\w*)\b", re.I)


# Jamais de bonus « formation » pour la bourse, le trading, la crypto ou les placements, même quand
# l'IA y est (« Il gagne 2 000 € par mois en tradant avec l'IA », « devenu millionnaire grâce à l'IA en
# achetant des ETF ») : le compte raconte ce qu'une personne a gagné AVEC l'IA, jamais en investissant
# ni en spéculant (limite dite au propriétaire le 03/12/2026). Ce test ne fait que retirer un bonus.
_PILLAR_MARKET_RE = re.compile(
    r"(?i)(?<!insider\s)\btrading\b(?![\s-]+cards?\b|\s+(?:firms?|compan(?:y|ies)|desks?|his|her|their|my|our|your|"
    r"secrets?|floors?|up)\b|\s+(?:[\w'-]+\s+){0,2}?(?:cards?|cartes?|Pok[ée]mon|skins?|items?|objets?|sneakers?|baskets|clothes|vêtements|"
    r"fringues|shifts?|lunch|stickers?|figurines?|jouets?|toys?|vinyles?|vinyls?|LEGO|games?|jeux|books?|livres?|"
    r"collectibles?|vintage)\b)|"
    r"(?<!fair\s)(?<!free\s)(?<!skins\s)(?<!items\s)(?<!cards\s)(?<!sneakers\s)"
    r"\btrad(?:ant|ent|ez|ons|é|ée|ées|és|er|ers|e|es|ed)\b"
    r"(?!\s+(?:wars?|shows?|schools?|deals?|unions?|fairs?|his|her|their|my|our|your|it|them|secrets?|routes?|"
    r"groups?|marks?)\b|-in\b|-offs?\b|\s+(?:[\w'-]+\s+){0,2}?(?:cards?|cartes?|Pok[ée]mon|skins?|items?|objets?|sneakers?|baskets|clothes|vêtements|"
    r"fringues|shifts?|lunch|stickers?|figurines?|jouets?|toys?|vinyles?|vinyls?|LEGO|games?|jeux|books?|livres?|"
    r"collectibles?|vintage)\b)|"
    # Spéculer en bourse, pas « Fans speculate how… », « les spéculations vont bon train », « speculative fiction ».
    r"\ben\s+spéculant\b|\bspéculer\b|\bsp[ée]cul\w*\s+(?:sur|on|in|en)\s+(?:les\s+|des\s+|la\s+|le\s+|l'|the\s+)?"
    r"(?:actions?|cryptos?\w*|bitcoins?|stocks?|shares|marchés?|markets?|bourse|memecoins?|NFTs?|options|immobilier|"
    r"real\s+estate)\b|\bspeculative\s+(?:trading|bets?|stocks?|assets?|investments?)\b|"
    r"\bspéculati(?:on|ve|f)s?\s+(?:financière|boursière|immobilière)s?\b|\bETFs?\b|"
    r"(?<!listed\s)(?<!cotée\s)(?<!coté\s)\b(?:sur|on)\s+(?:le\s+|the\s+)?Nasdaq\b|"
    r"\bmarchés?\s+financiers?\b|\bforex\b|(?<!pays\s)(?<!paid\s)(?<!pay\s)(?<!paying\s)\bdividend\w*|\bmeme\s?coins?\b|\bNFTs?\b|\bcrypto(?!graph)(?![\s-]*(?:free|curious|skeptic\w*|sceptique\w*)\b)\w*|\bbitcoins?\b|"
    r"\bethereum\b|\baltcoins?\b|(?<!entre\s)(?<!entré\s)(?<!entrée\s)(?<!introduite\s)(?<!introduit\s)(?<!cotée\s)(?<!coté\s)(?<!cotés\s)(?<!cotées\s)\ben\s+bourse\b|\b(?:à|sur)\s+la\s+bourse\b(?!\s+(?:du\s+travail|d'études|de\s+l'emploi|aux\s+\w+|French\s+Tech|Erasmus|de\s+Commerce|d'échange|CROUS|au\s+mérite|de\s+la\s+Ville))|\bactions?\s+(?:en\s+bourse|de\s+(?:la\s+)?bourse|d'entreprises?|"
    r"de\s+sociétés?|Nvidia|Tesla|Apple|Microsoft|Google|Alphabet|Amazon|Meta|Palantir|AMD)\b|"
    r"\bstock\s+(?:market|picks?|trading|portfolio|tips?|boom)\b|\bpenny\s+stocks?\b|\b(?:AI|IA)\s+stocks\b(?!\s+(?:photos?|images?|footage|videos?))|"
    r"\bbulle\s+(?:financière|spéculative)\b|"
    r"\b(?:buy|buys|bought|buying|pick|picks|picked|picking)(?!\s+up\b)\s+(?:\w+\s+)?(?:stocks|shares)\b|"
    r"\b(?:Nvidia|Tesla|Apple|Palantir|AMD|Microsoft|Amazon|Alphabet|Meta)\s+stocks?\b|\bstock\s+predictions?\b|"
    r"\b(?:jouant|jouer|joue|trad\w*)\s+(?:aux|des)\s+options\b|\btrading\s+options\b|\bhedge\s+funds?\s+(?:strateg\w*|tricks?|tips?|secrets?)\b|\b(?:AI|IA)\s+hedge\s+funds?\b|"
    r"\bportefeuilles?\s+d'actions\b|\bRobinhood\b|\bBinance\b|\bCoinbase\b|\beToro\b|"
    r"\b(?:invest\w*|achet\w*|placements?|revenus?|grâce\s+à|dans|via)\s+(?:l'\s*)?immobilier\s+locatif\b|"
    r"\breal[- ]estate\s+invest\w*|\binvest\w*\s+(?:in|dans)\s+(?:real\s+estate|l'immobilier)\b|"
    r"\b(?:buy|buys|bought|buying|achet\w*)\s+(?:des\s+actions\s+)?(?:Nvidia|Tesla|Palantir|AMD|bitcoins?|ethereum)\b|"
    r"\binvest\w*\s+(?:en\s+bourse|dans\s+(?:des|les)\s+(?:actions|cryptos?|bitcoins?)|in\s+(?:stocks|shares|crypto\w*|"
    r"bitcoin|the\s+stock\s+market))\b|\bplacements?\s+financiers?\b|"
    r"\bmis(?:ant|é|ée|er)\s+sur\s+(?:les\s+|des\s+|le\s+)?(?:meme\s?coins?|cryptos?|actions|bitcoins?)\b")


# Le marché quitté ou écarté : « depuis qu'il a quitté le trading », « after giving up crypto », « without
# trading or crypto », « sans crypto ni trading », « ex-trader ». L'argent vient alors de l'IA.
_MARKET_EXIT_RE = re.compile(
    r"(?i)(?:\b(?:sans|ni|without|no|not|never|nor|quit\w*|quitt\w*|left|leaving|gave\s+up|giving\s+up|give\s+up|"
    r"abandon\w*|lâch\w*|former|ancien\w*|instead\s+of|plutôt\s+que|au\s+lieu\s+d[eu']?)\s+"
    r"(?:(?:le|la|les|l'|du|de|des|d'|the|a|an|his|her|their|son|sa|ses|leur|leurs|or|ou|ni|nor|and|et|trading|"
    r"crypto\w*|bourse|stocks?|forex)\s*){0,3}|\bex-)$")


def _market_story(text: str) -> bool:
    """Vrai si ce texte parle de gagner sur les marchés (trading, bourse, crypto, placements)."""
    for m in _PILLAR_MARKET_RE.finditer(text):
        if not _MARKET_EXIT_RE.search(text[max(0, m.start() - 60):m.start()]):
            return True
    return False


def _pillar_in(text: str) -> bool:
    """Vrai si ce texte (un titre, ou le début d'un résumé) raconte le second pilier."""
    text = (text or "").replace("’", "'")
    if _market_story(text):
        return False
    if _PILLAR_HOWTO_RE.search(text) and not _HOWTO_VETO_RE.search(text):
        return True
    return bool(_PILLAR_STORY_RE.search(text)) and not _PILLAR_TROUBLE_RE.search(text)


def is_pillar(item: NewsItem) -> bool:
    """Vrai si l'actu raconte le second pilier (argent ou audience gagnés avec l'IA, mode d'emploi)."""
    title = getattr(item, "title", "") or ""
    lead = (getattr(item, "summary", "") or "")[:300]
    # Le titre et le résumé à part : un mot du titre ne se combine pas avec un mot du résumé
    # (« here's how » dans le titre, « AI » dans le résumé).
    return any(_pillar_in(part) for part in (title, lead))


# Le nom d'un produit, majuscules respectées : des mots qui commencent par une majuscule (ou
# « iPhone »), dont un numéro de modèle (« S26 », « M5 », « 27P2A », « Pixel 10 ») qui n'est ni une
# année ni « Covid-19 » (« COVID-19 », « H5N1 » : la casse ne compte pas).
_PRODUCT_WORD = r"(?:[A-Z][\w+-]*|i[A-Z][\w+-]*|\d[\w+-]*)"
_PRODUCT_MODEL = r"(?!(?:19|20)\d\d\b)(?!(?i:covid|h5n\d))(?:[A-Z][A-Za-z+-]*\d[\w+-]*|i[A-Z][A-Za-z+-]*\d[\w+-]*|\d[\w+-]*)"
_PRODUCT_NAME = (r"(?-i:(?:" + _PRODUCT_WORD + r"\s+){0,6}" + _PRODUCT_MODEL + r"(?:\s+" + _PRODUCT_WORD +
                 r"){0,4})")
# Bons plans, guides d'achat, tests de produits : pas des histoires à raconter. Bloqués quand
# le TITRE le dit clairement ; « deal » tout court (un accord : « Disney signs $1 billion deal
# with OpenAI »), « goes on sale » (un lancement), « cheapest », « could save 34,000 lives »
# ne sont PAS des bons plans.
_SHOPPING_BLOCK_RE = re.compile(
    r"(?:\b(?:black friday|cyber monday|prime day|deal of the day|best [\w' -]{2,40} deals|"
    r"coupons?|promo codes?|discount codes?|buying guide|gift guide|how to choose|best [\w' -]{2,40} of 20\d\d|"
    r"lowest price|good price|price drops?|our (?:favou?rite|top) picks?)\b|"
    r"\breviews?:|\d+ ?% off\b|\bpercent off\b|\$\d+ off\b|\bsave [$£€]\d+|"
    # Les bons plans des flux français. Seulement des formules sans ambiguïté : un prix (« à moins
    # de 6 000 € », « passe à 25 € par mois »), un pourcentage (« 10-20 % des emplois »), « le test : »
    # ou « le bon plan pour… » sont de vraies histoires. \s : les titres français mettent une espace
    # insécable devant les deux-points.
    r"\b(?:codes?\s+promo|en\s+promo(?:tion)?|prix\s+cass\w+|meilleur\s+prix|soldes|french\s+days|"
    r"guide\s+d['’]achat|notre\s+sélection|notre\s+(?:avis|test)\s+complet|bons\s+plans)\b|"
    r"^\s*bons?\s+plans?\b|\bbons?\s+plans?\s*:|"
    # Test d'un produit : le titre COMMENCE par « Test », puis seulement le nom d'un produit avec son
    # numéro de modèle jusqu'aux deux-points ou à la fin (« Test du Pixel 10 Pro : … », « Test Samsung
    # Galaxy S26 Ultra : … », « Test de l'iPhone 17 » ; après « Test : », un produit suffit : « TEST :
    # Pixel 10 », « Test : le Galaxy Z Fold 8 est-il… »), ou des mots d'avis (« notre avis »,
    # « verdict », « faut-il craquer ? », « on a essayé »). Un mot en minuscules (un verbe, « réussi »,
    # « sur … », « robotaxi »), une année ou « de Turing » : c'est une actu (« Test du robotaxi de Tesla
    # en 2026 : … », « Test de Turing réussi par GPT-5 : … »).
    r"^\s*test\s*:\s*(?:(?:le|la|les|l['’])\s*)?" + _PRODUCT_NAME + r"(?![\w+-])|"
    r"^\s*test\s+(?:du|des|de\s+la|de\s+l['’]|de|d['’])\s*(?!Turing\b)" + _PRODUCT_NAME +
    r"\s*(?::|[–—-]\s|$)|"
    # « Test X » tout court : seulement avec l'espace française avant les deux-points (« Test Xiaomi 15T
    # Pro : … ») ; « Test Flight 12: SpaceX… », « Test Pilot 2 - Boeing… » sont des actus.
    r"^\s*test\s+(?!Turing\b)" + _PRODUCT_NAME + r"\s+:|"
    r"^\s*test\b.{0,160}?\b(?:notre\s+avis|avis\s+complet|(?:notre|le)\s+verdict|faut-il\s+l['’]acheter|"
    r"vaut-il|craquer|on\s+a\s+(?:essayé|testé))\b|"
    # Une remise : « -30 % sur… », « -30 % chez… », « 30 % de remise » (jamais « 10-20 % »).
    r"^\s*[-−]\s?\d+\s?%|(?<![\d.,])[-−]\s?\d+(?:[.,]\d+)?\s?%\s+(?:sur|chez)\b|\b\d+\s?%\s+de\s+remise\b|"
    # « 30 % de réduction sur les AirPods » : en début de titre, ou devant un produit, une marque ou
    # un magasin (« sur les TV », « sur le Galaxy », « chez Amazon »). Jamais devant une facture, une
    # consommation, des émissions ou des coûts (« L'IA permet 30 % de réduction sur la facture
    # d'électricité »), ni « une réduction de 30 % des émissions ».
    r"^\s*(?:jusqu['’]à\s+)?[-−]?\s?\d+(?:[.,]\d+)?\s?%\s+de\s+réduction\b(?!\s+(?:sur|de|des|du)\s+"
    r"(?:(?:la|les|le|vos|votre|leurs?|ses|sa|son)\s+|l['’])?(?:factures?|consommations?|émissions|coûts?|"
    r"énergie|prix\s+de\s+l['’]électricité|dépenses?|délais|pertes|déchets)\b)|"
    r"\b\d+(?:[.,]\d+)?\s?%\s+de\s+réduction\s+(?:chez\s+\w|sur\s+(?:(?:les?|la|des|ce|cet|cette|ces|vos|votre|"
    r"un|une)\s+|l['’])?(?:(?-i:(?:[A-Z]|i[A-Z])[\w+-]*)|(?:smartphones?|téléphones?|ordinateurs?|PC|écouteurs|"
    r"casques?|montres?|aspirateurs?|téléviseurs?|consoles?|tablettes?|abonnements?|forfaits?)\b)"
    # pas une aide publique : « 30 % de réduction sur les abonnements de transport »
    r"(?!\s+(?:de|d['’]|aux?)\s*(?:transports?|trains?|bus|métro|vélos?|TER|TGV|Navigo)\b))|"
    # « Les TV Samsung jusqu'à -50 % » en fin de titre (« ! », « . » ou « ) » permis après), jamais
    # après une baisse (« La consommation baisse jusqu'à -50 % », « L'IA réduit la facture… », « La
    # facture réduite… », « Les émissions chutent… », « Ce frigo consomme… »).
    r"^(?![^\n]*\b(?:baiss\w*|réduit\w*|réduis\w*|réduire|réduction\s+de|consomm\w*|chut\w*|émissions|"
    r"factur\w*)\b)[^\n]*?"
    r"\bjusqu['’]à\s+[-−]\s?\d+(?:[.,]\d+)?\s?%[\s!.)]*$|"
    # Une baisse de prix : « passent de 279 à 199 € chez Amazon », « tombe de 499 à 349 € » (une
    # hausse, « passe de 17,99 à 26,99 € », est écartée par _deal_hit).
    r"\b(?:tombe|tombent|chute|chutent)\s+de\s+\d[\d\s.,]*(?:€\s*)?à\s+\d[\d\s.,]*€|"
    r"\b(?:passe|passent)\s+de\s+\d[\d\s.,]*(?:€\s*)?à\s+\d[\d\s.,]*€\s+chez\b)", re.I)
# Un prix écrit à la française : « 699 », « 1 099 », « 1.299 », « 489,99 ».
_PRICE = r"(?:\d{1,3}(?:[\s.]\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
# Un prix barré : le nouveau prix, puis « au lieu de » l'ancien.
_WAS_PRICE = _PRICE + r"\s*€\s*\(?\s*au\s+lieu\s+de\s+" + _PRICE + r"\s*€"
# Un prix entier : pas la fin d'un autre nombre (« 000 » de « 20 000 »), mais « S26 699 € » oui.
_WHOLE_PRICE = r"(?<![\w.,])(?<!(?<!\w)\d\s)(?<!(?<!\w)\d\d\s)(?<!(?<!\w)\d\d\d\s)"
# … qui ne suit pas un coût (« coûte », « pour », « détecté », « fabriqué », « revient »).
_NOT_A_COST = (r"(?<!coûte\s)(?<!coute\s)(?<!coûtent\s)(?<!coûtera\s)(?<!coûtait\s)(?<!pour\s)(?<!détecté\s)"
               r"(?<!détectée\s)(?<!fabriqué\s)(?<!fabriquée\s)(?<!revient\s)")
# Freinés seulement (titre ou début du résumé).
_SHOPPING_RE = re.compile(_SHOPPING_BLOCK_RE.pattern + r"|\bsave \d+ ?(?:%|percent\b)|\b(?:deals (?:on|for)|"
                          r"discount(?:s|ed)?|price (?:cut|hike)s?|"
                          r"save \$\d+|worth (?:buying|it)|hands[- ]on)\b|"
                          # … et en français : un comparatif, un prix réduit, un prix qui tombe.
                          r"\b(?:comparatif|à\s+prix\s+(?:réduit|mini))\b|"
                          r"\b(?:tombe|tombent|chute|chutent)\s+à\s+\d[\d\s.,]*€|"
                          # « Les prix des AirPods baissent jusqu'à -40 % » : le prix d'un produit.
                          r"\bprix\s+(?:des?|du|de\s+la|de\s+l['’])\s*(?:(?-i:(?:[A-Z]|i[A-Z])[\w+-]*)|smartphones?|"
                          r"téléphones?|ordinateurs?|PC|écouteurs|casques?|montres?|aspirateurs?|téléviseurs?|TV|"
                          r"consoles?|tablettes?)[^\n]{0,40}?\bbaiss\w*\s+jusqu['’]à\s+[-−]?\s?\d+(?:[.,]\d+)?\s?%|"
                          # « à 699 € au lieu de 899 € », « : 699 € (au lieu de 899 €) », en début de titre,
                          # ou avec un magasin, une promo, des soldes (seulement une baisse : voir
                          # _deal_hit). Jamais une économie racontée par l'actu : « Ce robot coûte 20 000 €
                          # au lieu de 100 000 € », « détecté pour 50 € au lieu de 500 € ».
                          r"(?:^\s*|(?<!revient\s)(?<!reviendra\s)\bà\s+|:\s*)" + _WAS_PRICE + r"|"
                          r"^(?=[^\n]*?\b(?:chez|amazon|fnac|cdiscount|boulanger|darty|promos?|promotions?|soldes|"
                          r"black\s+friday|prix\s+cass\w+)\b)[^\n]*?" + _WHOLE_PRICE + _NOT_A_COST + _WAS_PRICE, re.I)
# Un prix qui change : « passe de 279 à 199 € » (l'ancien, puis le nouveau) ; « (à) 699 € (au lieu
# de 899 €) » (le nouveau, puis l'ancien).
_PRICE_MOVE_RE = re.compile(r"\b(?:passe|passent|tombe|tombent|chute|chutent)\s+de\s+(\d[\d\s.,]*?)\s*(?:€\s*)?"
                            r"à\s+(\d[\d\s.,]*?)\s*€", re.I)
_WAS_PRICE_RE = re.compile(r"(?<![\w.,])(" + _PRICE + r")\s*€\s*\(?\s*au\s+lieu\s+de\s+(" + _PRICE + r")\s*€", re.I)


def _price(text: str) -> float | None:
    """« 1 299 » → 1299 ; « 17,99 » → 17.99 ; « 1.299 » → 1299."""
    raw = re.sub(r"\s", "", text or "").strip(".,")
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", raw):
        raw = raw.replace(".", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _price_goes_up(fragment: str) -> bool:
    """Vrai si le passage parle d'un prix qui MONTE (ou ne bouge pas) : une actu, pas un bon plan."""
    m = _PRICE_MOVE_RE.search(fragment)
    if m:
        was, now = _price(m.group(1)), _price(m.group(2))
    else:
        m = _WAS_PRICE_RE.search(fragment)
        if not m:
            return False
        now, was = _price(m.group(1)), _price(m.group(2))
    return now is not None and was is not None and now >= was


def _deal_hit(rx: re.Pattern, text: str) -> str | None:
    """Le premier passage de bon plan trouvé par `rx`, sans les prix qui montent."""
    for m in rx.finditer(text or ""):
        if not _price_goes_up(m.group(0)):
            return m.group(0)
    return None


def _deal_in_title(title: str) -> str | None:
    """Ce qui fait d'un TITRE un bon plan à jeter (code promo, remise, test de produit), ou None."""
    return _deal_hit(_SHOPPING_BLOCK_RE, title)
# Hors ligne éditoriale du compte (guerres, armement) : jamais montré à Claude.
_MILITARY_RE = filters.MILITARY_RE
WOW_BOOST = 1.6
INSIDER_PENALTY = 0.45
INSIDER_SUMMARY_PENALTY = 0.7     # mot d'initiés seulement dans le résumé : frein léger
SHOPPING_PENALTY = 0.3



# Le quotidien des gens en France (compte en français, 21/12/2026) : le téléphone, internet, les
# réseaux sociaux, la banque, les achats, les arnaques, les jeux, la voiture, les services publics en
# ligne, les prix, les transports, l'école, les règles qui changent. Deux usages, pour les flux en français seulement ("lang": "fr") : le filtre des flux
# généralistes ("filter": "quotidien") et un coup de pouce au classement (audience_factor), qui ne
# connaissait presque que des mots anglais : aucun titre français n'arrivait dans les vingt premiers.
_QUOTIDIEN_RE = re.compile(r"(?<![\w-])(?:" + "|".join([
    r"IA", r"intelligences? artificielles?", r"ChatGPT", r"Gemini", r"Copilot", r"Siri", r"Alexa", r"deepfakes?",
    r"robots?", r"drones?", r"humanoïdes?", r"voitures? (?:électriques?|autonomes?|sans chauffeur|connectées?)",
    r"taxis? (?:autonomes?|sans chauffeur|volants?)", r"Tesla", r"bornes? de recharge", r"Waze", r"GPS",
    r"trottinettes?", r"vélos? électriques?", r"permis de conduire", r"contrôle technique",
    r"téléphones?", r"smartphones?", r"iPhones?", r"Android", r"Samsung", r"Apple", r"Google", r"applis?",
    r"application mobile", r"internet", r"wi-?fi", r"fibre", r"box internet", r"forfaits? (?:mobiles?|téléphon\w+)",
    r"opérateurs?", r"SFR", r"Bouygues", r"SMS", r"e-?mails?", r"courriels?", r"démarchage", r"messageries?",
    r"WhatsApp", r"Instagram", r"TikTok", r"Snapchat", r"Facebook", r"YouTube", r"Netflix", r"Disney\+", r"Spotify",
    r"Deezer", r"Twitch", r"réseaux? sociaux?", r"réseau social", r"streaming", r"abonnements?", r"télé(?:viseurs?|s)?",
    r"TNT", r"jeux? vidéo", r"GTA", r"Fortnite", r"Pokémon", r"Nintendo", r"PlayStation", r"Xbox", r"Minecraft", r"Roblox",
    r"consoles?", r"banques?", r"bancaires?", r"virements?", r"paiements?", r"sans contact", r"distributeurs? de billets",
    r"nouveaux billets", r"faux (?:conseillers?|sites?|SMS|appels?|e-?mails?)", r"arnaques?", r"arnaqués?", r"escrocs?",
    r"escroqueries?", r"fraudes?", r"piratages?", r"piratée?s?", r"pirates? informatiques?", r"hackers?", r"cyberattaques?",
    r"fuites? de données", r"données (?:personnelles|volées|bancaires)", r"mots? de passe", r"hameçonnage", r"phishing",
    r"impôts en ligne", r"impots\.gouv", r"Ameli", r"Assurance[- ]maladie", r"[Cc]artes? [Vv]itales?", r"Doctolib",
    r"France Travail", r"France Identité", r"identité numérique", r"Mon espace santé", r"Pronote", r"Parcoursup",
    r"SNCF", r"RATP", r"Navigo", r"colis", r"La Poste", r"Amazon", r"Leboncoin", r"Vinted", r"Temu", r"Shein",
    r"commerces? en ligne", r"achats? en ligne", r"soldes", r"factures?", r"EDF", r"Linky", r"panneaux solaires",
    r"pompes? à chaleur", r"lunettes connectées", r"montres? connectées?", r"objets? connectés?", r"vidéosurveillance",
    r"caméras?", r"écrans", r"télétravail", r"satellites?", r"fusées?", r"Starlink", r"SpaceX", r"applications?",
    # La vie pratique : ce que les grands comptes d'actu français racontent et que tout le monde partage
    # (relevé du 21/12/2026 : une taxe sur les vols, les soldes prolongés d'une semaine).
    r"prix", r"tarifs?", r"taxes?", r"pouvoir d['’]achat", r"inflation", r"moins cher", r"plus cher", r"gratuite?s?",
    r"essence", r"carburants?", r"péages?", r"autoroutes?", r"radars?", r"stationnement", r"parkings?", r"amendes?",
    r"contraventions?", r"automobilistes?", r"conducteurs?", r"voitures?", r"passages? à niveau",
    r"trains?", r"TGV", r"TER", r"Ouigo", r"avions?", r"aéroports?", r"vols (?:annulés?|secs?|vers|au départ|pour)",
    r"bagages?", r"métro", r"tramways?", r"supermarchés?", r"courses", r"Leclerc", r"Carrefour", r"Lidl", r"Fnac",
    r"rappels? de (?:produits?|véhicules?|voitures?)", r"rappelée?s? (?:en urgence|dans toute la France)", r"cadeaux?",
    r"jouets?", r"colis", r"cantines?", r"écoles?", r"collèges?", r"lycées?", r"élèves?", r"vacances(?: scolaires)?",
    r"calendrier scolaire", r"médicaments?", r"pharmacies?", r"ordonnances?", r"téléconsultations?", r"rembours\w+",
    r"gaz", r"électricité", r"chauffage", r"coupures? (?:de courant|d['’]électricité|d['’]eau)", r"pannes?",
    r"loyers?", r"logements?", r"locataires?", r"propriétaires?", r"Airbnb", r"salaires?", r"SMIC", r"retraites?",
    r"congés", r"jours? fériés?", r"chômage", r"impôts?", r"timbres?", r"passeports?", r"cartes? d['’]identité",
    r"permis", r"neige", r"verglas", r"canicules?", r"super Lune", r"éclipses?", r"aurores? boréales?",
    r"étoiles? filantes?", r"1er (?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|"
    r"décembre)", r"ce qui change", r"va changer", r"vont changer", r"interdite?s?", r"obligatoires?",
    r"record du monde", r"du jamais[- ]vu", r"insolite",
]) + r")(?![\w-])", re.I)
# Une promo déguisée en actu, dans les flux français : classée en bas de liste, jamais écartée (la
# rédaction en chef les refuse d'elle-même ; ici, elles prennent la place des vraies histoires).
_PROMO_FR_RE = re.compile(
    r"\d\s?(?:€|euros?) (?:de (?:remise|réduction|rabais|moins)|d['’]économies)|"
    r"\b(?:chute|passe|tombe|descend|dégringole|s['’]effondre|proposée?s?|affichée?s?|vendue?s?) "
    r"(?:à|sous|pour)(?: moins de| seulement| la barre des| les| à peine)* ?\d[\d\s,.]*(?:€|euros?)|"
    r"\bà moins de \d[\d\s,.]*(?:€|euros?)|\bà prix (?:cassé|mini|réduit|sacrifié|fou)|\bbons? plans?\b|\bpromos?\b|"
    r"\b(?:Black Friday|Cyber Monday|French Days)\b|\bcode promo\b|\bpépite\b.{0,40}\b(?:du jour|à)\b|\bvite !",
    re.I)
PROMO_FR_PENALTY = 0.3


def _wow(text: str, french: bool) -> bool:
    """Un mot qui intrigue ; pour le compte en français, aussi une histoire du second pilier."""
    return bool(_WOW_RE.search(text) or (french and _pillar_in(text)))


def audience_factor(item: NewsItem, french: bool | None = None) -> float:
    """> 1 : de quoi intriguer tout le monde ; < 1 : actu d'initiés ou bon plan ; 1 : entre les deux.

    Le TITRE décide quand il dit quelque chose (un mot qui intrigue : ×1,6 ; un mot
    d'initiés : ×0,45 ; les deux : neutre). S'il ne dit rien, le début du résumé décide,
    plus doucement : un mot d'initiés au détour d'une phrase ne condamne pas une belle
    histoire.

    `french` : le compte publie en français (par défaut, ce qu'a dit filters.configure). Seul ce
    compte donne le coup de pouce aux histoires du second pilier (PILLAR_RE), sources anglaises
    comprises ; le compte en anglais garde les scores d'avant le travail en français."""
    if french is None:
        french = filters.french_account()
    title = (getattr(item, "title", "") or "").replace("’", "'")
    lead = (getattr(item, "summary", "") or "")[:300].replace("’", "'")
    ici = french and getattr(item, "lang", "") == "fr"      # un titre français, sur le compte en français
    wow_t, ins_t = _wow(title, french) or (ici and bool(_QUOTIDIEN_RE.search(title))), bool(_INSIDER_RE.search(title))
    if wow_t or ins_t:
        factor = 1.0 if (wow_t and ins_t) else (WOW_BOOST if wow_t else INSIDER_PENALTY)
    else:
        wow_s, ins_s = _wow(lead, french), bool(_INSIDER_RE.search(lead))
        factor = 1.0 if wow_s == ins_s else (WOW_BOOST if wow_s else INSIDER_SUMMARY_PENALTY)
    if _deal_hit(_SHOPPING_RE, f"{title} {lead}"):
        factor *= SHOPPING_PENALTY
    if ici and _PROMO_FR_RE.search(title):
        factor *= PROMO_FR_PENALTY
    return factor


def topic_filter(feed: dict):
    """Filtre d'un flux généraliste (settings.json : "filter": "ai", "tech" ou "quotidien"), ou None."""
    name = str(feed.get("filter") or "").strip().lower()
    if name == "ai":
        return lambda text: bool(_AI_TOPIC_RE.search(text))
    if name == "tech":
        return lambda text: bool(_TECH_TOPIC_RE.search(text) or _AI_TOPIC_RE.search(text))
    if name == "quotidien":         # journaux généralistes en français
        return lambda text: bool(_QUOTIDIEN_RE.search(text))
    return None


_BOILERPLATE_RES = (
    # WordPress : « The post X appeared first on Y. »
    re.compile(r"\s*The post (?:(?!The post ).){1,300}? appeared first on .{1,150}?$", re.S),
    # … et en français : « L'article X est apparu en premier sur Y. »
    re.compile(r"\s*L['’]article (?:(?!L['’]article ).){1,300}? est apparu en premier sur .{1,150}?$", re.S),
    re.compile(r"(?:\s*(?:\[\s*(?:…|\.\.\.)\s*\]|…|\.\.\.)\s*|(?<=[.!?»”])\s+|^)(?:continue reading|read more|keep reading|"
               r"read the full (?:story|article|post)|lire la suite|lire l['’]article)\b[^.]{0,80}\.?\s*$", re.I),
    # Signature en fin de résumé (« … stories are written, fact-checked, and edited by humans, never
    # generated by AI. Don't miss a story, subscribe here. ») : sans rapport avec l'actu, et ses mots
    # (« AI », « humans ») faussent les filtres.
    re.compile(r"\s*\S+ (?:stories|articles) are written,? fact-checked,? and edited by humans.{0,160}$",
               re.I | re.S),
    re.compile(r"\s*Don.t miss a story,? subscribe here\.?\s*$", re.I),
)


# ---------------------------------------------------------------------------
# Texte
# ---------------------------------------------------------------------------
class _TextExtractor(HTMLParser):
    BLOCK = {"p", "br", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "td", "th",
             "blockquote", "pre", "section", "article", "figure", "figcaption", "table", "hr", "header",
             "footer"}
    SKIP = {"script", "style", "noscript", "iframe", "svg", "object", "template"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self.SKIP:
            self._skip += 1
        elif tag in self.BLOCK:
            self.parts.append(" ")

    def handle_startendtag(self, tag: str, attrs) -> None:
        if tag in self.BLOCK:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag in self.BLOCK:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


_ENTITY_RE = re.compile(r"&(?:#\d+|#x[0-9a-f]+|[a-z]{2,8});", re.I)
_TAG_RE = re.compile(r"</?[a-z][a-z0-9]*(?:\s[^<>]*)?/?>", re.I)
# Certains flux mettent la bio de l'auteur à la place du contenu de l'article.
_AUTHOR_BIO_RE = re.compile(
    r"^[A-Z][\w.'’-]+(?: [A-Z][\w.'’-]+){1,3} (?:is|was|has been|covers|writes|joined) [^.]{0,120}"
    r"\b(?:writer|editor|reporter|journalist|correspondent|contributor|columnist|producer|covering|"
    r"covers|writes about)\b", re.S)


def strip_html(raw: str | None) -> str:
    """HTML → texte brut sur une ligne (entités décodées, espaces normalisés)."""
    if not raw:
        return ""
    text = str(raw)
    if "<" in text or "&" in text:
        parser = _TextExtractor()
        try:
            parser.feed(text)
            parser.close()
            text = "".join(parser.parts)
        except Exception:  # HTML très cassé : on retombe sur une regex
            text = html.unescape(re.sub(r"<[^>]+>", " ", text))
        # Certains flux échappent deux fois (« &amp;#8217; »)
        if _ENTITY_RE.search(text):
            text = html.unescape(text)
        # … jusqu'aux balises (« &lt;p&gt; » échappé deux fois) : second passage.
        if _TAG_RE.search(text):
            text = html.unescape(_TAG_RE.sub(" ", text))
    text = text.replace(" ", " ").replace("​", "").replace("﻿", "")
    return re.sub(r"\s+", " ", text).strip()


def clean_summary(raw: str | None) -> str:
    text = strip_html(raw)
    for rx in _BOILERPLATE_RES:
        text = rx.sub("", text).strip()
    text = text.replace("[…]", "…").replace("[...]", "…")
    return text


def shorten(text: str, limit: int) -> str:
    """Coupe proprement à `limit` caractères (au dernier espace) avec « … »."""
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:max(1, limit - 1)]
    space = cut.rfind(" ")
    if space >= int(limit * 0.6):
        cut = cut[:space]
    return cut.rstrip(" ,;:-–—.") + "…"


def normalize_url(url: str | None) -> str:
    """Clé de dédoublonnage : https, sans www, sans utm_*, sans fragment, sans / final."""
    if not url:
        return ""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return url.strip().lower()
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if not host:
        return url.strip().lower()
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in ("ref", "ref_src", "source", "fbclid",
                                                                       "gclid", "mc_cid", "mc_eid")]
    path = parts.path.rstrip("/")
    return urlunsplit(("https", host, path, urlencode(query), ""))


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def _is_x_url(url: str) -> bool:
    host = _host(url)
    return any(host == h or host.endswith("." + h) for h in _X_HOSTS)


def _to_local(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(tz())
    now = now_local()
    if dt > now + FUTURE_TOLERANCE:
        # Date dans le futur (fuseau mal déclaré, article programmé) : on la ramène à maintenant
        return now
    return min(dt, now)


def parse_datetime(value: Any) -> datetime | None:
    """ISO 8601 (« …Z » compris) ou RFC 822 → datetime aware (heure locale)."""
    if not value:
        return None
    s = str(value).strip()
    dt: datetime | None = None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(s)
        except (TypeError, ValueError, IndexError):
            dt = None
    return _to_local(dt)


def _entry_datetime(entry: Any) -> datetime | None:
    # feedparser donne des struct_time déjà ramenés en UTC
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        t = entry.get(key)
        if t:
            try:
                return _to_local(datetime(*t[:6], tzinfo=timezone.utc))
            except (TypeError, ValueError):
                continue
    for key in ("published", "updated", "created"):
        dt = parse_datetime(entry.get(key))
        if dt:
            return dt
    return None


def _entry_link(entry: Any, base_url: str) -> str:
    link = entry.get("link") or ""
    if not link:
        for l in entry.get("links") or []:
            if l.get("href") and l.get("rel", "alternate") == "alternate":
                link = l["href"]
                break
    if not link:
        eid = str(entry.get("id") or "")
        if eid.startswith("http"):
            link = eid
    return urljoin(base_url, link.strip()) if link else ""


def _entry_summary(entry: Any) -> str:
    summary = clean_summary(entry.get("summary") or entry.get("description") or "")
    if _AUTHOR_BIO_RE.match(summary):
        summary = ""
    # Le texte de l'article, quand le flux le donne (« dc:content », « content:encoded »).
    raw_contents = [entry.get("dc_content")]
    raw_contents += [c.get("value") for c in (entry.get("content") or []) if isinstance(c, dict)]
    content = ""
    for raw in raw_contents:
        text = clean_summary(raw) if isinstance(raw, str) else ""
        if text and not _AUTHOR_BIO_RE.match(text):     # jamais la bio de l'auteur
            content = text
            break
    # Un résumé court (chapô d'une ligne, « Read more… », voire la légende d'une image) :
    # le début de l'article dit mieux de quoi ça parle, et donne au relecteur de quoi vérifier.
    if content and len(summary) < 120 and len(content) > len(summary):
        summary = content
    return shorten(summary, SUMMARY_MAX)


# ---------------------------------------------------------------------------
# Ligne éditoriale
# ---------------------------------------------------------------------------
def _hard_block_regex(term: str) -> re.Pattern:
    """Même mot-clé que filters.HARD_BLOCK, mais qui doit COMMENCER un mot
    (« died » ne doit pas toucher « studied », ni « killed » « skilled », ni
    « rip » « trip »). Un espace final dans le mot-clé = mot entier."""
    core = term.strip()
    right = r"(?![a-z0-9])" if term.endswith(" ") else ""
    return re.compile(r"(?<![a-z0-9])" + re.escape(core) + right, re.I)


_HARD_BLOCK_RES: tuple[tuple[str, re.Pattern], ...] = tuple(
    (str(t).strip(), _hard_block_regex(str(t))) for t in getattr(filters, "HARD_BLOCK", ()) if str(t).strip()
)


def hard_block_hit(text: str) -> str | None:
    """`filters.hard_blocked` sans ses faux positifs à l'intérieur d'un mot.
    Ne bloque jamais plus que `filters.hard_blocked` : on ne fait que confirmer
    ce qu'il a trouvé (les résumés d'actu font jusqu'à 600 caractères, « studied »,
    « skilled », « trip » ou « strip » y sont fréquents)."""
    hit = filters.hard_blocked(text)
    if not hit:
        return None
    if not _HARD_BLOCK_RES or filters.open_topics():
        return hit          # sujets ouverts : seule la liste « toujours » (suicide, violences sexuelles)
    for term, rx in _HARD_BLOCK_RES:
        if rx.search(text or ""):
            return term
    # Rien en anglais : c'est la liste française qui a trouvé (« mort », « procès », « séisme »).
    return hit


# ---------------------------------------------------------------------------
# Lecture des flux
# ---------------------------------------------------------------------------
def _declared_encoding(head: bytes) -> str | None:
    m = re.search(rb"""<\?xml[^>]*encoding=["']([A-Za-z0-9._-]+)["']""", head or b"")
    if not m:
        return None
    name = m.group(1).decode("ascii", "ignore")
    try:
        codecs.lookup(name)
    except LookupError:
        return None
    return name


# En-têtes « Accept » : un flux (RSS / Atom) ou une page web (texte d'un article).
FEED_ACCEPT = ("application/rss+xml, application/atom+xml, application/xml;q=0.9, "
               "application/json;q=0.9, text/xml;q=0.8, */*;q=0.5")
HTML_ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"



def default_http_get(url: str, accept: str = FEED_ACCEPT) -> tuple[int, str]:
    """GET simple d'un flux (ou, avec `accept=HTML_ACCEPT`, d'une page) : timeout 15 s,
    User-Agent de navigateur, 5 Mo et environ 40 s maximum (vérifié entre deux morceaux
    reçus). Les redirections sont suivies une à une (5 au plus) : jamais vers x.com /
    twitter.com (statut 0, texte vide).
    Sans charset dans l'en-tête, on lit la déclaration XML, sinon UTF-8 (requests
    supposerait ISO-8859-1 et abîmerait les accents)."""
    import time

    import requests

    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    deadline = time.monotonic() + HTTP_MAX_SECONDS
    for _hop in range(MAX_REDIRECTS + 1):
        if _is_x_url(url):
            log.info("Actu : lien qui mène sur X, pas lu (%s)", _host(url))
            return 0, ""
        with requests.get(url, timeout=HTTP_TIMEOUT, headers=headers, stream=True,
                          allow_redirects=False) as resp:
            location = resp.headers.get("Location") if resp.is_redirect else None
            if location:
                url = urljoin(url, location)
                continue
            status = resp.status_code
            chunks: list[bytes] = []
            size = 0
            for chunk in resp.iter_content(chunk_size=4096):
                if not chunk:
                    continue
                size += len(chunk)
                if size > MAX_FEED_BYTES:
                    log.warning("Actu : %s dépasse %d Mo, lecture tronquée", _host(url), MAX_FEED_BYTES // 2**20)
                    break
                chunks.append(chunk)
                if time.monotonic() > deadline:
                    log.warning("Actu : %s trop lent (> %d s), lecture tronquée", _host(url), HTTP_MAX_SECONDS)
                    break
            ctype = (resp.headers.get("Content-Type") or "").lower()
            header_encoding = resp.encoding if "charset=" in ctype else None
        break
    else:
        log.info("Actu : trop de redirections (%s)", _host(url))
        return 0, ""
    raw = b"".join(chunks)
    encoding = header_encoding or _declared_encoding(raw[:300]) or "utf-8"
    try:
        text = raw.decode(encoding, errors="replace")
    except LookupError:
        text = raw.decode("utf-8", errors="replace")
    return status, text


# ---------------------------------------------------------------------------
# Texte d'un article (pour les histoires que la rédaction a retenues)
# ---------------------------------------------------------------------------
ARTICLE_MAX_CHARS = 8000          # ce que Claude lit d'un article (les réserves sont souvent plus bas dans le texte)
ARTICLE_MIN_CHARS = 400           # en dessous, ce n'est pas un article (mur, page vide) : on garde le résumé du flux
_ARTICLE_NOISE_RE = re.compile(
    r"^(?:advertisement|sponsored|related:|read more\b|click here\b|sign up\b|subscribe\b|log in\b|sign in\b|"
    r"follow us\b|share this\b)|"
    r"\bcookies?\b.{0,80}\b(?:accept|consent|polic(?:y|ies)|settings|preferences)\b|"
    r"\bsign up (?:for|to) (?:our|the|a) (?:free )?(?:newsletter|daily|weekly|email)|"
    r"\bsubscribe (?:to|for) (?:our|the) |\bnewsletter\b.{0,40}\b(?:sign|subscri|inbox)|"
    r"\ball rights reserved\b|©|\bterms of (?:use|service)\b|\bprivacy policy\b|\bdownload the app\b|"
    r"\benable javascript\b|\byour inbox\b|\bstart (?:your|a) free trial\b|\bgift (?:this )?article\b|"
    r"\bunlimited access\b|\bad-free\b|\balready a subscriber\b|\bsupport (?:our|independent) journalism\b|"
    r"\bthis article (?:first |originally )?appeared\b|\ball products featured\b|\bwe may earn\b|"
    r"\baffiliate (?:links?|commissions?)\b|\bpreferred source\b|\bon google news\b", re.I)
# Bio d'auteur dans le corps d'un article : « Jane Doe is a senior reporter… », jamais une
# phrase de l'histoire (« Google DeepMind has been testing… covering 40 years »).
_BODY_BIO_RE = re.compile(
    r"^[A-Z][\w.'’-]+(?: [A-Z][\w.'’-]+){1,3} (?:is|was) (?:a|an|the) [^.]{0,80}\b(?:writer|editor|reporter|"
    r"journalist|correspondent|contributor|columnist|producer)\b")


# Blocs qui ne sont pas l'article lui-même, repérés à leur classe ou à leur id :
# « à lire aussi », bio de l'auteur, partage, commentaires, publicité…
_NOISE_BLOCK_RE = re.compile(
    r"(?:^|[\s_-])(?:related|recirc\w*|more-?(?:from|on|stories|articles|news)|read-?(?:more|next)|"
    r"recommend\w*|trending|popular|most-?read|newsletter|subscribe|signup|promo\w*|sponsor\w*|advert\w*|"
    r"author-?(?:bio|info|card|box|details)|bio|byline|comments?|share|sharing|social|tags?|breadcrumbs?|"
    r"sidebar|outbrain|taboola|teaser|carousel|jump-?link)(?:$|[\s_-])", re.I)
# Classes de rangement (WordPress : « tag-robots », « category-social-media »…) : elles
# décrivent l'article entier, pas un encart.
_TAXONOMY_CLASS_RE = re.compile(r"^(?:tag|tags|category|categories|topic|topics|post|type|format|status|"
                                r"has|no|with)-", re.I)
# Intertitre qui annonce la fin de l'article (la suite n'en fait plus partie).
_END_HEADING_RE = re.compile(
    r"^(?:related|more (?:on|from|stories|news)|read (?:more|next)|recommended|most (?:popular|read)|"
    r"you (?:may|might) also like|trending|latest (?:news|stories)|up next|keep reading|"
    # … et sur les sites français.
    r"[àa] lire (?:aussi|également)|lire (?:aussi|également)|sur le même sujet|dans la même rubrique|"
    r"les dernières actualités|articles similaires)\b", re.I)


def _noise_names(names: str) -> bool:
    return any(_NOISE_BLOCK_RE.search(tok) for tok in names.split() if not _TAXONOMY_CLASS_RE.match(tok))


class _ParagraphExtractor(HTMLParser):
    """Les paragraphes d'une page : texte des <p>, <li>, <h2>, <h3>, <blockquote>, hors
    menus, pieds de page, formulaires et scripts. Chaque paragraphe est noté avec le
    numéro de l'<article> qui le contient (0 = hors <article>), s'il s'agit d'un
    intertitre, et le nombre d'encarts « bruit » qui l'entourent (« à lire aussi », bio
    de l'auteur, partage… repérés à leur classe : comptés plutôt que sautés, car un site
    met parfois un de ces mots sur le bloc de l'article entier). Un intertitre
    « Related » / « More on… » arrête la lecture de cet article, une fois qu'il a assez
    de texte. Un court paragraphe fait surtout de liens est écarté (des titres d'autres
    articles). `h1_article` : l'<article> du premier <h1> (0 = hors <article>)."""
    BLOCKS = {"p", "li", "h2", "h3", "blockquote"}
    SKIP = {"script", "style", "noscript", "template", "nav", "header", "footer", "form", "aside", "button",
            "select", "svg", "figure", "figcaption", "iframe", "dialog"}
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source",
            "track", "wbr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paras: list[tuple[str, int, bool, int]] = []   # (texte, n° d'<article>, intertitre ?, encarts)
        self.h1_article: int | None = None
        self.h1_index: int | None = None           # nombre de paragraphes lus avant le premier <h1>
        self._stack: list[tuple[str, int]] = []   # (balise, 1 = zone ignorée, 2 = encart « bruit », 0 sinon)
        self._skip = 0
        self._noise = 0
        self._article = 0                          # profondeur dans <article>
        self._article_no = 0                       # numéro de l'<article> en cours
        self._chars: dict[int, int] = {}           # texte déjà lu par article
        self._ended: set[int] = set()              # articles dont la lecture est finie
        self._buf: list[str] | None = None
        self._buf_level = 0
        self._buf_noise = 0
        self._buf_tag = "p"
        self._links = 0                            # profondeur dans <a>
        self._link_chars = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self.VOID:
            if tag == "br" and self._buf is not None:
                self._buf.append(" ")
            return
        kind = 0
        if tag in self.SKIP:
            kind = 1
        elif tag not in ("html", "body", "main", "article"):
            names = " ".join(str(v) for k, v in attrs if k in ("class", "id") and v)
            if names and _noise_names(names):
                kind = 2
        self._stack.append((tag, kind))
        if kind == 1:
            self._skip += 1
        elif kind == 2:
            self._noise += 1
        if tag == "article" and kind != 1:
            if self._article == 0:
                self._article_no += 1
            self._article += 1
        if tag == "a":
            self._links += 1
        # Un <h1> dans l'en-tête (<header>, ignoré) d'un <article> compte : c'est son titre.
        if tag == "h1" and self.h1_article is None and (not self._skip or self._article):
            self.h1_article = self._article_no if self._article else 0
            self.h1_index = len(self.paras)
        if tag in self.BLOCKS and not self._skip:
            # Un nouveau bloc ferme le paragraphe en cours : </p> omis (permis en HTML5),
            # ou plusieurs <p> dans un <blockquote> / <li> (sinon les phrases se collent).
            if self._buf is not None:
                self._flush(self._buf_tag)
            self._buf = []
            self._buf_level = len(self._stack)
            self._buf_noise = self._noise
            self._buf_tag = tag
            self._link_chars = 0

    def handle_endtag(self, tag: str) -> None:
        if tag in self.VOID or all(t != tag for t, _ in self._stack):
            return
        while self._stack:
            t, kind = self._stack.pop()
            if kind == 1:
                self._skip = max(0, self._skip - 1)
            elif kind == 2:
                self._noise = max(0, self._noise - 1)
            if t == "article" and kind != 1:
                self._article = max(0, self._article - 1)
            if t == "a":
                self._links = max(0, self._links - 1)
            if self._buf is not None and len(self._stack) < self._buf_level:
                self._flush(self._buf_tag)
            if t == tag:
                break

    def handle_data(self, data: str) -> None:
        if self._buf is not None and not self._skip:
            self._buf.append(data)
            if self._links:
                self._link_chars += len(data.strip())

    def _flush(self, tag: str) -> None:
        text = re.sub(r"\s+", " ", "".join(self._buf or [])).strip()
        self._buf = None
        number = self._article_no if self._article else 0
        if not text or number in self._ended:
            return
        if tag in ("h2", "h3") and _END_HEADING_RE.match(text):
            # « More on… » : la suite n'est plus l'article — sauf tout en haut (un encart
            # glissé après deux lignes) : l'article n'a pas encore assez de texte.
            if self._chars.get(number, 0) >= ARTICLE_MIN_CHARS:
                self._ended.add(number)
            return
        if len(text) < 220 and self._link_chars > 0.6 * len(text):
            return                                 # surtout des liens : titres d'autres articles
        self._chars[number] = self._chars.get(number, 0) + len(text)
        self.paras.append((text, number, tag in ("h2", "h3"), self._buf_noise))

    def close(self) -> None:
        super().close()
        if self._buf is not None:
            self._flush(self._buf_tag)


def _story_number(parser: _ParagraphExtractor) -> int | None:
    """Où est l'histoire : le n° d'<article> (0 = hors <article>) du premier vrai
    paragraphe qui suit le titre <h1>. None sans <h1>."""
    if parser.h1_index is None:
        return None
    if parser.h1_article:                       # le titre est dans un <article> : c'est lui
        return parser.h1_article
    # Titre hors <article> : le texte qui le suit, même dans un bloc au nom trompeur
    # (« entry-content sharing-enabled »).
    for text, number, heading, noise in parser.paras[parser.h1_index:]:
        if noise <= 1 and not heading and len(text) >= 80:
            return number
    return None


def _story_paragraphs(paras: list[tuple[str, int, bool]], story: int | None) -> list[tuple[str, bool]]:
    """(texte, intertitre ?) de l'article lui-même, ou []. Celui qui suit le titre (<h1>)
    d'abord ; sinon le plus long entre le texte hors <article> et le premier <article>
    qui a assez de texte. Jamais un article plus bas dans la page (l'histoire suivante,
    chargée en défilant) parce que le premier était court, ni un mélange d'histoires."""
    by_number: dict[int, list[tuple[str, bool]]] = {}
    for text, number, heading in paras:
        by_number.setdefault(number, []).append((text, heading))

    def size(seq: list[tuple[str, bool]]) -> int:
        return sum(len(t) for t, _ in seq)

    if story is not None:                      # l'histoire du titre, ou rien (le résumé du flux reste)
        seq = by_number.get(story, [])
        return seq if size(seq) >= ARTICLE_MIN_CHARS else []
    first = next((by_number[n] for n in sorted(k for k in by_number if k)
                  if size(by_number[n]) >= ARTICLE_MIN_CHARS), [])
    candidates = [c for c in (by_number.get(0, []), first) if size(c) >= ARTICLE_MIN_CHARS]
    return max(candidates, key=size) if candidates else []


def article_text(page_html: str, max_chars: int = ARTICLE_MAX_CHARS) -> str:
    """Texte d'un article à partir du HTML de sa page : les vrais paragraphes, sans
    menus, bandeaux, bios d'auteur ni appels à s'abonner. "" si la page n'a pas
    l'air d'un article lisible (mur d'abonnement, contenu chargé après coup…)."""
    parser = _ParagraphExtractor()
    try:
        parser.feed(page_html or "")
        parser.close()
    except Exception:  # noqa: BLE001 — HTML très cassé
        return ""
    # D'abord sans aucun encart « bruit » ; si l'article était lui-même dans un bloc au nom
    # trompeur (« content-sidebar-wrap »), on admet ce bloc-là, jamais ceux qu'il contient.
    story = _story_number(parser)
    for tolerance in (0, 1):
        chosen = _story_paragraphs([(t, n, h) for t, n, h, noise in parser.paras if noise <= tolerance], story)
        cleaned: list[tuple[str, bool]] = []
        seen: set[str] = set()
        for text, heading in chosen:
            text = text.replace("\u00a0", " ").strip()
            if text in seen:
                continue
            # Une ligne courte n'est gardée que si c'est une vraie phrase (« Then it could take
            # it back afterwards. ») ; pas « Advertisement », « Image: Getty », un bouton.
            if len(text) < 40 and not (len(text.split()) >= 4 and text[-1] in ".!?…\"”'"):
                continue
            if len(text) < 220 and _ARTICLE_NOISE_RE.search(text):
                continue
            if _BODY_BIO_RE.match(text):
                continue
            seen.add(text)
            cleaned.append((text, heading))
        # Un vrai intertitre est suivi d'un paragraphe ; des titres qui s'enchaînent, ou un
        # titre en toute fin, ce sont les titres d'autres articles (« à lire aussi »).
        kept = [text for i, (text, heading) in enumerate(cleaned)
                if not heading or (i + 1 < len(cleaned) and not cleaned[i + 1][1])]
        if sum(len(t) for t in kept) < ARTICLE_MIN_CHARS:
            continue
        out: list[str] = []
        size = 0
        for text in kept:
            if size + len(text) > max_chars:
                if not out:
                    out.append(shorten(text, max_chars))
                break
            out.append(text)
            size += len(text) + 1
        return "\n".join(out)
    return ""


def fetch_article_text(url: str, http_get: HttpGet | None = None) -> str:
    """Lit la page d'une actu et rend le texte de l'article ("" si illisible, bloqué,
    ou si c'est un post X : on ne lit jamais x.com en HTTP). Ne lève jamais."""
    url = (url or "").strip()
    if not url.lower().startswith(("http://", "https://")) or _is_x_url(url):
        return ""
    try:
        status, page = http_get(url) if http_get is not None else default_http_get(url, accept=HTML_ACCEPT)
    except Exception as e:  # noqa: BLE001 — réseau, délai, encodage
        log.info("Article illisible (%s) : %s", type(e).__name__, _host(url))
        return ""
    if status != 200:
        log.info("Article illisible (HTTP %s) : %s", status, _host(url))
        return ""
    text = article_text(page)
    if not text:
        log.info("Article sans texte exploitable (mur, page chargée après coup ?) : %s", _host(url))
    return text


_XML_DECL_ENCODING_RE = re.compile(r"""^(\s*<\?xml[^>]*?\bencoding\s*=\s*["'])[^"']*(["'])""", re.I)


def _feed_stream(text: str) -> io.BytesIO:
    """Texte déjà décodé → flux d'octets UTF-8 pour feedparser.

    - On réécrit la déclaration XML en utf-8 : sinon feedparser re-décode
      selon l'ancienne (« ISO-8859-1 ») et abîme les accents.
    - On passe un flux, jamais une chaîne : feedparser irait télécharger une
      chaîne qui ressemble à une URL, ou ouvrir un fichier local."""
    t = (text or "").lstrip("﻿")
    t = _XML_DECL_ENCODING_RE.sub(r"\g<1>utf-8\g<2>", t, count=1)
    return io.BytesIO(t.encode("utf-8", errors="replace"))


def _feed_name(feed: dict) -> str:
    return str(feed.get("name") or _host(str(feed.get("url") or "")) or "flux")


def _is_hn(feed: dict) -> bool:
    return str(feed.get("type") or "").lower() == "hn" or "hn.algolia.com" in str(feed.get("url") or "")


def _feed_weight(feed: dict) -> float:
    default = DEFAULT_OFFICIAL_WEIGHT if feed.get("official") else DEFAULT_WEIGHT
    try:
        w = float(feed.get("weight", default))
    except (TypeError, ValueError):
        w = default
    if not math.isfinite(w):
        w = default
    return max(0.1, w)


def parse_rss(text: str, feed: dict) -> list[NewsItem]:
    """RSS 2.0 / Atom → NewsItem (sans score). Lève une exception si illisible."""
    import feedparser  # dépendance déclarée ; import local pour ne jamais casser l'import du module

    parsed = feedparser.parse(_feed_stream(text))
    entries = list(parsed.get("entries") or [])
    if not entries and parsed.get("bozo"):
        raise ValueError(f"flux illisible ({parsed.get('bozo_exception')})")
    name = _feed_name(feed)
    base = str(feed.get("url") or "")
    official = bool(feed.get("official"))
    keep = topic_filter(feed)
    items: list[NewsItem] = []
    undated = 0
    for entry in entries[:MAX_ENTRIES_PER_FEED]:
        title = shorten(strip_html(entry.get("title")), TITLE_MAX)
        url = _entry_link(entry, base)
        if not title or not url or not url.lower().startswith(("http://", "https://")):
            continue
        if keep and not keep(f"{title} {_entry_summary(entry)}"):
            continue        # flux généraliste : cet article n'est pas dans le thème du compte
        published = _entry_datetime(entry)
        if published is None:
            undated += 1
            if undated > UNDATED_PER_FEED:
                continue
        items.append(NewsItem(
            id=stable_id(normalize_url(url) or url),
            title=title,
            summary=_entry_summary(entry),
            url=url,
            source=name,
            published=published,
            official=official,
            kind="rss",
            lang=str(feed.get("lang") or "").strip().lower(),
        ))
    return items


def _int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def parse_hn(text: str, feed: dict) -> list[NewsItem]:
    """Réponse JSON de l'API Algolia de Hacker News → NewsItem IA/tech seulement."""
    data = json.loads(text)
    hits = data.get("hits") if isinstance(data, dict) else None
    if not isinstance(hits, list):
        raise ValueError("réponse Hacker News sans « hits »")
    name = _feed_name(feed)
    items: list[NewsItem] = []
    for h in hits:
        if not isinstance(h, dict):
            continue
        title = shorten(strip_html(h.get("title") or h.get("story_title") or ""), TITLE_MAX)
        oid = str(h.get("objectID") or h.get("story_id") or "").strip()
        url = str(h.get("url") or h.get("story_url") or "").strip()
        if not url and oid:
            url = f"https://news.ycombinator.com/item?id={oid}"
        if not title or not url:
            continue
        # Le nom de domaine compte (openai.com, nvidia.com…), mais pas son
        # extension : « .ai » n'en fait pas un sujet IA (typesafe.ai…).
        host = _host(url)
        host_core = host.rsplit(".", 1)[0] if "." in host else host
        if not _HN_RELEVANT_RE.search(f"{title} {host_core}"):
            continue
        points = _int(h.get("points"))
        comments = _int(h.get("num_comments"))
        published = None
        ts = h.get("created_at_i")
        if ts:
            try:
                published = _to_local(datetime.fromtimestamp(int(ts), tz=timezone.utc))
            except (TypeError, ValueError, OverflowError, OSError):
                published = None
        if published is None:
            published = parse_datetime(h.get("created_at"))
        story = clean_summary(h.get("story_text") or "")
        summary = story or f"Trending on Hacker News ({points} points, {comments} comments)."
        items.append(NewsItem(
            id=stable_id(normalize_url(url) or url),
            title=title,
            summary=shorten(summary, SUMMARY_MAX),
            url=url,
            source=name,
            published=published,
            official=bool(feed.get("official")),
            kind="hn",
            engagement=points,
        ))
    return items


# ---------------------------------------------------------------------------
# Score, dédoublonnage
# ---------------------------------------------------------------------------
def score_item(item: NewsItem, weight: float, now: datetime | None = None) -> float:
    now = now or now_local()
    if item.published is not None:
        age_h = max(0.0, (now - item.published).total_seconds() / 3600.0)
    else:
        age_h = UNDATED_AGE_HOURS
    freshness = 0.5 ** (age_h / HALF_LIFE_HOURS)
    engagement = 1.0 + math.log1p(max(0, int(item.engagement or 0))) / 3.0
    return round(freshness * max(0.1, float(weight)) * engagement, 6)


def appeal_of(item: NewsItem, weight: float, french: bool | None = None, factor: float | None = None) -> float:
    """L'intérêt d'une actu SANS la fraîcheur : poids du flux × engagement × public visé.
    Sert à classer les histoires des derniers jours (« le futur arrive », threads).
    `factor` : le facteur de public, s'il est déjà calculé."""
    engagement = 1.0 + math.log1p(max(0, int(item.engagement or 0))) / 3.0
    if factor is None:
        factor = audience_factor(item, french)
    return round(max(0.1, float(weight)) * engagement * factor, 6)


def _words(text: str) -> set[str]:
    # Même découpage que filters.is_too_similar
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def titles_similar(a: str, b: str) -> bool:
    """Recouvrement de mots ≥ 80 % (dans un sens ou dans l'autre)."""
    thr = DUP_TITLE_THRESHOLD - 1e-9  # is_too_similar compare avec « > »
    return filters.is_too_similar(a, [b], thr) or filters.is_too_similar(b, [a], thr)


def dedupe(items: list[NewsItem]) -> list[NewsItem]:
    """Garde le meilleur score par URL / par titre quasi identique (tri par score)."""
    ordered = sorted(items, key=lambda i: i.score, reverse=True)
    out: list[tuple[NewsItem, set[str]]] = []
    seen: set[str] = set()
    for it in ordered:
        key = normalize_url(it.url)
        if key and key in seen:
            continue
        words = _words(it.title)
        # Pré-filtre : sous 3 mots communs, is_too_similar ne peut pas conclure
        # au doublon (il exige ≥ 3 mots et ≥ 80 % de recouvrement).
        if any(len(words & w) >= 3 and titles_similar(it.title, k.title) for k, w in out):
            continue
        out.append((it, words))
        if key:
            seen.add(key)
    return [it for it, _ in out]


# ---------------------------------------------------------------------------
# Sélection pour un type de post
# ---------------------------------------------------------------------------
def _diverse(items: list[NewsItem], n: int, per_source: int, max_official: int | None = None, *,
             counts: dict[str, int] | None = None, fill: bool = True) -> list[NewsItem]:
    """Les `n` premiers de `items` (déjà classés), en limitant chaque source à
    `per_source` titres et les blogs officiels d'entreprises à `max_official` en tout
    (puis complète si ça ne suffit pas, sauf `fill=False`). L'ordre de `items` est
    conservé. `counts` : titres déjà pris par source (mis à jour)."""
    picked: list[NewsItem] = []
    counts = counts if counts is not None else {}
    official = 0
    for it in items:
        if len(picked) >= n:
            break
        src = (it.source or "").lower()
        if counts.get(src, 0) >= per_source:
            continue
        if max_official is not None and it.official and official >= max_official:
            continue
        counts[src] = counts.get(src, 0) + 1
        official += 1 if it.official else 0
        picked.append(it)
    if fill and len(picked) < n:
        chosen = {id(p) for p in picked}
        for it in items:
            if len(picked) >= n:
                break
            if id(it) not in chosen:
                picked.append(it)
        rank = {id(it): i for i, it in enumerate(items)}
        picked.sort(key=lambda i: rank[id(i)])
    return picked


def _slow_rank(item: NewsItem, now: datetime, half_life_h: float | None) -> float:
    """Classement des histoires des derniers jours : l'intérêt (`appeal`), avec une
    fraîcheur lente (`half_life_h`) ou sans fraîcheur du tout (None)."""
    base = float(getattr(item, "appeal", 0.0) or 0.0)
    if base <= 0:
        return float(item.score or 0.0)      # actu construite sans NewsHub : le score tel quel
    if half_life_h is None:
        return base
    if item.published is not None:
        age_h = max(0.0, (now - item.published).total_seconds() / 3600.0)
    else:
        age_h = UNDATED_AGE_HOURS
    return base * 0.5 ** (age_h / half_life_h)


def top_for(kind: str, items: list[NewsItem], n: int = 15, french: bool | None = None) -> list[NewsItem]:
    """Les actus proposées à la rédaction en chef (Claude) pour un type de contenu (voir `_ranked`).

    Compte en français (`french`, par défaut ce qu'a dit filters.configure) : les titres des flux
    français d'abord, FRENCH_SHARE de la liste, puis les autres. Classés ensemble, les titres
    français n'arrivaient jamais dans les vingt premiers, et le compte racontait des histoires
    américaines à des gens qui vivent en France (21/12/2026)."""
    if n <= 0 or not items:
        return []
    if french is None:
        french = filters.french_account()
    here = [i for i in items if getattr(i, "lang", "") == "fr"] if french else []
    if not here:
        return _ranked(kind, items, n)
    abroad = [i for i in items if getattr(i, "lang", "") != "fr"]
    first = _ranked(kind, here, max(1, round(n * FRENCH_SHARE)))
    rest = _ranked(kind, abroad, n - len(first))
    if len(first) + len(rest) < n:          # pas assez d'actus étrangères : la place revient aux françaises
        first = _ranked(kind, here, n - len(rest))
    return first + rest


def _ranked(kind: str, items: list[NewsItem], n: int) -> list[NewsItem]:
    """Les `n` actus les plus prometteuses pour un type de contenu, la meilleure d'abord.

    - news : d'abord le frais (< 24 h), classé par intérêt (l'histoire la plus forte de
      la journée d'abord, pas la dernière parue), complété par le reste ;
    - reactive : uniquement le frais (< 24 h), classé par score (fraîcheur comprise) — on
      ne réagit pas à du réchauffé ;
    - tip (« le futur arrive »), thread et autres : les derniers jours, classés par
      intérêt avec une fraîcheur LENTE (demi-vie 48 h) : une belle histoire d'avant-hier
      passe devant une actu tiède de ce matin ;
    - weekly (la semaine en revue) : classé par intérêt seul, sans fraîcheur.
    - lesson (threads et vidéos du compte en français) : d'abord les histoires du second
      pilier (PILLAR_RE : argent ou audience gagnés avec l'IA, modes d'emploi), classées par
      intérêt avec une fraîcheur d'une semaine, au plus `n // 3` ; puis le classement d'un
      thread pour le reste, sans doublon.

    Chaque source est plafonnée (`max(3, n // 8)` titres), pour qu'un seul site ne
    remplisse pas la liste, et les blogs officiels d'entreprises aussi (`max(3, n // 15)`
    en tout) : leurs annonces sont le plus souvent écrites pour des professionnels.
    """
    if n <= 0 or not items:
        return []
    now = now_local()
    per_source = max(3, n // 8)
    max_official = max(3, n // 15)
    ordered = sorted(items, key=lambda i: i.score, reverse=True)
    limit = now - timedelta(hours=FRESH_HOURS)
    fresh = [i for i in ordered if i.published is not None and i.published >= limit]
    if kind == "reactive":
        return _diverse(fresh, n, per_source)       # une annonce officielle peut valoir un post immédiat
    if kind == "news":
        fresh = sorted(fresh, key=lambda i: _slow_rank(i, now, DAY_HALF_LIFE_HOURS), reverse=True)
        counts: dict[str, int] = {}             # le plafond par source vaut pour le frais ET le reste
        picked = _diverse(fresh, n, per_source, max_official, counts=counts, fill=False)
        if len(picked) < n:
            chosen = {id(p) for p in picked}
            rest = [i for i in ordered if id(i) not in chosen]
            left = max(0, max_official - sum(1 for p in picked if p.official))
            picked += _diverse(rest, n - len(picked), per_source, left, counts=counts, fill=False)
        if len(picked) < n:                     # pas assez de sources différentes : on complète, frais d'abord
            chosen = {id(p) for p in picked}
            for it in fresh + ordered:
                if len(picked) >= n:
                    break
                if id(it) not in chosen:
                    chosen.add(id(it))
                    picked.append(it)
        return picked[:n]
    if kind == "lesson":
        pillar = sorted((i for i in items if is_pillar(i)),
                        key=lambda i: _slow_rank(i, now, LESSON_HALF_LIFE_HOURS), reverse=True)
        counts = {}                             # le plafond par source vaut pour les deux blocs
        picked = _diverse(pillar, n // 3, per_source, max_official, counts=counts, fill=False)
        chosen = {id(p) for p in picked}
        rest = sorted((i for i in items if id(i) not in chosen),
                      key=lambda i: _slow_rank(i, now, SLOW_HALF_LIFE_HOURS), reverse=True)
        left = max(0, max_official - sum(1 for p in picked if p.official))
        return picked + _diverse(rest, n - len(picked), per_source, left, counts=counts)
    half_life = None if kind == "weekly" else SLOW_HALF_LIFE_HOURS
    ranked = sorted(items, key=lambda i: _slow_rank(i, now, half_life), reverse=True)
    return _diverse(ranked, n, per_source, max_official)


# ---------------------------------------------------------------------------
# NewsHub
# ---------------------------------------------------------------------------
class NewsHub:
    def __init__(self, settings, state, x=None, http_get: HttpGet | None = None) -> None:
        self.settings = settings
        self.state = state
        self.x = x
        self.http_get: HttpGet = http_get or default_http_get
        self._result_cache: dict[tuple[float, bool], tuple[datetime, list[NewsItem]]] = {}
        # url -> {"at": datetime, "items": [NewsItem]} (dernière lecture réussie)
        self._feed_cache: dict[str, dict] = {}
        self._unresolved: dict[str, datetime] = {}
        # (titre, résumé, langue) -> (raison d'écarter ou None, facteur de public) : les mêmes articles
        # reviennent à chaque relevé, toutes les 15 minutes, et ces filtres sont le plus gros du calcul.
        self._verdicts: dict[tuple[str, str, str], tuple[str | None, float]] = {}
        self.last_stats: dict[str, Any] = {}

    # Accès pratique : NewsHub.top_for(kind, items, n)
    top_for = staticmethod(top_for)

    # ------------------------------------------------------------------
    def collect(self, max_age_hours: float = 36, use_x: bool = True) -> list[NewsItem]:
        """Actu triée par score décroissant. Ne lève jamais d'exception.
        `use_x=False` : n'interroge pas l'API X, mais réutilise les posts
        officiels déjà en cache (déjà payés)."""
        now = now_local()
        try:
            key = (float(max_age_hours), bool(use_x))
        except (TypeError, ValueError):
            key = (36.0, bool(use_x))
        cached = self._result_cache.get(key)
        if cached and timedelta(0) <= now - cached[0] < self._cache_ttl(RESULT_TTL):
            return [replace(i) for i in cached[1]]

        stats: dict[str, Any] = {"rss": 0, "hn": 0, "x": 0, "old": 0, "blocked": 0, "dupes": 0,
                                 "failed_feeds": []}
        raw: list[tuple[NewsItem, float]] = []
        try:
            raw += self._collect_feeds(now, stats)
        except Exception as e:  # ne doit jamais arriver, mais la boucle ne doit pas tomber
            log.exception("Actu : erreur inattendue sur les flux : %s", e)
        try:
            raw += self._collect_x(now, use_x)
        except Exception as e:
            log.exception("Actu : erreur inattendue sur les comptes X : %s", e)

        for it, _ in raw:
            if it.kind in stats:
                stats[it.kind] += 1
        try:
            items = self._finalize(raw, now, key[0], stats)
        except Exception as e:
            log.exception("Actu : erreur inattendue au tri : %s", e)
            items = []
        stats["kept"] = len(items)
        self.last_stats = stats
        log.info("Actu : %d éléments retenus (RSS %d, HN %d, X %d ; %d trop vieux, %d hors ligne, "
                 "%d doublons%s)", len(items), stats["rss"], stats["hn"], stats["x"], stats["old"],
                 stats["blocked"], stats["dupes"],
                 f" ; flux en échec : {', '.join(stats['failed_feeds'])}" if stats["failed_feeds"] else "")
        self._result_cache[key] = (now, items)
        return [replace(i) for i in items]

    def clear_cache(self) -> None:
        """Oublie les caches mémoire (pas le cache des posts X, déjà payés)."""
        self._result_cache.clear()
        self._feed_cache.clear()

    def _cache_ttl(self, base: timedelta) -> timedelta:
        """Durée de vie des caches mémoire (flux, résultat) : `base`, ramenée juste sous
        l'intervalle des vérifications « à chaud » quand il est plus court — une actu qui
        vient de tomber doit être vue à la vérification suivante, pas à celle d'après.
        Les comptes X, eux, gardent leur propre rythme (X_REFRESH_MINUTES) : chaque
        lecture y est payée."""
        s = self.settings
        if not getattr(s, "reactive_enabled", False):
            return base
        try:
            every = float(getattr(s, "reactive_check_every_min", 0) or 0)
        except (TypeError, ValueError):
            return base
        if every <= 0:
            return base
        return min(base, max(CACHE_TTL_MIN, timedelta(minutes=every) - CACHE_TTL_MARGIN))

    # ------------------------------------------------------------------
    def _finalize(self, raw: list[tuple[NewsItem, float]], now: datetime, max_age_hours: float,
                  stats: dict) -> list[NewsItem]:
        cutoff = now - timedelta(hours=max_age_hours)
        fr = is_french(self.settings)           # le coup de pouce du second pilier : compte en français seulement
        kept: list[NewsItem] = []
        for it, weight in raw:
            if not (it.title or "").strip():
                continue
            if it.published is not None and it.published < cutoff:
                stats["old"] += 1
                continue
            reason, factor = self._verdict(it, fr)
            if reason:
                stats["blocked"] += 1
                log.debug("Actu écartée (%s) : %s — %s", reason, it.source, it.title[:80])
                continue
            it.score = round(score_item(it, weight, now) * factor, 6)
            it.appeal = appeal_of(it, weight, fr, factor)
            kept.append(it)
        out = dedupe(kept)
        stats["dupes"] = len(kept) - len(out)
        return out

    def _verdict(self, it: NewsItem, french: bool) -> tuple[str | None, float]:
        """(raison d'écarter ou None, facteur de public) d'une actu, gardé en mémoire."""
        key = (it.title or "", it.summary or "", it.lang)
        known = self._verdicts.get(key)
        if known is None:
            reason = self._blocked_reason(it)
            known = (reason, 0.0 if reason else audience_factor(it, french))
            if len(self._verdicts) >= VERDICTS_MAX:
                self._verdicts.clear()
            self._verdicts[key] = known
        return known

    def _blocked_reason(self, it: NewsItem) -> str | None:
        text = f"{it.title}\n{it.summary}"
        term = filters.off_limits_term(text)
        if term:
            return f"hors ligne : {term}"
        hb = hard_block_hit(text)
        if hb:
            return f"sujet bloqué : {hb}"
        mil = filters.military_term(text)
        if mil:
            return f"sujet militaire : {mil}"
        if filters.is_noise(text):
            return "bruit"
        # Codes promo, soldes, guides d'achat (dans le TITRE) : jamais une histoire à raconter.
        deal = _deal_in_title(it.title or "")
        if deal:
            return f"bon plan : {deal}"
        low = text.lower()
        for kw in self.settings.blacklist_keywords or []:
            if kw and str(kw).lower() in low:
                return f"liste noire : {kw}"
        return None

    # ------------------------------------------------------------------
    # Flux RSS / Atom / Hacker News
    # ------------------------------------------------------------------
    def _collect_feeds(self, now: datetime, stats: dict) -> list[tuple[NewsItem, float]]:
        feeds = [f for f in (self.settings.news_feeds or []) if isinstance(f, dict) and f.get("url")]
        if not feeds:
            return []
        ready: list[tuple[dict, list[NewsItem]]] = []
        todo: list[dict] = []
        for f in feeds:
            c = self._feed_cache.get(str(f["url"]))
            if c and timedelta(0) <= now - c["at"] < self._cache_ttl(FEED_TTL):
                ready.append((f, c["items"]))
            else:
                todo.append(f)
        if todo:
            pool = ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(todo)), thread_name_prefix="news")
            futures = [pool.submit(self._fetch_feed, f) for f in todo]
            done, _ = wait(futures, timeout=FEEDS_MAX_SECONDS)
            pool.shutdown(wait=False, cancel_futures=True)   # un flux qui traîne ne bloque pas le bot
            fetched = []
            for f, fut in zip(todo, futures, strict=True):
                if fut not in done or fut.cancelled():
                    log.warning("Actu : %s trop lent, ignoré pour cette fois", _feed_name(f))
                    fetched.append(None)
                    continue
                try:
                    fetched.append(fut.result())
                except Exception as e:  # noqa: BLE001
                    log.warning("Actu : %s illisible (%s)", _feed_name(f), type(e).__name__)
                    fetched.append(None)
            for f, items in zip(todo, fetched, strict=True):
                url = str(f["url"])
                if items is None:
                    stats["failed_feeds"].append(_feed_name(f))
                    c = self._feed_cache.get(url)
                    if c and timedelta(0) <= now - c["at"] < FEED_STALE_OK:
                        log.info("Actu : %s indisponible, je réutilise sa version d'il y a %d min",
                                 _feed_name(f), int((now - c["at"]).total_seconds() // 60))
                        ready.append((f, c["items"]))
                    continue
                self._feed_cache[url] = {"at": now, "items": items}
                ready.append((f, items))
        out: list[tuple[NewsItem, float]] = []
        for f, items in ready:
            w = _feed_weight(f)
            out.extend((replace(it), w) for it in items)
        return out

    def _fetch_feed(self, feed: dict) -> list[NewsItem] | None:
        """Lit un flux. None = échec (déjà loggé), jamais d'exception."""
        url = str(feed.get("url") or "")
        name = _feed_name(feed)
        if _is_x_url(url):
            log.error("Actu : flux %s ignoré — x.com ne se lit QUE via l'API officielle", name)
            return None
        try:
            status, text = self.http_get(url)
        except Exception as e:
            log.warning("Actu : flux %s injoignable (%s)", name, str(e) or type(e).__name__)
            return None
        try:
            code = int(status or 0)
        except (TypeError, ValueError):
            code = 0
        if isinstance(text, (bytes, bytearray)):
            text = bytes(text).decode("utf-8", errors="replace")
        if not (200 <= code < 300) or not text or not str(text).strip():
            log.warning("Actu : flux %s → HTTP %s%s", name, status, "" if text else " (vide)")
            return None
        try:
            items = parse_hn(text, feed) if _is_hn(feed) else parse_rss(text, feed)
        except Exception as e:
            log.warning("Actu : flux %s illisible (%s)", name, str(e)[:200] or type(e).__name__)
            return None
        log.info("Actu : %s → %d articles", name, len(items))
        return items

    # ------------------------------------------------------------------
    # Comptes officiels sur X (API uniquement)
    # ------------------------------------------------------------------
    def _x_handles(self) -> list[str]:
        out: list[str] = []
        seen: set[str] = set()
        for h in self.settings.x_news_accounts or []:
            h = str(h or "").strip().lstrip("@")
            if h and h.lower() not in seen:
                seen.add(h.lower())
                out.append(h)
        return out

    def _collect_x(self, now: datetime, use_x: bool) -> list[tuple[NewsItem, float]]:
        if not self.settings.x_news_accounts_enabled:
            return []
        handles = self._x_handles()
        if not handles:
            return []
        # Les comptes que le radar lit déjà ne sont pas relus ici (chaque post lu est
        # payé) : le radar dépose ses lectures dans le même cache (share_radar_posts).
        radar = {h.lower() for h in (self.settings.radar_accounts or [])} \
            if getattr(self.settings, "radar_enabled", False) else set()
        _, _, fetched_at = self._x_store()

        def radar_fresh(h: str) -> bool:
            # Le radar s'arrête parfois pour la journée (plafond, compte déjà servi) :
            # au-delà de 90 min sans lecture, l'actu relit le compte elle-même.
            last = parse_iso(fetched_at.get(h.lower()))
            return last is not None and timedelta(0) <= now - last < timedelta(minutes=RADAR_SHARE_FRESH_MIN)

        to_read = [h for h in handles if not (h.lower() in radar and radar_fresh(h))]
        if to_read and use_x and self.x is not None and getattr(self.x, "configured", False):
            try:
                self._refresh_x(to_read, now)
            except Exception as e:
                log.warning("Actu X : lecture interrompue (%s), je garde le cache", e)
        else:
            _, cache, _ = self._x_store()
            if self._prune_x_cache(cache, now):
                self.state.flush()
        return self._x_items_from_cache(handles, now)

    def _x_store(self) -> tuple[dict, dict, dict]:
        data = self.state.data
        for key in ("news_since", "news_x_cache", "news_x_fetched_at"):
            if not isinstance(data.get(key), dict):
                data[key] = {}
        return data["news_since"], data["news_x_cache"], data["news_x_fetched_at"]

    def _resolve_ids(self, handles: list[str], now: datetime) -> dict[str, str]:
        """{handle_minuscule: id}, via le cache partagé avec le radar ; ne
        résout (0,010 $ par compte) que les comptes manquants."""
        radar = self.state.data.get("radar")
        if not isinstance(radar, dict):
            radar = self.state.data["radar"] = {"user_ids": {}, "since_ids": {}, "rotation": 0}
        ids = radar.get("user_ids")
        if not isinstance(ids, dict):
            ids = radar["user_ids"] = {}
        known = {str(k).lower(): str(v) for k, v in ids.items() if v}
        missing = []
        for h in handles:
            low = h.lower()
            if low in known:
                continue
            retry = self._unresolved.get(low)
            if retry and now < retry:
                continue
            missing.append(h)
        if missing:
            got: dict[str, str] = {}
            try:
                got = {str(k).lower(): str(v) for k, v in (self.x.user_ids(missing) or {}).items() if v}
            except XError as e:
                log.warning("Actu X : ids des comptes non résolus (%s : %s)", e.kind, e)
            except Exception as e:
                log.warning("Actu X : ids des comptes non résolus (%s)", e)
            for low, uid in got.items():
                ids[low] = uid
                known[low] = uid
            for h in missing:
                if h.lower() not in got:
                    self._unresolved[h.lower()] = now + X_UNRESOLVED_RETRY
            if got:
                self.state.flush()
                log.info("Actu X : %d compte(s) résolu(s)", len(got))
        return {h.lower(): known[h.lower()] for h in handles if h.lower() in known}

    def _refresh_x(self, handles: list[str], now: datetime) -> None:
        since, cache, fetched_at = self._x_store()
        ids = self._resolve_ids(handles, now)

        def last_fetch(h: str) -> datetime | None:
            return parse_iso(fetched_at.get(h.lower()))

        due = []
        for h in handles:
            if h.lower() not in ids:
                continue
            last = last_fetch(h)
            if last is None or last > now or (now - last) >= timedelta(minutes=X_REFRESH_MINUTES):
                due.append(h)
        # Les comptes lus il y a le plus longtemps d'abord : si le budget coupe,
        # ce ne sont pas toujours les mêmes qui passent à la trappe.
        due.sort(key=lambda h: last_fetch(h) or datetime.min.replace(tzinfo=timezone.utc))

        read_accounts = 0
        new_posts = 0
        for h in due:
            low = h.lower()
            try:
                tweets, newest = self.x.user_posts(ids[low], since_id=since.get(low),
                                                   max_results=X_MAX_RESULTS, optional=True)
            except XError as e:
                if e.kind in X_STOP_KINDS:
                    log.info("Actu X : arrêt des lectures (%s : %s), je garde le cache", e.kind, e)
                    break
                log.warning("Actu X : @%s illisible (%s : %s)", h, e.kind, e)
                fetched_at[low] = iso(now)
                continue
            except Exception as e:
                log.warning("Actu X : @%s illisible (%s)", h, e)
                continue
            read_accounts += 1
            fetched_at[low] = iso(now)
            if newest:
                since[low] = str(newest)
            for tw in tweets or []:
                entry = self._cache_entry(h, tw, now)
                if entry is None:
                    continue
                tid = str(tw.get("id"))
                if tid not in cache:
                    new_posts += 1
                cache[tid] = entry
        removed = self._prune_x_cache(cache, now)
        if due or removed:
            self.state.flush()
        if due:
            log.info("Actu X : %d compte(s) lu(s), %d nouveau(x) post(s), %d en cache",
                     read_accounts, new_posts, len(cache))

    @staticmethod
    def _cache_entry(handle: str, tw: dict, now: datetime) -> dict | None:
        if not isinstance(tw, dict) or not tw.get("id"):
            return None
        text = html.unescape(str(tw.get("text") or "")).strip()
        if not text or text.startswith("RT @"):
            return None
        created = parse_datetime(tw.get("created_at")) or now
        likes = _int((tw.get("public_metrics") or {}).get("like_count"))
        return {"handle": handle, "text": text[:4000], "created_at": iso(created), "likes": likes,
                "fetched_at": iso(now)}

    @staticmethod
    def _prune_x_cache(cache: dict, now: datetime) -> int:
        limit = now - timedelta(hours=X_CACHE_HOURS)
        removed = 0
        for tid in list(cache):
            e = cache[tid]
            created = parse_iso(e.get("created_at")) if isinstance(e, dict) else None
            if created is None or created < limit:
                del cache[tid]
                removed += 1
        return removed

    def _x_items_from_cache(self, handles: list[str], now: datetime) -> list[tuple[NewsItem, float]]:
        cache = self.state.data.get("news_x_cache")
        if not isinstance(cache, dict) or not cache:
            return []
        allowed = {h.lower() for h in handles}
        limit = now - timedelta(hours=X_CACHE_HOURS)
        out: list[tuple[NewsItem, float]] = []
        for tid, e in cache.items():
            if not isinstance(e, dict):
                continue
            handle = str(e.get("handle") or "").lstrip("@")
            if handle.lower() not in allowed:
                continue
            created = parse_iso(e.get("created_at"))
            if created is None or created < limit:
                continue
            item = x_post_item(handle, str(tid), str(e.get("text") or ""), created, _int(e.get("likes")))
            if item is not None:
                out.append((item, X_ACCOUNT_WEIGHT))
        return out


_TCO_RE = re.compile(r"https?://t\.co/\S+", re.I)


def x_post_item(handle: str, tweet_id: str, text: str, created: datetime | None, likes: int = 0) -> NewsItem | None:
    """Post officiel X → NewsItem (titre = 1re ligne ≤ 120 car., résumé = texte complet ≤ 600)."""
    body = _TCO_RE.sub("", html.unescape(text or ""))
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in body.splitlines()]
    lines = [ln for ln in lines if ln]
    if not lines:
        return None
    title = shorten(lines[0], X_TITLE_MAX)
    summary = shorten(" ".join(lines), SUMMARY_MAX)
    return NewsItem(
        id=stable_id("x", tweet_id),
        title=title,
        summary=summary,
        url=f"https://x.com/{handle}/status/{tweet_id}",
        source=f"@{handle}",
        published=created,
        official=True,
        kind="x",
        engagement=_int(likes),
    )


def share_radar_posts(state, handle: str, tweets: list[dict], newest: str | None) -> None:
    """Le radar vient de lire (et de payer) les posts d'un compte d'actu : on les
    range aussi dans le cache d'actu, pour ne jamais acheter deux fois le même post."""
    data = state.data
    for key in ("news_since", "news_x_cache", "news_x_fetched_at"):
        if not isinstance(data.get(key), dict):
            data[key] = {}
    now = now_local()
    low = handle.lower()
    for tw in tweets or []:
        entry = NewsHub._cache_entry(handle, tw, now)
        if entry is not None:
            data["news_x_cache"][str(tw.get("id"))] = entry
    if newest:
        data["news_since"][low] = str(newest)
    data["news_x_fetched_at"][low] = iso(now)
