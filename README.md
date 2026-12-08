# ANABEL INTERNATIONAL SRL - scraper peviitor.ro

[![Scrape](https://github.com/peviitor-scrapers/anabel-international-srl-python-scraper/actions/workflows/scrape.yml/badge.svg)](https://github.com/peviitor-scrapers/anabel-international-srl-python-scraper/actions/workflows/scrape.yml)

Scraper pentru joburile ANABEL INTERNATIONAL SRL (CIF `7024406`, Oradea), publicate pe
[anabel-knitwear.com/careers](https://anabel-knitwear.com/careers/). Joburile ajung pe
[peviitor.ro](https://peviitor.ro) prin API-ul `https://api.peviitor.ro/v1`.

Structura repo-ului urmeaza șablonul [Brewtality-3-16](https://github.com/peviitor-scrapers/Brewtality-3-16)
(`scraper-py`, layout `template`). Doar partea specifică sitului diferă de șablon.

## Cum funcționează

1. Citește pagina `careers` din API-ul WordPress (`/wp-json/wp/v2/pages?slug=careers`).
2. Ia titlurile (`<h4>`) din secțiunea „Current openings". Orașul vine din textul cardului
   (`<Oraș>, Romania`); dacă lipsește, se folosește Oradea (`defaultLocation`).
3. Fiecare job primește un URL stabil: `https://anabel-knitwear.com/careers/#<titlu-slug>`.
   Fragmentul face URL-ul unic pentru fiecare titlu, deoarece toate joburile sunt pe aceeași pagină.
4. Adaugă joburile publice ANOFM pentru același CIF și validează firma prin ANAF.
5. Trimite joburile prin `POST /v1/scraper/jobs/upload/`. Se captează doar titlul și linkul
   (și, dacă există, locația). Fără descrieri, CV-uri sau date personale (GDPR).

**Dacă pagina nu mai are secțiunea „Current openings"** (schimbare de design), scraperul se oprește
cu eroare. Nu urcă nimic și nu șterge nimic: o pagină nerecunoscută nu înseamnă „zero joburi".

## Quick start

```bash
pip install -e ".[dev]"
pytest -q                          # teste
python -m scraper.main --dry-run   # tot fluxul, fără scrieri în API
python -m scraper.main             # rulare reală (face și upload)
```

Rularea automată: `.github/workflows/scrape.yml` (zilnic, 06:00 UTC). La rulare manuală,
`dry_run` este implicit activat.

## Layout

| Fișier | Rol |
|---|---|
| `config/company.json` | identitatea firmei (CIF, nume, site, pagină de cariere) |
| `config/scraper.json` | sursele (`sources.openingsApi`), locația implicită, ștergerea joburilor dispărute |
| `scraper/parse.py` | `find_openings` și `opening_url` (parserul „Current openings") |
| `scraper/main.py` | `scrape_careers()` (citește pagina din API-ul WordPress) |
| `tests/test_openings.py` | teste pentru parser, inclusiv paritatea URL-urilor cu versiunea anterioară |

Restul fișierelor (`api.py`, `anaf.py`, `company.py`, `validate*.py`, workflow-uri, `ai/`, `docs/`)
vin din șablon și nu se modifică aici; se actualizează din Brewtality.

## Decizii păstrate din versiunea anterioară

- `staleJobDeletion: true`. Joburile care dispar de pe pagină sunt șterse din index. Șablonul are `false`
  implicit; aici rămâne `true`, pentru că parserul se oprește pe o pagină nerecunoscută.
- `defaultWorkmode: "on-site"` și `defaultLocation: ["Oradea"]` rămân ca înainte. Dacă regula este ca locația
  și modul de lucru să lipsească atunci când pagina nu le spune, se schimbă în `config/scraper.json`.

## License

MIT, vezi [LICENSE](LICENSE).
