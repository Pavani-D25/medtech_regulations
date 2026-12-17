# Corrections to the original research files

Known errors in `docs/India medical device sources.pdf` ("sources PDF") and `docs/MedTech taxonomy full
coverage.md` ("taxonomy"), found by checking the live sites and the official PDFs (steps 1–4, 17 Dec 2026). The
original files are left unchanged; this list wins where they disagree. Errors in the government's own documents are
listed separately at the end.

## A. Errors in docs/

| # | Where | docs/ says | Correct (evidence) |
|---|---|---|---|
| 1 | Sources PDF §2C, §5 ("Good test"); taxonomy India section | Draft G.S.R. 270(E) became final **744(E)** | 270(E) → **743(E)**; 269(E) → **744(E)**. Each final's preamble cites its draft ("vide number G.S.R. 270(E), dated the 10th April, 2026"). |
| 2 | Sources PDF §5 | 743(E) **and** 744(E) are the "Medical Devices (Second) Amendment Rules 2026" | 743(E) = **Second** Amendment Rules 2026; 744(E) = **Third** Amendment Rules 2026 (PDF short titles). |
| 3 | Taxonomy, India section and L-1C row 1C.14 (CliniExperts link) | Draft 270(E) is about "EU countries" | 270(E) is the test-fee / sterilisation-label / Certificate of Registration draft; **269(E)** is the EU (Rule 63) / QMS draft. The error matches CDSCO's own swapped titles (section B). |
| 4 | Taxonomy, 14 Aug 2026 row | One bundle: CoR, Ninth Schedule fees, sterilisation label, Rule 63 EU, QMS for Class A | Split over two rules: 743(E) = CoR definition, Ninth Schedule test fees, Rule 44(p) label; 744(E) = Rule 63 EU countries, QMS (rules 19H/19J). |
| 5 | Sources PDF §3 (e-Gazette PDF example) | `…/WriteReadData/2026/271703.pdf` given as the draft 270(E) example | 271703 is draft **269(E)**; 270(E) is 271705. |
| 6 | Sources PDF §5; taxonomy | 743/744 "published 14 Aug 2026" | 14 Aug 2026 is the notification date; the gazette was issued 19 Aug and published online 21 Aug 2026. |
| 7 | Sources PDF §5 / test cases | **G.S.R. 748(E), Oct 2025: final** ("qualifications for device inspectors") | 748(E) of 10 Oct 2025 is a **draft** ("The following draft of certain rules to amend Medical Device Rules, 2017 … after the expiry of a period of thirty days"). Its final is **G.S.R. 165(E) of 2 Mar 2026** (found from 165(E)'s preamble). |
| 8 | Sources PDF §5 / notes | Draft G.S.R. 883(E): 4 or 15 Dec 2025 | The PDF says **4 December 2025**; the gazette issue is dated 13 Dec 2025. "15 Dec" appears in neither. |
| 9 | Taxonomy, India section; sources PDF §4 | Drafts and finals carry G.S.R. numbers; S.O. numbers are orders | Mostly true, but the MDR draft of 23 Dec 2021 (UDI deferral) was printed as **S.O. 877(E)** although listed under Part II Sec 3(i) and cited by its final as "G.S.R. 877(E)" (see B2). |
| 10 | Sources PDF §3, §7 | e-Gazette search "may use captcha"; reuse the browser-based MoRTH scraper | No captcha; plain HTTP postbacks work (with a Referer header). |
| 11 | Sources PDF §3 | Numbers and years | The year of a G.S.R./S.O. number is the year of the gazette **issue** date, not the notification date: S.O. 3(E) is dated 27 Dec 2024 but issued 1 Jan 2025 and belongs to 2025; S.O. 6409(E) was issued 31 Dec 2018 (published 7 Jan 2019) and belongs to 2018. |
| 12 | Sources PDF §4 regex | `G\.S\.R\.\s?\d+\(E\)`, `S\.O\.\s?\d+\(E\)` | Far too narrow: real forms include `G.S.R 810( E)`, `GSR102E`, `GSR 43E`, `SO2612(E)`, `SO. 5041(E)`, numbers split across lines, bold text printed 4× in the text layer, and Hindi `सा.का.नि. 349(अ)` / `का.आ. 227(अ)` (see `config/countries/india.yaml`). |
| 13 | Sources PDF §3 (CDSCO hub) | 5 sections: Regulatory services (22), Medical Device Alerts (38), Guidance/forms (88), Notices & circulars (138), Gazette notifications (35) | 4 tabs: Alerts (38), News (89), Public Notices (149), Gazette Notifications (35), plus side lists (Processes, Guideline, Approved Data). No "Regulatory services" table. Counts as of 17 Dec 2026, step 1. |
| 14 | Sources PDF §3 | Hub rows link straight to PDFs (`UploadPublic_NoticesFiles/…`) | Rows link to `download_file_division.jsp?num_id=…`, which returns an HTML page whose `<iframe src>` is the file. |
| 15 | Sources PDF §1, §3; taxonomy | CDSCO Gazette page "stopped at G.S.R. 409(E), June 2023" | The Gazette Notifications **page** is current (newest 20 Nov 2026, 507 rows); the **hub's Gazette tab** stops at 2 Jun 2023. |
| 16 | Taxonomy, India section | CDSCO file names follow `YYYY.MM.DD_[Draft_][MDR_]G.S.R. NNN(E)_title` | Only about half of the titles start with `YYYY.MM.DD`; others use `02.06. 2023 …`, `March 30, 2012 (GSR 270(E)`; stored file names can differ from titles (`20.11.2026 S.O. 6380(E)_…`, `246242.pdf`). |
| 17 | Sources PDF §3 / §5 | Merged classification list dated 15 Oct 2025 | File name and PDF creation date say 15 Oct 2025, but the hub row ("Merged existing Medical Devices risk-classification") shows release date 2025-Jan-01. |
| 18 | Sources PDF §3 | Classification PDFs: "some may be scans" | The merged list itself is mixed: 90 of 279 pages image-only, including scanned device tables (pages 1–49 and 259–277). |
| 19 | Sources PDF §5 | Revised cardiovascular classification list, Apr 2025 (in force) | Step 1 found only a **draft** dated 1 Apr 2025 "for stakeholder comments" on the hub; see step 4 report for the final check. |
| 20 | Taxonomy, recognition cues | `(E)` "most likely" means Extraordinary ⚠️ | Confirmed: all (E) items are in the "Extra Ordinary" category of the e-Gazette. |

## B. Errors in official sources (not ours; handled as data)

| # | Error | How it is handled |
|---|---|---|
| B1 | CDSCO's Gazette page **swaps the titles and file names** of drafts G.S.R. 269(E) and 270(E) (10 Apr 2026). | Number, date and subject are taken from the PDF text, never from CDSCO's title. |
| B2 | **G.S.R. 918(E)** (31 Dec 2021) cites its draft as "G.S.R. 877(E), dated the 23rd December, 2021", but the gazette printed that draft as **S.O. 877(E)** (listed under Part II Sec 3(i), the G.S.R. section). | Not linked automatically. Manual relation S.O. 877(E) → G.S.R. 918(E), `origin = manual`, confirmed by the project owner (step 4); the text-derived citation stays unresolved with a note. |
| B3 | Some PDFs contain typos or broken text: months "Ocotber", "Janruary"; "S.O. (E)" with no number (AIIMS Bhopal); bold text repeated 4× in the text layer (Sept 2018 FDC orders; S.O. 4487(E) and 4707(E) unreadable there). | Exact misspellings mapped in `india.yaml`; everything else stays NULL and `needs_review`. |
| B4 | Some CDSCO titles carry double-encoded characters (`â€‹`). | Raw title kept; a repaired copy is stored separately (`source_item.title_clean`). |
| B5 | G.S.R. 1369(E) of 3 Nov 2017 (a Drugs and Cosmetics Rules draft, cited by G.S.R. 408(E) of 2018) is not in the e-Gazette listing for MoHFW Part II 3(i), Nov 2017 (window read completely). | Recorded as an unresolved citation. |
