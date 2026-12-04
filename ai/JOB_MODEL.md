# Job Model

Standardized job document published to peviitor SOLR.

## Fields

| Field           | Required | Description                                                        |
|-----------------|----------|--------------------------------------------------------------------|
| `url`           | yes      | Canonical job URL (valid HTTP/HTTPS)                               |
| `title`         | yes      | Position title — max 200 chars, no HTML, trimmed whitespace        |
| `company`       | no       | Company name (UPPERCASE, diacritics allowed)                       |
| `cif`           | no       | Company CIF, as-is (8 digits, no zero-padding)                     |
| `location`      | no       | Array of Romanian cities (diacritics accepted)                     |
| `tags`          | no       | Lowercase keywords, max 20 entries, NO diacritics                  |
| `workmode`      | no       | `remote` / `on-site` / `hybrid`                                     |
| `date`          | no       | ISO 8601 (`YYYY-MM-DDThh:mm:ssZ`)                                   |
| `status`        | no       | `scraped`                                                           |
| `vdate`         | no       | Verification date (ISO)                                             |
| `expirationdate`| no       | Expiration date (ISO)                                               |
| `salary`        | no       | Salary info as string, e.g. `"5000-8000 RON"` (not an array)        |

## Status flow

`scraped` → (`tested` OR `verified`) → `published`

| Status    | Meaning                                                           |
|-----------|-------------------------------------------------------------------|
| scraped   | Newly scraped, not validated yet                                  |
| tested    | URL works, job exists but incomplete details                      |
| verified  | Fully scraped with all details                                    |
| published | Imported from jobs core                                           |

## Location rules

- The city is read from the opening card (`City, Romania`), e.g. `Oradea`.
- If the card has no city, `scraper/config/company.json` `location` is used.

## Workmode rules

All ANABEL openings are on-site, so `workmode` is set to `on-site`.

## Freshness rules

Before upload, `is_valid_job` rejects:

- URLs outside the careers page or ANOFM prefixes,
- empty titles,
- dates older than `maxAgeDays` (180).

## Example

```json
{
  "url": "https://anabel-knitwear.com/careers/#linking-operator",
  "title": "Linking Operator",
  "company": "ANABEL INTERNATIONAL SRL",
  "cif": "7024406",
  "location": ["Oradea"],
  "workmode": "on-site",
  "date": "2026-12-04T00:00:00Z",
  "status": "scraped"
}
```
