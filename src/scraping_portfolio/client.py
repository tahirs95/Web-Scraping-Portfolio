"""HTTP client shared by the projects: obeys robots.txt, paces requests and retries."""

from __future__ import annotations

import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

USER_AGENT = "scraping-portfolio/1.0 (+https://github.com/tahirs95/Web-Scraping-Portfolio)"
RETRY_STATUSES = {429, 500, 502, 503, 504}


class RobotsDisallowed(Exception):
    """The site's robots.txt does not allow this URL."""


class PoliteClient:
    def __init__(self, delay: float = 1.0, retries: int = 3, timeout: float = 15.0) -> None:
        self.delay = delay
        self.retries = retries
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers["User-Agent"] = USER_AGENT
        self._robots: dict[str, RobotFileParser] = {}
        self._last_request: dict[str, float] = {}

    def get(self, url: str, **kwargs: object) -> requests.Response:
        """GET a page. Returns any final status, so callers decide what a 404 means."""
        if not self._allowed(url):
            raise RobotsDisallowed(url)
        for attempt in range(self.retries + 1):
            self._wait_turn(url)
            try:
                response = self._session.get(url, timeout=self.timeout, **kwargs)
            except (requests.ConnectionError, requests.Timeout):
                if attempt == self.retries:
                    raise
            else:
                if response.status_code not in RETRY_STATUSES or attempt == self.retries:
                    return response
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    time.sleep(min(int(retry_after), 60))
                    continue
            time.sleep(self.delay * 2**attempt)
        raise AssertionError("unreachable")

    def _wait_turn(self, url: str) -> None:
        host = urlsplit(url).netloc
        elapsed = time.monotonic() - self._last_request.get(host, float("-inf"))
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request[host] = time.monotonic()

    def _allowed(self, url: str) -> bool:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            rules = RobotFileParser()
            response = self._session.get(f"{origin}/robots.txt", timeout=self.timeout)
            # RFC 9309: a missing file allows everything, a server error allows nothing.
            if response.status_code >= 500:
                rules.disallow_all = True
            elif response.status_code >= 400:
                rules.allow_all = True
            else:
                rules.parse(response.text.splitlines())
            self._robots[origin] = rules
        return self._robots[origin].can_fetch(USER_AGENT, url)
