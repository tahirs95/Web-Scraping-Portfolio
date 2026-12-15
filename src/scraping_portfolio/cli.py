"""Command line: `scrape demo` runs everything against the bundled site."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from . import demo_site
from .client import PoliteClient
from .login_crawler import browser, crawl_directory
from .product_extractor import extract_product
from .review_collector import ReviewCollector
from .seo_audit import Report, audit


def main() -> None:
    parser = argparse.ArgumentParser(prog="scrape", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="run all projects against the bundled demo site")
    demo.add_argument("--skip-browser", action="store_true", help="skip the project needing Chrome")
    seo = commands.add_parser("seo", help="audit a page")
    seo.add_argument("url")
    seo.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args()

    if args.command == "demo":
        run_demo(args.skip_browser)
    else:
        report = audit(args.url, PoliteClient())
        if args.json:
            print(json.dumps(asdict(report) | {"score": report.score}, indent=2))
        else:
            print_report(report)


def print_report(report: Report) -> None:
    for check in report.checks:
        print(f"  {check.status.upper():<5} {check.name:<17} {check.detail}")
    print(f"  Score {report.score}/100")


def run_demo(skip_browser: bool) -> None:
    with demo_site.running() as site:
        client = PoliteClient(delay=0)  # It is our own server, so no pause is needed.

        print("\n> 1. SEO audit")
        print_report(audit(site, client))

        print("\n> 2. Product extractor")
        product = extract_product(client.get(f"{site}/products/trail-shoe").text)
        for field, value in asdict(product).items():
            print(f"  {field:<14} {', '.join(value) if isinstance(value, list) else value}")

        print("\n> 3. Review collector")
        collector = ReviewCollector(client, ":memory:")
        source = f"{site}/api/reviews"
        print(f"  first run, stopped after 2 pages: {collector.collect(source, max_pages=2)} new")
        print(f"  second run, continues at page 3:  {collector.collect(source)} new")
        print(f"  third run, nothing left:          {collector.collect(source)} new")
        count, average = collector.summary(source)
        print(f"  stored {count} reviews, average rating {average}")

        if skip_browser:
            return
        print("\n> 4. Login crawler")
        with browser() as driver:
            companies = crawl_directory(driver, site, demo_site.USERNAME, demo_site.PASSWORD)
        print(f"  logged in and read {len(companies)} companies, for example:")
        for company in companies[:3]:
            print(f"  {company.name:<14} {company.industry:<10} {company.city}")


if __name__ == "__main__":
    main()
