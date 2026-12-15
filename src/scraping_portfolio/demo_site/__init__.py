"""A small fictional website to scrape, so every project runs offline and gives the same result."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager

from flask import Flask, Response, jsonify, redirect, render_template, request, session, url_for
from werkzeug.serving import WSGIRequestHandler, make_server

# Demo login. The site only runs on this machine and holds no real data.
USERNAME, PASSWORD = "demo", "demo"  # noqa: S105

REVIEW_TEXTS = ["Great grip on wet rock.", "Runs half a size small.", "", "Held up all season."]
REVIEWS = [
    {"id": i, "rating": 3 + i % 3, "text": REVIEW_TEXTS[i % len(REVIEW_TEXTS)]}
    for i in range(1, 49)
]
INDUSTRIES, CITIES = ["Logistics", "Health", "Retail"], ["Lisbon", "Leeds", "Austin", "Lahore"]
COMPANIES = [
    {"name": f"Example Co {i}", "industry": INDUSTRIES[i % 3], "city": CITIES[i % 4]}
    for i in range(1, 46)
]
PAGE_SIZE = 10


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = "demo-only"  # noqa: S105

    @app.get("/")
    def home() -> str:
        return render_template("home.html")

    @app.get("/products/trail-shoe")
    def product() -> str:
        return render_template("product.html")

    @app.get("/robots.txt")
    def robots() -> Response:
        return Response("User-agent: *\nDisallow: /private\n", mimetype="text/plain")

    @app.get("/api/reviews")
    def reviews() -> Response:
        page = request.args.get("page", 1, type=int)
        start = (page - 1) * PAGE_SIZE
        pages = -(-len(REVIEWS) // PAGE_SIZE)
        return jsonify(reviews=REVIEWS[start : start + PAGE_SIZE], total_pages=pages)

    @app.route("/login", methods=["GET", "POST"])
    def login() -> Response | str:
        if request.method == "POST":
            if (request.form["username"], request.form["password"]) == (USERNAME, PASSWORD):
                session["user"] = USERNAME
                return redirect(url_for("directory"))
            return render_template("login.html", error="Wrong username or password")
        return render_template("login.html", error=None)

    @app.get("/directory")
    def directory() -> Response | str:
        return render_template("directory.html") if "user" in session else redirect("/login")

    @app.get("/api/companies")
    def companies() -> Response | tuple[str, int]:
        if "user" not in session:
            return "log in first", 401
        offset = request.args.get("offset", 0, type=int)
        return jsonify(COMPANIES[offset : offset + PAGE_SIZE])

    return app


class _QuietHandler(WSGIRequestHandler):
    def log_request(self, *_: object) -> None:
        """Keep request lines out of the demo output."""


@contextmanager
def running(port: int = 0) -> Iterator[str]:
    """Serve the site from a background thread and yield its base URL."""
    server = make_server(
        "127.0.0.1", port, create_app(), threaded=True, request_handler=_QuietHandler
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
