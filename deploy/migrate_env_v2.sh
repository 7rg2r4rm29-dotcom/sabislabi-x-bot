#!/usr/bin/env bash
# Ajoute à config/.env les réglages de la v2 — SANS JAMAIS écraser une valeur
# déjà présente (tu as peut-être réglé des horaires à ta main).
# Idempotent : on peut le relancer autant qu'on veut.
# 1re sauvegarde conservée dans config/.env.avant_v2. N'affiche jamais un secret.
set -u
APP_DIR="${XBOT_APP_DIR:-$HOME/x-degen-bot}"
ENV_FILE="$APP_DIR/config/.env"
umask 077
mkdir -p "$APP_DIR/config"
[ -f "$ENV_FILE" ] || : > "$ENV_FILE"
[ -f "$ENV_FILE.avant_v2" ] || cp -p "$ENV_FILE" "$ENV_FILE.avant_v2"
# Le fichier doit finir par un saut de ligne avant qu'on ajoute quoi que ce soit.
if [ -s "$ENV_FILE" ] && [ -n "$(tail -c 1 "$ENV_FILE")" ]; then
  printf '\n' >> "$ENV_FILE"
fi

ADDED=""
setkey_default() {  # setkey_default CLE VALEUR : ajoutée seulement si la clé est absente
  if ! grep -qE "^[[:space:]]*(export[[:space:]]+)?$1=" "$ENV_FILE"; then
    printf '%s=%s\n' "$1" "$2" >> "$ENV_FILE"
    ADDED="$ADDED $1"
  fi
}

UPGRADED=""
rewrite_key() {  # rewrite_key CLE VALEUR : remplace la valeur d'une clé déjà présente
  python3 - "$ENV_FILE" "$1" "$2" <<'PY'
import os, re, sys, tempfile
path, key, value = sys.argv[1:4]
lines = open(path, encoding="utf-8").read().splitlines()
out = [f"{key}={value}" if re.match(rf"^{re.escape(key)}=", l) else l for l in lines]
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), prefix=".env.")
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
os.chmod(tmp, 0o600)
os.replace(tmp, path)
PY
  UPGRADED="$UPGRADED $1"
}
upgrade_default() {  # upgrade_default CLE ANCIENNE NOUVELLE : seulement si la valeur est encore l'ancienne
  if grep -qxF "$1=$2" "$ENV_FILE" || grep -qxF "$1=\"$2\"" "$ENV_FILE"; then
    rewrite_key "$1" "$3"
  fi
}

# La v1 publiait en vrai : on garde ce comportement si rien n'est indiqué.
setkey_default X_HANDLE sabislabi
setkey_default TIMEZONE Europe/Paris
setkey_default DRY_RUN false
setkey_default APPROVAL_MODE telegram
setkey_default POST_SLOTS "tip@14:30,news@19:00"
setkey_default THREAD_SLOTS "tue@14:30,sun@16:00"
setkey_default DRAFT_LEAD_MINUTES "gm:660,tip:150,news:120,thread:240"
setkey_default APPROVAL_GRACE_MINUTES 120
setkey_default PUBLISH_JITTER_MINUTES 4
setkey_default QUIET_HOURS "23:30-07:30"
setkey_default REACTIVE_ENABLED true
setkey_default REACTIVE_MAX_PER_DAY 1
setkey_default REACTIVE_CHECK_EVERY_MINUTES 15
setkey_default REACTIVE_WINDOW "12:00-23:30"
# Anciennes valeurs par défaut jamais modifiées à la main -> nouvelles valeurs
# (novembre 2026 : moins de posts, mieux choisis, aux heures du public anglophone).
upgrade_default POST_SLOTS "gm@08:30,tip@14:00,news@18:30" "tip@14:30,news@19:00"
upgrade_default POST_SLOTS "news@08:30,tip@14:00,news@18:30" "tip@14:30,news@19:00"
upgrade_default THREAD_SLOTS "tue@15:00,sun@17:00" "tue@14:30,sun@16:00"
upgrade_default THREAD_SLOTS "tue@15:00,sun@18:00" "tue@14:30,sun@16:00"
upgrade_default REACTIVE_MAX_PER_DAY 4 1
upgrade_default REACTIVE_MAX_PER_DAY 2 1
upgrade_default REACTIVE_CHECK_EVERY_MINUTES 150 15
upgrade_default REACTIVE_CHECK_EVERY_MINUTES 60 15
upgrade_default REACTIVE_CHECK_EVERY_MINUTES 20 15
upgrade_default REACTIVE_WINDOW "09:30-22:00" "12:00-23:30"
upgrade_default REACTIVE_WINDOW "11:00-23:00" "12:00-23:30"
upgrade_default REACTIVE_WINDOW "08:00-01:00" "12:00-23:30"
upgrade_default RADAR_CHECK_EVERY_MINUTES 30 15
setkey_default COMMENTS_ENABLED true
setkey_default COMMENTS_CHECK_EVERY_MINUTES 10
setkey_default COMMENTS_MAX_DRAFTS_PER_DAY 40
setkey_default RADAR_ENABLED true
setkey_default RADAR_MAX_PER_DAY 8
setkey_default RADAR_CHECK_EVERY_MINUTES 15
setkey_default X_BUDGET_DAILY_USD 1.50
setkey_default X_BUDGET_MONTHLY_USD 30
setkey_default CLAUDE_BUDGET_MONTHLY_USD 35
# 19/11/2026 (choix du propriétaire) : les crédits Claude servent à mieux faire, pas à publier
# plus. L'actu chaude est regardée toutes les 15 min (au lieu de 30) et Claude peut être
# interrogé 30 fois par jour (au lieu de 6 : le bot ne voyait plus rien le soir) ; chaque post
# est écrit en 3 versions, un second avis garde la meilleure ; et Claude réfléchit plus
# longtemps pour l'écrire. Le nombre de posts ne change pas.
setkey_default REACTIVE_MAX_CHECKS_PER_DAY 30
setkey_default POST_VERSIONS 3
setkey_default LLM_EFFORT_POST high
# Même jour, accord du propriétaire : un post « ça vient de tomber » peut partir près d'un post
# prévu (10 min d'écart au lieu de 60). Avec 60, le bot ne regardait pas l'actu chaude de 18 h à
# 20 h : une annonce américaine de 19 h attendait une heure. Entre deux posts « à chaud »,
# l'écart reste REACTIVE_MIN_GAP_MINUTES.
setkey_default REACTIVE_SLOT_GAP_MINUTES 10
# Vidéos explicatives animées (consigne du propriétaire, 23/11/2026 : « des vidéos éducatives, en
# mode docu, qui expliquent des choses intéressantes ») : lundi, mercredi et vendredi à 14 h 30,
# à la place du post « le futur arrive » (le plus faible des posts prévus). Le nombre de posts
# ne change pas.
setkey_default EXPLAINER_SLOTS "mon@14:30,wed@14:30,fri@14:30"
# Veille du marché (accord du propriétaire, 23/11/2026 : « les crédits API couvrent le reste des
# dépenses ») : une fois par jour, les derniers posts de 5 gros comptes du même sujet (environ
# 0,25 $ par jour chez X, compensés par des statistiques relues toutes les 6 h au lieu de 3).
setkey_default MARKET_WATCH_ENABLED true
# Voix off des vidéos explicatives (accord du propriétaire, 23/11/2026 : « Oui, ajoute-la ») : voix
# Kokoro « af_heart », modèle dans ~/xbot-models/kokoro (deploy/install_voice.sh). Sans le modèle,
# les vidéos partent simplement sans voix.
setkey_default EXPLAINER_VOICE_ENABLED true
# Le format suit les résultats (consigne du propriétaire, 24/11/2026 : « visuel ou textuel, peu
# importe : choisis la meilleure option à chaque fois ») : chaque jour, le grand créneau reçoit la
# vidéo, le thread ou le post qui marche le mieux ; un format qui bat nettement un post d'actu en
# remplace aussi un ; sans histoire assez forte pour un format, un post prend sa place.
setkey_default FORMAT_AUTO true
# L'agent d'analyse (consigne du propriétaire, 24/11/2026 : « pas besoin de passer ici, analyse avec
# les agents et prends les bonnes décisions, tout est question de trend, de chiffre et
# d'algorithme ») : tous les trois jours, les chiffres du compte, les tendances et le code public de
# l'algorithme de X deviennent des consignes pour le choix des histoires et l'écriture.
setkey_default STRATEGY_ENABLED true
# Le compte en français (décision du propriétaire, 03/12/2026 : « on va faire le compte en français »),
# avec son second pilier : de vraies personnes qui gagnent de l'argent ou une audience avec l'IA, et
# l'IA expliquée pas à pas. La voix des vidéos passe en français toute seule (bot/voice.py).
setkey_default POST_LANGUAGE fr
# « Ce qui marche », le choix des formats et l'agent d'analyse repartent de cette date : les posts
# d'avant étaient en anglais, pour un autre public.
setkey_default STATS_SINCE "$(TZ=Europe/Paris date +%Y-%m-%dT%H:%M)"
# Sujets ouverts (décision du propriétaire, 08/12/2026 : « tu peux aborder tous les sujets […] mais
# éviter contenu sexuel, jeux d'argent, alcool, porc, drogue, astrologie, crédit à intérêt ») : le
# compte en français peut parler de tout, sauf de sa liste (bot/filters.py, `configure`).
setkey_default OPEN_TOPICS true
# Le compte écrit directement en français, pour des gens qui vivent en France (demande du propriétaire,
# 21/12/2026 : « on ne comprend rien aux posts […] il faut faire les posts en français directement et pas
# traduire depuis l'anglais »). UNE SEULE FOIS, au passage à cette version (repère FRENCH_WRITING_SINCE) :
# - les heures de publication deviennent celles de la France (avant : le matin et le midi des États-Unis) :
#   midi, sortie du travail, soirée ; le nombre de posts ne change pas ;
# - l'actu chaude est regardée dès 7 h 30, toutes les 30 min, et jamais à moins d'une heure d'un post
#   prévu : deux posts trop proches se prennent leurs vues ;
# - les chiffres repartent de zéro : ceux d'avant jugeaient l'ancienne façon d'écrire.
# Ce qui est réglé à la main n'est pas touché, ni maintenant ni aux installations suivantes.
if grep -qxE 'POST_LANGUAGE="?fr"?' "$ENV_FILE" && ! grep -q '^FRENCH_WRITING_SINCE=' "$ENV_FILE"; then
  upgrade_default POST_SLOTS "tip@14:30,news@19:00,news@23:00" "tip@12:30,news@18:00,news@21:00"
  upgrade_default POST_SLOTS "tip@14:30,news@19:00" "tip@12:30,news@18:00"
  upgrade_default THREAD_SLOTS "tue@14:30,thu@14:30,sun@16:00" "tue@12:30,thu@12:30,sun@11:00"
  upgrade_default THREAD_SLOTS "tue@14:30,sun@16:00" "tue@12:30,sun@11:00"
  upgrade_default EXPLAINER_SLOTS "mon@14:30,wed@14:30,fri@14:30" "mon@12:30,wed@12:30,fri@12:30"
  upgrade_default REACTIVE_WINDOW "12:00-23:30" "07:30-22:30"
  upgrade_default REACTIVE_CHECK_EVERY_MINUTES 15 30
  upgrade_default REACTIVE_SLOT_GAP_MINUTES 10 60
  SINCE="$(TZ=Europe/Paris date +%Y-%m-%dT%H:%M)"
  rewrite_key STATS_SINCE "$SINCE"
  setkey_default FRENCH_WRITING_SINCE "$SINCE"
fi
setkey_default HEALTH_REPORT_AT "08:30"
setkey_default WEEKLY_REPORT_AT "sun@20:30"
setkey_default SCREENSHOTS_ENABLED true
setkey_default IMAGE_AI_ENABLED false
setkey_default LLM_MODEL claude-opus-5-5
setkey_default LLM_EFFORT medium
setkey_default LLM_EFFORT_THREAD high

chmod 600 "$ENV_FILE"

echo "REGLAGES_OK${ADDED:+ (ajouté :$ADDED)}${UPGRADED:+ (mis à jour :$UPGRADED)}"
# Uniquement des réglages NON secrets (liste explicite).
grep -E '^(DRY_RUN|APPROVAL_MODE|POST_SLOTS|THREAD_SLOTS|DRAFT_LEAD_MINUTES|APPROVAL_GRACE_MINUTES|QUIET_HOURS|REACTIVE_ENABLED|REACTIVE_MAX_PER_DAY|REACTIVE_WINDOW|REACTIVE_CHECK_EVERY_MINUTES|REACTIVE_MAX_CHECKS_PER_DAY|REACTIVE_SLOT_GAP_MINUTES|EXPLAINER_SLOTS|TRENDS_ENABLED|MARKET_WATCH_ENABLED|EXPLAINER_VOICE_ENABLED|EXPLAINER_VOICE|FORMAT_AUTO|STRATEGY_ENABLED|POST_LANGUAGE|STATS_SINCE|FRENCH_WRITING_SINCE|OPEN_TOPICS|COMMENTS_ENABLED|RADAR_ENABLED|RADAR_MAX_PER_DAY|X_BUDGET_DAILY_USD|X_BUDGET_MONTHLY_USD|CLAUDE_BUDGET_MONTHLY_USD|LLM_MODEL|LLM_EFFORT_POST|POST_VERSIONS|X_HANDLE|TIMEZONE)=' "$ENV_FILE" | tr '\n' ' '
echo
