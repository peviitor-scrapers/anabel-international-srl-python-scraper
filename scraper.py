#!/usr/bin/env python3
"""Scraper pentru ANABEL INTERNATIONAL SRL (CIF 7024406) - peviitor.ro.

Sursa: https://anabel-knitwear.com/careers/ (WordPress / Avada).
Titlurile sunt H4 sub sectiunea "Current openings", urmate de locatie
(Oradea, Romania) si linkul "Apply now".
"""

import argparse
import html
import json
import re
import urllib.request
from datetime import datetime, timezone

CIF = "7024406"
COMPANY = "ANABEL INTERNATIONAL SRL"
PAGE = "https://anabel-knitwear.com/careers/"
API = "https://anabel-knitwear.com/wp-json/wp/v2/pages?slug=careers"
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "anabel-international-srl-python-scraper"
H4_RE = re.compile(r"<h4\b[^>]*>(.*?)</h4>", re.S | re.I)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(fragment):
    return html.unescape(" ".join(re.sub(r"<[^>]+>", " ", fragment).split())).strip()


def page_modified():
    try:
        pages = json.loads(fetch(API))
        return pages[0].get("modified") if pages else None
    except (ValueError, IndexError, OSError):
        return None


def find_jobs(content):
    head = content.lower().find("current openings")
    if head < 0:
        return []
    jobs, seen = [], set()
    for raw in H4_RE.findall(content[head:]):
        title = clean(raw)
        if not title or title in seen:
            continue
        seen.add(title)
        jobs.append({"title": title, "url": PAGE, "location": ["Oradea"]})
    return jobs


def build_job(job, scraped_at):
    return {
        "url": job["url"],
        "title": job["title"],
        "company": COMPANY,
        "cif": CIF,
        "location": ["Oradea"],
        "workmode": "on-site",
        "date": scraped_at,
        "status": "scraped",
    }

def upload(jobs):
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        UPLOAD_URL, data=body, method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def emit(jobs):
    print(json.dumps(jobs, indent=2, ensure_ascii=False))
    if args_upload:
        if jobs:
            print("Uploading...")
            print(upload(jobs))
        else:
            print("No jobs found - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--upload", action="store_true")
    global args_upload
    args_upload = parser.parse_args().upload
    scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    modified = page_modified()
    print(f"Sursa: {PAGE} (modificata: {modified})")
    content = json.loads(fetch(API))[0]["content"]["rendered"]
    jobs = find_jobs(content)
    print(f"Posturi gasite: {len(jobs)}")
    for job in jobs:
        print(f"  - {job['title']} | {job['url']}")
    emit([build_job(j, scraped_at) for j in jobs])


if __name__ == "__main__":
    main()
