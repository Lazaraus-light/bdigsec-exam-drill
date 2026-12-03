"""Front page: subject selector grouped by semester."""
import pytest

from helpers import BANKS, PLACEHOLDERS, REGISTRY


def test_every_registry_subject_is_listed_by_semester(user):
    names = user.locator(".subj .nm").all_inner_texts()
    assert sorted(names) == sorted(s["name"] for s in REGISTRY["subjects"])
    used = [sem["label"] for sem in REGISTRY["semesters"] if any(s["semester"] == sem["n"] for s in REGISTRY["subjects"])]
    assert user.locator(".sem h2").all_text_contents() == used   # CSS upper-cases the headings
    for sem in REGISTRY["semesters"]:
        want = sorted(s["name"] for s in REGISTRY["subjects"] if s["semester"] == sem["n"])
        block = user.locator(".sem", has=user.locator("h2", has_text=sem["label"]))
        if want:
            assert sorted(block.locator(".nm").all_inner_texts()) == want


def test_no_course_code_is_shown(user):
    html, text = user.content(), user.locator("body").inner_text()
    leaked = [s["code"] for s in REGISTRY["subjects"] if s["code"] in html or s["code"] in text]
    assert not leaked, f"course codes visible on the front page: {leaked}"


def test_subjects_with_questions_link_to_the_quiz(user):
    for s in BANKS:
        card = user.locator(f'a.subj.ready[href="quiz.html?s={s["slug"]}"]')
        assert card.count() == 1
        assert f'{s["questions"]} questions' in card.inner_text()


def test_placeholders_are_coming_soon_and_not_links(user):
    soon = user.locator(".subj.soon")
    assert soon.count() == len(PLACEHOLDERS)
    assert user.locator("a.subj.soon").count() == 0
    assert all("Coming soon" in t for t in soon.all_inner_texts())


def test_with_questions_filter(user):
    user.click('[data-show="ready"]')
    assert sorted(user.locator(".subj .nm").all_inner_texts()) == sorted(s["name"] for s in BANKS)
    user.click('[data-show="all"]')
    assert user.locator(".subj").count() == len(REGISTRY["subjects"])


@pytest.mark.parametrize("by", ["name", "code"])
def test_search_by_name_or_hidden_code(user, by):
    s = REGISTRY["subjects"][0]
    term = s["name"][:6].lower() if by == "name" else s["code"].lower()
    user.fill("#q", term)
    names = user.locator(".subj .nm").all_inner_texts()
    assert s["name"] in names
    if by == "code":
        assert s["code"] not in user.locator("#sems").inner_text()


def test_search_without_matches(user):
    user.fill("#q", "zzzz-no-such-subject")
    user.wait_for_selector("#sems .empty2")
    assert "No subjects match" in user.locator("#sems").inner_text()
