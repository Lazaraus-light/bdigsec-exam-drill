"""History tab (logged answers per user + subject) and the repeat map."""
import pytest

from helpers import CARD, QUIZ_CARD, BANKS, bank, finish_round, open_quiz, round_size, rounds_logged, start_round

SLUGS = [s["slug"] for s in BANKS]


@pytest.mark.parametrize("slug", SLUGS)
def test_empty_history(user, base_url, slug):
    open_quiz(user, base_url, slug, "#history")
    user.wait_for_selector("#view-history:not([hidden])")
    assert "No answers yet" in user.locator("#htopics").inner_text()


@pytest.mark.parametrize("slug", SLUGS)
def test_round_is_logged_and_summarised(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    start_round(user, data["sets"][-1]["key"], "practice")
    n = finish_round(user)
    assert rounds_logged(user, slug) >= 1

    user.click("#tab-history")
    user.wait_for_selector("#htopics .trow")
    stats = user.locator("#hstats").inner_text()
    assert f"{n}\nanswers logged" in stats or f"{n} answers logged" in stats.replace("\n", " ")
    assert user.locator("#hrounds .trow").count() >= 1

    user.click("#copylog")
    dump = user.locator("#dump")
    assert dump.is_visible()
    assert dump.input_value().startswith(data["subject"]["name"])


@pytest.mark.parametrize("slug", SLUGS)
def test_unfinished_round_is_kept(user, base_url, slug):
    open_quiz(user, base_url, slug)
    start_round(user)                      # multiple choice only: "1" must answer the first card
    user.keyboard.press("1")
    user.reload()
    user.wait_for_selector(CARD)
    user.click("#tab-history")
    user.wait_for_selector("#hrounds .trow")
    assert "(unfinished)" in user.locator("#hrounds").inner_text()


@pytest.mark.parametrize("slug", SLUGS)
def test_clear_history_needs_confirmation(user, base_url, slug):
    open_quiz(user, base_url, slug)
    finish_round(user)
    user.click("#tab-history")
    user.click("#clearlog")
    assert rounds_logged(user, slug) >= 1, "first click must only ask for confirmation"
    user.click("#clearlog")
    assert rounds_logged(user, slug) == 0
    assert "No answers yet" in user.locator("#htopics").inner_text()


@pytest.mark.parametrize("slug", SLUGS)
def test_drill_weakest_topics(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    start_round(user, data["sets"][0]["key"], "practice")
    for _ in range(min(6, round_size(user))):
        user.keyboard.press("1")
        user.keyboard.press("ArrowRight")
    user.click("#tab-history")
    user.click("#drillweak")
    user.wait_for_selector(QUIZ_CARD)
    assert user.locator("#poolinfo").inner_text().startswith("Drilling your weakest topics")


@pytest.mark.parametrize("slug", SLUGS)
def test_repeat_map(user, base_url, slug):
    data = bank(slug)
    mapped = [t for t in data["topics"] if t.get("years")]
    if not data["subject"].get("years") or not mapped:
        open_quiz(user, base_url, slug)
        assert user.locator("#tab-repeats").is_hidden(), "the map tab must be hidden without exam years"
        return
    open_quiz(user, base_url, slug, "#repeats")
    user.wait_for_selector("#maptable tbody tr")
    assert user.locator("#maptable tbody tr").count() == len(mapped)
    heads = user.locator("#maptable thead th").all_inner_texts()
    assert [int(h) for h in heads if h.isdigit()] == data["subject"]["years"]

    bank_key = next((s for s in data["sets"] if s.get("filters")), data["sets"][0])["key"]
    t = next(t for t in mapped if any(q["topic"] == t["key"] and q["set"] == bank_key for q in data["questions"]))
    user.click(f'.drill[data-topic="{t["key"]}"]')
    user.wait_for_selector(QUIZ_CARD)
    expected = sum(1 for q in data["questions"] if q["set"] == bank_key and q["topic"] == t["key"])
    assert round_size(user) == expected
    assert user.locator("#card .topic").inner_text() == t["label"]
