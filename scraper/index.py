"""
ANABEL International SRL careers scraper.

Reads the "Current openings" section of https://anabel-knitwear.com/careers/
through the public WordPress REST API, validates the company via ANAF, and
publishes jobs/company data to peviitor.ro through the v1 API
(api.peviitor.ro/v1) - no direct Solr access.
"""

import datetime
import html
import json
import pathlib
import re
import sys
import time
import unicodedata

import requests

from .anaf import search_anofm
from .api import delete_job_by_url, delete_jobs_by_cif, query_solr, upsert_company, upsert_jobs
from .company import validate_and_get_company
from .config import company_config, scraper_config
from .markdown_generator import generate_jobs_markdown

TIMEOUT = 10
HEADERS = {"User-Agent": "job_seeker_ro_spider"}

COMPANY_CIF = company_config["id"]
API_BASE = scraper_config["apiBase"]
API_PATH = scraper_config["apiPath"]
CAREERS_URL = scraper_config["careersUrl"]
JOB_DETAILS_PREFIX = scraper_config["jobDetailsPrefix"]
MAX_AGE_DAYS = int(scraper_config["maxAgeDays"])
DEFAULT_LOCATION = list(company_config["location"])

ANOFM_JOB_PREFIX = "https://mediere.anofm.ro/app/module/mediere/job/"
ALLOWED_PREFIXES = (JOB_DETAILS_PREFIX, ANOFM_JOB_PREFIX)

COMPANY_NAME = None

_OPENINGS_MARKER = "current openings"
_H4_RE = re.compile(r"<h4\b[^>]*>(.*?)</h4>", re.S | re.I)
_ROMANIAN_CITY_RE = re.compile(
    r"([A-Za-z\u0102\u00c2\u00ce\u0218\u021a\u0103\u00e2\u00ee\u0219\u021b][\w\u0102\u00c2\u00ce\u0218\u021a\u0103\u00e2\u00ee\u0219\u021b.\- ]+),\s*Romania",
    re.I,
)


def _utcnow():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_api_url():
    """Builds the WordPress pages endpoint for the careers page."""
    return f"{API_BASE}{API_PATH}"


def build_job_url(title):
    """Builds a stable per-opening URL on the careers page."""
    normalized = unicodedata.normalize("NFKD", title or "")
    ascii_title = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
    return f"{JOB_DETAILS_PREFIX}#{slug or 'job'}"


def clean(fragment):
    """Collapses an HTML fragment to plain text."""
    return html.unescape(" ".join(re.sub(r"<[^>]+>", " ", fragment).split())).strip()


def fetch_page():
    """Fetches the careers page object from the WordPress REST API."""
    url = build_api_url()
    res = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    if res.status_code != 200:
        raise RuntimeError(f"Careers API error: {res.status_code} for {url}")
    pages = res.json()
    if not isinstance(pages, list) or not pages:
        raise RuntimeError(f"Careers API returned no page for {url}")
    return pages[0]


def find_jobs(content):
    """Parses the openings cards. Returns None when the page is unrecognised.

    Returning None (instead of an empty list) prevents a layout change from
    being mistaken for "no open jobs", which would delete every published job.
    """
    if not content:
        return None
    head = content.lower().find(_OPENINGS_MARKER)
    if head < 0:
        return None

    section = content[head:]
    jobs = []
    seen = set()
    matches = list(_H4_RE.finditer(section))
    for index, match in enumerate(matches):
        title = clean(match.group(1))
        if not title:
            continue
        url = build_job_url(title)
        if url in seen:
            continue
        seen.add(url)

        end = matches[index + 1].start() if index + 1 < len(matches) else len(section)
        card_text = clean(section[match.end():end])
        location = list(DEFAULT_LOCATION)
        city = _ROMANIAN_CITY_RE.search(card_text)
        if city:
            location = [city.group(1).strip()]

        jobs.append({"url": url, "title": title, "location": location})

    if not jobs and "apply now" in section.lower():
        return None
    return jobs


def map_to_job_model(raw_job, cif, company_name=None, scraped_at=None):
    """Maps a raw job dict to the standardized peviitor job model."""
    job = {
        "url": raw_job["url"],
        "title": raw_job["title"],
        "company": company_name or COMPANY_NAME,
        "cif": cif,
        "date": scraped_at or _utcnow(),
        "status": "scraped",
    }
    if raw_job.get("location"):
        job["location"] = raw_job["location"]
    job["workmode"] = raw_job.get("workmode") or "on-site"
    if raw_job.get("tags"):
        job["tags"] = raw_job["tags"]
    return job


def _parse_date(value):
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def is_valid_job(job, now=None):
    """Checks source URL, title and 180-day freshness before any upload."""
    url = (job.get("url") or "").strip()
    if not url.startswith(ALLOWED_PREFIXES):
        return False
    if not (job.get("title") or "").strip():
        return False
    date = _parse_date(job.get("date") or "")
    if date is None:
        return False
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return (now - date).days <= MAX_AGE_DAYS


def scrape_all_listings(page=None):
    """Fetches and parses all current openings."""
    page = page or fetch_page()
    content = (page.get("content") or {}).get("rendered") or ""
    jobs = find_jobs(content)
    if jobs is None:
        raise RuntimeError(
            "ANABEL careers page no longer has a recognisable 'Current openings' "
            "section; aborting without uploading or deleting anything."
        )
    return jobs


def _merge_jobs(raw_jobs, extra_jobs):
    known = {job["url"] for job in raw_jobs}
    for job in extra_jobs:
        if job.get("url") and job["url"] not in known:
            raw_jobs.append(job)
            known.add(job["url"])
    return raw_jobs


def main(root=None):
    test_only_one_page = "--test" in sys.argv
    root = root or pathlib.Path(__file__).resolve().parents[1]
    scraped_at = _utcnow()

    print("=== Step 1: Get existing jobs from SOLR ===")
    existing_result = query_solr(COMPANY_CIF)
    existing_count = existing_result["numFound"]
    existing_urls = {
        doc.get("url")
        for doc in existing_result["docs"]
        if doc.get("url") and doc["url"].startswith(JOB_DETAILS_PREFIX)
    }
    print(f"Found {existing_count} existing jobs in SOLR ({len(existing_urls)} from this page)")

    print("=== Step 2: Validate company via ANAF ===")
    validated = validate_and_get_company()
    global COMPANY_NAME
    COMPANY_NAME = validated["company"]
    if validated["status"] == "inactive":
        print("Company is INACTIVE - deleting jobs and skipping scrape.")
        try:
            delete_jobs_by_cif(validated["cif"])
            print(f"Deleted all jobs for CIF {validated['cif']}")
        except Exception as del_err:
            print(f"Failed to delete jobs for CIF {validated['cif']}: {del_err}")
        return

    try:
        upsert_company({
            "id": validated["cif"],
            "company": validated["company"],
            "brand": company_config.get("brand"),
            "status": "activ",
            "location": DEFAULT_LOCATION,
            "website": company_config.get("website"),
            "career": company_config.get("career"),
            "scraperFile": company_config.get("scraperFile"),
            "lastScraped": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
        })
    except Exception as err:
        print(f"Note: Could not upsert company: {err}")

    page = fetch_page()
    raw_jobs = scrape_all_listings(page)
    scraped_count = len(raw_jobs)
    print(f"Jobs scraped from the ANABEL careers page: {scraped_count}")

    if not test_only_one_page:
        anofm_jobs = search_anofm(validated["cif"])
        _merge_jobs(raw_jobs, anofm_jobs)
        print(f"Jobs added from ANOFM: {len(raw_jobs) - scraped_count}")

    jobs = [map_to_job_model(job, validated["cif"], scraped_at=scraped_at) for job in raw_jobs]
    valid_jobs = [job for job in jobs if is_valid_job(job)]
    rejected = len(jobs) - len(valid_jobs)
    if rejected:
        print(f"Rejected {rejected} job(s) before upload (source/title/date check)")

    if jobs and not valid_jobs:
        print("No valid jobs - nothing uploaded and nothing deleted.")
        return

    payload = {
        "source": scraper_config.get("source") or "anabel-knitwear.com",
        "scrapedAt": scraped_at,
        "company": COMPANY_NAME,
        "cif": validated["cif"],
        "jobs": valid_jobs,
    }

    jobs_path = root / "scraper" / "jobs.json"
    jobs_path.parent.mkdir(parents=True, exist_ok=True)
    jobs_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved scraper/jobs.json")

    company_data = {
        "id": validated["cif"],
        "company": COMPANY_NAME,
        "brand": company_config.get("brand"),
        "status": "activ",
        "location": DEFAULT_LOCATION,
        "website": company_config.get("website"),
        "career": company_config.get("career"),
        "lastScraped": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
    }
    markdown = generate_jobs_markdown(company_data, valid_jobs)
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs" / "jobs.md").write_text(markdown, encoding="utf-8")
    print("Saved docs/jobs.md")

    src_company = pathlib.Path(__file__).resolve().parent / "config" / "company.json"
    (root / "docs" / "company.json").write_text(src_company.read_text(encoding="utf-8"), encoding="utf-8")
    print("Copied scraper/config/company.json -> docs/company.json")

    print("\n=== Step 4: Upsert jobs to SOLR ===")
    if valid_jobs:
        upsert_jobs(valid_jobs)
    else:
        print("No open jobs - nothing uploaded.")

    scraped_urls = {job["url"] for job in valid_jobs}
    stale_urls = [url for url in existing_urls if url not in scraped_urls]

    if stale_urls:
        print(f"\n=== Step 4.5: Delete {len(stale_urls)} stale job(s) ===")
        deleted_count = 0
        for url in stale_urls:
            try:
                print(f"  Deleting: {url}")
                delete_job_by_url(url)
                deleted_count += 1
            except Exception as del_err:
                print(f"  Failed to delete: {url} - {del_err}")
        print(f"Deleted {deleted_count}/{len(stale_urls)} stale job(s)")
    else:
        print("\nNo stale jobs to delete")

    print("\n=== Step 5: Summary ===")
    time.sleep(2)
    final_result = query_solr(COMPANY_CIF)
    print("\n=== SUMMARY ===")
    print(f"Jobs existing in SOLR before scrape: {existing_count}")
    print(f"Jobs scraped from the ANABEL careers page: {scraped_count}")
    print(f"Stale jobs attempted: {len(stale_urls)}")
    print(f"Jobs in SOLR after scrape: {final_result['numFound']}")
    print("====================")

    print("\n=== DONE ===")
    print("Scraper completed successfully!")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print("Scraper failed:", err)
        sys.exit(1)
