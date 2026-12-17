# Step 3 report: e-Gazette scraper for India

Date: 17 Dec 2026. Source: egazette.gov.in, "Search by Gazette Category", Extra Ordinary, Ministry of Health and
Family Welfare, Part II Section 3(i) and 3(ii), 1 Jan 2017 – 17 Dec 2026. Plain HTTP, TLS verification on
(Windows trust store), 1–2 s between requests, robots.txt checked (none published). No captcha or login page was met.

## 1. What was built

| Part | Where |
|---|---|
| e-Gazette search flow (home → `sgzt` → SearchMenu → SearchCategory; page classification) | `medtech/sources/india/egazette_session.py` |
| Scraper: monthly windows, all pages, count check, retries, ID-URL then download-button fallback | `medtech/sources/india/egazette.py` |
| Searches as config (add a ministry or part without code); keywords, number/date patterns | `config/countries/india.yaml` |
| Relevance (`document.relevance`, `relevance_evidence`, `relevance_keywords`) | `medtech/core/relevance.py`, migration `0002` |
| Window checkpoints (resume an interrupted backfill) | `source_window` table, `medtech/core/checkpoints.py` |
| One run per source at a time | PostgreSQL advisory lock in `Pipeline.run_source` |
| Several notifications in one PDF → one document each; heading-count check → `needs_review` | `medtech/core/extract.py` (`facts_all`), pipeline |
| Daily mode (last 45 days, always re-read) | `run --daily` |
| "(E)" collision report | `status` |
| Earlier failures retried even when their window is finished | pipeline retry pass (`items_retried`) |
| Re-read stored files with new rules, no download | `reprocess --country india --source egazette` |

The shared code still contains nothing India-specific (a test checks this). New tests: 38 (95 in total, all
passing), using pages saved from the live site (`tests/fixtures/egazette/`, HTML only) and the test database.

## 2. What the live site showed (open questions from the brief)

| Question | Answer (checked live 17 Dec 2026) |
|---|---|
| Date filter: issue or publish date? | **Issue date.** A search for 19-Aug-2026 finds the three items issued 19 Aug (published 21 Aug); a search for 21-Aug-2026 returns "No Gazette Found". |
| "No results" vs error | The site prints **"No Gazette Found"** for a real empty result. `error.aspx`, a lost session, a validation message or any page without a count or that message are errors. Errors are retried with a fresh session (3 tries), then recorded as a **failed** window, never as 0. |
| Older items (2017–2020) | Rows from 2017 show `NOT available ( 173925 )` instead of a `CG-DL-E-…` Gazette ID, but the PDF path is the same pattern: `WriteReadData/<year>/<id>.pdf`. 967 of 967 PDFs downloaded through the ID-based URL; the download-button fallback (button → `ViewPDF.aspx` → `../WriteReadData/…`) was verified live and is tested, but was never needed. |
| "Ministry of Health" (value 300) | 7 items in total (Extra Ordinary, 2017–2026), all Part II 3(ii), all 2021–22 AIIMS board appointments; 0 in 3(i). Kept in `india.yaml` as a disabled search. |
| Paging | 15 rows per page; pages beyond 10 work over plain HTTP. Monthly windows here never needed more than 2 pages except for the large 2018/2024 FDC issues, which are single files. |
| Captcha / login | None seen. |

## 3. Live runs in stages

| Stage | Range | Result | Checks |
|---|---|---|---|
| 1 | Aug 2026 | 9 listed, 9 stored, 0 failed | Same as step 1: **5 rows in 3(i), 4 in 3(ii)** — no difference. 743(E) and 744(E) dated 14 Aug 2026, in scope. |
| 2 | Jan 2025 – 17 Dec 2026 | 215 new (224 in the range incl. Aug), 0 failed | 48 windows (24 months × 2): 45 complete + 3 empty; rows stored = rows listed in every window; all 2025–26 known items present. |
| 3 | Jan 2017 – Dec 2024 | 743 listed, 743 stored, 0 failed | 192 windows: complete or empty, count = site total in each. **Interrupted once**: Claude Code stopped the background job because the PC was low on memory (not a scraper error). On your instruction it was resumed in yearly chunks: the stopped run was marked `interrupted`, its 1 pending item was retried, finished windows were skipped. |
| Daily ×2 | 2 Nov – 17 Dec 2026 | 12 found each time; **second run: 0 new documents, 0 new files** (first run too, as stage 2 had already read these days) | |

No stage reached a stop condition: failures 0 % (limit 5 %), stored = listed everywhere, known items present.
After the backfill, `reprocess` was run (three times, as reading rules were improved; see section 9): 967 items,
0 failures, 0 documents lost.

## 4. Items per year (issue date)

"Listed/Stored/Failed" count listing rows (= PDF files); "Documents" counts notifications read from those files (one
file can hold many, e.g. 325 FDC prohibition orders in one 2018 issue); relevance is per document.

| Year (issue date) | Listed | Stored | Documents | in_scope | needs_review | out_of_scope | Failed |
|---|---|---|---|---|---|---|---|
| 2017 | 63 | 63 | 67 | 1 | 1 | 65 | 0 |
| 2018 | 131 | 131 | 477 | 8 | 5 | 464 | 0 |
| 2019 | 112 | 112 | 213 | 10 | 2 | 201 | 0 |
| 2020 | 89 | 89 | 132 | 2 | 2 | 128 | 0 |
| 2021 | 77 | 77 | 80 | 7 | 1 | 72 | 0 |
| 2022 | 107 | 107 | 112 | 14 | 1 | 97 | 0 |
| 2023 | 72 | 72 | 94 | 4 | 1 | 89 | 0 |
| 2024 | 92 | 92 | 249 | 3 | 0 | 246 | 0 |
| 2025 | 111 | 111 | 129 | 7 | 1 | 121 | 0 |
| 2026 | 113 | 113 | 132 | 10 | 2 | 120 | 0 |
| **Total** | **967** | **967** | **1685** | **66** | **16** | **1603** | **0** |

Weekly gazettes: the Weekly category has **no ministry filter**; every row is labelled "This Gazette may contains
Multiple Ministry / Organization". Count for 1 Jan 2017 – 17 Dec 2026: **478 Weekly issues in Part II 3(i) and 510 in
Part II 3(ii)** (all ministries). How many of them contain a MoHFW notification **cannot be counted from the listing**;
it would need all 988 weekly PDFs to be downloaded and read. Not done.

## 5. Known items

| Known item | Expected | Found? | Number in PDF | Date in PDF | Draft | Relevance | Gazette ID | Listing subject |
|---|---|---|---|---|---|---|---|---|
| G.S.R. 78(E) - Medical Devices Rules 2017 | 31 Jan 2017 | found | G.S.R. 78(E) | 2017-01-31 | final | in_scope | NOT available ( 173925 ) | WHEREAS the draft of the Medical Devices Rules, 2016 was published, as |
| G.S.R. 748(E) | Oct 2025 | found | G.S.R. 748(E) | 2025-10-10 | draft | in_scope | CG-DL-E-10102025-266848 | Inclusion of Qualifications of Inspector Medical Devices |
| draft G.S.R. 883(E) | Dec 2025 (4 or 15 Dec?) | found | G.S.R. 883(E) | 2025-12-04 | draft | in_scope | CG-DL-E-13122025-268478 | Amendment in Medical Device Rules |
| S.O. 912(E) | 18 Feb 2026 | found | S.O. 912(E) | 2026-02-18 | ? | in_scope | CG-DL-E-20022026-270381 | Designation of CMDTL and MDTO for test and evaluation of Surgical Glov |
| draft G.S.R. 269(E) | 10 Apr 2026 | found | G.S.R. 269(E) | 2026-04-10 | draft | in_scope | CG-DL-E-10042026-271703 | Draft Proposal to amend certain provisions under Medical Devices Rules |
| draft G.S.R. 270(E) | 10 Apr 2026 | found | G.S.R. 270(E) | 2026-04-10 | draft | in_scope | CG-DL-E-10042026-271705 | Draft Proposal to amend certain provisions under Medical Devices Rules |
| G.S.R. 743(E) | 14 Aug 2026 | found | G.S.R. 743(E) | 2026-08-14 | final | in_scope | CG-DL-E-21082026-275637 | Second Amendment in Medical Device Rules, 2017 |
| G.S.R. 744(E) | 14 Aug 2026 | found | G.S.R. 744(E) | 2026-08-14 | final | in_scope | CG-DL-E-21082026-275639 | Third Amendment in Medical Device Rules, 2017 |
| S.O. 6380(E) | 20 Nov 2026 | found | S.O. 6380(E) | 2026-11-20 | ? | out_of_scope | CG-DL-E-25112026-278169 | Notification regarding the appointment of Government 2 Analyst for the |

Notes:
- **G.S.R. 883(E):** the PDF says **"New Delhi, the 4th December, 2025"**; the gazette was issued/published on
  13 Dec 2025 (`CG-DL-E-13122025-268478`). So 4 Dec is the notification date (as one note says); the gazette itself is
  dated 13 Dec. Where "15 Dec" came from was not checked.
- **G.S.R. 748(E) is a draft**, not a final rule as docs/ say: its text is "The following draft of certain rules to
  amend Medical Device Rules, 2017 … shall be taken into consideration on or after the expiry of a period of thirty
  days". Its final is **G.S.R. 165(E), 2 Mar 2026** (link found from 165(E)'s preamble).
- **S.O. 6380(E)** is stored but **out_of_scope**: it appoints Government Analysts for the Central Drugs Laboratory,
  Kasauli, and the text has no device words.
- S.O. 912(E) and S.O. 6380(E) have draft status NULL: S.O. orders carry neither the draft nor the final marker.

## 6. Twenty random documents, compared with the PDF text

Picked round-robin over the years (seed 20261217); each stored value was searched for in the PDF text by
`checks/step3_report_data.py sample20_table` and also read by hand (the PDF extracts are in the local, git-ignored file `logs/sample20.txt`).

| # | Doc | Year | Stored number | Stored date | Stored draft | Relevance | Number in PDF? | Date in PDF? | Draft marker in PDF | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 270 | 2017 | G.S.R. 145(E) | 2017-02-17 | NULL | out_of_scope | yes | yes | none | match |
| 2 | 711 | 2018 | S.O. 4549(E) | 2018-09-07 | NULL | out_of_scope | yes | yes | none | match |
| 3 | 934 | 2019 | S.O. 212(E) | 2019-01-11 | NULL | out_of_scope | yes | yes | none | match |
| 4 | 1125 | 2020 | S.O. 2760(E) | 2020-08-12 | NULL | out_of_scope | yes | yes | none | match |
| 5 | 1155 | 2021 | G.S.R. 234(E) | 2021-03-30 | final | out_of_scope | yes | yes | final | match |
| 6 | 1265 | 2022 | G.S.R. 651(E) | 2022-08-24 | final | out_of_scope | yes | yes | final | match |
| 7 | 1390 | 2023 | S.O. 2325(E) | 2023-05-23 | NULL | out_of_scope | yes | yes | none | match |
| 8 | 1480 | 2024 | S.O. 1585(E) | 2024-03-27 | final | out_of_scope | yes | yes | final | match |
| 9 | 18 | 2025 | G.S.R. 585(E) | 2025-08-25 | final | out_of_scope | yes | yes | final | match |
| 10 | 210 | 2026 | S.O. 1448(E) | 2026-03-19 | NULL | out_of_scope | yes | yes | none | match |
| 11 | 259 | - | NULL | NULL | NULL | out_of_scope | n/a | n/a | none | match |
| 12 | 268 | 2017 | G.S.R. 36(E) | 2017-01-16 | draft | out_of_scope | yes | yes | draft | match |
| 13 | 611 | 2018 | S.O. 4441(E) | 2018-09-07 | NULL | out_of_scope | yes | yes | none | match |
| 14 | 977 | 2019 | S.O. 255(E) | 2019-01-11 | NULL | out_of_scope | yes | yes | none | match |
| 15 | 1124 | 2020 | S.O. 2759(E) | 2020-08-12 | NULL | out_of_scope | yes | yes | none | match |
| 16 | 1216 | 2021 | S.O. 3364(E) | 2021-08-17 | NULL | out_of_scope | yes | yes | none | match |
| 17 | 1298 | 2022 | S.O. 2655(E) | 2022-06-10 | NULL | out_of_scope | yes | yes | none | match |
| 18 | 1376 | 2023 | S.O. 16(E) | 2023-01-04 | NULL | out_of_scope | yes | yes | none | match |
| 19 | 1564 | 2024 | S.O. 3339(E) | 2024-08-02 | NULL | out_of_scope | yes | yes | none | match |
| 20 | 173 | 2025 | S.O. 3551(E) | 2025-08-01 | NULL | out_of_scope | yes | yes | none | match |

All 20 match. Because 95 % of the documents are out of scope, the random draw contains no in-scope document; the
in-scope side is covered by the known-items table and the full list in section 8. Doc 259 has no number and no date
in its PDF ("S.O. (E)", "27th November" with no year), so NULL is correct.

## 7. Ten random out_of_scope items (please check none is a device rule)

| Doc | Number | Date | Title (listing) |
|---|---|---|---|
| 1122 | S.O. 2765(E) | 2020-08-12 | In exercise of the power conferred by Section 4 g of the All India Institute of Medical Sciences Act |
| 896 | S.O. 6161(E) | 2018-12-13 | Whereas it has been brought to the notice of the Central Government that the use of the drug Buclizine |
| 669 | S.O. 4507(E) | 2018-09-07 | Whereas the Central Government in exercise of the powers conferred by section |
| 796 | S.O. 4634(E) | 2018-09-07 | Whereas the Central Government in exercise of the powers conferred by section |
| 641 | S.O. 4471(E) | 2018-09-07 | Whereas the Central Government in exercise of the powers conferred by section |
| 390 | G.S.R. 1186(E) | 2018-12-07 | Whereas the draft of certain rules further to amend the Drugs and Cosmetics Rules |
| 1649 | S.O. 3424(E) | 2024-08-02 | Prohibition of FDCs |
| 1525 | S.O. 3300(E) | 2024-08-02 | Prohibition of FDCs |
| 1523 | S.O. 3298(E) | 2024-08-02 | Prohibition of FDCs |
| 1159 | G.S.R. 255(E) | 2021-04-07 | Exclusion of FDC of Tamsulosin and Deflazacort from banned list of drugs |

## 8. Every in_scope document (66)

| Number | Date (from PDF) | Draft / final | Title (from PDF, else listing) | Review |
|---|---|---|---|---|
| G.S.R. 78(E) | 2017-01-31 | final | Medical Devices Rules, 2017 | auto |
| G.S.R. 104(E) | 2018-02-01 | draft | New Drugs and Clinical trials Rules, 2018 | auto |
| G.S.R. 412(E) | 2018-04-27 | draft | Medical Devices (......Amendment) Rules, 2018 | auto |
| S.O. 2237(E) | 2018-06-01 | ? | In pursuance of the powers conferred by subrule 2 of rule 19 of the Medical Devices Rules | auto |
| S.O. 3400(E) | 2018-07-11 | ? | In exercise of the powers conferred by subsection 2 of section 20 of the Drugs and Cosmetics Act | auto |
| G.S.R. 660(E) | 2018-07-19 | draft | Medical Devices (......Amendment) Rules, 2018 | auto |
| G.S.R. 729(E) | 2018-08-01 | final | Medical Devices (Amendment) Rules, 2018 | auto |
| G.S.R. 848(E) | 2018-09-07 | draft | Medical Devices (......Amendment) Rules, 2018 | auto |
| G.S.R. 1187(E) | 2018-12-07 | draft | Medical Devices (......Amendment) Rules, 2018 | auto |
| G.S.R. 30(E) | 2019-01-15 | final | Medical Devices (Amendment) Rules, 2019 | auto |
| G.S.R. 87(E) | 2019-02-04 | draft | Medical Devices (......Amendment) Rules, 2018 | auto |
| S.O. 775(E) | 2019-02-08 | ? | In pursuance of sub clause iv of clause b of section 3 of the Drugs and Cosmetics Act, | auto |
| G.S.R. 188(E) | 2019-03-06 | draft | Medical Devices (......Amendment) Rules, 2019 | auto |
| G.S.R. 224(E) | 2019-03-18 | final | Medical Devices (Second Amendment) Rules, 2019 | auto |
| G.S.R. 227(E) | 2019-03-19 | final | New Drugs and Clinical Trials Rules, 2019 | auto |
| G.S.R. 318(E) | 2019-04-18 | draft | Medical Devices (Third Amendment) Rules, 2019 | auto |
| G.S.R. 652(E) | 2019-09-13 | final | Medical Devices (Fourth Amendment) Rules, 2019 | auto |
| G.S.R. 787(E) | 2019-10-16 | final | Medical Devices (Fifth Amendment) Rules, 2019 | auto |
| G.S.R. 797(E) | 2019-10-18 | draft | Medical Devices (......Amendment) Rules, 2019 | auto |
| G.S.R. 102(E) | 2020-02-11 | final | Medical Devices (Amendment) Rules, 2020 | auto |
| S.O. 648(E) | 2020-02-11 | ? | In pursuance of sub clause  iv  of clause b of section 3 of the Drugs and Cosmetics Act | auto |
| G.S.R. 98(E) | 2021-02-05 | draft | Medical Devices (......Amendment) Rules, 2021 | auto |
| S.O. 2572(E) | 2021-06-25 | ? | In pursuance of the powers conferred under sub rule 2 of rule 18 of the Medical Devices Rules, | auto |
| S.O. 3596(E) | 2021-09-02 | ? | Notification of Government Analysts at RDTL Guwahati as MDTO | auto |
| G.S.R. 729(E) | 2021-10-12 | draft | Medical Devices (......Amendment) Rules, 2021 | auto |
| G.S.R. 850(E) | 2021-12-10 | draft | Medical Devices (......Amendment) Rules, 2021 | auto |
| S.O. 877(E) | 2021-12-23 | draft | Medical Devices (......Amendment) Rules, 2021 | auto |
| G.S.R. 918(E) | 2021-12-31 | final | Medical Devices (Amendment) Rules, 2021 | auto |
| G.S.R. 19(E) | 2022-01-18 | final | Medical Devices (….. Amendment) Rules, 2022 | auto |
| G.S.R. 23(E) | 2022-01-18 | draft | Medical Devices (......Amendment) Rules, 2021 | auto |
| G.S.R. 104(E) | 2022-02-09 | draft | Medical Devices (......Amendment) Rules, 2022 | auto |
| G.S.R. 174(E) | 2022-03-04 | final | Medical Devices (2nd Amendment) Rules, 2022 | auto |
| G.S.R. 228(E) | 2022-03-29 | draft | Medical Devices (......Amendment) Rules, 2022 | auto |
| G.S.R. 356(E) | 2022-05-18 | final | Medical Devices (Third Amendment) Rules, 2022 | auto |
| G.S.R. 450(E) | 2022-06-15 | final | Medical Devices (Fourth Amendment) Rules, 2022 | auto |
| S.O. 3739(E) | 2022-08-02 | ? | Medical Devices Testing Officer notification | auto |
| S.O. 3758(E) | 2022-08-10 | ? | To authorize director incharge of CDL Kolkata for signing report of test of MD samples sent by Court of Laws | auto |
| G.S.R. 710(E) | 2022-09-20 | draft | Medical Devices (.........Amendment) Rules, 2022 | auto |
| S.O. 4573(E) | 2022-09-28 | final | Notification for designation of RDTL Chandigarh also as CMDTL as per MDR 2017 | auto |
| S.O. 4574(E) | 2022-09-28 | final | Designation of Government Analysts at RDTL Chandigarh as MDTO as per MDR 2017 | auto |
| G.S.R. 754(E) | 2022-09-30 | final | Medical Devices (Fifth Amendment) Rules, 2022 | auto |
| G.S.R. 777(E) | 2022-10-14 | final | Medical Devices (Sixth Amendment) Rules, 2022 | auto |
| G.S.R. 157(E) | 2023-03-01 | draft | Medical Devices (.........Amendment) Rules, 2023 | auto |
| S.O. 1928(E) | 2023-04-25 | final | Designation of Medical Devices Testing Laboratories | auto |
| S.O. 2191(E) | 2023-05-15 | ? | NIB Government Analyst Notification | auto |
| G.S.R. 409(E) | 2023-06-02 | final | Medical Devices (Amendment) Rules, 2023 | auto |
| G.S.R. 689(E) | 2024-11-06 | final | Ministry of Health and Family Welfare, Directorate General of Health Services, Central Drugs Standard Control  | auto |
| S.O. 5330(E) | 2024-12-10 | final | MDTL and MDTO Notification | needs_review |
| S.O. 5331(E) | 2024-12-10 | ? | MDTL and MDTO Notification | needs_review |
| S.O. 3(E) | 2024-12-27 | ? | Nomination in Governing Body of NBEMS | auto |
| S.O. 203(E) | 2025-03-27 | ? | Notification of Government Analysts at National Institute of Biologicals, Noida | auto |
| G.S.R. 259(E) | 2025-04-24 | final | Drugs and Cosmetics (Compounding of Offences) Rules, 2025 | auto |
| G.S.R. 260(E) | 2025-04-25 | final | Publication of Gazette notification in Extraordinary gazette of India. | auto |
| S.O. 2208(E) | 2025-05-16 | ? | Authorization for Director Incharge of CDL Kolkata | needs_review |
| G.S.R. 748(E) | 2025-10-10 | draft | Medical Devices (Amendment) Rules, 2024 | auto |
| G.S.R. 883(E) | 2025-12-04 | draft | Medical Devices (......Amendment) Rules, 2024 | auto |
| S.O. 912(E) | 2026-02-18 | ? | Designation of CMDTL and MDTO for test and evaluation of Surgical Gloves and Medical Examination Gloves along  | auto |
| G.S.R. 165(E) | 2026-03-02 | final | Medical Devices (Amendment) Rules, 2026 | auto |
| G.S.R. 269(E) | 2026-04-10 | draft | Medical Devices (.........Amendment) Rules, 2026 | auto |
| G.S.R. 270(E) | 2026-04-10 | draft | Medical Devices (.........Amendment) Rules, 2026 | auto |
| G.S.R. 296(E) | 2026-04-20 | final | Ministry of Health and Family Welfare, Central Drugs Standard Control Organisation, Drugs Controller (India),  | auto |
| S.O. 2945(E) | 2026-06-03 | ? | Notification of Drugs Inspectors Medical Devices in CDSCO under Section 21 of D and C Act 1940 | auto |
| G.S.R. 515(E) | 2026-06-23 | draft | Medical Devices (...Amendment) Rules, 2026 | auto |
| S.O. 3509(E) | 2026-06-24 | ? | Notification regarding Designation of Drugs Inspectors (Medical Devices) of CDSCO as Medical Device Officers u | auto |
| G.S.R. 743(E) | 2026-08-14 | final | Medical Devices (Second Amendment) Rules, 2026 | auto |
| G.S.R. 744(E) | 2026-08-14 | final | Medical Devices (Third Amendment) Rules, 2026 | auto |

"?" = the text has neither a draft nor a final marker (orders). Titles such as "Medical Devices (......Amendment)
Rules" are printed that way in the PDFs (drafts, and the final G.S.R. 19(E) of 2022).

Draft → final links found in the texts (16 for medical devices; 99 relations in total, 93 with both sides stored):
848→30 (2019), 660→224, 1187→318, 188→652, 87→787, 797→102 (2020), 729→19 (2022), 850→174, 23→356, 228→450,
104→754, 710→777, 157→409 (2023), 748→165 (2026), **270→743**, **269→744**.

Relevance `needs_review` (16): only the weak word "device(s)". Several are real device instruments that do not use
the phrase "medical device", e.g. **S.O. 5980(E) (3 Dec 2018), S.O. 1500(E) (2 Apr 2019), S.O. 3721(E) (16 Oct
2019)** notify products as drugs under section 3(b)(iv) of the Drugs and Cosmetics Act — please review these.

## 9. Text quality

- **Pages needing OCR: 0 of 6,846** — every one of the 967 PDFs has a text layer.
- **Documents without a readable number: 6**, all `needs_review`.
  - Four have no G.S.R./S.O. number in the PDF: two FSSAI draft regulations (2017, "F. No. 1-94(1)/FSSAI…",
    "F. No. TPA/01/REG/FSSAI-2017"), the Rare Diseases policy notice (18 Dec 2018, "F.No. Z-21026/52/2018-RD") and the
    AIIMS Bhopal nomination ("S.O. (E)" printed without a number).
  - Two have no English notification heading in their text layer, so no number was read: one 2019 file (listing
    title "No S 11014 09 2018 HR") and `CG-DL-E-18012021-224521` (2021). Whether a number appears only in the Hindi
    part was not checked.
- Reading rules added after looking at real files (all with tests; stored files re-read with `reprocess`):
  heading "Notification" in title case; a dash right after "(E)" without a full stop ("S.O. 3769(E)— In"); "SO.
  5041(E)"; date spellings "27th March , 2025", "the 17th, June 2020", "New Delhi , the 18th", "April 20th, 2018",
  "the 6thAugust", "the13th", "the, 21st", "8th the February"; two misspelt months printed in the PDFs ("Ocotber",
  "Janruary"), mapped as exact strings only; and the draft citation "vide notification of the Government of India …
  number G.S.R. 729(E)". A bug was fixed where a file without an upper-case heading only searched its first 400
  characters for its number.

## 10. Review status (788 documents `needs_review`)

| Reason | Documents |
|---|---|
| File holds several notifications (stored one by one, flagged as you asked) — mostly the FDC prohibition issues of Sept 2018 (325 orders), Jan 2019 (80), Aug 2024 (156) and Jun 2026 (16), and AIIMS member/president pairs | 780 |
| No official number in the text | 6 |
| Document type changed between readings ("gazette_notification" stored while the number was unread, now "order") | 2 |

No two documents differ only by "(E)" in the same year.

## 11. Failed, not tested, or worth knowing

- **Interruption:** stage 3 was stopped once by Claude Code for low memory; resumed in yearly chunks without loss.
- **Not on the listing:** G.S.R. 1369(E), 3 Nov 2017 (a Drugs and Cosmetics Rules draft, cited by G.S.R. 408(E) of
  2018). The Nov 2017 3(i) window was read completely (count matched the site), so the site does not list it under
  MoHFW Part II 3(i). Not investigated further (not a device rule).
- **Government numbering inconsistency:** G.S.R. 918(E) (31 Dec 2021) cites its draft as "G.S.R. 877(E), dated the
  23rd December, 2021"; the gazette published that draft as **S.O. 877(E)** of 23 Dec 2021 (an MDR draft). The link
  is **not** made automatically (no guessing); it stays pending for review.
- **Not tested live:** the download-button fallback was never needed live (tested with saved pages); a captcha was
  never met live; pages beyond 2 within one monthly window were not needed live (tested with saved pages and once
  live up to page 12).
- **Weekly gazettes** not collected (only counted, see section 4). **Other searches** (Ministry of Health 300) not run.
- **Comment deadline / effective date** remain NULL (the texts give relative periods); the draft comment period is
  in `extra.comment_period_days`.
- **Relevance is keyword-based** (as specified): "medical device(s)" or "in vitro diagnostic". Device instruments that
  avoid the phrase (section 3(b)(iv) notifications) land in `needs_review` (weak word) or, if they use no device word
  at all, in `out_of_scope` — the out-of-scope sample in section 7 is for this check.
- **Storage:** 967 PDFs, 1.06 GB in `D:\Medtech_Documents`.
- **Row counts (main database):** country 1, source 4, scrape_run 13, source_window 242, source_item 967, document
  1,685, file 967, document_file 1,685, file_page 6,846, document_relation 99.
