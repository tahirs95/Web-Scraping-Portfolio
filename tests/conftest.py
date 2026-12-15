import pytest

from scraping_portfolio import demo_site
from scraping_portfolio.client import PoliteClient


@pytest.fixture(scope="session")
def site():
    with demo_site.running() as url:
        yield url


@pytest.fixture
def client():
    return PoliteClient(delay=0)
