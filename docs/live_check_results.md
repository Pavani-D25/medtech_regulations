# Live check results: India sources (step 1)

Run on 17 Dec 2026 from this laptop with `checks/live_check.py` (raw output: `checks/live_check_results.json`, samples: `samples/`).
User-Agent `MedTechRegCollector/0.1 (regulatory research; live check)`, 1–2 s between requests, timeouts, up to 3 tries, TLS verification on. No login, no captcha was met, nothing was bypassed.

## 1. Summary

| Source | Status | Evidence | Problems | Suggested method |
|---|---|---|---|---|
| **A. e-Gazette** (egazette.gov.in) | **READY** | G.S.R. 743(E) and 744(E) downloaded; PDF text reads "MINISTRY OF HEALTH AND FAMILY WELFARE … New Delhi, the 14th August, 2026 G.S.R. 743(E)" (and 744(E)). Draft 270(E) also found: it matches **743(E)**. `samples/egazette/` | TLS fails with Python's default certifi bundle (server sends an incomplete chain); works with the Windows trust store, still verified. Search postbacks need a `Referer` header, or they land on `error.aspx`. The listing "Issue Date" (19-Aug-2026) and "Publish Date" (21-Aug-2026) differ from the notification date in the PDF (14 Aug 2026). | Plain `requests` + BeautifulSoup through the ASP.NET postback flow (no browser): Home → `sgzt` → **Search by Gazette Category** → Extra Ordinary + Ministry of Health and Family Welfare (value 27) + Part II Sec 3(i) (value 8) / 3(ii) (value 9) + date range → parse `#gvGazetteList`, page with `Page$N` postbacks → PDF at `WriteReadData/<yyyy>/<n>.pdf` → take number and date from the PDF text, not the listing. |
| **B. CDSCO device hub** | **READY** | Hub page loaded; 4 tabs parsed; 1 PDF per tab downloaded and opened with PyMuPDF (12, 1, 92 and 3 pages, all with text). `samples/cdsco_hub/` | Only **4** sections live, not the 5 in docs/. Listing links point to `download_file_division.jsp?num_id=…`, which returns an HTML page with an `<iframe src>` to the real PDF (one extra hop). Hub takes about 9 s. The Alerts tab's newest item is May 2023 and its Gazette tab's newest is Jun 2023: these tabs are stale. | One GET of the hub page per day; parse `#tab1`–`#tab4`; key each row on tab + title + date + `num_id`; follow the iframe to the file; SHA-256; normalise host (`cdsco.gov.in` = `www.cdsco.gov.in`). |
| **C. CDSCO Gazette Notifications page** | **READY** | Page loaded (507 rows). Newest item: "2026.11.20 S.O. 6380(E)_Notification of Government Analysts for the Central Drugs Laboratory (CDL), Kasauli", 2026-Nov-20. **The live page is much newer than the June 2023 cached copy.** It lists 743(E), 744(E), 270(E) and 269(E). `samples/cdsco_gazette/` | Mixes drugs, cosmetics and devices. **CDSCO's titles and file names for drafts 269(E) and 270(E) are swapped** (the PDF contents are right). Number spelling is inconsistent, and some titles carry double-encoded characters from the server (`â€‹`). | Use as a fast cross-check and early signal, not as the source of record: parse the table, filter device items, then confirm number and subject from the PDF text or the e-Gazette copy. |
| **D. CDSCO classification list** (merged, 15 Oct 2025) | **READY** (with an OCR caveat) | 34.4 MB PDF, 279 pages downloaded. First 10 rows extracted from text (page 50) into `samples/cdsco_classification/first_10_rows.csv`. | **Mixed: real text and scans.** 189 pages have text; 90 are image-only. Most image-only pages are cover notices, but **pages 1–49 and 259–277 contain scanned device tables** (e.g. catheters Class C/D; software Class B), so those rows need OCR. The scanned old tables use a different column order. The hub listing dates this file 2025-Jan-01, but the PDF was created 15 Oct 2025. | PyMuPDF `find_tables()` on text pages (columns Sr. No / Medical Device Name / Intended Use / Risk Class); OCR for image-only table pages; store list edition and page number with every row; re-download only when size or hash changes. |

robots.txt: `egazette.gov.in`, `cdsco.gov.in` and `www.cdsco.gov.in` all return **404** (no robots.txt published), so no path is disallowed. Response times seen: e-Gazette 1.4–2.6 s per page; CDSCO hub 8.5–9 s; CDSCO Gazette page 0.7–9 s; merged PDF 11.7 s. No captcha or login form appeared on any page fetched.

### Answers to the specific questions

- **e-Gazette search by MoHFW / date / Part II Sec 3(i) and 3(ii):** yes, all three at once via "Search by Gazette Category". Aug 2026 gave 5 rows in 3(i) and 4 in 3(ii), all MoHFW and all in the requested part. "Search by Ministry" (month/year) gives the same 9 rows but has no part filter. Pages hold 15 rows; the page-2 postback works over plain HTTP (2025, 3(i): 24 rows over 2 pages).
- **Viewstate:** yes (`__VIEWSTATE`, `__EVENTVALIDATION`, plus a per-page token `hidden1`), all carried as normal hidden form fields. **Captcha:** none seen.
- **Proof:**
  - G.S.R. 743(E): Gazette ID CG-DL-E-21082026-275637, "Medical Devices (Second Amendment) Rules, 2026".
  - G.S.R. 744(E): CG-DL-E-21082026-275639, "Medical Devices (Third Amendment) Rules, 2026".
  - Both are dated "14th August, 2026" and issued by the Ministry of Health and Family Welfare (Department of Health and Family Welfare). The text was readable.
- **Draft 270(E) → which final?** **743(E).**
  - 743(E)'s preamble cites "draft … vide number G.S.R. 270(E), dated the 10th April, 2026".
  - Subjects match: both 270(E) and 743(E) cover sterilisation-site licence on the label (Rule 44(p)), the Ninth Schedule test fees and the "Certificate of Registration" definition.
  - 744(E) is the final of draft **269(E)** (Rule 63 EU countries, QMS); its preamble cites 269(E).
- **Label duty date:** 743(E) says compliance with Rule 44(p) is "mandatory with effect from six months from the date of this notification", i.e. about 14 Feb 2027.

## 2. Old e-Gazette scraper (`D:\regulatory_intelligence\regtrack\sources\egazette.py`, read only, not run)

| Hint | What the live site shows | Verdict |
|---|---|---|
| Start URL `https://egazette.gov.in/` | HTTP 200 | CONFIRMED |
| "Pages only work through a browser flow" (Playwright) | Every step, including paging, works with plain HTTP postbacks if hidden fields and a `Referer` header are sent. Without `Referer`, or with a direct GET of `SearchMenu.aspx`, you land on `error.aspx`. | WRONG (no browser needed) |
| ASP.NET WebForms with the session id in the URL | WebForms yes. The session is in cookies (`ASP.NET_SessionId`, `ASPFIXATION`); form pages carry `?id=NNNNNN`, and there is no `(S(…))` in the URLs we used. | WRONG (session id part) |
| "Search Gazette" link → search menu | `__doPostBack('sgzt')` → `SearchMenu.aspx` | CONFIRMED |
| `#btnMinistry`, `#ddlMinistry`, `#ddlmonth`, `#ddlyear`, `#ImgSubmitDetails` | All present with these ids; month values 1–12 | CONFIRMED |
| Ministry chosen by label | Works; MoHFW = value `27`. There is also a separate "Ministry of Health" (`300`) | CONFIRMED |
| Result grid `#gvGazetteList` with `lbl_UGID`, `lbl_Subject`, `lbl_metadata`, `lbl_Ministry`, `lbl_Department`, `lbl_PartSection`, `lbl_Category`, `lbl_IssueDate`, `lbl_PublishDate`, `lbl_FileSize` | All present; also `lbl_Office` and `imgbtndownload` | CONFIRMED |
| Pager `__doPostBack('gvGazetteList','Page$N')` | Page 2 returned 9 different rows (15 per page) | CONFIRMED |
| Pages 11+ behind a "..." link | Never saw more than 2 pages | NOT TESTED |
| ASP.NET needs a real-browser User-Agent for postbacks | Our own non-browser UA worked for every postback, including paging | WRONG |
| PDF URL from the Gazette ID: `CG-DL-E-DDMMYYYY-NNNNNN` → `WriteReadData/YYYY/NNNNNN.pdf` | Worked for all 4 PDFs (275637, 275639, 271703, 271705) | CONFIRMED (year-boundary case not tested) |
| Incomplete TLS chain; use the OS trust store, keep verification on | certifi: "unable to get local issuer certificate"; Windows store: OK | CONFIRMED |
| Stop if a captcha image/field or a password field appears | None on the home page, search menu, forms or results | CONFIRMED (no gate today) |
| Date format `%d-%b-%Y` in the grid | e.g. `19-Aug-2026` | CONFIRMED |
| Month/year ministry search is the way to filter | Works, but "Search by Gazette Category" also filters Part & Section and takes any date range | CONFIRMED, but a better form exists |
| 1–2 s pacing; retries with backoff on 429/5xx/transport errors | No 429/5xx/timeouts occurred, so the retry path was never exercised | NOT TESTED |
| ETL_SPEC: open-source `sushant354/egazette` as reference | Not looked at | NOT TESTED |

## 3. Mismatches between the live sites and docs/

| # | docs/ says | Live site shows |
|---|---|---|
| 1 | Draft 270(E) → final **744(E)** (sources PDF §2C, §5 "Good test"; taxonomy India section) | 270(E) → **743(E)**; 269(E) → 744(E). Stated in each final's preamble. |
| 2 | 743(E) **and** 744(E) are "Medical Devices (Second) Amendment Rules 2026" (sources PDF §5) | 743(E) = **Second** Amendment; 744(E) = **Third** Amendment |
| 3 | Draft 270(E) is about "EU countries" (taxonomy, India section and L-1C 1C.14 link) | 270(E) is the test-fee / sterilisation-label / Certificate of Registration draft; **269(E)** is the EU/Rule 63/QMS draft. The error matches CDSCO's own swapped titles. (The sources PDF's description of 270(E) is correct.) |
| 4 | 743/744 bundle: CoR, Ninth Schedule, sterilisation label, Rule 63 EU, QMS for Class A (taxonomy 14 Aug 2026 row) | Split: 743(E) = CoR, Ninth Schedule fees, Rule 44(p) label; 744(E) = Rule 63 EU, QMS (rules 19H/19J) |
| 5 | Sample e-Gazette PDF `…/WriteReadData/2026/271703.pdf` (implied to be draft 270(E)) | 271703 is **draft 269(E)**; 270(E) is 271705 |
| 6 | 743/744 "published 14 Aug 2026" | Notification dated 14 Aug 2026; e-Gazette Issue Date 19-Aug-2026, Publish Date 21-Aug-2026 |
| 7 | e-Gazette "may use captcha / viewstate ⚠️" | Viewstate yes; no captcha |
| 8 | "Reuse the MoRTH scraper" (browser-based) | No browser needed; the Category search is the better entry point |
| 9 | CDSCO hub has 5 sections: Regulatory services (22), Medical Device Alerts (38), Guidance/forms/clarifications (88), Notices & circulars (138), Gazette notifications (35) | 4 tabs: **Alerts (38), News (89), Public Notices (149), Gazette Notifications (35)**. No "Regulatory services" table. Side accordion: Processes (19 links), Guideline (38), Approved Data (5). The parent URL `/en/Medical-Device-Diagnostics/` redirects to the same page. |
| 10 | Hub rows have a direct "PDF link"; patterns `UploadPublic_NoticesFiles/…` and `export/sites/CDSCO_WEB/Pdf-documents/medical-device/…` | Table links are `system/modules/CDSCO.WEB/elements/download_file_division.jsp?num_id=<base64 id>` → iframe → `/opencms/resources/UploadCDSCOWeb/2018/Upload{Alerts,News,Public_Notices,Gazette_Notifications}Files/<name>.pdf`. `export/sites/…` links appear only in the side accordion. |
| 11 | CDSCO Gazette page "stopped at G.S.R. 409(E), June 2023" | The Gazette Notifications **page** is current (newest 20 Nov 2026, 507 rows). It is the **hub's Gazette tab** that stops at "02.06. 2023 G.S.R 409(E)". |
| 12 | CDSCO file names follow `YYYY.MM.DD_[Draft_][MDR_]G.S.R. NNN(E)_title`; drafts marked only by "Draft" | Only 256 of 507 titles start with `YYYY.MM.DD`; older ones use `02.06. 2023 …`, `March 30, 2012 (GSR 270(E)`. Server file names can differ from titles (`20.11.2026 S.O. 6380(E)_…`, `246242.pdf`). 102 titles contain "Draft". |
| 13 | Merged list dated 15 Oct 2025 | PDF created 15 Oct 2025 and named `…15oct25.pdf`, but the hub row "Merged existing Medical Devices risk-classification" (same size, 33,581 KB) shows release date **2025-Jan-01** |
| 14 | Classification PDFs: "some may be scans ⚠️" | The merged list itself is mixed: 90/279 pages image-only, including scanned device tables on pages 1–49 and 259–277 |
| 15 | Revised cardiovascular list, Apr 2025 (in force) | The hub listing only shows "Draft risk based classification list Cardiovascular and Neurological dated 01 04 2025 for stakeholder comments"; no final revised cardiovascular list among the titles containing "classif" |
| 16 | Regex `G\.S\.R\.\s?\d+\(E\)` / `S\.O\.\s?\d+\(E\)` (docs §4) | Misses many real forms (see section 4) |

Confirmed as written in docs/: e-Gazette PDF path pattern, the `CG-DL-E-DDMMYYYY-NNNNNN` ID, the "2018" folder being fixed, file names with spaces, the same page on `cdsco.gov.in` and `www.cdsco.gov.in`, the Hindi mirror URL (HTTP 200), the MDR 2017 page (HTTP 200), the merged-list URL and the older merged-list URL (both PDFs), slow CDSCO responses, the text-page columns of the classification list, and "draft → final gets a new number".

## 4. Number and date formats actually seen

| Where | Formats |
|---|---|
| e-Gazette PDF text | `G.S.R. 743(E).` · `G.S.R. 270(E)` split across a line break (`G.S.R. \n270(E)`) · `notification number 78 (E)` (no "G.S.R.") · dates `14th August, 2026`, `10th April, 2026` |
| e-Gazette listing | Gazette ID `CG-DL-E-21082026-275637` · subjects such as `Finalization of draft notification GSR 756 E` · dates `19-Aug-2026` · part `Part II-Section 3-Sub-Section (i)` · category `Extra Ordinary` |
| CDSCO titles (G.S.R.) | `G.S.R. 743(E)` · `G.S.R 409(E)` · `G.S.R.224(E)` · `G.S.R.  269(E)` (two spaces) · `G.S.R. 666 (E)` · `G.S.R 810( E)` · `GSR 754(E)` · `GSR 754 (E)` · `GSR1186(E)` · `GSR102E` · `GSR 354 E` · `GSR 43E` |
| CDSCO titles (S.O.) | `S.O. 6380(E)` · `S.O.6381(E)` · `S.O 1851(E)` · `S.O. 5980 (E)` · `SO 2609(E)` · `SO2612(E)` · `SO 1468 (E)` |
| CDSCO dates | Release Date `2026-Nov-20` (every row parsed) · title prefixes `2026.11.20`, `2026.04.10_ ` (space after the underscore), `02.06. 2023`, `March 30, 2012` · server file names `20.11.2026 …` |
| Encoding | Some CDSCO titles contain `â€‹` (a UTF-8 zero-width space double-encoded by the server; the raw HTML bytes already contain it) |

## 5. Not checked, and why

- **e-Gazette weekly gazettes:** only "Extra Ordinary" was searched. "Weekly" is a separate category in the same form.
- **Date filter meaning:** whether `txtDateFrom/To` filters on issue date or publish date was not determined. Both fell inside Aug 2026 in our test.
- **e-Gazette paging beyond page 2** and the "..." pager link: no result set was larger than 2 pages.
- **e-Gazette `imgbtndownload` button:** not used. PDFs came from the ID-derived URL instead.
- **Search by TEXT / Hindi keyword:** not tried.
- **S.O. numbers in Part II Sec 3(ii) items:** those PDFs were not opened, so "S.O. = 3(ii)" is still unconfirmed.
- **Retry/backoff behaviour:** no 429, 5xx or timeout happened during the run.
- **OCR of the image-only classification pages:** out of scope today. Only their content type was checked by eye (pages 3, 21, 243 and 265 rendered).
- **Whether the hub's "Merged existing…" row link resolves to the 15oct25 file:** only the size match was checked.
- **CDSCO "Regulatory services (22)":** no such section exists on the live page, so its count could not be checked.
- **Other sources in docs/** (MvPI, BIS, WTO ePing, NPPA, India Code, DPDP): not in today's scope.
- Response times are single samples from one machine on one day.

Note on this run: during the very first manual robots.txt probes (3 requests), the User-Agent string contained the project owner's email address. It was removed immediately; the script and every other request use the UA above.
