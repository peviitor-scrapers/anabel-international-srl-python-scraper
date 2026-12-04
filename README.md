[![Oportunitati si Cariere](https://github.com/peviitor-scrapers/anabel-international-srl-python-scraper/actions/workflows/job-seeker-ro-spider.yml/badge.svg)](https://github.com/peviitor-scrapers/anabel-international-srl-python-scraper/actions/workflows/job-seeker-ro-spider.yml)
[![Automation Tests](https://github.com/peviitor-scrapers/anabel-international-srl-python-scraper/actions/workflows/automation-testing.yml/badge.svg)](https://github.com/peviitor-scrapers/anabel-international-srl-python-scraper/actions/workflows/automation-testing.yml)
[![Version](https://img.shields.io/badge/version-1.0.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Website](https://img.shields.io/website?url=https%3A%2F%2Fpeviitor.ro&label=peviitor.ro)](https://peviitor.ro)
[![API](https://img.shields.io/website?url=https%3A%2F%2Fapi.peviitor.ro%2F&label=api.peviitor.ro)](https://api.peviitor.ro/)
[![GitHub Pages](https://img.shields.io/github/deployments/peviitor-scrapers/anabel-international-srl-python-scraper/github-pages?label=GitHub%20Pages)](https://peviitor-scrapers.github.io/anabel-international-srl-python-scraper/)

# job_seeker_ro_spider - ANABEL International Scraper

**job_seeker_ro_spider** - a scraper for ANABEL International jobs in Romania. It collects the openings published on the [ANABEL International careers page](https://anabel-knitwear.com/careers/) and publishes them to [peviitor.ro](https://peviitor.ro) through the Peviitor API.

> **Derived scraper.** This repository follows the Python scraper template used across the peviitor.ro ecosystem.

## Overview

The project automates the daily collection of ANABEL International jobs in Romania, keeping the peviitor.ro board up to date with the latest career opportunities.

## Features

- Extracts the current openings from the ANABEL careers page (`Current openings` section, WordPress REST API)
- Creates a stable per-opening URL on the careers page (`#job-slug`)
- Additional ANOFM jobs via CIF
- Validates the company via ANAF (CUI, active/inactive status) with CUIScan fallback
- **ANAF cache** - does not hit the APIs on every scrape
- **Stale cache / config fallback** when ANAF is unavailable
- Rejects jobs whose URL is outside the source, whose title is empty, or whose date is older than 180 days
- Deletes stale jobs (present in Peviitor but no longer on the page), scoped to this scraper's careers-page URLs only
- Stores to the Peviitor API (job core + company core)
- Generates `docs/jobs.md` automatically - accessible on GitHub Pages
- **Company identity in a single file** (`scraper/config/company.json`)
- GitHub Actions: daily scrape + automated testing (unit, integration, e2e, consistency)
- Identifies itself through the User-Agent: `job_seeker_ro_spider`

## License

Copyright (c) 2026 peviitor-scrapers

Licensed under the [MIT License](LICENSE).

## Managed By

This project is managed by [ASOCIATIA OPORTUNITATI SI CARIERE](https://oportunitatisicariere.ro) and used as a web scraper for the [peviitor.ro](https://peviitor.ro) job board project.

## Disclaimer

This scraper is designed for educational purposes and legitimate job data aggregation for the Romanian job market.
