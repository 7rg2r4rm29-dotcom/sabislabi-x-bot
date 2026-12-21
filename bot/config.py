"""Réglages du bot, lus depuis l'environnement (config/.env) et config/*.json.

Un seul objet `Settings` construit au démarrage ; aucune autre partie du code
ne lit os.environ directement (sauf utils.tz pour le fuseau).
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from datetime import time as dtime

from .utils import CONFIG_DIR, load_json, parse_hhmm, parse_window

# Les 7 premières clés (mon..sun) servent aussi aux identifiants de créneaux.
WEEKDAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
            "lun": 0, "mar": 1, "mer": 2, "jeu": 3, "ven": 4, "sam": 5, "dim": 6,
            "lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6,
            "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5,
            "sunday": 6}
HANDLE_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")

log = logging.getLogger("xbot.config")

POST_KINDS = ("gm", "tip", "news")

# Créneaux par défaut (heure de Paris) du compte ANGLAIS, calés sur l'audience anglophone mondiale
# (ceux du compte en français, posés sur le serveur par deploy/migrate_env_v2.sh : 12 h 30, 18 h et 21 h)
# et sur l'algorithme X (xai-org/x-algorithm, oct. 2026) : chaque post a sa
# chance « cold start » pendant ~2 h, et le 2e/3e post qu'une même personne voit
# de toi dans la journée ne compte plus qu'à ×0,625 / ×0,44. Donc deux posts
# soignés plutôt que cinq : 14 h 30 = matin aux États-Unis + après-midi en Europe
# (« le futur arrive ») ; 19 h = midi aux États-Unis + soirée en Europe
# (« l'histoire du jour »). Chaque post part avec la photo de l'actu qu'il raconte
# (jamais une capture d'écran), sinon en texte seul. Le « gm » (héritage crypto) n'est plus au planning ; le type
# existe encore pour qui y tient.
DEFAULT_POST_SLOTS = "tip@14:30,news@19:00"
DEFAULT_THREAD_SLOTS = "tue@14:30,sun@16:00"
# Vidéos explicatives animées (23/11/2026) : aucune par défaut ; le serveur en a 3 par semaine.
DEFAULT_EXPLAINER_SLOTS = ""
# Veille du marché (23/11/2026) : de gros comptes qui racontent la tech et l'IA à tout le monde,
# lus une fois par jour (lectures payantes : coupée par défaut, allumée sur le serveur).
DEFAULT_MARKET_ACCOUNTS = ("minchoi", "rowancheung", "kimmonismus", "Rainmaker1973", "TheHumanoidHub")
# Compte en français : les grands comptes d'actu que lisent les Français (relevé du 21/12/2026 par l'API :
# des milliers de « j'aime » par post, quand ceux de Numerama, Frandroid ou TF1 Info en ont presque tous
# moins de cinq).
MARKET_ACCOUNTS_FR = ("AlertesInfos", "CerfiaFR", "Mediavenir", "HugoDecrypte")
DEFAULT_LEADS = {"gm": 660, "tip": 150, "news": 120, "thread": 240, "explainer": 240}
# Vidéo explicative : script, photo, fabrication de la vidéo (quelques minutes sur le serveur).
AUTO_LEAD_MINUTES = {"thread": 90, "explainer": 90}   # mode automatique : 45 min avant pour un post, 90 pour un thread

# Modèles qui acceptent la bascule serveur en cas de refus (fallbacks: "default").
FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-1"}

# Temps de réflexion que Claude accepte (du plus court au plus long).
EFFORTS = ("low", "medium", "high", "xhigh", "max")
# Versions d'un même post écrites séparément puis départagées : au plus.
POST_VERSIONS_MAX = 5


class ConfigError(ValueError):
    pass


def _env(key: str, default: str = "") -> str:
    """Valeur de l'environnement ; vide ou absente -> la valeur par défaut."""
    raw = (os.getenv(key) or "").strip()
    return raw or default.strip()


def _lenient(key: str, parse, default: str, warnings: list[str]):
    """Réglage facultatif mal écrit : on garde la valeur par défaut et on prévient
    (Telegram + journal) au lieu d'empêcher le bot de démarrer."""
    raw = _env(key, default)
    try:
        return parse(raw)
    except (ValueError, TypeError) as e:
        warnings.append(f"{key}={raw!r} illisible ({e}) : valeur par défaut {default!r} utilisée")
        log.warning("Réglage %s illisible (%s) : défaut %r", key, e, default)
        return parse(default)


def _env_bool(key: str, default: bool) -> bool:
    raw = os.getenv(key)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on", "oui")


def _env_int(key: str, default: int) -> int:
    try:
        return int(_env(key, str(default)) or default)
    except ValueError:
        return default


def _env_float(key: str, default: float) -> float:
    try:
        return float(_env(key, str(default)) or default)
    except ValueError:
        return default


def parse_minutes_or_none(raw: str) -> int | None:
    """Un nombre de minutes (0 ou plus), ou None quand le réglage est absent."""
    value = (raw or "").strip()
    if not value:
        return None
    return max(0, int(value))


def parse_effort_or_empty(raw: str) -> str:
    """Un temps de réflexion valide, ou "" (réglage absent : le réglage général s'applique)."""
    value = (raw or "").strip().lower()
    if value and value not in EFFORTS:
        raise ConfigError(f"attendu : {', '.join(EFFORTS)}")
    return value


@dataclass(frozen=True)
class Slot:
    """Créneau de publication récurrent. `weekday` None = tous les jours."""
    kind: str            # gm | tip | news | thread | explainer
    at: dtime
    weekday: int | None = None

    @property
    def key(self) -> str:
        day = "" if self.weekday is None else f"{list(WEEKDAYS)[self.weekday]}-"
        return f"{self.kind}-{day}{self.at.strftime('%H%M')}"


def parse_post_slots(raw: str) -> list[Slot]:
    """'gm@08:00,tip@13:30,news@18:00'"""
    slots: list[Slot] = []
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        kind, _, hhmm = part.partition("@")
        kind = kind.strip().lower()
        if kind not in POST_KINDS:
            raise ConfigError(f"POST_SLOTS : type inconnu {kind!r} (attendu : {', '.join(POST_KINDS)})")
        slots.append(Slot(kind, parse_hhmm(hhmm)))
    return slots


def _parse_weekly_slots(raw: str, kind: str, name: str) -> list[Slot]:
    slots: list[Slot] = []
    for part in (raw or "").split(","):
        part = part.strip().lower()
        if not part:
            continue
        day, _, hhmm = part.partition("@")
        if day not in WEEKDAYS:
            raise ConfigError(f"{name} : jour inconnu {day!r}")
        slots.append(Slot(kind, parse_hhmm(hhmm), WEEKDAYS[day]))
    return slots


def parse_thread_slots(raw: str) -> list[Slot]:
    """'tue@15:00,sun@18:00'"""
    return _parse_weekly_slots(raw, "thread", "THREAD_SLOTS")


def parse_explainer_slots(raw: str) -> list[Slot]:
    """'mon@14:30,wed@14:30,fri@14:30' : les vidéos explicatives de la semaine."""
    return _parse_weekly_slots(raw, "explainer", "EXPLAINER_SLOTS")


def parse_leads(raw: str) -> dict[str, int]:
    leads = dict(DEFAULT_LEADS)
    for part in (raw or "").split(","):
        if ":" in part:
            k, v = part.split(":", 1)
            try:
                leads[k.strip().lower()] = int(v)
            except ValueError:
                raise ConfigError(f"DRAFT_LEAD_MINUTES : valeur invalide {part!r}")
    return leads


@dataclass
class Settings:
    # --- Secrets / identité ---
    x_api_key: str = ""
    x_api_secret: str = ""
    x_access_token: str = ""
    x_access_token_secret: str = ""
    x_user_id: str = ""
    x_handle: str = ""
    anthropic_api_key: str = ""
    telegram_token: str = ""
    telegram_chat_id: str = ""
    openai_api_key: str = ""

    # --- Comportement général ---
    dry_run: bool = True
    approval_mode: str = "telegram"      # telegram | auto
    automated_label_ack: bool = False
    publish_jitter_minutes: int = 4

    # --- Claude ---
    llm_model: str = "claude-opus-5-5"
    llm_effort: str = "medium"
    llm_effort_thread: str = "high"
    # LLM_EFFORT_POST : temps de réflexion pour ÉCRIRE un post et choisir sa meilleure version
    # ("" = comme LLM_EFFORT).
    llm_effort_post: str = ""
    # POST_VERSIONS : versions de chaque post écrites séparément ; un second avis garde la
    # meilleure (1 = une seule version, sans second avis).
    post_versions: int = 1

    # --- Planning ---
    post_slots: list[Slot] = field(default_factory=list)
    thread_slots: list[Slot] = field(default_factory=list)
    explainer_slots: list[Slot] = field(default_factory=list)
    draft_leads: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_LEADS))
    approval_grace_minutes: int = 120
    quiet_hours: tuple[dtime, dtime] | None = None
    health_report_at: dtime = dtime(8, 30)
    weekly_report: Slot | None = None
    warnings: list[str] = field(default_factory=list)
    thread_candidates: int = 3

    # --- Posts réactifs ---
    reactive_enabled: bool = True
    reactive_max_per_day: int = 1
    reactive_check_every_min: int = 30
    reactive_window: tuple[dtime, dtime] = (dtime(12, 0), dtime(23, 30))
    reactive_min_gap_min: int = 60
    # REACTIVE_SLOT_GAP_MINUTES : écart mini entre un post « à chaud » et un post PRÉVU. None :
    # comme REACTIVE_MIN_GAP_MINUTES, qui reste dans tous les cas l'écart entre deux posts « à chaud ».
    reactive_slot_gap_min: int | None = None
    # REACTIVE_MAX_CHECKS_PER_DAY : fois par jour, au plus, où Claude est interrogé sur l'actu chaude
    reactive_max_checks_per_day: int = 6

    # --- Commentaires sous mes posts ---
    comments_enabled: bool = True
    comments_check_every_min: int = 10
    comments_max_drafts_per_day: int = 40
    comments_window: tuple[dtime, dtime] = (dtime(8, 0), dtime(23, 30))
    # true : la réponse part seule après COMMENT_AUTO_DELAY_MINUTES (❌ sur la carte pour l'arrêter)
    comments_auto_reply: bool = False

    # --- Radar (suggestions de réponses sous les gros comptes, publiées À LA MAIN) ---
    radar_enabled: bool = True
    radar_check_every_min: int = 15
    radar_accounts_per_check: int = 20
    radar_max_age_min: int = 45
    radar_max_per_day: int = 8
    radar_window: tuple[dtime, dtime] = (dtime(8, 0), dtime(1, 0))
    radar_min_likes_per_min: float = 1.0

    # --- Sources d'actu ---
    x_news_accounts_enabled: bool = True
    # Tendances du jour pour la rédaction en chef (Google Trends, Wikipédia, Hacker News,
    # annonces X déjà lues) : gratuites, relevées une fois par heure (bot/trends.py).
    trends_enabled: bool = True
    # Veille du marché : ce qui fait réagir chez de gros comptes du même sujet (lectures X payantes,
    # une fois par jour : MARKET_WATCH_ENABLED ; comptes : `market_accounts` de settings.json).
    market_watch_enabled: bool = False
    market_accounts: list[str] = field(default_factory=lambda: list(DEFAULT_MARKET_ACCOUNTS))
    # Voix off des vidéos explicatives (Kokoro, sur le serveur : bot/voice.py) ; coupée par défaut.
    explainer_voice_enabled: bool = False
    explainer_voice: str = "af_heart"
    voice_model_dir: str = ""             # vide : ~/xbot-models/kokoro
    # Le format suit les résultats (FORMAT_AUTO) : chaque jour, le grand créneau (celui du post
    # « le futur arrive ») reçoit la vidéo, le thread ou le post qui marche le mieux, un format qui
    # bat nettement un post d'actu en remplace aussi un, et un format sans histoire assez forte
    # laisse sa place à un post au lieu de faire sauter le créneau. Coupé par défaut : les jours
    # fixes de THREAD_SLOTS et EXPLAINER_SLOTS s'appliquent.
    format_auto: bool = False
    # L'agent d'analyse (STRATEGY_ENABLED, bot/strategy.py) : tous les trois jours, nos chiffres, les
    # tendances et l'algorithme de X (bot/algo.py) deviennent des consignes pour la rédaction en chef
    # et le rédacteur, relues par un second agent. Coupé par défaut.
    strategy_enabled: bool = False
    # Langue des posts (POST_LANGUAGE) : « en » ou « fr ». En français (décision du propriétaire,
    # 03/12/2026), le compte ajoute aussi son second pilier : de vraies personnes qui gagnent de
    # l'argent ou une audience avec l'IA et comment elles font, et l'IA expliquée pas à pas.
    post_language: str = "en"
    # Début de la ligne éditoriale en cours (STATS_SINCE, AAAA-MM-JJ ou AAAA-MM-JJTHH:MM, heure de
    # Paris) : « ce qui marche », le choix des formats et l'agent d'analyse ne regardent que les
    # posts publiés depuis. Vide : tout l'historique.
    stats_since: str = ""
    # Sujets ouverts (OPEN_TOPICS ; décision du propriétaire, 08/12/2026 : « tu peux aborder tous les
    # sujets (simplement en respectant la sunna quand nécessaire) mais éviter contenu sexuel, jeux
    # d'argent, alcool, porc, drogue, astrologie, crédit à intérêt »). Vrai : politique, actualité du
    # monde, religion, justice, morts et drames ne sont plus écartés ; ils sont racontés sobrement, et
    # un relecteur refuse tout appel à la violence, tout mépris d'un groupe et tout avis religieux
    # inventé. Ne vaut que pour le compte en français. Faux : les anciens interdits s'appliquent.
    open_topics: bool = False

    # --- Budget API X (dollars) ---
    x_budget_daily_usd: float = 1.50
    x_budget_monthly_usd: float = 30.0

    # --- Budget Claude (dollars) : plafond du mois voulu par le propriétaire ; 0 = pas de plafond ---
    claude_budget_monthly_usd: float = 35.0

    # --- Visuels ---
    photos_enabled: bool = True          # PHOTOS_ENABLED (ancien nom : SCREENSHOTS_ENABLED)
    videos_enabled: bool = True          # VIDEOS_ENABLED : extrait de la vidéo officielle de l'actu
    press_media_enabled: bool = True     # PRESS_MEDIA_ENABLED : reprendre la photo / la vidéo de l'article
    second_image_enabled: bool = True    # SECOND_IMAGE_ENABLED : 2e image (drapeau du pays, logo)
    image_ai_enabled: bool = False
    image_model: str = "gpt-image-1"
    image_size: str = "1024x1024"
    image_quality: str = "medium"

    # --- Fichiers JSON ---
    radar_accounts: list[str] = field(default_factory=list)
    x_news_accounts: list[str] = field(default_factory=list)
    news_feeds: list[dict] = field(default_factory=list)
    blacklist_users: list[str] = field(default_factory=list)
    blacklist_keywords: list[str] = field(default_factory=list)
    fallback_captions: dict[str, list[str]] = field(default_factory=dict)
    evergreen_topics: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------
    @property
    def handle(self) -> str:
        return self.x_handle.lstrip("@")

    @property
    def use_server_fallback(self) -> bool:
        return self.llm_model in FALLBACK_MODELS

    def x_credentials_ok(self) -> bool:
        return all((self.x_api_key, self.x_api_secret, self.x_access_token, self.x_access_token_secret))

    def telegram_ok(self) -> bool:
        return bool(self.telegram_token and self.telegram_chat_id)

    def lead_for(self, kind: str) -> int:
        lead = int(self.draft_leads.get(kind, 120))
        if self.approval_mode == "auto":
            # Personne ne relit : on rédige au plus près de l'heure, avec l'actu la plus fraîche.
            lead = min(lead, AUTO_LEAD_MINUTES.get(kind, 45))
        return lead

    def validate(self) -> list[str]:
        """Erreurs bloquantes (liste vide = OK). Appelé au démarrage."""
        errors: list[str] = []
        if self.approval_mode not in ("telegram", "auto"):
            errors.append("APPROVAL_MODE doit valoir 'telegram' ou 'auto'.")
        if self.approval_mode == "telegram" and not self.telegram_ok():
            errors.append("APPROVAL_MODE=telegram exige TELEGRAM_BOT_TOKEN et TELEGRAM_CHAT_ID.")
        if self.approval_mode == "auto" and not self.automated_label_ack:
            errors.append(
                "APPROVAL_MODE=auto publie sans validation humaine : X exige alors l'étiquette "
                "« Automated » sur le profil, la mention « bot » dans la bio et un accord préalable "
                "pour le contenu IA, et ces posts ne sont pas rémunérés (Original Content Rewards). "
                "Si c'est voulu, ajoute AUTOMATED_LABEL_ACK=yes après avoir activé l'étiquette."
            )
        if not self.dry_run and not self.x_credentials_ok():
            errors.append("Clés API X manquantes (X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, "
                          "X_ACCESS_TOKEN_SECRET) alors que DRY_RUN=false.")
        if not self.anthropic_api_key:
            errors.append("ANTHROPIC_API_KEY manquante.")
        if not self.handle:
            errors.append("X_HANDLE manquant.")
        if self.llm_effort not in EFFORTS:
            errors.append("LLM_EFFORT invalide.")
        return errors


def _json_config() -> tuple[dict, dict]:
    settings = load_json(CONFIG_DIR / "settings.json", default={})
    content = load_json(CONFIG_DIR / "content.json", default={})
    return settings, content


def _handles(raw, warnings: list[str] | None = None) -> list[str]:
    """Pseudos X valides seulement (un seul pseudo invalide ferait refuser toute la
    requête de résolution par X). Accepte « @sama » et « https://x.com/sama »."""
    out: list[str] = []
    seen: set[str] = set()
    for h in raw or []:
        if isinstance(h, dict):
            h = h.get("handle", "")
        h = str(h or "").strip()
        m = re.match(r"^(?:https?://)?(?:www\.)?(?:x|twitter)\.com/([^/?#\s]+)", h, re.I)
        if m:
            h = m.group(1)
        h = h.lstrip("@").strip()
        if not h:
            continue
        if not HANDLE_RE.match(h):
            if warnings is not None:
                warnings.append(f"compte X ignoré (pseudo invalide) : {h!r}")
            continue
        if h.lower() not in seen:
            seen.add(h.lower())
            out.append(h)
    return out


def _quiet_hours(raw: str) -> tuple[dtime, dtime] | None:
    if not raw or raw.lower() in ("off", "none", "non", "0"):
        return None
    return parse_window(raw)


def _weekly(raw: str) -> Slot | None:
    if not raw or raw.lower() in ("off", "none", "non", "0"):
        return None
    day, _, hhmm = raw.lower().partition("@")
    if day.strip() not in WEEKDAYS:
        raise ConfigError(f"jour inconnu {day!r}")
    return Slot("weekly", parse_hhmm(hhmm), WEEKDAYS[day.strip()])


def load_settings() -> Settings:
    js, content = _json_config()
    w: list[str] = []
    s = Settings(
        x_api_key=_env("X_API_KEY"),
        x_api_secret=_env("X_API_SECRET"),
        x_access_token=_env("X_ACCESS_TOKEN"),
        x_access_token_secret=_env("X_ACCESS_TOKEN_SECRET"),
        x_user_id=_env("X_USER_ID"),
        x_handle=_env("X_HANDLE"),
        anthropic_api_key=_env("ANTHROPIC_API_KEY"),
        telegram_token=_env("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=_env("TELEGRAM_CHAT_ID"),
        openai_api_key=_env("OPENAI_API_KEY"),
        dry_run=_env_bool("DRY_RUN", True),
        approval_mode=_env("APPROVAL_MODE", "telegram").lower() or "telegram",
        automated_label_ack=_env_bool("AUTOMATED_LABEL_ACK", False),
        publish_jitter_minutes=_env_int("PUBLISH_JITTER_MINUTES", 4),
        llm_model=_env("LLM_MODEL") or "claude-opus-5-5",
        llm_effort=_env("LLM_EFFORT", "medium").lower() or "medium",
        llm_effort_thread=_env("LLM_EFFORT_THREAD", "high").lower() or "high",
        llm_effort_post=_lenient("LLM_EFFORT_POST", parse_effort_or_empty, "", w),
        post_versions=min(POST_VERSIONS_MAX, max(1, _env_int("POST_VERSIONS", 1))),
        post_slots=_lenient("POST_SLOTS", parse_post_slots, DEFAULT_POST_SLOTS, w),
        thread_slots=_lenient("THREAD_SLOTS", parse_thread_slots, DEFAULT_THREAD_SLOTS, w),
        explainer_slots=_lenient("EXPLAINER_SLOTS", parse_explainer_slots, DEFAULT_EXPLAINER_SLOTS, w),
        draft_leads=parse_leads(_env("DRAFT_LEAD_MINUTES")),
        approval_grace_minutes=_env_int("APPROVAL_GRACE_MINUTES", 120),
        quiet_hours=_lenient("QUIET_HOURS", _quiet_hours, "23:30-07:30", w),
        health_report_at=_lenient("HEALTH_REPORT_AT", parse_hhmm, "08:30", w),
        thread_candidates=max(1, _env_int("THREAD_CANDIDATES", 3)),
        reactive_enabled=_env_bool("REACTIVE_ENABLED", True),
        # Actu « à chaud » : au plus 1 post par jour, et seulement pour ce qui touche
        # M. et Mme Tout-le-monde (la plupart des annonces IA ne les concernent pas).
        reactive_max_per_day=_env_int("REACTIVE_MAX_PER_DAY", 1),
        reactive_check_every_min=_env_int("REACTIVE_CHECK_EVERY_MINUTES", 30),
        reactive_window=_lenient("REACTIVE_WINDOW", parse_window, "12:00-23:30", w),
        reactive_min_gap_min=_env_int("REACTIVE_MIN_GAP_MINUTES", 60),
        reactive_slot_gap_min=_lenient("REACTIVE_SLOT_GAP_MINUTES", parse_minutes_or_none, "", w),
        reactive_max_checks_per_day=max(1, _env_int("REACTIVE_MAX_CHECKS_PER_DAY", 6)),
        comments_enabled=_env_bool("COMMENTS_ENABLED", True),
        comments_check_every_min=_env_int("COMMENTS_CHECK_EVERY_MINUTES", 10),
        comments_max_drafts_per_day=_env_int("COMMENTS_MAX_DRAFTS_PER_DAY", 40),
        comments_window=_lenient("COMMENTS_WINDOW", parse_window, "08:00-23:30", w),
        comments_auto_reply=_env_bool("COMMENTS_AUTO_REPLY", False),
        radar_enabled=_env_bool("RADAR_ENABLED", True),
        radar_check_every_min=_env_int("RADAR_CHECK_EVERY_MINUTES", 15),
        radar_accounts_per_check=_env_int("RADAR_ACCOUNTS_PER_CHECK", 20),
        radar_max_age_min=_env_int("RADAR_MAX_AGE_MINUTES", 45),
        radar_max_per_day=_env_int("RADAR_MAX_PER_DAY", 8),
        radar_window=_lenient("RADAR_WINDOW", parse_window, "08:00-01:00", w),
        radar_min_likes_per_min=_env_float("RADAR_MIN_LIKES_PER_MIN", 1.0),
        x_news_accounts_enabled=_env_bool("X_NEWS_ACCOUNTS_ENABLED", True),
        trends_enabled=_env_bool("TRENDS_ENABLED", True),
        market_watch_enabled=_env_bool("MARKET_WATCH_ENABLED", False),
        explainer_voice_enabled=_env_bool("EXPLAINER_VOICE_ENABLED", False),
        explainer_voice=_env("EXPLAINER_VOICE", "af_heart").strip().lower() or "af_heart",
        voice_model_dir=_env("VOICE_MODEL_DIR", "").strip(),
        format_auto=_env_bool("FORMAT_AUTO", False),
        strategy_enabled=_env_bool("STRATEGY_ENABLED", False),
        post_language=("fr" if _env("POST_LANGUAGE", "en").strip().lower().startswith("fr") else "en"),
        stats_since=_env("STATS_SINCE", "").strip(),
        open_topics=_env_bool("OPEN_TOPICS", False),
        x_budget_daily_usd=_env_float("X_BUDGET_DAILY_USD", 1.50),
        x_budget_monthly_usd=_env_float("X_BUDGET_MONTHLY_USD", 30.0),
        claude_budget_monthly_usd=max(0.0, _env_float("CLAUDE_BUDGET_MONTHLY_USD", 35.0)),
        # L'ancien réglage SCREENSHOTS_ENABLED (« une image ou pas ») vaut encore, faute du nouveau.
        photos_enabled=_env_bool("PHOTOS_ENABLED", _env_bool("SCREENSHOTS_ENABLED", True)),
        videos_enabled=_env_bool("VIDEOS_ENABLED", True),
        press_media_enabled=_env_bool("PRESS_MEDIA_ENABLED", True),
        second_image_enabled=_env_bool("SECOND_IMAGE_ENABLED", True),
        image_ai_enabled=_env_bool("IMAGE_AI_ENABLED", False),
        image_model=_env("IMAGE_MODEL", "gpt-image-1") or "gpt-image-1",
        image_size=_env("IMAGE_SIZE", "1024x1024") or "1024x1024",
        image_quality=_env("IMAGE_QUALITY", "medium") or "medium",
        radar_accounts=_handles(js.get("radar_accounts"), w),
        x_news_accounts=_handles(js.get("x_news_accounts"), w),
        market_accounts=_handles(js.get("market_accounts"), w) or list(
            MARKET_ACCOUNTS_FR if _env("POST_LANGUAGE", "en").strip().lower().startswith("fr")
            else DEFAULT_MARKET_ACCOUNTS),
        news_feeds=[f for f in (js.get("news_feeds") or []) if isinstance(f, dict) and f.get("url")],
        blacklist_users=[u.lower().lstrip("@") for u in (js.get("blacklist", {}).get("users") or [])],
        blacklist_keywords=[k.lower() for k in (js.get("blacklist", {}).get("keywords") or [])],
        fallback_captions={k: list(v) for k, v in (content.get("fallback_captions") or {}).items()
                           if isinstance(v, list)},
        evergreen_topics=[t for t in (content.get("evergreen_topics") or []) if isinstance(t, str)],
    )
    if s.approval_grace_minutes > 170:
        # Au-delà, une carte encore « à valider » serait déjà trop vieille pour partir (3 h).
        w.append(f"APPROVAL_GRACE_MINUTES={s.approval_grace_minutes} ramené à 170 (max)")
        s.approval_grace_minutes = 170
    s.weekly_report = _lenient("WEEKLY_REPORT_AT", _weekly, "sun@20:30", w)
    s.warnings = w
    return s
