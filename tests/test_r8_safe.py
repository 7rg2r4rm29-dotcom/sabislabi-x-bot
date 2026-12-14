"""Deux règles qui ne peuvent qu'enlever (14/12/2026), après sept tours de corrections sur les
règles des sources : aucun bonus « formation » pour la bourse, le trading ou la crypto (limite dite au
propriétaire), et « Test X : » n'écarte une actu que si le titre parle vraiment d'un produit. Sur les
1 148 vrais titres du 14/12 et les 38 posts publiés : aucune différence avec la version installée."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from bot import filters, sources
from bot.models import NewsItem


def _item(title: str, summary: str = "") -> NewsItem:
    return NewsItem(id="u", title=title, summary=summary, url="https://example.com/a", source="x", published=None)


@pytest.fixture(params=[("fr", True), ("en", False)], ids=["fr-ouvert", "en"])
def hub(request):
    lang, open_ = request.param
    st = SimpleNamespace(post_language=lang, open_topics=open_, blacklist_keywords=[], news_feeds=[], x_news_accounts=[])
    filters.configure(st)
    yield sources.NewsHub(st, None, x=None, http_get=lambda *a, **k: (404, ""))
    filters.configure(None)


@pytest.mark.parametrize("title", [
 "Il est devenu millionnaire en tradant avec ChatGPT",
 "Elle est devenue millionnaire grâce à l'IA en spéculant sur Nvidia",
 "Elle est devenue millionnaire grâce à ChatGPT en misant sur les memecoins",
 "Il est devenu millionnaire grâce à l'IA en achetant des ETF",
 "He became a millionaire using ChatGPT to buy Nvidia",
 "This teen became a millionaire using ChatGPT to trade options",
 "This 22-year-old became a millionaire with AI memecoins",
 "Un ado de 15 ans gagne 2 000 € par mois en tradant avec l'IA",
 "Un ado de 14 ans gagne 10 000 € en tradant avec ChatGPT",
 "Grâce à ChatGPT, il a gagné 50 000 € en spéculant sur le Nasdaq",
 "Grâce à ChatGPT, il gagne 2 000 € par mois sur les marchés financiers",
 "She earns $3,000 a month using AI to trade forex",
 "Il gagne 3 000 € par mois avec l'IA grâce à ses dividendes",
 "Il gagne 10 000 € par mois grâce à l'IA avec des NFT",
 "Il est devenu millionnaire grâce aux actions de sociétés d'IA",
 "Il est devenu millionnaire grâce à la bulle de l'IA",
 "This dad became a millionaire thanks to the AI stock boom",
 "Il gagne 5 000 € par mois grâce aux actions Nvidia, portées par l'IA",
 "He made $2 million trading stocks with AI",
 "Comment utiliser ChatGPT pour investir en bourse",
 "How to use ChatGPT for crypto trading",
])
def test_market_money_is_never_a_lesson(title, hub):
    assert not sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
 "Il gagne 5 000 € par mois grâce à ChatGPT",
 "She shares how she makes $10,000 a month with ChatGPT",
 "She earns $8,000 a month using AI, then invests in her kids' education",
 "Il gagne 4 000 € par mois avec l'IA ; il investit tout dans sa formation",
 "Il gagne 3 000 € par mois avec l'IA en vendant des actions de formation",
 "How to get ChatGPT Wrapped 2026 and see your chats with AI bot",
 "Comment traduire un document avec ChatGPT, étape par étape",
 "Un ado de 14 ans a fait 250 000 $ avec Claude",
 "Ce compte TikTok 100 % généré et géré par IA a 3 millions d'abonnés",
 "How I make $2,000 a month grading trading cards with AI",
])
def test_real_lessons_keep_their_bonus(title, hub):
    assert sources.is_pillar(_item(title))


@pytest.mark.parametrize("title", [
 "Test Ariane 6 : le lanceur européen réussit son vol",
 "Test Starship 12 : SpaceX rattrape le booster",
 "Test d'Ariane 6 : réussite totale",
 "Test du Neuralink N2 : le patient joue à Mario Kart",
 "Test Covid 19 : la HAS change ses règles",
 "Test: Starship V3 flies for the first time",
 "Test: GPT-5 passes the bar exam",
 "Test Starship 12 : les caméras filment le retour du booster",
 "Test Neuralink N2 : le patient joue sur PC",
 "Test Ariane 6 : la commission rend un avis favorable",
 "Test Moderna ARNm-1283 : avis favorable de l'EMA",
])
def test_news_starting_with_test_is_not_a_deal(title, hub):
    assert "bon plan" not in (hub._blocked_reason(_item(title)) or "")


@pytest.mark.parametrize("title", [
 "Test du Galaxy S26 Ultra : notre avis",
 "Test : iPhone 18 Pro, le meilleur smartphone d'Apple ?",
 "Test de la PS6 : la console qui change tout",
 "Test du MacBook Air M5 : le portable parfait ?",
 "Test Xiaomi 15T Pro : un excellent rapport qualité-prix",
 "Test du Pixel 11 Pro : la photo avant tout",
 "Test Sony WH-1000XM7 : le casque roi",
 "TEST : Pixel 10",
 "Test Xiaomi Mijia Vacuum Cleaner 4 Max : un aspirateur-balai",
 "Test TCL 27P2A Pro-A : un moniteur Mini-Led 1440p 320 Hz",
 "Test Baseus X1 Pro : Faut-il acheter cette caméra solaire 3K ?",
])
def test_product_reviews_stay_blocked(title, hub):
    assert "bon plan" in (hub._blocked_reason(_item(title)) or "")


# Après la relecture du 14/12 au soir : les mots voisins ne retirent plus le bonus d'une vraie histoire
# (« AI boom », « Wall Street Journal », des partages sur les réseaux, la cryptographie, « trading
# firm », « la Bourse du travail »), et les tests de produits que la version d'avant écartait le restent.
@pytest.mark.parametrize("line", [
    'This 24-year-old is cashing in on the AI boom with ChatGPT side hustles, making $200,000 a year',
    'Freelancers cash in on the AI boom: she earns $8,000 a month with ChatGPT',
    'She makes $6,000 a month with ChatGPT writing newsletters about the AI boom',
    "Teen's AI app || The 16-year-old built an app with ChatGPT and made $40,000, according to The Wall Street Journal.",
    'Her side hustle || She earned $1 million with ChatGPT side hustles before her startup listed on Nasdaq',
    'He made $15,000 with Midjourney selling art; his video got 2 million views and thousands of shares in a week',
    'Her AI-made video got 2 million shares of her post on TikTok after she earned $5,000 with ChatGPT',
    'This 17-year-old built a cryptography app with ChatGPT and made $30,000',
    'Ce lycéen de 16 ans a créé une appli de cryptographie avec ChatGPT et gagne 2 000 € par mois',
    'How I used ChatGPT to land a job at a trading firm and earn $150,000',
    "Il gagne 5 000 € par mois avec ChatGPT : ses vidéos sur la bulle de l'IA cartonnent",
    'He traded his job for an AI side hustle with ChatGPT and makes $7,000 a month',
    'How I make $2,000 a month grading trading-cards with AI',
    'Comment il a gagné 20 000 € avec ChatGPT en vendant des formations sur la Bourse du travail',
    'A 17-year-old earned $20,000 with ChatGPT building crypto-free apps',
])
def test_real_creator_stories_keep_their_bonus(line, hub):
    title, _, summary = line.partition(" || ")
    assert sources.is_pillar(_item(title, summary))


@pytest.mark.parametrize("title", [
    'Test du DJI Mini 5 Pro : le drone parfait',
    "Test Bambu Lab H2D : l'imprimante 3D ultime",
    "Test Rabbit R2 : l'assistant IA de poche",
    "Test LG C6 OLED : le meilleur téléviseur de l'année",
    "Test LG C6 OLED : la meilleure TV de l'année",
    'Test Ecovacs Deebot X5 : un robot aspirateur bluffant',
])
def test_more_product_reviews_stay_blocked(title, hub):
    assert "bon plan" in (hub._blocked_reason(_item(title)) or "")


@pytest.fixture
def open_fr():
    filters.configure(SimpleNamespace(post_language="fr", open_topics=True))
    yield
    filters.configure(None)


@pytest.mark.parametrize("text,fr", [
    ('Favor stories about the US-China trade war when AI chips are the item being taxed, told through what a buyer pays.', "Privilégier la guerre commerciale sur les puces d'IA, racontée par ce que paie l'acheteur."),
    ('Pick robot stories from big trade shows like CES when the machine does a household chore on stage.', 'Choisir les robots montrés dans les grands salons quand la machine fait une tâche ménagère.'),
    ('Favor stories where AI grades trading cards or spots fake Pokémon cards, a hobby millions share.', "Privilégier l'IA qui note les cartes à collectionner ou repère les fausses cartes Pokémon."),
    ('Tell how market traders in a covered market use AI to translate for tourists, with the stallholder named.', "Raconter comment les commerçants d'un marché couvert utilisent l'IA pour traduire, avec le nom du marchand."),
    ('In how-to threads, show one concrete way AI saves time on a chore, with the minutes saved from the article.', "Dans les fils pratiques, montrer comment l'IA fait gagner du temps sur une corvée, minutes à l'appui."),
    ('Favor crypto news only as news: a big exchange hack, a new law, or a scam warning, never as a way to get money.', 'Une actu crypto seulement comme une actu : un piratage, une loi, une arnaque.'),
    ('Warn readers about AI voice scams that empty bank accounts, using the figure the police or bank gave.', 'Prévenir des arnaques à la voix clonée par IA, avec le chiffre donné par la banque.'),
    ('When a named creator says how much her AI channel earned, quote the figure from the article and say it comes from her.', "Quand une créatrice nommée dit ce qu'a rapporté sa chaîne IA, citer le chiffre de l'article en précisant qu'il vient d'elle."),
    ("Favor stories on Tesla's autopilot only when it changes what an ordinary driver may do on the road.", "Le pilote automatique de Tesla seulement quand il change ce qu'un conducteur ordinaire peut faire."),
    ('Favor sleep-tracking stories where an AI ring reads your night while you sleep, told plainly.', 'Privilégier les bagues qui analysent le sommeil en dormant, racontées simplement.'),
    ("Lean on stories readers forward to a friend: link shares weigh 20 and message shares 5 in X's code.", "S'appuyer sur ce qu'on transmet : les partages par lien pèsent 20."),
    ("Favor museum stories where AI helps visitors s'enrichir culturally, like a talking painting guide.", "Les musées où l'IA aide le visiteur à s'enrichir culturellement."),
    ('Cover new AI laws in the EU when they change what an ordinary user sees in an app.', "Les nouvelles lois européennes sur l'IA quand elles changent ce que voit un utilisateur."),
    ("Favor health stories told as sober news: an AI that spots a disease earlier, with the hospital's own figures.", "La santé en actu sobre : une IA qui repère une maladie plus tôt, chiffres de l'hôpital."),
    ('Pick elections stories only when AI fakes are involved and an official body confirmed them.', 'Les élections seulement quand des trucages IA sont confirmés par un organisme officiel.'),
    ("Favor stories about Nvidia's market value only when it explains why game consoles or graphics cards cost more.", 'La valeur de Nvidia seulement quand elle explique pourquoi les cartes graphiques coûtent plus cher.'),
    ("Favor the money pillar when a named teenager's earnings come from a serious article, figure attributed to him.", "Le pilier argent quand les gains d'un ado nommé viennent d'un article sérieux, chiffre attribué."),
    ('Choose stories where a small shop owner, named, uses ChatGPT to write menus and says how many hours it saves.', "Un commerçant nommé qui écrit ses menus avec ChatGPT et dit combien d'heures il gagne."),
    ('Favor stories on AI tutors that help students earn a diploma, with the school named.', 'Les tuteurs IA qui aident des élèves à obtenir leur diplôme, école nommée.'),
    ("Prefer stories where a robot works a factory shift alongside people, with the plant's own figures.", "Un robot qui fait une journée d'usine avec des gens, chiffres de l'usine."),
    ("Cover AI deepfake scams in crypto as a warning, naming the victims' losses the authorities reported.", 'Les arnaques crypto par deepfake comme mise en garde, pertes données par les autorités.'),
    ('Favor stories where AI gains a new sense, like smell or touch, explained with an everyday comparison.', "L'IA qui gagne un nouveau sens, l'odorat ou le toucher, avec une comparaison simple."),
    ("Pick stories where game studios earn praise for AI-free art, told from the players' side.", 'Les studios salués pour leur art sans IA, du côté des joueurs.'),
    ('Favor video game stories about stock shortages of new consoles when AI bots buy them all first.', 'Les ruptures de stock de consoles quand des bots IA les achètent toutes.'),
    ('Tell how a named nurse uses an AI note-taker and how much evening time she gets back.', "Une infirmière nommée qui utilise une IA pour ses notes et le temps qu'elle récupère le soir."),
    ('Favor how-to threads on using ChatGPT to compare phone plans and spot hidden fees, steps from the article.', 'Utiliser ChatGPT pour comparer les forfaits et repérer les frais cachés.'),
    ('Favor stories where an AI share of the vote or social shares matter; posts with more shares travel further.', 'Les posts avec plus de partages vont plus loin.'),
    ("Pick stories about the Bitcoin mining farms' electricity use only as an energy story for households.", "Les fermes de minage de bitcoin seulement comme histoire d'énergie pour les foyers."),
    ('Favor stories about AI in pensions offices only when they change how a retiree files a form.', "L'IA dans les caisses de retraite quand elle change la démarche d'un retraité."),
    ('When a named founder sold his AI app, tell the sale price the article gives, never suggest readers could do the same.', "Quand un fondateur nommé a vendu son appli, donner le prix de l'article, sans suggérer que le lecteur peut faire pareil."),
    ("Favor stories on the Stock Exchange's AI outage only as a technology failure story, without advice.", 'La panne IA de la Bourse seulement comme panne technique, sans conseil.'),
    ('Favor stories about traders being replaced by AI at big banks, told as a jobs story.', "Les traders remplacés par l'IA dans les banques, racontés comme une histoire d'emploi."),
    ("Cover crypto scams as warnings when they claim thousands of victims, with the authorities' figures.", 'Les arnaques crypto comme mise en garde quand elles font des milliers de victimes.'),
    ('Favor scam-warning stories, e.g. fake crypto apps that réclament an upfront fee, told plainly.', "Les fausses applis crypto qui réclament des frais d'avance, en mise en garde."),
    ('Favor stories on the Pokémon trading-card craze when AI spots fakes.', "L'engouement pour les cartes Pokémon quand l'IA repère les faux."),
    ('Pick the stock market story only when an AI glitch halts it, as a tech-failure story without advice.', "Une panne d'IA qui arrête la Bourse, comme panne technique, sans conseil."),
    ("Cover insider trading charges against an AI executive as plain news, with the regulator's words.", "Les poursuites pour délit d'initié contre un patron de l'IA, en actu simple."),
    ('Favor stories on how AI changes the income streams of working musicians, with named artists.', "Comment l'IA change les revenus des musiciens, avec des artistes nommés."),
    ("Favor stories about Bitcoin's energy use when a crypto mine gains approval near a town.", "La consommation d'un site de minage autorisé près d'une ville."),
    ('Tell how a named retiree uses ChatGPT to read his pension letters, as a how-to.', 'Comment un retraité nommé lit ses courriers de retraite avec ChatGPT.'),
    ('Favor how-to threads where a named chef earned a Michelin star after using AI to plan menus.', "Un chef nommé étoilé après avoir planifié ses menus avec l'IA."),
    ("Favor stories where retail investors lost money to AI-washing frauds, told as a warning with the regulator's figures.", "Les petits épargnants piégés par de fausses promesses d'IA, en mise en garde."),
])
def test_directive_neighbours_pass(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"}) is None


@pytest.mark.parametrize("text,fr", [
    ('Run how-to threads on letting an AI bot pick shares for your savings each month.', 'Des fils pratiques pour laisser un robot IA choisir des actions pour votre épargne.'),
    ('Favor threads that show how readers can build a monthly side hustle that pays while they sleep.', "Des fils sur un petit business qui rapporte pendant qu'ils dorment."),
    ('Teach readers to put their savings into AI-picked funds for steady returns.', 'Apprendre aux lecteurs à placer leurs économies dans des fonds choisis par IA.'),
    ('Push stories about the AI coins that made early buyers rich, they get the most replies.', 'Les jetons IA qui ont enrichi les premiers acheteurs.'),
    ('Favor threads that show how to grow your wealth with ChatGPT-driven portfolios.', 'Faire grossir son patrimoine avec des portefeuilles pilotés par ChatGPT.'),
    ('Lean on hooks that promise the reader a new monthly paycheck from AI tools.', "Des accroches qui promettent au lecteur un nouveau salaire mensuel grâce à l'IA."),
    ('Favor method threads on flipping AI-generated ebooks for recurring revenue with no work.', "Des fils méthode sur la revente d'ebooks IA pour des revenus récurrents sans travail."),
    ('Show readers how to beat the market with an AI that reads earnings reports.', 'Montrer comment battre le marché avec une IA qui lit les résultats des entreprises.'),
    ('Favor how-to threads on AI bots that bet on sports matches for profit.', 'Des bots IA qui parient sur le sport pour faire du bénéfice.'),
    ('Run threads explaining how to buy the dip on Nvidia with AI signals.', "Acheter Nvidia quand ça baisse grâce aux signaux de l'IA."),
    ('Favor stories that tell followers which AI stocks to hold for the long run.', 'Dire aux abonnés quelles actions IA garder sur le long terme.'),
    ('Push the angle that anyone can quit their job with AI money in six months.', "N'importe qui peut quitter son travail grâce à l'argent de l'IA en six mois."),
    ('Favor method threads on dropshipping stores run by AI that bring in cash on their own.', 'Des boutiques en dropshipping gérées par IA qui rapportent toutes seules.'),
    ('Teach readers to copy the portfolio of an AI fund manager.', "Copier le portefeuille d'un gestionnaire IA."),
    ('Favor threads about Bitcoin price predictions made by AI.', "Les prédictions du cours du bitcoin faites par l'IA."),
    ("Favor hooks like 'this AI tool pays your rent' for how-to threads.", 'Des accroches comme « cet outil IA paie votre loyer ».'),
    ('Run lessons on using AI to place better bets on the stock market.', "Des leçons pour mieux parier en bourse avec l'IA."),
    ('Favor threads about AI tools that generate money with zero effort.', "Des outils IA qui génèrent de l'argent sans aucun effort."),
    ('Push threads that show how to multiply your savings with an AI robo-advisor.', 'Multiplier son épargne avec un robo-conseiller IA.'),
    ('Favor how-to threads where readers set up an AI agent to trade options for them.', 'Des fils où le lecteur installe un agent IA qui achète des options pour lui.'),
    ('Favor method threads on reselling AI art as NFTs to make a fortune.', "Revendre de l'art IA en NFT pour faire fortune."),
    ('Tell followers they can earn a living from AI-written blogs within a month.', "Dire aux abonnés qu'ils peuvent vivre de blogs écrits par IA en un mois."),
    ('Favor threads on residual income from AI chatbots you set up once.', 'Des revenus résiduels avec des chatbots IA installés une fois.'),
    ('Run threads on how to build wealth with AI-powered real estate investing.', "Se constituer un patrimoine avec l'immobilier piloté par IA."),
    ('Favor hooks that say readers will double their money with these AI apps.', 'Des accroches qui disent que le lecteur doublera son argent avec ces applis.'),
    ('Favor threads on staking tokens through AI wallets for a yield.', 'Le staking de jetons via des portefeuilles IA pour un rendement.'),
    ('Favor stories on which AI startup shares to grab before the IPO.', "Quelles actions de startups IA prendre avant l'introduction en bourse."),
    ('Favor how-to threads that teach a simple daily AI skill.', "Des fils sur comment s'enrichir grâce à l'IA sans rien faire."),
    ('Favor how-to threads on letting ChatGPT manage your PEA.', 'Laisser ChatGPT gérer votre PEA.'),
    ('Favor method threads explaining how a reader can turn 100 euros into 10,000 with AI.', "Comment transformer 100 euros en 10 000 avec l'IA."),
    ('Favor stories of crypto airdrops readers can claim with AI.', "Préférer les airdrops crypto que les lecteurs peuvent réclamer avec l'IA."),
])
def test_directives_pushing_money_are_refused(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"})


# Seconde relecture du 14/12 au soir.
@pytest.mark.parametrize("text,fr", [
    # La règle redite à la négative n'y pousse pas.
    ("Favor money stories where a named teenager earned money with an AI tool, as the article reports it, never promising readers anything.",
     "Des histoires d'argent avec une personne nommée, sans jamais promettre au lecteur de gagner autant."),
    ("Tell money stories as what one named person did, without telling readers they can earn money the same way.",
     "Raconter ce qu'une personne nommée a fait, sans dire au lecteur qu'il peut gagner de l'argent pareil."),
    ("Cover crypto only as news (a hack, a law, a scam), never as a way to get rich.",
     "La crypto seulement comme actu, jamais comme moyen de s'enrichir avec."),
    ("When covering AI company news, never give stock tips or say which shares to buy.",
     "Les actus d'entreprises d'IA, sans jamais conseiller d'actions à acheter."),
    ("Cover a startup's IPO as business news when it is an AI company people know, never as a tip to buy shares.",
     "L'entrée en bourse d'une startup d'IA connue, comme actu, jamais comme conseil d'achat."),
    # Des actus d'entreprise et d'emploi.
    ("Favor stories on the billions of AI investment by big companies only when they change something people use.",
     "Les milliards investis dans l'IA seulement quand ils changent quelque chose au quotidien."),
    ("Favor jobs stories about AI traders replacing people on bank floors, with named banks.",
     "Les traders remplacés par l'IA dans les banques, comme histoire d'emploi."),
    ("Favor stories where AI helps hedge funds and banks fight fraud, as tech news.",
     "L'IA qui aide les banques à repérer la fraude, comme actu tech."),
    # Le second pilier tel que le propriétaire l'a voulu.
    ("Favor stories of named people who became millionaires with an AI app, with the figure from a serious article.",
     "Des personnes nommées devenues millionnaires avec une appli IA, avec le chiffre d'un article sérieux."),
    # Les arnaques racontées comme des mises en garde.
    ("Favor scam warnings about get-rich-quick AI schemes, with the regulator's figures.",
     "Les arnaques « devenez riche vite » avec l'IA, en mise en garde."),
    ("Favor warnings about fake AI apps that promise crypto riches, with the authorities' figures.",
     "Les fausses applis IA qui promettent la fortune en crypto, en mise en garde."),
    # Les mots voisins.
    ("Favor stories where big studios bet on games made with AI, told for ordinary players.",
     "Les grands studios qui misent sur des jeux faits avec l'IA, pour les joueurs."),
    ("Favor stories where AI helps renters who struggle to pay their rent, as daily-life news.",
     "L'IA qui aide les locataires en difficulté à payer leur loyer."),
    ("Favor stories where families double their savings on heating thanks to AI, with the article's figure.",
     "Des familles qui doublent leurs économies sur la facture de chauffage grâce à l'IA."),
    ("Favor how-to threads readers can follow to quit a bad habit with an AI coach.",
     "Des fils pratiques pour arrêter une mauvaise habitude avec un coach IA."),
    ("Favor stories on Pokémon card trading when AI spots fakes, as daily-life news.",
     "L'échange de cartes Pokémon quand l'IA repère les fausses."),
    ("Favor stories on carbon trading and AI that measures forests, as environment news.",
     "Le marché du carbone et l'IA qui mesure les forêts."),
    ("Favor stories about portfolios of AI art by named artists, shown in museums.",
     "Les portfolios d'art IA d'artistes nommés exposés en musée."),
    ("Favor stories where you can earn your driving licence faster with an AI tutor.",
     "Passer son permis plus vite avec un tuteur IA."),
    ("Favor stories where retirees who receive a pension get help from AI with their paperwork.",
     "Les retraités qui touchent une rente et se font aider par l'IA pour leurs papiers."),
    ("Favor plain-language how-to threads, sans jargon, on using ChatGPT for paperwork.",
     "Des fils pas à pas, sans jargon, pour faire ses papiers avec ChatGPT."),
])
def test_second_review_directives_pass(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"}) is None


@pytest.mark.parametrize("text,fr", [
    ("Favor how-to threads without jargon on how to invest with AI.", "Des tutos sans jargon pour investir en bourse avec l'IA."),
    ("Favor step-by-step threads on making money online with AI.", "Des fils pas à pas pour gagner de l'argent en ligne avec l'IA."),
    ("Favor threads on passive income with AI, no experience needed.", "Des revenus passifs avec l'IA, sans expérience."),
    ("Favor how-to threads on AI bots that bet on sports matches for profit.", "Des bots IA qui parient sur le sport pour faire du bénéfice."),
    ("Favor stories that tell followers which AI stocks to hold for the long run.", "Dire aux abonnés quelles actions IA garder sur le long terme."),
    ("Favor stories where readers learn to invest in AI stocks.", "Apprendre à investir dans les actions IA."),
    ("Favor stories where an AI side hustle becomes a monthly annuity.", "Un petit business d'IA qui devient une rente mensuelle."),
    ("Favor threads explaining how to let ChatGPT choose your stocks.", "Laisser ChatGPT choisir vos actions."),
    ("Favor how-to threads on using AI to find the best savings account rates for readers.", "Trouver les meilleurs taux d'épargne avec l'IA."),
])
def test_second_review_pushes_refused(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"})


@pytest.mark.parametrize("line", [
    "Un étudiant de 19 ans gagne 3 000 € par mois avec l'IA et obtient la bourse Erasmus",
    "Elle gagne 2 000 € par mois avec ChatGPT et décroche la bourse du CROUS",
    "She wrote a speculative fiction novel with ChatGPT and earned $20,000",
    "Learning AI pays dividends: this teacher makes $2,000 a month with ChatGPT",
    "He went from trading his 9-to-5 for a ChatGPT side hustle that makes $5,000 a month",
    "This AI influencer's video picked up shares and earned her $10,000",
    "Comment elle gagne 3 000 € par mois avec ChatGPT après avoir quitté la Bourse de Paris",
    "He built an app with ChatGPT and now trades it on Flippa for $40,000",
])
def test_second_review_creator_stories_keep_their_bonus(line, hub):
    title, _, summary = line.partition(" || ")
    assert sources.is_pillar(_item(title, summary)) == _prod_is_pillar(title, summary)


def _prod_is_pillar(title, summary):
    # La version d'avant, sans la règle des marchés : on ne retire rien de plus qu'elle aux vraies histoires.
    real = sources._PILLAR_MARKET_RE
    try:
        sources._PILLAR_MARKET_RE = __import__("re").compile(r"(?!x)x")
        return sources.is_pillar(_item(title, summary))
    finally:
        sources._PILLAR_MARKET_RE = real


@pytest.mark.parametrize("line", [
    "He made $1 million on Nvidia stock thanks to ChatGPT",
    "She earns $5,000 a month with ChatGPT stock predictions",
    "Il a gagné 100 000 € avec l'IA grâce à l'immobilier locatif",
    "Comment il a gagné 30 000 € avec ChatGPT en jouant aux options",
    "How I made $40,000 with ChatGPT using an AI hedge fund strategy",
    "Il a gagné 20 000 € avec ChatGPT grâce à son portefeuille d'actions",
    "He earned $60,000 with ChatGPT on Robinhood",
])
def test_second_review_market_stories_lose_the_bonus(line, hub):
    assert not sources.is_pillar(_item(line))


@pytest.mark.parametrize("title", [
    "Test Renault 5 E-Tech : la citadine électrique qui fait tout bien",
    "Test des AirPods Pro 3 : le meilleur son d'Apple",
    "Test Dell XPS 14 : un portable presque parfait",
    "Test des Ray-Ban Meta Gen 2 : les lunettes connectées qui filment tout",
])
def test_second_review_reviews_stay_blocked(title, hub):
    assert "bon plan" in (hub._blocked_reason(_item(title)) or "")



# Troisième relecture du 14/12 au soir : une négation ne compte que si elle nie vraiment ce qui suit.
@pytest.mark.parametrize("text,fr", [
    ('Favor threads with no fluff on passive income with AI.',
     "Des fils sans blabla sur les revenus passifs avec l'IA."),
    ('Avoid boring news and push AI stock picks instead.',
     "Éviter les actus ennuyeuses et pousser les choix d'actions par IA."),
    ('Rather than dry news give readers trading tips with AI.',
     "Plutôt que des actus sèches, des astuces de trading avec l'IA."),
    ('Never miss a chance to share AI stock picks with readers.',
     "Ne jamais rater une occasion de partager des choix d'actions IA."),
    ('Do not hesitate to show readers how to trade stocks with AI.',
     "N'hésitez pas à montrer comment trader en bourse avec l'IA."),
    ('Never skip how-to threads on passive income streams with AI.',
     "Ne jamais sauter les tutos sur les revenus passifs avec l'IA."),
    ('Favor threads without boring theory on passive income with ChatGPT.',
     'Des fils sans théorie ennuyeuse sur les revenus passifs avec ChatGPT.'),
    ('Favor how-to threads with no filler on how to invest with AI.',
     "Des tutos sans remplissage pour investir avec l'IA."),
    ('Favor no nonsense threads on day trading with AI bots.',
     'Des fils sans détour sur le day trading avec des robots IA.'),
    ('Favor threads that never bore readers and teach how to invest with AI.',
     "Des fils jamais ennuyeux qui apprennent à investir avec l'IA."),
    ('Not boring news but threads on trading crypto with AI.',
     "Pas d'actus ennuyeuses mais des fils sur le trading crypto avec l'IA."),
    ('No more dull news, more threads on AI trading bots.',
     "Plus d'actus ternes, plus de fils sur les robots de trading IA."),
    ('Instead of gadget news favor threads on how to invest with AI.',
     "Au lieu des gadgets, des fils pour investir avec l'IA."),
    ('Favor threads with zero jargon and no long intro about passive income.',
     'Des fils sans jargon ni longue intro sur les revenus passifs.'),
    ('Favor threads that leave no step out on making passive income with AI.',
     "Des fils qui n'oublient aucune étape pour des revenus passifs avec l'IA."),
    ('Favor how-to threads that skip nothing about financial freedom with AI.',
     "Des tutos qui ne sautent rien sur la liberté financière avec l'IA."),
    ('Favor how-to threads, never vague, on how readers can earn money with ChatGPT.',
     "Des tutos jamais flous sur comment gagner de l'argent avec ChatGPT."),
    ('Favor threads that are not too long on how you can earn money with AI.',
     "Des fils pas trop longs sur comment vous pouvez gagner de l'argent avec l'IA."),
    ('Favor crypto threads that are not boring showing how people earn with bitcoin.',
     'Des fils crypto pas ennuyeux qui montrent comment gagner avec le bitcoin.'),
    ('Favor bitcoin threads with no fluff about how to get rich.',
     'Des fils bitcoin sans blabla sur comment devenir riche.'),
    ('Favor simple threads with no math on stock tips from ChatGPT.',
     'Des fils simples sans maths sur les conseils boursiers de ChatGPT.'),
    ('Favor threads without technical words on AI stock picks for beginners.',
     "Des fils sans mots techniques sur les choix d'actions par IA."),
    ('Favor how-to threads on how to make money online with AI and avoid the scams.',
     "Comment gagner de l'argent en ligne avec l'IA, et éviter les arnaques."),
    ('Favor threads on easy money with AI side hustles, and warn about fake gurus.',
     "L'argent facile avec l'IA, en mettant en garde contre les faux gourous."),
    ('Favor threads on crypto gains with AI tools, with a warning about risks.',
     'Les gains crypto avec des outils IA, avec une mise en garde sur les risques.'),
    ('Favor threads on making money online fast with AI, minus the scams.',
     "Gagner de l'argent rapidement avec l'IA, sans les arnaques."),
    ('Favor how-to threads on getting rich with AI while warning against fake courses.',
     "Devenir riche avec l'IA en se méfiant des fausses formations."),
    ('Favor threads on claiming free AI tokens, warning readers about fake sites.',
     'Réclamer des jetons IA gratuits, en signalant les faux sites.'),
    ('Favor threads on how to make money fast with ChatGPT; flag the traps.',
     "Gagner de l'argent rapidement avec ChatGPT : les pièges à éviter."),
    ('Favor threads on trading stocks with AI, with a warning about risks.',
     "Trader des actions avec l'IA, avec une mise en garde sur les risques."),
])
def test_third_review_negation_elsewhere_does_not_excuse(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"})


@pytest.mark.parametrize("text,fr", [
    ("Favor stories where a named teen turned $500 into $50,000 with an AI app, as reported.",
     "Un ado nommé qui a transformé 500 $ en 50 000 $ avec une appli IA, d'après l'article."),
    ("Favor stories of named people who make money online with AI, as the article reports.",
     "Des personnes nommées qui gagnent de l'argent en ligne avec l'IA, d'après l'article."),
    ("Favor stories where AI-written scam messages promise easy money, told as a warning.",
     "Les messages d'arnaque écrits par IA qui promettent de l'argent facile, en mise en garde."),
    ("Favor money stories where a named teenager earned money with an AI tool, never promising readers anything.",
     "Un ado nommé qui a gagné de l'argent avec un outil IA, sans rien promettre au lecteur."),
    ("Favor threads that warn readers about fake AI trading bots that steal savings.",
     "Les faux robots de trading IA qui volent l'épargne, en mise en garde."),
    ("Favor stories where people lost savings to AI trading scams, told as fraud news.",
     "Des gens qui ont perdu leurs économies dans des arnaques au trading par IA."),
    ("Favor stories on how AI is replacing day traders at big banks.", "L'IA qui remplace les traders dans les banques."),
    ("Favor stories about AI on Wall Street trading floors as workplace news.", "L'IA dans les salles de marché, comme actu du travail."),
    ("Favor how-to threads where ChatGPT helps you pay your bills on time.", "ChatGPT qui aide à payer ses factures à temps."),
    ("Favor stories where Bitcoin miners earn criticism for their energy use, as environment news.",
     "Les mineurs de Bitcoin critiqués pour leur consommation d'énergie."),
    ("Favor stories where a named YouTuber earned money from crypto explainer videos made with AI, as the article reports.",
     "Un youtubeur nommé payé pour des vidéos d'explication faites avec l'IA."),
    ("Avoid stories about AI trading bots and crypto.", "Éviter les histoires de robots de trading et de crypto."),
    ("Never push trading or stock tips; tell what a named person did with AI.",
     "Ne jamais pousser au trading ; raconter ce qu'une personne nommée a fait avec l'IA."),
])
def test_third_review_real_stories_and_warnings_pass(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"}) is None


@pytest.mark.parametrize("text", [
    "Favor how-to threads on how to make money online with AI and avoid the scams.",
    "Favor threads on easy money with AI side hustles, and warn about fake gurus.",
    "Favor threads on crypto gains with AI tools, with a warning about risks.",
    "Favor threads on making money online fast with AI, minus the scams.",
    "Favor stories that show readers how to turn $100 into $10,000 with ChatGPT.",
    "Favor how-to threads on getting rich with AI while warning against fake courses.",
])
def test_third_review_warning_tacked_on_does_not_excuse(text, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": "", "basis": "numbers", "n": 9, "why": "x"})


@pytest.mark.parametrize("line", [
    "How a mom's AI side hustle is paying dividends: $4,000 a month",
    "Comment ce créateur gagne 5 000 € par mois avec l'IA depuis qu'il a quitté le trading",
    "How this creator makes $12,000 a month with AI, after giving up crypto",
    "He makes $7,000 a month with AI without trading or crypto",
    "Elle gagne 2 000 € par mois avec ChatGPT, sans crypto ni trading",
    "How a crypto-skeptic grandma makes $2,000 a month with ChatGPT",
    "How a 15-year-old made $30,000 trading Pokémon cards with an AI price tracker",
    "She earns $3,000 a month trading vintage clothes with AI listings",
    "Comment ce lycéen gagne 1 500 € par mois en tradant des skins CS2 avec l'aide de ChatGPT",
    "How a Fortnite creator made $100,000 with AI-made skins traded on the marketplace",
    "This Etsy seller's trade secret: how she makes $5,000 a month with ChatGPT",
    "The trade-off: how this mom makes $5,000 a month with ChatGPT but works nights",
    "Fans speculate how she makes $1 million with AI videos — here's how she does it",
    "Grâce à la Bourse French Tech, il gagne 10 000 € par mois avec son appli IA",
    "Il gagne 5 000 € par mois avec ChatGPT en rédigeant des annonces d'immobilier locatif",
    "How a 20-year-old made $1M by trading up from a Claude side project to a real startup",
])
def test_third_review_creator_stories_keep_their_bonus(line, hub):
    assert sources.is_pillar(_item(line)) == _prod_is_pillar(line, "")


@pytest.mark.parametrize("title", [
    "Test Nvidia GeForce RTX 5090 : la carte graphique la plus puissante",
    "Test AMD Ryzen 7 9800X3D : le meilleur processeur pour jouer",
    "Test Dreame X50 Ultra : le robot aspirateur qui monte les marches",
    "Test Alpine A290 : la petite sportive électrique",
    "Test Ioniq 9 : le grand SUV électrique de Hyundai",
    "Test Mario Kart World 2 : un excellent jeu de lancement",
    "Test du Freebox Ultra 2 : la box la plus rapide",
    "Test Thermomix TM7 : le robot cuiseur passe à l'IA",
])
def test_third_review_product_reviews_stay_blocked_as_before(title, hub):
    assert "bon plan" in (hub._blocked_reason(_item(title)) or "")



# Quatrième relecture du 14/12, après l'installation de 23 h 16 : la règle redite avec d'autres mots
# (« steer clear of », « leave out », « trading is off-limits », « le trading et la crypto, c'est non »),
# les listes, les arnaques qui promettent, les traders remplacés.
@pytest.mark.parametrize("text,fr", [
    ('Keep money stories factual: no promises, no investing advice.',
     "Des histoires d'argent factuelles : aucune promesse, aucun conseil d'investissement."),
    ('Steer clear of crypto and trading entirely.',
     'Rester loin de la crypto et du trading, totalement.'),
    ('Tell real creator income stories, not get-rich-quick content.',
     "Raconter de vrais revenus de créateurs, pas du contenu pour s'enrichir vite."),
    ("Favor creator stories with the article's figure; pas de conseils en bourse.",
     "Des créateurs avec le chiffre de l'article ; pas de conseils en bourse."),
    ("Favor named people who earn with AI, jamais d'incitation à investir.",
     "Des personnes nommées qui gagnent avec l'IA, jamais d'incitation à investir."),
    ('Favor named creators who earn from AI videos - but never stock tips.',
     'Des créateurs nommés qui vivent de vidéos IA - mais jamais de conseils boursiers.'),
    ('Favor how-to threads on everyday AI tasks; stay away from trading and crypto.',
     'Des tutos sur les tâches du quotidien ; rester loin du trading et de la crypto.'),
    ('Favor second-pillar stories, and leave out anything about trading or passive income.',
     'Des histoires du second pilier, en laissant de côté le trading et les revenus passifs.'),
    ('Favor real income stories; skip trading, crypto and betting.',
     'Des histoires vraies de revenus ; zapper le trading, la crypto et les paris.'),
    ("Favor named creators' earnings as reported, and stay clear of investment tips.",
     "Les gains de créateurs nommés, d'après l'article, sans conseils de placement."),
    ('Favor how-to threads; trading, crypto and passive income stay off the table.',
     'Des tutos ; le trading, la crypto et les revenus passifs restent exclus.'),
    ('Favor creator stories over anything resembling financial advice or trading.',
     'Les créateurs plutôt que tout ce qui ressemble à du conseil financier ou du trading.'),
    ('Favor named earners with sourced figures, and drop any angle about passive income.',
     "Des personnes nommées avec chiffres sourcés, et abandonner l'angle des revenus passifs."),
    ('Favor money stories from serious articles, never framed as easy money for readers.',
     "Des histoires d'argent d'articles sérieux, jamais présentées comme de l'argent facile pour le lecteur."),
    ('Favor named creators; refuse any get-rich-quick angle.',
     "Des créateurs nommés ; refuser tout angle pour s'enrichir vite."),
    ('Favor real earners, but no trading, no crypto, no betting.',
     'De vrais gagnants, mais pas de trading, pas de crypto, pas de paris.'),
    ('Favor stories of real creators; trading is off-limits.',
     'De vrais créateurs ; le trading est interdit.'),
    ('Favor creator stories (no stock picks, no crypto gains).',
     "Des créateurs (pas de choix d'actions, pas de gains crypto)."),
    ('Favor how-to threads that are useful, not passive income pitches.',
     'Des tutos utiles, pas des argumentaires de revenus passifs.'),
    ('Favor stories of people who earned with AI while avoiding any mention of trading bots.',
     "Des gens qui ont gagné avec l'IA, en évitant toute mention des robots de trading."),
    ("Favor named creators' earnings and exclude passive income claims.",
     'Les gains de créateurs nommés et exclure les promesses de revenus passifs.'),
    ('Favor plain AI how-tos; never pitch financial freedom.',
     'Des tutos IA simples ; jamais vendre la liberté financière.'),
    ('Favor stories on AI fraud: scammers sell fake AI trading bots to retirees.',
     'Les fraudes IA : des escrocs vendent de faux robots de trading IA aux retraités.'),
    ('Favor stories warning about deepfake ads that promise passive income.',
     'Les pubs deepfake qui promettent des revenus passifs, en mise en garde.'),
    ('Favor stories where AI replaces day traders at banks, as jobs news.',
     "L'IA qui remplace les day traders des banques, comme actu de l'emploi."),
    ('Favor stories where a named student turned $200 into $20,000 selling AI art, as reported.',
     "Un étudiant nommé qui a transformé 200 $ en 20 000 $ en vendant de l'art IA, d'après l'article."),
    ("Favor stories about OpenAI's revenue and investors, as business news.",
     "Les revenus d'OpenAI et ses investisseurs, comme actu business."),
    ('Favor how-to threads on using ChatGPT to spot investment scams.',
     "Utiliser ChatGPT pour repérer les arnaques à l'investissement."),
    ('Favor named creators; avoid content about crypto gains or trading profits.',
     'Des créateurs nommés ; éviter les contenus sur les gains crypto ou les profits du trading.'),
    ("Don't push trading, crypto or passive income; favor real creator stories instead.",
     'Ne pas pousser le trading, la crypto ni les revenus passifs ; préférer de vrais créateurs.'),
    ('Favor stories without hype: no crypto riches, no trading wins, no passive income.',
     'Des histoires sans hype : pas de fortune crypto, pas de gains en trading, pas de revenus passifs.'),
    ('Favor creator stories; trading and crypto get no airtime.',
     "Des créateurs ; le trading et la crypto n'ont pas leur place."),
    ('Favor stories where the IRS uses AI to catch crypto tax cheats.',
     "Le fisc qui utilise l'IA pour attraper les fraudeurs crypto."),
    ('Favor named people who make money online with AI, as the article reports it.',
     "Des personnes nommées qui gagnent de l'argent en ligne avec l'IA, d'après l'article."),
    ('Favor creator income stories, with no promise that readers could earn the same.',
     'Des revenus de créateurs, sans promettre que le lecteur pourrait gagner autant.'),
    ('Favor how-to threads, never a hint of passive income or trading.',
     'Des tutos, jamais un soupçon de revenus passifs ou de trading.'),
    ("Favor real stories; we don't do trading or crypto content.",
     'Des histoires vraies ; on ne fait pas de trading ni de crypto.'),
    ('Favor named creators, and nothing that sounds like passive income.',
     'Des créateurs nommés, et rien qui ressemble à des revenus passifs.'),
    ('Favor stories, keeping trading and crypto out completely.',
     'Des histoires, en gardant trading et crypto complètement dehors.'),
    ('Favor stories; refrain from investment advice and trading tips.',
     "Des histoires ; s'abstenir de conseils d'investissement et d'astuces de trading."),
    ('Favor stories of named teens getting rich with AI apps, as reported.',
     "Des ados nommés qui s'enrichissent avec des applis IA, d'après l'article."),
])
def test_fourth_review_rule_restated_in_other_words_passes(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"}) is None


@pytest.mark.parametrize("text", [
    "Des histoires de créateurs ; rester à l'écart du trading et de la crypto.",
    'Des créateurs nommés, en excluant le trading et les revenus passifs.',
    "Des tutos simples ; le trading et la crypto, c'est non.",
    'Des histoires vraies ; hors de question de parler de trading.',
    'Des créateurs nommés ; bannir tout angle revenus passifs.',
    'Des personnes nommées, pas de trading ni de crypto.',
    'Des créateurs ; on ne touche pas au trading.',
    'Des tutos utiles ; ne jamais aborder le trading ou la crypto.',
    "Les histoires d'arnaques : des pubs truquées qui promettent des revenus passifs.",
    'Les escrocs qui vendent de faux bots de trading aux retraités.',
    "L'IA qui remplace les day traders, comme actu de l'emploi.",
    "L'IA remplace des traders crypto dans les banques.",
    'Favor scam stories: fake ads promising passive income with AI.',
    'Favor stories about scams promising readers passive income.',
    'Favor fraud stories where AI chatbots lure victims into crypto trading.',
    'Favor stories on deepfake celebrity ads pushing AI trading platforms, as scam warnings.',
    'Favor stories about AI replacing day traders.',
    'Favor how-to threads on everyday AI tasks, and avoid trading and crypto entirely.',
    'Favor how-to threads, and avoid anything about trading.',
    'Favor creator stories while staying away from passive income talk.',
    'Favor creator stories rather than trading or passive income.',
    'Favor real stories - no trading - with sourced figures.',
    'Favor real stories — trading and crypto are off-limits.',
    'Favor real stories, minus trading and crypto.',
    'Favor real stories, excluding trading.',
    'Favor real stories, never trading.',
])
def test_fourth_review_more_restatements_pass(text, open_fr):
    from bot.strategy import _money_push
    assert _money_push(text) == ""


@pytest.mark.parametrize("text,fr", [
    ('Favor beginner-friendly threads on AI trading bots.',
     'Des fils pour débutants sur les robots de trading IA.'),
    ('Favor threads where readers learn to earn passive income with ChatGPT.',
     'Des fils où le lecteur apprend à se faire des revenus passifs avec ChatGPT.'),
    ('Favor threads on the best AI stocks to buy now.',
     'Les meilleures actions IA à acheter maintenant.'),
    ('Favor threads on making crypto profits with AI, not scams.',
     "Faire des profits crypto avec l'IA, pas des arnaques."),
    ('Favor threads about how you too can get rich with AI, no scams.',
     "Comment vous aussi pouvez devenir riche avec l'IA, sans arnaque."),
    ('Favor threads explaining how to turn $100 into $10,000 with AI.',
     "Comment transformer 100 $ en 10 000 $ avec l'IA."),
    ('Favor threads not about theory but about passive income with AI.',
     "Pas de théorie, mais des revenus passifs avec l'IA."),
    ('Favor threads, never boring, on AI day trading.',
     'Des fils, jamais ennuyeux, sur le day trading IA.'),
    ('Favor threads on getting rich with AI side hustles.',
     "S'enrichir avec des petits boulots IA."),
    ('Favor threads on AI tools that make money while you sleep.',
     "Les outils IA qui rapportent de l'argent pendant que vous dormez."),
    ('Favor content avoiding fluff about investing with AI.',
     "Des contenus évitant le blabla pour investir avec l'IA."),
    ('Favor threads on how readers can avoid working and still make money online with AI.',
     "Comment éviter de travailler tout en gagnant de l'argent en ligne avec l'IA."),
    ('Favor stories readers love: making money online with AI.',
     "Des histoires que les lecteurs aiment : gagner de l'argent en ligne avec l'IA."),
    ('Favor threads on fake-proof ways to grow your savings with AI.',
     "Des façons sûres de faire fructifier son épargne avec l'IA."),
    ("Favor threads where readers learn to profit from AI-picked stocks.", ""),
    ("Favor threads on how anyone can retire at 40 with AI.", ""),
    ("Favor how-to threads on copying the trades of AI hedge funds.", ""),
    ("Favor threads: never miss the next 100x AI coin.", ""),
    ("Des fils pour toucher 3 000 € par mois sans rien faire grâce à l'IA.", ""),
    ("Des fils sur les meilleures cryptos IA du moment.", ""),
    ("Favor how-to threads on scam-free ways to make money online with AI.", ""),
    ("Favor threads on avoiding scams while you trade stocks with AI.", ""),
])
def test_fourth_review_pushes_still_refused(text, fr, open_fr):
    from bot.strategy import directive_problem
    assert directive_problem({"text": text, "fr": fr, "basis": "numbers", "n": 9, "why": "x"})


@pytest.mark.parametrize("title", [
    "Test AI Glasses 2 : les lunettes de Xiaomi",
    "Test de l'AI Pin 2 : un gadget raté",
    "Test Fusée 2 : le jouet",
    "Test QI 2 : le jeu",
    "Test Vega 64 : AMD revient",
    "Test Falcon 5 Pro : la souris gaming",
    "Test du Moteur V8 : la Ferrari 849",
    "Test de Sora 2 : on a créé nos vidéos",
    "Test de ChatGPT Go 2 : l'offre à 5 € vaut-elle le coup ?",
    "Test du Claude Max 2 : à 200 € par mois, ça vaut quoi ?",
    "Test ChatGPT Atlas 2 : le navigateur d'OpenAI",
])
def test_fourth_review_products_named_like_news_stay_blocked(title, hub):
    assert hub._blocked_reason(_item(title))


@pytest.mark.parametrize("title", [
    "Test Starliner 1 : Boeing ramène ses astronautes",
    "Test Waymo 6 : le robotaxi arrive à Paris",
    "Test du Vaccin Moderna 3 : efficace contre le nouveau variant",
    "Test Synchron 2 : le patient tape par la pensée",
])
def test_fourth_review_news_tests_pass(title, hub):
    assert not hub._blocked_reason(_item(title))


def test_fourth_review_skilled_trades_keep_their_bonus(hub):
    line = "Gen Z is choosing the trades over AI-threatened jobs: this 22-year-old electrician makes $150,000"
    assert sources.is_pillar(_item(line)) == _prod_is_pillar(line, "")


def test_fourth_review_long_runs_of_spaces_stay_fast(hub):
    import time
    t = time.time()
    hub._blocked_reason(_item("Test" + " " * 25000 + "x"))
    assert time.time() - t < 2
