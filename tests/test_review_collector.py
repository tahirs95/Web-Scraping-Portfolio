import pytest
import requests

from scraping_portfolio.review_collector import ReviewCollector

REVIEWS_WITH_TEXT = 36  # 48 reviews, every fourth one is empty


def test_resumes_after_a_restart(site, client, tmp_path):
    url, database = f"{site}/api/reviews", str(tmp_path / "reviews.db")
    first = ReviewCollector(client, database).collect(url, max_pages=2)
    resumed = ReviewCollector(client, database)
    second = resumed.collect(url)
    assert 0 < first < REVIEWS_WITH_TEXT
    assert first + second == resumed.summary(url)[0] == REVIEWS_WITH_TEXT
    assert resumed.collect(url) == 0


def test_a_failed_page_is_fetched_again(site, client, monkeypatch):
    url = f"{site}/api/reviews"
    collector = ReviewCollector(client, ":memory:")
    real_get = client.get

    def fail_on_page_two(address, params):
        if params["page"] == 2:
            raise requests.ConnectionError
        return real_get(address, params=params)

    monkeypatch.setattr(client, "get", fail_on_page_two)
    with pytest.raises(requests.ConnectionError):
        collector.collect(url)
    monkeypatch.setattr(client, "get", real_get)
    collector.collect(url)
    assert collector.summary(url)[0] == REVIEWS_WITH_TEXT


def test_reviews_that_move_between_pages_are_stored_once(client):
    collector = ReviewCollector(client, ":memory:")
    review = {"id": 1, "rating": 5, "text": "Good"}
    assert collector._save("s", 1, False, [review]) == 1
    assert collector._save("s", 2, True, [review]) == 0
