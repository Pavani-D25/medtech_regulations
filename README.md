# MedTech regulation collector

Collects official medical-device regulatory documents per country and stores the originals, their page text and
basic facts (number, dates, draft or final) in PostgreSQL. India is the first country. This phase is scraping and
storage only: no AI, no OCR, no dashboard.

The shared pipeline and the database schema are country-neutral. **A new country needs only a YAML file in
`config/countries/` and scraper classes in `medtech/sources/<country>/`.**

## Layout

```
config/countries/india.yaml   India: number patterns, date/draft/title patterns, relations, sources, politeness
medtech/config.py             settings from .env, country config loader
medtech/core/http.py          polite HTTP client (OS trust store, pacing, retries, robots.txt, captcha stop)
medtech/core/storage.py       content-addressed file store under DATA_DIR, atomic writes, file-type sniffing
medtech/core/text.py          page text with PyMuPDF; image-only pages flagged needs_ocr
medtech/core/numbers.py       official-number normaliser (patterns from the country config)
medtech/core/extract.py       number, dates, draft status, issuing body, title, relations from text
                              (one result per notification when a file holds several)
medtech/core/relevance.py     in_scope / needs_review / out_of_scope from the file text (keywords in the YAML)
medtech/core/checkpoints.py   which listing windows were read completely (resume an interrupted backfill)
medtech/core/pipeline.py      list -> new/changed? -> download -> type check -> SHA-256 -> save -> text -> facts -> DB
medtech/db/models.py          SQLAlchemy models;  medtech/db/migrations/  Alembic migrations
medtech/sources/base.py       the interface every scraper follows (BaseSource, ListedItem)
medtech/sources/local.py      generic "import a local folder" source (any country)
medtech/sources/india/egazette.py          e-Gazette scraper (windows, paging, PDF download)
medtech/sources/india/egazette_session.py  e-Gazette ASP.NET search flow and page classification
medtech/cli.py                command line (python -m medtech ...)
scripts/db_*.ps1              start / stop / status of this project's PostgreSQL server
checks/live_check.py          step-1 live checks (kept for reference)
checks/step3_report_data.py   read-only figures for the step-3 report; checks/inspect_db.py ad-hoc queries
tests/                        pytest suite (uses the separate test database only)
```

Differences from the suggested structure: `medtech/core/extract.py` was added (fact reading is separate from the
pipeline so it can be tested on text alone), `medtech/sources/local.py` imports manual downloads for any country,
and `medtech/config.py` holds settings in one place.

## Setup (Windows)

1. Python 3.12 virtual environment (already in `.venv`):
   `.venv\Scripts\python -m pip install -r requirements.txt`
2. PostgreSQL. This project has its **own** server: PostgreSQL 16 binaries in `D:\pgsql\Library\bin`, data
   folder `D:\pgdata\medtech`, port **5433**, localhost only, log `D:\pgdata\medtech_logs\postgres.log`.
   It does **not** start by itself after a reboot:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\db_start.ps1    # start (does nothing if already running)
   powershell -ExecutionPolicy Bypass -File scripts\db_status.ps1   # running? which data folder answers on 5433?
   powershell -ExecutionPolicy Bypass -File scripts\db_stop.ps1     # clean stop ("fast" mode)
   ```
   The scripts only ever act on `D:\pgdata\medtech` and refuse to run on anything else. They never touch
   `D:\regulatory_intelligence` or its database.
3. Settings: copy `.env.example` to `.env` (already done) and type the password into `DB_PASSWORD`. `.env` is
   git-ignored. The password is used only to build the connection (special characters are fine) and is never
   printed or logged.

   | Variable | Default | Meaning |
   |---|---|---|
   | DB_HOST / DB_PORT | localhost / 5433 | server |
   | DB_NAME | medtech_regulations | main database |
   | DB_TEST_NAME | medtech_regulations_test | used by the tests, and only by them |
   | DB_USER / DB_PASSWORD | postgres / (you) | login |
   | DATA_DIR | D:\Medtech_Documents | where downloaded files are stored (outside the code) |

4. Create the database and tables: `.venv\Scripts\python -m medtech init-db`

## Commands

```powershell
.venv\Scripts\python -m medtech init-db                      # create DB if missing, migrate, load country configs
.venv\Scripts\python -m medtech init-db --test               # same for the test database
.venv\Scripts\python -m medtech run --country india --source egazette          # run one source
.venv\Scripts\python -m medtech run --country india --source egazette --refetch # re-download everything
.venv\Scripts\python -m medtech import-folder --country india --path samples    # load local files
.venv\Scripts\python -m medtech reprocess --country india --source egazette   # re-read stored files with the
                                                             # current rules (after changing india.yaml); no download
.venv\Scripts\python -m medtech status [--country india]     # last run and item counts per source
.venv\Scripts\python -m pytest                               # tests (test database only)
```

`run` refuses sources whose `scraper` is `null` in the YAML. In India only `egazette` has a scraper so far.

### e-Gazette of India (`--source egazette`)

```powershell
# backfill (default): monthly windows from options.start_date (2017-01-01) to today
.venv\Scripts\python -m medtech run --country india --source egazette
.venv\Scripts\python -m medtech run --country india --source egazette --from 2025-01-01 --to 2025-12-31
# daily: re-check the last 45 days (items appear online days after their issue date); run once a day
.venv\Scripts\python -m medtech run --country india --source egazette --daily
# options: --force (re-read finished windows), --search mohfw_3i (one configured search), --refetch
```

- Searches are a list in `config/countries/india.yaml` (`egazette.options.searches`): category + ministry +
  Part & Section, using the site's dropdown values. Today: Ministry of Health and Family Welfare, Part II Sec 3(i)
  and 3(ii). To add a ministry or part, add an entry; no code change.
- The site's date filter uses the **issue date**.
- Every page of a window is read, and the rows read must equal the site's "Total No. of Gazettes". A site error,
  validation message or lost session is retried with a fresh session (3 tries) and then recorded as a **failed**
  window, never as an empty one. Windows live in the `source_window` table. A window counts as finished once it has
  been read completely at least 45 days after it ended, so an interrupted backfill resumes and recent months are
  re-read.
- PDFs come from `WriteReadData/<year>/<id>.pdf`; older rows show `NOT available ( id )` instead of a
  `CG-DL-E-…` id. If that URL fails, the row's own download button is used (it leads to `ViewPDF.aspx`).
- **Every** listed item is downloaded. Whether it is about medical devices is decided from the PDF text
  (`document.relevance`: `in_scope` / `needs_review` / `out_of_scope`, with the deciding sentence in
  `relevance_evidence`; keywords in `india.yaml` → `relevance`). Nothing is deleted.
- A PDF that holds several notifications gives one document per notification. If the file shows more
  "NOTIFICATION" headings than notifications read, its documents are marked `needs_review`.
- One run per source at a time (PostgreSQL advisory lock); a second run reports `locked` and does nothing.
- `status` shows relevance counts, windows per status, and any numbers that differ only by "(E)" in the same year.

### CDSCO (`--source cdsco_hub`, `--source cdsco_gazette`)

```powershell
.venv\Scripts\python -m medtech run --country india --source cdsco_hub      # device hub: 4 tabs + side lists
.venv\Scripts\python -m medtech run --country india --source cdsco_gazette  # Gazette Notifications page (all years)
.venv\Scripts\python -m medtech run --country india --source cdsco_hub --limit 5   # first 5 rows per section only
```

- One GET reads a whole listing (all rows are in the page). Each row's link goes to a small download page whose
  `<iframe>` is the real file; `cdsco.gov.in` and `www.cdsco.gov.in` are treated as one host.
- PDFs, Word, Excel, PowerPoint and zip files are stored; text is read from PDFs only (`text_status = not_extracted`
  for the others). Scanned pages are flagged `needs_ocr`.
- Titles are kept exactly as listed (`source_item.raw_title`) with a repaired copy in `title_clean`. CDSCO titles can be
  wrong, so the number, date and subject come from the file text.
- Only a number that starts a notice (`G.S.R. 102(E).—`) counts as the document's own; a circular that cites a rule
  never merges into it. A gazette copy already collected from the e-Gazette attaches to the same document (number +
  notification date). A CDSCO release date is kept as a listing date only, never as the notification date.
- Types (`notice`, `circular`, `order`, `guidance`, `faq`, `alert`, `classification_list`, `form`, `other`) and draft
  status come from rules in `india.yaml` (`doc_type_rules`, `draft_rules`); no match gives `other` + `needs_review`.

### Fixing data after a rule change, and manual links

- `reprocess --country india --source <key>` re-reads stored files with the current rules (no download).
- `link --country india --from "S.O. 877(E)" --from-date 2021-12-23 --to "G.S.R. 918(E)" --to-date 2021-12-31
  --note "..."` adds a relation confirmed by a person (`origin = manual`); text-derived relations are never changed.
- Number years follow the gazette **issue** date (`number_year_basis` in `india.yaml`); citations are matched on
  number + cited date. See `docs/corrections.md` for errors found in the original research files.

## How the pipeline behaves

- **New or changed?** Each listing row is a `source_item` keyed by (source, source_key). Unchanged rows whose
  file was already downloaded are skipped. New, changed, pending and previously failed rows are downloaded.
  `--refetch` downloads everything again, to catch a file replaced at the same URL.
- **Download checks:** the bytes must really be the expected type (e.g. a PDF, not an HTML error page). A captcha
  or login page stops that source at once; nothing is bypassed.
- **Storage:** files go to `DATA_DIR/files/<aa>/<bb>/<sha256>.<ext>` through a temp file and an atomic rename.
  The same content is stored once. A changed file at the same URL becomes a second file of the same document; the
  old one is kept. Nothing is ever deleted.
- **Facts:** the number and date come from the file text. If the listing disagrees, both are kept and the document
  is marked `needs_review`. Unknown values stay NULL.
- **Identity:** a document is unique by country + number series + number + year, so G.S.R. 270(E) of 2012 and of
  2026 are two documents. Documents without an official number are allowed.
- **Relations** (e.g. draft → final) are read from the text with the sentence that proves them. If the cited
  document is not collected yet, the link waits and is filled in by a later run.
- **Robustness:** each item is committed on its own, so one failure never stops the rest. A killed run is marked
  `interrupted` on the next run and its unfinished items are picked up again.

## How to add a country

1. Create `config/countries/<name>.yaml` (copy `india.yaml` as a template):
   - `code`, `name`, optional `http` politeness settings;
   - `number_series`: one entry per official number type, with regex `patterns` that capture `(?P<num>)` and
     optionally `(?P<suffix>)`, a `display` format and an optional `doc_type`;
   - `facts`: regexes for the notification date (`day`/`month`/`year` groups), draft and final markers, issuing
     body, title, and any `extra` country-only fields (stored in `document.extra`);
   - `relations`: regexes that cite another document (`ref` group, optional `ref_year`), with `type` and
     `ref_side`;
   - `sources`: one entry per website with `key`, `name`, `base_url`, `scraper: medtech.sources.<name>.<module>:<Class>`
     and free-form `options`.
2. Write each scraper as a subclass of `medtech.sources.base.BaseSource`. Implement `list_items()`, which yields
   `ListedItem` rows exactly as the site shows them. Override `fetch()` only for multi-step downloads. Use
   `self.http` (the shared polite client) for every request.
3. Run `python -m medtech init-db` to register the country and its sources, then
   `python -m medtech run --country <name> --source <key>`.

Nothing in `medtech/core`, `medtech/db` or the schema changes. `tests/test_testland.py` proves this with a
made-up country (`tests/fixtures/countries/testland.yaml` + `tests/testland_source.py`). A test also fails if
country-specific words appear in the shared code.

## Rules this project follows

Official public pages only; no logins; captchas are never solved or bypassed; robots.txt is respected; 1–2 s
between requests per site; timeouts and retries with backoff; TLS verification always on (Windows trust store via
`truststore`); a neutral User-Agent with no personal details.
