"""Project 4: log in with a real browser and read a directory that loads as you scroll."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as expect
from selenium.webdriver.support.ui import WebDriverWait


@dataclass(frozen=True)
class Company:
    name: str
    industry: str
    city: str


class LoginFailed(Exception):
    """The site did not accept the username and password."""


@contextmanager
def browser(headless: bool = True) -> Iterator[WebDriver]:
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,900")
    # Optional. Selenium finds an installed Chrome, or downloads one, when this is not set.
    if binary := os.environ.get("CHROME_BINARY"):
        options.binary_location = binary
    driver = webdriver.Chrome(options=options)
    try:
        yield driver
    finally:
        driver.quit()


def crawl_directory(
    driver: WebDriver, base_url: str, username: str, password: str, timeout: float = 10
) -> list[Company]:
    wait = WebDriverWait(driver, timeout, poll_frequency=0.1)
    _log_in(driver, wait, base_url, username, password)

    driver.get(f"{base_url}/directory")
    wait.until(expect.presence_of_element_located((By.CSS_SELECTOR, ".company")))
    while not driver.find_elements(By.CSS_SELECTOR, "#end-of-list"):
        seen = len(driver.find_elements(By.CSS_SELECTOR, ".company"))
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
        # Wait for the page to change instead of sleeping for a guessed time.
        wait.until(
            lambda d, seen=seen: (
                len(d.find_elements(By.CSS_SELECTOR, ".company")) > seen
                or d.find_elements(By.CSS_SELECTOR, "#end-of-list")
            )
        )

    # One round trip for all rows. Reading them one element at a time gets slow on long lists.
    rows = driver.execute_script(
        "return [...document.querySelectorAll('.company')].map(row =>"
        " ['.name', '.industry', '.city'].map(c => row.querySelector(c).textContent.trim()))"
    )
    return [Company(*row) for row in rows]


def _log_in(
    driver: WebDriver, wait: WebDriverWait, base_url: str, username: str, password: str
) -> None:
    driver.get(f"{base_url}/login")
    wait.until(expect.element_to_be_clickable((By.NAME, "username"))).send_keys(username)
    driver.find_element(By.NAME, "password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
    try:
        wait.until(
            lambda d: "/login" not in d.current_url or d.find_elements(By.CSS_SELECTOR, ".error")
        )
    except TimeoutException:
        raise LoginFailed("no answer after submitting the form") from None
    if "/login" in driver.current_url:
        raise LoginFailed("username or password not accepted")
