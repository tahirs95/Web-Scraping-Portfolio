from decimal import Decimal

import pytest

from scraping_portfolio.product_extractor import ExtractionError, Product, extract_product


def test_full_page(site, client):
    html = client.get(f"{site}/products/trail-shoe").text
    assert extract_product(html) == Product(
        sku="TS-1042",
        name="Ridge Trail Shoe",
        brand="Northfell",
        price=Decimal("1120.50"),
        currency="USD",
        rating=4.3,
        review_count=2318,
        category="Outdoor Gear",
        category_rank=1204,
        features=["Grippy outsole", "Recycled upper"],
        variants=["TS-1042-42", "TS-1042-43"],
    )


def test_fallback_selectors_and_missing_fields():
    product = extract_product(
        """<h1>Plain Shoe</h1><span class="price">€80</span>
        <table id="details"><tr class="sku"><th>SKU</th><td>P-1</td></tr>
        <tr class="brand"><th>Brand</th><td>Brand: Acme</td></tr></table>"""
    )
    assert (product.sku, product.brand, product.price, product.currency) == (
        "P-1",
        "Acme",
        Decimal("80"),
        "EUR",
    )
    assert product.rating is None
    assert product.features == []


def test_changed_layout_is_an_error_not_an_empty_record():
    with pytest.raises(ExtractionError):
        extract_product("<h2>New layout</h2>")
