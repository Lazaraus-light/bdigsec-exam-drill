"""Quiz engine: every question set of every subject, scoring against the answer key,
practice vs exam behaviour, filters, keyboard use and settings."""
import re

import pytest

from helpers import (CARD, QUIZ_CARD, fmt_of, graded, BANKS, PLACEHOLDERS, answer_current, bank, choose, correct_texts, current_question,
                     finish_round, matching_questions, open_quiz, round_size, rounds_logged, start_round)

SLUGS = [s["slug"] for s in BANKS]
SET_CASES = [(s["slug"], st["key"]) for s in BANKS for st in bank(s["slug"])["sets"]]


def main_set(data):
    return next((s for s in data["sets"] if s.get("filters")), data["sets"][0])


@pytest.mark.parametrize("slug", SLUGS)
def test_subject_page_shows_name_and_intro(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    assert user.locator("#title").inner_text() == data["subject"]["name"]
    assert user.locator("#intro").inner_text().strip() == data["subject"]["intro"].strip()
    assert data["subject"]["name"] in user.title()
    if data["subject"].get("code"):
        assert data["subject"]["code"] not in user.locator("#app header").inner_text()


def test_unknown_subject(user, base_url):
    user.goto(base_url + "quiz.html?s=no-such-subject")
    user.wait_for_function("document.getElementById('loading').textContent.includes('Unknown subject')")


@pytest.mark.skipif(not PLACEHOLDERS, reason="every subject has questions")
def test_subject_without_questions(user, base_url):
    s = PLACEHOLDERS[0]
    user.goto(f"{base_url}quiz.html?s={s['slug']}")
    user.wait_for_function("document.getElementById('loading').textContent.includes('has no questions yet')")
    assert user.locator("#app").is_hidden()


@pytest.mark.slow
@pytest.mark.parametrize("slug,set_key", SET_CASES)
def test_every_set_scores_100_percent_with_the_answer_key(user, base_url, slug, set_key):
    """Practice round over the whole set, answered from the key: proves every question renders,
    every answer index points at the intended option, and scoring agrees with the data."""
    data = bank(slug)
    open_quiz(user, base_url, slug)
    choose(user, set_key, "practice")
    if next(s for s in data["sets"] if s["key"] == set_key).get("filters"):
        if user.locator('[data-focus="all"]').is_visible():  # hidden when the subject has no topic tiers
            user.click('[data-focus="all"]')           # focus chips are disabled outside the main bank
    n = start_round(user, formats="all")
    expected = sum(1 for q in data["questions"] if q["set"] == set_key)
    assert n == expected, f"round has {n} questions, set {set_key!r} has {expected}"
    finish_round(user, data, correct=True)
    g = sum(1 for q in data["questions"] if q["set"] == set_key and graded(q))   # written tasks are not scored
    assert f"{g} of {g} correct (100%)" in user.locator("#results").inner_text()
    assert "No mistakes in this round" in user.locator("#results").inner_text()
    assert rounds_logged(user, slug) == 1


@pytest.mark.slow
@pytest.mark.parametrize("slug,set_key", SET_CASES)
def test_every_set_completes_in_exam_mode(user, base_url, slug, set_key):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    choose(user, set_key, "exam")
    if next(s for s in data["sets"] if s["key"] == set_key).get("filters"):
        if user.locator('[data-focus="all"]').is_visible():  # hidden when the subject has no topic tiers
            user.click('[data-focus="all"]')           # focus chips are disabled outside the main bank
    n = start_round(user, formats="all")
    size = sum(1 for q in data["questions"] if q["set"] == set_key)
    assert n == min(data["subject"].get("examSize", 25), size)
    written = user.locator("#nav .cell.wr").count()
    finish_round(user)
    assert re.search(rf"\d+ of {n - written} correct", user.locator("#results").inner_text())
    assert user.locator("#scorelabel").inner_text() == "Exam score"


@pytest.mark.parametrize("slug", SLUGS)
def test_practice_gives_instant_feedback(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    set_key = main_set(data)["key"]
    start_round(user, set_key, "practice")
    q = answer_current(user, data, correct=False)
    fb = user.locator("#card .fb")
    assert fb.is_visible()
    assert fb.inner_text().startswith("Wrong.") or len(correct_texts(q)) == len(q["options"])
    right = user.locator("#card .opt.right span:nth-child(2)").all_text_contents()
    assert set(right) == correct_texts(q)
    assert user.locator("#card .opt:not([disabled])").count() == 0, "options must lock after answering"
    # Twins in the round's set share text and answer but may cite different exams (or none), so the
    # source line shown must be one of theirs. Other sets (e.g. a predicted repeat) don't count.
    expected = {m.get("source") or None for m in matching_questions(user, data, set_key)}
    src = fb.locator(".src")
    shown = src.inner_text().removeprefix("Source: ") if src.count() else None
    assert shown in expected, f"source shown {shown!r}, expected one of {expected}"

    user.click("#next")
    answer_current(user, data, correct=True)
    assert user.locator("#card .fb").inner_text().startswith("Correct.")
    assert user.locator("#score").inner_text().replace("\n", "").replace(" ", "") == "1/2"


@pytest.mark.parametrize("slug", SLUGS)
def test_exam_mode_hides_answers_until_submitted(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    n = start_round(user, main_set(data)["key"], "exam")
    user.keyboard.press("1")
    assert user.locator("#card .fb").count() == 0
    assert user.locator("#card .opt.sel").count() == 1
    assert user.locator("#scorelabel").inner_text() == "Answered"
    user.keyboard.press("2")                       # changing your mind is allowed before submitting
    assert user.locator("#card .opt.sel").count() == 1

    user.click("#submit")                         # first click only asks for confirmation
    assert f"{n - 1} unanswered" in user.locator("#submit").inner_text()
    assert user.locator("#results.show").count() == 0
    user.click("#submit")
    user.wait_for_selector("#results.show")
    assert user.locator("#card .fb").is_visible(), "answers are revealed after submitting"


@pytest.mark.parametrize("slug", SLUGS)
def test_retry_missed_questions(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    set_key = min(data["sets"], key=lambda s: sum(q["set"] == s["key"] for q in data["questions"]))["key"]
    n = start_round(user, set_key, "practice")
    finish_round(user, data, correct=False)
    every_option_right = sum(1 for q in data["questions"] if q["set"] == set_key and fmt_of(q) == "choice" and len(correct_texts(q)) == len(q["options"]))
    missed = n - every_option_right
    assert user.locator("#retry").inner_text() == f"Retry the {missed} missed"
    user.click("#retry")
    assert round_size(user) == missed


@pytest.mark.parametrize("slug", SLUGS)
def test_keyboard_navigation(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    start_round(user, main_set(data)["key"], "practice")
    first = user.locator("#card .qtext").text_content()
    user.keyboard.press("A")
    assert user.locator("#card .fb").is_visible()
    user.keyboard.press("ArrowRight")
    assert user.locator("#card .qnum").inner_text().startswith("Question 2 of")
    user.keyboard.press("ArrowLeft")
    assert user.locator("#card .qtext").text_content() == first


@pytest.mark.parametrize("slug", SLUGS)
def test_year_chips_filter_the_main_bank(user, base_url, slug):
    data = bank(slug)
    st = main_set(data)
    groups = st.get("groups") or []
    if not st.get("filters") or len(groups) < 2:
        pytest.skip("subject has no exam-year chips")
    open_quiz(user, base_url, slug)
    choose(user, st["key"], "practice")
    if user.locator('[data-focus="all"]').is_visible():  # hidden when the subject has no topic tiers
        user.click('[data-focus="all"]')
    g = groups[0]["key"]
    for other in groups[1:]:
        user.click(f'[data-src="{other["key"]}"]')     # leave only the first year on
    expected = sum(1 for q in data["questions"] if q["set"] == st["key"] and q.get("group") == g)
    assert user.locator("#poolinfo").inner_text().startswith(f"{expected} question")
    user.click(f'[data-src="{g}"]')                    # nothing selected
    user.click("#start")
    assert "No questions match" in user.locator("#card").inner_text()


@pytest.mark.parametrize("slug", SLUGS)
def test_focus_filters_match_topic_tiers(user, base_url, slug):
    data = bank(slug)
    if not any(t.get("tier") for t in data["topics"]):
        pytest.skip("subject has no topic tiers")
    st = main_set(data)
    tier = {t["key"]: t.get("tier", "") for t in data["topics"]}
    pool = [q for q in data["questions"] if q["set"] == st["key"]]
    open_quiz(user, base_url, slug)
    choose(user, st["key"], "practice")
    for focus, keep in (("all", lambda q: True), ("hot", lambda q: tier[q["topic"]] == "hot"),
                        ("likely", lambda q: tier[q["topic"]] in ("hot", "likely"))):
        user.click(f'[data-focus="{focus}"]')
        n = sum(1 for q in pool if keep(q))
        assert user.locator("#poolinfo").inner_text().startswith(f"{n} question"), focus


@pytest.mark.parametrize("slug", SLUGS)
def test_settings_persist_per_subject(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    choose(user, data["sets"][-1]["key"], "exam")
    user.click("#shuf")
    user.reload()
    user.wait_for_selector(CARD)
    assert user.get_attribute(f'[data-set="{data["sets"][-1]["key"]}"]', "aria-pressed") == "true"
    assert user.get_attribute('[data-mode="exam"]', "aria-pressed") == "true"
    assert user.get_attribute("#shuf", "aria-pressed") == "false"


@pytest.mark.parametrize("slug", SLUGS)
def test_unshuffled_round_keeps_original_order(user, base_url, slug):
    data = bank(slug)
    st = data["sets"][-1]
    open_quiz(user, base_url, slug)
    choose(user, st["key"], "practice")
    user.click("#shuf")
    start_round(user)
    first = next(q for q in data["questions"] if q["set"] == st["key"] and fmt_of(q) == "choice")
    q = current_question(user, data)
    assert q["question"] == first["question"]
    assert user.locator("#card .opt span:nth-child(2)").all_text_contents() == first["options"]
