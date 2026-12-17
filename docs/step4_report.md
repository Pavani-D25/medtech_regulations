# Step 4 report: data fixes (part A) and CDSCO scrapers (part B)

Date: 17 Dec 2026. TLS verification on, 1–2 s between requests, no captcha or login met. Committed locally, **not
pushed**. Database backup before any change:
`D:\Medtech_Documents\backups\medtech_regulations_20261217_1857_before_step4.dump` (pg_dump custom format, 5.1 MB).

## Part A: fixes to stored data (no downloads)

All fixes are rules in `config/countries/india.yaml` or country-neutral code, applied to the stored files with
`reprocess` (no download). All 133 tests pass (95 at the end of step 3; 38 new in step 4).

| | Before | After |
|---|---|---|
| e-Gazette documents | 1,685 | 1,692 (+7 orders recovered from the Sept 2018 FDC file) |
| in_scope / needs_review / out_of_scope | 66 / 16 / 1,603 | 67 / 26 / 1,599 |
| review_status needs_review | 788 | 336 (332 = one Sept 2018 file where 2 of 334 orders are unreadable; 4 without a number) |
| Documents without a readable number | 6 | 4 |

### 1–2. Relevance: every change (16)

Rules added: (a) orders under section 3(b)(iv) of the Drugs and Cosmetics Act that name devices are in_scope
(spellings "sub-clause (iv) of clause (b) of section 3", "sub clause iv …", "section 3(b)(iv)"); (b) "medical
device(s)" counts only in the notice's own title or opening clause, or when it occurs at least twice — a single
passing mention elsewhere becomes needs_review; (c) a device name alone (catheter, stent, implant, syringe,
glucometer, thermometer, nebulizer, condom, blood bag, surgical glove, X-ray, MRI) gives needs_review, never
in_scope. All 1,603 out_of_scope and 16 needs_review documents were re-read.

| Doc | Number | Date | Before | After | Why | Title |
|---|---|---|---|---|---|---|
| 114 | S.O. 3(E) | 2024-12-27 | in_scope | needs_review | only 1 passing mention(s), not in the notice's title or opening | Nomination in Governing Body of NBEMS |
| 53 | G.S.R. 296(E) | 2026-04-20 | in_scope | needs_review | only 1 passing mention(s), not in the notice's title or opening | Ministry of Health and Family Welfare, Central Drugs Standard Control Organisati |
| 899 | S.O. 5980(E) | 2018-12-03 | needs_review | in_scope | matched rule 'devices notified as drugs (D&C Act s.3(b)(iv))' | In pursuance of sub clause iv of clause b of section 3 of the Drugs and Cosmetic |
| 992 | S.O. 1500(E) | 2019-04-02 | needs_review | in_scope | matched rule 'devices notified as drugs (D&C Act s.3(b)(iv))' | In pursuance of sub clause iv of clause b of section 3 of the Drugs and Cosmetic |
| 1041 | S.O. 3721(E) | 2019-10-16 | needs_review | in_scope | matched rule 'devices notified as drugs (D&C Act s.3(b)(iv))' | In pursuance of sub clause iv of clause b of section 3 of the Drugs and Cosmetic |
| 308 | G.S.R. 411(E) | 2018-04-27 | out_of_scope | needs_review | device name(s) only | Whereas the Honble High Court of Himachal Pradesh, Shimla, has, in its judgment  |
| 322 | G.S.R. 508(E) | 2018-05-29 | out_of_scope | needs_review | device name(s) only | Mental Healthcare (State Mental Health Authority) Rules, 2018 |
| 323 | G.S.R. 507(E) | 2018-05-29 | out_of_scope | needs_review | device name(s) only | Mental Healthcare (Central Mental Health Authority and Mental Health Review Boar |
| 340 | G.S.R. 661(E) | 2018-07-19 | out_of_scope | needs_review | device name(s) only | Bhopal Memorial Hospital and Research Centre Supervisor (Medical) Group ‘B’ post |
| 1198 | S.O. 1170(E) | 2021-03-12 | out_of_scope | needs_review | device name(s) only | In exercise of the powers conferred by sub section 2 of section 20 of the Drugs  |
| 1199 | S.O. 1520(E) | 2021-04-07 | out_of_scope | needs_review | device name(s) only | Notification of officer at CDTL, Hyderabad as Government Analyst under section 2 |
| 1259 | G.S.R. 448(E) | 2022-06-14 | out_of_scope | needs_review | device name(s) only | Drugs (......Amendment) Rules, 2022 |
| 1255 | G.S.R. 460(E) | 2022-06-21 | out_of_scope | needs_review | device name(s) only | Surrogacy (Regulation) Rules, 2022 |
| 1274 | G.S.R. 823(E) | 2022-11-17 | out_of_scope | needs_review | device name(s) only | Drugs (Eighth Amendment) Rules, 2022 |
| 1384 | S.O. 627(E) | 2023-02-08 | out_of_scope | needs_review | device name(s) only | Government Analyst Notification at CDTL Hyderabad |
| 1438 | S.O. 567(E) | 2024-02-06 | out_of_scope | needs_review | device name(s) only | Notification of Government Analysts for CDTL Indore |

Checked as asked: **S.O. 3(E)** (one passing mention — a nominee's job title) → needs_review; **G.S.R. 296(E)** (one
mention in a qualification) → needs_review; **G.S.R. 689(E)** stays in_scope (CDSCO *Medical Device Vertical*
recruitment rules, 15 mentions). No title is only a ministry name: the 59 titles starting with "Ministry of Health and
Family Welfare, …" are the official short titles of recruitment rules (e.g. "…, Medical Device Vertical (Group 'A' and
'B' Posts), Recruitment Rules, 2024"); the step-3 table only cut them at 110 characters.

### 3. Year of a number

Finding (37 cases checked): the year of a G.S.R./S.O. number is the year of the gazette **issue** date. Examples:
S.O. 3(E) dated 27 Dec 2024, issued 1 Jan 2025 → 2025 series; G.S.R. 922(E) issued 28 Dec 2023, published 5 Jan 2024
→ 2023 series; S.O. 6409(E)–6427(E) issued 31 Dec 2018, published 7 Jan 2019 → 2018 series.

Solution (country-neutral code, India setting `number_year_basis: issue_date`):
- the identity key stays country + series + number + **number year**; the number year comes from the gazette issue
  date when known, and the notification date is stored separately;
- a copy without an issue date (CDSCO) joins a document only on series + number + **the same notification date**; if
  another document already holds that number and year with a different date, they are **not merged**: the new one
  gets an empty year and `needs_review`;
- citations ("vide number G.S.R. 270(E), dated the 10th April, 2026") are resolved on number + **cited date** first,
  then on number + year only if the dates do not contradict; the cited date is stored (`document_relation.ref_date`)
  and all text links were re-checked (1 re-pointed);
- tests: same number in two years stays two documents; a December notice issued in January; a same-number copy with
  another date never merges; a citation finds the right year.

Documents whose number year changed (14):

| Doc | Number | Notification date | Issue date | Year before | Year after |
|---|---|---|---|---|---|
| 114 | S.O. 3(E) | 2024-12-27 | 2025-01-01 | 2024 | 2025 |
| 381 | (no number) | 2018-12-18 | 2018-12-18 | 2018 | - |
| 396 | G.S.R. 15(E) | 2018-12-27 | 2019-01-08 | 2018 | 2019 |
| 417 | G.S.R. 349(E) | None | 2019-05-07 | - | 2019 |
| 495 | (no number) | 2017-05-26 | 2017-05-29 | 2017 | - |
| 509 | (no number) | 2017-10-12 | 2017-10-13 | 2017 | - |
| 1004 | S.O. 2628(E) | 2018-09-27 | 2019-07-25 | 2018 | 2019 |
| 1005 | S.O. 2627(E) | 2018-03-08 | 2019-07-25 | 2018 | 2019 |
| 1065 | S.O. 155(E) | 2019-12-27 | 2020-01-10 | 2019 | 2020 |
| 1066 | S.O. 4(E) | 2019-12-26 | 2020-01-01 | 2019 | 2020 |
| 1189 | S.O. 227(E) | None | 2021-01-18 | - | 2021 |
| 1191 | S.O. 66(E) | 2020-12-07 | 2021-01-07 | 2020 | 2021 |
| 1372 | S.O. 332(E) | 2022-09-21 | 2023-01-20 | 2022 | 2023 |
| 1435 | G.S.R. 5(E) | 2023-12-19 | 2024-01-03 | 2023 | 2024 |

### 4. S.O. 203(E) and the two files without a number

- **S.O. 203(E), 27 Mar 2025, is an S.O.**: English "S.O. 203(E).—", Hindi "का.आ. 203(अ)" (का.आ. = S.O.). Correct as
  stored.
- The two files were **Hindi-only corrigenda**: "सा.का.नि. 349(अ)" = **G.S.R. 349(E)** (1 May 2019, correcting the
  Hindi text of G.S.R. 1198(E)) and "का.आ. 227(अ)" = **S.O. 227(E)** (14 Jan 2021, correcting the Hindi text of
  S.O. 3261(E)). Hindi number forms were added as *fallback* patterns, used only when a file has no English number.
  Their Hindi dates are not read (stay NULL).

### 5. Multi-notification files

The flag is now kept only when something does not match (heading words close together count once — bold text printed
4× and "NOTIFICATION … CORRIGENDUM" pairs; CORRIGENDUM and ORDER count as headings). Result: only the 7 Sept 2018 FDC
file keeps it (334 headings, 332 orders read; S.O. 4487(E) and 4707(E) are garbled in the PDF text). Seven orders
(S.O. 4482–4485, 4492–4494(E)) were recovered from that file.

### 6. Manual link

`S.O. 877(E)` (23 Dec 2021) → `G.S.R. 918(E)` (31 Dec 2021), `finalised_as`, `origin = manual`, with the note that the
project owner confirmed it and that 918(E) cites "G.S.R. 877(E)" while the gazette printed S.O. 877(E) (listed under
Part II Sec 3(i), the G.S.R. section). The text-derived citation stays unresolved with a pointer to the manual link.

### 7. `docs/corrections.md`

20 errors in the original research files and 5 in official sources.

## Part B: CDSCO scrapers

### Sections (all listed rows stored; second run of both scrapers: 0 new documents, 0 new files)

| Source | Section | Listed on page | Handed to pipeline | Stored (ok) | Failed | Newest release date | Types | Pages needing OCR |
|---|---|---|---|---|---|---|---|---|
| cdsco_gazette | Gazette Notifications page | 507 | 507 | 507 | 0 | 2026-11-20 | rule 274, other 94, order 91, notice 13, guidance 1 | 422 |
| cdsco_hub | Alerts | 38 | 38 | 38 | 0 | 2023-05-23 | alert 36 | 1516 |
| cdsco_hub | Gazette Notifications | 35 | 35 | 35 | 0 | 2023-06-02 | rule 14, order 7, other 7, notice 1 | 15 |
| cdsco_hub | Guideline | 35 | 35 | 35 | 0 | - | form 20, guidance 7, faq 6, other 2 | 31 |
| cdsco_hub | News | 89 | 89 | 89 | 0 | 2026-06-09 | other 55, form 19, guidance 8, faq 2, alert 1, notice 1, classification_list 1 | 143 |
| cdsco_hub | Processes | 19 | 19 | 19 | 0 | - | other 19 | 2 |
| cdsco_hub | Public Notices | 149 | 149 | 149 | 0 | 2026-07-21 | other 40, classification_list 34, notice 31, order 22, guidance 6, circular 5, form 4 | 464 |

- Listed = rows shown on the page (recorded per section in `source_window`); "handed" = rows the scraper passed on;
  a file listed twice (e.g. on the hub and the Gazette page, or under two `num_id`s with identical bytes) is stored
  once and linked from every listing row.
- **1 temporary failure**: CDSCO's download page for G.S.R. 1074(E) of 30 Oct 2018 points to `/UploadCDSCOWeb/…`
  (404); the same file exists at the site's normal `/opencms/resources/UploadCDSCOWeb/…`. A configured fallback
  (`iframe_fallback_prefixes`) now tries that path, used only when the server returns the file. Stored on the next run.
- Non-PDF files: 1 .docx and 1 .doc (Gazette page), stored with `text_status = not_extracted`. All other files are PDFs.
- **Pages needing OCR in CDSCO files: 2,519** (hub 2,171 incl. 1,516 in the Alerts tab; Gazette page 422 — mostly
  pre-2017 scans); 218 CDSCO files are fully scanned and 62 partly.
- **Approved Data** has no files: its 5 links point to the online system `cdscomdonline.gov.in` (lists of notified
  bodies, test labs, approved devices, risk-classification approvals) — web applications, not documents; not scraped.
- Many hub items are typed `other` (+ needs_review): workshop notes, photos, user manuals, lists — no type rule fits.

### Newer pages in the site menu (checked, not scraped)

| Page | Rows | Newest | Notes |
|---|---|---|---|
| /en/Notifications/Alerts/ (= /en/Alerts/) | 300 | 18 Sep 2026 | Site-wide alerts (spurious/NSQ lists incl. devices): far newer than the hub's Alerts tab (May 2023) |
| /en/Notifications/Circulars/ | 254 | 7 Dec 2026 | Has the Risk Classification Module circular (5 Dec 2025) and the subsequent importer circular |
| /en/Notifications/Public-Notices/ | 835 | 15 Dec 2026 | Fuller than the hub tab (149); 152 device-related titles |
| /en/Medical-Device-Diagnostics/InVitro-Diagnostics/ | 5 / 20 / 71 / 11 | 9 Oct 2026 | Separate IVD hub with the same 4 tabs |

### Known items

| Item | Found? | Where / detail |
|---|---|---|
| Neutral Code for exports, 9 Apr 2025 | found | Hub, Public Notices: "Provision for system auto-generated Neutral code by the manufacturer for the export purpose", release 9 Apr 2025 (two rows/files; one typed notice, one other) |
| Cardiovascular classification list, Apr 2025 | **draft only** | Hub, Public Notices: "Draft risk based classification list Cardiovascular and Neurological dated 01 04 2025 for stakeholder comments" (draft = true). No final Apr 2025 list is listed on the hub or the site-wide Public Notices page; the older final is "Classification … Cardiovascular" of 26 Jul 2021 |
| Subsequent importer circular, 15 Sep 2025 | found | Hub, Public Notices: "Separate provision for subsequent Importer in Online system for Medical Devices", release 15 Sep 2025 (typed `other`: title does not say circular; also on the Circulars page) |
| Merged classification list, 15 Oct 2025 | found | Hub, Public Notices: "Merged existing Medical Devices risk-classification" (release shown as 1 Jan 2025); classification_list, in_scope; tables not parsed (step 5) |
| Draft medical device software guidance, 21 Oct 2025 | **missing** | Not listed on the hub or the site-wide Public Notices page; both show only the final "Guidance document on Medical Device Software under MDR-2017" (release 21 Jul 2026), which is stored. The draft appears to have been replaced. |
| Risk Classification Module circular, 4 Dec 2025 | **missing (not on the scraped pages)** | Listed only on the site-wide Circulars page ("New provision for Risk Classification of Medical Devices on the CDSCO Online System", release 5 Dec 2025), which is not a step-4 source |
| S.O. 6380(E), 20 Nov 2026 | found, attached | CDSCO Gazette page row → the existing e-Gazette document (byte-identical file, so one file); no duplicate |

### Cross-check with e-Gazette

**On CDSCO (numbered, dated 2017+) but not in our e-Gazette data: 2 of 364** (362 match):

| Number | Date | Relevance | CDSCO title | Ministry / part / edition in the PDF header |
|---|---|---|---|---|
| S.O. 3609(E) | 2017-11-14 | out_of_scope | G.S.R 3609(E) | ? / 3(ii) / EXTRAORDINARY |
| G.S.R. 69 | 2018-02-09 | out_of_scope | 2018.03.07_Final GSR 76_ Notification of Medical Device Officers (MDO) | MINISTRY OF HOME AFFAIRS / 3(i) / WEEKLY |

- **S.O. 3609(E), 14 Nov 2017** (CDSCO titles it "G.S.R 3609(E)"): the text layer is almost all Hindi and the ministry
  cannot be read in English; it is not in the MoHFW Extraordinary 3(ii) listing, so it is most likely **another
  ministry's** order. Out of scope.
- **G.S.R. 69 / G.S.R. 76** (CDSCO title "Final GSR 76 … Medical Device Officers"): a **Weekly** gazette (Part II
  Sec 3(i)) holding a Home Affairs corrigendum (G.S.R. 69) and the MoHFW **ORDER G.S.R. 76 of 7 Mar 2018** appointing
  Medical Device Officers (in_scope). Weekly gazettes are not in our e-Gazette search (step 3), so this device order
  is known only through CDSCO.

**in_scope on e-Gazette but not on CDSCO: 4 documents** (recruitment rules and inspector designations, which CDSCO does not list on these two pages):

| Number | Date | Title |
|---|---|---|
| G.S.R. 689(E) | 2024-11-06 | Ministry of Health and Family Welfare, Directorate General of Health Services, C |
| G.S.R. 260(E) | 2025-04-25 | Publication of Gazette notification in Extraordinary gazette of India. |
| S.O. 2945(E) | 2026-06-03 | Notification of Drugs Inspectors Medical Devices in CDSCO under Section 21 of D  |
| S.O. 3509(E) | 2026-06-24 | Notification regarding Designation of Drugs Inspectors (Medical Devices) of CDSC |

### Device documents from before 2017 (CDSCO, in_scope or needs_review)

183 documents before 2017 that are in_scope or need review. Most are **scanned** gazette copies (needs_ocr), so their number and date are not read yet and
relevance is needs_review; the list below uses CDSCO's titles and release dates.

<details><summary>Full list</summary>

| Number | Date (PDF) | CDSCO release | Relevance | Text | CDSCO title |
|---|---|---|---|---|---|
| - | - | release 1989-Jun-17 | needs_review | needs_ocr | G.S.R. 365(E) |
| - | - | release 2002-Aug-07 | needs_review | needs_ocr | G.S.R. 600(E) |
| - | - | release 2002-Aug-27 | needs_review | needs_ocr | GSR_601_E_27-08-2002 |
| - | - | release 2005-Jul-28 | needs_review | needs_ocr | 28th July 2005(GSR 510 (E)) |
| - | - | release 2005-Jun-30 | needs_review | needs_ocr | 30th June 2005(GSR 431 (E)) |
| - | - | release 2005-Oct-06 | needs_review | needs_ocr | 6th Oct 2005(SO 1468 (E) regarding sterile devices intended for exteranl or internal use i |
| - | - | release 2005-Oct-06 | needs_review | needs_ocr | S.O 1468(E) |
| - | - | release 2005-Oct-07 | needs_review | needs_ocr | 7th Oct 2005(GSR 627 (E)) |
| - | - | release 2005-Oct-07 | needs_review | needs_ocr | G.S.R 627(E) |
| - | - | release 2006-Mar-16 | needs_review | needs_ocr | 16th March 2006(GSR 160 (E)) |
| - | - | release 2007-Feb-02 | needs_review | needs_ocr | 2nd February 2007(G.S.R 62(E)) |
| - | - | release 2007-Feb-02 | needs_review | needs_ocr | 2nd February 2007 (G.S.R. 63(E)) |
| - | - | release 2008-Apr-16 | needs_review | needs_ocr | April 16,2008 (G.S.R.207) |
| - | - | release 2008-Feb-17 | in_scope | text | Import Registration Certificates for Medical Devices issued 2006-2008 |
| - | - | release 2008-Jul-05 | needs_review | needs_ocr | July 5,2008 (G.S.R 364) |
| - | - | release 2009-Dec-11 | needs_review | needs_ocr | Dec_11,2009(G.S.R_884(E) |
| - | - | release 2009-Dec-22 | needs_review | needs_ocr | Dec22,2009(G.S.R_917(E) |
| - | - | release 2009-Feb-17 | in_scope | partial | Import Registration Certificates for Medical Devices issued 2009 |
| - | - | release 2009-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2009 |
| - | - | release 2009-Jan-22 | needs_review | needs_ocr | G.S.R 46(E) dated 22.01.2009 Drugs and Cosmetics First Amendment Rules 2009 |
| - | - | release 2009-Jan-22 | needs_review | needs_ocr | G.S.R 45(E) dated 22.01.2009 Drugs and Cosmetics First Amendment Rules 2009 |
| - | - | release 2009-Jun-16 | needs_review | needs_ocr | June 16,2009 (G.S.R.355) |
| - | - | release 2009-Jun-16 | needs_review | needs_ocr | June 16, 2009 (G.S.R.354) |
| - | - | release 2009-Sep-09 | needs_review | text | Sept_9,2009(G.S.R_651(E) |
| - | - | release 2009-Sep-15 | needs_review | needs_ocr | Sept 15,2009(G.S.R 677 E) |
| - | - | release 2010-Apr-20 | needs_review | text | List of Notified Medical devices |
| - | - | release 2010-Feb-17 | in_scope | text | Import Registration Certificates for Medical Devices issued 2010 |
| - | - | release 2010-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2010 |
| - | - | release 2010-Jan-21 | needs_review | needs_ocr | Jan21,2010(G.S.R_45(E) |
| - | - | release 2010-May-19 | needs_review | needs_ocr | May 19,2010(G.S.R_426 E) |
| - | - | release 2010-Nov-12 | needs_review | needs_ocr | Nov 12, 2010 (G.S.R 910E) |
| - | - | release 2011-Apr-08 | needs_review | needs_ocr | April 8, 2011 (S.O 722 (E) |
| - | - | release 2011-Dec-27 | needs_review | needs_ocr | December 27, 2011 (GSR 899(E) |
| - | - | release 2011-Feb-10 | needs_review | needs_ocr | Drugs Prohibited vide Gazette notification, Feb 10, 2011 (G.S.R.82(E)) |
| - | - | release 2011-Feb-17 | in_scope | partial | Import Registration Certificates for Medical Devices issued 2011 |
| - | - | release 2011-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2011 |
| - | - | release 2011-Feb-17 | in_scope | text | CARDIOVASCULAR ORDER |
| - | - | release 2011-Feb-17 | in_scope | text | DENTAL ORDER |
| - | - | release 2011-Feb-17 | in_scope | text | OPHTHALMIC ORDER |
| - | - | release 2011-Jan-19 | needs_review | needs_ocr | Jan 19, 2011 (G.S.R 40 (E)) |
| - | - | release 2011-Jan-24 | needs_review | needs_ocr | Jan 24, 2011 (G.S.R 45 (E)) |
| - | - | release 2011-Jul-21 | needs_review | needs_ocr | July 21, 2011, (GSR 557 (E) |
| - | - | release 2011-Jun-02 | needs_review | needs_ocr | June 2, 2011, (GSR 425 (E) |
| - | - | release 2011-Mar-16 | needs_review | needs_ocr | Notification, Mar 16, 2011 (G.S.R. 218 (E) |
| - | - | release 2011-Mar-30 | needs_review | needs_ocr | Notification - Extension of Import registration - Gazette notification G.S.R. 263(E), Mar  |
| - | - | release 2011-May-10 | in_scope | text | MDAC of Reporductive and Urology |
| - | - | release 2011-May-10 | in_scope | text | MDAC of General Expert Pool |
| - | - | release 2011-May-10 | in_scope | text | MDAC Miscellaneous Devices |
| - | - | release 2011-May-10 | in_scope | text | MDAC of Orthopedic |
| - | - | release 2011-May-10 | in_scope | text | MDAC Cardiovascular order dated 10 May 2011 |
| - | - | release 2011-May-10 | in_scope | text | MDAC Dental |
| - | - | release 2011-May-10 | in_scope | text | MDAC of Ophthalmic |
| - | - | release 2011-May-30 | needs_review | needs_ocr | May 30, 2011 (GSR 418 (E) |
| - | - | release 2011-Nov-03 | needs_review | needs_ocr | November 3, 2011 ( S.O. 2496(E) |
| - | - | release 2011-Nov-07 | needs_review | needs_ocr | Clarification for import of pre-filled syringe |
| - | - | release 2011-Nov-18 | needs_review | needs_ocr | Nov 18, 2011 (GSR 821(E)) |
| - | - | release 2011-Oct-04 | needs_review | text | Clarification on regulation of staplers |
| - | - | release 2011-Oct-12 | needs_review | needs_ocr | October 12, 2011 (GSR 752 (E)) |
| - | - | release 2011-Sep-29 | needs_review | needs_ocr | Sept 29, 2011 (GSR 733(E)) |
| - | - | release 2012-Feb-17 | in_scope | text | Import Registration Certificates for Medical Devices issued 2012 |
| - | - | release 2012-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2012 |
| - | - | release 2012-Feb-17 | in_scope | text | REPRODUCTIVE & UROLOGY ORDER |
| - | - | release 2012-Feb-17 | in_scope | text | GENERAL ORDER |
| - | - | release 2012-Feb-17 | in_scope | text | MISCELLANEOUS ORDER |
| - | - | release 2012-Feb-17 | in_scope | text | ORTHOPAEDIC ORDER |
| - | - | release 2012-Jan-17 | needs_review | needs_ocr | January 17,2012 (GSR 28(E) |
| - | - | release 2012-Jul-13 | needs_review | needs_ocr | Clarification reg NOC to import of diagnostics kit or reagent for ROU dated 13.07.2012 |
| - | - | release 2012-Jul-17 | needs_review | needs_ocr | July 17, 2012 (GSR 575(E)) |
| - | - | release 2012-Jul-17 | needs_review | needs_ocr | July 17, 2012 (GSR 574(E)) |
| - | - | release 2012-Jul-17 | needs_review | needs_ocr | July 17, 2012 (GSR 573(E)) |
| - | - | release 2012-Jul-17 | needs_review | needs_ocr | July 17, 2012 (GSR 572(E) |
| - | - | release 2012-Mar-05 | in_scope | text | Regulation of import and manufacture of certain medical devices covered under the Categori |
| - | - | release 2012-Mar-20 | needs_review | needs_ocr | March 20, 2012 (GSR 228(E)) |
| - | - | release 2012-Mar-29 | needs_review | needs_ocr | 2012.03.29_S.O. 652(E)_Dr. M.F.A. Beg, SSO, CDL, Kolkata_Signing Authority_COA |
| - | - | release 2012-Mar-30 | needs_review | needs_ocr | March 30, 2012 (GSR 270(E) |
| - | - | release 2012-Nov-08 | needs_review | needs_ocr | November 08,2012 ( G.S.R 816 (E) ) |
| - | - | release 2012-Nov-30 | needs_review | needs_ocr | 2012.11.30_S.O. 2810(E)_Notification of GA of CDL Kolkata |
| - | - | release 2012-Nov-30 | needs_review | text | 2012.11.30_ S.O. 2808 (E) GA notification at CDTL Mumbai |
| - | - | release 2012-Oct-05 | needs_review | needs_ocr | Octboer 05.10.2012(G.S.R 748(E)) |
| - | - | release 2012-Oct-19 | needs_review | needs_ocr | 2012.10.19_S.O. 2527(E)_Notification of Subrat Kumar CDL kolkata |
| - | - | release 2012-Sep-29 | needs_review | needs_ocr | September 29,2012 (G.S.R. 733(E)) |
| - | - | release 2013-Aug-30 | needs_review | needs_ocr | August 30.08.2013 GSR 588 (E) |
| - | - | release 2013-Dec-09 | needs_review | needs_ocr | ASR XL Acetabular System & DePuy ASR Hip Resurfacing System |
| - | - | release 2013-Dec-10 | needs_review | needs_ocr | HT Connect Peripheral Guidewire |
| - | - | release 2013-Dec-10 | needs_review | needs_ocr | ECHELON Endoscopic Liner Cutter Reloads Black(ECR60T) |
| - | - | release 2013-Dec-10 | needs_review | needs_ocr | ONYX Liquid Embolic System |
| - | - | release 2013-Dec-11 | needs_review | needs_ocr | LPS Lower Extremity Dovetail IntercalaryComponent |
| - | - | release 2013-Dec-11 | needs_review | needs_ocr | Cancellous Bone Screws (A Component of the Hip System) |
| - | 2012-10-31 | release 2013-Dec-17 | in_scope | text | Guidance Document on Common Submission Format for Registration/ Re-Registration of Notifie |
| - | - | release 2013-Dec-23 | needs_review | needs_ocr | Dec 23.12.2013 GSR 3793(E) |
| - | - | release 2013-Dec-23 | needs_review | needs_ocr | S.G 3793(E) |
| - | - | release 2013-Feb-01 | needs_review | needs_ocr | Feb 01.02.2013 (GSR 63 E) |
| - | - | release 2013-Feb-08 | needs_review | needs_ocr | Feb 08.02.2013 (GSR 72(E) |
| - | - | release 2013-Feb-17 | needs_review | needs_ocr | Cardiovascular MDAC |
| - | - | release 2013-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2013 |
| - | - | release 2013-Feb-17 | in_scope | text | Import Registration Certificates for Medical Devices issued 2013 |
| - | - | release 2013-Jan-24 | needs_review | needs_ocr | January 24.01.2013 (GSR 43E) |
| - | - | release 2013-Jan-30 | needs_review | needs_ocr | January 30.01.2013 (GSR 53 E) |
| - | - | release 2013-Jul-31 | needs_review | needs_ocr | July 31.07.2013 GSR 520(E) |
| - | - | release 2013-Jun-07 | needs_review | needs_ocr | June 07.06.2013 G.S.R 364 (E) |
| - | - | release 2013-Jun-18 | needs_review | needs_ocr | June 18.06.2013 G.S.R 379(E) |
| - | - | release 2013-Jun-18 | needs_review | needs_ocr | June 18.06.2013 G.S.R 377(E) |
| - | - | release 2013-Jun-18 | needs_review | needs_ocr | June 18.06.2013 G.S.R 378(E) |
| - | - | release 2013-May-23 | needs_review | not_extracted | May 23.05.2013 (GSR 332(E) |
| - | - | release 2013-Nov-07 | needs_review | needs_ocr | Nov 07.11.2013 GSR 724(E) |
| - | - | release 2013-Oct-24 | needs_review | needs_ocr | Nov24.11.2013 GSR 702 (E) |
| G.S.R. 703(E) | 2013-10-24 | release 2013-Oct-24 | in_scope | text | October 24.10.2013 GSR 703(E) |
| - | - | release 2014-Dec-12 | needs_review | needs_ocr | Dec 12 2014 GSR 889(E) |
| - | - | release 2014-Dec-22 | needs_review | needs_ocr | Dec 22 2014 GSR 908(E) |
| - | - | release 2014-Dec-22 | needs_review | needs_ocr | G.S.R. 908 (E) dated 22.12.2014 |
| - | - | release 2014-Dec-29 | needs_review | needs_ocr | Dec 29 2014 SO 3298(E) |
| - | - | release 2014-Feb-10 | needs_review | text | Form 44 |
| - | - | release 2014-Feb-13 | needs_review | needs_ocr | February 13.02.2014 G.S.R 86 (E) |
| - | 2012-10-31 | release 2014-Feb-17 | in_scope | text | Guidance Document on Application for Grant of License in Form-28 for Manufacture of Medica |
| - | - | release 2014-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2014 |
| - | - | release 2014-Feb-17 | needs_review | needs_ocr | Dental MDAC |
| - | - | release 2014-Feb-17 | in_scope | text | Import Registration Certificates for Medical Devices issued 2014 |
| - | - | release 2014-Jan-04 | needs_review | needs_ocr | MEDICAL DEVICE ALERT FOR PRODUCT "HT Connect Peripheral Guidewire |
| - | - | release 2014-Jan-15 | needs_review | needs_ocr | Confidence Spinal Cement System |
| - | - | release 2014-Jan-17 | needs_review | needs_ocr | Jan 17.01.2014 G.S.R. 29 (E) |
| - | - | release 2014-Jul-09 | needs_review | needs_ocr | Office Order dated 09.07.2014 Clarification for regulation of Medical devices under the pr |
| - | - | release 2014-Jun-30 | in_scope | text | Form 12 |
| - | - | release 2014-May-05 | needs_review | needs_ocr | May 5 2014 G.S.R 311(E) |
| - | - | release 2014-May-05 | needs_review | needs_ocr | May 5.2014 G.S.R. 310(E) |
| - | - | release 2014-May-05 | needs_review | needs_ocr | May 5.2014 G.S.R.312(E) |
| - | - | release 2014-May-21 | needs_review | needs_ocr | Animal Testing Ban-GSR 346(E) |
| - | - | release 2014-May-21 | needs_review | needs_ocr | May 21 2014 G.S.R 346(E) |
| G.S.R. 690(E) | 2014-09-25 | release 2014-Sep-25 | in_scope | text | G.S.R 690(E) |
| G.S.R. 690(E) | 2014-09-25 | release 2014-Sep-25 | in_scope | text | Sep 25 2014 GSR 690(E) |
| - | - | release 2015-Apr-15 | needs_review | needs_ocr | April 15 2015 GSR 289(E) |
| - | - | release 2015-Aug-19 | in_scope | text | Revised Schedule MIII For Finalized by sub committee of DTAB |
| - | - | release 2015-Aug-20 | needs_review | needs_ocr | August 20 2015 GSR 648(E) |
| - | - | release 2015-Dec-05 | in_scope | text | Minutes of the Meeting held on 05.12.2015 |
| - | - | release 2015-Dec-08 | needs_review | needs_ocr | Clarification for import of in Bulk form in Sutures |
| - | - | release 2015-Feb-03 | needs_review | needs_ocr | Feb 3 2015 GSR 69(E) |
| - | - | release 2015-Feb-03 | needs_review | needs_ocr | Feb 3 2015 GSR 68(E) |
| - | - | release 2015-Feb-05 | needs_review | needs_ocr | Feb 5 2015 GSR 74(E) |
| - | - | release 2015-Feb-05 | needs_review | needs_ocr | Feb 5 2015 GSR SO 375(E) |
| - | - | release 2015-Feb-05 | needs_review | needs_ocr | Feb 5 2015 GSR SO 376(E) |
| - | 2013-02-21 | release 2015-Feb-10 | in_scope | text | Frequently asked Question on registration and import of medical devices in India |
| - | - | release 2015-Feb-14 | needs_review | needs_ocr | Latter to All state/UT Drugs Controllers regarding Availabilty of diagnostic Kits, Drugs u |
| - | - | release 2015-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2015 |
| - | - | release 2015-Feb-17 | in_scope | text | Import Registration Certificates for Medical Devices issued 2015 |
| - | - | release 2015-Feb-17 | in_scope | text | Form 9 |
| - | - | release 2015-Feb-17 | needs_review | needs_ocr | Feb 17 2015 GSR 107(E) |
| - | - | release 2015-Feb-18 | in_scope | text | REQUIREMENTS FOR CONDUCTING CLINICAL TRIALS OF MEDICAL DEVICES IN INDIA |
| - | - | release 2015-Jan-16 | needs_review | needs_ocr | Jan 16 2015 GSR 38(E) |
| - | - | release 2015-Jul-15 | needs_review | needs_ocr | July 17 2015 GSR 559(E) |
| - | - | release 2015-Jul-17 | needs_review | needs_ocr | July 17 2015 GSR 558(E) |
| - | - | release 2015-Jul-21 | in_scope | text | Revised Pre-Screening checklist for acceptability of application of Medical Device and Inv |
| - | - | release 2015-Jul-31 | needs_review | needs_ocr | July 31 2015 GSR 611(E) |
| - | - | release 2015-Jun-03 | needs_review | needs_ocr | June 3 2015 GSR 449(E) |
| - | - | release 2015-Jun-16 | needs_review | needs_ocr | June 16 2015 S.O 1597(E) |
| - | - | release 2015-Mar-18 | needs_review | needs_ocr | March 18 2015 GSR 203(E) |
| - | - | release 2015-Mar-25 | needs_review | needs_ocr | March 25 2015 GSR 224(E) |
| - | - | release 2015-Mar-30 | needs_review | needs_ocr | March 30 2015 SO 873(E) |
| - | - | release 2015-Mar-30 | needs_review | needs_ocr | Notification for different banks-GSR 873(E) |
| - | - | release 2016-Apr-21 | in_scope | text | Extending the validity of Free Sale certificate for notified medical devices |
| - | - | release 2016-Feb-16 | needs_review | needs_ocr | Acceptance Criteria for test and Examination of Blood Glucose Test Trips and Analyzer base |
| - | 2016-10-13 | release 2016-Feb-17 | in_scope | text | List of Licensed indigenous Manufacturers of Medical Devices Year 2016 |
| - | - | release 2016-Feb-17 | needs_review | text | Miscellaneous MDAC |
| - | - | release 2016-Feb-17 | in_scope | text | Import Registration Certificates for Medical Devices issued 2016 |
| - | - | release 2016-Feb-17 | in_scope | text | Medical Device Licensed Manufacturing units in Various State of India |
| - | 2012-10-31 | release 2016-Feb-17 | in_scope | text | Guidance Document on Common Submission Format for Import License in Form-10 of Notified Me |
| - | - | release 2016-Feb-17 | in_scope | text | Form 12A |
| - | - | release 2016-Feb-17 | needs_review | needs_ocr | Acceptance Criteria for test and Examination of Blood Glucose Test Trips and Analyzer base |
| - | - | release 2016-Feb-17 | needs_review | text | MDAC - REPRODUCTIVE & UROLOGY |
| - | - | release 2016-Feb-17 | needs_review | needs_ocr | MDAC - ORTHOPAEDIC |
| - | - | release 2016-Feb-17 | needs_review | text | MDAC - CARDIOVASCULAR |
| - | - | release 2016-Feb-17 | needs_review | text | MDAC - DENTAL |
| - | - | release 2016-Feb-23 | in_scope | text | Non- Compliance observed During Review Process of application for Registration & Import Li |
| - | - | release 2016-Jan-25 | needs_review | needs_ocr | January 25,2016 S.O 237(E) |
| - | 2016-06-29 | release 2016-Jun-17 | in_scope | text | GSR 640 (E) dated 29.06.2016 regarding Schedule - MIII - Requirement of QMS for Medical De |
| - | 2016-06-29 | release 2016-Jun-29 | in_scope | text | June 29 2016 GSR 640(E) |
| - | - | release 2016-Mar-04 | needs_review | needs_ocr | Notice regarding Launching of Online portal SUGAm for import and registration of Medical D |
| G.S.R. 312(E) | 2016-03-16 | release 2016-Mar-16 | needs_review | text | March 16 2016 GSR 312(E) |
| G.S.R. 357(E) | 2016-03-29 | release 2016-Mar-29 | in_scope | text | March 29 2016 GSR 357(E) |
| S.O. 1326(E) | 2016-04-05 | release 2016-May-04 | needs_review | text | 2016.05.04_S.O. 1326(E)_Notification for Government Analyst_Dr. Raman Mohan Singh, Dir, CD |
| G.S.R. 983(E) | 2016-10-17 | release 2016-Oct-17 | in_scope | text | October 17 2016 GSR 983(E) |
| - | - | release 2016-Oct-21 | in_scope | text | Medical Devices alert 21.10.2016 |
| - | 2012-10-31 | release 2017-Feb-17 | in_scope | text | Guidance document on application for grant of licence in Form-28 for manufacture of Medica |
| - | 2012-10-31 | release None | in_scope | text | Guidance1.pdf |
| - | 2016-10-13 | release None | in_scope | text | 2016 |

</details>

### Twenty random CDSCO documents compared with their PDFs (12 in scope)

| # | Doc | Number | Stored date | Type | Draft | Relevance | Number in PDF? | Date in PDF? | Relevance evidence in PDF? | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1787 | - | NULL | classification_list | True | in_scope | n/a | n/a | yes | match |
| 2 | 1828 | - | NULL | other | None | in_scope | n/a | n/a | yes | match |
| 3 | 1725 | - | NULL | alert | None | in_scope | n/a | n/a | yes | match |
| 4 | 1852 | - | NULL | faq | None | in_scope | n/a | n/a | yes | match |
| 5 | 1887 | - | NULL | other | None | in_scope | n/a | n/a | yes | match |
| 6 | 1749 | - | 2018-11-01 | guidance | None | in_scope | n/a | yes | yes | match |
| 7 | 1722 | - | 2019-05-20 | alert | None | in_scope | n/a | yes | yes | match |
| 8 | 1712 | - | NULL | other | None | in_scope | n/a | n/a | yes | match |
| 9 | 1697 | - | 2022-06-14 | alert | None | in_scope | n/a | yes | yes | match |
| 10 | 1853 | - | NULL | form | None | in_scope | n/a | n/a | yes | match |
| 11 | 1911 | - | NULL | classification_list | None | in_scope | n/a | n/a | yes | match |
| 12 | 1825 | - | NULL | other | None | in_scope | n/a | n/a | yes | match |
| 13 | 582 | S.O. 4412(E) | 2018-09-07 | order | None | out_of_scope | yes | yes | n/a | match |
| 14 | 749 | S.O. 4587(E) | 2018-09-07 | order | None | out_of_scope | yes | yes | n/a | match |
| 15 | 2147 | S.O. 828(E) | 2016-03-10 | order | None | out_of_scope | yes | yes | n/a | match |
| 16 | 2164 | S.O. 845(E) | 2016-03-10 | order | None | out_of_scope | yes | yes | n/a | match |
| 17 | 1783 | - | NULL | other | None | needs_review | n/a | n/a | yes | match |
| 18 | 805 | S.O. 4643(E) | 2018-09-07 | order | None | out_of_scope | yes | yes | n/a | match |
| 19 | 698 | S.O. 4536(E) | 2018-09-07 | order | None | out_of_scope | yes | yes | n/a | match |
| 20 | 630 | S.O. 4460(E) | 2018-09-07 | order | None | out_of_scope | yes | yes | n/a | match |

All 20 match. Most in-scope CDSCO notices print no machine-readable date, so their date stays NULL (never the
release date); for those, the check is the relevance evidence sentence, found in each PDF.

## Totals (main database)

```
[('in_scope', 241), ('needs_review', 244), ('out_of_scope', 1994)]
[('auto', 1516), ('needs_review', 963)]
country 1
source 4
scrape_run 25
source_window 250
source_item 1839
document 2479
file 1425
document_file 2841
file_page 15362
document_relation 109
needs_ocr pages (CDSCO files): 2519
types: [('order', 1609), ('rule', 483), ('other', 196), ('notice', 45), ('form', 42), ('alert', 36), ('classification_list', 35), ('guidance', 16), ('faq', 8), ('circular', 5), ('gazette_notification', 4)]
```

## Failed, not tested, or worth knowing

- **Not collected (out of this step's scope):** the site-wide Circulars, Public Notices and Alerts pages and the IVD
  hub — fuller and newer than the device hub (see above); the 5 `cdscomdonline.gov.in` lists; Weekly gazettes.
- **OCR:** 2,519 CDSCO pages need OCR; most pre-2017 gazette copies and the Alerts tab are scans, so their numbers,
  dates and relevance are not read.
- **Types:** 196 documents are `other` (needs_review) where no type rule fits.
- **G.S.R. 1074(E) of 30 Oct 2018** ("Prohibition of import of Rapid Diagnostic …") is out_of_scope by the keyword
  rules (its text does not say "medical device" or "in vitro diagnostic") — possibly a device-related order to review.
- **Hindi dates** in the two Hindi-only corrigenda are not read.
- **Not tested live:** a captcha (none met); the iframe fallback beyond the one case found.
- Classification tables are **not parsed** (step 5).
