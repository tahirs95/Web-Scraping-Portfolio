"""Project 3: collect reviews from a paginated JSON API into SQLite.

A long crawl will be interrupted sooner or later. Each page and its progress marker are saved in
one transaction, so a restart continues from the next page with no gaps and no duplicates.
"""

from __future__ import annotations

import sqlite3

from .client import PoliteClient

SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
    source TEXT NOT NULL,
    review_id TEXT NOT NULL,
    rating REAL NOT NULL,
    text TEXT NOT NULL,
    PRIMARY KEY (source, review_id)
);
CREATE TABLE IF NOT EXISTS progress (
    source TEXT PRIMARY KEY,
    last_page INTEGER NOT NULL,
    done INTEGER NOT NULL
);
"""


class ReviewCollector:
    def __init__(self, client: PoliteClient, database: str) -> None:
        self.client = client
        self.db = sqlite3.connect(database)
        self.db.executescript(SCHEMA)

    def collect(self, api_url: str, max_pages: int | None = None) -> int:
        """Fetch pages until the last one, or at most `max_pages`. Returns the new review count."""
        row = self.db.execute(
            "SELECT last_page, done FROM progress WHERE source = ?", (api_url,)
        ).fetchone()
        page, done = row or (0, 0)
        added = fetched = 0
        while not done and (max_pages is None or fetched < max_pages):
            page += 1
            fetched += 1
            response = self.client.get(api_url, params={"page": page})
            response.raise_for_status()
            body = response.json()
            done = page >= body["total_pages"]
            added += self._save(api_url, page, done, body["reviews"])
        return added

    def summary(self, api_url: str) -> tuple[int, float | None]:
        return self.db.execute(
            "SELECT COUNT(*), ROUND(AVG(rating), 2) FROM reviews WHERE source = ?", (api_url,)
        ).fetchone()

    def _save(self, source: str, page: int, done: bool, reviews: list[dict]) -> int:
        rows = [
            (source, str(r["id"]), r["rating"], r["text"].strip())
            for r in reviews
            if r["text"].strip()
        ]
        with self.db:
            before = self.db.total_changes
            self.db.executemany("INSERT OR IGNORE INTO reviews VALUES (?, ?, ?, ?)", rows)
            added = self.db.total_changes - before
            self.db.execute("REPLACE INTO progress VALUES (?, ?, ?)", (source, page, done))
        return added
