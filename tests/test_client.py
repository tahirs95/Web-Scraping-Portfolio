import time
from types import SimpleNamespace

import pytest
import requests

from scraping_portfolio.client import PoliteClient, RobotsDisallowed


def scripted(client, monkeypatch, *answers):
    """Make the session return these answers in order, after a missing robots.txt."""
    queue = [SimpleNamespace(status_code=404), *answers]
    calls = []

    def get(url, **_):
        calls.append(url)
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(client._session, "get", get)
    return calls


def status(code, **headers):
    return SimpleNamespace(status_code=code, headers=headers)


def test_robots_txt_is_obeyed(site, client):
    with pytest.raises(RobotsDisallowed):
        client.get(f"{site}/private/orders")


def test_unreachable_rules_mean_do_not_crawl(client, monkeypatch):
    monkeypatch.setattr(client._session, "get", lambda *_, **__: status(503))
    with pytest.raises(RobotsDisallowed):
        client.get("http://x.test/")


def test_retries_then_succeeds(client, monkeypatch):
    answers = [status(503), requests.ConnectionError(), status(200)]
    calls = scripted(client, monkeypatch, *answers)
    assert client.get("http://x.test/").status_code == 200
    assert len(calls) == 4


def test_gives_up_after_the_last_retry(monkeypatch):
    client = PoliteClient(delay=0, retries=1)
    scripted(client, monkeypatch, status(503), status(503))
    assert client.get("http://x.test/").status_code == 503


def test_honours_retry_after(client, monkeypatch):
    pauses = []
    scripted(client, monkeypatch, status(429, **{"Retry-After": "7"}), status(200))
    monkeypatch.setattr(time, "sleep", pauses.append)
    client.get("http://x.test/")
    assert pauses == [7]


def test_requests_to_one_host_are_spaced(site):
    client = PoliteClient(delay=0.2)
    started = time.monotonic()
    for _ in range(3):
        client.get(site)
    assert time.monotonic() - started >= 0.4
