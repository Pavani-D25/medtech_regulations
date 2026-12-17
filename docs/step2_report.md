# Step 2 report: shared foundation

Date: 17 Dec 2026. No request was made to any government site in this step; everything ran locally.

## 1. What was built

| Part | Where | Notes |
|---|---|---|
| PostgreSQL server for this project | `D:\pgdata\medtech`, port 5433, localhost only | Your `initdb` folder. I set `port` and `listen_addresses`; the original config is kept as `postgresql.conf.orig`. Verified that port 5433 is owned by the postgres process started with `-D D:/pgdata/medtech`, and the server itself reports `data_directory = D:/pgdata/medtech`. `D:\regulatory_intelligence\data\pg` was never started, stopped or changed. |
| Start/stop/status scripts | `scripts/db_start.ps1`, `db_stop.ps1`, `db_status.ps1` (+ `_db_common.ps1`) | Hard-wired to `D:\pgdata\medtech`; they refuse any other folder. `db_status` proves which data folder answers on 5433. |
| Databases | `medtech_regulations`, `medtech_regulations_test` | Created through code; connection built with `sqlalchemy.URL.create` (any password characters work); printed URLs show `***`. |
| Settings | `.env` (git-ignored), `.env.example` | `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_TEST_NAME`, `DB_USER`, `DB_PASSWORD`, `DATA_DIR` (default `D:\Medtech_Documents`). |
| Schema + migration | `medtech/db/models.py`, `medtech/db/migrations/versions/0001_initial_schema.py` | 9 tables, see section 2. |
| HTTP client | `medtech/core/http.py` | Windows trust store (`truststore`), verification always on; 1–2 s pause per host; connect/read timeouts; retries with exponential backoff on 429/500/502/503/504 and connection errors/timeouts (Retry-After honoured, capped); robots.txt per host; neutral UA `MedTechRegCollector/0.1 (+regulatory document research)`; captcha/login page → `SourceBlocked` stops the source. |
| File store | `medtech/core/storage.py` | `DATA_DIR/files/aa/bb/<sha256>.<ext>`; temp file + fsync + `os.replace` (atomic); file-type sniffing from magic bytes. |
| Text | `medtech/core/text.py` | PyMuPDF page text; pages with fewer than 50 visible characters are `has_text=false, needs_ocr=true`. No OCR. |
| Number normaliser | `medtech/core/numbers.py` + `number_series` in the YAML | Every format from live_check_results §4, including line breaks; G.S.R. and S.O. separate; with and without "(E)" are different numbers. |
| Fact reader | `medtech/core/extract.py` + `facts`/`relations` in the YAML | Own number (first number after the `NOTIFICATION` anchor), notification date, draft/final, issuing body, short title, extra fields, relations with the proving sentence. |
| Pipeline | `medtech/core/pipeline.py` | list → new/changed? → download → type check → SHA-256 → atomic save → page text → facts → DB. Per-item commits; failures are retried next run; interrupted runs are closed as `interrupted`; relations waiting for a not-yet-collected document are resolved by later runs. |
| Scraper interface | `medtech/sources/base.py`; generic `medtech/sources/local.py` | `BaseSource.list_items()` / `fetch()`, `ListedItem`; scrapers are named in the YAML as `module:Class`. `medtech/sources/india/` is empty. |
| India config | `config/countries/india.yaml` | Number patterns, fact and relation patterns, politeness, and the 4 sources with step-1 findings as options (all `scraper: null`). |
| CLI | `python -m medtech init-db / run / import-folder / status` | `run` refuses sources without a scraper. |
| Tests | `tests/` | 57 tests; test database only (guarded). |
| Git | local repo, `.gitignore` | Ignores `.env`, `.venv/`, `samples/`, `data/`, `*.pdf`, logs. |

Structure changes from your proposal, and why:
- I added `medtech/core/extract.py`, so fact reading can be tested on plain text without the database.
- I added `medtech/sources/local.py`, a country-neutral folder import (for manual downloads and the samples).
- I added `medtech/config.py`, so settings and the password handling live in one place.

## 2. Database tables

Required columns are all present. Extra columns I added, and why:
- `document.number_display` (canonical printed form)
- `document.review_notes` (why something needs review)
- `source.scraper` (which class to run)
- `scrape_run.items_unchanged` / `files_new` / `documents_new` (needed for "second run adds 0")
- `file.original_name` / `source_url`
- `source_item.listing_hash` / `last_changed` / `last_file_id` / `download_attempts` / `last_run_id`
- `document_relation.evidence_document_id` / `evidence_file_id` / `ref_*`: the cited side can stay NULL until that document is collected, and is resolved later.

Uniqueness:
- `document`: partial unique index on (country, number_series, number, year) where number and year are not NULL.
- `file.sha256`: unique.
- `source_item`: (source, source_key).
- `document_relation`: (evidence document, type, ref series/number/year), `NULLS NOT DISTINCT`.

## 3. Test results

`.venv\Scripts\python -m pytest` → **57 passed** (about 15–19 s).

| File | Tests | What it proves |
|---|---|---|
| `test_numbers.py` | 32 | All 16 G.S.R. and 8 S.O. formats (incl. `G.S.R 409(E)`, `G.S.R. 666 (E)`, `G.S.R 810( E)`, `GSR1186(E)`, `GSR102E`, `GSR 43E`, `SO2612(E)`, `G.S.R. \n270(E)`, `G.S.R.\r\n 165(E)`); G.S.R. vs S.O. kept apart; "(E)" vs no "(E)" kept apart; no false positives ("ALSO 2", "ISO 13485:2016", lower case); finding several numbers in running text with the raw form kept. |
| `test_http.py` | 11 | Fake local server: 429 ×2 then 200 (3 hits); 503 then 200; 503 forever → error after 4 attempts; read timeout then success; no retry on 404; captcha page and password form → `SourceBlocked`; robots.txt `Disallow` refuses the URL without fetching it; missing robots.txt = allowed; ≥0.28 s pacing with a 0.3 s setting; TLS verify on with the trust-store adapter; no "@" in the UA. |
| `test_testland.py` | 6 | Made-up country "Testland" (YAML + scraper class only): first run `partial` with 5 found, 3 documents, 2 failures (an HTML page instead of a PDF, and a 503); second run 0 new files/documents, unchanged items not re-downloaded, failed items retried; third run, after the site is "fixed", both failures succeed; a changed file at the same URL with `--refetch` gives a 2nd file on the same document, old file kept on disk; relation resolved although the citing document was listed first; captcha stops the source (`blocked`) and nothing after it is fetched; a killed run (`KeyboardInterrupt`) leaves `running`/`pending`, and the next run marks it `interrupted` and finishes the item; a listing number that disagrees with the file → file wins, listing kept in `extra`, `needs_review`; a document with no number and no date is stored with NULLs; no country-specific words in the shared code. |
| `test_india_samples.py` | 5 | `samples/egazette`: 743(E) and 744(E) → 14 Aug 2026, final, MoHFW, correct short titles; 269(E) and 270(E) → drafts, 10 Apr 2026; relations **270(E) → 743(E)** and **269(E) → 744(E)** (`finalised_as`) with the sentence "Whereas a draft of certain rules … vide number G.S.R. 270(E), dated the 10th April, 2026 …"; second load adds 0 rows to every table except `scrape_run`; G.S.R. 270(E) of **2012** (generated PDF) and of **2026** stay two documents, and 743(E) links to the 2026 one; all step-1 samples (incl. the 279-page list) load, 90 pages flagged needs_ocr, and the CDSCO and e-Gazette copies of 743(E) (identical bytes) are one file and one document. |
| `test_storage.py` | 3 | Content-addressed and idempotent; a crash during the rename leaves neither a final nor a temp file; type sniffing. |

Problems found and fixed while testing:
- **Shared-code wording:** the guard test caught example strings mentioning India ("G.S.R.") in shared-code comments. I replaced them with neutral examples.
- **Duplicate sample copies:** two identical copies of the 743(E) PDF under different names made the local-folder source flip the item between "changed" states on every run. Identical content is now one item that lists all of its file names. A regression check was added.

## 4. Row counts

Main database `medtech_regulations` (after `init-db`; no documents yet, since there are no scrapers):

| country | source | scrape_run | source_item | document | file | document_file | file_page | document_relation |
|---|---|---|---|---|---|---|---|---|
| 1 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Test database `medtech_regulations_test`, after loading every PDF in `samples/` twice (a demonstration of the
pipeline; the next test run empties it again):

| country | source | scrape_run | source_item | document | file | document_file | file_page | document_relation |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 2 | 10 | 10 | 10 | 10 | 405 | 2 |

- **Load 1:** 10 found, 10 new, 10 files, 10 documents.
- **Load 2:** 10 unchanged, 0 files, 0 documents.
- **The 10 documents:**
  - 6 with numbers: G.S.R. 743(E), 744(E), 269(E), 270(E), 409(E) (2023) and S.O. 6380(E) (2026).
  - 4 without official numbers: the alert, the news note, the software guidance and the classification list.
- **Pages needing OCR:** 98 of 405 (90 in the classification list, 7 in the alert PDF, 1 in the guidance PDF).
- **The 5th source row** is the generic `local_import`.

## 5. Not done, not tested, or worth knowing

- **No live sites:** no scraper was run against a live site (by instruction). The trust-store TLS path is only checked by configuration in tests; step 1 showed it works against egazette.gov.in.
- **Two runs of the same source at once** are not locked against each other. That is fine with one scheduler; a database advisory lock is worth adding in step 3 if runs can overlap.
- **Non-PDF files** (zip, doc, docx) are stored with their type, but no text is extracted (`text_status = not_extracted`).
- **No OCR** (out of scope): image-only pages are only flagged.
- **Hindi text** is stored as PyMuPDF extracts it; its quality was not checked.
- **Double-encoded characters** in CDSCO titles (`â€‹`, step 1) are not cleaned yet. That belongs in the CDSCO scraper (step 3).
- **Comment deadline and effective date** stay NULL for India: the texts give relative periods ("thirty days", "six months from the date of this notification"), not dates. The draft's comment period is kept in `extra.comment_period_days`.
- **Documents without a number** get no `doc_type` when imported through `local_import` (that source has no `default_doc_type`). Real scrapers will set one through their YAML entry.
- **Fallbacks:** if a file has no readable number, the listing number is used with `needs_review`. If it has no date, the year comes from the listing dates, also with `needs_review`.
- **Untested:** Alembic downgrade; a disk-full condition; very large Retry-After values (capped at `backoff_max`).
- **Restart after reboot:** the PostgreSQL server does not start by itself; use `scripts\db_start.ps1`.
- **Stale file in the old project:** `D:\regulatory_intelligence\data\pg\postmaster.pid` (dated 16 Dec 23:20) predates this work. I left it alone.
- **Email check:** no project file contains your email address. The git commit uses the author identity from your global git config, as any commit on this machine does.
