"""Shared helpers for the end-to-end tests (imported by conftest and the test modules)."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAME, PIN = "Test Student", "1234"
# Any rendered question card: multiple choice (.opt), ordering (.ord), written (.wbox), or "nothing matches".
CARD = "#card .opt, #card .ord, #card .wbox, #card .empty"
QUIZ_CARD = ", ".join("#view-quiz:not([hidden]) " + c for c in CARD.split(", "))


def load(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return json.load(f)


REGISTRY = load("data/subjects.json")
BANKS = [s for s in REGISTRY["subjects"] if s["file"]]
PLACEHOLDERS = [s for s in REGISTRY["subjects"] if not s["file"]]


def bank(slug):
    return load(next(s["file"] for s in BANKS if s["slug"] == slug))


def login(page, base_url, name=NAME, pin=PIN, path="index.html"):
    """Log in through the real form. Returns once the landing page is ready."""
    page.goto(base_url + path)
    page.wait_for_selector("#view-login:not([hidden])")
    page.fill("#name", name)
    page.fill("#pin", pin)
    page.click("#loginbtn")


def wait_home(page):
    page.wait_for_selector("#view-home:not([hidden]) .subj")


def fmt_of(q):
    return q.get("format", "choice")


def graded(q):
    return fmt_of(q) != "written"


def open_quiz(page, base_url, slug, hash_=""):
    page.goto(f"{base_url}quiz.html?s={slug}{hash_}")
    page.wait_for_selector("#app:not([hidden])")
    if not hash_ or hash_ == "#quiz":
        page.wait_for_selector(CARD)


def set_formats(page, formats):
    """Turn the question-type chips on or off so exactly `formats` are selected ("all" = every type).
    Subjects with one question type hide the chips; then there is nothing to do."""
    if formats is None or page.locator("#grp-fmt").is_hidden():
        return
    for chip in page.locator("[data-fmt]").all():
        want = formats == "all" or chip.get_attribute("data-fmt") in formats
        if (chip.get_attribute("aria-pressed") == "true") != want:
            chip.click()


def choose(page, set_key=None, mode=None, formats=None):
    """Pick a question set, mode and question types. A subject with a single set hides the set
    chips, so only click the chip when it is visible (the one set is then already selected)."""
    if set_key and page.locator(f'[data-set="{set_key}"]').is_visible():
        page.click(f'[data-set="{set_key}"]')
    if mode:
        page.click(f'[data-mode="{mode}"]')
    set_formats(page, formats)


def start_round(page, set_key=None, mode=None, formats=("choice",)):
    """Start a round. By default only multiple-choice questions, which most engine tests are about;
    pass formats="all" (or a list) to include ordering and written tasks."""
    choose(page, set_key, mode, formats)
    page.click("#start")
    page.wait_for_selector(CARD)
    return round_size(page)


def round_size(page):
    return page.locator("#nav button").count()


def matching_questions(page, data, set_key=None):
    """Every bank question with the card's text and option set, optionally only in one set. Twins
    (the same question in several exam years) and predicted repeats all match; they must share the
    answer, but their id and source differ."""
    text = page.locator("#card .qtext").text_content()
    if page.locator("#card .wbox").count():
        hits = [q for q in data["questions"] if fmt_of(q) == "written" and q["question"] == text]
    else:
        if page.locator("#card .ord").count():
            shown = page.locator("#card .oitem").all_text_contents() + page.locator("#card .oslot:not(.empty)").all_text_contents()
        else:
            shown = page.locator("#card .opt span:nth-child(2)").all_text_contents()
        hits = [q for q in data["questions"] if graded(q) and q["question"] == text and sorted(q["options"]) == sorted(shown)]
    hits = [q for q in hits if set_key is None or q["set"] == set_key]
    assert hits, f"question on screen not found in the bank: {text[:80]!r}"
    keys = {frozenset(correct_texts(q)) for q in hits}
    assert len(keys) == 1, f"ambiguous question on screen (same text and options, different answers): {text[:80]!r}"
    return hits


def current_question(page, data):
    """Identify the question on the card by its text and option set (stems repeat across years).
    For twins this is one of them; use matching_questions() when id or source matters."""
    return matching_questions(page, data)[0]


def correct_texts(q):
    if fmt_of(q) == "written":
        return set()
    if fmt_of(q) == "order":
        return {" → ".join(q["options"][i] for i in q["answer"])}
    a = q["answer"] if isinstance(q["answer"], list) else [q["answer"]]
    return {q["options"][i] for i in a}


def place_order(page, texts):
    """Fill the ordering slots by tapping: step text, then slot number, one slot at a time."""
    for i, t in enumerate(texts):
        page.locator("#card .oitem").filter(has_text=re.compile("^" + re.escape(t) + "$")).first.click()
        page.locator(f'#card .oslot[data-slot="{i}"]').click()
    if page.locator("#checkorder").count():
        page.click("#checkorder")


def answer_current(page, data, correct=True):
    """Click a right (or a wrong) option for the question on the card. Returns the question."""
    q = current_question(page, data)
    if fmt_of(q) == "written":
        page.fill("#wbox", "A test answer.")
        return q
    if fmt_of(q) == "order":
        seq = q["answer"] if correct else q["answer"][::-1]
        place_order(page, [q["options"][i] for i in seq])
        return q
    good = correct_texts(q)
    targets = [o for o in q["options"] if (o in good) == correct]
    if not targets:            # every option is correct, so "wrong" is impossible
        targets = q["options"]
    page.locator("#card .opt").filter(has=page.locator("span:nth-child(2)", has_text=re.compile("^" + re.escape(targets[0]) + "$"))).first.click()
    return q


def finish_round(page, data=None, correct=None):
    """Answer every question (with the key if data is given, else option A) and reach the results."""
    n = round_size(page)
    for _ in range(n):
        if data is None:
            answer_any(page)
        else:
            answer_current(page, data, correct)
        page.click("#next")
    if page.locator("#results.show").count() == 0:
        page.click("#next")    # exam mode asks to confirm when something was left unanswered
    page.wait_for_selector("#results.show")
    return n


def answer_any(page):
    """Give some answer to the card on screen without knowing the key."""
    if page.locator("#card .wbox").count():
        page.fill("#wbox", "A test answer.")
    elif page.locator("#card .ord").count():
        page.locator("#card .oitem").first.click()
        page.locator("#card .oslot").first.click()
        if page.locator("#checkorder").count():
            page.click("#checkorder")
    else:
        page.keyboard.press("1")


def rounds_logged(page, slug):
    return page.evaluate(
        """slug => { const e = Object.entries(localStorage).find(([k]) => k.endsWith('.' + slug + '.rounds'));
                     return e ? Object.keys(JSON.parse(e[1])).length : 0; }""", slug)
