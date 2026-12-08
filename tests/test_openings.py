"""ANABEL openings parser (WordPress REST page) + the scrape_careers entry point."""

import re
import unicodedata

import pytest
import requests_mock

from scraper import main
from scraper.config import scraper as cfg
from scraper.parse import find_openings, opening_url

PREFIX = "https://anabel-knitwear.com/careers/"
MARKER = "current openings"
DEFAULT = ["Oradea"]

SAMPLE_OPENINGS = """
<h2>Current openings.</h2>
<div class="card">
  <h4>Linking Operator</h4>
  <p>Oradea, Romania</p>
  <p><a href="https://anabel-knitwear.com/contact">Apply now</a></p>
</div>
<div class="card">
  <h4>Knitter operator</h4>
  <p>Oradea, Romania</p>
  <p><a href="https://anabel-knitwear.com/contact">Apply now</a></p>
</div>
"""
SAMPLE_HTML = "<html><body><h2>Who We Are</h2><h4>Not a job title</h4>" + SAMPLE_OPENINGS + "</body></html>"


def _old_build_job_url(title):
    """The URL builder that ran in production before the migration (index.py).

    Kept here as the reference: every job URL already in the index must stay identical,
    or the migration would publish each opening twice.
    """
    normalized = unicodedata.normalize("NFKD", title or "")
    ascii_title = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
    return f"{PREFIX}#{slug or 'job'}"


@pytest.mark.parametrize("title", [
    "Linking Operator", "Knitter operator", "Operator Tricotaje", "Sef de schimb",
    "Șef de producție", "Țesător / Operator", "Inginer Mecanic (Mentenanță)",
    "Muncitor necalificat - Oradea", "Coordonator Calitate & Aprovizionare", "", "!!!",
])
def test_opening_url_matches_the_url_production_used_before(title):
    assert opening_url(PREFIX, title) == _old_build_job_url(title)


def test_parses_the_openings_section_only():
    jobs = find_openings(SAMPLE_HTML, MARKER, PREFIX, DEFAULT)
    assert [j["title"] for j in jobs] == ["Linking Operator", "Knitter operator"]
    assert jobs[0]["url"] == PREFIX + "#linking-operator"
    assert jobs[0]["location"] == DEFAULT


def test_city_comes_from_the_card_text():
    html = "<h2>Current openings</h2><h4>Operator</h4><p>Arad, Romania</p>"
    assert find_openings(html, MARKER, PREFIX, DEFAULT)[0]["location"] == ["Arad"]


def test_duplicate_titles_become_one_job():
    html = SAMPLE_OPENINGS + "<h4>Linking Operator</h4><p>Oradea, Romania</p>"
    assert len(find_openings(html, MARKER, PREFIX, DEFAULT)) == 2


@pytest.mark.parametrize("content", [None, "", "<h4>Operator</h4>", "<h2>Altceva</h2>"])
def test_unrecognised_page_is_none_not_empty(content):
    assert find_openings(content, MARKER, PREFIX, DEFAULT) is None


def test_layout_change_with_apply_buttons_but_no_titles_is_none():
    html = "<h2>Current openings</h2><div><a>Apply now</a></div>"
    assert find_openings(html, MARKER, PREFIX, DEFAULT) is None


def test_genuinely_empty_section_is_an_empty_list():
    assert find_openings("<h2>Current openings</h2><p>No openings at the moment.</p>",
                         MARKER, PREFIX, DEFAULT) == []


def _page(content):
    return [{"content": {"rendered": content}}]


def test_scrape_careers_returns_jobs_with_workmode_and_source():
    with requests_mock.Mocker() as m:
        m.get(cfg["sources"]["openingsApi"], json=_page(SAMPLE_HTML))
        jobs = main.scrape_careers()
    assert [j["title"] for j in jobs] == ["Linking Operator", "Knitter operator"]
    assert jobs[0]["workmode"] == "on-site" and jobs[0]["source"]


def test_scrape_careers_aborts_instead_of_returning_nothing_on_a_changed_page():
    with requests_mock.Mocker() as m:
        m.get(cfg["sources"]["openingsApi"], json=_page("<h2>Totally new design</h2>"))
        with pytest.raises(RuntimeError, match="no longer has a recognisable"):
            main.scrape_careers()


def test_scrape_careers_raises_on_api_error():
    with requests_mock.Mocker() as m:
        m.get(cfg["sources"]["openingsApi"], status_code=500)
        with pytest.raises(Exception):
            main.scrape_careers()


class TestLocationRule:
    """Remote -> empty location. On-site -> city from card, else company seat. Never 'România'."""

    PAGE = (
        "<p>Current openings</p>"
        "<h4>Operator</h4><p>Oradea, Romania</p>"
        "<h4>Contabil</h4><p>Program normal</p>"
        "<h4>Designer</h4><p>Remote position</p>"
    )

    def test_rule(self):
        from scraper.parse import find_openings
        jobs = {j["title"]: j for j in find_openings(self.PAGE, "current openings", "https://x/careers/", ["Oradea"])}
        assert jobs["Operator"]["location"] == ["Oradea"]
        assert jobs["Contabil"]["location"] == ["Oradea"]
        assert jobs["Designer"]["location"] == []
        assert jobs["Designer"]["workmode"] == "remote"

    def test_model_never_romania(self):
        from scraper.main import _to_job_model
        remote = _to_job_model({"url": "u", "title": "t", "location": [], "workmode": "remote"}, "1", "A")
        assert "location" not in remote
        junk = _to_job_model({"url": "u", "title": "t", "location": ["Nowhere"]}, "1", "A")
        assert "location" not in junk
