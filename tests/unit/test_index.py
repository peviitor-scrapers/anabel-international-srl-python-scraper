"""Unit tests for the ANABEL careers page parser."""

from scraper import index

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

SAMPLE_HTML = """
<html><body>
<h2>Who We Are</h2>
<h4>Not a job title</h4>
""" + SAMPLE_OPENINGS + """
</body></html>
"""


def test_build_api_url():
    assert index.build_api_url().startswith("https://anabel-knitwear.com/wp-json/")


def test_build_job_url_uses_stable_anchor():
    assert index.build_job_url("Linking Operator") == "https://anabel-knitwear.com/careers/#linking-operator"
    assert index.build_job_url("Knitter operator") == "https://anabel-knitwear.com/careers/#knitter-operator"


def test_build_job_url_handles_diacritics():
    assert index.build_job_url("Operator Tricotaje") == "https://anabel-knitwear.com/careers/#operator-tricotaje"


def test_find_jobs_parses_openings_section_only():
    jobs = index.find_jobs(SAMPLE_HTML)
    assert len(jobs) == 2
    assert jobs[0]["title"] == "Linking Operator"
    assert jobs[1]["title"] == "Knitter operator"
    assert jobs[0]["url"].endswith("#linking-operator")
    assert jobs[0]["location"] == ["Oradea"]


def test_find_jobs_deduplicates():
    jobs = index.find_jobs(SAMPLE_OPENINGS + SAMPLE_OPENINGS)
    assert len(jobs) == 2


def test_find_jobs_returns_none_without_marker():
    assert index.find_jobs("<html><body><h2>Careers</h2></body></html>") is None


def test_find_jobs_returns_none_on_layout_change():
    broken = "<h2>Current openings</h2><div>Apply now</div>"
    assert index.find_jobs(broken) is None


def test_find_jobs_returns_empty_for_genuinely_empty_page():
    assert index.find_jobs("<h2>Current openings</h2><p>No open positions.</p>") == []


def test_map_to_job_model_adds_company_and_status():
    raw = {"url": "https://anabel-knitwear.com/careers/#linking-operator",
           "title": "Linking Operator", "location": ["Oradea"]}
    index.COMPANY_NAME = "ANABEL INTERNATIONAL SRL"
    job = index.map_to_job_model(raw, "7024406", scraped_at="2026-12-04T00:00:00Z")
    assert job["company"] == "ANABEL INTERNATIONAL SRL"
    assert job["cif"] == "7024406"
    assert job["status"] == "scraped"
    assert job["location"] == ["Oradea"]
    assert job["workmode"] == "on-site"
    assert job["date"] == "2026-12-04T00:00:00Z"


def test_is_valid_job_accepts_current_opening():
    job = {"url": "https://anabel-knitwear.com/careers/#job", "title": "Operator",
           "date": "2026-12-04T00:00:00Z"}
    assert index.is_valid_job(job)


def test_is_valid_job_rejects_foreign_url():
    job = {"url": "https://ejobs.ro/job/1", "title": "Operator", "date": "2026-12-04T00:00:00Z"}
    assert not index.is_valid_job(job)


def test_is_valid_job_rejects_empty_title():
    job = {"url": "https://anabel-knitwear.com/careers/#job", "title": " ",
           "date": "2026-12-04T00:00:00Z"}
    assert not index.is_valid_job(job)


def test_is_valid_job_rejects_old_date():
    job = {"url": "https://anabel-knitwear.com/careers/#job", "title": "Operator",
           "date": "2025-01-01T00:00:00Z"}
    assert not index.is_valid_job(job)


def test_generate_jobs_markdown(tmp_path, company_config):
    jobs = [{"url": "https://anabel-knitwear.com/careers/#job", "title": "Linking Operator",
             "company": "ANABEL INTERNATIONAL SRL", "cif": "7024406",
             "location": ["Oradea"], "workmode": "on-site"}]
    md = index.generate_jobs_markdown(company_config, jobs)
    assert f"# {company_config['company']}" in md
    assert "## Jobs (1)" in md
    assert "Linking Operator" in md
    assert "](https://anabel-knitwear.com/careers/#job)" in md


def test_generate_jobs_markdown_empty():
    md = index.generate_jobs_markdown({}, [])
    assert "## Jobs (0)" in md
    assert "_No jobs found._" in md
