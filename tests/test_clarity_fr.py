"""Clair avant malin (15/12/2026) : le propriétaire trouvait des posts « un peu mystiques ». Des lecteurs
ordinaires ont relu les 43 posts en français : 29 compris en partie ou pas du tout (contexte manquant,
phrase sans verbe, nom pas présenté, fin à décoder, « il » qui peut désigner deux personnes). Les règles
ajoutées aux consignes françaises sont verrouillées ici, avec les corrections de la revue indépendante :
elles ne contredisent ni « tout dans la ligne 1 », ni « jamais finir sur un prix ou une réserve », ni les
formes que les consignes demandent (réaction courte, liste « → », « 5 autres ci-dessous. »)."""
import re

import pytest

from bot import prompts_fr as FR
from bot import writer as W

WRITING = ["SYSTEM_PROMPT_FR", "THREAD_SYSTEM_PROMPT_FR", "EXPLAINER_PROMPT_FR"]


@pytest.mark.parametrize("name", WRITING)
def test_every_french_writing_prompt_gets_the_plain_words_rules(name):
    text = getattr(W, name)
    assert FR.PLAIN_WORDS in text
    for rule in ("whole sentences", "never two fragments in a row",
                 "« il », « elle », « ils » only when a single person or thing can be meant", "introduced the first time",
                 "Every detail says what it means for the reader"):
        assert rule in text, rule


def test_names_are_introduced_with_what_the_article_says_or_left_out():
    assert "in a few words that the stories give" in FR.PLAIN_WORDS
    assert "a name the stories never explain is better left out" in FR.PLAIN_WORDS


@pytest.mark.parametrize("name", ["SYSTEM_PROMPT_FR", "THREAD_SYSTEM_PROMPT_FR"])
def test_clear_before_clever_reaches_the_writer(name):
    assert "Clear before clever" in getattr(W, name)


def test_the_forms_the_prompts_ask_for_are_never_counted_as_fragments():
    # La revue : « jamais deux fragments de suite » contredisait la réaction du compte, la liste « → »
    # et la ligne « 5 autres ci-dessous. » qu'exigent les threads.
    for text in (FR.PLAIN_WORDS, FR.FACTCHECK_FRENCH):
        assert "« Pratique. Et un peu flippant. »" in text
        assert "« → » list" in text
        assert "« 5 autres ci-dessous. »" in text
        assert "« Pas de chauffeur à qui se plaindre. »" in text


def test_the_ending_never_keeps_the_best_fact_for_later():
    assert "kept for the end" not in FR.PLAYBOOK
    assert "while the main fact stays in line 1" in FR.PLAYBOOK
    assert "The whole story fits in line 1" in FR.INTRIGUE
    # L'exemple de fin n'est pas celui que la ligne 1 doit porter.
    assert "ouvrir une porte" in FR.INTRIGUE and "ouvrir une porte" not in FR.PLAYBOOK
    assert "The best fact is never held back for later" in FR.STRATEGY_RULES


def test_the_ending_is_literal_but_may_be_punchy():
    assert "On most posts: your own one-line take or a kicker" not in FR.PLAYBOOK
    assert "Never a closing line the reader has to decode" in FR.PLAYBOOK
    for riddle in ("« Patience, colosse. »", "« La poupée arrive tard. »"):
        assert riddle in FR.PLAYBOOK          # montrées comme ce qu'il ne faut pas faire
    assert "Punchy is welcome; cryptic is not." in FR.PLAYBOOK
    assert "replace it with one of the endings above" in FR.PLAYBOOK


def test_cutting_never_leaves_a_price_or_a_caveat_at_the_end():
    assert "Never end on a date, a price, a caveat or an explanation" in FR.PLAYBOOK
    assert "then shorten the last line" in FR.PLAYBOOK
    assert "then the last line —" not in FR.PLAYBOOK


def test_the_reviewer_flags_what_readers_could_not_follow():
    text = W.FACTCHECK_PROMPT_FR
    assert FR.FACTCHECK_FRENCH in text
    for case in ("« Il s'est excusé »", "« La poupée arrive tard. »", "a person or a product named without saying who",
                 "a rare word", "a price in yuans, yens or wons alone"):
        assert case in text, case


def test_the_reviewer_never_takes_the_honest_limit_for_the_problem():
    # Essai du 15/12 : le post sur l'eau de ChatGPT avait perdu « non vérifiés », l'exemple du relecteur
    # semblait reprocher la réserve elle-même.
    assert "the honest limit itself is never the problem" in FR.FACTCHECK_FRENCH
    assert "The honest limit stays, next to the figure it is about." in FR.PLAIN_WORDS


def test_a_test_or_a_demo_keeps_its_status_word_and_never_names_the_outlet():
    assert "The status word itself (a demo, early tests) always stays." in FR.PLAIN_WORDS
    assert "never its name" in FR.PLAIN_WORDS
    assert "say who tried it when the article says so" not in FR.PLAIN_WORDS


def test_the_version_judge_rewards_a_clear_last_line():
    text = W.POST_JUDGE_PROMPT_FR
    assert FR.JUDGE_LAST_LINE in text
    assert "The last line is something people can answer or argue with." not in text
    assert "Clear before clever" in text


def test_the_analyst_knows_the_new_ending():
    assert "The last line is understood literally at first read" in FR.STRATEGY_RULES
    assert "The last line is the writer's own short take, or" not in FR.STRATEGY_RULES
    assert FR.STRATEGY_RULES in W.STRATEGY_PROMPT_FR and FR.STRATEGY_RULES in W.STRATEGY_CHECK_PROMPT_FR


def test_helping_machines_keep_a_kicker_that_reads_literally():
    assert "a kicker that reads literally" in FR.OFF_LIMITS_OPEN


@pytest.mark.parametrize("name", ["SYSTEM_PROMPT", "THREAD_SYSTEM_PROMPT", "FACTCHECK_PROMPT", "POST_JUDGE_PROMPT",
                                  "STRATEGY_PROMPT"])
def test_the_english_account_is_untouched(name):
    text = getattr(W, name)
    for french_only in ("Clear before clever", "Punchy is welcome", "the honest limit itself is never the problem",
                        "« Patience, colosse. »"):
        assert french_only not in text


def test_no_rule_points_to_a_section_that_does_not_exist():
    # « (see NEWS VOICE) » renvoyait à un titre absent ; le bloc s'appelle « YOU GIVE THE NEWS ».
    text = W.SYSTEM_PROMPT_FR
    for ref in re.findall(r"\(see ([A-Z][A-Z ]+[A-Z])\)", text):
        assert ref in text.replace(f"(see {ref})", ""), ref
