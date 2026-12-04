# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] - 2026-12-04

### Added
- Python scraper for the ANABEL INTERNATIONAL SRL careers page (`Current openings` section).
- Stable per-opening URLs on the careers page (`#job-slug`) and stale-job deletion scoped to that page.
- Publisher to peviitor v1 API: company upsert, job upload, stale-job delete.
- ANAF company validation with CUIScan fallback and cache.
- ANOFM job search as a supplementary source.
- Pre-upload validation: source URL, non-empty title and 180-day freshness.
- `validate_jobs.py` CLI for head/content URL validation.
- Unit, integration, e2e, and consistency tests.
- GitHub Actions workflows: `job-seeker-ro-spider`, `automation-testing`, deep-validate, recovery, template-sync.
- GitHub Pages (`docs/`) with generated `jobs.md` and `company.json`.
- AI documentation under `ai/`.
