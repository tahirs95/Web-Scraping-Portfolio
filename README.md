# Web Scraping Portfolio

[![CI](https://github.com/tahirs95/Web-Scraping-Portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/tahirs95/Web-Scraping-Portfolio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Four small web-scraping projects in Python. Each one shows how to handle a problem that breaks real scrapers: bad pages, changing layouts, interrupted crawls, and content behind a login.

They all run against a fictional website that ships with the repo, so you can try everything offline in one command.

![Output of the demo command](docs/demo.png)

## Projects

| # | Project | Problem it solves | Built with |
|---|---|---|---|
| 1 | [SEO audit](src/scraping_portfolio/seo_audit.py) | Checks a page for 13 on-page SEO problems, including broken links, and gives it a score | Requests, Beautiful Soup |
| 2 | [Product extractor](src/scraping_portfolio/product_extractor.py) | Turns a product page into a typed record. Selectors live in [YAML](src/scraping_portfolio/selectors.yml) with fallbacks, so a layout change is a config change | Beautiful Soup, lxml |
| 3 | [Review collector](src/scraping_portfolio/review_collector.py) | Saves reviews from a paginated API and continues after an interruption with no gaps or duplicates | Requests, SQLite |
| 4 | [Login crawler](src/scraping_portfolio/login_crawler.py) | Logs in with a real browser and reads a list that loads as you scroll, waiting for the page instead of sleeping | Selenium |

## Quick start

You need [uv](https://docs.astral.sh/uv/), and Chrome for project 4.

```bash
git clone https://github.com/tahirs95/Web-Scraping-Portfolio
cd Web-Scraping-Portfolio
uv run scrape demo                  # add --skip-browser if you don't have Chrome
```

Audit a page of your own:

```bash
uv run scrape seo https://example.com
uv run scrape seo https://example.com --json
```

## How it fits together

```mermaid
flowchart LR
    D[Demo site<br/>Flask] --> C[Polite client<br/>robots.txt, delay, retries]
    D --> B[Chrome<br/>Selenium]
    C --> S[1. SEO audit] --> R[Score and report]
    C --> P[2. Product extractor] --> J[Typed record]
    C --> V[3. Review collector] --> Q[(SQLite)]
    B --> L[4. Login crawler] --> K[Company list]
```

Projects 1 to 3 share [one HTTP client](src/scraping_portfolio/client.py) that:

- obeys `robots.txt`, and stops if a server error means the rules can't be read
- waits between requests to the same host, one second by default
- retries temporary failures with increasing pauses and respects `Retry-After`
- says who it is in the user agent

## Limits

- The selectors match the demo shop. For another site, write a new selector file and check that the site's terms allow scraping.
- The SEO audit reads the HTML the server sends. It does not run JavaScript or measure speed.
- Nothing here works around CAPTCHAs, bot detection or rate limits.

## Development

```bash
uv sync
uv run ruff check .
uv run pytest                       # add -m "not browser" if you don't have Chrome
```

Set `CHROME_BINARY` to use a specific Chrome.

## Background

The first versions of these projects date from 2019 to 2021. I rewrote them in December 2026 with tests, CI and a demo site. The original code is in the git history.

## License

MIT
