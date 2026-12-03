"""Progress analytics: Progress tab (suggestions, chart, right/wrong per topic), the My progress
page, and the JSON download / upload round trip."""
import json
import re

import pytest

from helpers import (BANKS, NAME, PIN, answer_current, bank, correct_texts, finish_round, login, open_quiz,
                     round_size, rounds_logged, start_round, wait_home)

SLUG = BANKS[0]["slug"]
DATA = bank(SLUG)
MAIN = next((s for s in DATA["sets"] if s.get("filters")), DATA["sets"][0])
FMT = "bdigsec-exam-drill/analytics"
# The "Loading…" placeholder is also .empty2; wait for the rendered "No answers yet" instead.
LOADED_EMPTY = "#psubjects .empty2:not([data-loading])"


def go_progress(page):
    page.click("#tab-history")
    page.wait_for_selector("#view-history:not([hidden]) #hsugg .sg, #view-history:not([hidden]) #hsugg .empty2")


def smallest_set():
    return min(DATA["sets"], key=lambda s: sum(q["set"] == s["key"] for q in DATA["questions"]))


def first_normal_set():
    """A set whose first question has a wrong option (not every option counts as correct)."""
    for st in sorted(DATA["sets"], key=lambda s: sum(q["set"] == s["key"] for q in DATA["questions"])):
        q = next(q for q in DATA["questions"] if q["set"] == st["key"])
        if len(correct_texts(q)) < len(q["options"]):
            return st
    pytest.skip("no suitable set")


def download(page, selector, tmp_path):
    with page.expect_download() as d:
        page.click(selector)
    path = tmp_path / d.value.suggested_filename
    d.value.save_as(path)
    return path, json.loads(path.read_text(encoding="utf-8"))


# ---------- Progress tab ----------

def test_fresh_subject_suggests_where_to_start(user, base_url):
    open_quiz(user, base_url, SLUG, "#history")
    user.wait_for_selector("#hsugg .sg")
    cards = user.locator("#hsugg .sg")
    assert cards.count() == 1 and cards.get_attribute("data-type") == "start"
    cards.locator("button").click()
    user.wait_for_selector("#view-quiz:not([hidden]) #card .opt")
    assert user.get_attribute(f'[data-set="{MAIN["key"]}"]', "aria-pressed") == "true"
    if any(t.get("tier") for t in DATA["topics"]):
        assert user.get_attribute('[data-focus="hot"]', "aria-pressed") == "true"


def test_right_and_wrong_per_topic_match_the_answers(user, base_url):
    open_quiz(user, base_url, SLUG)
    start_round(user, MAIN["key"], "practice")
    expected = {}
    for i in range(8):
        q = answer_current(user, DATA, correct=i % 3 == 0)
        ok = user.locator("#card .fb").inner_text().startswith("Correct.")
        r = expected.setdefault(q["topic"], [0, 0])
        r[0 if ok else 1] += 1
        user.click("#next")
    go_progress(user)
    for topic, (right, wrong) in expected.items():
        row = user.locator(f'[data-topic-row="{topic}"]')
        assert row.count() == 1, topic
        assert re.search(rf"{right} right\s+{wrong} wrong", row.locator(".num").inner_text()), topic
    stats = user.locator("#hstats").inner_text().replace("\n", " ")
    assert "8 answers logged" in stats
    seen = len({t for t in expected})
    assert seen >= 1


def test_repeated_misses_become_a_suggestion(user, base_url):
    st = first_normal_set()
    open_quiz(user, base_url, SLUG)
    user.click(f'[data-set="{st["key"]}"]')
    user.click('[data-mode="practice"]')
    if user.get_attribute("#shuf", "aria-pressed") == "true":
        user.click("#shuf")                      # original order: the same question comes first each round
    for _ in range(2):
        user.click("#start")
        user.wait_for_selector("#card .opt")
        answer_current(user, DATA, correct=False)
    go_progress(user)
    card = user.locator('#hsugg .sg[data-type="missed"]')
    assert card.count() == 1
    assert "Retry the 1 question you keep missing" in card.inner_text()
    assert user.locator("#hsugg .sg").first.get_attribute("data-type") == "missed", "repeated misses come first"
    card.locator("button").click()
    user.wait_for_selector("#view-quiz:not([hidden]) #card .opt")
    assert round_size(user) == 1
    assert "keep missing" in user.locator("#poolinfo").inner_text()


def test_weak_topic_suggestion_drills_that_topic(user, base_url):
    bank_qs = [q for q in DATA["questions"] if q["set"] == MAIN["key"]]
    topic = next(t for t in DATA["topics"] if sum(q["topic"] == t["key"] for q in bank_qs) >= 3)
    if not DATA["subject"].get("years"):
        pytest.skip("no repeat map to start a topic drill from")
    open_quiz(user, base_url, SLUG, "#repeats")
    user.click(f'.drill[data-topic="{topic["key"]}"]')
    user.wait_for_selector("#view-quiz:not([hidden]) #card .opt")
    for _ in range(3):
        answer_current(user, DATA, correct=False)
        user.click("#next")
    go_progress(user)
    card = user.locator(f'#hsugg .sg[data-type="weak"]', has_text=topic["label"])
    assert card.count() == 1
    assert "0 of 3 right" in card.inner_text()
    assert "Read:" in card.inner_text()
    card.locator("button").click()
    user.wait_for_selector("#view-quiz:not([hidden]) #card .opt")
    assert user.locator("#poolinfo").inner_text().startswith(f"Topic: {topic['label']}")


def test_chart_has_one_bar_per_round_with_tooltip(user, base_url):
    st = smallest_set()
    open_quiz(user, base_url, SLUG)
    for _ in range(2):
        start_round(user, st["key"], "practice")
        finish_round(user)
    go_progress(user)
    bars = user.locator("#hchart .rcol")
    assert bars.count() == 2
    bars.nth(1).hover()
    tip = user.locator("#hchart .rtip")
    assert tip.is_visible()
    assert re.search(r"\d+/\d+ right \(\d+%\)", tip.inner_text())


def test_copy_summary_includes_suggestions(user, base_url):
    open_quiz(user, base_url, SLUG)
    finish_round(user)
    go_progress(user)
    user.click("#copylog")
    text = user.locator("#dump").input_value()
    assert text.startswith(DATA["subject"]["name"])
    assert "Suggested next:" in text and "By topic, weakest first" in text


def test_download_subject_json(user, base_url, tmp_path):
    open_quiz(user, base_url, SLUG)
    n = finish_round(user)
    go_progress(user)
    path, doc = download(user, "#dljson", tmp_path)
    assert path.name.startswith("bdigsec-progress-") and path.suffix == ".json"
    assert doc["format"] == FMT and doc["version"] == 1
    assert doc["user"] == {"name": NAME}
    assert "AI assistant" in doc["howToUse"]
    raw = json.dumps(doc).lower()
    assert '"pin"' not in raw and '"salt"' not in raw, "the export must not contain login secrets"
    (s,) = doc["subjects"]
    assert s["slug"] == SLUG and s["name"] == DATA["subject"]["name"]
    assert len(s["rounds"]) == rounds_logged(user, SLUG) == 1
    assert s["summary"]["answers"] == n
    assert s["summary"]["correct"] + s["summary"]["wrong"] == n
    assert sum(t["answers"] for t in s["topics"]) == n
    for w in s["wrongAnswers"]:
        assert w["question"] and w["correct"] and w["picked"]
    assert all({"title", "detail", "action", "read"} <= set(sg) for sg in s["suggestions"])


# ---------- My progress page ----------

def test_progress_page_requires_login(page, base_url):
    page.goto(base_url + "progress.html")
    page.wait_for_url("**/index.html?next=progress.html")
    page.fill("#name", NAME)
    page.fill("#pin", PIN)
    page.click("#loginbtn")
    page.wait_for_url("**/progress.html")
    page.wait_for_selector(LOADED_EMPTY)


def test_topbar_links_to_progress(user):
    user.click("#myprogress")
    user.wait_for_url("**/progress.html")
    user.wait_for_selector(LOADED_EMPTY)
    assert "No answers yet" in user.locator("#psubjects").inner_text()
    assert user.locator("#dlall").is_disabled()


def test_progress_page_shows_started_subjects(user, base_url):
    open_quiz(user, base_url, SLUG)
    n = finish_round(user)
    user.goto(base_url + "progress.html")
    card = user.locator(f'.pcard[data-slug="{SLUG}"]')
    card.wait_for()
    assert f"{n} answers" in card.inner_text()
    assert card.locator(".sg").count() >= 1
    assert user.locator(".pcard").count() == 1
    assert "1 / " in user.locator("#pstats").inner_text()


def test_upload_restores_history_in_another_profile(user, base_url, tmp_path):
    open_quiz(user, base_url, SLUG)
    finish_round(user)
    user.goto(base_url + "progress.html")
    user.wait_for_selector(".pcard")
    path, doc = download(user, "#dlall", tmp_path)
    assert [s["slug"] for s in doc["subjects"]] == [SLUG]

    user.click("#logout")
    login(user, base_url, "Second Device", "4321")
    wait_home(user)
    user.goto(base_url + "progress.html")
    user.wait_for_selector(LOADED_EMPTY)
    user.set_input_files("#upfile", str(path))
    user.wait_for_selector(f'.pcard[data-slug="{SLUG}"]')
    msg = user.locator("#pmsg").inner_text()
    assert "Imported 1 new round in 1 subject" in msg
    assert f"made by {NAME}" in msg
    assert rounds_logged(user, SLUG) == 1

    user.set_input_files("#upfile", str(path))      # uploading twice adds nothing
    user.wait_for_function("document.getElementById('pmsg').textContent.startsWith('Nothing new')")
    assert rounds_logged(user, SLUG) == 1

    open_quiz(user, base_url, SLUG, "#history")
    user.wait_for_selector("#hrounds .trow")
    assert user.locator("#hrounds .trow").count() == 1


@pytest.mark.parametrize("content,error", [
    ("not json at all", "not valid JSON"),
    (json.dumps({"hello": "world"}), "not a progress file"),
    (json.dumps({"format": FMT, "version": 99, "subjects": []}), "newer version"),
    (json.dumps({"format": FMT, "version": 1, "subjects": []}), "no subjects"),
])
def test_upload_rejects_bad_files(user, base_url, tmp_path, content, error):
    user.goto(base_url + "progress.html")
    user.wait_for_selector(LOADED_EMPTY)
    f = tmp_path / "bad.json"
    f.write_text(content, encoding="utf-8")
    user.set_input_files("#upfile", str(f))
    user.wait_for_function("document.getElementById('perr').textContent.length > 0")
    assert error in user.locator("#perr").inner_text()
    assert rounds_logged(user, SLUG) == 0


def test_upload_skips_unknown_subjects_and_bad_rounds(user, base_url, tmp_path):
    q = next(q for q in DATA["questions"] if q["set"] == MAIN["key"])
    good = {"id": "rimport1", "set": MAIN["key"], "mode": "practice", "startedAt": "2026-11-01T10:00:00Z",
            "events": [{"q": q["id"], "t": q["topic"], "k": "official", "c": 0, "ok": 1 if 0 in ([q["answer"]] if isinstance(q["answer"], int) else q["answer"]) else 0, "at": "2026-11-01T10:00:05Z"}]}
    bad = {"id": "<img src=x onerror=alert(1)>", "events": []}
    doc = {"format": FMT, "version": 1, "user": {"name": NAME},
           "subjects": [{"slug": SLUG, "rounds": {"a": good, "b": bad, "c": "nonsense"}},
                        {"slug": "no-such-subject", "name": "Ghost subject", "rounds": {}}]}
    f = tmp_path / "mixed.json"
    f.write_text(json.dumps(doc), encoding="utf-8")
    user.goto(base_url + "progress.html")
    user.wait_for_selector(LOADED_EMPTY)
    user.set_input_files("#upfile", str(f))
    user.wait_for_selector(f'.pcard[data-slug="{SLUG}"]')
    msg = user.locator("#pmsg").inner_text()
    assert "Imported 1 new round" in msg and "Ghost subject" in msg
    stored = json.loads(user.evaluate(f"Object.entries(localStorage).find(([k]) => k.endsWith('.{SLUG}.rounds'))[1]"))
    assert list(stored) == ["rimport1"]
    assert stored["rimport1"]["answered"] == 1
