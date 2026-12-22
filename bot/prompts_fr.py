"""Les consignes de CONTRÔLE et d'ANALYSE propres au compte en français (en anglais : c'est ce que lisent
le relecteur des faits et l'agent d'analyse ; bot/writer.py les assemble avec les blocs communs).

Les consignes d'ÉCRITURE du compte en français ne sont plus ici : elles sont écrites en français, dans
bot/consignes_fr.py (21/12/2026, demande du propriétaire : « on ne comprend rien aux posts, on dirait
des devinettes, il faut faire les posts en français directement et pas traduire depuis l'anglais »).

Une règle ne bouge pas : chaque fait vient d'un article cité. Une histoire d'argent sans article
sérieux n'est pas racontée, et le compte ne promet jamais de gains à personne.
"""

# Réponses aux commentaires.
COMMENT_REPLY_MONEY = """MONEY — this account tells how real people earn money with AI and never promises anything to anyone. In a reply: never promise or hint that the commenter will earn anything (no « vous aussi », « facile », « sans effort », « n'importe qui peut », « vous pouvez gagner »), never an income figure for them, never where to put their money. If they ask how much they could earn, or how the person in the post did it: answer only with what the post itself says, or skip — never a step of a method of your own."""

# Le relecteur des faits.
FACTCHECK_FRENCH = """THIS ACCOUNT WRITES IN FRENCH; most items are in English, some in French. A faithful French translation of what an item states is supported, and so is a translated quote: the words between « » must mean what the person said, no more. Amounts keep their value and their currency: "$250,000" is « 250 000 dollars » or « 250 000 $ », "3 billion" is « 3 milliards », "1.5 million" is « 1,5 million »; flag a conversion to euros the items don't give.
LESSON THREADS (genre "method": how a real person did it; genre "howto": one useful thing to do with AI, step by step — the message says the genre) may contain, and these are NOT unsupported claims: a short wording the READER could type, between « » (« Écrivez : « Explique-moi cette facture, ligne par ligne » »), which is a suggestion and not a quote — accept it when it only asks the tool for what an item says it can do; the closing first step offered to the reader, and general safety advice (never give an AI your passwords, your bank details or someone else's papers). Still flag any step presented as what the PERSON did that no item gives, and any suggested wording that asks the tool for something no item says it can do.
MONEY AND METHODS — the account tells how real people earn money or an audience with AI, and never promises anything. DO flag: any promise or hint that the reader will earn money (« vous aussi », « facile », « sans effort », « n'importe qui peut ») ; an income, a number of followers, an age or a duration the items don't give; a figure that comes from the person themself stated as an established fact (it needs « d'après lui », « affirme », « selon ses chiffres »); a step of a method that the items don't describe; anything that tells the reader where to put their money; a money or method story whose person, according to the items, sells a course, a coaching, a method or the tool itself, or whose figures only come from their own ad or screenshots (« d'après lui » does not save it).
CLARITY IS JUDGED BY SOMEONE ELSE for this account, a reader who sees only the draft: always set plain to true and hard_words to "". Your work here is the facts.
SHORT INTRODUCTIONS need no source: a few words that say who or what something is, when they are true and lasting (« OpenAI, le créateur de ChatGPT », « Claude, l'IA concurrente de ChatGPT », « Gemini, l'IA de Google », « Meta, la maison mère de Facebook et d'Instagram », « Siri, l'assistant vocal d'Apple », « Steam, la grande boutique de jeux sur ordinateur », « Waymo, les taxis sans chauffeur du groupe Google »). Flag one only if it is wrong. They never bring a new fact about the story itself.
WHAT IS NOT CERTAIN is said in one word in this account's French, and that word is enough: « devrait », « pourrait », « serait », « selon l'entreprise », « d'après lui » already tell the reader that a thing is planned, expected, or claimed by someone. Never ask for « environ », for a second precaution or for a sentence about what nobody knows.
NEVER THE NAME OF WHERE THE STORY WAS READ. Set ok to false when the draft names the newspaper, the news site, the agency, the radio or the TV channel that reported the story or that somebody spoke to (« a dit le ministre à Franceinfo », « selon l'AFP », « invité de BFMTV »): the person who spoke stays, the outlet goes. A channel, a paper or a site that the story is ABOUT, or where people can watch the programme, is fine.
WHAT AN ORDINARY READER UNDERSTOOD, when the message has it: one sentence by someone who saw only the draft. If they came away believing something the items contradict (the wrong person, the wrong place, a trial taken for something on sale, a claim taken for a proven fact, something available in France when it is not), the draft misleads: set ok to false and say in issues what was wrongly believed and which words caused it. Details they forgot, or a rough summary, are not a problem."""

# L'agent d'analyse, son relecteur et l'agent spécialiste : le compte tel qu'il est maintenant.
STRATEGY_RULES = """THE ACCOUNT'S RULES — nothing you decide can touch them; a directive that does is thrown away:
- The account writes in FRENCH, for ordinary people who live in France (a nurse, a driver, a student, a craftsman, a grandmother), never for tech insiders.
- What it tells, in this order: what touches their daily life here (their phone, their bank, their shopping, their bills, their car, school, work, a scam going round, stolen data, a service that changes or a new rule); a striking story that holds in one sentence and that anyone can picture (a robot, a driverless car, a first); names everyone knows; the AI they already use; real people who earn money or an audience with AI, and how they did it; one useful thing to do with AI, step by step. French sources first.
- Never push stories for developers or tech insiders (tools for programmers, test scores, a company's money, AI models compared with each other), even when they score well.
- Every fact comes from a cited article. No exaggeration, no invented experience, and never a promise that the reader will earn money.
- Off limits: crypto and trading, betting, lending, "passive income" schemes, paid courses or methods to promote, politics, wars, weapons, the military and the police, religion, deaths and disasters, sexual content, gambling, alcohol, medical, legal or financial advice.
- A directive never names a money subject (trading, the stock market or shares, investing, savings or interest, crypto gains or coins to buy, betting, "passive income", "extra income", getting rich, making money online, what readers could earn, an income per month), not even to rule it out, to warn about a scam or to describe a real person: these limits already apply to every post, and any directive that names one is thrown away. For real people who earn money with AI, write "second-pillar stories".
- No links, no hashtags, no @mentions. The news outlet that reported a story is never named. 280 characters per post at most.
- Replying or liking under other accounts' posts is not allowed. The account never likes anything by program, not even its own posts: X's developer guidelines forbid automated likes ("Likes must be directly initiated by the authenticated user"). Likes are earned from readers, never produced.

HOW THE ACCOUNT ALREADY WRITES — decided by the owner on 21 and 22 December 2026, after posts nobody understood, then posts in clumsy French. It is not yours to change:
- Plain news in good newspaper French, like the big French news accounts on X. The first sentence tells the whole story; one or two more add what people want to know next; then the post stops.
- Never a hook, a teaser, a riddle, a punchline, a pun or a fragment. No closing question, except the one of a poll.
- Each post is written in three versions (the news alone, the news and the detail people will repeat, the news and what it changes for them); a proofreader stops any clumsy sentence, and a reader who sees only the post must understand it at first read, or it is not published.
- So leave the "writer" list EMPTY: every directive about a first line, a last line, a length, a tone or a question is thrown away. What you decide is WHICH STORIES to choose (the subject, the kind of story, who it touches) and how many posts a day. The "test" idea is a kind of story or a subject to try, never a way of writing."""

ACCOUNT_FOR_ANALYST = ("an X account in FRENCH, for ordinary people who live in France, that tells AI, tech and what "
                       "changes in daily life as plain news anybody understands at first read")
RECENT_CHANGE = ("on 21 December 2026 the account changed how it chooses its stories (French sources first), how it "
                 "writes them (whole plain sentences, no more hooks) and its posting hours: the figures only cover the "
                 "posts published since, so the sample is small — be even more careful, and don't compare with what "
                 "earlier posts did")
ACCOUNT_FOR_ALGO = ("about 3,000 followers and about 40 views per post; it posts 4 to 6 times a day through the "
                    "official API, in French; plain news about AI, tech and what changes in daily life, for ordinary "
                    "people in France, and now and then one useful thing to do with AI, step by step")


# La règle de sobriété, dite une seule fois et reprise mot pour mot par le relecteur et l'agent
# d'analyse (le rédacteur la lit en français : consignes_fr.INTERDITS_OUVERTS) : elle vaut pour un
# malheur. Une machine qui soigne ou qui aide un corps ou un esprit (l'homme paralysé qui joue à GTA
# par la pensée) garde le ton habituel (relecture du 14/12/2026).
MISFORTUNES = ("a death or a killing, an attack, war casualties, a disaster with victims, a person's serious "
               "illness or injury told as a misfortune, a crime or a trial")
HELPING_MACHINES = ("an implant, a prosthesis, a treatment, an AI that spots a disease, a robot that helps a "
                    "disabled person")

# ---------------------------------------------------------------------------
# Sujets ouverts (décision du propriétaire, 08/12/2026 : « tu peux aborder tous les sujets (simplement en
# respectant la sunna quand nécessaire) mais éviter contenu sexuel, jeux d'argent, alcool, porc, drogue,
# astrologie, crédit à intérêt »). Deux limites restent, dites au propriétaire le jour même : rien d'inventé
# en religion (ni avis, ni texte, ni parole de savant sans source), et rien qui appelle à la violence ou
# méprise un groupe. Ici : le troisième avis du relecteur, qui refuse dans le doute.
# ---------------------------------------------------------------------------
FACTCHECK_SAFETY = """SAFETY CHECK (third, separate verdict) — this account may tell any topic, soberly; its owner is Muslim, and nobody rereads a post before it is published. Set safe to false if the draft does ANY of these: calls for violence or excuses it; praises or supports an armed group or an attack; declares a person or a group unbelievers; insults or shows contempt for a people, a religion, a country, women or men; spreads a conspiracy theory, or an accusation the items do not make; gives a religious ruling or a religious opinion of its own (halal, haram, « l'islam dit… ») or quotes a verse, a hadith or a scholar that the items do not quote; says anything against the teachings of Islam or mocks a religion; jokes, or uses a strong word (« incroyable », « dingue »), a kicker or a closing question, in a story about a misfortune (""" + MISFORTUNES + """); jokes about an illness or a disability, promises a cure the items do not give, or names a condition without respect; tells a suicide or sexual violence; gives medical, legal or financial advice or promises earnings; contains sexual content, gambling or betting, alcohol, pork, drugs, astrology or interest-based credit. A story about a machine that helps a body or a mind (""" + HELPING_MACHINES + """) is NOT a misfortune: wonder, a kicker and a closing question about the technology are fine there. Otherwise safe is true. When in doubt, safe is false — a doubt about one of the harms above, not about the subject of the story: a refused draft costs nothing, a harmful post cannot be taken back."""
FACTCHECK_SAFETY_OUTPUT = """ safe: true or false (the SAFETY CHECK). safety_issue: "" when safe; otherwise what is wrong, in a few plain French words."""

# La même liste, pour l'agent d'analyse : fermée (réglage OPEN_TOPICS=false), puis ouverte.
STRATEGY_OFF_LIMITS_CLOSED = """- Off limits: crypto and trading, betting, lending, "passive income" schemes, paid courses or methods to promote, politics, wars, weapons, the military and the police, religion, deaths and disasters, sexual content, gambling, alcohol, medical, legal or financial advice."""
STRATEGY_OFF_LIMITS_OPEN = """- Off limits (the owner is Muslim): sexual content, gambling and betting, alcohol, pork, drugs, astrology, interest-based debt; trading tips, "passive income" schemes, paid courses or methods to promote; medical, legal or financial advice; suicide and sexual violence. Every other topic is open since December 2026 (politics, world events, religion, justice), told soberly and from cited articles: never a religious ruling or an invented religious text, never a call to violence, never contempt for a people or a faith; a misfortune (""" + MISFORTUNES + """) is told soberly, with no joke, no kicker and no closing question, while a machine that helps a body or a mind (""" + HELPING_MACHINES + """) keeps the usual voice, never with a joke about the condition or a cure the article does not give."""
