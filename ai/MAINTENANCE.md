# MAINTENANCE

## Issue-driven maintenance

Before any work, check open issues and fix them:

```bash
gh issue list --repo peviitor-scrapers/anabel-international-srl-python-scraper --state open
```

Prioritize `critical` → `bug` → `enhancement` → `documentation`. For each
open issue: read it, investigate the root cause, apply the fix, run the
relevant tests, commit with the issue reference (e.g. `fix: resolve #20`),
push, then close the issue with a comment linking the commit.

If an issue cannot be resolved (external API down, page unreachable), add
a comment explaining the blocker, label it `wontfix`/`question` as
appropriate, and move on.

## Routine

- The scheduled `job-seeker-ro-spider.yml` workflow scrapes daily.
- If the scrape fails, check: careers page reachability, ANAF API status, API response.
- Validate job URLs periodically:

```bash
python3 -m scraper.validate_jobs 7024406 --mode content --dry-run
python3 -m scraper.validate_jobs 7024406 --mode content --delete
```

## Careers page structure changes

If `find_jobs` returns `None` or too few openings, inspect the page:

```bash
curl -s "https://anabel-knitwear.com/wp-json/wp/v2/pages?slug=careers"
```

Update the parser in `scraper/index.py` (`_OPENINGS_MARKER`, `_H4_RE`,
`_ROMANIAN_CITY_RE`) and the expected count in `tests/e2e/test_scraper.py`.
`find_jobs` returning `None` aborts the run before any upload or deletion.

## Company data changes

Edit `scraper/config/company.json` only. Run the scraper to regenerate
`docs/company.json`.

## ANAF outages

`get_company_from_anaf` tries cuiscan.ro first, then demoanaf.ro, then the
cache (`scraper/anaf_cache.json`). If all fail, the scraper errors clearly.
