# Robots

The scraper uses `User-Agent: job_seeker_ro_spider` and only requests public
pages and APIs from:

- `https://anabel-knitwear.com` (careers page + WordPress REST API)
- `https://mediere.anofm.ro`
- `https://api.peviitor.ro`
- `https://demoanaf.ro`, `https://cuiscan.ro`, `https://www.cuifirma.ro`

Rate: one careers-page request per run + per-job HEAD/content checks only when validating.
No aggressive crawling; respect `robots.txt` when present.
