import pytest
from bs4 import BeautifulSoup

from scraping_portfolio import seo_audit
from scraping_portfolio.seo_audit import Check, Report, audit


def test_audit_finds_the_planted_problems(site, client):
    checks = {c.name: c for c in audit(site, client).checks}
    assert {name for name, c in checks.items() if c.status == "pass"} == {
        "title",
        "h1",
        "html lang",
        "viewport",
        "robots.txt",
    }
    assert checks["links"].status == "fail"
    assert checks["links"].detail == "2 checked, 1 broken: /summer-sale (1 skipped, robots.txt)"
    assert checks["image alt"].detail == "1 of 2 missing"
    assert checks["meta description"].status == "warn"


def test_score():
    assert Report("", [Check("a", "pass", ""), Check("b", "warn", "")]).score == 75


@pytest.mark.parametrize(
    ("html", "expected"), [("", "fail"), ("<h1>a</h1>", "pass"), ("<h1>a</h1><h1>b</h1>", "warn")]
)
def test_h1(html, expected):
    assert seo_audit._h1(BeautifulSoup(html, "lxml")).status == expected


def test_empty_page_does_not_crash(client, monkeypatch):
    class Empty:
        url, text, status_code = "https://x.test/", "", 200

        def raise_for_status(self):
            pass

    monkeypatch.setattr(client, "get", lambda *_, **__: Empty())
    assert audit("https://x.test/", client).score < 50
