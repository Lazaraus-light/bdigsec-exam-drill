"""Login: per-browser profiles with a name + PIN (see assets/js/auth.js)."""
import json

from helpers import BANKS, NAME, PIN, finish_round, login, open_quiz, wait_home


def test_quiz_requires_login_and_returns_after_login(page, base_url):
    slug = BANKS[0]["slug"]
    page.goto(f"{base_url}quiz.html?s={slug}")
    page.wait_for_url("**/index.html?next=*")
    page.wait_for_selector("#view-login:not([hidden])")
    page.fill("#name", NAME)
    page.fill("#pin", PIN)
    page.click("#loginbtn")
    page.wait_for_selector("#app:not([hidden])")
    assert f"quiz.html?s={slug}" in page.url


def test_first_login_creates_profile_and_shows_name(user):
    assert NAME in user.locator("#topbar .who").inner_text()
    profiles = json.loads(user.evaluate("localStorage.getItem('bdigsec.profiles')"))
    assert [p["name"] for p in profiles.values()] == [NAME]
    assert PIN not in json.dumps(profiles), "the PIN must only be stored hashed"


def test_wrong_pin_is_rejected_and_known_profile_chip_fills_name(user):
    user.click("#logout")
    user.wait_for_selector("#view-login:not([hidden])")
    user.click(f'.known .chip[data-name="{NAME}"]')
    assert user.input_value("#name") == NAME
    user.fill("#pin", "9999")
    user.click("#loginbtn")
    user.wait_for_function("document.getElementById('loginerr').textContent.includes('Wrong PIN')")
    assert user.locator("#view-home").is_hidden()
    user.fill("#pin", PIN)
    user.click("#loginbtn")
    wait_home(user)


def test_profile_names_match_case_insensitively(user, base_url):
    user.click("#logout")
    login(user, base_url, NAME.upper(), PIN)
    wait_home(user)
    assert len(json.loads(user.evaluate("localStorage.getItem('bdigsec.profiles')"))) == 1


def test_input_validation_messages(page, base_url):
    login(page, base_url, "A", PIN)
    page.wait_for_function("document.getElementById('loginerr').textContent.includes('2–32 characters')")
    page.fill("#name", NAME)
    for bad in ("12", "123", "abcd", "12a4"):          # the field itself caps length at 8
        page.fill("#pin", bad)
        page.click("#loginbtn")
        page.wait_for_function("document.getElementById('loginerr').textContent.includes('4–8 digits')")
    assert page.evaluate("localStorage.getItem('bdigsec.profiles')") is None


def test_next_parameter_only_redirects_to_the_quiz_page(page, base_url):
    page.goto(base_url + "index.html?next=" + "https%3A%2F%2Fexample.com%2F")
    page.wait_for_selector("#view-login:not([hidden])")
    page.fill("#name", NAME)
    page.fill("#pin", PIN)
    page.click("#loginbtn")
    wait_home(page)
    assert page.url.startswith(base_url) and "example.com" not in page.url


def test_logout_ends_session(user, base_url):
    user.click("#logout")
    user.wait_for_selector("#view-login:not([hidden])")
    assert user.evaluate("localStorage.getItem('bdigsec.session')") is None
    user.goto(f"{base_url}quiz.html?s={BANKS[0]['slug']}")
    user.wait_for_url("**/index.html?next=*")


def test_histories_are_separate_per_profile(user, base_url):
    slug = BANKS[0]["slug"]
    open_quiz(user, base_url, slug)
    finish_round(user)
    user.goto(base_url + "index.html")
    wait_home(user)
    card = user.locator(f'a.subj[href="quiz.html?s={slug}"] .prog')
    assert "correct across 1 round" in card.inner_text()

    user.click("#logout")
    login(user, base_url, "Another Student", "5678")
    wait_home(user)
    assert user.locator(f'a.subj[href="quiz.html?s={slug}"] .prog').inner_text() == "Not started yet"
