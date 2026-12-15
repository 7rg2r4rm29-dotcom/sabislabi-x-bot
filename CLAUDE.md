# sabislabi-x-bot : mémoire du projet (à lire en entier avant toute chose)

Ce fichier est chargé automatiquement par Claude Code dans ce dépôt. Il dit ce qu'est le projet, où sont
les choses, les règles qu'on ne casse jamais, comment tester et installer, et comment travailler avec le
propriétaire. Détails techniques : `DESIGN.md`. Mode d'emploi côté propriétaire : `README.md`.

## 1. Le projet en bref

- Un bot fait vivre seul le compte X **@sabislabi**. Posts **en français** depuis le 08/12/2026 (décision
  du propriétaire, 03/12/2026 : « ça ne marche pas, on va faire le compte en français, on part sur la
  même DA ») ; en anglais avant. Le propriétaire est francophone et **n'est pas développeur**.
- **Second pilier, voulu par le propriétaire le 03/12/2026** : « il faut qu'on apprenne aux gens comment
  faire de l'argent avec l'IA ou utiliser l'IA de manière très très simple », avec des threads « genre
  formation ». Ses exemples : « un ado de 14 ans a fait 250 000 $ avec Claude avec ce simple
  stratagème… », un thread « ce compte TikTok 100 % généré et géré par IA a 3 M d'abonnés ». Donc, en
  plus du « futur qui arrive » : de vraies personnes qui gagnent de l'argent ou une audience avec l'IA et
  comment elles ont fait, et l'IA expliquée pas à pas (threads `method` et `howto`, posts, vidéos).
  **Limite posée et dite au propriétaire : que du vrai.** Une histoire d'argent n'est racontée que si un
  article sérieux la rapporte, avec une personne nommée ; jamais un chiffre inventé, jamais une promesse
  de gain au lecteur, jamais de trading, de crypto, de paris ni de « revenus passifs ». Les jours sans
  histoire solide, le bot n'en invente pas (essai du 03/12 : aucune sur 120 titres, il n'a rien écrit).
- **Tous les sujets, sauf sa liste (décision du propriétaire, 08/12/2026)**. Il a d'abord écrit qu'il est
  musulman : pour la tech, rester simple et pédagogue ; pour l'actualité, en parler comme un musulman.
  Puis : « tu peux aborder tous les sujets (simplement en respectant la sunna quand nécessaire) mais
  éviter contenu sexuel, jeux d'argent, alcool, porc, drogue, astrologie, crédit à intérêt ». Le compte
  en français peut donc raconter la politique, le monde, la justice ou la religion, sobrement et
  toujours à partir d'un article ; sa liste reste interdite partout. **Limites dites au propriétaire le
  jour même, sans objection de sa part** : rien d'inventé en religion (ni avis, ni texte, ni parole de
  savant sans la source exacte), rien qui appelle à la violence, soutienne un groupe armé ou méprise un
  peuple ou une religion ; le suicide et les violences sexuelles restent hors du compte. Détail en
  section 3 (« Ligne éditoriale »).
- **Appuyer sur ce qui décolle (consigne du propriétaire, 08/12/2026)** : « regarde les posts qui font
  plus de vues et appuie dessus pendant que la tendance fonctionne ». La rédaction en chef voit nos posts
  des 72 dernières heures qui font au moins 1,8 fois notre post moyen (section 4, « Ce qui marche »).
  Il a aussi parlé d'un « cheat code » du moment (reprendre en citation un tweet viral de Dan Koe en
  donnant des conseils d'utilisation), puis : « c'est juste un cheat algorithme du moment, pas besoin de
  se focus que sur ça ». Vérifié le 08/12 : le bot ne peut pas le faire (citer un post n'est plus permis
  par l'API en libre-service depuis le 20/04/2026, offre Enterprise seulement ; les règles de X rangent
  les citations automatiques sous « ni spam ni manipulation » et interdisent de poster sur les tendances
  pour gagner en visibilité), et le code de X ne donne aucun bonus à la citation d'un post viral (une
  citation est classée comme un post original). Une citation faite à la main par lui, avec un vrai
  apport, reste possible.
- **Promesse éditoriale** : *the future is arriving faster than people think*, racontée au grand public
  (une infirmière, un chauffeur de taxi, un étudiant qui joue, un parent, un retraité), pas aux gens de la
  tech. Chaque post s'appuie sur le détail que les gens répéteront le soir. L'émerveillement passe en
  premier, avec un peu d'inquiétude quand l'article en donne. Mots simples, zéro jargon.
  Exemples voulus par le propriétaire : « Claude a dévoilé Fable 5.2 et vous ne vous rendez pas compte à
  quel point il est incroyable et terrifiant à la fois » ; « demain, quand vous jouerez à un jeu vidéo,
  il n'y aura plus besoin de manette ».
- **On donne la nouvelle nous-mêmes** (décision du propriétaire, 14/11/2026) : comme un compte
  d'alertes info, le post dit le fait directement. Jamais le nom du site, du journal ou du forum où le bot
  l'a lue (« TechCrunch reports », « according to The Verge » : refusé). Qui a fait l'annonce ou qui l'a
  dit reste nommé (« OpenAI says »).
- **Image comme AlertesInfos** (décisions du propriétaire, 14 et 15/11/2026, exemples d'AlertesInfos à
  l'appui) : l'image de l'actu est postée **comme la nôtre** — un extrait de 30 s de la vidéo (fichier
  seulement, pas YouTube), sinon la photo (page officielle d'abord, puis l'article lui-même), souvent avec
  une **2e image à côté** : le logo de l'entreprise ou le drapeau du pays (Wikimedia). Jamais une capture
  d'écran d'article (abandonnée le 14/11), jamais le nom, le logo, le bandeau ou le filigrane d'un autre
  média ou d'une agence SUR l'image. Le propriétaire sait que reprendre ces photos n'est pas légal à
  proprement parler et accepte le risque de retraits ; `PRESS_MEDIA_ENABLED=false` revient aux seules
  images officielles. Aucune maquette, aucune carte dessinée pour les posts. Sans image sûre, texte seul.
  Seule exception, voulue par le propriétaire le 23/11/2026 : les **vidéos explicatives animées** (texte
  animé sur la photo de l'actu ou sur un fond bleu nuit, voir section 4).
- **Ce qui marche** (consigne du propriétaire, 23/11/2026) : « insiste seulement sur les posts qui
  marchent, dans le même style, tant que ça marche ; analyse le marché et les tendances à chaque fois ».
  Le bot classe chaque post par sujet, mesure ce qui fait plus de vues et de réactions que d'habitude,
  le dit à la rédaction en chef et montre nos meilleurs posts au rédacteur ; il lit les tendances du jour
  avant chaque choix. Un post prévu sur quatre essaie autre chose. Les sujets pour initiés ne sont jamais
  poussés, même quand ils marchent : la ligne reste le grand public.
- **Mode** : `APPROVAL_MODE=auto`, donc les posts partent sans validation humaine. Telegram sert aux
  rapports et aux commandes. Depuis le 18/11/2026, les réponses aux commentaires sous NOS posts partent
  seules aussi (`COMMENTS_AUTO_REPLY=true`, 3 min pour toucher ❌), et le radar est coupé
  (`RADAR_ENABLED=false` : aucune suggestion utilisée, et c'était le plus gros lecteur payant chez X).
- **Historique** :
  - v1 : navigateur automatisé, abandonnée ;
  - v2 : API officielle X + Telegram ;
  - v3 : cartes dessinées (`0d04a7e`) ;
  - v4 (novembre 2026) : captures façon téléphone, ligne grand public, garde-fous renforcés
    (`7bb6b1b`, `e153686`, `7d5e462`) ;
  - v5 (14/11/2026) : image prise à la source (extrait vidéo, sinon photo officielle) au lieu des
    captures, et le compte donne la nouvelle lui-même (aucun média cité, jamais de lien) ;
  - v6 (23/11/2026) : ce qui marche et tendances du jour (`3c81a52`, `14feb27`), vidéos explicatives
    animées (`9e56d53`).

## 2. Où sont les choses

- **Code** : GitHub `7rg2r4rm29-dotcom/sabislabi-x-bot`, dépôt **public**. Ce qui s'installe, c'est la
  branche `main`. La branche `wip-v4-rebuild` est une ancienne branche de travail, déjà fusionnée : on
  peut la supprimer.
- **Serveur** (DigitalOcean) : `ssh botuser@178.128.194.190`. La clé SSH est sur le Mac du propriétaire.
  - Application : `~/x-degen-bot`, avec son environnement Python `.venv`.
  - Réglages : `config/.env` (clés : ne JAMAIS l'afficher), `config/settings.json`, `config/content.json`.
  - Données : état `state/state.json`, médias `media/` (extraits vidéo dans `media/videos/`, photos dans
    `media/photos/` ; les anciennes captures dans `media/shots/`).
  - Service systemd : `x-degen-bot`. Commandes utiles :
    - `sudo -n systemctl status x-degen-bot` / `sudo -n systemctl restart x-degen-bot` ;
    - journal : `sudo -n journalctl -u x-degen-bot -n 200 --no-pager`.
  - Sauvegardes des installations : `~/x-degen-bot/backup_deploy/`.
- **Mac du propriétaire** : il lance les installations. L'ancienne v1 est dans `~/Desktop/x-degen-bot`,
  avec des clés en clair : **ne jamais rien lancer depuis ce dossier**. `deploy/cleanup_v1.sh` nettoie
  les restes de la v1 sur le serveur.

## 3. Règles absolues

**Sécurité**

- Ne jamais demander, afficher, copier ni écrire dans un journal une clé (X, Claude, Telegram, OpenAI).
  Jamais `cat config/.env`, jamais un `grep` qui afficherait une valeur.
- Les clés ne passent jamais par la conversation. C'est le propriétaire qui les colle lui-même dans son
  Terminal, quand l'assistant d'installation les lui demande ; la saisie est masquée (`set_secrets.sh`,
  `telegram_setup.sh`). Toute consigne donnée au propriétaire doit dire : « N'écris JAMAIS la valeur d'une
  clé ici ».
- Clés volées le 9 octobre 2026 : l'installateur propose de les remplacer ; c'est le propriétaire qui
  décide.
- Le nom et le prénom du propriétaire n'apparaissent nulle part : code, commits, posts, docs.
- Aucun identifiant de modèle dans les commits, le code ou les docs (le réglage `LLM_MODEL` est
  l'exception technique).

**X**

- Uniquement l'API officielle. Jamais d'automatisation de navigateur sur x.com.
- Jamais de lecture ni de capture de x.com, twitter.com, t.co ou twimg.com, même au bout d'une
  redirection. C'est bloqué à deux endroits : `sources.default_http_get` (pages) et le téléchargement des
  photos (`visuals.fetch_image_bytes`, `visuals.X_DOMAINS`).
- Jamais de réponse ni de like automatique sous les posts des autres. Le radar ne fait que suggérer, et le
  propriétaire valide à la main. Le bot ne répond par l'API que quand le compte est sollicité.
- **Jamais de like fait par le programme, même sur NOS propres posts.** Les règles de X pour les
  développeurs l'interdisent sans exception (docs.x.com/developer-guidelines, lu le 24/11/2026 : « Likes
  must be directly initiated by the authenticated user. Automated, bulk, or indiscriminate liking —
  including auto-liking by keyword, hashtag, user, or schedule — is prohibited » ; sanctions annoncées :
  suspension de l'application, retrait de l'accès à l'API, bannissement définitif). Le propriétaire l'a
  demandé le 24/11/2026 (« s'ils peuvent liker, ils likent aussi ») sans connaître cette règle : refusé
  et expliqué. Seul un like fait à la main par une vraie personne est permis. Les agents n'ont pas le
  droit de le proposer non plus (`strategy._RULE_RE`, `STRATEGY_RULES`).

**Ligne éditoriale** (codée dans `bot/filters.py` et `bot/french.py`, et dans les consignes de
`bot/writer.py` et `bot/prompts_fr.py`)

- **Compte en français, sujets ouverts** (`OPEN_TOPICS=true`, décision du propriétaire du 08/12/2026,
  section 1). Jamais, quel que soit le sujet :
  - sa liste : contenu sexuel, jeux d'argent et paris, alcool, porc (même dans une recette), drogue,
    astrologie et voyance, crédit à intérêt (`french.FAITH_RE`, `filters._FAITH_RE`, `BETTING_RE`) ;
  - le suicide et les violences sexuelles (`ALWAYS_RE`) ;
  - aucun conseil médical, juridique ou financier, aucune promesse de gain (voir « Argent » plus bas) ;
  - en religion, rien d'inventé : ni avis, ni « halal » ou « haram », ni verset, hadith ou parole de
    savant sans la source exacte de l'article ; rien contre l'islam, aucune moquerie d'une religion ;
  - rien qui appelle à la violence ou l'excuse, soutienne un groupe armé, traite quelqu'un de mécréant,
    méprise un peuple, une religion, un pays, les femmes ou les hommes ; aucune théorie du complot.

  Tout le reste (politique, monde, conflits, justice, religion, société, économie, crypto comme actu) se
  raconte à partir des articles cités. Un malheur (un décès, un attentat, des victimes de guerre, une
  catastrophe avec des victimes, la maladie grave d'une personne racontée comme un malheur, un crime, un
  procès) se raconte sobrement : sans blague, sans « waouh », sans question finale
  (`prompts_fr.MISFORTUNES`, dans `OFF_LIMITS_OPEN`). Une machine qui aide (implant, prothèse,
  traitement, IA qui repère une maladie, robot qui aide une personne handicapée) n'est pas un malheur :
  elle garde le ton habituel du compte, sans blague, sans promesse de guérison, sans conseil médical
  (`HELPING_MACHINES` ; relecture du 14/12/2026 : la règle sobre aurait refusé nos meilleurs posts, comme
  le GTA joué par la pensée). Le relecteur rend un troisième avis, `safe`, qui refuse dans le doute
  (`FACTCHECK_SAFETY`). Les photos et les vidéos sont jugées avec la liste du propriétaire aussi (porc,
  drogue, astrologie, publicité pour un crédit : `writer._MEDIA_RULES`).
- **Compte anglais, et réponses aux commentaires** : l'ancienne liste fermée — crypto, NFT, trading ;
  politique ; guerres, armée, armes, police ; religion ; morts, catastrophes, drames ; plus la liste du
  propriétaire et aucun conseil (contrôles `strict=True` pour les réponses).
- Chaque fait vient d'un article cité. Deux contrôles :
  - `writer.ungrounded_number` compare les valeurs : « 3 billion » = « 3bn » = « 3,000,000,000 » ;
  - une relecture affirmation par affirmation (`Writer._factcheck`).
- Le compte donne la nouvelle lui-même : jamais le nom du média qui l'a racontée (consigne `NEWS_VOICE`,
  doublée côté code par `filters.news_outlet_cited`, qui couvre toutes les sources de `news_feeds`).
- **Clair avant malin** (compte en français ; demande du propriétaire du 15/12/2026 : « c un peu mystique
  parfois on y comprend pas grand chose ») : quelqu'un qui lit le post une fois, vite, comprend chaque
  ligne, la dernière comprise.
  - Des phrases entières : un fragment court seulement juste après la phrase qu'il complète (« Gratuit. ») ;
    la réaction du compte (« Pratique. Et un peu flippant. »), une liste « → » et « 5 autres ci-dessous. »
    restent permises.
  - « il » ou « elle » seulement quand une seule personne est possible ; chaque personne et chaque produit
    présentés la première fois, avec ce que dit l'article (sinon, ne pas les nommer).
  - Des mots concrets : ce que la chose fait, jamais « elle se met au travail », « un petit outil », « ce
    mode » ; chaque détail dit ce qu'il change pour le lecteur ; pas de prix en yuans ou en yens seul ;
    « en test » dit à la française, le mot de statut gardé (une démo, des essais).
  - Qui donne un chiffre (l'entreprise, le chercheur, jamais le média), et la réserve honnête reste à côté
    du chiffre qu'elle concerne (« non vérifiés »).
  - La dernière ligne se comprend au premier degré : un dernier détail concret (le fait principal reste en
    ligne 1), une réaction vive en mots simples (« Pas de chauffeur à qui se plaindre. ») ou une question.
    Jamais une ligne à décoder (jeu de mots, devinette, ironie, image, surnom : « Patience, colosse. »,
    « La poupée arrive tard. »), ni une date, un prix, une réserve ou une explication.
  - Où c'est écrit : dans les consignes (`prompts_fr` : `INTRIGUE`, `PLAIN_WORDS`, `PLAYBOOK`, `TONE`,
    `STRATEGY_RULES`), chez le relecteur (`FACTCHECK_FRENCH`), chez le juge des versions (`JUDGE_FRENCH`,
    `JUDGE_LAST_LINE`) et après les modèles de style (`analytics.CLEAR_MODELS_FR`). Verrouillé par
    `tests/test_clarity_fr.py`.
- **Le vocabulaire français des interdits** est dans `bot/french.py`, et `bot/filters.py` l'applique
  toujours, en plus de l'anglais (la ligne ne dépend pas de la langue).
- **Argent : raconter, jamais promettre.** Le compte dit ce qu'une vraie personne a gagné d'après un
  article (« d'après lui » quand le chiffre vient d'elle) ; il ne dit jamais au lecteur qu'il gagnera
  quoi que ce soit, ni où mettre son argent. Le code refuse les formules de vendeur (`french.HYPE_RE` :
  « argent facile », « revenus passifs », « Gagnez 5 000 € », « sans effort », « méthode secrète »…), le
  relecteur refuse toute promesse et toute étape de méthode absente de l'article (`FACTCHECK_FRENCH`).
- **Jamais de lien externe** dans les posts (consigne du propriétaire, 14/11/2026 ; même un lien YouTube
  vers une vidéo officielle), ni hashtag ni @mention. 260 caractères pondérés au maximum.
- Les images ne montrent jamais la marque d'un autre média (voir « Image »).

## 4. Architecture (détails dans `DESIGN.md`)

- `bot/sources.py` :
  - 66 flux (`config/settings.json` → `news_feeds`), dont 6 de jeux vidéo depuis le 24/11/2026
    (le sujet qui marche le mieux ; les blogs officiels PlayStation et Xbox en font partie) ;
  - tri des actus : `audience_factor`, `appeal_of`, `top_for` ;
  - bons plans, relecture du 14/12/2026 : « Test » suivi d'un produit (« Test du Galaxy S26 : … ») est
    un banc d'essai, mais « Test Flight 12: SpaceX… » ou « Test COVID-19 : … » restent des actus ; un
    ancien prix (« 699 € au lieu de 899 € ») n'est pénalisé qu'après « à », « : », en début de titre ou
    avec un mot de magasin (chez, Amazon, Fnac, promo, soldes…), jamais pour « ce robot coûte 20 000 € au
    lieu de 100 000 € » ; une baisse de facture, de consommation ou d'émissions n'est pas une promo ;
  - filtres : sujets militaires (`filters.MILITARY_RE`), bons plans (`_SHOPPING_BLOCK_RE`), sujets des
    flux généralistes (`topic_filter`) ;
  - lecteur d'article (`fetch_article_text`, `article_text`) : il garde l'histoire qui suit le titre
    `<h1>`, jamais l'histoire suivante de la page.
- `bot/writer.py` :
  - rédaction en chef (`_pick`, 120 titres au plus), puis lecture des articles retenus ; depuis le
    14/12/2026, elle voit aussi le début de chaque post des 7 derniers jours (`_week_block`, 50 lignes
    et 6 000 caractères au plus, sans redire les textes déjà montrés en entier) avec la règle de ne pas
    raconter deux fois la même histoire dans la semaine, sauf vraie suite (`WEEK_RULE`) ;
  - rédaction (`post-<kind>`, `thread-<genre>`, `hook_options` puis `hook`) ;
  - garde-fous : `filters.publish_problem` (avec `blocked_topic`), `ungrounded_number`, `_echoes_recent` ;
  - relecture par affirmation (`_factcheck`, `_review_post`) ; depuis le 01/12/2026 le relecteur reçoit
    la date du jour, comme le rédacteur (sans elle, « tomorrow » pour « on 26 November » était refusé
    à chaque fois) ;
  - un thread a trois essais (`THREAD_ATTEMPTS` : le texte, puis deux réécritures guidées ; « un peu
    technique » n'est toléré qu'au dernier) ; ses posts se lisent dans l'ordre : un nom est présenté
    une fois, pas dans chaque post ;
  - une histoire « à chaud » retenue puis refusée deux fois n'est plus retentée de la journée
    (`reactive_dropped` dans l'état, dite à la rédaction en chef : « ALREADY TRIED TODAY ») ; à 5
    histoires abandonnées dans la journée, plus de post à chaud avant le lendemain
    (`REACTIVE_MAX_DROPPED_PER_DAY`, `Writer.reactive_spent`) ;
  - la rédaction en chef ne retient jamais une histoire qu'on ne peut pas raconter sans dire que
    quelqu'un est mort (la voix d'un disparu refaite par IA, un hommage) ; la vidéo explicative va
    d'abord au genre d'histoire qui marche (`PICK_BRIEFS["explainer"]`) ;
  - plusieurs versions d'un même post (`POST_VERSIONS`, `_best_version`) : chaque version est écrite
    en voyant les précédentes, avec la consigne de s'en écarter (`_other_versions`) ; les contrôles du
    code écartent les fautives, un second avis classe les autres (`_rank_versions`, appel
    `choose-<kind>`, consigne `POST_JUDGE_PROMPT`), et la relecture suit ce classement ; si aucune ne
    passe, une réécriture guidée, comme avant. Jamais pour un thread (il a déjà ses candidats) ;
  - un post a jusqu'à trois essais (15/12/2026) : quand le 2e a des faits justes mais que le relecteur le
    trouve seulement « trop technique » (pas assez clair : un mot, un « il » ambigu, une fin à décoder),
    un 3e essai le réécrit avec ce reproche (`_only_unclear`) ; si le 3e échoue pour quoi que ce soit
    (refus du code ou du relecteur, Claude ou le relecteur indisponible), le 2e part, comme avant
    (`_keep_unclear`) : jamais un créneau perdu pour ça. Avant, le 2e partait tout de suite (le post du
    prix Nobel, « Il s'est excusé. », signalé par le relecteur et publié quand même). Au 3e essai, un
    texte encore « un peu technique » part (`_after_review`). Vaut aussi pour le compte anglais ;
  - temps de réflexion : `LLM_EFFORT_POST` pour écrire un post et choisir sa version (`_post_effort`),
    `LLM_EFFORT_THREAD` pour un thread, `low` pour choisir l'histoire, `LLM_EFFORT` pour le reste ;
  - consignes : `AUDIENCE`, `INTRIGUE`, `PLAYBOOK`, `NEWS_VOICE`, `PICKS`, `TRUTH`, `PHOTO_RULES`,
    `EDITOR_PROMPT`, `FACTCHECK_PROMPT`, `POST_JUDGE_PROMPT`, `PHOTO_CHECK_PROMPT`.
- **Le compte en français** (`POST_LANGUAGE=fr` sur le serveur, `en` par défaut dans le code ;
  `bot/french.py`, `bot/prompts_fr.py`) :
  - `french.is_french(settings)` ; l'anglais reste le défaut et n'a pas bougé d'une ligne ;
  - consignes : les blocs propres au français (`prompts_fr` : `LANGUAGE`, `AUDIENCE`, `INTRIGUE`,
    `PLAIN_WORDS`, `PLAYBOOK`, `TONE`, `THREAD_RULES`…, écrits en anglais avec des exemples en français)
    remplacent les blocs anglais dans chaque consigne (`writer._in_french`, `_swap`, `_FRENCH_SET`) ;
    `Writer._p(nom)` rend la consigne dans la langue du compte. Si un passage anglais attendu
    disparaît, l'import échoue (au lieu d'une consigne française à moitié faite) ;
  - second pilier : `PICKS_PILLAR` (rédaction en chef), `TRUTH_PILLAR`, `OFF_LIMITS_MONEY`,
    `FACTCHECK_FRENCH` (relecteur), deux genres de thread (`method` « sa méthode, étape par étape »,
    `howto` « une chose utile à faire avec l'IA » : `THREAD_ANGLES_FR`, `PICK_BRIEFS_FR`), deux formes
    d'accroche (`SOMEONE DID IT`, `HOW TO` : `HOOK_SHAPES_FR`), deux sujets (`ai-money`, `how-to`).
    `Writer.thread_plan` en français : une liste dans l'ordre — la formation, l'histoire préférée,
    l'autre histoire (`timely` / `future`) — coupée au nombre de candidats (3 par défaut) ; le genre de
    formation essayé en dernier est noté (`lesson_tried`, `_next_lesson`), pour que `method` et `howto`
    alternent même les jours où rien ne part ; un candidat formation sans histoire solide s'arrête
    tout de suite, sans réécriture ; un thread formation a trois ou quatre étapes, pour tenir en 7
    tweets ; sujets ouverts, le juge des threads n'écarte un candidat que pour la liste du propriétaire,
    le suicide ou les violences sexuelles, un conseil de trading ou un appel à voter (plus pour « de la
    politique » ou « de la crypto ») ; le week-end, la semaine en revue d'abord. La rédaction en chef
    rend une liste vide quand aucune histoire d'argent n'est solide. Les histoires du second pilier
    (`sources.PILLAR_RE`, `is_pillar` : une personne qui gagne de l'argent ou une audience avec l'IA,
    le mode d'emploi d'un outil d'IA) passent en tête des listes des threads et des vidéos
    (`top_for("lesson")`, un tiers de la liste au plus, fraîcheur d'une semaine) et reçoivent le bonus
    de 1,6 (sur le compte français seulement : `audience_factor(…, french=…)`). La précision passe
    avant tout (relecture du 14/12/2026 : sur 1 161 vrais titres, les 19 marqués étaient tous faux —
    salaires, procès, faits divers) : un gain, un âge avec de l'argent ou une audience comptent
    seulement avec un outil d'IA nommé ou « IA » dans le même titre, une audience avec un verbe de
    croissance (atteint, dépasse, cartonne…), jamais une perte, une arnaque, un vol, un procès ou un
    bannissement ; une marque ou une institution n'est pas un créateur ; « Claude Lelouch » n'est pas
    Claude ; un mode d'emploi pour se débarrasser d'un outil ou ouvrir une fuite n'en est pas un. Ces
    histoires sont rares dans la presse : une seule sur les 1 161 titres du 14/12 ;
  - **sujets ouverts** (`OPEN_TOPICS`, vrai sur le serveur, faux par défaut ; décision du propriétaire
    du 08/12/2026, section 1) : `filters.configure(settings)` au démarrage, `filters.open_topics()`.
    Le code ne refuse plus que la liste du propriétaire, le suicide et les violences sexuelles
    (`ALWAYS_RE`), les paris, les promesses de gain (`french.HYPE_RE`), le nom d'un média et le jargon ;
    les réponses aux commentaires et le radar gardent les contrôles fermés (`strict=True`). Consignes :
    `prompts_fr.OFF_LIMITS_OPEN`, `STRATEGY_OFF_LIMITS_OPEN`, et un troisième avis du relecteur, `safe`
    (`FACTCHECK_SAFETY`), qui refuse dans le doute ;
  - réponses aux commentaires en français : la réponse passe le contrôle fermé (`_reply_problem`) et
    la consigne d'argent (`COMMENT_REPLY_MONEY` : rien promettre, rien inventer d'une méthode) ; aucune
    réponse, sans appel à Claude, quand notre post est hors ligne ou que le commentaire touche la liste
    du propriétaire ; ponctuation française, sauf si le commentaire est clairement en anglais
    (`writer._not_english`). La consigne dit que personne ne relit la réponse (elle part seule), et
    Claude ne répond pas sur le porc, la religion (jamais un avis ni un « c'est haram ? »), le crédit, la
    violence, la guerre, l'armée, la police, un décès ou une catastrophe. Voulu : le tri sans appel à
    Claude écarte aussi les commentaires qui parlent de politique ou de religion (grève, gouvernement,
    ministre, élections, prière), puisque les réponses gardent la liste fermée ;
  - contrôles : typographie (`french.typography`, dans `Writer._vet`), chiffres à la française
    (`french.numbers_to_english` ; `ungrounded_number(…, french_text=True)` ; « 250 000 $ » est un
    chiffre, pas deux : `publish_problem(…, french_text=True)`). Depuis le 14/12/2026
    (`_ungrounded_french`) : chaque source est lue dans sa langue ; nombres en lettres, « 12 M€ »,
    « 1,2 Md€ », « 50 k€ » ; « 3 billions » refusé (faux ami : 3 milliards) ; un montant dans une autre
    devise que la source refusé ; un nombre d'abonnés ou de vues de la source ne vaut jamais un
    montant ; « iPhone 17 256 Go » fait deux nombres, « 3 500 € » un seul ; les heures (« à 19 h » =
    « 7 p.m. ») ; titre, résumé et texte de l'article ne se collent plus. Une durée doit être un chiffre
    de la source qui n'est pas une heure (`_is_duration`) : « 12 heures » en toutes lettres, sans « à »,
    « dès », « vers », « jusqu'à » ni nom d'émission devant (« le JT de 20 h »), est une durée ; « 12 h »
    abrégé est une heure, sauf avec un mot de durée (« pendant », « d'affilée », « une batterie de »,
    « un live de »). Une audience ne vaut jamais une somme gagnée, même avec le nom d'une plateforme ou
    dite en nombre de fois (« 250,000 YouTube subscribers », « vue 3 millions de fois », « 2 million
    plays »). Reprise trop proche d'une
    source jugée sans les mots-outils français (`is_too_similar(…, french_text=True)`) ;
  - voix et vidéos : voix `ff_siwis` (la seule voix française du modèle), `voice.spoken_fr` (« l'IA »
    → « l'I A », « ChatGPT » → « Tchat G P T », « 3x » → « 3 fois », « 14 h 30 »), synthèse à partir
    des sons une fois retirées les balises « (en)…(fr) » que le phonétiseur met autour des mots
    anglais (`run_job`, `clean_switch`) ; « 25 °C » → « 25 degrés », guillemets « » retirés pour la
    voix ; à l'écran : `Scene.lang`, « ON VOUS EXPLIQUE », « Abonnez-vous : le futur, expliqué
    simplement. » ; le contrôle d'une vidéo lit chaque écran à part, une ligne par élément, et une
    étiquette reste séparée de son texte (« 13 jours — Anis Ayari », `_screen_texts` ; le 14/12, la
    vidéo du GTA marseillais avait été refusée six fois, dont une parce que « 13 jours Anis Ayari »
    collés se lisaient comme une phrase) ;
  - tendances : Google Trends France (et US), Wikipédia en français (`GOOGLE_GEOS_FR`, `WIKI_URL_FR`) ;
    le rapprochement d'un post avec une tendance lit les accents et ignore les mots-outils français
    (`trends._MATCH_STOP_FR`) ;
  - sources : 11 flux tech français (Numerama, Journal du Geek, Presse-citron, Siècle Digital, Blog du
    Modérateur, Clubic, Les Numériques, ZDNet France, BFM Tech, 20 Minutes, Le Parisien ; 01net retiré
    le 14/12/2026 : son site refusait tous les relevés depuis le 08/12, 169 échecs, page de contrôle
    anti-robots qu'on ne contourne jamais ; il reste dans `french.NEWS_OUTLETS`, donc jamais cité) et 8
    flux « créateurs et modes d'emploi » filtrés sur l'IA (Business Insider, Fast Company, Tubefilter,
    Social Media Today, MakeUseOf, How-To Geek, Lifehacker, Digital Trends) : 66 flux en tout (The Robot
    Report retiré le 15/12/2026, voir section 8) ; mots français dans le tri (`_WOW_RE`, `_INSIDER_RE`)
    et les bons plans ; threads et vidéos puisent dans 7 jours d'actu (`scheduler.news_hours`,
    `LESSON_NEWS_HOURS`) ;
  - `STATS_SINCE` (`utils.line_start`, posé à l'installation) : « ce qui marche », le choix des formats
    et l'agent d'analyse ne regardent que les posts publiés depuis (`Analytics._posts`), et les
    consignes décidées pour l'ancienne ligne ne sont plus suivies (`Strategist.memo`). Tant qu'il y a
    moins de 5 posts mesurés : jours fixes (`THREAD_SLOTS`, `EXPLAINER_SLOTS`) et aucune note « ce qui
    marche » ; l'agent d'analyse attend 20 posts mesurés.
- `bot/visuals.py` (image comme AlertesInfos) :
  - pages officielles de l'histoire (`source_pages`) : flux officiel, ou lien de l'article de presse que
    Claude désigne (`article_links`, `is_source_url`, `Writer.pick_official_link`) ; puis les articles
    eux-mêmes (`article_pages`, si `PRESS_MEDIA_ENABLED`) ;
  - 2e image (`identity_image`, Wikidata P154 logo / P41 drapeau, l'actuel, sur Commons) choisie et
    vérifiée par Claude (`Writer.identity_plan`, `Writer.identity_is_right`), jamais avec une vidéo ;
  - vidéo d'abord (`lead_video_url`, fichier seulement) : téléchargée (`fetch_video_file`), extrait de
    30 s par ffmpeg du paquet imageio-ffmpeg (`make_clip`), trois images regardées par Claude
    (`clip_frames`, `Writer.video_is_usable`) ; publiée par `XClient.upload_video` (envoi par morceaux) ;
  - sinon la photo de la page officielle (`lead_image_url`, `photo_credit`, `credit_problem`, JPEG
    propre, `Writer.photo_is_usable`) ;
  - en mode prudent (`PRESS_MEDIA_ENABLED=false`), crédit d'agence refusé d'office ; téléchargements
    bornés, jamais X ni une adresse privée (`public_host`) ; au moindre doute, texte seul.
- **Ce qui marche** (`bot/analytics.py`, 23/11/2026) :
  - sujet de chaque post (`TOPICS`, `published[*].topic`), classé par Claude en un appel court
    (`Writer.label_topics`, `label-topics`) toutes les 6 h au plus (`ensure_topics`, optionnel) ;
  - `what_works()` : portée par sujet, accroche, type et format, comparée à **notre post moyen**
    (`_measure` ; avant le 01/12/2026 : à la médiane, que la moyenne dépasse toujours puisqu'un like
    vaut 30 vues — tout « marchait », rien ne « tombait à plat ») ; `post_score` = vues + 30 par
    interaction, poids divisé par deux tous les 7 jours, deux posts moyens imaginaires par groupe, un
    post viral compté 4 fois un post habituel au plus ;
  - **la suite d'un thread n'est pas une réponse** (`analytics._self_reply`, 01/12/2026) : X compte le
    2e post d'un thread comme une réponse au 1er ; elle est retirée partout (`_m`), sinon chaque thread
    gagnait 30 points d'office ;
  - `editor_notes()` pour la rédaction en chef (sujets qui marchent ≥ 1,15x sur 2 posts, qui tombent à
    plat ≤ 0,85x sur 3 posts, meilleurs posts), `style_notes()` pour le rédacteur (nos 3 meilleurs posts
    en entier, accroches qui marchent) ; jamais les sujets pour initiés (`OFF_LINE_TOPICS`) ;
  - `Bot._context` avant chaque rédaction : 3 posts prévus sur 4 suivent ce qui marche, le 4e essaie
    autre chose (`STYLE_TEST_SHARE`, noté `meta.style_test`) ; « à chaud » et 🔄 suivent toujours, et
    depuis le 01/12/2026 les threads et les vidéos aussi (`NEVER_A_TEST` : ce sont nos deux meilleurs
    formats et les plus chers ; seuls les posts simples servent d'essai).
  - **appuyer sur ce qui décolle** (consigne du propriétaire, 08/12/2026 ; `Analytics.momentum_notes`,
    dans `Bot._context`) : la rédaction en chef voit nos posts des 72 dernières heures qui font au moins
    1,8 fois notre post moyen et 50 vues (3 au plus, `MOMENTUM_*`), pour reprendre le même genre
    d'histoire tant que ça marche ; jamais pour un post d'essai, qui cherche autre chose. La note ne
    passe jamais devant une règle et n'apporte jamais d'émerveillement à un sujet sobre : un post qui
    décolle sur un malheur n'est pas une raison d'en chercher un autre ;
  - **contexte de la rédaction en chef** (`writer.editor_context`, `gather_editor_context`, le même pour
    le bot en service et pour `--preview`) : consignes de l'agent d'analyse, posts qui décollent, ce qui
    marche, puis les tendances, 6 000 caractères au plus (`EDITOR_CONTEXT_MAX`). Seules les tendances
    sont raccourcies, en lignes entières (avant le 14/12/2026, la limite de 4 500 coupait les consignes
    de l'agent, placées en dernier) ;
  - **modèles de style** (`style_notes`) : nos 3 meilleurs posts simples, pris dans tout le classement
    (`what_works()["models"]`), jamais le 1er tweet d'un thread ni un texte qui renvoie plus bas
    (« ci-dessous », « more below » : `_POINTS_BELOW`). Sur le compte en français, une ligne suit les
    modèles : on prend leur genre d'histoire, leur première ligne, leurs mots simples, jamais leurs
    fragments ni leurs fins à décoder (`CLEAR_MODELS_FR`, 15/12/2026 : « Patience, colosse. » était l'un
    des trois modèles, avec la consigne d'imiter leur « rythme »).
- **Le format suit les résultats** (`FORMAT_AUTO`, vrai sur le serveur, faux par défaut ; consigne du
  propriétaire, 24/11/2026 : « en fonction des résultats des posts et des trends tu analyses tout le
  temps pour ajuster […] visuel ou textuel, peu importe, choisis la meilleure option à chaque fois […]
  essaye de toujours rester dans le top ») :
  - chaque jour, le **grand créneau** (celui du post « le futur arrive » : 14 h 30) reçoit la vidéo
    explicative, le thread ou le post. Un format encore peu publié est d'abord essayé 3 fois
    (`FORMAT_MIN_TRIES`, en comptant ce qui est prévu sans être publié : `Bot._pending_formats`) ;
    ensuite, tirage au sort pondéré par le carré de la portée de chaque type (`Analytics.choose_format`,
    `format_shares`), jamais moins d'un passage sur dix (`FORMAT_MIN_SHARE`). Le tirage est figé par la
    date et le plan noté dans l'état (`format_plan`) : décidé une seule fois, la veille ou le jour même
    avant la première rédaction (trop tard, pas assez de chiffres ou erreur : jours fixes ce jour-là) ;
  - un format qui bat **nettement** un post d'actu (au moins 1,3 fois sa portée sur 4 posts mesurés :
    `second_format`) remplace aussi le premier post d'actu assez loin des autres (19 h). Le nombre de
    posts par jour ne change jamais ;
  - sans histoire assez solide pour une vidéo ou un thread, **un post prend sa place** au lieu de faire
    sauter le créneau (`Bot._fallback_kind` : « le futur arrive » au grand créneau, « l'histoire du
    jour » ailleurs) ;
  - photos de l'actu : coupées seulement sur un écart net (`photo_advice` : au plus 0,70 fois le texte
    seul, sur 12 posts mesurés de chaque sorte ; remises à 0,85 ; décision notée dans `photo_policy`).
    Les posts d'essai gardent la photo, l'extrait vidéo de l'actu reste toujours ;
  - une seule « semaine en revue » par week-end, même avec un thread chaque jour
    (`Writer._weekly_recap_done`) ;
  - `THREAD_SLOTS` et `EXPLAINER_SLOTS` disent quels formats sont permis et servent de repli ; `/plan`
    affiche « 🎯 Formats … » avec la raison ; le journal dit « Formats du … » ;
  - sur les vrais chiffres du 24/11 : thread 1,69x (7 posts mesurés), post d'actu 1,03x, « le futur
    arrive » 0,91x, vidéo pas encore mesurée. Donc vidéo à 14 h 30 les 25, 26 et 27/11 (3 essais), et un
    thread à 19 h chaque jour tant qu'il reste prouvé. Photos : 1,16x contre 1,37x en texte seul (rapport
    0,85 : rien de net, elles restent). Un thread coûte 0,8 à 1 $ de Claude : environ 10 $ de plus par
    mois. Les sondages restent réservés au post « le futur arrive » (voulu : un post d'actu a sa photo).
- **L'agent d'analyse** (`STRATEGY_ENABLED`, vrai sur le serveur, faux par défaut ; `bot/strategy.py`,
  `bot/algo.py` ; consigne du propriétaire, 24/11/2026 : « pas besoin de passer ici, analyse avec les
  agents et prends les bonnes décisions, tout est question de trend, de chiffre et d'algorithme ») :
  - **tous les trois jours** (`strategy.EVERY_DAYS`, entre 7 h et 23 h, dans un tour sans rédaction :
    `Bot.maybe_strategy`), sans personne. Le code réunit : la feuille de chiffres
    (`Analytics.figures_sheet` : portée par sujet, type, format, accroche, heure, jour, longueur, fin de
    post, chiffre ou nom connu en première ligne, tendance sur 7 jours, meilleurs et moins bons posts,
    chaque chiffre avec son nombre de posts), **l'algorithme de X** et les tendances du jour (veille du
    marché comprise) ;
  - **l'algorithme de X** (`AlgoWatch`, consigne du propriétaire, 24/11/2026 au soir : « surtout, ils
    analysent bien les algorithmes et repèrent ce qui marche, ils sont plusieurs pour ça donc ils doivent
    s'adapter aux trends et à l'algorithme X »). Tout se lit dans le dépôt public `xai-org/x-algorithm`,
    sur raw.githubusercontent.com (jamais x.com), que X modifie presque chaque jour :
    - **chaque jour, gratuitement** (`refresh`, via `Strategist.watch` à chaque tour) : le journal
      « Notable Updates » du README et les poids du classement (`home-mixer/params/param.rs`). Ce qui a
      changé est noté (`algo_watch.changes`, `weights_changed_at`, `updates_changed_at`) ;
    - **l'agent spécialiste** (`AlgoWatch.make_brief`, `Writer.algo_brief`, appel `algo-brief`,
      réflexion longue, environ 0,30 $) lit dix fichiers du code (`algo.BRIEF_FILES` : README,
      paramètres, calcul du score `xai-value-model/scoring.rs` et `weights.rs`, « démarrage à froid »
      `home-mixer/scorers/author_cold_start.rs`, fil vidéo, filtre des doublons, règles de sanction) et
      rend un mémo en huit rubriques (ce qui est récompensé, puni, comment un auteur peu vu est traité,
      plusieurs posts du même auteur, photos et vidéo, ce qui fait filtrer un post ou un compte, ce qui a
      changé, ce que ça veut dire pour nous), avec le nom et la valeur de chaque réglage. Consigne
      stricte : seulement ce que disent les fichiers, jamais ses souvenirs. Refait quand X a changé un
      poids ou son journal, sinon une fois par semaine, jamais deux fois en 20 heures ;
    - **l'analyse n'attend plus trois jours** quand X change quelque chose (ou tant que le spécialiste
      n'a jamais lu le code) : `Strategist.due` la relance dès 20 heures après la précédente ;
    - le mémo est donné à l'analyste ET au relecteur (`AlgoWatch.block`), et son résumé en français au
      propriétaire (« 🔬 L'algorithme de X, relu par l'agent spécialiste ») ;
  - **l'analyste** (`Writer.strategy_review`, appel `strategy`, réflexion longue) propose au plus 5
    consignes pour le choix des histoires, 5 pour l'écriture et une idée pour les posts d'essai, chacune
    avec son fondement (nos chiffres, l'algorithme ou les tendances) et ses chiffres ;
  - **le code écarte** (`strategy.directive_problem`) ce qui touche aux règles (liens, hashtags,
    mentions, réponses sous d'autres comptes, nombre de posts, sujets pour initiés, sujets interdits,
    certaines tournures d'argent : `_money_push`, voir section 8 au 15/12/2026), ce qui repose sur moins
    de 5 posts, ce qui tient à l'actu du jour (une consigne vit plusieurs jours) ;
  - **le relecteur** (`Writer.strategy_check`, appel `strategy-check` : statisticien strict et gardien
    des règles) revoit chaque consigne restante ; ce qu'il refuse est écarté. Analyste muet, relecteur
    muet ou trop peu de posts (moins de 20) : les consignes précédentes restent ;
  - ce qui reste est noté dans l'état (`strategy`, historique `strategy_history`), lu avant chaque post
    par la rédaction en chef (`editor_block`, via `Bot._context`) et par le rédacteur (`writer_block`, via
    `Bot._perf`), jamais par un post d'essai (qui reçoit l'idée d'essai : `test_block`). Suivies 10 jours
    au plus. Elles affinent, sans jamais passer devant les règles ni les contrôles de chaque post ;
  - **le nombre de posts par jour** (`bot/limits.py`, accord du propriétaire, 24/11/2026 : « il peut
    régler même les limites de post si nécessaire, pas de problème […] juste pour l'argent fais
    attention, pour le reste analyse les situations et prends les bonnes décisions ») : l'analyste peut
    aussi changer, d'un cran par analyse, le nombre de posts prévus (un de moins ou un de plus que
    `POST_SLOTS` : 2 à 4 sur le serveur ; un de moins = le dernier post d'actu saute, un de plus = un
    post d'actu à 9 h) et le plafond des posts « à chaud » (1 à 5). **L'argent d'abord, dans le code**
    (`PostLimits.afford`) : au rythme des 7 derniers jours plus 0,45 $ par post ajouté, un mois entier de
    Claude doit rester sous 80 % du plafond (156 $ sur 195), et l'API X sous 90 % du sien ; sinon la
    hausse est refusée avant même le relecteur. Le relecteur juge ensuite si les chiffres la justifient.
    Une décision s'applique le lendemain (`post_limits` dans l'état ; `Bot._occurrences` et
    `maybe_reactive` lisent `PostLimits`). Baisser est toujours permis. Essai réel du 24/11 : l'analyste
    a proposé de passer de 3 à 2 posts prévus, le relecteur a refusé (« les posts d'actu sont dans la
    moyenne, 0,99x : rien ne justifie d'en couper un ») ;
  - le propriétaire reçoit un message Telegram silencieux « 🧠 Analyse automatique » : ce que montrent
    les chiffres, les décisions en français, ce que X a changé. Rien à valider ;
  - **suivre les tendances, mesuré** : chaque post note s'il colle à une tendance du jour
    (`TrendWatch.match` : mots ou sigle d'une recherche Google qui monte ou d'une page Wikipédia très
    lue, comparés au texte du post et aux titres de ses sources ; `Bot._mark_trend` → `meta.trend` →
    `fmt.trend`, noté depuis le 24/11/2026). La feuille de chiffres dit donc si les posts « liés à une
    tendance » font mieux que les autres : l'analyste décide sur des chiffres s'il faut y coller plus ;
  - coût mesuré : 0,18 à 0,25 $ par analyse, plus 0,30 $ quand le spécialiste relit le code : 4 à 5 $
    par mois en tout. `--preview strategy` lance le tout pour de vrai sur une copie de l'état, sans rien
    appliquer ;
  - **essais réels du 24/11** : au 1er, une consigne contredisait la règle « tout est dans la ligne 1 »
    (« garder le fait clé pour la fin »), une autre poussait l'actu du jour (GTA VI) pour trois jours, et
    le résumé citait une consigne refusée → l'analyste et le relecteur connaissent maintenant la façon
    d'écrire du compte (`STRATEGY_RULES`), les consignes liées au jour sont refusées, le résumé ne parle
    que des chiffres. Au 2e : 3 consignes de choix (les exploits concrets d'IA avant les annonces de
    fonctions, 1,67x contre 1,00x ; ce qui change la journée de quelqu'un, 1,43x ; les sujets que le
    public cherche déjà de lui-même), 1 d'écriture (dire qui ça touche, pour qu'on le transmette : le
    partage par lien pèse 20, par message 5, un like 0,7), 2 refusées par le relecteur (« ouvrir sur un
    chiffre » : écart de 17 % et formule unique ; « viser 120 à 160 caractères » : du bruit).
- **Veille du marché** (`TrendWatch.refresh_market`, `MARKET_WATCH_ENABLED`, 23/11/2026) : voir
  section 8.
- **Tendances du jour** (`bot/trends.py`, `TrendWatch.block()`, `TRENDS_ENABLED`) : recherches Google
  qui montent (US, UK), pages Wikipédia les plus lues la veille, première page de Hacker News, annonces X
  les plus aimées (cache déjà payé) ; gratuites, une fois par heure ; données à la rédaction en chef
  seulement (`Writer.set_editor_context`), jamais au rédacteur : ce n'est pas une source de faits.
- **Vidéos explicatives animées** (`bot/explainer.py`, `Writer.draft_explainer`, 23/11/2026) :
  - `EXPLAINER_SLOTS` (vide par défaut) ; la vidéo prend la place du post prévu à moins d'1 h ; un jour
    de thread, le thread passe avant ; rédigée 1 h 30 avant en mode auto ;
  - script de Claude (`EXPLAINER_PROMPT`) : titre, 2 à 5 scènes (`fact`, `steps`, `compare`,
    `quote`), fin, post de 200 caractères ; contrôlé comme un post (`publish_problem` sur chaque écran,
    `ungrounded_number`, auteur d'une citation jamais un média `names_news_outlet`, mise en page réelle
    `layout_problem`, relecture `_factcheck`), une réécriture guidée, sinon créneau sauté ;
  - animée par Pillow + ffmpeg (1080 × 1350, 24 i/s, 30 à 60 s) : photo de l'actu nette sous le titre
    puis floue sous les explications, sinon fond bleu nuit ; 55 à 85 s de fabrication sur le serveur ;
    vidéo impossible → la photo, sinon texte seul ; `--preview explainer` pour voir ;
  - **voix off** (accord du propriétaire, 23/11/2026 : « Oui, ajoute-la ») : `bot/voice.py`, modèle
    Kokoro (licence Apache 2.0) lu par le paquet `kokoro-onnx==0.6.1` sur le processeur, dans un
    processus à part (`python -m bot.voice`). Fichiers du modèle dans `~/xbot-models/kokoro/` (HORS du
    dossier du bot) : `kokoro-v1.0.onnx` (325 Mo) et `voices-v1.0.bin` (28 Mo), de
    github.com/thewh1teagle/kokoro-onnx (« model-files-v1.0 »), empreintes dans `voice.MODEL_SHA256` ;
    nouveau serveur : `bash ~/x-degen-bot/deploy/install_voice.sh`. Réglages : `EXPLAINER_VOICE_ENABLED`
    (vrai sur le serveur, faux par défaut), `EXPLAINER_VOICE` (`af_heart` par défaut, la mieux notée ;
    28 voix anglaises, par exemple `am_michael` pour un homme), `VOICE_MODEL_DIR`. **Voix gardée par le
    propriétaire le 24/11/2026** (« Garde cette voix ») : `af_heart`, une voix de femme américaine ; ne
    plus lui poser la question. Ce qui est dit = ce
    qui est écrit (`explainer.narration` : titre, texte, étapes, côtés, « As X put it: … », fin, puis
    « Follow for the future, explained. ») : rien de nouveau à relire. Seuls les signes sont écrits en
    toutes lettres pour la voix (`voice.spoken`, 24/11/2026) : elle disait « dollar twenty-nine
    thousand… » pour « $29,990 », « G T A V I » pour « GTA VI », « three ex » pour « 3x », « V S » pour
    « vs. » (vérifié sans l'écouter, sur les sons que le modèle calcule : `Kokoro.tokenizer.phonemize`).
    Désormais « 29,990 dollars », « GTA 6 », « 3 times », « versus », unités en mots, flèches retirées ;
    l'écran garde le texte d'origine. Les scènes se calent sur la voix
    (`voice_timing` : 0,3 s avant, 0,35 s entre deux phrases, 0,6 s après ; chaque étape apparaît quand
    elle est dite), piste mise en place par `narration_track`, AAC 128 k. Au-delà de 120 s, ou au
    moindre problème : vidéo sans voix. Mesuré le 23/11 : 30 s de voix calculées en ~65 s, 670 Mo de
    mémoire au plus ; vidéo de 38 s faite en 177 s en tout ; volume moyen −26 dB. `--check` dit une
    phrase d'essai (« ✅ Voix off : prête »).
- Les autres modules :
  - `bot/scheduler.py` : créneaux, posts « à chaud », 🔄 nouvelle version ;
  - `bot/approvals.py` : Telegram ;
  - `bot/publisher.py` : API X ;
  - `bot/analytics.py` : statistiques, rapports, notes de performance données à Claude ;
  - `bot/main.py` : ligne de commande ;
  - `bot/state.py`, `bot/config.py`, `bot/llm.py`.
- **Rythme du serveur** (choix du propriétaire, 18/11/2026 au soir ; réglé dans `config/.env`, les défauts
  du code sont restés à 2 posts, 2 threads, 1 post à chaud). Depuis le 24/11/2026 au soir
  (`FORMAT_AUTO=true`), les heures et le nombre de posts restent ceux-ci, mais les JOURS de thread et de
  vidéo ne servent plus que de repli : le format de chaque jour suit les résultats (voir plus haut) :
  - `POST_SLOTS=tip@14:30,news@19:00,news@23:00` (« le futur arrive », « l'histoire du jour », une 2e
    histoire à 23 h = l'après-midi aux États-Unis) ;
  - `THREAD_SLOTS=tue@14:30,thu@14:30,sun@16:00` (le jeudi est un thread « histoire », comme le mardi) ;
  - `EXPLAINER_SLOTS=mon@14:30,wed@14:30,fri@14:30` depuis le 23/11/2026 : vidéo explicative à la place
    du « futur arrive » (le plus faible des posts prévus : 0,95x) ; le « futur arrive » ne reste que le
    samedi ;
  - post « ça vient de tomber » : `REACTIVE_MAX_PER_DAY=3`, entre 12 h et 23 h 30. Depuis le
    19/11/2026, l'actu chaude est regardée toutes les 15 min (`REACTIVE_CHECK_EVERY_MINUTES=15`, 30
    avant) et Claude peut être interrogé 30 fois par jour (`REACTIVE_MAX_CHECKS_PER_DAY=30` ; à 6, le
    plafond tombait vers 20 h 30 et le bot ne voyait plus les annonces du soir). La mémoire des flux
    suit l'intervalle (`NewsHub._cache_ttl`) ; les comptes X restent lus toutes les 2 h au plus.
    Un post à chaud peut partir près d'un post prévu : 10 min d'écart (`REACTIVE_SLOT_GAP_MINUTES=10`,
    accord du propriétaire le 19/11/2026 ; `Bot._slot_gap`). Avec les 60 min d'avant, l'actu chaude
    n'était regardée ni de 13 h 30 à 15 h 30, ni de 18 h à 20 h, ni après 22 h : une annonce américaine
    de 19 h attendait 20 h. Entre deux posts à chaud, l'écart reste de 60 min
    (`REACTIVE_MIN_GAP_MINUTES`).
  - Sans histoire assez forte, un créneau est sauté exprès. Si Claude tombe pendant la rédaction, le
    créneau est rédigé à son retour.
- **La qualité avant le nombre** (choix du propriétaire, 19/11/2026) : il a demandé s'il fallait
  dépenser tous les crédits Claude avant qu'ils expirent ; réponse retenue : pas en publiant plus (il
  faudrait une vingtaine de posts par jour, donc des posts faibles), mais en faisant mieux. Sur le
  serveur : `POST_VERSIONS=3` (chaque post écrit en trois versions, un second avis garde la meilleure),
  `LLM_EFFORT_POST=high` (plus de réflexion pour l'écrire), et l'actu chaude regardée plus souvent
  (ci-dessus). Réglages posés par `deploy/migrate_env_v2.sh` ; les défauts du code restent une
  version, pas de réglage de réflexion, 6 vérifications, 30 min. Le nombre de posts ne change pas.
- Modèle : `LLM_MODEL` (par défaut `claude-opus-5-5`). Coût Claude mesuré : environ 1,10 $ par jour
  jusqu'au 18/11 (2 posts, une version) ; 1,37 $ le 18/11 (4 publications). Avec la qualité du 19/11,
  un post coûte 0,25 $ quand la première version passe la relecture, 0,38 $ mesuré dans le pire cas
  (trois versions refusées puis une réécriture). Mesuré ensuite : 2,59 $ le 19/11 (réglages posés à
  16 h 13), 2,99 $ le 20/11, 2,69 $ le 21/11, soit environ 85 $ par mois. Budget X :
  `X_BUDGET_DAILY_USD` / `X_BUDGET_MONTHLY_USD`.
- **Budget Claude : 195 $ par mois au plus** (consigne du propriétaire, 18/11/2026 au soir ; 35 $ le
  matin même ; `CLAUDE_BUDGET_MONTHLY_USD=195` dans le `.env` du serveur, défaut du code 35, codé dans
  `bot/llm.py`) : tout est compté, essais à la main compris
  (`LLM(…, manual=True)` → `state/llm_manual_usage.json`) ; l'optionnel (radar, posts à chaud, réponses
  aux commentaires) cède le premier ; alerte Telegram à 80 % ; arrêt au plafond jusqu'au 1er.
  Un `--preview news` coûte 0,25 à 0,40 $ (`tip,news` : le double) : compté dans le plafond, donc à
  garder pour vérifier un vrai changement de la rédaction.
- **Qui paie Claude** : la clé du bot est dans l'organisation individuelle du propriétaire sur la console
  Claude (platform.claude.com). Depuis le 18/11/2026 elle reçoit chaque mois les 200 $ de crédits API
  compris dans son forfait Claude Ultra (gratuits, expirent à chaque cycle : le premier lot le 13/12/2026).
  Plus de recharge à faire tant que le forfait Ultra est actif.
  - **Jamais la carte du propriétaire pour Claude** (sa consigne, 18/11/2026) : la recharge automatique
    de la console est coupée et doit le rester ; ne jamais acheter de crédits Claude pour le bot. À crédit
    épuisé, l'API refuse, le bot prévient sur Telegram et attend. (L'API X, elle, est payée par sa carte
    chez X : d'où le radar coupé, pour que la dépense X n'augmente pas avec le nouveau rythme.)
  - Ces crédits sont partagés par TOUT le compte API (toutes les clés, tous les projets) : le bot peut en
    prendre 195 $, presque tout.
  - La limite de dépenses de l'organisation, côté console, est restée à 500 $ **exprès** : elle
    s'applique à tout le compte, et le propriétaire veut que les 35 $ ne concernent que le bot (18/11).
    Ne jamais limiter l'espace « Default » : il sert à ses autres projets.
  - **Le bot a son propre espace de travail, « Bot X », limité à 195 $ par mois côté console** (35 $
    jusqu'au 18/11/2026 au soir)
    (Dépenses et utilisation → Limites de dépenses → Limites de l'espace de travail ; créé le
    18/11/2026). C'est une deuxième barrière : le compteur du bot (un peu pessimiste) s'arrête
    normalement le premier. La console ne compte dans « Bot X » que depuis le 18/11 : les 18 $ du début
    de novembre sont passés par l'ancienne clé, dans « Default ».
  - **Clé du bot : « bot-x-serveur »**, créée le 18/11/2026 dans l'espace « Bot X », **sans date
    d'expiration**. Vérifié le 18/11 : `--check` au vert, le service a écrit avec elle (appel du
    radar à 10 h 32), et la console compte bien sa dépense dans « Bot X ».
    C'est la seule clé du compte : les deux anciennes (« sabislabi-bot » du 27/10, qui expirait le
    26/11, et « sabislabi-bot-octobre » du 21/10, toutes deux dans « Default ») ont été supprimées
    le 18/11, avec l'accord du propriétaire.
  - Remplacer seulement la clé Claude (ce qui a marché le 18/11) : sur la console, Clés API → « Créer
    une clé » → « Continuer avec une clé API » ; nom, Expire « Jamais », Portée « Bot X ». L'assistant
    peut remplir le formulaire, mais c'est le propriétaire qui clique sur « Créer une clé » et qui copie
    la clé (l'assistant ne regarde plus la page tant qu'elle peut afficher la clé). Il la colle lui-même
    dans son Terminal avec
    `ssh -t botuser@178.128.194.190 'bash ~/x-degen-bot/deploy/set_secrets.sh ANTHROPIC_API_KEY'`
    (saisie masquée). Ensuite : un petit appel d'essai, `sudo -n systemctl restart x-degen-bot`,
    désactiver l'ancienne clé, puis `--check`.

## 5. Commandes utiles

- **Tests** : `python -m pytest -q -p no:cacheprovider`. Ils ne touchent jamais le réseau ; Claude, X et
  Telegram sont simulés (pages, photos et vidéos aussi ; les tests de découpage lancent le vrai ffmpeg sur
  une vidéo fabriquée sur place ; Wikimedia aussi ; les vidéos explicatives sont fabriquées en petit avec
  le vrai ffmpeg) ; 6 664 tests sur le Mac au 16/12/2026 (sans ceux de l'installateur), 6 695 sur le serveur. Sur le Mac, les tests
  de l'installateur (`tests/test_deploy_scripts.py`) sont sautés, faute de `flock` : pour les voir avant
  d'installer, envoyer une copie du code dans un dossier temporaire du serveur et y lancer pytest avec
  le `.venv` du bot (4 min 30), ou lancer ceux de `migrate` sur le Mac avec un faux `flock` dans le PATH.
- **Sur le serveur** (`cd ~/x-degen-bot`, puis `.venv/bin/python -m bot.main …`) :
  - `--check` : clés, Telegram, API X, Claude, photo d'essai mise au propre, extrait d'une vidéo d'essai ;
  - `--preview tip,news` (ou `thread`, `reactive`, `explainer`) : brouillons, rien n'est publié
    (`explainer` fabrique la vidéo pour de vrai et l'envoie sur Telegram) ;
  - `--preview strategy` : l'agent d'analyse pour de vrai (0,20 $), sur une copie de l'état ; rien n'est
    appliqué ni envoyé. Pour essayer une version pas encore installée : la copier dans un dossier
    temporaire du serveur et la lancer avec `XBOT_ENV_FILE=~/x-degen-bot/config/.env` et
    `--state ~/x-degen-bot/state/state.json` (c'est ce qui a été fait le 24/11) ;
  - `--report` : les chiffres ;
  - `--once <plan|publish|comments|radar|reactive|metrics|daily|weekly|poll>` : une seule étape.
- **Telegram** : `/statut`, `/plan`, `/budget`, `/pause`, `/reprendre`, `/note <un fait réel>`, `/aide`.

## 6. Installer une mise à jour (la procédure qui marche)

1. Modifier, lancer TOUTE la suite de tests (verte), puis commit et push sur `main`.
2. Sur le Mac, une seule ligne :
   `curl -fsSL https://raw.githubusercontent.com/7rg2r4rm29-dotcom/sabislabi-x-bot/main/deploy/install_from_github.sh | bash`
   (ou, depuis un clone : `bash deploy/push_from_mac.sh`). L'assistant :
   - envoie le code ;
   - teste les clés déjà installées (`precheck.sh`) ;
   - installe (`deploy.sh`) : bibliothèques, tests sur le serveur, sauvegarde, `--check` réel,
     redémarrage, et retour arrière automatique en cas d'échec.
   - La question finale (« remplacer aussi tes clés ? ») se règle avec Entrée, qui vaut non.
3. Depuis une session Claude Code sur le Mac, ces questions n'attendent pas de clavier :
   `XBOT_NO_TTY=1 bash deploy/push_from_mac.sh < /dev/null` répond « non » partout. Si une clé ne marche
   pas, s'arrêter, et laisser le propriétaire relancer lui-même la commande dans son Terminal pour la
   coller.
4. `deploy.sh` lance toute la suite de tests sur le serveur. Un test qui dépend d'un outil absent du
   serveur fait donc échouer l'installation : le protéger avec `pytest.mark.skipif`. De même, une limite
   de temps dans un test doit tenir compte du serveur : un seul processeur, partagé avec le bot pendant
   l'installation, environ neuf fois plus lent que le Mac (mesuré le 15/12/2026 : 0,18 s sur le Mac,
   1,65 s sur le serveur pour le même calcul).
5. Réglages modifiés à la main sur le serveur : ils sont gardés, et la nouvelle version est posée à côté
   (`….nouveau`). Exception : `news_feeds`, toujours mis à jour (la liste va avec la ligne éditoriale).
6. Après l'installation, vérifier `--check`, le journal du service et le premier post publié (texte et
   image).

## 7. Travailler avec le propriétaire

- Écrire en **français simple, sans jargon**.
- **Le propriétaire ne va JAMAIS sur Telegram** (il l'a dit le 24/11/2026 : « pas la peine de msg sur
  Telegram, je vais jamais dessus »). Ne jamais compter sur Telegram pour l'informer, ne rien lui
  proposer d'y faire (boutons, commandes, rapports). Les messages du bot y partent quand même, alertes
  comprises (crédit Claude épuisé, clé refusée, plafond atteint) : **il ne les verra pas**. Tout ce
  qu'il doit savoir se dit ici, dans la conversation. Une panne peut donc durer jusqu'à sa prochaine
  session : vérifier l'état du service à chaque session, sans attendre qu'il le demande.
- **Faire le travail soi-même, de bout en bout** : code, tests, push, installation quand l'accès existe,
  vérification. Ne pas lui demander de faire à la main ce que les outils permettent de faire.
- Le **consulter seulement** pour :
  - une dépense (X Premium, budget publicitaire…) ;
  - une action irréversible (suppression, résiliation) ;
  - un choix qui lui appartient vraiment (prix, offre, nom).
  Pour tout le reste : décider, faire, vérifier, puis dire ce qui a été fait.
- Quand un accès manque : chercher d'abord comment l'obtenir. Ensuite seulement, expliquer simplement ce
  qui manque et demander l'autorisation précise.
- Vérifier avant d'annoncer « c'est fait » ; dire franchement ce qui n'a pas marché.
- **Git** :
  - messages de commit en anglais, courts ;
  - pas de pull request sauf demande ;
  - pousser souvent (un travail non poussé peut être perdu si la session est réinitialisée).
  - Sur le Mac, le clone est `~/Documents/sabislabi-x-bot`. Il pousse avec une clé de déploiement propre à
    ce dépôt (`~/.ssh/sabislabi_x_bot_github`, « Mac - push to main » dans les réglages GitHub, écriture
    permise), déjà branchée dans la config git du clone (`core.sshCommand`, `pushurl` en SSH). Auteur des
    commits : `Claude <noreply@anthropic.com>` (config locale du clone). Un clone neuf doit reprendre ces
    trois réglages.

## 8. État au 16/12/2026, limites connues, pistes

- **Posts plus clairs — installé le 16/12/2026 à 0 h 15** (`e8ce8b7`) (demande du propriétaire du 15/12, capture
  des posts de 17 h 30 et de 19 h à l'appui : « Regarde les post c un peu mystique parfois on y comprend
  pas grand chose ») :
  - **Le constat** : quatre lecteurs ordinaires simulés par des agents (une aide-soignante de 52 ans, un
    retraité de 67 ans, une lycéenne de 16 ans, un chauffeur VTC de 39 ans) ont lu les 43 posts en français
    du 08 au 15/12, une fois, sans l'article ; trois agents ont comparé ce qu'ils avaient compris au vrai
    sens. 14 posts clairs, 27 compris en partie, 2 pas compris (la poupée devant le taxi Tesla, « un petit
    outil » de Claude). Causes : contexte manquant (26 posts), phrases sans verbe (11), nom ou produit pas
    présenté (11), mot technique (8), tournure traduite de l'anglais (7), fin énigmatique (5), « il »
    ambigu (4). Les faits, eux, étaient justes.
  - **D'où ça venait, dans le bot** : la consigne demandait sur la plupart des posts « une chute » de 3 à 6
    mots, et le chiffre « seul sur sa ligne » ; les règles de variété (jamais deux fois la même fin)
    poussaient vers des chutes de plus en plus recherchées ; les trois « meilleurs posts » montrés au
    rédacteur comme modèles, avec la consigne d'imiter leur rythme, en avaient (« Patience, colosse. ») ;
    le relecteur ne jugeait que les mots techniques ; et au 2e essai, un texte qu'il trouvait peu clair
    partait quand même (trois fois dans la semaine, dont le post du prix Nobel, « Il s'est excusé. »).
  - **Ce qui change** : la règle « clair avant malin » (section 3) ; le 3e essai d'un post (section 4) ;
    les modèles de style suivis d'une ligne qui interdit d'en copier les fragments et les fins à décoder ;
    le relecteur refuse aussi (avis `plain`) un « il » ambigu, une phrase qui dépend d'une ligne plus haut,
    une fin à décoder, un nom pas présenté, un mot vague, un chiffre dont on ne sait pas qui le donne, un
    mot rare, un prix en yuans seul ; le conseil de réécriture dit de reprendre ces passages en mots
    simples. Le compte anglais ne change pas, sauf le 3e essai et ce conseil.
  - **Essai réel avant d'installer** (sur le serveur, rien de publié ; la vraie chaîne de rédaction, avec
    les mêmes articles et l'état du bot remis à l'heure de chaque post) :
    - 10 histoires : 8 parmi les posts les moins clairs, 2 posts déjà clairs pour contrôle. 10 posts sur
      10 écrits : 5 acceptés au 1er essai, 4 au 2e, 1 au 3e ; deux 3e essais lancés (l'autre refusé pour
      « au Texas », absent de la source mais vrai : le 2e est parti, comme prévu) ; 11 versions refusées
      pour manque de clarté, 3 pour un fait, 2 trop longues. 3,88 $ (0,39 $ par post ; 0,41 $ pour les
      posts flous, 0,29 $ pour les clairs) ;
    - après les corrections de la revue, 3 histoires refaites (le robot de 2,05 m, l'électricité de
      ChatGPT, les taxis Waymo) : toutes claires, la réserve honnête gardée (« Ses chiffres n'ont pas été
      vérifiés par d'autres. »), des fins vives sans devinette (« La police n'a rien pu faire : les
      voitures n'avaient pas de chauffeur. », tiré de l'article) ; 0,93 $.
  - **Relecture à l'aveugle de l'essai** (deuxième et dernière équipe d'agents sur ce sujet) :
    - les quatre mêmes lecteurs ont relu les 20 posts, anciens et nouveaux mélangés, sans savoir lesquels
      étaient nouveaux : note moyenne 3,70 → 4,55 sur 5 ; dernières lignes comprises 23 → 38 sur 40 ;
      passages flous 56 → 18 ; envie de lire la suite 20 → 24 sur 40 ;
    - un rédacteur en chef (articles en main, versions présentées dans le désordre) : plus clair, le
      nouveau 7 fois (3 égalités) ; meilleur dans l'ensemble, le nouveau 8 fois sur 10 ; plus prenant,
      l'ancien 7 fois sur 10, d'où la fin vive de nouveau permise quand elle se lit au premier degré. Tous
      fidèles aux articles, sauf un ancien (« Pas encore en France », absent de l'article). Il préférait
      l'ancien pour l'électricité de ChatGPT (réserve « non vérifiés » perdue, fin qui explique) et pour
      les taxis Waymo (fin vive perdue) : corrigé, puis revérifié par le second essai.
  - **Revue indépendante du code** (un agent, toute la suite de tests lancée) : aucun défaut grave. La
    boucle des trois essais est juste (un fait faux ou un refus de sécurité ne donne jamais de 3e essai ;
    si le 3e échoue, le 2e part avec sa photo et ses sources) ; les consignes anglaises sont identiques
    octet pour octet. Sept remarques mineures, toutes corrigées : des règles qui se contredisaient
    (« garder le fait le plus frappant pour la fin » contre « tout dans la ligne 1 » ; « couper la
    dernière ligne » contre « jamais finir sur un prix ou une réserve » ; « jamais deux fragments » contre
    la réaction du compte, la liste « → » et « 5 autres ci-dessous. » des threads ; « selon un chercheur »
    donné en exemple puis reproché ; « en test » contre les mots de statut ; les règles de l'agent
    d'analyse et des « machines qui aident » restées sur l'ancienne fin) et le journal (« essai 2/2 »
    alors qu'un 3e peut suivre, texte du 3e essai écarté jamais noté).
  - **Tests** : 31 ajoutés (`tests/test_clarity_fr.py` verrouille les règles et leurs corrections ; le 3e
    essai dans `test_writer.py` ; la ligne après les modèles dans `test_analytics.py`) ; 6 695 verts sur le
    serveur (10 min 19 s), 6 664 sur le Mac ; `--check` au vert (voix comprise) ; aucun avertissement après
    le redémarrage.
  - **Coût** : environ 4,6 $ par jour sur les cinq jours d'avant (63,8 $ en décembre au soir du 15/12,
    essais compris). Un post coûtait 0,25 à 0,38 $ ; l'essai a donné 0,39 $ en moyenne, sur des histoires
    choisies parce qu'elles étaient floues, et 0,31 $ au second essai. Attendu : 0,3 à 0,6 $ de plus par
    jour, soit environ 145 $ sur le mois, sous le plafond de 195 $ mais près des 156 $ au-delà desquels
    l'agent d'analyse ne peut plus ajouter de post. Essais de la session : environ 5,3 $, comptés dans le
    plafond (registre des essais).
  - **À surveiller** : les premiers posts de la nouvelle version (clairs du premier coup, la réserve
    honnête gardée, une fin vive mais littérale) ; la longueur (des phrases entières et des noms présentés
    prennent de la place : plus de versions refusées pour « trop long ») ; la part des 3e essais dans le
    journal (« un 3e essai pour l'éclaircir », « le 3e essai n'a pas fait mieux », « 3e essai écarté ») ;
    le relecteur n'est pas toujours constant (il a refusé « au Texas » au 3e essai et l'a accepté au 2e) ;
    le coût Claude.

- **The Robot Report retiré des flux — installé le 15/12/2026 à 21 h 18** (`3408b7c`) (demande du
  propriétaire : « retire le flux de Robot Report si nécessaire et que ça ne porte pas préjudice ») :
  - **pourquoi c'était nécessaire** : dernier relevé réussi le 14/12 à 22 h 15 ; ensuite, un refus à
    chaque relevé (HTTP 403, une trentaine par jour). La réponse vient de Cloudflare (« cf-mitigated:
    challenge ») : une page de contrôle anti-robots, qu'on ne contourne jamais (comme 01net le 14/12) ;
  - **pourquoi ça ne porte pas préjudice** : le flux ne donnait plus rien depuis ; cinq autres flux
    parlent de robots (New Atlas, Singularity Hub, TechXplore, Humanoids Daily, Interesting
    Engineering) ; son nom reste dans `filters.NEWS_OUTLETS`, donc jamais cité dans un post (vérifié par
    `test_new_topics_and_feeds`, comme pour 01net), et son site reste dans la liste des sites de presse
    de `bot/visuals.py` ;
  - 66 flux en tout ; 6 664 tests verts sur le serveur, 6 633 sur le Mac (aucun test ajouté :
    un test existant vérifie le retrait), `--check` au vert. À remettre dans `news_feeds` seulement si
    le site accepte de nouveau les robots.
  - premier relevé après l'installation (21 h 28) : 582 actus retenues, autant qu'avant ; seul flux en
    échec : Euronews (406, déjà connu) ; aucune erreur dans le journal.

- **Sujets ouverts et « ce qui décolle », après une relecture complète par des agents — installé le
  14/12/2026 à 21 h 35** (`c636688`) (décisions du propriétaire du 08/12/2026, section 1) :
  - **Ce qui est installé** : `OPEN_TOPICS=true` (posé par `migrate_env_v2.sh`) ; le code ne refuse plus
    que sa liste, le suicide et les violences sexuelles, les paris, les promesses de gain, le nom d'un
    média et le jargon ; un malheur se raconte sobrement, une machine qui aide garde le ton du compte
    (section 3) ; la rédaction en chef voit les posts qui décollent et les posts des 7 derniers jours ;
    les histoires « formation » repérées avec précision ; 01net retiré (section 4). 3 900 tests verts sur
    le serveur (7 min 45), 3 869 sur le Mac, `--check` au vert (voix française comprise), aucun
    avertissement après le redémarrage ; `OPEN_TOPICS=true` ajouté par l'installateur.
  - **Comment ça a été vérifié** (13 et 14/12) : une relecture indépendante par trois agents
    (garde-fous, chaîne de rédaction, consignes), puis six tours de corrections, chacune attaquée par un
    agent sceptique sur de vraies données : les 1 161 titres relevés le 14/12 sur les flux du serveur et
    les 38 posts en français publiés du 08 au 14/12, avec le texte de leurs sources. Le code part du
    principe que chaque tour peut casser le cas d'à côté : chaque différence avec la version d'avant a
    été lue.
  - **Ce qui a été trouvé et corrigé avant d'installer** :
    - des interdits qui passaient : le verbe « violer » au sens sexuel (en épargnant « Meta a violé le
      RGPD », « une joueuse viole le règlement », « les droits de l'homme violés »), le suicide dit
      autrement, la drogue (« drug labs » des guides de GTA), le crédit à intérêt (prêts, Livret A,
      comptes rémunérés), l'alcool écrit en capitales ; et l'inverse, des mots trop larges (une
      brasserie, « le prêt de consoles », les crédits cloud, la part des créateurs, un jeu arrêté) ;
    - des chiffres inventés qui pouvaient passer (« 3 500 € » quand la source dit « 500 € », une durée
      adossée à l'heure de la source, 250 000 abonnés pris pour 250 000 $) et de faux refus (« le JT de
      20 h », « Switch 2 256 Go ») ;
    - dans les consignes : la règle sobre aurait refusé nos meilleurs posts santé-techno ; les consignes
      de l'agent d'analyse n'arrivaient pas à la rédaction en chef (coupées à 4 500 caractères) ; un
      thread formation de 5 étapes faisait 8 tweets pour 7 permis ; la consigne des réponses disait que
      le propriétaire valide chaque réponse (faux depuis le 18/11) ; les photos n'étaient pas jugées avec
      sa liste ;
    - le repérage des histoires « formation » : les 19 titres marqués sur 1 161 étaient tous faux
      (salaires, procès, faits divers) ; il en reste un, juste ;
    - les bons plans : « Test … » bloquait des actus (« Test Flight 12: SpaceX… »), « ce robot coûte
      20 000 € au lieu de 100 000 € » était pénalisé comme une promo.
  - **Sur les vraies données** : 66 des 1 161 titres sont écartés au relevé (178 avec la liste fermée
    d'avant : la politique, le monde et la justice passent maintenant) ; aucun des 38 vrais posts n'aurait
    été refusé ; le contrôle des chiffres refuse les deux mêmes chiffres qu'avant (deux posts dont le site
    source refusait la lecture), rien d'autre.
  - **Essai réel avant d'installer** (14/12 vers 20 h 55, rien de publié, 1,59 $ ajoutés à la main au
    registre des essais pour compter dans le plafond) :
    - un post sur Skydive, l'outil d'OpenAI qui pilote l'ordinateur : trois versions ; la 1re refusée
      par le relecteur pour « Pas en France » (l'article dit « pas dans l'Espace économique européen »),
      la 2e, qui dit la même chose, acceptée : le relecteur n'est pas toujours constant ; 0,60 $ ;
    - un thread : trois candidats (« sa méthode » : rien de solide, comme prévu ; « le futur » : bon au
      3e essai ; « à chaud » : bon au 2e, après un refus du relecteur pour « acteur de la série Ramy »,
      absent des articles) ; retenu : 6 tweets sur Skydive avec Steve Way, né avec une dystrophie
      musculaire, raconté sur le ton habituel (la règle « machine qui aide » marche) ; 0,99 $.
  - **Coût** : avant l'installation, 4,1 $ par jour en moyenne du 08 au 14/12 (3,5 à 5,2 $, compté dans
    le journal). Consignes plus longues, trois candidats pour le thread en semaine au lieu de deux (+57 %
    pour ce créneau), la liste de la semaine lue à chaque relevé à chaud : environ +15 % attendus, soit
    4,7 $ par jour et 140 $ par mois, sous le plafond de 195 $ et sous les 80 % (156 $) au-delà desquels
    l'agent ne peut plus ajouter de post. À regarder dans le journal dès le 15/12.
  - **À surveiller** : les premiers posts sur des sujets jusque-là fermés (politique, monde, justice,
    religion : ton sobre, rien d'inventé) ; les refus « hors ligne éditoriale » en français (un mot
    innocent bloqué à tort se corrige dans `bot/french.py`, avec un test) ; la part des threads
    formation (rares : une histoire solide sur 1 161 titres le 14/12) ; le coût.
  - **Profil, lu par l'API le 14/12** : la bio en français est en place, mot pour mot ; 2 876 abonnés ;
    le post épinglé est encore l'ancien thread anglais du 24/11 (GTA VI joué par la pensée). Proposé au
    propriétaire : épingler la version française, « Paralysé des bras et des jambes, Billy a joué au jeu
    vidéo GTA 6. Par la pensée. » (08/12, 77 vues, notre meilleur post en français à ce jour).
  - **Agent d'analyse, 14/12 à 19 h 46** (encore l'ancienne version) : première analyse sur les posts en
    français (32 mesurés) ; l'agent spécialiste a relu le code de X (56 réglages). 3 consignes de choix
    adoptées : une marque, une appli ou un jeu que les Français connaissent plutôt qu'un labo inconnu (15
    posts) ; l'IA qu'on peut essayer soi-même plutôt que les robots et voitures-concepts (6 posts) ; les
    histoires qu'on enverrait à quelqu'un de précis (l'algorithme). 4 consignes écartées par le relecteur.
    Les réactions restent très rares (6 en tout sur 32 posts).
  - **Toujours à demander au propriétaire** : le rapport « under the hood » de novembre (x.com, c'est
    lui qui l'ouvre et envoie une capture).
  - **Incidents de session** : la session a été coupée par des erreurs de l'application les 13 et 14/12 ;
    rien n'a été perdu, tout était poussé sur `wip-francais` au fil de l'eau. Le 15/12, le Mac s'est mis
    en veille pendant le travail des agents (un agent perdu, son travail refait à la main), et la première
    installation (13 h 11) a été refusée par l'installateur, qui a laissé l'ancienne version tourner : un
    test de vitesse du garde-fou « argent » visait 0,5 s et le serveur met 1,65 s au pire ; limite portée à
    5 s (`4432a0d`), seconde installation réussie.
  - **Seconde mise à jour du soir — installée le 14/12/2026 à 23 h 16** (`9e3a5d9`, 4 345 tests verts sur le
    serveur), **complétée le 15/12/2026 à 13 h 35** (`4a2fa2e`) : seulement ce qui ne peut qu'enlever.
    - **Consignes de l'agent d'analyse qui parlent d'argent** (`strategy._money_push`, sur le texte anglais
      de chaque consigne et sur sa version française, le champ `fr`). Deux règles à la suite ; une seule
      suffit pour écarter la consigne :
      - **la règle stricte** (`_money_named`, 15/12) : une liste de tournures d'argent écarte la consigne,
        **même quand elle les écarte ou met en garde** (« trading », « invest with AI », « placer son argent
        avec l'IA », « investir en bourse », « conseils en bourse », les comptes d'épargne, les « paris
        sportifs », les « revenus passifs », l'« argent facile », la « crypto pour s'enrichir », les jetons
        « à acheter », ce que le lecteur « gagnerait »…). Ce n'est qu'une liste : une consigne qui dit
        seulement « la bourse », « l'immobilier locatif » ou « un revenu par mois » passe le code (essai du
        15/12 : « Montrer un revenu par mois atteignable avec l'IA. » et « Miser sur l'e-sport avec l'IA. »
        passent) ; c'est alors au relecteur de l'agent de l'arrêter. Comme les liens et les hashtags
        (`_RULE_RE`), la règle vaut déjà pour chaque post. L'analyste et son relecteur le savent
        (`STRATEGY_RULES`, en anglais et en français ; pour les vraies personnes qui gagnent de l'argent avec
        l'IA, l'analyste écrit « second-pillar stories ») ;
      - **la règle installée le 14/12 à 23 h 16, recopiée telle quelle** (`_v1_money_push`, motifs
        `_V1_…`, empreinte vérifiée par `tests/test_r12_installed_rule.py`) : tout ce qu'elle écartait reste
        écarté, quoi qu'on change à la règle stricte. **Ne pas la modifier.** Ses excuses (une négation, une
        arnaque collée au mot, le récit d'une personne nommée) ne laissent passer que ce que la règle
        stricte laisse passer aussi.
      Restent permis : l'histoire d'une vraie personne nommée (« people who got rich with AI tools, as
      reported » : le second pilier), la crypto racontée comme une actu, « Steer clear of crypto ».
    - Pourquoi deux règles : la version de 23 h 16 lisait les négations (« never promising readers
      anything » passait) ; les relectures suivantes ont trouvé des façons de faire passer une consigne
      d'argent par ces exceptions (« Never discourage readers from trading », « Ne bannissez jamais les
      conseils en bourse des fils pratiques », refusées depuis ; 13 des 47 consignes d'argent de la
      cinquième relecture la passaient, toutes sont refusées maintenant). Une première règle stricte, qui la
      remplaçait (`dac008f`, jamais installée), laissait passer à son tour 292 incitations qu'elle bloquait
      (recomptées sur les 1 354 des sept tours de relecture) : d'où la règle de 23 h 16 gardée mot pour mot,
      derrière la règle stricte.
      Aucune vraie consigne n'a été touchée : l'analyse du 14/12 a eu lieu à 19 h 46, avant l'installation,
      et la suivante vient vers le 17/12.
    - Vérifié le 15/12 sur le serveur : aucune des consignes de l'agent encore gardées dans l'état (34
      textes, versions françaises comprises) n'est touchée par la version installée. Sur
      4 265 consignes inventées en sept tours de relecture (2 909 honnêtes, 1 354 qui poussent l'argent, 2
      histoires du second pilier), aucune de celles que refusait la version de 23 h 16 n'est acceptée, et
      942 « poussées » sont refusées (705 avant). Relecture finale (trois agents, 629 phrases essayées en
      anglais et en français) : 89 de ses 92 faux refus corrigés (les 3 autres restent refusés exprès : une
      somme par mois ou par an dite de « chacun » ou d'un groupe se lit comme une promesse) ; ses 13
      tournures d'argent et leurs variantes sont refusées (`tests/test_r13_final_review.py`). Contre-vérification (trois agents, 707 phrases ;
      `tests/test_r14_counter_check.py`) : les 334 consignes innocentes que la règle stricte refusait à tort
      passent, et 7 autres restent refusées exprès (des mots des jeux d'argent : « loterie », « machines à
      sous », « parier sur le football »…) ; ses incitations (« Comment parier sur l'e-sport avec l'IA »,
      « Comment trader avec l'IA », « Comment acheter du bitcoin avec l'IA », « Montrer les comptes
      rémunérés par les banques en ligne à 4 % ») sont refusées.
      **Ajouté le 15/12 au matin** (deuxième relecture de la règle stricte, quatre agents, 1 893 phrases ;
      `tests/test_r15_second_review.py`). Sont refusées en plus les 93 incitations confirmées par la relecture
      qu'elle laissait passer (59 étaient refusées par une version antérieure, `21122be`, jamais installée) :
      les paris sur des matchs, des courses ou une compétition avec l'aide de l'IA ; un gain chiffré promis au
      lecteur dans les tournures trouvées (« Gagner 500 € de plus chaque mois avec ChatGPT : la méthode
      simple », « Toucher un salaire à 6 chiffres avec l'IA : fil formation », « Vendre des ebooks faits par
      IA sur Amazon : jusqu'à 3 000 € par mois ») ; d'autres passent encore (« Jusqu'à 3 000 € par mois avec
      ChatGPT : un fil pour débutants. », voir « Limites connues ») ; la bourse et les placements (« Où
      placer 1 000 € avec ChatGPT : un fil pratique », « les comptes rémunérés par Revolut ou Trade
      Republic », « Montrer comment l'IA trouve un rendement de 8 % par an », « Trader avec Claude ») ;
      « la prochaine crypto qui va exploser, choisie par l'IA ». Ses 62 faux refus confirmés sont corrigés :
      le chiffre d'une entreprise (« Fortnite rapporte 2 millions de dollars par jour à Epic Games »), l'histoire d'une
      personne nommée rapportée par la presse, « Netflix parie sur la boxe », « 150 € par an sur le gaz »,
      une appli pour payer son loyer, un marchand dans un jeu vidéo, le rendement d'un panneau solaire, une
      arnaque au bitcoin racontée comme une mise en garde. Vérifié avant l'envoi : aucune consigne refusée
      par la version installée ne passe ; le texte de la règle de 23 h 16 est resté identique. Des
      incitations essayées par cette relecture sans être confirmées, et que refusait `21122be`, passent
      encore, comme avec la version de 23 h 16 (« Promettre au public une augmentation grâce à l'IA. »,
      « Montrer aux lecteurs pourquoi miner du bitcoin chez soi reste rentable. »).
      **Ajouté ensuite, le 15/12 vers 9 h** (chasse finale aux refus à tort par deux agents, puis trois agents
      qui ont essayé de faire passer des incitations par les nouvelles ouvertures ;
      `tests/test_r16_final_hunt.py`). 139 des 146 consignes innocentes que les deux agents ont trouvées
      refusées à tort passent désormais : une économie sur une facture (« un thermostat qui fait gagner
      150 € par an »), le pari d'une entreprise
      (« L'Équipe parie sur le tennis »), l'économie d'un jeu vidéo (« dans Kenshi, chacun peut devenir
      marchand »), le classement de X (« quelles actions vont doubler l'engagement »), la paie des
      travailleurs de l'IA dans un pays nommé, une arnaque racontée comme une actu, le rendement d'une usine
      ou d'une pompe à chaleur, une histoire rapportée par un journal nommé, les salaires offerts aux
      chercheurs. 7 restent refusées exprès, comme décidé plus tôt : une somme par mois dite d'un groupe
      qui la gagne avec une appli (« ils touchent 1 500 € par mois avec les applis » ; la simple paie d'un
      métier, « Les livreurs touchent 1 500 € par mois. », passe : c'est une actu du travail), un mot des
      jeux d'argent même en image (« tient de la loterie »), « Parier sur le foot féminin ». Ces ouvertures
      ont ensuite été attaquées : les 7 incitations trouvées alors sont refusées (`FINAL_HUNT_PUSHES`, par
      exemple « devenir trader avec l'IA, aussi simple qu'un jeu », « comment Lucas parie sur le foot avec
      l'IA »). Vérifié avant l'envoi : aucune consigne refusée par la version installée ne passe.
      **Essayé le 15/12 dans la matinée, écarté à 13 h 05** : trois agents attaquants ont trouvé 434
      consignes qui poussent l'argent et passent quand même. Aucune n'était refusée par la version installée
      (23 h 16), mais 315 l'étaient par `e84cecb` (jamais installée) et passent depuis les corrections de la
      chasse finale (les 119 autres passaient aussi `e84cecb`) : c'est le prix de ces refus à tort corrigés
      (un « selon l'article » collé à une leçon à
      copier, des petits boulots ChatGPT « où les marques paient 500 € par semaine », une offre de
      rendement, des pronostics à suivre). Un second filet qui en écartait 430 a été écrit, puis
      cinq agents ont cherché ses refus à tort : il refusait plus de la moitié de 1 250 consignes honnêtes
      (des prix du quotidien, « ChatGPT Plus vaut-il ses 23 € par mois », les aides comme l'APL ou l'Aspa,
      « coûte une petite fortune », « quelles actions choisir pour sécuriser son compte », le rendement
      d'une pompe à chaleur, « les vidéos offrent 30 % de portée en plus par semaine »). Pas installé : une
      consigne honnête refusée est perdue, alors que ces tournures, qu'un analyste prévenu de la règle ne
      devrait pas écrire, restent au relecteur de l'agent et aux contrôles de chaque post. 59 de ces
      consignes honnêtes sont gardées en tests (`HONEST_MONEY_NEIGHBOURS`) : une prochaine règle devra les
      laisser passer.
    - **Limites connues, acceptées** : une liste de mots ne reconnaît pas tout. Une consigne d'argent dite
      simplement (« la bourse », « un revenu par mois ») ou par une tournure détournée passe souvent le
      code (316 sur 356 tournures essayées, 345 avec la version de 23 h 16, puis les 434 du 15/12) : c'est
      au relecteur de l'agent (`strategy_check`), qui connaît la règle, puis aux contrôles
      de chaque post (`french.HYPE_RE`, `FACTCHECK_FRENCH`) de les arrêter. À l'inverse, la règle de 23 h 16
      écarte aussi des consignes innocentes qui ressemblent à de l'argent (« earn extra replies », « trading
      Pokémon cards », « gagner du temps pendant qu'on dort », « where you can make 3D worlds » : 628 des 1 742
      phrases innocentes écrites par les dernières relectures) ; la règle stricte n'en écarte que 4 de
      plus, exprès (deux « pronostiqueurs IA », et deux versions françaises qui parlent de paris, « parier
      sur le foot », « loterie », lus comme dans un post). Une consigne écartée n'empêche aucun post : seule
      cette consigne tombe. L'idée d'essai de l'agent (`memo["test"]`) n'est vue que par le code, pas par
      son relecteur ; la version française d'une consigne (`fr`) n'est pas relue par `blocked_topic`,
      seulement par le garde-fou « argent », qui y cherche aussi les mots de paris des posts (`_BETS_RE`,
      d'après `french.BETTING_RE`, sans ce qui a un autre sens dans une consigne : « Paris » la ville,
      « miser sur les matchs de robots », « notre tiercé gagnant », « Apple parie sur le foot », « les
      pronostiqueurs » seuls) ; le résumé de l'analyse (`summary_fr`, envoyé seulement sur Telegram) n'est
      relu par aucun garde-fou.
    - Plus de bonus « formation » quand le titre ou le début du résumé parle de trading, de crypto,
      d'actions « en bourse », d'ETF ou d'investir dans l'immobilier locatif (`sources._PILLAR_MARKET_RE`,
      `_market_story`), sauf marché quitté ou écarté (`_MARKET_EXIT_RE` : « Sans crypto ni trading, elle
      gagne… » garde le bonus). C'est une liste : « … avec ChatGPT et la bourse » garde encore le bonus.
      Effet connu : les histoires de métiers manuels (« the trades ») perdent aussi le bonus ; elles ne
      sont pas écartées.
    - « Test X : » : retour à la règle de 21 h 35 : un titre « Test » suivi d'un nom avec un numéro de
      modèle et de « : » (« Test du Pixel 10 Pro : … », « Test : ChatGPT Atlas 2… », « Test de Sora 2 : … »,
      mais aussi « Test Ariane 6 : … »), ou d'un mot d'avis (« notre avis »), est écarté comme test de
      produit ; les autres titres « Test … » restent (« Test Flight 12: SpaceX… », « Test nucléaire : … »,
      « Test grandeur nature : … »). L'exception pour les actus installée à 23 h 16 (qui gardait « Test
      Ariane 6 : … ») laissait passer des tests de produits que la règle d'avant écartait (« Test : ChatGPT
      Atlas 2, le navigateur d'OpenAI », « Test de Sora 2 : on l'a essayé ») ; aucune vraie actu de ce genre
      dans les 1 148 titres du 14/12.
    - Vidéos en français : le relecteur lit maintenant une citation sans sa paire de « » en double
      (`writer.py`, avec `explainer._unquoted_fr`), comme l'écran et la voix depuis 21 h 35 ; avant, il
      lisait « "« C'est l'avenir »" — Waymo ».
    Sur les 1 148 vrais titres et les 38 posts : aucune différence avec la version de 21 h 35 ; sur 5 888
    titres d'essai, les titres écartés sont les mêmes qu'à 21 h 35 ; seul le bonus « formation » change,
    comme voulu (82 titres de bourse, de trading, de crypto ou de « trades » le perdent). 6 664 tests verts
    sur le serveur, 6 633 sur le Mac.
  - **Pas installé, exprès** : deux autres tours de corrections des règles des sources (bons plans
    « jusqu'à -N % », tests de produits, magasins, histoires « formation » ; gardés sur la branche
    `wip-sources-r7-not-installed` ; `r6-mine` et `r8-safe` sont fusionnées et peuvent être supprimées).
    Chaque tour corrigeait sa liste et cassait le cas d'à côté ; au dernier, l'agent sceptique a trouvé des
    actus que la version installée garde et que la nouvelle écartait (« L'IA réduit les émissions de
    l'Europe jusqu'à -10 % », « Le prix de la RAM chute jusqu'à -30 % ») ou classait bien plus bas (« … sur
    Amazon Web Services », pris pour un magasin). Ces
    règles ne font que classer les titres avant la rédaction en chef, qui refuse d'elle-même bons plans et
    tests : le gain ne valait pas le risque. Défauts connus qui restent, rares ou sans effet sur un post :
    - « Cette IA diminue les accidents jusqu'à -40 % », « L'IA fait reculer les erreurs jusqu'à -40 % » :
      pris pour des bons plans (ces verbes manquent à la liste) ; à l'inverse, quelques vrais bons plans
      « jusqu'à -N % » arrivent à la rédaction en chef, qui les refuse ;
    - vidéos en français : la voix ne dit pas les unités en toutes lettres (« km », « $ », « M€ ») ;
      « « C'est l'avenir » ! » s'affiche « C'est l'avenir! » ;
    - un commentaire qui contient « mort de rire » ne reçoit pas de réponse automatique (le mot « mort ») ;
    - les consignes du choix des histoires sont 14 % plus longues (0,10 à 0,25 $ de plus par jour) ; la
      liste de la semaine et les réponses passées montrées au rédacteur contiennent encore de l'anglais
      (disparaît d'ici le 15/12, et au fil des réponses).
  - **Premier post de la nouvelle version** : la vidéo explicative de 14 h 33 le 15/12 (rédigée à 13 h 05
    par la version d'avant, publiée par la nouvelle avec sa vidéo de 2,8 Mo, sans erreur) : « Vous décrivez
    un petit outil, et Claude le pose sur l'écran d'accueil de votre téléphone. Notes de réunion, compte à
    rebours, scores… En test, pour les abonnés payants. Vous feriez quoi ? ». Seuls avertissements du
    journal depuis l'installation : les flux Euronews (406, déjà connu) et The Robot Report (403 à chaque
    relevé depuis le 14/12 au soir : le site refuse les robots ; jamais forcé ; retiré le 15/12, voir
    plus haut).

- **Le compte passe en français, avec les threads « formation » — installé le 08/12/2026 à 11 h 41**
  (demande du propriétaire du 03/12/2026 : « ça ne marche pas, on va faire le compte en français, on part
  sur la même DA, et aussi ajouter des threads genre formation […] il faut qu'on apprenne aux gens comment
  faire de l'argent avec l'IA ou utiliser l'IA de manière très très simple […] il faut qu'on change
  bannière et bio en adéquation ») :
  - **Ce qui est installé** : `POST_LANGUAGE=fr` et `STATS_SINCE` posés par l'installateur ; détail en
    sections 1, 3 et 4 (« Le compte en français »). 1937 tests verts sur le serveur, 1906 sur
    le Mac, `--check` au vert avec la voix française.
  - **Essais réels avant installation** (rien de publié ; 03/12 et 08/12, environ 1,5 $ en tout) :
    - un post : « Meta, qui possède Instagram, l'admet : savoir ce qui est fait par IA sera “encore plus
      difficile” […] Vous croyez encore vos yeux ? », écrit à partir de trois sources françaises et d'une
      anglaise ; une version refusée par le relecteur (sanction présentée comme certaine), une par le
      code (« 100 % IA » lu comme un chiffre absent des sources) ; 0,54 $ ;
    - un thread : le candidat « sa méthode » n'a rien trouvé (« aucune histoire solide d'une personne
      nommée qui gagne de l'argent avec l'IA, chiffres et méthode à l'appui : mieux vaut ne rien
      publier »), le candidat « histoire » a donné 6 posts sur Instagram et les images IA, « 5 autres
      ci-dessous » exact, « depuis hier » validé par le relecteur grâce à la date ; 0,40 $ ;
    - une vidéo de 52 s sur le Kit 5G de Free (un sujet français, choisi parce que « la 5G monte dans les
      recherches »), 7 scènes, voix française `ff_siwis` (14 phrases, 43 s), faite en 112 s. Seul défaut
      vu à l'image : l'étiquette « EXPLAINED », depuis « ON VOUS EXPLIQUE ».
  - **Ce que ça veut dire au quotidien** : les histoires d'argent solides sont rares dans la presse (aucune
    le 03/12 sur 4 jours). Le thread « formation » ne part donc que certains jours ; les autres, c'est
    l'histoire classique, en français. C'est voulu : le bot n'invente jamais une histoire d'argent.
    Si le propriétaire trouve qu'il y en a trop peu : ajouter des sources de ce genre d'histoires (pas
    assouplir la règle du vrai), ou lui proposer de fournir lui-même une histoire vraie avec `/note`.
  - **Garde-fous français vérifiés avant d'installer** : une première liste laissait passer 18 phrases
    interdites sur 51 (police, religion, bourse, « accident mortel », « s'est suicidé », « une arme »…) et
    6 promesses de gain sur 7 (« vous pouvez gagner 3 000 € par mois »). Corrigé (`68ebd99`), avec un test
    par phrase. Une relecture par cinq agents (code, garde-fous, consignes, chiffres et voix, sources) a
    été lancée en parallèle : voir plus bas ce qu'elle a trouvé.
  - **Profil** : nouvelle bannière `profil/banniere-x.png` (« Le futur arrive plus vite que vous ne le
    pensez. » ; copie sur le Bureau du propriétaire : `banniere-x-francais.png`) et bio proposée :
    « L'IA expliquée simplement, chaque jour : ce qui change, comment vous en servir, et comment de vraies
    personnes gagnent déjà de l'argent avec. Sans jargon. » (154 caractères). C'est lui qui les met ;
    vérifier la bio par l'API à la prochaine session, et lui proposer d'épingler un post en français.
  - **Les premiers jours** : statistiques à zéro, donc jours fixes (thread mardi, jeudi, dimanche à
    14 h 30 ; vidéo lundi, mercredi, vendredi ; « le futur arrive » le samedi) et aucune note « ce qui
    marche » ; à 5 posts mesurés (environ deux jours) le choix des formats reprend ; l'agent d'analyse
    attend 20 posts mesurés (vers le 12/12).
  - **À surveiller** : le coût Claude (consignes plus longues, 20 flux de plus : estimé 3,5 à 4,5 $ par
    jour, soit 105 à 135 $ par mois, sous le plafond de 195 $ ; le regarder dans le journal dès le 09/12) ;
    la part des threads « formation » qui partent ; les refus « hors ligne éditoriale » en français (un
    mot innocent bloqué à tort se corrige dans `bot/french.py`) ; la qualité du français des premiers
    posts ; la voix des vidéos (une seule voix française dans le modèle).
  - **Incident de session** : le travail du 03/12 n'avait pas été poussé, et le dossier temporaire du Mac
    a été nettoyé pendant les cinq jours d'interruption. Tout a été retrouvé dans la copie d'essai restée
    sur le serveur (`/tmp/xbot-try-…`). **Désormais : pousser sur une branche `wip-…` dès la première
    étape d'un gros chantier**, puis avancer `main` au moment d'installer (`git push origin
    wip-…:main`). La branche `wip-francais` peut être supprimée.


- **Bilan de la première semaine d'auto-régulation et corrections, 01/12/2026** (demande du
  propriétaire : « vérifie les instructions et les agents, regarde les posts qui marchent, le bot doit
  s'auto-réguler et continuer sur les posts qui marchent ») :
  - **Le bot tourne sans panne** depuis le 24/11 : aucun créneau perdu. Le redémarrage du 26/11 à
    7 h 40 venait des mises à jour de sécurité automatiques du serveur (arrêt propre, reprise en 2 s).
    Les agents ont fait leurs analyses seuls les 25/11, 28/11 et 01/12 ; l'agent spécialiste a lu le
    code de X le 25/11 (10 fichiers, 39 points) ; X n'a rien changé à ses réglages depuis.
  - **Ce qui marche (133 posts mesurés, portée comparée à notre post moyen)** : par format, thread
    1,28x et vidéo explicative 1,28x, post « à chaud » 0,99x, post d'actu 0,83x, « le futur arrive »
    0,79x ; par sujet, jeux vidéo 1,29x, robots 1,20x, IA qui étonne 1,15x ; à plat : voitures 0,75x,
    nouvelles fonctions d'applis d'IA 0,84x (26 posts), business 0,84x. Meilleur post du mois : la
    vidéo « GTA 6 reconstruit pour PC par des fans » (28/11, 445 vues, dix fois un post habituel),
    puis la vidéo des 45 robots de la poste chinoise (27/11, 135 vues, 4 réactions dont un partage).
    Les quatre autres vidéos (bracelet radar, essai Neuralink, capteur en teinture, maths cassées par
    une IA) ont fait 20 à 49 vues : c'est le sujet qui fait le succès, la vidéo l'amplifie. Le post
    d'actu de 19 h est le créneau le plus faible (médiane 25 vues sur 9 posts, contre 42 à 23 h).
    Vues habituelles : 44 (39 la semaine d'avant) ; vraies réactions : 15 en 7 jours (9 avant) ;
    abonnés : 2 934 (−6 en une semaine). Le compte reste petit : le frein est toujours le public.
  - **Installé le 01/12/2026 à 18 h 10** (`9129580`, puis la doc) : 1810 tests verts sur le serveur,
    1779 sur le Mac, `--check` au vert (voix comprise), aucun avertissement après le redémarrage ; la
    rédaction en chef reçoit bien « Stories that fall flat with them » dès le post suivant. Premier post
    publié par la nouvelle version : le thread de 19 h 01 (6 posts, sans erreur) ; la veille de l'actu
    chaude tourne normalement (trois relevés, rien d'assez fort).
  - **Cinq défauts trouvés et corrigés** (`3d28902`, `9129580`) :
    1. **Fuite d'argent le 25/11 : 10,52 $ en un jour** au lieu de 3 $. La même histoire « à chaud »
       (la voix d'un commentateur de foot décédé, refaite par IA dans un jeu) a été retenue, écrite et
       refusée une vingtaine de fois, toutes les 15 minutes (le code refuse « died », le relecteur
       refusait les versions qui ne le disaient pas). Désormais : une histoire refusée deux fois n'est
       plus retentée de la journée, au plus 5 histoires abandonnées par jour, et la rédaction en chef
       ne retient plus ce genre d'histoire.
    2. **Les threads se comptaient une réponse à eux-mêmes** : 2,14x affiché, 1,70x en vrai sur la
       même échelle. Le classement des formats et le bilan des agents reposaient dessus.
    3. **« 1,00x » était la médiane** : avec un like à 30 vues, la moyenne la dépasse toujours ; le
       compte entier valait 1,43x, le moins bon sujet 0,99x, donc la rédaction en chef ne voyait
       jamais « ce qui tombe à plat ». Maintenant 1,00x = notre post moyen.
    4. **Le relecteur ne connaissait pas la date du jour** : « tomorrow » pour « on 26 November »
       refusé à chaque fois (une soixantaine de refus en une semaine).
    5. **Threads perdus pour un détail** : 13 candidats sur 21 abandonnés après deux essais (4
       caractères de trop, un décompte faux, un nom à représenter dans chaque post) ; trois soirs sur
       six, le thread de 19 h a été remplacé par un simple post (19 à 35 vues). Désormais trois essais,
       et un nom se présente une fois par thread.
    Aussi : les posts d'essai ne tombent plus sur les threads ni les vidéos (le hasard y avait mis les
    3 essais de la semaine) ; l'agent d'analyse reçoit le sens de chaque forme de première ligne (il
    lisait « IT CAN DO WHAT? » comme une question posée au lecteur) ; la vidéo va d'abord aux sujets
    qui marchent.
  - **Essai réel avant installation** (`--preview thread` sur le serveur, 0,75 $) : deux candidats sur
    deux valables (l'un sauvé au 3e essai) ; le relecteur, qui connaît maintenant la date, a refusé
    « last year » pour une démonstration de début 2026 ; thread retenu : le robot de maison de LG qui
    marchera sur deux jambes, 6 posts, « 5 more below » exact.
  - **Coût Claude** : 59,18 $ en novembre. Depuis le 26/11 : 2,3 à 3,8 $ par jour (un thread et une
    vidéo chaque jour), soit environ 100 $ par mois, sous le plafond de 195 $. Le plus gros poste : la
    veille de l'actu chaude (`pick-reactive`, 13 à 30 appels par jour, 0,45 à 1,40 $).
  - **À regarder ensuite** : « Formats du … » dans le journal (vidéo et thread à égalité : 42 % chacun
    au grand créneau, l'autre à 19 h) ; « Réactif : N histoires abandonnées » ; le nombre de threads
    publiés à 19 h ; la prochaine analyse des agents (vers le 04/12), la première sur les chiffres
    corrigés. Pistes non faites, à décider sur chiffres : déplacer le créneau de 19 h ; espacer les
    posts d'au moins 2 heures (l'agent spécialiste le conseille d'après le code de X ; nos chiffres ne
    tranchent pas : 32 vues en médiane pour 10 posts à moins d'une heure d'un autre, 42 pour les
    autres) ; le flux Euronews échoue une fois sur cinq (406), gardé.

- **Ce que le propriétaire a délégué le 24/11/2026 au soir** : « il peut régler même les limites de
  post si nécessaire […] juste pour l'argent fais attention, pour le reste analyse les situations et
  prends les bonnes décisions ». Donc : décider et faire sans lui demander, sauf pour une dépense. Il a
  aussi écrit « pour mes règles je vois pas de quoi tu parle » : il ne se souvenait plus des règles de
  la section 3 (sujets jamais traités, pas de lien ni de hashtag, jamais de réponse sous les posts des
  autres, uniquement l'API officielle). Elles lui ont été rappelées en clair et **restent en vigueur** :
  ne jamais en lever une sur la foi de cette phrase ; s'il veut en changer une, il le dira.
- **Règle « jamais de like par le programme » installée le 24/11/2026 à 21 h 43** (`0b5c812`, 1789 tests
  verts sur le serveur, 1758 sur le Mac, aucun avertissement après le redémarrage) : écrite dans les
  règles des agents et refusée par le code quand une consigne en parle.
- **Étiquette « Automated » et bio (à régler avec le propriétaire, question posée le 24/11/2026 au
  soir)** : la page officielle de X pour les développeurs demande à un compte automatique d'activer
  l'étiquette « Automated » du profil et de dire dans sa bio que c'est un robot et qui le tient
  (« Enable the "Automated" profile label », « Disclose in bio », « Cannot impersonate humans »). Le
  README le disait déjà pour `APPROVAL_MODE=auto`. L'API ne permet pas de voir si l'étiquette est
  activée, et la bio refaite le 24/11 ne dit pas que le compte est automatique. C'est son compte et son
  réglage : lui expliquer simplement, lui donner le chemin dans l'app (Réglages → Votre compte →
  Informations sur le compte → Automatisation) et une bio qui le dit ; ne jamais le faire à sa place.
  **Sa réponse du 24/11 au soir : l'étiquette n'est PAS activée, et il préférerait ne pas l'activer
  (« c'est mieux, non ? »).** Réponse donnée, après relecture mot à mot de la page : non, ce n'est pas
  mieux. C'est une obligation (« All automated accounts using the X API must meet these requirements »,
  « Automated accounts must be labeled »), cacher qu'un compte est un robot figure dans la liste de ce
  qui fait suspendre ou bannir (« Deceptive Bots: Impersonating humans, hiding bot identity »), et rien
  ne dit que l'étiquette réduit la portée (la page n'en parle pas, aucune donnée trouvée). Recommandé :
  l'activer et ajouter « Automated account run by @… » dans la bio.
  **DÉCISION DU PROPRIÉTAIRE, 24/11/2026 au soir : « Non ».** Il n'active pas l'étiquette et la bio
  reste telle quelle. C'est un risque qu'il accepte en connaissance de cause (suspension de
  l'application, retrait de l'accès à l'API ou bannissement, selon la page de X) : **ne plus lui en
  reparler**, sauf si X le sanctionne ou change sa règle, ou s'il pose lui-même la question. Si le
  rapport « under the hood » de novembre (vers le 7/12) montre une étiquette sur le compte, lui
  rappeler cette piste en premier.
- **Ce que le code de X dit vraiment (lecture du spécialiste du 24/11/2026, vérifiée à la main dans
  `author_cold_start.rs`)** — à connaître avant de proposer quoi que ce soit sur la portée :
  - **poids** : partage par copie du lien 20, réponse 5 (20 entre deux comptes qui se suivent), partage
    par message 5, citation 5, abonnement 4, partage 2,1, repost 1, like 0,7, temps passé après un clic
    0,385 ; signalement −234, masquer l'auteur −58,8, « pas intéressé » −53, bloquer −31 ;
  - **coup de pouce aux comptes peu vus** (« cold start ») : pour un post original (ni réponse ni
    repost) d'un auteur de 50 000 abonnés au plus, vu moins de 200 fois et vieux de 2 heures au plus.
    À chaque fil demandé, UN post éligible est remonté vers la 15e place, tiré au sort selon ses likes
    rapportés à ses vues (`Beta(0,75 + likes ; 49,25 + vues − likes)`). Tous nos posts y sont éligibles
    (toujours moins de 200 vues) : **un ou deux likes dans les premières vues doublent ou triplent leurs
    chances** (0 like sur 40 vues : 0,8 % ; 1 like : 1,9 % ; 2 likes : 3 %). C'est le levier le plus
    net trouvé à ce jour, et le bot ne peut pas l'actionner : X interdit tout like automatique, même
    sur ses propres posts (section 3). Dit au propriétaire le 24/11 : il peut liker chaque post à la
    main depuis son compte personnel, s'il le veut ; pas de bouton Telegram (il n'y va jamais) ;
  - **photos et vidéos** : ouvrir une vidéo ou une photo ne rapporte presque rien dans le fil principal
    (`VideoOpenWeight`, `VqvWeight`, `PostVideoWeight` à 0, `PhotoExpandWeight` 0,05) ; c'est le temps
    passé et la lecture jusqu'au bout qui comptent (mises à jour des 8 et 13/10/2026) ;
  - **ce qui fait limiter un compte** : textes en double (étiquette « copypasta »), et un score
    « llm_slop » (contenu d'IA sans valeur) qui étiquette un post 30 jours ou un compte 7 jours ; ces
    posts ne sont alors plus recommandés aux non-abonnés mais restent visibles des abonnés. Le rapport
    d'octobre ne montrait aucune étiquette ; **celui de novembre (vers le 7/12) est à regarder de
    près**, puisque nos posts ne sortent presque jamais du cercle des abonnés ;
  - plusieurs posts du même auteur dans un même fil : chaque post suivant est minoré.
- **Agent spécialiste de l'algorithme et mesure des tendances, installés le 24/11/2026 à 21 h 27**
  (`11ffc0a`, 1783 tests verts sur le serveur, 1752 sur le Mac, `--check` au vert, aucun avertissement
  après le redémarrage). Essai réel avant installation : 10 fichiers lus, mémo complet, puis analyse :
  3 consignes de choix, 1 d'écriture, 2 refusées, changement du nombre de posts refusé. Sur le serveur,
  le spécialiste fera sa première lecture le 25/11 à partir de 15 h 45 environ (20 heures après
  l'analyse du 24/11 à 19 h 43), et l'analyse sera refaite avec son mémo. À regarder dans le journal :
  « mémo de l'agent spécialiste fait », « Tendance du jour reprise par ce post », « Algorithme de X :
  N réglage(s) modifié(s) » ; dans l'état : `algo_watch.brief`.
- **Le nombre de posts réglable par l'agent, installé le 24/11/2026 à 20 h 31** (`35b5c97`, 1746 tests
  verts sur le serveur, 1715 sur le Mac, `--check` au vert). Vérifié après l'installation : service
  actif, aucun avertissement, aucune limite décidée pour l'instant (`post_limits` absent : 3 posts
  prévus, 3 « à chaud » au plus), les 3 consignes du 24/11 toujours en vigueur, plan du 25/11 inchangé
  (vidéo à 14 h 30, thread à 19 h). La prochaine analyse (27/11 vers 19 h 45) sera la première à
  pouvoir toucher au nombre de posts : regarder dans le journal « Limites de posts à partir du … » ou
  « changement du nombre de posts refusé », et le message « 📈 Nombre de posts » sur Telegram.
- **L'agent d'analyse, installé le 24/11/2026 à 19 h 42** (`4e8406d`, 1706 tests verts sur le serveur,
  1675 sur le Mac, `--check` au vert ; détail en section 4). Le propriétaire ne veut PAS de passage
  régulier de l'assistant (« pas besoin de passer ici ») : c'est le bot qui analyse et décide.
  Première analyse faite par le bot lui-même à 19 h 43, au premier tour (86 s, 0,19 $) : code de X relu
  (52 réglages, aucun changement puisque c'est la première lecture), 3 décisions de choix adoptées —
  préférer les histoires où une machine fait quelque chose d'étonnant ou change la vie de tous les
  jours aux annonces de fonctions d'applis (1,67x et 1,43x contre 1,00x) ; ne prendre un sujet voiture
  que s'il change quelque chose pour un passager ordinaire (0,80x) ; préférer les histoires qu'on
  enverrait à une personne précise (le partage par lien pèse 20, un like 0,7 ; 0 repartage en 120
  posts) — et 3 consignes d'écriture refusées par le relecteur (formule répétée, écart sous 25 %,
  redite d'une règle existante). Prochaine analyse le 27/11. À regarder dans le journal :
  « Algorithme de X relu », « Analyse faite sur N posts », « consigne écartée par le relecteur » ;
  dans l'état : `strategy`, `strategy_history`, `algo_watch`. Si une consigne adoptée paraît mauvaise :
  elle tombe à l'analyse suivante, ou tout de suite en vidant `strategy` de l'état, service arrêté.

- **Le format suit les résultats, installé le 24/11/2026 à 19 h 13** (`1d6404f`, 1636 tests verts sur le
  serveur, 1605 sur le Mac, `--check` au vert ; détail en section 4). Vérifié juste après dans le journal
  et dans l'état : le 24/11 est resté en jours fixes (« décidé trop tard pour ce jour »), et le plan du
  25/11 est « vidéo explicative au grand créneau (format encore peu essayé, 0 sur 3 essais) ; thread à
  la place d'un post d'actu (1,69x contre 0,99x, 7 posts mesurés) ». À regarder les jours suivants :
  la ligne « Formats du … » du journal chaque nuit, la portée des threads de 19 h (un créneau faible
  jusqu'ici : s'ils y font moins bien, la règle les retire toute seule), les « remplacé par un post »
  sur Telegram, et le coût Claude (`/budget`). Le propriétaire a été prévenu que c'est le bot qui
  s'ajuste seul à chaque post : l'assistant, lui, ne tourne pas en permanence.

- **Audit complet du 24/11/2026** (le propriétaire : « revérifie tous les angles, on doit péter le score
  maintenant ») — 119 posts de plus de 24 h, chiffres de l'API :
  - **La machine marche ; c'est le public qui manque.** Médiane de 42 vues, la même depuis quatre
    semaines, quels que soient le sujet, l'heure, le jour, l'image ou le style (tout tient entre 20 et
    60) ; 77 réactions en tout, aucun partage. Les seuls pics (100 à 211 vues) : une actu chaude portant
    un nom que tout le monde cherche (sortie de GTA VI, lancements d'OpenAI ou d'Automattic). Régler
    l'écriture ne déplace donc que ±50 % d'un petit chiffre ; il manque de vraies personnes du bon public
    devant les posts. Pipeline sain : aucun créneau perdu depuis le 19/11, les 99 « pas de réponse
    exploitable » du journal datent tous de la panne du 17/11.
  - **Moins de réactions depuis le style « alerte info » (14/11)** : 0,63 réaction par post du 28/10 au
    8/11, 1,04 du 9 au 13/11, 0,34 du 14 au 23/11 (réponses : 17 pour 24 posts, puis 4 pour 32). L'ancien
    public (tech, crypto) répondait aux astuces, aux « gm » et aux annonces pour initiés, pas aux
    nouvelles pour le grand public. La ligne grand public reste le choix du propriétaire.
  - **Photo ou pas : aucun gain de portée** (médiane 39 avec image, 43,5 en texte seul ; même sens dans
    les trois périodes et pour chaque type de post). **Question en dernière ligne : aucun gain** (38 vues
    contre 42 ; 3 réponses pour 31 posts à question, 33 pour 88 sans), alors que 24 des 32 derniers posts
    finissaient par une question : consigne ramenée à environ un post sur trois (`PLAYBOOK`).
  - **Règles de X vérifiées (novembre 2026)** : le fil classe selon les réactions prévues et le temps
    passé sur le post (mise à jour du 8/10/2026) ; coup de pouce aux auteurs peu vus, frein aux posts
    montrés hors abonnés, 2e post d'un même auteur moins bien classé (code public `xai-org/x-algorithm`) ;
    abonnés mutuels favorisés (13/07/2026) ; publier en rafale pénalise les posts suivants (mai 2026) ;
    **Communautés fermées en mai 2026**, remplacées par des fils par thème (plus de 75) que Grok trie en
    lisant les posts ; fil de vidéos verticales ouvert au monde entier (mars 2026) ; réponses
    automatiques sous les posts des autres bloquées par l'API depuis février 2026 (sauf si l'auteur nous
    mentionne ou nous cite) ; aucune pénalité connue pour les posts envoyés par l'API. Le réglage
    `made_with_ai` ne part qu'avec une image fabriquée par IA (jamais aujourd'hui).
  - **Profil du compte (lu par l'API)** : la bio date de l'ancienne ligne (« AI, tech & business, minus
    the hype. Building in public… gm ☕ »), pas de bannière, aucun post épinglé, 1 911 abonnements hérités,
    un lien vers une page de vente du propriétaire. Proposé le 24/11 — c'est LUI qui modifie son profil,
    jamais le bot ni un navigateur : la bio « The future is arriving faster than you think. AI, robots &
    video games explained in plain words, every day. No jargon, no hype. Follow to see it coming. »
    (152 caractères), la bannière `profil/banniere-x.png` (1500 × 500, style des vidéos, dessinée sur le
    serveur avec la police DejaVu), et un bon post épinglé. **Fait par lui le 24/11 vers 18 h, vérifié
    par l'API** : la bio (mot pour mot) et le post épinglé (le thread « GTA VI joué par la pensée »),
    puis la bannière (il ne trouvait pas le fichier : une copie posée sur son Bureau a réglé ça).
    L'API dit seulement qu'une bannière est en place (`profile_banner_url`) ; l'assistant ne la regarde
    pas, l'image est chez twimg.com. **Profil terminé** : ne plus en reparler, sauf pour lui proposer
    d'épingler plus tard la meilleure vidéo explicative.
  - **Rapport de santé du compte** (x.com/i/jf/under_the_hood, voir README section 9) : **aucune
    étiquette**. Rapport d'octobre 2026 (généré le 7/11, 396 posts sur la période), capture d'écran
    envoyée par le propriétaire le 24/11 : « Post labels : None in this period », « Account labels :
    None in this period ». X ne limitait donc pas le compte : la portée faible ne vient pas d'une
    sanction. Le rapport de novembre (premier mois de la ligne grand public et du mode automatique)
    sera généré vers le 7/12 : le lui faire rouvrir à ce moment-là. L'assistant ne lit jamais x.com
    lui-même, même invité (règle absolue de la section 3) : c'est le propriétaire qui envoie une
    capture ou colle le texte, et l'assistant le lui explique simplement.
  - **Corrigé et installé le 24/11** :
    - sources : retirés The Debrief (404 depuis le 19/11), IEEE Spectrum et The Guardian (403 : ils
      refusent les robots, jamais forcés), et quatre flux du groupe Future (Tom's Guide ×2, TechRadar,
      GamesRadar) ; tous les flux de ce groupe répondent 404 depuis le 24/11 vers 14 h, depuis le
      serveur comme depuis le Mac. Live Science et Space.com sont gardés au cas où ils reviennent
      (sinon, les retirer). ScienceAlert passe à son flux général filtré « tech » (l'ancien était figé
      depuis 16 jours). Ajoutés, tous testés depuis le serveur : IGN jeux, GameSpot, VGC, Dexerto jeux,
      les blogs officiels PlayStation et Xbox, The Robot Report, TechXplore, CBS News, Euronews, Wired,
      Gizmodo, 404 Media. Essai réel : 226 actus sur 36 h, 33 des 120 titres montrés à la rédaction en
      chef viennent des sources de jeux. Euronews répond tantôt 200, tantôt 406 (un refus), au Mac comme
      au serveur : gardé à l'essai, à retirer si la plupart des relevés échouent (chercher « flux
      Euronews » dans le journal) ;
    - voix des vidéos : `voice.spoken` (section 4) ; consigne des vidéos : « no voice » remplacé par
      « écrit pour être dit » ;
    - un test confondait « xbox.com » et « x.com » ; les vrais garde-fous jugent sur le nom du site ;
    - installation : `916ba82`, 1603 tests verts sur le serveur, `--check` au vert (voix comprise), bot
      relancé à 17 h 04. Premier relevé à 17 h 14 : toutes les nouvelles sources lues (GameSpot 30, IGN
      20, TechXplore 30, CBS News 20, The Robot Report 15, PlayStation 10, Xbox 10, VGC 10, Wired 9,
      Gizmodo 9, 404 Media 7), et la rédaction en chef a choisi parmi 83 titres au lieu de 31 à midi.
  - **Modèle** : le bot reste sur son `LLM_MODEL`. Le modèle le plus fort coûte le double par mot (8 $ et
    40 $ le million contre 4 $ et 20 $) : environ 170 $ par mois pour le même travail, presque tout le
    plafond de 195 $, sans toucher au vrai frein. À ne changer que si le propriétaire le demande.
  - **Ce qui peut changer l'échelle, par effet attendu** : (1) payer X pour montrer nos meilleurs posts
    au bon public (bouton « Booster » de l'app : une dépense, donc sa décision) ; (2) les vidéos, que X
    pousse dans son fil vidéo : première vraie vidéo le 25/11, puis décider d'en faire une par jour et
    d'essayer le format vertical 9:16 (rien d'officiel ne dit que 4:5 est moins montré) ; (3) le profil
    refait ; (4) coller aux très grosses actus (c'est ce qui a donné les pics) ; (5) des réponses
    écrites à la main par le propriétaire sous de gros comptes (l'API ne le permet plus).
- **Portée, bilan du 23/11/2026** (104 posts du 1er au 23/11, chiffres de l'API) : 20 à 60 vues par
  post, médiane environ 40 ; en tout 37 likes, 30 réponses, 1 signet et **aucun partage**. Abonnés :
  2 940 (4 511 fin octobre ; −1 440 le 31/10 et −101 le 18/11, deux ménages de X), hérités de la période
  NFT : peu voient nos posts, presque personne ne réagit, donc X ne les pousse pas plus loin. Les mieux :
  GTA VI (208 vues), la triche à l'examen en Corée (thread, 134), l'IA et le problème de maths de 1859
  (109). Par sujet (calcul `what_works` du 23/11) : IA qui étonne 1,7x, jeux vidéo 1,6x, vie quotidienne
  1,4x, sujets pour initiés 1,3x (jamais poussés : ligne grand public), gadgets 0,8x. Par type : threads
  1,65x, « à chaud » 1,4x, « le futur arrive » 0,95x. Texte seul et photo : pas d'écart net.
- **v6 installée le 23/11/2026** : ce qui marche + tendances (`3c81a52`, 1464 tests verts sur le
  serveur, puis `14feb27`), vidéos explicatives (`9e56d53`, `0dc69d3`, `29f67f3` ; 1539 tests verts sur
  le serveur, 1508 sur le Mac). Premier classement par sujet fait par le bot à 21 h 15 (120 posts).
  Première vidéo prévue le mercredi 25/11 à 14 h 30.
- **Essais réels des vidéos, 23/11 au soir** (`--preview explainer`, 0,22 à 0,40 $ chacun) :
  1. post refusé deux fois « trop proche d'une source » : il était comparé à l'article ENTIER (presque
     tous ses mots y sont) → comparé au titre et au résumé, comme un post (`0dc69d3`) ;
  2. script jugé « un peu technique » (« soft robot » pas expliqué, « 15 ft/s »), puis post qui
     recopiait le titre → consignes plus nettes (ses propres mots, unités en toutes lettres), motifs de
     refus traduits en consignes anglaises (`_FEEDBACK_EN`, `_NESTED_FEEDBACK`), 3 essais (`29f67f3`) ;
  3. réussi : les poubelles-robots de la gare de Shinjuku. La relecture a refusé le premier script
     (il disait que les robots roulent encore, alors que le test de 10 semaines était fini), le second
     est passé ; photo de l'article (la page officielle, un PDF de JR East, répond 403) ; vidéo de
     7 scènes, 57 s, 2 Mo, fabriquée en 118 s ; envoyée sur Telegram. Coût : 0,32 $.
  4. avec la voix off (23 h 15) : l'écran des Tesla « façon GTA » dessiné en direct par une IA ;
     42 s de voix, vidéo de 50 s (7 scènes), voix ~85 s + vidéo 98 s ; envoyée sur Telegram. La
     relecture avait accepté « GTA » (sigle non expliqué) au 2e essai : depuis `067d228`, « un peu
     technique » n'est toléré qu'au 3e et dernier essai d'une vidéo.
- Sources mortes ou qui refusent les robots : réglé le 24/11 (voir l'audit ci-dessus). Reste à voir si
  Live Science et Space.com reviennent.
- **@sabislabi est DÉJÀ abonné à X Premium** (le propriétaire l'a rappelé le 23/11/2026 ; vérifié par
  l'API : `verified_type` « blue », `subscription_type` « Premium »). Ne plus le lui proposer ; vérifier
  ce genre de chose par l'API AVANT de suggérer une dépense. La portée faible ne vient donc pas de là.
- **Dépenses chez X : « les crédits API que j'ai couvrent le reste des dépenses »** (le propriétaire,
  23/11/2026, en réponse à la proposition chiffrée de la veille du marché, environ 0,25 $ par jour) :
  accord pour la veille. Le plafond du bot reste `X_BUDGET_MONTHLY_USD=30`.
- **Veille du marché, installée le 23/11/2026** (`e5a8962`, 1544 tests verts sur le serveur ;
  `MARKET_WATCH_ENABLED=true` sur le serveur, faux par défaut dans le code) : une fois par jour, à la
  première rédaction, les 10 derniers posts de 5 gros comptes du même sujet (`market_accounts` de
  `settings.json`, sinon `DEFAULT_MARKET_ACCOUNTS` : minchoi, rowancheung, kimmonismus, Rainmaker1973,
  TheHumanoidHub), classés par réactions (likes + 2 × partages + réponses), ligne éditoriale appliquée,
  montrés à la rédaction en chef seulement (« learn what kind of story and what angle works, never copy
  them »). Lectures optionnelles : elles cèdent au budget X ; un compte introuvable est noté et n'est
  plus cherché. Essai réel à petite dose le 23/11 (minchoi, 5 posts) : comptes et chiffres bien lus.
  Payée par une économie : les statistiques de nos 50 derniers posts sont relues toutes les ~6 h au
  lieu de 3 (`analytics.REFRESH_EVERY_MIN` 350 ; ces « owned reads » coûtaient 0,40 à 0,45 $ par jour,
  le plus gros poste chez X ; les chiffres se stabilisent en 24 h). Dépense X avant : 0,50 à 0,92 $ par
  jour du 17 au 23/11.

- **Installé** : `main` `7d5e462` le 13/11 à 23 h 23, la correction de `--report` (heure de publication
  au lieu de l'heure de rédaction), puis le 14/11 la v5 : aucun média cité dans les posts, et l'image
  prise à la source (extrait vidéo, sinon photo officielle). Envoi vidéo à X vérifié pour de vrai le
  14/11 (vidéo d'essai envoyée sans être publiée : initialize → append → finalize → STATUS). Le 15/11 :
  images comme AlertesInfos (photo ou vidéo de l'article reprise comme la nôtre, 2e image logo /
  drapeau). Essai réel le 15/11 sur ChatGPT Wallet : openai.com bloque les robots, la photo de
  TechCrunch montrait l'assistant d'Amazon (écartée par Claude), le logo d'OpenAI a été retenu.
- **Panne du 17/11** : crédit Claude prépayé épuisé le 17/11 à 13 h 02 (la recharge de 24 $ du 27/10 a
  tenu trois semaines ; environ 2 $ sont partis dans les essais de la session du 13 au 15/11). Le thread
  du mardi et le post de 19 h ont été perdus ; le bot avait prévenu sur Telegram (« 💳 Claude ne peut plus
  écrire »), sans que le propriétaire le voie. Réglé le 18/11 à 8 h : crédits du forfait Ultra réclamés
  (avec son accord), puis plafond de 35 $ par mois ajouté au bot.
- **Bilan du 13/11** : `--check` au vert, aucune erreur depuis le 28/10, aucun créneau sauté du 10 au 13/11.
  Aperçu réel de la v4 : deux posts corrects, captures TechCrunch propres (abandonnées depuis).
  Abonnés : −1 440 d'un coup le 31/10 (ménage de X, pas le bot), puis environ −2 par jour. Radar et
  réponses aux commentaires : aucune suggestion utilisée (62 et 10 expirées). Le flux IEEE Spectrum
  répond 403 (refus des robots) : le bot le saute.
- **Clé Claude remplacée le 18/11/2026** (elle expirait le 26/11) : nouvelle clé sans date
  d'expiration, dans un espace réservé au bot et limité à 35 $ par mois (voir section 4, « Qui paie
  Claude »). Bot relancé à 9 h 47, `--check` au vert ; les deux anciennes clés ont été supprimées.
- **Qualité avant le nombre, installée le 19/11/2026 à 16 h 13** (`c65ad27`, 1394 tests verts sur le
  serveur) : trois versions par post et second avis, réflexion longue pour les écrire, actu chaude
  regardée toutes les 15 min avec 30 appels par jour au plus (détail section 4).
  - Avant (12 jours de journal, une seule version) : 27 posts écrits, 13 acceptés au premier essai,
    13 au second, 1 abandonné ; refus au premier essai : relecture des faits 5, trop technique 4,
    trop long 3, trop proche d'une source 2. Une version sur deux est donc refusée : avec trois
    versions, il arrive encore qu'aucune ne passe (une fois sur huit environ, par le calcul).
  - Essai réel du 19/11 (`--preview news`, sortie de Gemini 4 Neon) : trois versions écrites en 20 s
    chacune (0,05 $ pièce), second avis 0,02 $, puis le relecteur a refusé les trois (« paid » et
    « only » absents de la source ; « long » ; mots trop techniques) ; la réécriture guidée de la
    mieux classée est passée. 2 minutes, 0,38 $ en tout, post en texte seul (pas d'image à la source).
  - Vérifié dans le journal après l'installation : l'actu relevée à 16 h 31 puis à 16 h 47 (flux
    relus à chaque fois), avec un appel `pick-reactive` de 0,026 $ à chaque relevé.
  - **Bilan du 22/11 (19/11 16 h → 21/11)** : 16 posts publiés, aucun créneau perdu. Rédaction :
    11 posts acceptés au premier essai (version classée 1re par le second avis 9 fois, 2e 2 fois),
    3 après réécriture, 4 brouillons abandonnés (le post de 19 h le 19/11 au premier passage, refait
    au passage suivant ; trois essais « à chaud » sur la partie de GTA VI jouée par la pensée, dont la
    seule source était un post X de six mots : refusés par la relecture, puis publiés le 21/11 à
    12 h 18 quand un vrai article est sorti). Vérifications à chaud : 12, 25 et 19 par jour (plafond
    30). Posts à chaud : 3, 2 et 2 par jour ; deux sont partis juste après le post de 19 h (19 h 12 le
    19/11, 19 h 28 le 20/11 : 28 et 26 vues, contre 23 et 22 pour le post de 19 h). La même histoire
    deux fois (l'hypothèse de Riemann, 20/11 « pas encore vérifiée » puis 21/11 « vérifiée par deux
    groupes ») : une suite voulue par la rédaction en chef, raison écrite dans le journal. Dépense X :
    0,72, 0,63 puis 0,53 $ par jour (le relevé toutes les 15 min ne lit pas X plus souvent). Portée :
    16 à 208 vues par post, la plupart entre 20 et 45. Seuls avertissements : Telegram injoignable
    quelques minutes le 20/11 vers 0 h 50.
  - À regarder dans le journal : `Post … : version retenue parmi 3 (… rang N du second avis)`,
    `version n/3 écartée`, `version classée n refusée à la relecture`, appels `choose-<kind>`.
- **Écart autour des posts prévus ramené de 60 à 10 min le 19/11** (accord du propriétaire : « Oui,
  autorise », en sachant que deux posts proches se gênent un peu sur X). À surveiller : un post à chaud
  et un post prévu à quelques minutes l'un de l'autre, et leur portée respective.
- **En attente de la décision du propriétaire** : lancer `cleanup_v1.sh` (le dossier `auth/` et deux
  fichiers de clé SSH égarés traînent encore sur le serveur ; le script n'efface pas encore
  `config/.env.avant_pause` ni `config/.env.avant_rotation`, deux vieilles copies de clés). Le radar,
  lui, est coupé depuis le 18/11/2026.
- **Mac, façon de faire du 19/11** : clone neuf dans le dossier temporaire de la session (depuis
  GitHub, avec son `venv`), travail et tests là, les trois réglages git recopiés (auteur,
  `core.sshCommand`, `pushurl`), push et `push_from_mac.sh` depuis ce clone, puis `git pull` dans
  `~/Documents/sabislabi-x-bot` (git y répond, c'est Python qui bloque).
- **Mac du propriétaire : Documents est dans iCloud, avec des fichiers « dans le nuage seulement »**
  (le 18/11/2026, `.venv` et quelques objets `.git` du clone ne s'ouvraient plus : Python restait
  bloqué). Pour tester, travailler dans un clone neuf hors de Documents (avec son propre `venv`), puis
  recopier les fichiers modifiés dans `~/Documents/sabislabi-x-bot`.
- **À surveiller les premiers jours** :
  - la qualité des posts et des images (et la part des posts en texte seul) ;
  - les créneaux sautés (normal s'il n'y a pas d'histoire assez forte, à creuser si c'est fréquent) ;
  - le coût de Claude (`/budget`).
- **Limites connues** :
  - l'audience est héritée de l'ancienne période NFT du compte ;
  - pas encore de vraies statistiques sur la nouvelle ligne ;
  - beaucoup d'actus n'ont pas d'image à la source : l'article ne renvoie pas vers la page officielle
    (annonce faite sur X seulement), la source bloque les robots (openai.com, EurekAlert : jamais forcés),
    ou la vidéo est sur YouTube. Le post part alors en texte seul ;
  - la limite de 40 s par téléchargement est approximative, mais le relevé des flux est coupé au bout de
    120 s.
- **Pistes** :
  - après une ou deux semaines, lire `--report` et les notes de performance, puis ajuster les sources
    (`news_feeds`) et les consignes ;
  - regarder la portée des premières vidéos explicatives (type `explainer` dans `what_works`) contre les
    autres posts, et celle des posts « d'essai » (`fmt.test`) contre ceux qui suivent ce qui marche ;
  - le nombre de vidéos par semaine se règle maintenant tout seul (`FORMAT_AUTO`). Reste à essayer le
    format vertical 9:16 si les vidéos marchent (garder le cadre actuel de 1080 × 1350 au centre d'une
    image de 1080 × 1920, le fond prolongé au-dessus et en dessous) ;
  - autres formats à mesurer un jour avec la même mécanique : les sondages sur les posts d'actu, une
    vidéo courte (15 à 20 s) pour les posts « à chaud » ;
  - le dossier temporaire du Mac est nettoyé la nuit : le 24/11, le `venv` des tests avait perdu son
    `pyvenv.cfg` (« No module named pytest »). En refaire un neuf (`python3 -m venv`, puis les
    bibliothèques de `requirements.txt` sauf `kokoro-onnx`, inutile aux tests) prend une minute.
