"""Fixtures: a local static server for the repo, a hermetic browser page that fails the test on
any JavaScript error, and a logged-in page."""
import functools
import http.server
import threading

import pytest

from helpers import NAME, PIN, ROOT, login, wait_home


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture(scope="session")
def base_url():
    """Serve the repo root like GitHub Pages does (tests own base_url; pytest-base-url is not used)."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/"
    srv.shutdown()


@pytest.fixture(autouse=True)
def _hermetic(page, base_url):
    """Fail the test on any request that leaves the local server (the site calls no outside
    services), on any missing local file, and on any JavaScript error.
    Each test gets a fresh browser context, so localStorage starts empty."""
    errors = []

    def route(r):
        if r.request.url.startswith(base_url):
            r.continue_()
        else:
            errors.append(f"outside request: {r.request.url}")
            r.abort()

    page.route("**/*", route)
    page.on("response", lambda resp: resp.status >= 400 and resp.url.startswith(base_url)
            and not resp.url.endswith("/favicon.ico")
            and errors.append(f"HTTP {resp.status}: {resp.url}"))
    page.on("pageerror", lambda e: errors.append(f"page error: {e}"))
    page.on("console", lambda m: m.type == "error"
            and (m.location or {}).get("url", "").startswith(base_url)
            and "Failed to load resource" not in m.text
            and errors.append(f"console error: {m.text}"))
    page.set_default_timeout(10_000)
    yield
    assert not errors, "\n".join(errors)


@pytest.fixture
def user(page, base_url):
    """A logged-in student on the subject list."""
    login(page, base_url, NAME, PIN)
    wait_home(page)
    return page
