# sabislabi-x-bot : mémoire du projet (à lire en entier avant toute chose)

Ce fichier est chargé automatiquement par Claude Code dans ce dépôt. Il dit ce qu'est le projet, où sont
les choses, les règles qu'on ne casse jamais, comment tester et installer, et comment travailler avec le
propriétaire. Détails techniques : `DESIGN.md`. Mode d'emploi côté propriétaire : `README.md`. Journal des
installations, essais et bilans passés : `HISTORIQUE.md` (pas chargé d'office : l'ouvrir seulement quand un
détail ancien manque).

## 1. Le projet en bref

- Un bot fait vivre seul le compte X **@sabislabi**. Posts **en français** depuis le 08/12/2026 (décision
  du propriétaire, 03/12/2026 : « ça ne marche pas, on va faire le compte en français, on part sur la
  même DA ») ; en anglais avant. Le propriétaire est francophone et **n'est pas développeur**.
- **Écrit directement en français, compris du premier coup (demande du propriétaire, 21/12/2026)** : « on
  ne comprend rien aux posts, c mystique, on dirait des devinettes, il faut faire les posts en français
  directement et pas traduire depuis l'anglais, aucun post n'apporte de vues, 0 engouement, 0
  engagement ». C'était sa deuxième plainte sur le sujet (la première, le 15/12, avait donné une
  correction installée le 16/12 et insuffisante). **La troisième, le 22/12**, devant un post que l'assistant lui
  montrait comme un exemple réussi (« […] On ne sait pas encore si ça vaut en France. ») : « regarde toi-même
  franchement […] ça veut dire quoi on ne sait pas si ça vaut en France ? c'est même pas français ». Depuis : des
  histoires prises d'abord dans la presse française, le ton d'un vrai compte d'actualité, des modèles écrits à la
  main, un correcteur de français puis un lecteur test avant chaque publication (sections 3 et 4).
  **Ne jamais lui redire « c'est corrigé » sur la foi de lecteurs simulés** : le 15/12 ils avaient noté 4,55 sur 5,
  et le 21/12 9 sur 10, des textes qu'il a refusés. Le juge, c'est lui. Avant de lui montrer un texte, le relire
  soi-même, phrase par phrase : un journaliste français l'écrirait-il ?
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
- **Promesse éditoriale** (compte anglais, et esprit du compte) : *the future is arriving faster than people
  think*, racontée au grand public
  (une infirmière, un chauffeur de taxi, un étudiant qui joue, un parent, un retraité), pas aux gens de la
  tech. Chaque post s'appuie sur le détail que les gens répéteront le soir. L'émerveillement passe en
  premier, avec un peu d'inquiétude quand l'article en donne. Mots simples, zéro jargon.
  Exemples voulus par le propriétaire : « Claude a dévoilé Fable 5.2 et vous ne vous rendez pas compte à
  quel point il est incroyable et terrifiant à la fois » ; « demain, quand vous jouerez à un jeu vidéo,
  il n'y aura plus besoin de manette ».
  **Compte en français depuis le 22/12/2026** (choix de l'assistant, dit au propriétaire, à juger sur les
  chiffres) : d'abord ce qui touche les gens qui vivent en France (téléphone, banque, courses, factures,
  trajets, voiture, école, travail, arnaques, données volées, une règle qui change), puis une histoire
  étonnante qui tient en une phrase, puis les noms que tout le monde connaît, l'IA qu'ils utilisent déjà,
  et le second pilier. Les grands comptes d'actu français font des milliers de « j'aime » avec ça ; les
  sites de tech, presque jamais plus de cinq (relevé par l'API, 21/12).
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
  le dit à la rédaction en chef (et, sur le compte anglais, montre nos meilleurs posts au rédacteur) ; il lit
  les tendances du jour avant chaque choix. Un post prévu sur quatre essaie autre chose. Les sujets pour initiés ne sont jamais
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
    animées (`9e56d53`) ;
  - v7 (08/12/2026) : le compte passe en français, puis les sujets ouverts (14/12) ;
  - v8 (22/12/2026) : écrit directement en français, actus françaises d'abord, heures françaises ; puis, le même
    jour, le ton d'un compte d'actualité et un correcteur de français.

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

**Ligne éditoriale** (codée dans `bot/filters.py` et `bot/french.py`, et dans les consignes : `bot/consignes_fr.py`
pour écrire en français, `bot/prompts_fr.py` pour vérifier et analyser, `bot/writer.py` pour l'anglais)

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
  (`consignes_fr.INTERDITS_OUVERTS` pour qui choisit et écrit, `prompts_fr.MISFORTUNES` pour qui vérifie). Une machine qui aide (implant, prothèse,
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
  - une relecture affirmation par affirmation (`Writer._factcheck`). Compte en français : un « oui » du
    relecteur suivi d'un reproche est un refus (`_nothing_wrong`).
- Le compte donne la nouvelle lui-même : jamais le nom du média qui l'a racontée (consignes `FAITS`
  et `NEWS_VOICE`, doublées côté code par `filters.news_outlet_cited`, qui couvre toutes les sources de `news_feeds`),
  ni celui où quelqu'un a parlé (« a dit le ministre à Franceinfo », « à l'AFP », « invité de BFMTV »). Une chaîne ou un
  journal dont on parle pour lui-même reste permis (« Canal+ augmente ses prix » : `french.CHANNELS`), comme
  l'UFC-Que Choisir et 60 Millions de consommateurs, qui font leurs propres enquêtes.
- **Du bon français, compris du premier coup** (compte en français ; demandes du propriétaire des 15, 21 et
  22/12/2026 : « c un peu mystique », « on dirait des devinettes », « c'est même pas français »). Quelqu'un qui n'a
  lu aucun article, sur son téléphone, une seule fois, comprend tout, et rien ne le fait tiquer. Écrit dans
  `bot/consignes_fr.py`, verrouillé par `tests/test_redaction_fr.py` :
  - **le ton d'un compte d'actualité français** (AlertesInfos, HugoDécrypte, Mediavenir) : la nouvelle tout de
    suite, une à trois phrases, un français de journaliste. Ni langage parlé (« du coup », « se faire avoir »,
    « en entier »), ni ton d'instituteur (« ces petites pièces qui font marcher les ordinateurs »), ni phrase qui
    dit ce qu'on ne sait pas : ce qui n'est pas sûr tient en un mot (« devrait », « selon l'entreprise ») ;
  - **la nouvelle est intéressante, pas la façon de la tourner** : jamais d'accroche, de mystère, de
    devinette, de chute, de jeu de mots, de phrase hachée. La première phrase dit toute la nouvelle ; une ou
    deux phrases apportent ce qu'on a envie de savoir ensuite ; le post s'arrête là ;
  - un nom moins connu est présenté en deux ou trois mots (« OpenAI, le créateur de ChatGPT »), ou n'est pas
    donné ; jamais en premier mot du post ;
  - pas de question à la fin, sauf celle d'un sondage ; jamais après un malheur. Un sondage ne propose que des
    réponses neutres, prises dans une liste fermée (`consignes_fr.REPONSES_SONDAGE`) : personne ne les relit
    avant la publication ;
  - **le bot imite ses modèles** (`consignes_fr.EXEMPLES`, le fil et la vidéo modèles) : ceux du 21/12 étaient lourds,
    les posts aussi. N'y mettre que des textes impeccables, écrits et relus à la main ;
  - **toujours en français d'un bout à l'autre** : le rédacteur n'a que la fiche des faits, en français ; il
    ne voit jamais l'article anglais, ni nos anciens posts comme modèles, ni un conseil d'écriture de
    l'agent d'analyse ;
  - **rien ne part si le correcteur tique** (9 sur 10, sans exception) **ni si le lecteur test n'a pas compris**
    (9 sur 10 voulu, 8 au moins après trois essais) ; sinon une autre histoire, sinon pas de post. Jamais baisser
    ces seuils pour « remplir » un créneau ;
  - ces consignes restent courtes : ne pas y empiler une règle par défaut trouvé (c'est ce qui avait rendu
    les anciennes illisibles) ; corriger l'exemple ou la phrase en cause.
- **Le vocabulaire français des interdits** est dans `bot/french.py`, et `bot/filters.py` l'applique
  toujours, en plus de l'anglais (la ligne ne dépend pas de la langue).
- **Argent : raconter, jamais promettre.** Le compte dit ce qu'une vraie personne a gagné d'après un
  article (« d'après lui » quand le chiffre vient d'elle) ; il ne dit jamais au lecteur qu'il gagnera
  quoi que ce soit, ni où mettre son argent. Le code refuse les formules de vendeur (`french.HYPE_RE` :
  « argent facile », « revenus passifs », « Gagnez 5 000 € », « sans effort », « méthode secrète »…), le
  relecteur refuse toute promesse et toute étape de méthode absente de l'article (`FACTCHECK_FRENCH`).
- **Jamais de lien externe** dans les posts (consigne du propriétaire, 14/11/2026 ; même un lien YouTube
  vers une vidéo officielle), ni hashtag ni @mention. 280 caractères pondérés au maximum en
  français (240 pour le post qui porte une vidéo), 260 en anglais.
- Les images ne montrent jamais la marque d'un autre média (voir « Image »).

## 4. Architecture (détails dans `DESIGN.md`)

- `bot/sources.py` :
  - 98 flux (`config/settings.json` → `news_feeds`), dont 43 en français (`"lang": "fr"`, 22/12/2026) et 6 de
    jeux vidéo en anglais ;
  - tri des actus : `audience_factor`, `appeal_of`, `top_for`. Compte en français : les titres français
    d'abord, 70 % de la liste (`FRENCH_SHARE`), classés entre eux ; classés avec les autres, aucun
    n'arrivait dans les vingt premiers. Le quotidien des gens (`_QUOTIDIEN_RE`) reçoit le même coup de
    pouce que les mots qui intriguent ; une promo déguisée en actu tombe en bas de liste (`_PROMO_FR_RE`) ;
  - les journaux généralistes passent par le filtre `"quotidien"` (même liste de mots) : sinon faits divers,
    football et politique remplissent la liste. Un mot manque ou est de trop : le corriger là ;
  - bons plans, relecture du 14/12/2026 : « Test » suivi d'un produit (« Test du Galaxy S26 : … ») est
    un banc d'essai, mais « Test Flight 12: SpaceX… » ou « Test COVID-19 : … » restent des actus ; un
    ancien prix (« 699 € au lieu de 899 € ») n'est pénalisé qu'après « à », « : », en début de titre ou
    avec un mot de magasin (chez, Amazon, Fnac, promo, soldes…), jamais pour « ce robot coûte 20 000 € au
    lieu de 100 000 € » ; une baisse de facture, de consommation ou d'émissions n'est pas une promo ;
  - filtres : sujets militaires (`filters.MILITARY_RE`), bons plans (`_SHOPPING_BLOCK_RE`), sujets des
    flux généralistes (`topic_filter`) ;
  - lecteur d'article (`fetch_article_text`, `article_text`) : il garde l'histoire qui suit le titre
    `<h1>`, jamais l'histoire suivante de la page.
- `bot/writer.py` (l'écriture du compte ANGLAIS, et ce qui sert aux deux : relecture des faits, photos,
  réponses, agents d'analyse ; l'écriture en français est plus bas) :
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
  `bot/redaction_fr.py`, `bot/consignes_fr.py`, `bot/french.py`, `bot/prompts_fr.py`) :
  - `french.is_french(settings)` ; l'anglais reste le défaut et n'a pas bougé d'une ligne ;
  - **l'écriture** (`bot/redaction_fr.py`, classe `RedactionFR`, consignes dans `bot/consignes_fr.py` ; 22/12/2026) :
    `Writer` lui confie posts, posts à chaud, fils et vidéos dès que le compte est en français
    (`self.redaction`). Dans l'ordre :
    1. `choisir` (appel `pick-<genre>`) : jusqu'à trois histoires parmi 120 titres (40 à chaud, dont dix places
       pour l'étranger, annonces officielles d'abord), les français d'abord ; elle voit la semaine déjà
       racontée, ce qui marche et les tendances. Ne lui sont plus montrés (`_encore_possibles`) : les articles
       de nos posts des 7 derniers jours, et ceux d'une histoire essayée en vain ces 3 derniers jours
       (`histoires_ecartees` dans l'état ; trop mince pour un fil ou une vidéo, elle peut encore faire un post) ;
    2. `fiche` (`fiche-<genre>`) : les articles lus une fois, les faits notés en français de journal, avec ce que
       les gens répéteront, les présentations et les réserves ; une histoire creuse, ou une règle, un prix ou un
       service dont rien ne dit qu'il vaut pour la France, s'arrête là ;
    3. `_versions` (`post-<genre>`) : trois versions — `ALERTE` (la nouvelle seule), `DÉTAIL` (avec ce que les gens
       vont répéter), `PRATIQUE` (avec ce que ça change) —, notées dans `fmt.hook` pour que les chiffres disent
       laquelle plaît ; la question d'un sondage est rendue à part, et `_sans_question` retire celle que le
       rédacteur colle par habitude ;
    4. `relire` (`correcteur-<genre>`, consigne `CORRECTEUR`) : un correcteur de journal, qui n'a que les textes,
       signale ce qui n'est pas du bon français, corrige, puis relit ce qu'il a changé, au milieu des autres
       textes (`RELECTURES` : trois passages au plus ; la note est celle du texte rendu). Sous `FRANCAIS_VOULU`
       (9), le texte est réécrit avec ses remarques. Il passe sur chaque version, chaque post d'un fil, chaque
       champ d'une vidéo (une citation est jugée, jamais corrigée) et la question d'un sondage ; ce qu'il rend
       repasse par les garde-fous du code (`_controle`) ;
    5. `lire` (`lecteur-<genre>`) : un lecteur qui n'a QUE les textes dit ce qu'il a compris, ce qui l'a
       bloqué, et note clarté et envie sur 10. Un fil est lu deux fois : le premier post seul, puis tout ;
    6. `_factcheck`, articles sous les yeux ; il reçoit aussi ce que le lecteur a compris, pour arrêter un
       texte exact qui ferait croire autre chose.
    Correcteur et lecteur numérotent leurs réponses 1, 2, 3 ; sinon on redemande une fois, puis aucun de ces
    textes ne part (`_numerotes`).
    Seuils en tête du fichier (`CLARTE_VOULUE` 9, `CLARTE_MIN` 8, `ENVIE_VOULUE` 7, `ENVIE_MIN` 5, `ENVIE_CHAUD`
    6), étalonnés le 21/12 : 6,8 de clarté en moyenne pour les 34 posts que le propriétaire ne comprenait pas,
    9,2 pour douze posts clairs écrits à la main. Le correcteur, étalonné le 22/12 : 5 en moyenne pour dix
    textes bancals du 21/12 (4 pour celui que le propriétaire a montré), 9,7 pour dix-huit vrais posts de
    comptes d'actualité ou écrits à la main ; il n'a que le texte exprès (avec la fiche, il réclamait des détails et
    alourdissait de bonnes phrases). Le lecteur, rendu moins sévère sur les noms le même jour : 7,3 et 9,2 sur les
    mêmes textes. Trois essais par histoire, trois histoires par créneau.
    `RedactionFR.probleme` : vide quand Claude est en panne (`en_panne` : le créneau sera retenté), rempli quand
    rien n'était assez bon (le créneau est sauté, une histoire à chaud n'est pas retentée de la journée). Une
    réponse illisible fait seulement passer à l'histoire suivante. Au pire, un créneau coûte une soixantaine
    d'appels à Claude (le double pour la semaine en revue) ;
  - les refus sont redits au rédacteur en français (`retour_fr`, `_RETOURS`) ; un nouveau motif de refus dans
    `filters` doit y avoir sa ligne ;
  - sondages (`_sondage_sur`, limites tenues par le code) : quatre par semaine au plus (`SONDAGES_SEMAINE`), à la
    place de la photo, jamais à chaud, jamais juste après une question, jamais sur un malheur, la politique, la
    police, la justice ou la religion (`_sensible` : la liste fermée), réponses de la liste seulement. Au moindre
    doute, le post part sans sondage, avec sa photo ;
  - ce qui reste en anglais : la relecture des faits, l'agent d'analyse, les réponses aux commentaires et le
    choix des photos (`prompts_fr`, assemblés par `writer._swap` dans `_FRENCH_SET` ; si un passage anglais
    attendu disparaît, l'import échoue). Ces textes-là ne sont jamais publiés ;
  - second pilier : deux genres de fil (`method` « la méthode de quelqu'un », `howto` « mode d'emploi »), deux
    sujets (`ai-money`, `how-to`). `Writer.thread_plan` : une liste dans l'ordre — la formation, l'histoire
    préférée, l'autre (`timely` / `future`) — coupée au nombre de candidats (3 par défaut) ; le premier qui
    donne un fil assez bon part. Le genre de formation essayé en dernier est noté (`lesson_tried`), pour que
    `method` et `howto` alternent même les jours où rien ne part ; le week-end, la semaine en revue d'abord
    (quatre nouvelles au moins). Les histoires du second pilier
    (`sources.PILLAR_RE`, `is_pillar` : une personne qui gagne de l'argent ou une audience avec l'IA,
    le mode d'emploi d'un outil d'IA) passent en tête des listes des threads et des vidéos
    (`top_for("lesson")`, un tiers de la liste au plus, fraîcheur d'une semaine) et reçoivent le bonus
    de 1,6. La précision passe avant tout (relecture du 14/12/2026 : sur 1 161 vrais titres, les 19 marqués
    étaient tous faux — salaires, procès, faits divers) : un gain, un âge avec de l'argent ou une audience
    comptent seulement avec un outil d'IA nommé ou « IA » dans le même titre, une audience avec un verbe de
    croissance (atteint, dépasse, cartonne…), jamais une perte, une arnaque, un vol, un procès ou un
    bannissement ; une marque ou une institution n'est pas un créateur ; « Claude Lelouch » n'est pas
    Claude ; un mode d'emploi pour se débarrasser d'un outil ou ouvrir une fuite n'en est pas un. Ces
    histoires sont rares dans la presse : une seule sur les 1 161 titres du 14/12 ;
  - **sujets ouverts** (`OPEN_TOPICS`, vrai sur le serveur, faux par défaut ; décision du propriétaire
    du 08/12/2026, section 1) : `filters.configure(settings)` au démarrage, `filters.open_topics()`.
    Le code ne refuse plus que la liste du propriétaire, le suicide et les violences sexuelles
    (`ALWAYS_RE`), les paris, les promesses de gain (`french.HYPE_RE`), le nom d'un média et le jargon ;
    les réponses aux commentaires et le radar gardent les contrôles fermés (`strict=True`). Consignes :
    `consignes_fr.INTERDITS_OUVERTS`, `prompts_fr.STRATEGY_OFF_LIMITS_OPEN`, et un troisième avis du relecteur, `safe`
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
  - tendances : Google Trends France seulement (plus les États-Unis ni Hacker News depuis le 22/12/2026) et
    Wikipédia en français (`GOOGLE_GEOS_FR`, `WIKI_URL_FR`) ;
    le rapprochement d'un post avec une tendance lit les accents et ignore les mots-outils français
    (`trends._MATCH_STOP_FR`) ;
  - sources : 43 flux français — la tech (Numerama, Le Monde Pixels, CommentCaMarche, Phonandroid, Frandroid,
    Clubic, BFM Tech…), le quotidien (Franceinfo, TF1 Info, HuffPost, Europe 1, 20 Minutes, Midi Libre,
    Ouest-France, filtrés), la consommation et la voiture (BFM Conso, BFM Auto, Automobile Propre), les
    arnaques (Cybermalveillance.gouv.fr), les jeux (Jeuxvideo.com, Gamekult…), la science (Futura, Sciences
    et Avenir) — et 8 flux « créateurs et modes d'emploi » en anglais, filtrés sur l'IA. Essayés le 21/12 et
    écartés : Le Figaro, Le Parisien (une), l'édition du soir d'Ouest-France (ils refusent les robots, jamais
    forcés) ; service-public, Que Choisir, 60 Millions, actu.fr, Capital, Geo, RTL (pas de flux lisible).
    Retirés avant : 01net (14/12) et The Robot Report (15/12), pages anti-robots ; leurs noms restent dans la
    liste des médias jamais cités. Threads et vidéos puisent dans 7 jours d'actu (`scheduler.news_hours`) ;
  - `STATS_SINCE` (`utils.line_start`, posé à l'installation) : « ce qui marche », le choix des formats
    et l'agent d'analyse ne regardent que les posts publiés depuis (`Analytics._posts`), et les
    consignes décidées pour l'ancienne ligne ne sont plus suivies (`Strategist.memo`). Remis à l'heure de
    l'installation le 22/12/2026, une seule fois (marque `FRENCH_WRITING_SINCE` dans le `.env`). Tant qu'il y a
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
    en entier, accroches qui marchent ; compte anglais seulement) ; jamais les sujets pour initiés
    (`OFF_LINE_TOPICS`) ;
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
    (« ci-dessous », « more below » : `_POINTS_BELOW`). **Compte anglais seulement** : en français,
    `Bot._perf` ne donne plus rien au rédacteur (« Patience, colosse. » était l'un des trois modèles à
    imiter) ; ce qui marche ne guide plus que le choix des histoires.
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
    jour » ailleurs) ; depuis le 23/12/2026, aussi les jours au planning fixe, où c'est le post qui avait cédé
    sa place qui revient (ce jour-là, une vidéo refusée avait fait perdre le post de 12 h 30 ; installé à 13 h 22,
    `086c513`) ;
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
    avec son fondement (nos chiffres, l'algorithme ou les tendances) et ses chiffres. **Compte en français
    (22/12/2026) : ses consignes d'écriture sont ignorées** (`Strategist._review`) ; il ne décide que des
    histoires et du nombre de posts. La façon d'écrire est fixée par le propriétaire ;
  - **le code écarte** (`strategy.directive_problem`) ce qui touche aux règles (liens, hashtags,
    mentions, réponses sous d'autres comptes, nombre de posts, sujets pour initiés, sujets interdits,
    certaines tournures d'argent : `_money_push`, voir section 8), ce qui repose sur moins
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
    post d'actu à 9 h, s'il est à 3 h des autres) et le plafond des posts « à chaud » (1 à 5). **L'argent d'abord, dans le code**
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
- **Veille du marché** (`TrendWatch.refresh_market`, `MARKET_WATCH_ENABLED`, 23/11/2026) : une fois par jour, les
  10 derniers posts de gros comptes, classés par réactions, montrés à la rédaction en chef seulement (ce qui
  fait réagir, jamais à copier) ; lectures X payantes (0,20 $ par jour environ), qui cèdent au budget. Compte
  en français (22/12/2026) : `config.MARKET_ACCOUNTS_FR` (AlertesInfos, CerfiaFR, Mediavenir, HugoDecrypte), 10
  posts montrés ; les comptes américains ne servent plus qu'au compte anglais. Changer la liste relance une
  lecture tout de suite et oublie les anciens comptes.
- **Tendances du jour** (`bot/trends.py`, `TrendWatch.block()`, `TRENDS_ENABLED`) : recherches Google
  qui montent (France ; États-Unis et Royaume-Uni en anglais), pages Wikipédia les plus lues la veille,
  première page de Hacker News (anglais seulement), annonces X les plus aimées (cache déjà payé) ; gratuites, une fois par heure ; données à la rédaction en chef
  seulement (`Writer.set_editor_context`), jamais au rédacteur : ce n'est pas une source de faits.
- **Vidéos explicatives animées** (`bot/explainer.py`, `Writer.draft_explainer`, 23/11/2026) :
  - `EXPLAINER_SLOTS` (vide par défaut) ; la vidéo prend la place du post prévu à moins d'1 h ; un jour
    de thread, le thread passe avant ; rédigée 1 h 30 avant en mode auto ;
  - script de Claude (`EXPLAINER_PROMPT` ; en français `consignes_fr.VIDEO`, relu par le correcteur, lu par le lecteur test) : titre, 2 à 5 scènes (`fact`, `steps`, `compare`,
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
    propriétaire le 24/11/2026** (« Garde cette voix ») : `af_heart`, une voix de femme américaine (en
    français : `ff_siwis`, la seule du modèle) ; ne plus lui poser la question. Ce qui est dit = ce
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
- **Rythme du serveur** (nombre de posts choisi par le propriétaire, 18/11/2026 : 3 prévus et 3 à chaud au
  plus ; réglé dans `config/.env`). **Heures françaises depuis le 22/12/2026** (choix de l'assistant, dit au
  propriétaire : les anciennes, 14 h 30, 19 h et 23 h, étaient celles des Américains). Avec
  `FORMAT_AUTO=true`, les JOURS de thread et de vidéo ne servent que de repli : le format de chaque jour suit
  les résultats (voir plus haut) :
  - `POST_SLOTS=tip@12:30,news@18:00,news@21:00` (la pause de midi, la sortie du travail, la soirée) ;
  - `THREAD_SLOTS=tue@12:30,thu@12:30,sun@11:00`, `EXPLAINER_SLOTS=mon@12:30,wed@12:30,fri@12:30` : le fil ou la
    vidéo prend la place du post de 12 h 30, le nombre de posts ne change pas ;
  - post « ça vient de tomber » : `REACTIVE_MAX_PER_DAY=3`, entre 7 h 30 et 22 h 30, actu regardée toutes les
    30 min (`REACTIVE_CHECK_EVERY_MINUTES=30`, 30 appels par jour au plus) ; 60 min d'écart avec un post
    prévu comme entre deux posts à chaud (`REACTIVE_SLOT_GAP_MINUTES=60` ; 10 du 19/11 au 21/12, avec
    l'accord du propriétaire, pour ne pas rater les annonces américaines du soir). La mémoire des flux suit
    l'intervalle (`NewsHub._cache_ttl`) ; les comptes X restent lus toutes les 2 h au plus.
  - Sans histoire assez forte, un créneau est sauté exprès. Si Claude tombe pendant la rédaction, le
    créneau est rédigé à son retour.
- **La qualité avant le nombre** (choix du propriétaire, 19/11/2026 ; `POST_VERSIONS` ne sert plus qu'au compte
  anglais : en français, trois versions en un seul appel) : il a demandé s'il fallait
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
  le vrai ffmpeg) ; 6 853 tests sur le Mac au 23/12/2026 (sans les 35 de l'installateur), 6 887 (1 ignoré exprès) sur le serveur.
  Compte en français : réponses de Claude simulées dans `tests/fr_flow.py`. Sur le Mac, les tests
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

## 8. État au 22/12/2026, décisions prises, limites connues, pistes

Les installations et bilans plus anciens sont dans `HISTORIQUE.md`.

### Du bon français, le ton d'un compte d'actualité — installé le 22/12/2026 à 13 h 02 (`454eea6`), modèles retouchés à 13 h 20 (`725b4a1`)

- **La demande** (22/12/2026 à midi, devant un « après » que l'assistant lui montrait comme réussi) : « regarde
  toi-même franchement […] « On ne sait pas encore si ça vaut en France. » ça veut dire quoi on ne sait pas si ça
  vaut en France ? c'est même pas français ».
- **Il avait raison, et pas sur une seule phrase** : relus un par un, presque tous les textes du 21/12 avaient ce
  défaut (« Mais pas avant fin 2028 environ », « Les députés européens ont voté : si un escroc… », « L'Europe l'a voté,
  mais pas avant… », « donc cartes et applis peuvent tomber en panne »). Le lecteur test leur mettait 9 ou 10.
- **D'où ça venait** : les consignes du 21/12 demandaient d'écrire « comme à un proche au téléphone », de tout
  expliquer et de dire ce qu'on ne sait pas ; les exemples à imiter étaient eux-mêmes lourds ; personne, dans la
  chaîne, ne jugeait la langue ; et cette histoire (une règle de Fortnite dont rien ne disait qu'elle valait ici)
  n'aurait pas dû être racontée.
- **Ce qui a changé** (sections 3 et 4) : le ton d'un compte d'actualité ; dix posts, un fil et une vidéo modèles,
  écrits à la main ; le correcteur ; la question d'un sondage à part (« Bonne ou mauvaise idée ? » finissait
  presque tous les premiers essais) ; une fiche qui écarte ce qui ne concerne pas la France.
- **Ce jour-là** : bot mis en pause de 12 h 14 à l'installation, vidéo de 12 h 31 retenue (écrite avant ce
  changement). Le post du matin sur la BCE, écrit par la version du 21/12, est resté en ligne. Premier vrai post de
  la nouvelle version à 13 h 06, en texte seul (la photo était une image de banque d'images) : « Le Parlement européen
  a adopté des textes qui obligeront les banques à rembourser les victimes de faux conseillers bancaires, même quand
  elles ont validé le virement. Aujourd'hui, beaucoup de banques refusent en invoquant une « négligence grave ». »
  Le deuxième, à chaud, à 15 h 33, avec photo, d'après trois articles anglais : « Le service en ligne des consoles
  Xbox de Microsoft est en panne dans le monde entier ce mardi. Des joueurs disent ne plus pouvoir lancer GTA 6, même
  pour jouer en solo, alors qu'ils ont acheté le jeu. »
- **Essais réels** (rien de publié), relus un par un par l'assistant comme un lecteur français qui n'a pas lu
  l'article : 55 histoires de la semaine et du jour, 43 écrites et 12 écartées à la lecture (dont la règle de
  Fortnite) ; six fils, un refusé ; quatre vidéos, deux refusées après trois essais (des écrans se contredisaient) : un
  post prend alors leur place. Par exemple : « Les banques devront rembourser intégralement les victimes de faux
  conseillers bancaires, a décidé le Parlement européen. Jusqu'ici, beaucoup refusaient, car le client avait validé
  lui-même le virement. La règle devrait s'appliquer fin 2028. » Coût : 17,14 $ de Claude (crédits gratuits, comptés
  dans le plafond ; 122 $ pour décembre au 22 à 16 h).
- **Le vrai étalon** : les 34 posts du 16 au 21/12, ceux qu'il ne comprenait pas. Le correcteur ou le lecteur test en
  arrêtent 31 (le lecteur seul en laisserait passer 8) ; les trois autres (Cdiscount, Miami, le pneu crevé) sont
  clairs. Aucun des dix textes bancals du 21/12 ne passe. **À relancer
  après tout changement des consignes `CORRECTEUR` ou `LECTEUR`** : `tests/etalon_fr.py` (0,80 $, rien de publié ; la
  commande est en tête du fichier).
- **Coût** : le correcteur ajoute 0,02 à 0,04 $ par texte ; un post complet, choix compris, 0,25 à 0,35 $. Au pire
  (tout refusé, trois histoires, sept jets), 60 appels à Claude pour un créneau, 39 avant ; 117 pour un fil.
- **Revue indépendante** (un agent, un tour) : rien de grave ; compte anglais inchangé ; une panne de Claude au
  milieu n'écarte aucune histoire. Corrigé avant d'installer : la voix d'une vidéo ne lit pas le mot en gros (la
  vidéo modèle ne voulait rien dire sans lui) ; une citation n'était jugée par personne ; un texte accepté puis jugé
  mauvais partait quand même ; « Aucun défaut. » pouvait remplacer un post ; le relecteur des faits acceptait encore
  « On ne sait pas encore si ça vaut en France » et réclamait des « environ » ; cinq modèles peu clairs.
- **Nos chiffres au 21/12** (posts de plus de 20 h) : anglais, 122 posts, 41 vues en médiane, 31 « j'aime » ; français
  du 08 au 15/12, 44 posts, 34 vues, 2 « j'aime » ; du 16 au 21/12, 29 posts, 34 vues, 1 « j'aime ».
- **Ce qui marche en France, lu par l'API** : AlertesInfos 957 à 15 231 « j'aime » par post, Mediavenir 3 379 à 5 473,
  CerfiaFR 297 à 6 206 ; Numerama, Frandroid, Phonandroid et TF1 Info presque tous entre 0 et 5. Une phrase,
  comprise tout de suite, sur la vie des Français. Côté IA, ce qui a pris chez CerfiaFR les 21 et 22/12 : une IA qui repère 116
  sites archéologiques sous les forêts françaises (1 817), une autre qui « lit » un vinyle avec la caméra d'un
  iPhone (1 671).
- **Son verdict, le 22/12/2026** : « Oui, c'est clair », devant les deux posts en ligne (les banques et les faux
  conseillers, la panne des Xbox) et un essai (la baisse des prix à la pompe), montrés tels quels. **C'est le style à
  garder** : ne pas toucher au ton, aux modèles ni aux seuils sans une nouvelle remarque de sa part. Il n'a pas encore
  jugé un fil ni une vidéo. Premier sondage accepté par X le 22/12 à 18 h (« Vous êtes déjà passé à la fibre ? ») ;
  première vidéo le 23/12 à 13 h 30 (la photo d'Apollo 8, 47 s, regardée par l'assistant : propre) ; aucun fil encore.
- **Premiers chiffres de cette version** (relevé du 23/12 au matin) : la panne des Xbox, 395 vues, le deuxième meilleur
  post sur 199 mesurés ; les autres, 17 à 40 ; toujours aucun « j'aime ».
- **À surveiller** : son avis sur les fils et les vidéos ; les créneaux sautés (« mal écrit », « pas clair » dans le journal : s'il
  y en a beaucoup, revoir les modèles ou les histoires, jamais les seuils ; une version « refusée » sans motif était
  claire mais sous l'envie minimale) ; laquelle des trois versions plaît
  (`fmt.hook`) ; un premier sondage accepté par X ; le coût.

### Les vues : diagnostic du 22/12/2026, avec le propriétaire

Point de départ, pour comparer plus tard : 2 875 abonnés, 1 909 abonnements, 35 à 40 vues par post, presque aucun
« j'aime ».

- **X ne limite pas le compte.** Rapport de novembre envoyé par le propriétaire (x.com/i/jf/under_the_hood, que lui
  seul peut ouvrir) : 207 posts, aucune étiquette, ni sur les posts ni sur le compte. Pareil en octobre. Celui de
  décembre, le premier mois en français, sortira vers le 07/01/2027.
- **Le passage au français n'est pas la cause.** Vues médianes par semaine depuis le 09/11 : 48, 40, 44, 40 en
  anglais, puis 34 et 37 en français (199 posts mesurés). L'assistant lui avait dit le contraire : corrigé.
- **Les abonnés sont actifs, mais ce ne sont pas des lecteurs français.** Les 100 derniers arrivés, lus par l'API
  (0,11 $, 1 $ au pire) : 62 ont publié dans la semaine, 3 ont l'air francophones, 35 parlent de crypto ou de NFT, 74
  suivent plus de 1 000 comptes.
- **Le code de X** (`phoenix/README.md`) : pour montrer un post à des inconnus, X compare son sujet ET son auteur avec
  ce que chaque lecteur a déjà regardé, son pays et sa langue. Un compte connu depuis 2020 d'un public anglophone et
  crypto part sans doute avec un handicap en français (une déduction, pas une certitude).
- **Un commentaire bien placé vaut huit posts.** Sous quatre posts d'AlertesInfos et de CerfiaFR (IA, X, Roissy), les
  commentaires de comptes certifiés laissés dans la première heure font 329 vues en médiane (39 mesurés, 14 au-dessus
  de 1 000) ; ceux laissés 3 à 6 heures après, 62 (0,24 $). X Premium, qu'il a, fait remonter les réponses.
- **Conseil donné** : deux ou trois commentaires par jour, écrits et postés par lui, dans l'heure, sous les grands
  comptes français, avec un vrai fait et ses mots à lui (X étiquette les réponses qui sentent l'IA sous les posts très
  vus : `RiskyHighVizReply`) ; refaire les comptes après deux semaines. Pas de compte neuf pour l'instant : il
  repartirait de zéro lui aussi, sans l'ancienneté ni Premium. Pas de publicité : 1 à 4 $ par abonné, d'après des
  chiffres mondiaux d'agences. Les « communautés » de X ont fermé en mai 2026.
- **Il a demandé que le bot commente seul** (22/12/2026 : « laisse le bot commenter les comptes français qui ont
  beaucoup d'engagement comme Cerfia […] ou AlertesInfos ou les grosses pages actu foot, des commentaires
  humoristiques, interactifs »). **Impossible, revérifié ce jour-là** : depuis le 23/02/2026, l'API de X refuse (403)
  toute réponse envoyée par un programme, sauf si l'auteur du post nous a mentionnés ou cités ; et piloter le site avec
  un robot expose à un bannissement définitif. Ne pas chercher de contournement.
- **À la place** : l'assistant écrit les commentaires (drôles, courts, sur des posts légers de moins d'une heure ;
  jamais la politique, un malheur, un pari) et donne un lien qui ouvre X avec le texte déjà écrit
  (`https://x.com/intent/tweet?in_reply_to=…&text=…`, documenté par X) ; lui appuie sur « Répondre ». Comptes foot lus
  ce jour-là : ActuFoot_ (9,0 M d'abonnés), footmercato (4,7 M), lnstantFoot avec un L minuscule (2,5 M), Footballogue
  (1,9 M). Une lecture des derniers posts coûte 0,10 à 0,25 $.
- **Sa décision** (23/12/2026) : « Non merci » à des commentaires préparés chaque jour (4 $ par mois). Ne plus le lui
  proposer ; en écrire seulement s'il le demande.

### Décisions du propriétaire et faits acquis : ne pas les redemander

- **Délégation** (24/11/2026) : « il peut régler même les limites de post si nécessaire […] juste pour l'argent
  fais attention, pour le reste analyse les situations et prends les bonnes décisions ». Décider et faire, sauf
  dépense. Il avait aussi écrit « pour mes règles je vois pas de quoi tu parle » : les règles de la section 3
  lui ont été rappelées et **restent en vigueur** ; ne jamais en lever une sur la foi de cette phrase.
- **Étiquette « Automated » de X : décision « Non »** (24/11/2026 au soir), et la bio ne dit pas que le compte
  est automatique. Il connaît le risque (suspension, retrait de l'API, bannissement) et l'accepte. **Ne plus lui en
  reparler**, sauf sanction, changement de règle de X, ou s'il pose lui-même la question.
- **Jamais de like par le programme**, même sur nos posts (section 3) ; pas de bouton Telegram pour ça.
- **Profil terminé** : bio en français en place mot pour mot (vérifiée par l'API le 14/12), bannière en place.
  Le post épinglé est, depuis la mi-décembre, une vidéo en français du 15/12 (« Vous décrivez un petit outil, et
  Claude le pose… »), écrite dans l'ancien style : lui proposer mieux ; c'est lui qui l'épingle.
- **@sabislabi est déjà abonné à X Premium.** Vérifier ce genre de chose par l'API avant de suggérer une dépense.
- **Dépenses X** : « les crédits API que j'ai couvrent le reste des dépenses » (23/11/2026) ; plafond du bot
  30 $ par mois. **Claude** : 195 $ par mois, jamais sa carte (section 4).
- **Modèle** : garder `LLM_MODEL` ; ne le changer que s'il le demande.
- **Consignes d'argent de l'agent d'analyse** (`strategy._money_push`, 15/12/2026) : deux règles à la suite, une
  seule suffit pour écarter une consigne. `_v1_money_push` (motifs `_V1_…`) est la règle du 14/12 recopiée
  telle quelle : **ne pas la modifier** (empreinte vérifiée par `tests/test_r12_installed_rule.py`). Une
  prochaine règle devra laisser passer les 59 consignes honnêtes de `tests/test_r16_final_hunt.py`
  (`HONEST_MONEY_NEIGHBOURS`). Une liste de mots ne reconnaît pas tout : le reste est au relecteur de l'agent
  et aux contrôles de chaque post. Détail dans `HISTORIQUE.md`.
- **Règles des sources** (bons plans, tests de produits) : ne plus les retoucher cas par cas ; chaque tour
  cassait le cas d'à côté (branche `wip-sources-r7-not-installed`, pas installée exprès).
- **En attente de sa décision** : lancer `cleanup_v1.sh` (le dossier `auth/`, deux fichiers de clé SSH égarés ;
  le script n'efface pas encore `config/.env.avant_pause` ni `config/.env.avant_rotation`).

### Ce que le code de X dit (à connaître avant de parler de portée)

- **Poids** (lecture du 19/12/2026) : partage par copie du lien 20, citation 7, réponse 5, partage par message 5,
  abonnement 4, like 0,7 ; signalement −234, masquer −58,8, « pas intéressé » −53, bloquer −31.
- **Coup de pouce aux comptes peu vus** : un post original de moins de 2 heures et de moins de 200 vues, un seul
  par fil demandé, tiré au sort selon ses likes rapportés à ses vues. Un ou deux likes dans les premières vues
  doublent ou triplent ses chances ; le bot n'a pas le droit de les donner, le propriétaire peut, à la main.
- **Photos et vidéos** : les ouvrir ne rapporte presque rien ; c'est le temps passé qui compte. Plusieurs posts du
  même auteur dans un fil : chaque suivant est minoré.
- **Ce qui fait limiter un compte** : textes en double, et un score « llm_slop » (contenu d'IA sans valeur). Les
  rapports d'octobre et de novembre ne montrent aucune étiquette (voir « Les vues : diagnostic »).
- L'agent spécialiste relit ce code seul chaque semaine (`algo_watch.brief` dans l'état).

### Façons de faire apprises

- **Mac** : Documents est dans iCloud (fichiers « dans le nuage seulement » : Python y reste bloqué). Travailler dans
  un clone neuf du dossier temporaire de la session, avec son `venv` (`requirements.txt` sauf `kokoro-onnx`),
  les trois réglages git recopiés (section 7), pousser et installer depuis ce clone, puis `git pull` dans
  `~/Documents/sabislabi-x-bot` (git y répond).
- Le dossier temporaire du Mac est nettoyé la nuit : **pousser sur une branche `wip-…` dès la première étape**,
  puis avancer `main` au moment d'installer (`git push origin wip-…:main`).
- Si le Mac se met en veille pendant une installation, elle continue sur le serveur : lire la fin du dernier
  `~/xbv2_deploy_*.log` (« V2_OK », « FIN_DEPLOIEMENT 0 »).
- Tests en quatre parties lancées ensemble : 15 secondes au lieu d'une minute. Une limite de temps dans un test
  doit tenir sur le serveur, neuf fois plus lent.
- **Installer hors des créneaux** : un post est rédigé 45 min avant son heure (fil, vidéo : 90 min), et un
  créneau reste ouvert 2 heures. Le soir après 23 h 15, ou le matin entre 9 h et 10 h 30.
- `AGENTS.md` dans `~/Documents/sabislabi-x-bot` : une copie de novembre de ce fichier, faite pour un autre
  assistant (Codex), jamais commitée et périmée (elle dit « posts en anglais »). Pas à nous : ne pas y toucher.

### Limites connues

- L'audience est héritée de l'ancienne période du compte (voir plus haut).
- Une image manque quand la source bloque les robots ou que la vidéo est sur YouTube : texte seul.
- Flux qui échouent parfois et sont gardés : Euronews (406), Journal du Geek (403).
- Le nom d'un média : le code reconnaît les tournures courantes (les 21 essayées le 22/12) ; une tournure rare
  reste au relecteur des faits.
- L'installateur remet `REACTIVE_CHECK_EVERY_MINUTES` à 15 s'il vaut 20 ou 60, et `REACTIVE_MAX_PER_DAY` à 1 s'il
  vaut 2 ou 4 (vieilles lignes de `migrate_env_v2.sh`) : choisir d'autres valeurs (le serveur a 30 et 3).
- Vidéos en français : la voix ne dit pas les unités en toutes lettres (« km », « $ », « M€ »).
- Un commentaire qui contient « mort de rire » ne reçoit pas de réponse automatique (le mot « mort »).

### Pistes

- Après une semaine de la nouvelle version : lire `--report`, comparer les sujets et les trois versions (`fmt.hook`),
  montrer au propriétaire les posts qui ont le mieux marché.
- Vidéos : le 23/12/2026, deux jets refusés pour un à neuf caractères de trop (« 71 > 70 », « 249 > 240 »), sans doute
  allongés par le correcteur : lui donner la longueur maximale de chaque champ (`_relire_video`).
- Deux heures au moins entre deux posts (conseil de l'agent spécialiste) ; format vertical 9:16 pour les
  vidéos ; une vidéo courte pour les posts à chaud : à décider sur chiffres.
