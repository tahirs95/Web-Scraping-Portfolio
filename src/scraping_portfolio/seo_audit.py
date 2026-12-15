"""Project 1: audit one page for common on-page SEO problems."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from urllib.parse import urldefrag, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from .client import PoliteClient, RobotsDisallowed

Status = Literal["pass", "warn", "fail"]
_POINTS = {"pass": 1.0, "warn": 0.5, "fail": 0.0}


@dataclass
class Check:
    name: str
    status: Status
    detail: str


@dataclass
class Report:
    url: str
    checks: list[Check]

    @property
    def score(self) -> int:
        return round(100 * sum(_POINTS[c.status] for c in self.checks) / len(self.checks))


def audit(url: str, client: PoliteClient, max_links: int = 25) -> Report:
    response = client.get(url)
    response.raise_for_status()
    url = response.url  # after redirects
    soup = BeautifulSoup(response.text, "lxml")
    return Report(
        url=url,
        checks=[
            _https(url),
            _length("title", soup.title.get_text(strip=True) if soup.title else "", 15, 70),
            _length("meta description", _meta(soup, name="description"), 70, 160),
            _h1(soup),
            _present("html lang", (soup.html or {}).get("lang")),
            _present("viewport", _meta(soup, name="viewport")),
            _present("canonical", (soup.select_one("link[rel=canonical]") or {}).get("href")),
            _present("social tags", _meta(soup, property="og:title")),
            _structured_data(soup),
            _image_alt(soup),
            _file(client, url, "robots.txt"),
            _file(client, url, "sitemap.xml"),
            _links(client, url, soup, max_links),
        ],
    )


def _meta(soup: BeautifulSoup, **attrs: str) -> str:
    tag = soup.find("meta", attrs=attrs)
    return (tag.get("content") or "").strip() if tag else ""


def _https(url: str) -> Check:
    secure = urlsplit(url).scheme == "https"
    return Check("https", "pass" if secure else "fail", "served over " + urlsplit(url).scheme)


def _length(name: str, text: str, low: int, high: int) -> Check:
    if not text:
        return Check(name, "fail", "missing")
    status: Status = "pass" if low <= len(text) <= high else "warn"
    return Check(name, status, f"{len(text)} characters, aim for {low}-{high}")


def _present(name: str, value: str | None) -> Check:
    return Check(name, "pass", value) if value else Check(name, "fail", "missing")


def _h1(soup: BeautifulSoup) -> Check:
    count = len(soup.find_all("h1"))
    status: Status = "pass" if count == 1 else "warn" if count else "fail"
    return Check("h1", status, f"{count} found, aim for 1")


def _structured_data(soup: BeautifulSoup) -> Check:
    blocks = len(soup.select('script[type="application/ld+json"], [itemscope]'))
    return Check("structured data", "pass" if blocks else "warn", f"{blocks} blocks")


def _image_alt(soup: BeautifulSoup) -> Check:
    images = soup.find_all("img")
    # alt="" is correct for decorative images, so only a missing attribute counts.
    missing = sum(image.get("alt") is None for image in images)
    return Check("image alt", "warn" if missing else "pass", f"{missing} of {len(images)} missing")


def _file(client: PoliteClient, url: str, name: str) -> Check:
    try:
        found = client.get(urljoin(url, f"/{name}")).status_code == 200
    except (requests.RequestException, RobotsDisallowed):
        found = False
    return Check(name, "pass" if found else "warn", "found" if found else "not found")


def _links(client: PoliteClient, url: str, soup: BeautifulSoup, limit: int) -> Check:
    targets = dict.fromkeys(urldefrag(urljoin(url, a["href"]))[0] for a in soup.select("a[href]"))
    targets = [t for t in targets if urlsplit(t).scheme in {"http", "https"}][:limit]
    broken, skipped = [], 0
    for target in targets:
        try:
            if client.get(target, stream=True).status_code in {404, 410}:
                broken.append(urlsplit(target).path)
        except RobotsDisallowed:
            skipped += 1
        except requests.RequestException:
            broken.append(target)
    detail = f"{len(targets) - skipped} checked, {len(broken)} broken"
    if broken:
        detail += ": " + ", ".join(broken)
    if skipped:
        detail += f" ({skipped} skipped, robots.txt)"
    return Check("links", "fail" if broken else "pass", detail)
