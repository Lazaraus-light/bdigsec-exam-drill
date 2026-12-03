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
    """Block every request that leaves the local server (Google Fonts) and collect JS errors.
    Each test gets a fresh browser context, so localStorage starts empty."""
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base_url) else r.abort())
    errors = []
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
