"""Phone width (390 px): nothing may scroll sideways."""
import pytest

from helpers import BANKS, NAME, PIN, bank, choose, login, open_quiz, wait_home

PHONE = {"width": 390, "height": 844}


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth") - PHONE["width"]


@pytest.fixture
def phone(page):
    page.set_viewport_size(PHONE)
    return page


def test_login_fits_phone(phone, base_url):
    phone.goto(base_url + "index.html")
    phone.wait_for_selector("#view-login:not([hidden])")
    assert overflow(phone) <= 0


@pytest.mark.parametrize("path", ["index.html", "quiz.html?s=" + BANKS[0]["slug"], "progress.html"])
def test_self_hosted_font_loads(page, base_url, path):
    """Hanken Grotesk comes from assets/fonts, with Norwegian letters, on every page."""
    login(page, base_url, NAME, PIN)
    wait_home(page)
    page.goto(base_url + path)
    page.wait_for_load_state("networkidle")
    for weight in (300, 400, 700):
        assert page.evaluate(f"""async () => {{ await document.fonts.load('{weight} 16px "Hanken Grotesk"', 'Æøå');
            return document.fonts.check('{weight} 16px "Hanken Grotesk"', 'Æøå'); }}""")
    loaded = page.evaluate("""[...document.fonts].filter(f => f.family.replace(/"/g, '') === 'Hanken Grotesk'
        && f.status === 'loaded').length""")
    assert loaded >= 1


def test_subject_list_fits_phone(phone, base_url):
    login(phone, base_url, NAME, PIN)
    wait_home(phone)
    assert overflow(phone) <= 0


def test_progress_page_fits_phone(phone, base_url):
    login(phone, base_url, NAME, PIN)
    wait_home(phone)
    open_quiz(phone, base_url, BANKS[0]["slug"])
    phone.keyboard.press("1")
    phone.goto(base_url + "progress.html")
    phone.wait_for_selector(".pcard")
    assert overflow(phone) <= 0


@pytest.mark.parametrize("slug", [s["slug"] for s in BANKS])
@pytest.mark.parametrize("tab", ["quiz", "repeats", "history"])
def test_quiz_tabs_fit_phone(phone, base_url, slug, tab):
    login(phone, base_url, NAME, PIN)
    wait_home(phone)
    open_quiz(phone, base_url, slug)
    if phone.locator(f"#tab-{tab}").is_hidden():
        pytest.skip(f"{tab} tab not shown for this subject")
    phone.click(f"#tab-{tab}")
    phone.wait_for_selector(f"#view-{tab}:not([hidden])")
    phone.keyboard.press("1") if tab == "quiz" else None
    assert overflow(phone) <= 0, f"{tab}: page is wider than the phone"


MULTILINE = [(s["slug"], q["id"]) for s in BANKS for q in bank(s["slug"])["questions"] if "\n" in q["question"]][:3]


@pytest.mark.parametrize("slug,qid", MULTILINE or [pytest.param(None, None, marks=pytest.mark.skip("no multi-line questions"))])
def test_question_line_breaks_are_shown(user, base_url, slug, qid):
    """Line breaks in question text (e.g. one step per line in ordering questions) must render."""
    data = bank(slug)
    q = next(x for x in data["questions"] if x["id"] == qid)
    open_quiz(user, base_url, slug)
    choose(user, q["set"], "practice")
    if user.locator('[data-focus="all"]').is_visible():
        user.click('[data-focus="all"]')
    if user.get_attribute("#shuf", "aria-pressed") == "true":
        user.click("#shuf")                         # bank order, so the question's position is known
    user.click("#start")
    user.wait_for_selector("#card .opt")
    pos = [x["id"] for x in data["questions"] if x["set"] == q["set"]].index(qid)
    user.locator("#nav button").nth(pos).click()
    qtext = user.locator("#card .qtext")
    assert qtext.text_content() == q["question"]
    rendered = qtext.inner_text()                   # innerText follows layout: collapsed newlines vanish
    assert rendered.count("\n") >= q["question"].count("\n"), f"line breaks not shown: {rendered[:120]!r}"
