"""Project 2: turn a product page into a typed record.

Selectors live in a YAML file, so a layout change is a config change. Each field lists several
selectors in order of preference, because shops often serve more than one page layout.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml
from bs4 import BeautifulSoup

DEFAULT_SELECTORS = Path(__file__).with_name("selectors.yml")


@dataclass
class Product:
    sku: str
    name: str
    brand: str | None
    price: Decimal | None
    currency: str | None
    rating: float | None
    review_count: int | None
    category: str | None
    category_rank: int | None
    features: list[str]
    variants: list[str]


class ExtractionError(ValueError):
    """A required field was not found, which usually means the page layout changed."""


def extract_product(html: str, selectors: Path = DEFAULT_SELECTORS) -> Product:
    fields: dict[str, list[str]] = yaml.safe_load(selectors.read_text(encoding="utf-8"))
    soup = BeautifulSoup(html, "lxml")

    def texts(field: str) -> list[str]:
        for selector in fields[field]:
            css, _, attribute = selector.partition("@")
            values = [
                tag.get(attribute, "") if attribute else tag.get_text(" ", strip=True)
                for tag in soup.select(css)
            ]
            values = [" ".join(value.split()) for value in values if value.strip()]
            if values:
                return values
        return []

    def first(field: str) -> str | None:
        return next(iter(texts(field)), None)

    sku, name = first("sku"), first("name")
    if not sku or not name:
        raise ExtractionError("sku or name not found, check the selectors")
    price = first("price") or ""
    # "#1,204 in Outdoor Gear"
    rank = re.search(r"#([\d,]+) in (.+)", first("rank") or "")
    return Product(
        sku=sku,
        name=name,
        brand=re.sub(r"^(Brand:|Visit the)\s*|\s*Store$", "", first("brand") or "") or None,
        price=_number(price, Decimal),
        currency=next((code for sign, code in _CURRENCIES.items() if sign in price), None),
        rating=_number(first("rating"), float),
        review_count=_number(first("review_count"), int),
        category=rank[2] if rank else None,
        category_rank=_number(rank[1], int) if rank else None,
        features=texts("features"),
        variants=texts("variants"),
    )


_CURRENCIES = {"$": "USD", "£": "GBP", "€": "EUR"}


def _number(text: str | None, kind: Callable[[str], Any]) -> Any:
    match = re.search(r"\d[\d,]*(\.\d+)?", text or "")
    return kind(match[0].replace(",", "")) if match else None
