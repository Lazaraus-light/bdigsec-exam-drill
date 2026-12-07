"""Question formats: the question-type chips, drag-and-drop ordering (tap and drag), written tasks
(drafts, copy for AI feedback, not scored) and how both are logged and imported."""
import json
import re

import pytest

from helpers import (BANKS, CARD, bank, fmt_of, graded, open_quiz, place_order, round_size, rounds_logged,
                     start_round, answer_current, current_question, finish_round)

FMT = "bdigsec-exam-drill/analytics"


def subjects_with(fmt):
    return [s["slug"] for s in BANKS if any(fmt_of(q) == fmt for q in bank(s["slug"])["questions"])]


ORDER = subjects_with("order")
WRITTEN = subjects_with("written")
if not ORDER and not WRITTEN:
    pytest.skip("no subject has ordering or written questions", allow_module_level=True)


def main_set(data):
    return next((s for s in data["sets"] if s.get("filters")), data["sets"][0])


def stored_rounds(page, slug):
    raw = page.evaluate(f"(Object.entries(localStorage).find(([k]) => k.endsWith('.{slug}.rounds')) || [0, '{{}}'])[1]")
    return json.loads(raw)


def drag(page, src, dst):
    page.locator(src).first.drag_to(page.locator(dst).first)


@pytest.mark.parametrize("slug", sorted(set(ORDER) | set(WRITTEN)))
def test_question_type_chips_filter_the_round(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    st = main_set(data)
    in_set = [q for q in data["questions"] if q["set"] == st["key"]]
    for fmt, sel in (("written", ".wbox"), ("order", ".ord"), ("choice", ".opt")):
        n_fmt = sum(1 for q in in_set if fmt_of(q) == fmt)
        if not n_fmt:
            continue
        n = start_round(user, st["key"], "practice", [fmt])
        assert n == n_fmt, f"{fmt}: round has {n}, set has {n_fmt}"
        assert re.search(rf"\({n_fmt}\)", user.locator(f'[data-fmt="{fmt}"]').inner_text())
        assert user.locator(f"#card {sel}").count(), f"{fmt} round shows another card type"
    start_round(user, st["key"], "practice", [])
    assert user.locator("#card .empty").is_visible()
    assert "question type" in user.locator("#card .empty").inner_text()


@pytest.mark.parametrize("slug", ORDER)
def test_ordering_by_tapping_scores_and_shows_the_fix(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    n = start_round(user, main_set(data)["key"], "practice", ["order"])
    assert n >= 2
    q = answer_current(user, data, correct=True)
    fb = user.locator("#card .fb").inner_text()
    assert fb.startswith("Correct.") and f"{len(q['answer'])} of {len(q['answer'])} steps" in fb
    assert user.locator("#card .oslot.wrong").count() == 0
    unused = [o for i, o in enumerate(q["options"]) if i not in q["answer"]]
    if unused:
        assert "Not part of the answer" in fb and unused[0] in fb
    user.click("#next")
    q2 = answer_current(user, data, correct=False)
    assert user.locator("#card .fb").inner_text().startswith("Not quite.")
    assert user.locator("#card .ofix").count() > 0
    assert user.locator("#card [data-slot][aria-disabled=true]").count() == len(q2["answer"]), "slots lock after checking"
    assert user.locator("#score").inner_text().replace("\n", "").replace(" ", "") == "1/2"
    ev = [e for r in stored_rounds(user, slug).values() for e in r["events"]]
    assert [e["c"] for e in ev if e["q"] == q["id"]] == [q["answer"]], "an ordering answer is logged as the slot list"


@pytest.mark.parametrize("slug", ORDER)
def test_ordering_by_drag_and_drop(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    start_round(user, main_set(data)["key"], "practice", ["order"])
    q = current_question(user, data)
    steps = [q["options"][i] for i in q["answer"]]
    # drag a step into slot 1, then back to the pool
    first = user.locator("#card .oitem").filter(has_text=re.compile("^" + re.escape(steps[0]) + "$"))
    first.drag_to(user.locator('#card .oslot[data-slot="0"]'))
    assert user.locator('#card .oslot[data-slot="0"]').inner_text() == steps[0]
    drag(user, '#card .oslot[data-slot="0"]', "#card .opool")
    assert "empty" in user.locator('#card .oslot[data-slot="0"]').get_attribute("class")
    # fill every slot by dragging, with the first two swapped, then swap them back slot to slot
    order = [steps[1], steps[0]] + steps[2:]
    for i, t in enumerate(order):
        user.locator("#card .oitem").filter(has_text=re.compile("^" + re.escape(t) + "$")).drag_to(user.locator(f'#card .oslot[data-slot="{i}"]'))
    drag(user, '#card .oslot[data-slot="0"]', '#card .oslot[data-slot="1"]')
    assert [user.locator(f'#card .oslot[data-slot="{i}"]').inner_text() for i in range(len(steps))] == steps
    user.click("#checkorder")
    assert user.locator("#card .fb").inner_text().startswith("Correct.")


@pytest.mark.parametrize("slug", ORDER)
def test_ordering_in_exam_mode_saves_every_move(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    n = start_round(user, main_set(data)["key"], "exam", ["order"])
    q = current_question(user, data)
    assert user.locator("#checkorder").count() == 0, "no check button before the exam is submitted"
    place_order(user, [q["options"][i] for i in q["answer"]])
    assert user.locator("#card .fb").count() == 0
    assert user.locator("#score").inner_text().replace("\n", "").replace(" ", "") == f"1/{n}"
    user.click("#submit"); user.click("#submit")
    user.wait_for_selector("#results.show")
    assert f"1 of {n} correct" in user.locator("#results").inner_text()


@pytest.mark.parametrize("slug", WRITTEN)
def test_written_draft_is_kept_and_copied_with_the_task(user, base_url, slug):
    data = bank(slug)
    open_quiz(user, base_url, slug)
    user.click("#shuf")                                   # original order, so the reload shows the same task
    start_round(user, main_set(data)["key"], "practice", ["written"])
    q = current_question(user, data)
    user.fill("#wbox", "Modularity splits a system into self-contained parts.")
    assert user.locator("#wcount").inner_text().startswith("7 words")
    assert "ans" in user.locator("#nav .cell").first.get_attribute("class")
    user.reload()
    user.wait_for_selector("#card .wbox")
    assert current_question(user, data)["id"] == q["id"]
    assert user.input_value("#wbox") == "Modularity splits a system into self-contained parts."
    user.click("#wcopy")
    text = user.input_value("#wdump")
    assert q["question"] in text and "Modularity splits a system" in text
    for g in q.get("guide", [])[:2]:
        assert g in text
    if q.get("guide"):
        assert user.locator("#wguidebox").is_hidden()
        user.click("#wguide")
        assert user.locator("#wguidebox").is_visible()
    for c in q.get("code", []):
        assert c["text"].splitlines()[0] in text
    # untick "Include the AI feedback prompt": only the answer is copied, and the choice is remembered
    assert user.is_checked("#wprompt")
    user.uncheck("#wprompt")
    assert user.locator("#wcopy").inner_text() == "Copy my answer"
    user.click("#wcopy")
    assert user.input_value("#wdump") == "Modularity splits a system into self-contained parts."
    user.reload()
    user.wait_for_selector("#card .wbox")
    assert not user.is_checked("#wprompt")
    user.check("#wprompt")
    assert user.locator("#wcopy").inner_text() == "Copy for AI feedback"


@pytest.mark.parametrize("slug", WRITTEN)
def test_written_tasks_are_not_scored_or_logged(user, base_url, slug):
    data = bank(slug)
    st = main_set(data)
    open_quiz(user, base_url, slug)
    n = start_round(user, st["key"], "practice", "all")
    finish_round(user, data, correct=True)
    g = sum(1 for q in data["questions"] if q["set"] == st["key"] and graded(q))
    res = user.locator("#results").inner_text()
    assert f"{g} of {g} correct" in res and f"{n - g} written task" in res
    written = {q["id"] for q in data["questions"] if not graded(q)}
    ev = [e for r in stored_rounds(user, slug).values() for e in r["events"]]
    assert ev and not any(e["q"] in written for e in ev)
    user.click("#tab-history")
    user.wait_for_selector("#view-history:not([hidden]) #hstats div")
    live = sum(1 for q in data["questions"] if graded(q) and not q.get("ref"))
    assert f"/ {live}" in user.locator("#hstats").inner_text(), "written tasks do not count towards mastery"


@pytest.mark.parametrize("slug", ORDER)
def test_upload_imports_ordering_answers(user, base_url, slug, tmp_path):
    data = bank(slug)
    q = next(q for q in data["questions"] if fmt_of(q) == "order")
    wrong = q["answer"][::-1]
    rnd = {"id": "rorder1", "set": q["set"], "mode": "practice", "startedAt": "2026-11-01T10:00:00Z",
           "events": [{"q": q["id"], "t": q["topic"], "k": q.get("kind", "official"), "c": wrong, "a": q["answer"], "ok": 0, "at": "2026-11-01T10:00:05Z"}]}
    f = tmp_path / "order.json"
    f.write_text(json.dumps({"format": FMT, "version": 2, "user": {"name": "x"}, "subjects": [{"slug": slug, "rounds": {"r": rnd}}]}), encoding="utf-8")
    user.goto(base_url + "progress.html")
    user.wait_for_selector("#psubjects .empty2:not([data-loading]), #psubjects .pcard")
    user.set_input_files("#upfile", str(f))
    user.wait_for_selector(f'.pcard[data-slug="{slug}"]')
    stored = stored_rounds(user, slug)
    assert stored["rorder1"]["events"][0]["c"] == wrong and stored["rorder1"]["answered"] == 1
    open_quiz(user, base_url, slug, "#history")
    user.wait_for_selector("#hmissed")
    assert re.search(r"\b1\s+answers logged", user.locator("#hstats").inner_text())
