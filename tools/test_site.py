#!/usr/bin/env python3
"""End-to-end smoke test: serves the repo locally and drives it with Playwright (Chromium).

    pip install playwright && python3 -m playwright install chromium   # once
    python3 tools/test_site.py [--shots DIR]

Checks: login (new profile + wrong PIN), subject list, every set of every subject with questions
in practice and exam mode, history logging, the 390 px phone width, and no JS errors.
"""
import functools
import http.server
import json
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
IGNORE = ("fonts.googleapis", "fonts.gstatic", "ERR_NAME_NOT_RESOLVED", "ERR_INTERNET_DISCONNECTED", "net::ERR")


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}/"


def shot(page, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        page.screenshot(path=os.path.join(SHOTS, name + ".png"), full_page=True)


def main():
    reg = json.load(open(os.path.join(ROOT, "data/subjects.json"), encoding="utf-8"))
    srv, base = serve()
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.on("pageerror", lambda e: problems.append(f"JS error: {e}"))
        page.on("console", lambda m: m.type == "error" and not any(s in m.text for s in IGNORE) and problems.append(f"console: {m.text}"))

        # protected page redirects to login
        page.goto(base + "quiz.html?s=" + next(s["slug"] for s in reg["subjects"] if s["file"]))
        page.wait_for_url("**/index.html?next=*")
        page.wait_for_selector("#view-login:not([hidden])")
        shot(page, "01-login")
        page.fill("#name", "Test Student"); page.fill("#pin", "1234"); page.click("#loginbtn")
        page.wait_for_selector("#app:not([hidden])")          # followed ?next= back to the quiz

        # log out, wrong PIN, right PIN
        page.click("#logout"); page.wait_for_selector("#view-login:not([hidden])")
        page.click(".known .chip"); page.fill("#pin", "9999"); page.click("#loginbtn")
        page.wait_for_function("document.getElementById('loginerr').textContent.includes('Wrong PIN')")
        page.fill("#pin", "1234"); page.click("#loginbtn")
        page.wait_for_selector("#view-home:not([hidden]) .subj")
        names = page.locator(".subj .nm").all_inner_texts()
        if len(names) != len(reg["subjects"]):
            problems.append(f"front page shows {len(names)} subjects, registry has {len(reg['subjects'])}")
        if any(s["code"] in page.content() for s in reg["subjects"]):
            problems.append("a course code is visible on the front page")
        shot(page, "02-subjects")

        for s in [s for s in reg["subjects"] if s["file"]]:
            data = json.load(open(os.path.join(ROOT, s["file"]), encoding="utf-8"))
            page.goto(base + "quiz.html?s=" + s["slug"]); page.wait_for_selector("#card .opt")
            shot(page, f"03-{s['slug']}-quiz")
            for st in data["sets"]:
                for mode in ("practice", "exam"):
                    if page.locator(f'[data-set="{st["key"]}"]').is_visible():   # hidden when the subject has one set
                        page.click(f'[data-set="{st["key"]}"]')
                    page.click(f'[data-mode="{mode}"]'); page.click("#start")
                    total = int(page.inner_text("#nav button:last-child") or 0)
                    for _ in range(total):
                        page.keyboard.press("1")
                        page.click("#next")
                    if mode == "exam" and page.locator("#results.show").count() == 0:
                        page.click("#next")   # confirm submit if anything was left unanswered
                    page.wait_for_selector("#results.show")
            shot(page, f"04-{s['slug']}-results")
            page.goto(base + f"quiz.html?s={s['slug']}#history"); page.wait_for_selector("#htopics .trow")
            rounds = page.evaluate(f"Object.keys(JSON.parse(Object.entries(localStorage).find(([k]) => k.endsWith('.{s['slug']}.rounds'))[1])).length")
            if rounds < 2 * len(data["sets"]):
                problems.append(f"{s['slug']}: only {rounds} rounds logged")
            shot(page, f"05-{s['slug']}-history")
            if any(t.get("years") for t in data["topics"]):
                page.goto(base + f"quiz.html?s={s['slug']}#repeats"); page.wait_for_selector("#maptable tbody tr")
                page.click(".drill >> nth=0"); page.wait_for_selector("#view-quiz:not([hidden]) #card .opt")

        page.goto(base + "progress.html"); page.wait_for_selector(".pcard")
        shot(page, "06-progress")

        # phone width: nothing may overflow horizontally
        phone = browser.new_context(viewport={"width": 390, "height": 844}, storage_state=ctx.storage_state())
        pp = phone.new_page()
        for url in ["index.html", "progress.html"] + [f"quiz.html?s={s['slug']}" for s in reg["subjects"] if s["file"]]:
            pp.goto(base + url); pp.wait_for_timeout(400)
            sw = pp.evaluate("document.documentElement.scrollWidth")
            if sw > 390:
                problems.append(f"{url}: scrollWidth {sw} > 390 at phone width")
        shot(pp, "07-phone-quiz")
        browser.close()
    srv.shutdown()
    for m in problems:
        print("FAIL:", m)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
