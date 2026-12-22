# sabislabi-x-bot : historique (jusqu'au 21/12/2026)

Les installations, essais réels, bilans et incidents passés, du plus récent au plus ancien, tels qu'ils étaient
dans `CLAUDE.md` jusqu'au 22/12/2026. Rien ici n'est une règle en vigueur par soi-même : les règles, les décisions
du propriétaire et l'état actuel sont dans `CLAUDE.md`. À ouvrir seulement pour retrouver un détail ancien.

- **Écrit directement en français — installé le 21/12/2026 à 23 h 41** (`3c63858`) :
  - **La demande** (21/12/2026) : « on ne comprend rien aux posts, c mystique, on dirait des devinettes, il faut
    faire les posts en français directement et pas traduire depuis l'anglais, aucun post n'apporte de vues, 0
    engouement, 0 engagement ».
  - **D'où ça venait** : (1) 28 000 caractères de consignes en anglais qui demandaient d'abord d'intriguer (cinq
    accroches avant d'écrire, des versions poussées à s'écarter, un juge qui notait la surprise) ; (2) des
    histoires prises dans les titres américains, aucun titre français dans les vingt premiers ; (3) la clarté
    jugée par quelqu'un qui avait lu l'article ; (4) nos anciens posts et les conseils de l'agent d'analyse
    donnés comme modèles ; (5) des heures de publication américaines.
  - **Ce qui a changé** : tout ce que décrivent « Compris du premier coup » (section 3), « l'écriture »,
    « sources », « veille du marché » et « rythme du serveur » (section 4). Statistiques remises à zéro.
  - **Nos chiffres au 21/12** (posts de plus de 20 h) : anglais, 122 posts, 41 vues en médiane, 31 « j'aime » ;
    français du 08 au 15/12, 44 posts, 34 vues, 2 « j'aime » ; français depuis le 16/12, 29 posts, 34 vues,
    1 « j'aime ». Les histoires du quotidien : 58 vues (3 posts seulement). Aucun sondage sur les 200 derniers posts.
  - **Ce qui marche en France, lu par l'API** (8 comptes, 5 posts chacun, 0,28 $) : AlertesInfos 957 à 14 226
    « j'aime » par post, Mediavenir 3 379 à 5 473, CerfiaFR 297 à 3 604, HugoDecrypte 308 à 5 900 ; Numerama,
    Frandroid, Phonandroid et TF1 Info presque tous entre 0 et 5. Une phrase, comprise tout de suite, sur la vie
    des Français : c'est ça qui fait réagir, pas la tech.
  - **Essais réels** (rien de publié) : huit posts illisibles refaits à partir des mêmes articles (sept écrits,
    clarté 9 ou 10 ; un refusé à raison), puis onze contenus sur les actus du 21/12 au soir (posts, à chaud,
    vidéos, fils, semaine en revue), tous écrits, tous compris du lecteur test ; et trois posts de plus après les
    corrections de la revue (le lecteur test les note 9, 9 et 10 ; aucun refus à tort) et deux sondages (« Vous
    allez cocher l'option ? » : Oui, Non, Peut-être). Essais du 21/12 : 7,08 $ de Claude (crédits gratuits, comptés
    dans le plafond ; 102,40 $ pour décembre au soir du 21) et 0,28 $ de lectures X. Le même soir, l'ancienne version
    avait perdu son créneau de 23 h : huit versions écrites, toutes refusées, 1,17 $ dépensés, sur « Claude refuse certaines
    recherches pour rendre les IA plus puissantes ».
  - **Coût attendu** : un post 0,20 à 0,26 $, une vidéo ou un fil 0,35 $, la semaine en revue
    0,80 $, la veille de l'actu chaude 0,06 $ par
    vérification : 3 à 3,5 $ par jour, sous le plafond.
  - **Tests** : 209 pour la nouvelle écriture (`tests/test_redaction_fr.py`, `tests/test_quotidien_fr.py`) ; toute la
    suite au vert sur le Mac et sur le serveur (11 min 24 s), `--check` au vert, aucun avertissement au redémarrage.
  - **Pas encore vu en vrai** : un premier post publié par cette version (rien ne part la nuit), et un sondage accepté
    par X (s'il le refusait, le post partirait sans lui : `publisher`).
  - **Revue indépendante** (un agent, tout le code de la nouvelle écriture) : aucun plantage, aucune boucle sans fin,
    compte anglais inchangé. Deux défauts graves, corrigés avant d'installer et revérifiés avec les essais de la
    revue elle-même : personne ne relisait les réponses d'un sondage (« C'est haram » ou un nom de candidat pouvait
    partir) ; quand le lecteur test se trompait de numéro, sa bonne note allait à la version obscure, qui partait.
    Corrigés aussi : un créneau perdu après une seule réponse illisible ; une histoire refusée rachetée au créneau
    suivant, ou à chaque vérification de l'actu chaude (17 appels à chaque fois) ; le même article raconté deux
    fois dans la semaine ; les annonces étrangères jamais montrées pour l'actu chaude ; un « oui » du relecteur
    suivi d'un reproche accepté ; des médias nommés (« a dit le ministre à Franceinfo ») ; les débuts et fins déjà
    pris inconnus du rédacteur ; GTA ou YouTube connus du rédacteur mais pas du lecteur test ; un post renvoyé une
    deuxième fois quand X répond « oui » sans donner de numéro.
  - **À surveiller** : son avis à lui, d'abord ; les créneaux sautés (« rien d'assez clair », « n'intéresse
    personne » dans le journal : s'il y en a beaucoup, chercher de meilleures histoires, jamais baisser les
    seuils) ; laquelle des trois façons de raconter plaît (`fmt.hook`) ; l'effet des sondages ; la première
    lecture des comptes français (« Veille : 4 compte(s) lu(s) ») ; le coût Claude et X.
  - **Ce que le bot ne peut pas régler seul, dit au propriétaire** : les 2 875 abonnés viennent de la période
    anglaise et NFT ; X ne montre nos posts presque qu'à eux, et ils ne lisent pas le français. Personne ne peut
    promettre des vues. Ce qui dépend de lui : payer pour booster un bon post, liker ou répondre à la main,
    épingler un post en français, ou repartir d'un compte neuf.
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
