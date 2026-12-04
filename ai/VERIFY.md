# VERIFY

How to verify the scraper works.

## Offline

```bash
python3 -m pytest tests/unit tests/consistency
```

Expect: all green, no network needed.

## Live — company

```bash
python3 -c "from scraper.anaf import get_company_from_anaf; print(get_company_from_anaf('7024406'))"
```

Expect: `denumire == "ANABEL INTERNATIONAL SRL"`, `cif == "7024406"`.

## Live — careers page

```bash
python3 -m pytest tests/e2e
```

Expect: `>= 1` opening parsed, unique URLs, titles present, location `Oradea`.

## Live — peviitor SOLR

```bash
curl "https://api.peviitor.ro/v1/scraper/jobs/?cif=7024406&rows=500"
```

Expect: `success: true`. Note the count includes any jobs published by other
peviitor scrapers under the same CIF; confirm the scraped ANABEL careers page
URLs are present.

## Full pipeline

```bash
python3 -m scraper.index
```

Then check:

- `scraper/jobs.json` exists and has jobs.
- `docs/jobs.md` regenerated with the job list.
- `docs/company.json` mirrors `scraper/config/company.json`.
- SOLR count matches the number of accepted openings.

## GitHub Pages

```bash
gh api repos/peviitor-scrapers/anabel-international-srl-python-scraper/pages --jq .html_url
curl -s -o /dev/null -w "%{http_code}\n" https://peviitor-scrapers.github.io/anabel-international-srl-python-scraper/
```

Expect: `https://peviitor-scrapers.github.io/anabel-international-srl-python-scraper/` and HTTP `200`.
The site is built from `docs/` on `main` (source: branch `main`, path `/docs`).

## GitHub Actions

For each workflow in `.github/workflows/`, run it from **Actions** → *Run workflow* (on `main`) and check all jobs are green:

| Workflow | Trigger | Ce verifici |
|----------|---------|-------------|
| `job-seeker-ro-spider.yml` | `workflow_dispatch` | Scraperul rulează → job-uri în API + `docs/jobs.md` generat |
| `automation-testing.yml` | `workflow_dispatch` | Toate testele + validare job-uri |

After a successful run, verify via API that the company jobs appear:

```bash
curl -s "https://api.peviitor.ro/v1/scraper/jobs/?cif=7024406&rows=500"
```

Check `docs/jobs.md` was regenerated and jobs are visible on https://peviitor.ro (CIF `7024406`).
