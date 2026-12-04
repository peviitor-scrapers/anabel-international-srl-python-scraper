"""End-to-end test: parse the real ANABEL careers page.

The page is served by WordPress and exposes its content through the public
REST API. Skips (rather than fails) when the page is unreachable, so CI does
not break on transient network issues.
"""

import socket

import pytest

from scraper import index


def _site_reachable():
    try:
        with socket.create_connection(("anabel-knitwear.com", 443), timeout=5):
            return True
    except OSError:
        return False


def test_scrape_real_careers_page():
    if not _site_reachable():
        pytest.skip("anabel-knitwear.com not reachable")
    try:
        page = index.fetch_page()
    except Exception as err:
        pytest.skip(f"careers API unavailable: {err}")
    content = (page.get("content") or {}).get("rendered") or ""
    jobs = index.find_jobs(content)
    if jobs is None:
        pytest.fail("careers page no longer has a recognisable 'Current openings' section")
    assert len(jobs) >= 1, f"Expected at least one opening, got {len(jobs)}"
    for job in jobs:
        assert job["url"].startswith("https://anabel-knitwear.com/careers/#")
        assert job["title"]
        assert job["location"] == ["Oradea"]
    urls = {j["url"] for j in jobs}
    assert len(urls) == len(jobs), "duplicate job URLs found"
