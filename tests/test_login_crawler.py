import pytest

from scraping_portfolio.demo_site import COMPANIES, PASSWORD, USERNAME
from scraping_portfolio.login_crawler import Company, LoginFailed, browser, crawl_directory

pytestmark = pytest.mark.browser


@pytest.fixture
def driver():
    with browser() as driver:
        yield driver


def test_reads_the_whole_directory(site, driver):
    companies = crawl_directory(driver, site, USERNAME, PASSWORD)
    assert companies == [Company(**row) for row in COMPANIES]


def test_wrong_password(site, driver):
    with pytest.raises(LoginFailed, match="not accepted"):
        crawl_directory(driver, site, USERNAME, "wrong")
