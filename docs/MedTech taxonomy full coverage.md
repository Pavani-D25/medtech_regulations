# Build MedTech RegTrack on a two-axis taxonomy

**Short answer:** To turn RegTrack into a MedTech tracker for the Regzy partnership, the pipeline (scrapers → SHA-256 file store → PDF pipeline → PostgreSQL + pgvector → local Qwen → React portal) barely changes, but the domain layer grows a lot. The old 14-group draft should be replaced by a **two-axis taxonomy of 46 groups**: **30 technical / product-safety groups (about 254 sub-topic rows)** that say what the device must achieve, and **16 legal / process / lifecycle groups (about 219 sub-topic rows plus 4 market summaries)** that say what the company must file, report and keep. A document gets tagged on both axes. Applicability ("does this document matter for this device?") comes from a **device profile of about 30 attributes** (body contact, duration, sterile, software, connectivity, animal tissue and so on) plus **nine code systems** (FDA product code and panel, EMDN, GMDN, CDSCO class lists, MDR/IVDR classification rules, EU notified-body scope codes, IMDRF SaMD categories and adverse-event terms, and HS/ICS trade codes). Every incoming file is also classified by **document type, legal force (six codes from binding law to enforcement action) and lifecycle state** (draft, final, amended, corrected, superseded, withdrawn), using ID patterns such as FR document numbers, CELEX numbers, "MDCG YYYY-N rev.X" and India's "G.S.R. NNN(E)". From Regzy we need **36 items**, 19 of them blocking, with the device profiles, a gold set of past impact assessments, their templates and named reviewers being the most important. The 30-day pilot should be judged against agreed Go/No-Go thresholds, with **zero missed critical changes** as the hard stop. December 2026 is a busy month: the European Parliament adopted its position on the MDR/IVDR targeted revision on **16 Dec 2026** (it is **not yet law**; trilogues start in 2027), the new EU Product Liability Directive applies to products placed on the market from **9 Dec 2026**, and the EU harmonised-standards list changed again on **9 Nov 2026**. Many standard editions and Indian rule numbers in the full tables come from background knowledge and are flagged; check them before showing them to clients.

**Flags used in this report**

| Flag | Meaning | What to do |
|---|---|---|
| ✅ | Checked this session against the cited page | Safe to use as seed data |
| 📖 | Points to the primary legal text (eCFR, EUR-Lex, CDSCO). The article, part or rule number comes from knowledge of that text and was not re-fetched | Spot-check the number before production |
| ⚠️ | Background knowledge (training to mid-2026). Very likely right, but not checked again | Check before showing in the product |
| ❓ | Uncertain, conflicting, or a known gap | Ask Regzy or check live |
| ★ | Topic is new compared with the earlier 14-group draft | — |

---

## December 2026 brings an EU reform vote, new liability rules and new standard editions

Before the taxonomy, here is what changed in the domain since the earlier draft. These items should be seeded as test cases, because a MedTech tracker that misses any of them would look wrong to Regzy on day one.

The biggest legal item is the **EU MDR/IVDR targeted revision (COM(2025)1023)**. The Commission proposed it on 16 Dec 2025. The Council agreed its general approach on **8 Dec 2026**, and the European Parliament voted its plenary position on **16 Dec 2026 (492–42–104)**. Trilogues have not started, and the Commission hopes to finish in early 2027 ([EU Perspectives](https://euperspectives.eu/2026/12/old-medical-device-certificates-expire-in-2027-eu-rushes-new-rules/)). The proposal would allow longer or open-ended certificates, PSURs every two years for class IIb/III, remote audits and fewer unannounced audits, breakthrough and orphan pathways, digital DoC and labelling, external PRRCs for micro and small firms, Class I as the default for software, mandatory cyber-incident reporting, a lighter Art 16 regime and sharing of in-house IVDs between hospitals ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)). Per EU Perspectives, the revision does not itself move the **31 Dec 2027 / 31 Dec 2028** legacy-device end dates, so that cliff is still real.

On standards, the EU added a second batch of harmonised standards to the MDR list in 2026. **Decision (EU) 2026/193** (28 Jan 2026) added EN ISO 14630:2024, 17665:2024, 18562-1…-4:2024, 21535/21536:2024, 80369-2:2024, 7197:2024 and others ([EUR-Lex 2026/193](https://eur-lex.europa.eu/eli/dec_impl/2026/193/oj/eng)). **Decision (EU) 2026/2479** (9 Nov 2026) added EN ISO 11137-1:2026, EN ISO 14155:2026, EN ISO 10993-6:2026 and -7:2026, EN ISO 15883-6:2026, EN ISO 4074:2026, EN IEC 60601-2-57:2026 and EN ISO 80369-1:2026, and removes the old 11137-1 and 14155 entries from **10 May 2028** ([EUR-Lex 2026/2479](https://eur-lex.europa.eu/eli/dec_impl/2026/2479/oj/eng/pdf)). In the US, FDA **Recognition List No. 066** (24 Aug 2026) added ISO 20417 2nd ed. (2026-03), ASTM F2503-26 (MR marking), ISO 7176-31:2023 (wheelchair Li-ion batteries), about 31 new dental/ENT entries and more ([Federal Register 2026-17229](https://www.govinfo.gov/content/pkg/FR-2026-08-24/html/2026-17229.htm)).

| Date | Item | Status on 17 Dec 2026 | Flag | Source |
|---|---|---|---|---|
| 2 Feb 2026 | FDA QMSR (21 CFR 820 incorporating ISO 13485:2016); CP 7382.850 replaced QSIT (30 Jan 2026) | In force | ✅ | [King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique) |
| Sep 2025 | FDA Computer Software Assurance (CSA) guidance final | In force; matters for validating RegTrack itself | ✅ | [FDA](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/computer-software-assurance-production-and-quality-system-software) |
| 25 May 2026 | FDA partial recognition of ISO 10993-1:2025 (clause 6.9 not recognised) | Recognised with transition | ✅ | [NAMSA](https://namsa.com/resources/blog/fda-recognition-iso-10993-12025/) |
| 28 May 2026 | EUDAMED Actor, UDI/Device, NB/Certificates, Market Surveillance modules mandatory | In force | ✅ | [Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026) |
| May 2026 | IEC 62304 ed.2 entered FDIS stage; publication expected late 2026 to mid 2027 | Pending | ✅ | [Critical Software](https://asd.criticalsoftware.com/en/newsroom/iec-62304-edition-2-changes-august-2026) |
| Jun 2026 | ISO/TS 24971-2:2026 (ISO 14971 applied to machine learning) published | Published | ✅ | [NSF](https://www.nsf.org/life-science-regulatory-news/medical-device-manufacturers-working-with-machine-learning-finally-iso-level-companion-iso-14971) |
| 14 Aug 2026 | India G.S.R. 743(E) and 744(E): "Certificate of Registration" definition, testing-lab fees in a new Ninth Schedule, outsourced sterilisation site licence on label (about 6 months later), Rule 63 extended to EU countries, QMS for Class A | Final; label duty ~Feb 2027 | ✅ | [TeamLease RegTech](https://teamleaseregtech.com/updates/article/58917/medical-devices-second-amendment-rules-2026/); [CDSCO Gazette](https://www.cdsco.gov.in/opencms/opencms/en/Notifications/Gazette-Notifications) |
| 24 Aug 2026 | FDA Recognition List 066 | Published | ✅ | [FR 2026-17229](https://www.govinfo.gov/content/pkg/FR-2026-08-24/html/2026-17229.htm) |
| 1 Oct 2026 | CDRH FY2027 proposed guidance list (A-list, B-list), shorter and focused on software and AI | Comment closed 30 Nov 2026 | ✅ | [FDA](https://www.fda.gov/medical-devices/guidance-documents-medical-devices-and-radiation-emitting-products/cdrh-proposed-guidances-fiscal-year-2027-fy-2027); [FDA Law Blog](https://www.thefdalawblog.com/2026/10/cdrhs-fy-2027-proposed-guidances-shorter-lists-focused-on-software-and-ai/) |
| Oct–Nov 2026 | New MDCG documents: 2026-4 rev.1 (SS(C)P in EUDAMED), 2026-6 (orphan IVD evidence), 2026-7 (TDAR/PSUR in EUDAMED); 2026-5 (UDI, Jul) | Published | ✅ | [EC MDCG page](https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en) |
| 9 Nov 2026 | Harmonised standards Decision (EU) 2026/2479 | In force; old entries go 10 May 2028 | ✅ | [EUR-Lex](https://eur-lex.europa.eu/eli/dec_impl/2026/2479/oj/eng/pdf) |
| 28 Nov 2026 | EUDAMED registration deadline for legacy devices still on sale | Passed | ✅ | [Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026) |
| 8 / 16 Dec 2026 | MDR/IVDR revision: Council general approach; EP plenary | Not law; trilogues 2027 | ✅ | [EU Perspectives](https://euperspectives.eu/2026/12/old-medical-device-certificates-expire-in-2027-eu-rushes-new-rules/) |
| 9 Dec 2026 | EU Product Liability Directive 2024/2853 applies (covers software and AI) | Applies to products placed on market after this date | 📖 | [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2024/2853/oj) |
| 14 Dec 2026 | Health Canada MDEL guidance GUI-0016 effective | In force | ✅ | [Canada.ca](https://www.canada.ca/en/health-canada/services/drugs-health-products/compliance-enforcement/establishment-licences/directives-guidance-documents-policies/dec-guidance-medical-device-establishment-licensing-0016.html) |
| 13 May 2027 | India DPDP Rules transition ends | Upcoming | ✅ | [Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486) |
| 26 May 2027 | IVDR class B and sterile class A: notified-body application deadline | Upcoming | ✅ | [HPRA](https://www.hpra.ie/regulation/medical-devices/manufacturers-and-authorised-representatives/ivdr-transitional-provisions) |
| 28 May 2027 | EUDAMED: NBs register pre-mandatory certificates | Upcoming | ✅ | [Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026) |
| 2 Aug 2027 | EU AI Act high-risk duties for AI in MDR/IVDR devices (original text); a Digital Omnibus delay is discussed | Upcoming, date may move | 📖❓ | [EUR-Lex AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) |
| 31 Dec 2027 / 2028 | MDR legacy devices end dates (class III and IIb implantables / others); IVDR class D ends 31 Dec 2027 | Upcoming cliff | ✅ | [EU Perspectives](https://euperspectives.eu/2026/12/old-medical-device-certificates-expire-in-2027-eu-rushes-new-rules/); [HPRA](https://www.hpra.ie/regulation/medical-devices/manufacturers-and-authorised-representatives/ivdr-transitional-provisions) |
| Late 2028 | IEC 60601-1 ed.4 first assembled CDV; publication 2029 or later | Far horizon | ✅ | [In Compliance](https://incompliancemag.com/the-iec-60601-family-of-standards-and-the-4th-edition-of-iec-60601-1/) |
| Apr 2030 | ISO 13485:2016 reconfirmed, unchanged until at least this date | Stable | ✅ | [TÜV Nord](https://www.tuev-nord.de/en/knowledge/standards-in-focus/iso-134852016-reconfirmed-standard-will-remain-unchanged-until-april-2030/) |

Two oddities need care. First, an FDA recall page retrieved in Dec 2026 says that under **Executive Order 14434** agencies are replacing "Artificial Intelligence" with "Super Intelligence" in their wording ([FDA recall page](https://www.fda.gov/medical-devices/medical-device-recalls-and-early-alerts/what-medical-device-recall)). This is unusual and unverified (❓), but if true the AI keyword list needs that synonym. Second, sources disagree on the FDA final PCCP guidance date for AI devices: the legal-process notes and Foley give **Dec 2024**, while CRS said Aug 2025 (❓, check the FDA guidance page).

---

## Two axes and 46 groups replace the 14-group draft

The earlier draft mixed "what the device must achieve" (biocompatibility, EMC) with "what the company must do" (510(k), PSUR) in one list of 14 groups. That works for search but breaks impact rules, because one document often touches both. ISO 10993-7:2026, for example, is a technical topic (EO residues) that triggers a process topic (update the technical file and possibly tell the notified body). The new design uses **two axes**. Axis T is technical/product safety, built by mapping FDA's **19 standards specialty areas** ([FR 2026-17229](https://www.govinfo.gov/content/pkg/FR-2026-08-24/html/2026-17229.htm)) and the MDR harmonised list onto the earlier draft. Axis L is legal, process and lifecycle, built from the US, EU and India rule books. Every document gets one or more T tags and one or more L tags. The FDA recognition-number prefix (for example "3-" for cardiovascular in recognition # 3-123) is a free, ready-made T tag for standards ([FDA Standards Search help](https://www.accessdata.fda.gov/scripts/cdrh/cfDocs/cfStandards/StandardsSearchAssistance.cfm)).

### The 30 technical groups

The full sub-topic tables, with meaning, key standards, keywords and "applies to" for every row, are in **Appendix A**. The overview below gives the anchor rules and the device-profile attributes that switch each group on.

| ID | Technical group | Rows | Anchor standards / rules (examples) | Switched on by (device attribute) |
|---|---|---|---|---|
| T-G1 | Quality management system | 8 | ISO 13485:2016; 21 CFR 820 (QMSR); MDR Annex IX; India Fifth Schedule | All devices |
| T-G2 | Risk management | 5 | ISO 14971:2019; ISO/TR 24971; ISO/TS 24971-2:2026 (ML); AAMI SW96 | All; ML adds sub-topic |
| T-G3 | Biological evaluation / biocompatibility | 16 | ISO 10993-1:2025 and parts 4, 5, 6, 7, 10–23; ISO 18562 | Body contact ≠ none |
| T-G4 | Software, SaMD, health software | 8 | IEC 62304 (ed.2 at FDIS); IEC 82304-1; MDR Rule 11; MDCG 2019-11 | Software = SiMD/SaMD |
| T-G5 ★ | AI / machine learning | 9 | AI Act 2024/1689; FDA PCCP; ISO/IEC 42001, 23894, 5259 | AI/ML = yes |
| T-G6 | Cybersecurity (technical) | 7 | FD&C §524B; IEC 81001-5-1; AAMI SW96; MDCG 2019-16 | Connectivity ≠ none |
| T-G7 ★ | Interoperability & data exchange | 6 | ISO/IEEE 11073; HL7 FHIR; DICOM; IEEE 1752.1 | Connectivity, imaging |
| T-G8 | Usability / human factors | 6 | IEC 62366-1; IEC 60601-1-6; AAMI HE75 | User interface; lay use |
| T-G9 | Electrical safety & essential performance | 9 | IEC 60601-1 ed.3.2; IEC 61010-1; IEC 62353 | Active = yes |
| T-G10 | EMC | 6 | IEC 60601-1-2 ed.4.1; ISO 14117; ISO 7176-21:2025 | Active = yes |
| T-G11 ★ | Wireless / RF & coexistence | 4 | RED 2014/53; FCC Parts 15/18/95; ANSI C63.27 | Wireless connectivity |
| T-G12 ★ | Collateral & environment of use | 6 | IEC 60601-1-8, -1-11, -1-12; IEC 60529 | Home/EMS use; alarms |
| T-G13 | Sterilisation & sterility assurance | 14 | ISO 11135, 11137-1:2025, 17665:2024, 11737, 13408 | Sterile ≠ non-sterile |
| T-G14 | Packaging, shelf life & transport | 8 | ISO 11607-1/-2 + A1:2023; ASTM F1980; ASTM D4169; PPWR | Sterile; expiry; all shipped |
| T-G15 | Reprocessing, cleaning & reuse | 6 | ISO 17664-1/-2; AAMI ST98; ISO 15883-6:2026; MDR Art 17 | Use = reusable |
| T-G16 ★ | Materials, chemicals, substances of concern | 11 | MDR Annex I §10.4; REACH; RoHS; latex rules | CMR/ED, latex, phthalates, metals |
| T-G17 ★ | Combination products & drug–device | 7 | 21 CFR 3/4; MDR Art 117; ISO 11608 | Medicinal substance; drug–device |
| T-G18 ★ | Animal / human tissue & biologics | 5 | Reg 722/2012; ISO 22442; 21 CFR 1271 | Animal or human tissue |
| T-G19 ★ | Radiation-emitting devices | 9 | 21 CFR 1000–1050; IEC 60601-1-3; IEC 60825-1; IEC 63465:2026 | Emits radiation |
| T-G20 ★ | MRI safety | 7 | ASTM F2503-26; F2052; F2182; ISO/TS 10974 | Implant; MR exposure |
| T-G21 ★ | Environment, batteries & end of life | 6 | WEEE; Battery Reg 2023/1542; IEC 62133-2; UN 38.3 | Electronics, battery |
| T-G22 ★ | Nanomaterials | 3 | MDR Rule 19; ISO/TR 10993-22; ISO 21362:2026 | Nanomaterial |
| T-G23 ★ | Additive manufacturing & custom-made | 5 | ISO/ASTM 52900; MDR Art 52(8), Annex XIII | AM process; custom-made |
| T-G24 | Mechanical, implant & performance testing | 11 | ISO 14630:2024; ISO 14708; ISO 5840 + AMD1:2025 | Implantable |
| T-G25 ★ | Metrology / measuring function | 6 | MDR Annex I §15; ISO 81060-2; ISO 80601-2-61 | Measuring function |
| T-G26 | IVD-specific technical | 11 | IVDR; CLSI EP series; ISO 20916; ISO 15197 | IVD = yes |
| T-G27 ★ | Labelling, symbols, UDI & IFU | 5 | ISO 20417 2nd ed. 2026; ISO 15223-1; 21 CFR 801/830 | All devices |
| T-G28 ★ | Connectors & misconnections | 7 | ISO 80369-1:2025 / EN 2026; 80369-2…-7 | Small-bore connectors |
| T-G29 ★ | Product-specific "vertical" families | 35 | ISO 80601-2-x, IEC 60601-2-x, ISO 7176, ISO 4074:2026 … | FDA product code / EMDN group |
| T-G30 ★ | Special populations & use contexts | 8 | Paediatric guidance; Annex XVI CS 2022/2346; PLD 2024/2853 | Paediatric, lay, Annex XVI |

### The 16 legal, process and lifecycle groups

Full tables, with US, EU and India rules, documents, keywords and deadlines for each of the 219 rows, are in **Appendix B**. The overview shows why these groups carry most of the dated obligations a client cares about.

| ID | Legal / process group | Rows | Main rules | Typical dated items |
|---|---|---|---|---|
| L-1A | US FDA premarket pathways | 25 | 21 CFR 807, 814, 860; FD&C §513, 515B, 515C | MDUFA goals (90/150/180 days); AI hold 180 days |
| L-1B | EU MDR/IVDR conformity assessment | 23 | MDR Art 51–60, Annexes VIII–XI | NB surveillance ≥ yearly; certificate ≤5 years |
| L-1C | India CDSCO licensing | 19 | MDR 2017 forms MD-3/5, MD-7/9, MD-14/15, MD-22/23 | Retention fee every 5 years |
| L-2A | Technical documentation & design file | 9 | MDR Annex II/III; QMSR; India DMF/PMF | Records ≥10 years (EU; 15 implants) |
| L-2B | Labelling, IFU, eIFU, language | 8 | 21 CFR 801; MDR Annex I Ch III; eIFU Reg 2025/1234; India Rule 44 | India sterilisation label ~Feb 2027 |
| L-2C | UDI & device databases | 9 | 21 CFR 830; MDR Art 27–31; Decision 2025/2371 | EUDAMED 28 May 2026 / 28 Nov 2026 / 28 May 2027 |
| L-3 | Economic operators & establishment | 17 | MDR Art 10–16, 22; 21 CFR 807; DPCO | US registration Oct–Dec; Art 10a 6-month notice |
| L-4 | Clinical evidence | 20 | MDR Art 61–82, Annex XIV/XV; 21 CFR 812/50/56; ISO 14155 | EU safety reports 2/7 days; IDE 30 days |
| L-5 | PMS, vigilance, field actions, recalls | 22 | MDR Art 83–92; 21 CFR 803/806/7/810/822; MvPI | EU 2/10/15 days; US 30 days / 5 work days |
| L-6 | QMS, inspections & enforcement | 20 | QMSR; CP 7382.850; MDR Art 93–100 | 483 response 15 business days |
| L-7 | Special categories & borderline | 19 | MDR Art 5(5), 17, 52(8), Annex XVI; LDT rescission | LDT rule rescinded 19 Sep 2025 |
| L-8 | Cross-sector laws | 15 | AI Act; GDPR/HIPAA/DPDP; PLD; CRA exclusion; NIS2 | PLD 9 Dec 2026; DPDP 13 May 2027 |
| L-9 | Transition & legacy | 13 | Reg 2023/607; Reg 2024/1860; COM(2025)1023 | 31 Dec 2027 / 2028 / 2029 |
| L-10 | Other markets (UK, Canada, Australia, Japan) | 4 | UK MDR 2002; SOR/98-282; TG Act; PMD Act | GB 15-day incident reports since 16 Jun 2025 |
| L-X1 | Fees & timelines (cross-cutting tag) | — | MDUFA, CDSCO schedules, NB fees | Fiscal-year fee changes |
| L-X2 | Cybersecurity process (cross-cutting tag) | — | §524B post-market, proposed EU cyber incident duty, NIS2, CERT-In | Incident clocks (24 h / 72 h) |

Three verified facts show why Axis L must be time-aware. The US QMSR dropped the terms DHF, DMR and DHR from the regulation, and FDA investigators can now ask for internal-audit, supplier-audit and management-review records ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)), so keyword lists must keep **both the old and the new words** to match older documents. The 2024 FDA LDT rule was vacated in March 2025 and formally rescinded by FR publication on 19 Sep 2025 ([MedTech Dive](https://www.medtechdive.com/news/FDA-rescinds-LDT-final-rule/760645/)), so that topic should be tagged "rescinded, monitor only" rather than deleted. And since 16 June 2025, GB requires serious-incident reports within **15 days** and FSNs sent to MHRA before issue ([GOV.UK](https://www.gov.uk/government/news/first-major-overhaul-of-medical-device-regulation-comes-into-force-across-great-britain)).

### How the old 14 groups map to the new ones

Nothing from the earlier draft is lost. Each old group splits into one or more new ones, which keeps old tags usable during migration.

| Old group (14-group draft) | New group(s) |
|---|---|
| G1 Quality system | T-G1, L-6 |
| G2 Risk management | T-G2 |
| G3 Biocompatibility | T-G3, T-G16 |
| G4 Software / SaMD / AI | T-G4, T-G5, L-7 (7.13), L-8 (8.1 AI Act) |
| G5 Usability | T-G8 |
| G6 Electrical safety / EMC | T-G9, T-G10, T-G11, T-G12 |
| G7 Sterilisation & packaging | T-G13, T-G14 |
| G8 Shelf life | T-G14 |
| G9 Reprocessing | T-G15, L-7 (7.6) |
| G10 Labelling & UDI | T-G27, L-2B, L-2C |
| G11 Clinical evidence | L-4, T-G30 (ISO 14155 boundary row) |
| G12 Post-market & vigilance | L-5 |
| G13 Cybersecurity | T-G6, L-X2 |
| G14 Market access | L-1A, L-1B, L-1C, L-3, L-9 |
| (none) | New: T-G7, T-G16 to T-G25, T-G28 to T-G30, L-7, L-8, L-10 |

Some topics live on both axes (labelling in T-G27 and L-2B, QMS in T-G1 and L-6, combination products in T-G17 and L-7.8, clinical in T-G30 and L-4). Store such a topic once and **cross-link** it, rather than copying rows, so that an update to one does not leave the other stale. Each document should carry these tag fields: T-group(s), L-group(s), FDA specialty prefix (standards), EU list (MDR 2021/1182 or IVDR 2021/1195 ⚠️), standard number + edition + amendment, device-attribute tags (active, implant, sterile, software, IVD, home, paediatric), and jurisdiction.

---

## Applicability runs on about 30 device attributes and nine code systems

Regzy's clients will ask "which of these 400+ topics apply to my catheter?" The answer comes from two things. The first is a set of **code systems** that name and group devices. The second is a **device profile**, a short list of attributes that, together with the class rules, explains why a standard or law applies.

### Nine code systems, each with its own update cycle and licence

| Code system | What it is | Structure | Update cycle | Access / licence | Use in RegTrack | Flag |
|---|---|---|---|---|---|---|
| FDA product code + regulation number | ~1,700 device types in 21 CFR 862–892, each with 3-letter product codes | 3-letter code → 21 CFR section → class 1/2/3 | foiclass file replaced every Sunday | Free download and openFDA API | Primary US key; joins to 510(k), PMA, recalls, MAUDE, GUDID | ✅ ([FDA](https://www.fda.gov/medical-devices/classify-your-medical-device/download-product-code-classification-files)) |
| FDA review panels | 16 panels in 21 CFR 862–892 (e.g. 870 Cardiovascular, 892 Radiology) | 2-letter code (CV, RA …) | Rare | Free | US topic grouping | ✅ panels ([FDA](https://www.fda.gov/medical-devices/classify-your-medical-device/device-classification-panels)); ⚠️ most 2-letter codes |
| FDA standards specialty areas | 19 task groups used in recognition numbers | Number prefix (e.g. 3-) | Each Recognition List | Free | T-axis tag for standards | ✅ ([FR 2026-17229](https://www.govinfo.gov/content/pkg/FR-2026-08-24/html/2026-17229.htm)) |
| EMDN (EU) | Mandatory EUDAMED nomenclature, based on Italy's CND | Letter category → 2-digit group → numeric levels, up to 7 levels (e.g. A02010204) | Yearly, via public consultation (MDCG 2024-2 rev.1) | Free Excel; online browser with per-code URLs | EU registration and vigilance grouping; store `emdn_version` | ✅ ([EC EMDN](https://health.ec.europa.eu/medical-devices-topics-interest/european-medical-devices-nomenclature-emdn_en); [EMDN browser](https://webgate.ec.europa.eu/dyna2/emdn/A)) |
| GMDN | Global ISO 15225-based names; field in FDA GUDID | 5-digit code + term name + definition + collective terms | Continuous | Free search + up to 10 codes; free full access for regulators, hospitals, academia; **paid for commercial users** | Capture codes from public GUDID records only, unless we license | ✅ ([GMDN membership](https://www.gmdnagency.org/about-us/gmdn-membership-model/)); ❓ Wikipedia says free since 2019 |
| CDSCO risk-classification lists | Class A–D lists per therapeutic area | PDF table: Sr No, device name, intended use, class (no code) | Irregular; merged list 15 Oct 2025 | Free PDFs; Risk Classification Module behind login | Fuzzy match to product code/EMDN by name + intended use | ✅ ([CDSCO merged list](https://www.cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2018/UploadPublic_NoticesFiles/MDmergeclassification15oct25.pdf)) |
| MDR Annex VIII (22 rules) / IVDR Annex VIII (7 rules) | EU class derived from rules over attributes | Rule number + class | Only by law change (revision pending) | EUR-Lex | Store the rule that drove the class, not just the class | ⚠️ rule details (see Appendix C) |
| EU NB scope codes (Reg 2017/2185) | Codes for what a notified body may certify | MDA/MDN (design), MDS (special characteristics), MDT (technologies); IVR/IVS/IVP/IVT | Rare | EUR-Lex | MDS codes double as EU applicability attributes (e.g. animal tissue, sterile, nano) | ✅ structure ([EUR-Lex](https://eur-lex.europa.eu/eli/reg_impl/2017/2185/oj/eng)); ⚠️ exact numbers |
| IMDRF SaMD categories and AE terms | N12 risk categories I–IV (N81 complements, does not replace); AE terminology Annexes A–G | Category matrix; coded terms | AE terms yearly each March; 2025 release added 36, changed 56, retired 8 | Free Excel | Software risk tier; vigilance coding (eMDR, MIR) | ✅ ([Emergo](https://www.emergobyul.com/news/imdrf-releases-key-documents-governing-medical-device-software); [Emergo AET](https://www.emergobyul.com/news/imdrf-updates-terminologies-categorized-adverse-event-reporting)) |
| HS / UNSPSC / ICS | Trade, procurement and standards classes (HS 9018–9022, UNSPSC segment 42, ICS 11.040) | Hierarchical numbers | HS every 5 years | HS free; UNSPSC licensed | Filtering WTO TBT notifications only, not device applicability | ⚠️ no source fetched |

The foiclass file already carries most of what applicability needs: class, submission type (510(k), PMA, exempt), GMP-exempt flag, third-party review eligibility, **implant flag, life-sustaining flag** and summary-malfunction-reporting eligibility ([FDA](https://www.fda.gov/medical-devices/classify-your-medical-device/download-product-code-classification-files)). Its full field list is in Appendix C. EMDN is a *naming* system, not a risk system, so it must sit next to the MDR rule references. A common source error to avoid: one consultancy blog shows an EMDN code as "A01AA01", but real codes are numeric after the letter, as the EC browser shows (e.g. A02010204). Trust the EC browser.

### The device profile: about 30 attributes

The attribute set below explains most "which rule applies" decisions in all three markets. Many attributes match MDR classification-rule inputs, EU MDS/MDT codes and FDA foiclass flags, so the platform can reuse official words. One verified recent change matters here: **ISO 10993-1:2025 replaced the old surface / externally communicating / implant categories** with contact types (intact skin, intact mucosa, breached or internal tissue, blood) and counts duration as **total exposure across repeated uses**, so reusable devices can move up a category ([Measurlabs](https://measurlabs.com/blog/changes-to-iso-10993-1-standard/)). The mapping column is expert synthesis, mostly ⚠️.

| Attribute | Values | Drives (topic group → examples) |
|---|---|---|
| Body contact type | none / intact skin / intact mucosa / breached-internal tissue / blood (ISO 10993-1:2025); also EU invasive: non-invasive / orifice / surgically invasive / implantable | Biocompatibility (ISO 10993 series, FDA biocomp guidance); MDR Rules 1–8 |
| Contact duration | limited ≤24 h / prolonged ≤30 d / long-term >30 d (ISO); transient <60 min / short ≤30 d / long >30 d (MDR) | 10993 test matrix; MDR class |
| Special anatomy | heart/central circulatory system, CNS, teeth, eye | MDR Rules 6–8 → III; ophthalmic standards (ISO 11979 IOLs) |
| Implantable | Y/N; active implantable | FDA Implant_Flag; MDR implant card (Art. 18); ISO 14708; MRI safety |
| Life-sustaining/supporting | Y/N | FDA Life_Sustain flag, tracking 21 CFR 821; IEC 60601 particular standards |
| Sterile | non-sterile / sterile (EO, moist heat, radiation, aseptic) / provided non-sterile to be sterilised | Sterilisation (ISO 11135, 17665, 11137, 13408, 11607 packaging); EU Class Is; MDT codes |
| Use | single-use / reusable (incl. reusable surgical instrument) | Reprocessing (ISO 17664-1/-2, FDA reprocessing guidance); EU Class Ir; SUD reprocessing (MDR Art. 17) |
| Active / energy source | non-active / mains / battery / pneumatic / other | Electrical safety (IEC 60601-1, -1-2 EMC, -1-11 home), batteries (IEC 62133), MDR Rules 9–13 |
| Emits radiation | ionising / non-ionising (laser, RF, UV, US) | IEC 60601-2-x, 21 CFR 1000–1050 (radiation-emitting products), laser IEC 60825; Euratom |
| Software | none / SiMD / SaMD; AI/ML (locked/adaptive) | IEC 62304, IEC 82304-1, MDR Rule 11 + MDCG 2019-11, IMDRF N12/N81, GMLP N88, FDA PCCP & AI guidance, EU AI Act (high-risk if NB-reviewed device) |
| Connectivity | none / wired / wireless / cloud | Cybersecurity (FDA 524B "cyber device", IEC 81001-5-1, MDCG 2019-16), radio (EU RED 2014/53, FCC), data protection (GDPR, HIPAA, India DPDP) |
| Measuring function | Y/N | EU Class Im; metrology |
| Home / lay use | professional / home / self-test | IEC 60601-1-11, usability IEC 62366-1, IVDR self-test rule 4, labelling |
| Paediatric / special populations | Y/N | FDA paediatric (515A), clinical evidence |
| Animal tissue / derivatives | Y/N | EU Reg. 722/2012 (TSE), MDR Rule 18, ISO 22442 |
| Human tissue/cells/blood derivative | Y/N | MDR Rule 14/18; Art. 1(6)(g) |
| Medicinal substance (ancillary) | Y/N | MDR Rule 14, Art. 117 consultation with EMA/NCA; FDA combination products 21 CFR Part 3/4 |
| Drug–device combination (integral, co-packaged) | none / integral / co-packaged / cross-labelled | FDA OCP primary mode of action; EU Art. 117 / medicinal-product route |
| Substances absorbed / locally dispersed | Y/N | MDR Rule 21 |
| Nanomaterial | none / negligible / low / medium / high internal exposure | MDR Rule 19, ISO/TR 10993-22 |
| CMR / endocrine disruptors > 0.1% w/w | Y/N | MDR Annex I §10.4 labelling and justification; REACH, RoHS |
| Latex (natural rubber) | Y/N | Labelling (21 CFR 801.437), ISO 15223-1 symbol |
| Phthalates (DEHP) | Y/N | MDR Annex I 10.4; EU RoHS |
| MRI exposure | MR safe / conditional / unsafe / NA | ASTM F2503, F2182 etc.; ISO/TS 10974 for AIMD |
| Contains electronics / batteries / packaging | Y/N | EU WEEE, RoHS, Batteries Reg. 2023/1542, PPWR (EU packaging) |
| IVD specifics | specimen, analyte, self-test, NPT, companion dx | IVDR rules, CLIA (US), ISO 15189-adjacent, ISO 20916 performance |
| Annex XVI product (no medical purpose) | Y/N | EU CS Reg. 2022/2346 |
| Intended markets | ISO country codes | Activates jurisdiction rule packs |
| Class per market | FDA I/II/III; EU I/Is/Im/Ir/IIa/IIb/III, A–D IVD; India A–D; etc. | QMS, pathway, NB involvement, PMS/PSUR frequency |
| Nomenclature codes | FDA product code, EMDN, GMDN, CDSCO area, HS | Joining to authority data |

Public vendor material shows the same pattern. RegDesk models device family, model/SKU, risk class, intended use, markets, registrations, standards, certificates, labels and sites, flags potentially affected records, and has **reviewers confirm** applicability ([RegDesk](https://www.regdesk.co/blog/regulatory-change-monitoring-and-product-impact-assessment-software-in-2026/)). UL/Emergo's RAMS tool asks for device type plus country and runs a guided questionnaire that outputs a class and a "Classification Rationale" PDF ([RAMS support](https://ramssupport.ul.com/support/solutions/articles/201000128775-getting-started-with-product-classification)). RegTrack can stand out by storing **one reusable attribute profile** with versioned rule logic, instead of one questionnaire per market.

### The data model: reference layer, device layer, rule layer, document layer

This design is a synthesis (not taken from any vendor or regulator schema). It extends the four tables from the earlier draft (`topic`, `classification`, `device_classification`, `impact_assessment`) and adds what the new taxonomy and document classifier need.

| Layer | Table | Key columns | Why |
|---|---|---|---|
| Reference | `taxonomy` | id, name, publisher, version, valid_from, licence | EMDN and IMDRF AET change yearly, foiclass weekly; GMDN/UNSPSC/ISO are licensed |
| Reference | `taxonomy_node` | taxonomy_id, code, parent_code, level, label, definition, attributes_json | Product codes, EMDN terms, CDSCO rows, MDR rules; foiclass flags go in attributes_json |
| Reference | `crosswalk` | from_node, to_node, relation (exact/broader/narrower/related), confidence, source | Product code ↔ GMDN via GUDID; EMDN ↔ GMDN; CDSCO row ↔ product code (fuzzy) |
| Reference | `topic` | axis (T/L), group_id, subtopic_key, label, keywords[], standards[], jurisdictions[], cross_link_ids[] | The 46-group taxonomy |
| Reference | `standard_edition` | standard_no, edition, amendment, published, fda_recognition_no, fda_recognition_extent (full/partial), eu_harmonised_ref, eu_withdrawal_date, india_bis_no | ISO 10993-1:2025 is only partly recognised by FDA; EN entries get deferred withdrawal dates |
| Device | `device_family`, `device_model` | name, intended_use, owner client | Client portfolio |
| Device | `device_attribute` | device_id, attribute_key, value, source (user/derived), evidence | The ~30-attribute profile |
| Device | `device_code` | device_id, taxonomy_node_id, primary_flag | Codes per system |
| Device | `device_market` | device_id, country, class, subclass, rules_applied[], pathway, status, registration_ref, valid_from, valid_to | Class is an output per market, never one global field |
| Rule | `regulatory_item` | id, jurisdiction, doc_type, legal_force, topic_ids[], version, effective_dates, lifecycle_state | Law, guidance, standard, CS |
| Rule | `applicability_rule` | regulatory_item_id, predicate (boolean over attributes, codes, market, class) | e.g. `market=EU AND animal_tissue=Y` → Reg 722/2012 |
| Rule | `applicability_result` | device_id, regulatory_item_id, status (suggested/confirmed/not_applicable), reason_trace, confirmed_by, date | Audit trail with human confirmation |
| Document | `document_relation` | from_doc, to_doc, relation (AMENDS, CORRECTS, SUPERSEDES, REVISES, REPEALS, WITHDRAWN, CONSOLIDATED_VERSION_OF, FINAL_OF_DRAFT), evidence_text, confidence | Lifecycle graph (next section) |
| Workflow | `change_log`, `impact_assessment`, `gap_item`, `action` | see workflow section | ISO 13485 / QMSR audit evidence |

Use attribute predicates for horizontal rules (sterile, software, animal tissue) and code lists for vertical, device-specific rules (FDA special controls by product code, CDSCO class by device name, EU common specifications by Annex XVI group).

---

## Six legal-force codes and a handful of ID patterns classify every document

RegTrack's automotive pipeline treats most PDFs alike. MedTech cannot, because a draft FDA guidance and a final EU implementing decision on the same topic carry very different weight. Each document gets a **type**, a **legal-force code** and a **lifecycle state**. The force codes are **LAW** (binding primary law or regulation), **IMPL** (binding implementing or delegated act, or order), **GUID** (non-binding guidance), **STD** (voluntary standard, can give presumption of conformity), **NOTICE** (informational) and **ENF** (enforcement or safety action). Legal force feeds the "legal force" criterion of the impact score directly.

### United States: the "Rule" type hides orders, so parse the ACTION line

The Federal Register has only four top-level types: Rule, Proposed Rule, Notice and Presidential Document ([FederalRegister.gov](https://www.federalregister.gov/reader-aids/recent-updates/2024/09/enhanced-notice-sub-type-search-now-available)). Device classification and reclassification orders appear as type **"Rule"**, so the classifier must read the ACTION line. A De Novo classification order, for example, has ACTION "**Final amendment; final order**", docket FDA-2026-N-3929, 21 CFR Part 868, and says it classifies the device "into class II (special controls)" ([FR 2026-07862](https://www.federalregister.gov/documents/2026/04/22/2026-07862/medical-devices-anesthesiology-devices-classification-of-the-device-for-sleep-apnea-testing-based-on)). Since FDASIA, reclassification uses a proposed order, a panel meeting and a final order ([FR 2018-27015](https://www.federalregister.gov/documents/2018/12/17/2018-27015/medical-device-classification-procedures-incorporating-food-and-drug-administration-safety-and)). Guidance follows 21 CFR 10.115: Level 1 guidance is posted as a draft for comment and then finalised, while Level 2 is implemented at once; FDA can also issue "immediately in effect" guidance when prior comment is "not feasible or appropriate". Each guidance must say "guidance", name the issuing centre, state its nonbinding effect, show the issue date, note revisions and contain "draft" if it is a draft, which gives the classifier free features ([21 CFR 10.115](https://www.law.cornell.edu/cfr/text/21/10.115)). FDA also publishes an annual guidance list showing withdrawals, and CDRH commits to finalise, withdraw or reissue 80% of draft guidances within 3 years and 100% within 5 years ([FDA FY2027 list](https://www.fda.gov/medical-devices/guidance-documents-medical-devices-and-radiation-emitting-products/cdrh-proposed-guidances-fiscal-year-2027-fy-2027)), which means a draft older than five years is a data-quality flag.

| Type | Issuer | Force | Recognition cues | Lifecycle states | Track? |
|---|---|---|---|---|---|
| Final rule | FDA via FR | LAW (regulation) | FR type "Rule"; ACTION "Final rule"; "21 CFR Part 8xx"; RIN 0910-XXXX; Docket FDA-YYYY-N-NNNN | proposed → final → technical amendment / correction | Yes, high |
| Proposed rule (NPRM) | FDA via FR | none until final | FR type "Proposed Rule"; ACTION "Proposed rule"; comment date | proposed → comment-period extension → final or withdrawn | Yes, high |
| Interim final rule | FDA via FR | LAW, effective at once | ACTION "Interim final rule" ⚠️ | IFR → final rule confirming or changing it ⚠️ | Yes |
| Direct final rule | FDA via FR | LAW unless significant adverse comment | ACTION "Direct final rule"; usually paired with a companion proposed rule; "confirmation of effective date" or withdrawal notice follows ⚠️ | DFR → confirmation or withdrawal ⚠️ | Yes |
| Technical amendment / correcting amendment / correction | FDA via FR | LAW (correction) | ACTION "Technical amendments", "Correcting amendment", "Final rule; correction" ⚠️ | corrected | Yes, low |
| Classification order (De Novo) | FDA/CDRH via FR | IMPL (codified in 21 CFR 862–892) | FR type "Rule"; ACTION "Final amendment; final order"; "class II (special controls)" | final only | Yes |
| Reclassification order (513(e), 513(f)(3), 520(l)) | FDA via FR | IMPL | "proposed order" / "final order"; "reclassify" | proposed order → panel → final order | Yes, high |
| 515(b) call-for-PMA order | FDA via FR | IMPL | "require the filing of a premarket approval application" in a proposed or final order | proposed → final | Yes |
| 515 Program / 515(i) orders | FDA via FR | IMPL | "515(i)", "safety and effectiveness information" ⚠️ | historical (most class III preamendments devices were resolved about 2009–2015) ⚠️ | Low |
| Special controls | inside classification orders, or a special-controls guidance | IMPL (if codified), GUID (if in guidance) | "special controls" in a 21 CFR 8xx.xxxx(b) paragraph; "Class II Special Controls Guidance Document" ⚠️ | follows parent | Yes |
| Notice: guidance availability | FDA via FR | NOTICE | FR type "Notice"; ACTION "Notice of availability"; Docket FDA-YYYY-**D**-NNNN ("D" = guidance docket) ⚠️ (for D-suffix meaning) | draft NOA → final NOA; "withdrawal of guidance" notice | Yes, high (it is the trigger for guidance) |
| Notice: recognized consensus standards | FDA via FR | NOTICE → STD | "Modifications to the List of Recognized Standards, Recognition List Number: 0xx" ⚠️ | periodic list numbers; recognition withdrawn or transition period | Yes |
| Notice: panel meetings, information collection (PRA), MDUFA user fees | FDA via FR | NOTICE | "Advisory Committee; Notice of Meeting"; "Agency Information Collection Activities"; "Medical Device User Fee Rates for Fiscal Year YYYY" ⚠️ | one-off | User-fee notice yes; PRA low |
| Draft guidance | FDA/CDRH | GUID (not for implementation) | "Draft Guidance for Industry and Food and Drug Administration Staff"; "DRAFT – NOT FOR IMPLEMENTATION"; "Contains Nonbinding Recommendations" ⚠️ (for exact banners) | draft → (reopened comment) → final or withdrawn | Yes, high |
| Final guidance (Level 1 / Level 2) | FDA/CDRH | GUID | "Guidance for Industry and FDA Staff"; issue date; "This guidance supersedes …" ⚠️ (phrase) | final → revised → withdrawn | Yes, high |
| Immediately-in-effect guidance | FDA | GUID | "implemented without prior public comment because … not feasible or appropriate" (§10.115(g)(2)) | IIE final → may be revised after comment | Yes |
| Withdrawn guidance | FDA | none | FR notice of withdrawal; removed from database; annual list shows withdrawals | terminal | Yes (to supersede in the database) |
| CDRH proposed guidance list (A/B/Under Construction) | CDRH | NOTICE | "CDRH Proposed Guidances for Fiscal Year YYYY"; docket FDA-2012-N-1021 | annual | Yes (horizon scanning) |
| MDUFA documents | FDA / industry | commitment letter (not binding on industry); fee rates by FR notice | "MDUFA V/VI Commitment Letter", performance reports ⚠️ | reauthorization cycle every 5 years (MDUFA V covers FY2023–27, so MDUFA VI negotiations ran 2025–26) ⚠️ | Medium |
| Compliance programs | FDA/ORA | internal instructions (non-binding on industry) | "Compliance Program 7382.xxx" ⚠️ | revised by date | Low–medium |
| Warning letters | FDA | ENF (firm-specific) | "WARNING LETTER", CMS #, "21 CFR 820" citations ⚠️ | issued → close-out letter ⚠️ | Optional (signal only) |
| Safety communications | CDRH | NOTICE | "FDA Safety Communication", "UPDATE:" ⚠️ | initial → update(s) | Yes (PMS) |
| Letters to health care providers | CDRH | NOTICE | "Letter to Health Care Providers" ⚠️ | initial → update | Yes (PMS) |
| Recalls (Class I/II/III), Early Alerts | FDA/firm | ENF/NOTICE | "Class I", Recall # Z-NNNN-YYYY ⚠️, Enforcement Report | ongoing → classified → terminated | Optional/PMS |
| FDA statements, FAQs, webpages | FDA | NOTICE / informal | "FDA Statement", "Frequently Asked Questions" | ad hoc | Low |

### European Union: CELEX tells type and version, but MDCG archives give no successor

CELEX numbers encode type and version: sector 3 is legal acts (e.g. 32017R2394 regulation, 32000L0060 directive), sector 0 is a consolidated version with a date suffix (02009L0156-20161018), sector 5 is preparatory acts such as COM proposals (52018PC0033), and a corrigendum adds "R(01)" ([EUR-Lex CELEX help](https://eur-lex.europa.eu/content/help/eurlex-content/celex-number.html)). MDCG documents are "not legally binding" and are "reviewed regularly and may be revised or archived" ([EC MDCG page](https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en)). The obsolete-guidance page lists archived MDCG documents with an "ARCHIVED" date but **no "replaced by" link** ([EC obsolete guidance](https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance/obsolete-guidance_en)), so RegTrack must link "MDCG X rev.N" to "rev.N-1" itself by matching the base ID. Harmonised standards come as Implementing Decisions amending (EU) 2021/1182; Decision 2026/2479 "deletes" old entries but defers their withdrawal, and compliance "confers a presumption of conformity" ([EUR-Lex 2026/2479](https://eur-lex.europa.eu/eli/dec_impl/2026/2479/eng)). Model these decisions as entry-level add, delete and deferred-withdrawal events on the base decision.

| Type | Issuer | Force | Recognition cues | Lifecycle | Track? |
|---|---|---|---|---|---|
| Regulation (MDR 2017/745, IVDR 2017/746, amending regs) | EP + Council | LAW | CELEX 3YYYYRnnnn; "Regulation (EU) YYYY/N of the European Parliament and of the Council"; ELI /eli/reg/ | proposal (5…PC) → adopted → amended → consolidated (0…-date) → corrigendum R(01) | Yes, high |
| Implementing regulation | Commission | IMPL | "Commission Implementing Regulation (EU) YYYY/N"; CELEX 3YYYYR | adopted → amended / corrected | Yes |
| Delegated regulation | Commission | IMPL | "Commission Delegated Regulation"; CELEX 3YYYYR ⚠️ (same R descriptor) | draft act published for feedback ("Have your say") ⚠️ → adopted → objection period ⚠️ | Yes |
| Implementing decision (harmonised standards, designations) | Commission | IMPL (standards give presumption) | "Commission Implementing Decision (EU) YYYY/N … amending Implementing Decision (EU) 2021/1182"; CELEX 3YYYYD; ELI /eli/dec_impl/ | adopted → amended repeatedly; references withdrawn or deferred | Yes, high |
| Common specifications | Commission | IMPL (binding) | Implementing Regulation laying down common specifications (e.g. Annex XVI products, class D IVDs) ⚠️ | adopted → amended | Yes |
| Corrigendum | EP/Council/Commission | corrects original | CELEX base + R(xx); ELI …/corrigendum/YYYY-MM-DD; title "Corrigendum to …" | terminal (links to base) | Yes (attach to parent) |
| Consolidated version | Publications Office | none in itself (documentation only) ⚠️ | CELEX 0…-YYYYMMDD | new version each time the act is amended | Yes (current text) |
| COM proposal | Commission | none | CELEX 5YYYYPCnnnn; "COM(YYYY) NNN final"; procedure "YYYY/NNNN(COD)" ⚠️ | proposal → EP/Council positions → adopted or withdrawn | Yes (horizon) |
| MDCG guidance | MDCG (endorsed) | GUID | "MDCG YYYY-N", "rev.X", "vN", "Appendix" | new → rev.1…n → ARCHIVED | Yes, high |
| MDCG Q&A / FAQ / position paper / template | MDCG / Commission | GUID | "Q&A", "Questions and answers", "Position paper", "Template" | revised / archived | Yes |
| Factsheets / infographics | Commission | NOTICE | "Factsheet for …" ⚠️ | ad hoc | Low |
| Commission notice / guidance in the OJ C series | Commission | GUID | "Commission Notice", "YYYY/C NNN/NN"; CELEX sector 5 or 52YYYYXCnnnn ⚠️ | may be replaced by a newer notice | Yes |
| Team-NB position papers | Team-NB (NB association) | industry opinion (non-binding) | "Team-NB Position Paper", version and date ⚠️ | versioned | Medium |
| NB notices (designation, scope changes) | Commission NANDO / NBs | NOTICE | NANDO entries, "NB 0123" ⚠️ | designated → scope extended → withdrawn or suspended | Medium |
| EUDAMED notices | Commission | NOTICE / IMPL (Commission Decision on functionality and OJ notice making modules mandatory) ⚠️ | "notice … EUDAMED functionality"; module names | stepwise go-live | Yes |
| National competent authority guidance (BfArM, ANSM, etc.) | NCAs | GUID or national law | national language and IDs | varies | Selective |

### India: G.S.R. for rules, S.O. for orders, and drafts get a different number

Indian device law changes through Gazette notifications. **G.S.R. NNN(E)** numbers carry rules (draft and final), and **S.O. NNNN(E)** numbers carry statutory orders such as appointments of Medical Device Testing Officers (S.O. 912(E), 18 Feb 2026) ([CDSCO Gazette](https://www.cdsco.gov.in/opencms/opencms/en/Notifications/Gazette-Notifications)). A draft is marked by the word "draft" and a clause that it will be considered "after the expiry of 30 days" for objections, as in draft G.S.R. 883(E) of 4 Dec 2025, which proposed perpetual licences with a retention fee and a new Form MD-44 ([Medical Dialogues](https://medicaldialogues.in/news/industry/medical-devices/health-ministry-proposes-perpetual-validity-for-medical-device-licences-160851)). The CDSCO file names follow `YYYY.MM.DD_[Draft_][MDR_]G.S.R. NNN(E)_title`, and **drafts are marked only by "Draft" in the title**. The final rule gets a **new** G.S.R. number, so the link between draft and final must be made by subject similarity; for example, draft 270(E) (Apr 2026, EU countries) probably became final 744(E) (Aug 2026, Rule 63 EU countries), but that link is unverified ❓.

| Type | Issuer | Force | Recognition cues | Lifecycle | Track? |
|---|---|---|---|---|---|
| MDR amendment – draft | MoHFW (Gazette Pt II Sec 3(i)) ⚠️ (for section) | none (proposal) | "G.S.R. NNN(E)"; "draft of certain rules"; "objections and suggestions … within thirty/45 days" | draft → final G.S.R. (new number) or lapse | Yes, high |
| MDR amendment – final | MoHFW | LAW (rules) | "G.S.R. NNN(E)"; "Medical Devices (Amendment) Rules, YYYY"; "shall come into force on …" | final → corrigendum ("Corrigendum" G.S.R.) ⚠️ | Yes, high |
| S.O. notification | MoHFW (Gazette Pt II Sec 3(ii)) ⚠️ | IMPL (orders under the Act) | "S.O. NNNN(E)"; e.g. notifying devices as drugs under 3(b)(iv), MDTO appointments, notified bodies | final; superseded by later S.O.s ("in supersession of") ⚠️ | Yes |
| CDSCO public notices / notices | CDSCO (DCGI) | NOTICE / administrative | "F. No. …/MD/…"; "Notice"; dated ⚠️ | ad hoc; "in continuation of" ⚠️ | Yes |
| Circulars / orders | CDSCO | administrative (binding on applicants in practice) ⚠️ | "Circular", "Order", file number ⚠️ | "in partial modification of the order dated …" ⚠️ | Yes |
| Guidance documents | CDSCO | GUID | "Guidance document", "Draft guidance … for stakeholder comments" ⚠️ | draft → final → revised | Yes |
| FAQs | CDSCO | GUID | "FAQ on Medical Devices" ⚠️ | revised | Medium |
| Classification lists | CDSCO | IMPL-like (risk class determination) | "Classification of medical devices … Risk class" | updated lists | Yes |
| Materiovigilance alerts | IPC / PvPI-MvPI ⚠️ | NOTICE (safety) | "Medical Device Safety Alert", MvPI ⚠️ | per alert | PMS |
| BIS standards | BIS | STD | "IS NNNN:YYYY", "IS/ISO …"; adopted via Gazette notice of establishment ⚠️ | draft (wide circulation, "Doc: MHD nn (NNNN)") → published → amendment no. → withdrawn ⚠️ | Medium |
| MoHFW gazette (other, e.g. price/NPPA) | MoHFW / DoP | varies | egazette.gov.in IDs, "CG-DL-E-DDMMYYYY-NNNNNN" ⚠️ | — | Selective |

### Other markets need checking before use

Only the WTO notification types were verified: **Regular, Addendum, Corrigendum and Revision** ([WTO TBT](https://www.wto.org/english/tratop_e/tbt_e/tbt_notifications_e.htm)). The rest of this table is background knowledge (⚠️) and should be checked against 20–50 real documents per market before coding.

| Market | Binding instruments | Guidance & notices | Safety / enforcement | Typical ID pattern ⚠️ |
|---|---|---|---|---|
| WTO TBT | Notifications of draft technical regulations | Addendum (adoption, entry into force, comment extension), Corrigendum, Revision | — | `G/TBT/N/IND/123`, `/Add.1`, `/Corr.1`, `/Rev.1` |
| UK (MHRA) | Statutory Instruments (e.g. PMS Regulations 2024) | GOV.UK guidance with "Updated" change notes; consultations and outcomes; designated standards notices | Device Safety Information, National Patient Safety Alerts, FSNs | `S.I. YYYY/NNNN` |
| Canada | SOR/98-282 and amendments (Canada Gazette Part I proposed, Part II final) | Guidance (draft for consultation → final); notices; recognised standards list | Recalls and advisories | `SOR/YYYY-NNN` |
| Australia (TGA) | MD Regulations 2002 amended by legislative instruments | Versioned guidance; consultations; conformity assessment standards orders | Safety alerts, recalls | `F2026L0NNNN` |
| Japan (PMDA/MHLW) | PMD Act ordinances; MHLW notifications | PMDA administrative notices; certification standards | Safety information | "Yakuseiki-hatsu 0123 No. 1" style |
| IMDRF | (non-binding) | Technical documents and consultation drafts | — | `IMDRF/[WG]/N[nn]FINAL:YYYY (Edition N)`, `…DRAFT:YYYY` |

### Detecting draft, final, supersedes, amends and corrects

Most lifecycle relations can be found with ID patterns plus a small set of trigger phrases. The source-status column says which were confirmed on real documents. Phrases marked ⚠️ must be tested on a sample of real documents before deployment.

| Pattern (regex-ish) | Relation / state | Markets | Source status |
|---|---|---|---|
| `\bdraft\b`, "DRAFT – NOT FOR IMPLEMENTATION", "Draft Guidance" | state = draft | US, India, all | cited (US CFR, India); banner ⚠️ |
| "objections and suggestions", "within (thirty\|30\|45) days" | state = draft (consultation) | India | cited |
| ACTION "Proposed rule", "proposed order", "Notice of proposed rulemaking" | state = proposed | US | cited (proposed order) / ⚠️ |
| ACTION "Final rule", "final order", "Final amendment" | state = final | US | cited |
| "Interim final rule", "Direct final rule" | state = final (special) | US | ⚠️ |
| "Notice of availability" | announces guidance (draft or final) | US | ⚠️ |
| "This guidance (supersedes\|replaces)", "supersedes the document titled" | SUPERSEDES | US, CA | ⚠️ |
| "withdrawal of guidance", "is withdrawn" | WITHDRAWN | US | ⚠️ (annual list cited) |
| `rev\.?\s?\d+`, `\bv\d+\b`, "Edition \d" | REVISES (same base ID) | EU MDCG, IMDRF | cited (MDCG) |
| "ARCHIVED", "Obsolete guidance" | WITHDRAWN | EU MDCG | cited |
| "amending (Regulation\|Implementing Decision\|Directive)" | AMENDS | EU | cited |
| "repealing" | REPEALS | EU | ⚠️ |
| "Corrigendum to", CELEX `R\(\d{2}\)$`, ELI `/corrigendum/` | CORRECTS | EU, India (Corrigendum), US ("correction") | cited (EU) |
| CELEX `^0\d{4}[A-Z]\d+-\d{8}$` | CONSOLIDATED_VERSION_OF | EU | cited |
| "in (partial )?modification of", "in supersession of", "in continuation of" | AMENDS / SUPERSEDES / FOLLOWS | India | ⚠️ |
| "(Amendment) Rules, YYYY" | AMENDS base rules | India | cited (title) |
| `G/TBT/N/[A-Z]{3}/\d+(/Add\.\d+\|/Corr\.\d+\|/Rev\.\d+)?` | addendum / corrigendum / revision of a notification | WTO | types cited; symbol syntax ⚠️ |
| "confers a presumption of conformity" | harmonised standard reference | EU | cited |

| ID | Pattern | Status |
|---|---|---|
| FR document number | `\b(19\|20)\d{2}-\d{5}\b` (e.g. 2026-07862) | cited example |
| FR citation | `\b\d{2,3} FR \d+\b` | cited example |
| FDA docket | `FDA-\d{4}-[NDP]-\d{4}` | cited (N); D/P ⚠️ |
| RIN | `0910-[A-Z]{2}\d{2}` | cited example |
| CFR | `21 CFR (Part )?\d{3}(\.\d+)?` | cited example |
| CELEX | `[0-9CE]\d{4}[A-Z]{1,2}\d{4}(R\(\d{2}\))?(-\d{8})?` | cited examples |
| ELI | `/eli/(reg\|dir\|dec\|reg_impl\|dec_impl\|reg_del)/\d{4}/\d+` | dec_impl and reg cited; others ⚠️ |
| MDCG | `MDCG \d{4}-\d{1,2}( rev\.\d+\| v\d+)?` | cited |
| OJ C notice | `\d{4}/C \d+/\d+` | cited example |
| India G.S.R. / S.O. | `G\.S\.R\.\s?\d+\(E\)`, `S\.O\.\s?\d+\(E\)` | cited |
| WTO TBT | `G/TBT/N/[A-Z]{3}/\d+` | ⚠️ |

---

## The consultancy workflow turns alerts into audit evidence

Monitoring regulatory change is a **mandatory, auditable QMS process**. ISO 13485 requires top management to make sure regulatory requirements are determined and met (5.2), lists new or revised regulatory requirements as a management-review input (5.6.2), and requires product-specific identification of requirements (7.2.1/7.2.2); MDR Art 10(9) requires timely account of changes in harmonised standards and common specifications ([Johner Institute](https://blog.johner-institute.com/regulatory-affairs/regulatory-update-regulatory-requirements/)), and MDR Annex IX 2.2 requires "processes for identification of relevant legal requirements" ([Advisera MDR text](https://advisera.com/13485academy/mdr/conformity-assessment-based-on-a-quality-management-system-and-assessment-of-the-technical-documentation/)). Changes to an approved device need notified-body approval (Annex IX 4.10), and design changes need documented review of their effect (ISO 13485 7.3.9) ([ISO 13485:2016 text](https://law.resource.org/pub/us/cfr/ibr/inc/iso/iso.13485.2016.pdf)). Because QMSR now lets FDA inspect management-review records ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)), the change log RegTrack produces becomes FDA-visible evidence.

### Johner's eight steps show where software helps and where Regzy decides

The Johner Institute describes an eight-step process with a cadence of **at least quarterly, ideally monthly**, plus event-driven checks; annual review is "often insufficient". A typical manufacturer has "several hundred" applicable regulations ([Johner Institute](https://blog.johner-institute.com/regulatory-affairs/regulatory-update-regulatory-requirements/)). The two-stage assessment (a quick relevance check, then a detailed expert assessment) is exactly where RegTrack and Regzy split the work.

| # | Step | Record produced | Who does it in the partnership |
|---|---|---|---|
| 1 | Define roles | SOP / RACI | Regzy + client |
| 2 | Build device-specific list of applicable regulations and standards | "State of the art" standards list | Regzy builds; RegTrack stores and versions it (**critical input**) |
| 3 | Name an owner per regulation | Owner column | Regzy / client |
| 4 | Set monitoring schedule | Schedule in SOP | RegTrack runs it (daily/weekly scrapers) |
| 5 | Monitor and document changes | Regulatory change log | **RegTrack** (detect, hash, classify, extract) |
| 6a | Quick relevance check | Relevance flag | **RegTrack suggests**, Regzy confirms |
| 6b | Detailed impact assessment with risk management | Impact assessment, gap matrix | **Regzy** (RegTrack pre-fills drafts) |
| 7 | Track actions to deadline | Action tracker, CAPA / change-control links | Client QMS; RegTrack links IDs |
| 8 | Report to management review and PMS (even if nothing changed) | Management-review input | **RegTrack** report, Regzy signs |

Johner lists the usual audit weaknesses: incomplete requirement lists, late identification, no defined responsibilities, no impact analysis, poor information flow, and management reviews that only check "were searches done" ([Johner Institute](https://blog.johner-institute.com/regulatory-affairs/regulatory-update-regulatory-requirements/)). Each one is a feature RegTrack can sell against. The industry is still largely manual: in Veeva's 2025 benchmark (n=130), **22% monitor regulatory metrics fully manually and 45% partly manually, only 5% are fully automated, 61% cite heavy admin burden, and only 17% rate their regulatory data "excellent" for AI**, while 56% plan to adopt RIM ([Veeva](https://www.veeva.com/medtech/?p=64335)).

### Nine artifacts make up the consultancy deliverable

No published template for a regulatory-change impact assessment was found, so this artifact set is common practice to be checked against Regzy's own templates.

| Artifact | Key fields | Owner | Can RegTrack pre-fill? |
|---|---|---|---|
| Applicable standards & regulations list ("state of the art") | Doc ID, edition, harmonised Y/N + OJ ref, FDA recognition, withdrawal date of old version, transition end, devices, owner | Regzy | Yes: editions, dates, harmonisation and recognition status |
| Regulatory change log | Source, published, detected, effective, type (new/revised/withdrawn/guidance), jurisdictions, legal force | Regzy | Yes: core output |
| Impact assessment form | Summary, affected products/processes/documents, mandatory?, risk impact (ISO 14971), V&V impact, NB notification needed?, decision, sign-off | Regzy + client R&D/QA | Draft only; human sign-off required |
| GSPR checklist (MDR Annex I) | GSPR no., applicable?, standard/CS used, evidence ref, justification | Regzy | Partly: map new standard clauses to GSPRs |
| Gap assessment matrix | Old vs new clause, current evidence, gap Y/N, action, owner, due, priority | Regzy | Partly: clause diff; gap judgement is human |
| Design change record | Change ID, rationale, affected outputs, V&V plan | Client | No: link only |
| V&V re-test decision | Which tests repeat (60601-1, 10993, 62304 …) and why not | Client test lab + Regzy | Suggest only |
| CAPA link | When a gap is a nonconformity | Client QA | No: link only |
| Management-review input | Changes, open actions, overdue items, KPIs | Client QA | Yes: report |

### Impact and priority: an eight-criterion score for Regzy to edit

No published standard gives a numeric scoring formula. The model below is our proposal, weighting patient risk and testing burden highest because those drive lead time in MedTech (a new biocompatibility or ageing study takes months). Several criteria can be auto-filled from the new fields: legal force from the document classifier, patient risk from the device profile, testing burden from the T-group.

| # | Criterion | Weight | 1 (low) → 5 (high) | Auto-fill from |
|---|---|---|---|---|
| 1 | Legal force | 15% | draft guidance → final guidance / harmonised standard → LAW/IMPL | `legal_force`, `lifecycle_state` |
| 2 | Patient risk | 20% | tier-1 only → class III / implant / life-sustaining | device_market.class, implant and life-sustaining flags |
| 3 | Deadline proximity | 15% | >36 months → <6 months or in force | effective / transition date − today |
| 4 | Portfolio breadth | 10% | one product code → whole portfolio or QMS | count of `applicability_result` = confirmed |
| 5 | Market reach | 10% | one minor market → US + EU / top revenue markets | device_market × revenue weight (from Regzy) |
| 6 | Testing / evidence burden | 15% | document update → new biocompatibility, ageing, clinical data or new submission | T-group (T-G3, G13, G14, G24, L-4 high; T-G27 low) |
| 7 | Process / QMS change | 10% | none → new QMS process or inspection exposure | L-group (L-5, L-6, L-X2) |
| 8 | Consequence | 5% | little → certificate loss, recall, 483 / warning letter | `consequence` field |

Score = Σ(weight × score) / 5, giving 0–100. Suggested bands: **≥75 Critical** (act now, management-review item), **55–74 High** (plan this quarter), **35–54 Medium** (monitor and gap-assess), **<35 Low** (log only). As illustrations, the IVDR class B application deadline (26 May 2027) scores about 84 and ISO 10993-1:2025 for a long-term implant about 76. The published relevance criteria (mandatory vs recommended, geography, affected processes and devices, risk management involvement) all appear in this model ([Johner Institute](https://blog.johner-institute.com/regulatory-affairs/regulatory-update-regulatory-requirements/)).

### Cost of non-compliance is well documented; time saved is not

The cost side is strong. MedTech Europe's 2024 survey (138 device and 73 IVD makers) found MDR certification takes **19.5 months for QMS and 21.8 months for technical documentation**, average annual maintenance is **€99,648 (MDR) and €61,907 (IVDR)**, 90% of first-year cost is personnel, **30% of IVD and 50% of device respondents had a certificate delayed or refused because the NB challenged clinical or performance evaluation**, and PMS report updates take up to four months for 70% of makers ([MedTech Europe](https://www.medtecheurope.org/wp-content/uploads/2025/01/mte-ivdr-mdr-survey-report-highlights-final.pdf)). McKinsey estimated nonroutine quality failures (recalls, 483s, warning letters, consent decrees, import bans, litigation) at **1.9–2.5% of sales, $7.5–9.5 billion a year**, with a major quality event costing a medium-large company $1–3 billion indirectly ([McKinsey](https://www.mckinsey.com/industries/life-sciences/our-insights/capturing-the-value-of-good-quality-in-medical-devices)). An FDA warning letter cut Medtronic's share price by more than 9% in 2021, and one maker spent over $5 million remediating 40 sites ([Anderson & Tan 2023](https://uhra.herts.ac.uk/id/eprint/10751/1/fda-warning-letters-consequences-and-costs-to-the-us-medical-device-industry_1_.pdf)).

| Cost of non-compliance indicator | Value | Source |
|---|---|---|
| MDR time to certification (QMS / TD) | 19.5 / 21.8 months | [MedTech Europe](https://www.medtecheurope.org/wp-content/uploads/2025/01/mte-ivdr-mdr-survey-report-highlights-final.pdf) |
| Annual maintenance cost | €99,648 MDR; €61,907 IVDR | [MedTech Europe](https://www.medtecheurope.org/wp-content/uploads/2025/01/mte-ivdr-mdr-survey-report-highlights-final.pdf) |
| Certificates delayed/refused over clinical evidence | 50% MD, 30% IVD respondents | [MedTech Europe](https://www.medtecheurope.org/wp-content/uploads/2025/01/mte-ivdr-mdr-survey-report-highlights-final.pdf) |
| Hard to hire RA staff | 86% large, 91% SME device makers | [MedTech Europe](https://www.medtecheurope.org/wp-content/uploads/2025/01/mte-ivdr-mdr-survey-report-highlights-final.pdf) |
| Nonroutine quality failures | 1.9–2.5% of sales; $7.5–9.5B/yr | [McKinsey](https://www.mckinsey.com/industries/life-sciences/our-insights/capturing-the-value-of-good-quality-in-medical-devices) |
| Indirect cost of a major quality event | $1–3B (medium-large company) | [McKinsey](https://www.mckinsey.com/industries/life-sciences/our-insights/capturing-the-value-of-good-quality-in-medical-devices) |
| Share-price drop after a warning letter | >9% (Medtronic, 2021) | [Anderson & Tan](https://uhra.herts.ac.uk/id/eprint/10751/1/fda-warning-letters-consequences-and-costs-to-the-us-medical-device-industry_1_.pdf) |
| CAPA findings | ~50% of inspected firms 2013–2019 had ≥1 CAPA finding | [Anderson & Tan](https://uhra.herts.ac.uk/id/eprint/10751/1/fda-warning-letters-consequences-and-costs-to-the-us-medical-device-industry_1_.pdf) |
| MDR certification cost and time | >€3M and up to 24 months per certification | [Veeva](https://www.veeva.com/medtech/?p=64335) |

The time-saved side is weak. **No credible public MedTech benchmark exists for hours per regulation assessed or per gap assessment**; the only figure found, about 40 hours a month lost to manual tracking, is a cross-industry vendor claim ([Webz.io](https://webz.io/blog/risk-intelligence/whats-causing-companies-to-lose-40-hours-each-month-on-manual-regulatory-tracking/)). So the pilot must build its own baseline from Regzy's timesheets. The cost figures above are context for the sales story, not savings we can claim. A fair value model is hours saved × consultant rate, plus avoided delay (months × revenue at risk), plus avoided findings.

| Value metric | Definition | How to baseline |
|---|---|---|
| Time-to-awareness | Publication date → entry in change log | Regzy's past logs vs RegTrack detection date |
| Triage time per item | Minutes to decide relevant / not relevant | Time 20–30 items manually vs with RegTrack |
| Time per full impact assessment | Hours from "relevant" to signed assessment | Timesheets on 3–5 real changes, before/after |
| Consultant RI hours per client per month | Total | Baseline month vs pilot month |
| Extraction recall / precision | Share of real requirements found / share of extracted items that are real | Expert gold set |
| Date and version accuracy | Correct effective date, transition end, edition, harmonised/recognised status | Source documents |
| Document-type and lifecycle accuracy | Correct type, legal force, draft/final, supersedes links | Expert-labelled sample |
| Applicability accuracy | Correct device/market mapping | Regzy judgement |
| Missed critical changes | Count (target 0) | Back-test on known 2024–2026 changes |
| Rework rate | Share of AI drafts heavily edited | Reviewer log |
| Audit traceability | Auditor can follow source → requirement → gap → action | Mock audit |

### Why a human must sign every impact decision

A published comparison of GPT-4, embedding ranking, crowd workers and experts at finding regulatory passages relevant to business processes found **high recall but modest precision** for GPT-4 (for example precision 0.34 / recall 1.00 at process level in one use case), and concluded that no automated method could replace experts; the recommended design was "GPT-4 pre-selects, experts remove false positives" ([arXiv 2401.02986](https://arxiv.org/pdf/2401.02986)). That study is non-MedTech and used an older model, so it sets expectations rather than targets. If Regzy's clients use RegTrack output as their record of monitoring, the tool becomes QMS software that must be validated before use and after changes (ISO 13485 4.1.6) under a risk-based approach like FDA CSA ([FDA CSA](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/computer-software-assurance-production-and-quality-system-software)). A tool that only *supports* a human decision is likely lower risk under CSA than one that makes it (our reading; check the full text), which is another reason to keep sign-off human.

---

## Regzy has to supply 36 items, and 19 of them block the pilot

This list merges the 14 items from the earlier request list, the 18 inputs identified in the workflow research, and new items arising from the full taxonomy, nomenclature and document-type work. It also includes the 8 asks from the partnership deck: five were already covered (gold set #9, templates #10, timesheet baseline #13, Go/No-Go thresholds #15, commercial model and NDA #17/#24), and three were added as #34–36 (the 5-step process, a sample product tree and the cost of non-compliance). "Must" items block the 30-day pilot; "Should" items are needed before going beyond it. "When" is relative to pilot day 0.

| # | What we need from Regzy | Format | Priority | When | Why | Origin |
|---|---|---|---|---|---|---|
| 1 | Target scope: markets in priority order (US, EU, India, UK, Canada, Australia, Japan…) and device types for the pilot | Ranked list | Must | Day 0 | Bounds the crawl; sets "market reach" weight | Earlier #3 + workflow #1 |
| 2 | 2–3 anonymised pilot device profiles filled in against our ~30-attribute vocabulary, plus 10–20 wider sample devices with classes per market (FDA product code + 21 CFR section, EU class + rule, CDSCO class, SaMD category) | Device profile sheet | Must | Day 0 | Applicability filtering and test data | Earlier #5 + workflow #2 + new |
| 3 | Review and correct the 46-group, two-axis taxonomy (Appendices A and B): add, rename, merge, drop, confirm keywords; mark which groups are in pilot scope | Edited spreadsheet | Must | Week 1 | Drives tagging, filters, impact rules | Earlier #1 (now 46 groups) |
| 4 | Their current applicable standards & regulations list for the pilot devices, with editions, harmonised/recognised status and transition dates | Excel | Must | Day 0 | Baseline "state of the art"; seeds `standard_edition` | Earlier #2 + workflow #3 |
| 5 | Confirm the device-profile attribute vocabulary and the attribute → topic mapping (Section 3 table) | Edited table | Must | Week 1 | Core applicability logic | New |
| 6 | Confirm or fix the cross-market risk-tier crosswalk (devices and IVDs), including US Class II vs EU IIa/IIb | Edited table | Should | Week 2 | Cross-market comparison | Earlier #4 |
| 7 | Their source list (websites, OJ, FDA, MDCG, NB newsletters, Team-NB, national authorities) and current monitoring cadence | List | Must | Day 0 | Coverage check vs our scrapers | Workflow #4 |
| 8 | Historical regulatory change log for 12–24 months, with detection dates | Excel | Must | Day 0 | Back-test recall and time-to-awareness | Workflow #5 |
| 9 | 10–20 completed impact assessments / gap matrices (anonymised), with the impact rating they gave each change | Documents | Must | Week 1 | Gold set for extraction, gap logic and score calibration | Workflow #6 + earlier #7 |
| 10 | Templates: impact assessment, gap matrix, GSPR checklist, standards list, change log, management-review export | Templates | Must | Day 0 | Our output must match theirs | Workflow #7 + earlier #12 |
| 11 | Their change-type, severity and priority scheme, and sign-off on our 8-criterion impact model (weights, bands, decision owners) | Doc + edited table | Must | Week 1 | Align AI labels; scoring and audit trail | Workflow #8–9 + earlier #6 |
| 12 | Which document types matter per market and which to ignore, plus their view of our legal-force codes (LAW/IMPL/GUID/STD/NOTICE/ENF) | Checklist | Must | Week 1 | Filters noise; feeds legal-force score | Earlier #8 + new |
| 13 | Timesheet baseline: hours per triage, per impact assessment, per gap matrix, per client per month | Timesheet extract | Must | Day 0 | ROI baseline (no public benchmark exists) | Workflow #10 |
| 14 | 2–3 named subject-matter reviewers and weekly hours for labelling and review | RACI | Must | Day 0 | Human-in-the-loop and gold set | Earlier #13 + workflow #11 |
| 15 | Acceptance criteria / "definition of done" for an impact assessment, and agreement on the Go/No-Go thresholds | Doc | Must | Week 1 | Evaluation | Workflow #12 + new |
| 16 | Standards access and licensing: which ISO/IEC/ASTM/BIS texts they hold, and whether our AI may read and store extracts | List + licence notes | Must | Day 0 | Standards are copyrighted; legal block is a No-Go trigger | Earlier #9 + workflow #14 |
| 17 | Data protection and confidentiality terms: NDA, anonymisation, hosting region, retention of client device lists | Agreement | Must | Day 0 | Client trust; GDPR / DPDP | Earlier #14 + workflow #15 |
| 18 | Known "hard cases" they missed or nearly missed in the past | List | Must | Week 1 | Stress test; zero-miss criterion | Workflow #18 |
| 19 | Clinical areas / device domains to prioritise, mapped to FDA panels, EMDN categories and CDSCO area lists | Ranked list | Should | Week 2 | Pilot scope | Earlier #11 |
| 20 | Their position on dates and items we flag as conflicting or unconfirmed (see the unverified-items table) | Comments | Should | Week 2 | Avoid showing clients wrong dates | Earlier #10 |
| 21 | Required alert output: format, frequency, recipients | Example report | Should | Week 2 | Portal design | Earlier #12 |
| 22 | Client QMS integration needs: eQMS name, CAPA / change-control ID formats, export format | Spec | Should | Week 3 | Traceability links | Workflow #13 |
| 23 | Validation expectations: will clients treat RegTrack as QMS software needing a validation pack (ISO 13485 4.1.6, FDA CSA)? | Doc | Should | Week 2 | Validation scope | Workflow #16 |
| 24 | Commercial model expectations (revenue share, per-client licence, white label) and at least one client willing to pilot | Term sheet | Should | Week 4 | Go/No-Go | Workflow #17 |
| 25 | Paid sources they use (Cortellis, RAMS, Johner Radar, BIS, Japanese sources) and what we may store | List | Should | Week 2 | Avoid licence breach; coverage gaps | Earlier #9 + new |
| 26 | GMDN status: are they a paying GMDN member, and may codes captured from GUDID be shown to clients? | Yes/no + licence | Should | Week 2 | Commercial users pay for GMDN | New |
| 27 | EMDN version and CDSCO classification-list editions they currently use | Version list | Should | Week 2 | Version-stamp code links | New |
| 28 | India detail they hold: current form mapping (MD-20/21, MD-24/25, MD-26–29, MD-41/42, MD-44), MvPI timelines, India PSUR periodicity, UDI date | Comments on Appendix B rows | Should | Week 3 | Many India rows are ❓ | New |
| 29 | Their tracking of MDCG supersession (which archived document was replaced by which) | Mapping table | Should | Week 3 | EC archive gives no successor links | New |
| 30 | Which "other markets" (UK, Canada, Australia, Japan, others) clients actually need, and local-language needs | Ranked list | Should | Week 4 | Phase-2 scope | New |
| 31 | Which cross-sector laws to include (AI Act, PLD, GDPR/DPDP, REACH/RoHS, Battery Reg, PPWR, NIS2) | Checklist | Should | Week 2 | L-8 and T-G16/G21 scope | New |
| 32 | Which special categories their clients have (custom-made, in-house IVD, Annex XVI, reprocessed SUDs, combination products) | Checklist | Should | Week 2 | L-7 scope | New |
| 33 | Standards watch list review: confirm expected dates for IEC 62304 ed.2, IEC 60601-1 ed.4, ISO 10993-1:2025 EU harmonisation, and any revision work on ISO 14971 / IEC 62366-1 / IEC 81001-5-1 | Comments on Appendix D | Should | Week 3 | Horizon scanning accuracy | New |
| 34 | Their 5-step process (assess gaps → prioritise by patient risk → remediate → validate): who does each step, time taken, inputs/outputs, and where it gets stuck | Process table | Must | Day 0 | Decides which screens to build first (deck slide 6) | Deck |
| 35 | One sample product broken into subsystems and parts (like syringe → fluid-delivery subsystem → rubber stopper), with which tests each part carries | Product tree | Must | Week 1 | Shows how one rule cascades into re-testing (deck slide 3) | Deck |
| 36 | How they measure the cost of non-compliance for clients (time-to-market delay, redesign cost, fines) and any client figures | Short note | Should | Week 2 | Defines willingness-to-pay and ROI story (deck slide 3) | Deck |

---

## Go/No-Go for the 30-day pilot hinges on zero missed critical changes

The thresholds below are proposals; no published industry standard exists, so they must be agreed with Regzy in week 1 (request #15). The pilot scope assumes the earlier plan: **US FDA first** (foiclass, eCFR and the Federal Register API), because those sources are free, documented and join cleanly on product code ↔ regulation number ↔ CFR reference ([FDA](https://www.fda.gov/medical-devices/classify-your-medical-device/download-product-code-classification-files)), with EU MDCG and harmonised-standards decisions added if Regzy ranks the EU first, and India's e-Gazette (reusing the MoRTH scraper) if they rank India first.

| Week | Build and review work | Regzy involvement | Checkpoint |
|---|---|---|---|
| 1 | Receive Day-0 inputs; load taxonomy (46 groups), attribute vocabulary, foiclass and pilot device profiles; set up doc-type classifier with ID regexes | Taxonomy and attribute review; agree thresholds | Inputs #1–2, 4, 7–8, 10, 13–14, 16–17 received |
| 2 | Back-test scrapers on Regzy's 12–24-month change log; tag documents on both axes; detect lifecycle links | Label a 50–100 document sample (type, force, groups) | Recall on back-test measured |
| 3 | Qwen extraction of requirements; applicability suggestions per device; impact score auto-fill; draft impact assessments in Regzy templates | Review drafts against gold set (#9) | Precision/recall and accuracy measured |
| 4 | Timed comparison (manual vs RegTrack) on 3–5 live changes; mock audit trace; validation-pack draft; Go/No-Go meeting | Timesheets; sign-off decisions | Go / extend / No-Go |

| Area | Criterion | Proposed Go threshold |
|---|---|---|
| Detection recall | Known relevant changes in the back-test found | ≥95%, and **zero missed critical or mandatory changes** |
| Time-to-awareness | Median days from publication to alert | ≤7 days, and better than Regzy's baseline |
| Triage precision | Share of alerts experts mark relevant | ≥60–70% (some noise is fine if recall is high) |
| Taxonomy tagging | Documents tagged to the correct T and L group (top-3) | ≥90% on the labelled sample (new) |
| Document type and lifecycle | Correct type, legal force, draft/final state, supersedes/amends links | ≥95% type and state; ≥90% links (new) |
| Requirement extraction | Recall / precision vs gold set | Recall ≥90%, precision ≥80% |
| Dates and versions | Effective date, transition end, edition, harmonised/recognised status | ≥98% |
| Applicability | Device/market mapping agrees with Regzy | ≥85% suggested-correct, with every miss explainable from the reason trace (new) |
| Time saved | Consultant hours per change assessed | ≥30–50% less than baseline |
| Output usability | Drafts accepted with minor edits | ≥70% |
| Traceability | Source → requirement → gap → action chain complete | 100% of pilot items |
| Validation | Validation pack (intended use, risk, tests) drafted and accepted by Regzy QA | Draft exists and accepted |
| Commitment | Must-items delivered on time; reviewer hours delivered | Yes |
| Commercial | Pricing and roles agreed; ≥1 paying client willing to pilot | Yes |
| **No-Go triggers** | Any missed critical change; a hallucinated requirement accepted without a flag; a legal block on standards text; Regzy unable to supply items #2, #9 or #14 | Any one → No-Go or extend |

The new rows (taxonomy tagging, document lifecycle, applicability) come from this round's work and are our suggestion. The rest come from the workflow research and are equally unvalidated.

---

## Unverified items to check before showing clients

| # | Item | Problem | How to check |
|---|---|---|---|
| 1 | Most standard editions in Appendix A (⚠️ rows) | Background knowledge; FDA DB and ISO catalogues not crawled | FDA Recognized Consensus Standards DB; ISO/IEC catalogues |
| 2 | Contents of EU decisions 2025/681, 2025/2078, 2026/760, 2026/1231 and IVDR list 2021/1195 amendments | EUR-Lex fetch blocked | EUR-Lex |
| 3 | EU harmonisation of ISO 10993-1:2025 | Not found | EUR-Lex / SMEI list |
| 4 | Revision status of ISO 14971, IEC 62366-1, IEC 81001-5-1, ISO 11135, IEC 82304-1, ISO 15223-1, ISO 10993-5, ISO/TS 10974, IEC 60825-1 | No primary source | ISO/IEC project pages |
| 5 | EU AI Act high-risk date for device AI (2 Aug 2027) vs Digital Omnibus delay | In flux | EUR-Lex / OEIL |
| 6 | PCCP final guidance date (Dec 2024 vs Aug 2025) | Sources conflict | FDA guidance page |
| 7 | Executive Order 14434 "Super Intelligence" wording on an FDA page | Unusual | Federal Register EO listing |
| 8 | India: Rule 7 standards hierarchy wording, BIS numbers (e.g. IS 13450), MD-20/21, MD-24/25, MD-26–29, MD-41/42 forms, MvPI and PSUR timelines, UDI (Rule 46) date, record retention | Not verified in gazette | e-Gazette, CDSCO |
| 9 | India draft 270(E) → final 744(E) link | Inferred | Compare gazette texts |
| 10 | IVDR transition sub-dates under Reg 2024/1860 (QMS / NB application by class) | Partly from knowledge | EUR-Lex 2024/1860 |
| 11 | MDR Art 78 coordinated assessment mandatory date (May 2027?) | Uncertain | MDR text |
| 12 | UK CE-recognition end dates (2028 / 2030) vs possible indefinite recognition | Amended repeatedly | MHRA |
| 13 | Canada, Australia, Japan vigilance timelines; AusUDID dates | Not fetched | Health Canada, TGA, PMDA |
| 14 | EU HTA joint clinical assessments for devices from 12 Jan 2026 | Not verified | EU HTA page |
| 15 | MDUFA VI reauthorisation status and FY2027 fees; De Novo eSTAR mandatory date | Not fetched | FDA MDUFA and eSTAR pages |
| 16 | FDA 2-letter panel codes; total product-code count (~6,000–7,000) | Background knowledge | Compute from foiclass |
| 17 | EU NB scope code numbers (MDS 1001–1013, MDT 2001–2012) | Annex I not fetched | EUR-Lex 2017/2185 |
| 18 | Exact MDR/IVDR Annex VIII rule wording (Appendix C) | Background knowledge | EUR-Lex |
| 19 | GMDN pricing (free since 2019 vs paid commercial tiers) | Sources conflict; GMDN page treated as current | GMDN licence (May 2026) |
| 20 | Document-type cue phrases marked ⚠️ (interim/direct final rule wording, "Contains Nonbinding Recommendations" banner, docket D/P suffixes, India "in supersession of") | Not seen in real documents | Sample 20–50 real documents per type |
| 21 | CRA and RED delegated-act exclusions for MDR/IVDR devices; PFAS restriction; Battery Reg and PPWR medical exemptions | Background knowledge | EUR-Lex |
| 22 | ISO/TR 20416 status (cited as draft by Johner) | Unclear | ISO catalogue |

---

## Conclusion

The jump from 14 to 46 groups is not scope creep; it reflects that MedTech applicability depends on device *attributes* far more than on device *category*. Two catheters in the same EMDN group can face different rules because one carries a drug coating, uses animal-derived collagen or is radiation-sterilised. That is why the device profile, not the taxonomy, is the real engine of the product, and why Regzy's most valuable inputs are filled-in device profiles and a gold set of past impact decisions rather than a list of websites. The taxonomy is the vocabulary; the profile and the rule predicates are the grammar.

The second insight is that **document lifecycle is where MedTech intelligence most often goes wrong**. FDA hides orders inside "Rule", the EU archives guidance without naming a successor, and India gives a final rule a different number from its draft. A tracker that gets editions right but misreads a superseded MDCG revision or an unconfirmed Indian draft will lose a consultancy's trust faster than one that misses an obscure standard. So the pilot should measure lifecycle accuracy as seriously as extraction accuracy, keep every impact decision human-signed, and treat the EU revision trilogues in 2027 as the first live test: the tracker should show the proposal, the Council text and the Parliament text as linked, non-binding versions until the final regulation appears in the Official Journal.

---

## Appendix A. Full technical / product-safety taxonomy (30 groups, 254 rows)

Rows are mostly background knowledge (⚠️) unless marked ✅; the ✅ items were checked against FDA Recognition List 066 ([FR 2026-17229](https://www.govinfo.gov/content/pkg/FR-2026-08-24/html/2026-17229.htm)), EU Decisions 2026/193 ([EUR-Lex](https://eur-lex.europa.eu/eli/dec_impl/2026/193/oj/eng)) and 2026/2479 ([EUR-Lex](https://eur-lex.europa.eu/eli/dec_impl/2026/2479/oj/eng/pdf)), and the other sources cited in the body. ★ = new versus the 14-group draft. "Regs" lines give the governing rules per group.

**Regulation shorthand.** US: FD&C Act; 21 CFR 820 = QMSR (in force 2 Feb 2026, incorporates ISO 13485 by reference); 801 labelling; 830 UDI; 803 MDR reporting; 807/814 510(k)/PMA; 3 and 4 combination products; 1000–1050 radiation-emitting products; 1271 HCT/Ps; §524B cyber devices. EU: MDR 2017/745 (GSPR = Annex I); IVDR 2017/746; MDR harmonised list = Decision 2021/1182; IVDR list = Decision 2021/1195 ⚠️. India: MDR 2017; Rule 7 standards hierarchy (BIS first, then ISO/IEC, then pharmacopoeia, then validated manufacturer standards) ⚠️ verify wording in the [MDR 2017 PDF](https://cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2022/m_device/mdr,%202017%20(1).pdf); Essential Principles checklist; Fifth Schedule QMS ⚠️. India software guidance: [CDSCO](https://www.cdsco.gov.in/opencms/export/sites/CDSCO_WEB/Pdf-documents/Guidance-document-on-Medical-Device-Software-under-MDR-2017.pdf).

### T-G1. Quality management system (FDA: General I)

Regs: 21 CFR 820 (QMSR); MDR Art 10(9), Annex IX; IVDR Art 10; India MDR Fifth Schedule.

| Sub-topic | Meaning (one line) | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| QMS requirements | Company-wide quality system | ISO 13485:2016 (+EN A11:2021) ✅ (status) | QMS, QMSR, design controls, CAPA | All |
| Design & development controls | Planned, verified, validated design | ISO 13485 §7.3; 21 CFR 820 | design input/output, DHF, V&V | All |
| Process validation | Proving special processes give consistent output | GHTF SG3/N99-10 ⚠️; ISO 13485 §7.5.6 | IQ/OQ/PQ, validation master plan | Mfg of all devices |
| Software validation for QMS/production tools | Validating non-product software | ISO/TR 80002-2:2017 ⚠️; FDA Computer Software Assurance guidance ❓ (final date) | CSA, CSV, tool validation | All manufacturers |
| Supplier/purchasing controls | Control of suppliers and outsourced processes | ISO 13485 §7.4 | supplier audit, critical supplier | All |
| Post-market surveillance (technical side) | Field data feeding back into design/risk | ISO/TR 20416:2020 ⚠️ | PMS plan, PSUR, trend reporting | All |
| Production environment / cleanrooms | Controlled air cleanliness for manufacture | ISO 14644-1:2015, ISO 14644-2 ⚠️; ISO 14698 ⚠️ | cleanroom class, ISO 7/8, bioburden | Sterile, implant, IVD |
| Medical device single audit | Multi-country QMS audit scheme | MDSAP (IMDRF) ⚠️ | MDSAP, audit model | All exporting |

### T-G2. Risk management (General I)

Regs: MDR Annex I §1–9; QMSR (risk within design); India Essential Principles.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Core risk management | Hazard ID, estimate, control, residual risk | ISO 14971:2019 ⚠️; EN ISO 14971:2019/A11:2021 ⚠️ | hazard, harm, risk acceptability, benefit-risk | All |
| Risk guidance | How to apply 14971 | ISO/TR 24971:2020 ⚠️ | P1/P2, risk matrix | All |
| ML/AI risk | 14971 applied to machine learning | **ISO/TS 24971-2:2026 ✅**; AAMI TIR34971:2023 ✅ (via NSF) | bias, data drift, overfitting | AI/ML SaMD/SiMD |
| Security risk | Security risk process alongside safety risk | ANSI/AAMI SW96:2023 ✅; AAMI TIR57 ⚠️ | threat, exploitability | Connected devices |
| Benefit-risk & essential performance | Linking risk to EP and clinical benefit | IEC 60601-1 §4.3 ⚠️ | essential performance, basic safety | Electrical |

### T-G3. Biological evaluation / biocompatibility (FDA: Biocompatibility)

Regs: MDR Annex I §10.1–10.2; FDA Biocompatibility guidance (2023) ✅ (ref via NAMSA); India Essential Principles.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Evaluation framework | Risk-based biological plan | **ISO 10993-1:2025 (6th ed.) ✅**; FDA partial recognition 25 May 2026 ✅ | BEP/BER, contact category, endpoints | Patient-contacting |
| Cytotoxicity | Cell toxicity test | ISO 10993-5:2009 ❓ (revision under way) | MEM elution, L929 | All contacting |
| Sensitisation / irritation | Allergy, skin irritation | ISO 10993-10:2021, ISO 10993-23:2021 ⚠️ | GPMT, LLNA, RhE | All contacting |
| Systemic toxicity / pyrogenicity | Whole-body effects, fever | ISO 10993-11:2017 ⚠️; USP <151> ⚠️ | acute systemic, MMP, rabbit pyrogen | Blood/tissue contact |
| Genotoxicity / carcinogenicity / reproductive tox | DNA damage, cancer, reproduction | ISO 10993-3:2014 ⚠️ | Ames, micronucleus | Prolonged/permanent |
| Implantation | Local tissue effects | **ISO 10993-6:2026 ✅ (EN)** | histopathology | Implants |
| Haemocompatibility | Blood interactions | **ISO 10993-4:2017/A1:2025 ✅** | haemolysis, thrombogenicity, complement | Blood-contacting |
| Sample prep | Extraction methods | **ISO 10993-12:2021/A1:2025 ✅** | extraction ratio, polar/non-polar | All tests |
| Chemical characterisation | E&L chemistry | ISO 10993-18:2020/A1:2022 ⚠️ | extractables, leachables, AET | All contacting |
| Toxicological risk assessment | Allowable limits for chemicals | ISO 10993-17:2023 ⚠️ | TI, TCL, MoS | All contacting |
| Degradation products | Breakdown products of polymers, metals, ceramics | ISO 10993-9, -13, -14, -15 ⚠️ | degradation, absorbable | Absorbable/implants |
| Physico-chemical / morphology | Material characterisation | ISO/TS 10993-19 ⚠️ | surface, morphology | Implants |
| Immunotoxicity | Immune effects | ISO/TS 10993-20 ⚠️ | immunotox | Long-term implants |
| EO residuals | Sterilant residue limits | **ISO 10993-7:2026 ✅ (EN)** | ECH, EO residual | EO-sterilised |
| Breathing gas pathway biocompatibility ★ | Particulates/VOCs from gas paths | **ISO 18562-1…-4:2024 ✅** | VOC, PM2.5, condensate | Ventilators, CPAP, masks |
| Animal welfare / NAMs | Reducing animal tests | ISO 10993-2 ⚠️ | 3Rs, in-vitro alternatives | All |

### T-G4. Software, SaMD and health software (FDA: Software/Informatics)

Regs: MDR Rule 11, Annex I §17; MDCG 2019-11 ⚠️; FDA software premarket guidance (2023) ⚠️; FDA "Policy for Device Software Functions" ⚠️; India CDSCO software guidance ✅.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Software lifecycle | Development process for device software | IEC 62304:2006+A1:2015 ⚠️; **ed.2 at FDIS since May 2026 ✅** | software safety class, SOUP, unit verification | SaMD, SiMD |
| Health software product safety | Standalone health software | IEC 82304-1:2016 ⚠️ | health app, product validation | SaMD, apps |
| Qualification & classification | Is it a device, and which class | MDCG 2019-11; IMDRF SaMD N12 ⚠️ | Rule 11, CDS, intended purpose | Software |
| Clinical decision support | Device vs non-device CDS | FDA CDS guidance (2022) ⚠️ | CDS criteria, 520(o) | Software |
| Mobile medical apps / wellness | Enforcement discretion / not a device | FDA MMA & General Wellness guidance ⚠️ | wellness, low risk | Apps, wearables |
| Software change / SBOM | Controlling updates and components | FDA guidance; IEC 81001-5-1 ⚠️ | SBOM, SOUP, OTS | Software |
| Production software & tools | Tool qualification | ISO/TR 80002-2 ⚠️ | tool validation | Mfg |
| Software in IT networks | Hospital network risk | IEC 80001-1:2021 ⚠️ | responsible organisation, IT network | Connected |

### T-G5. Artificial intelligence / machine learning ★ (split out of software)

Regs: EU AI Act (EU) 2024/1689. High-risk duties for MDR/IVDR AI via Art 6(1) apply from 2 Aug 2027 ❓ (a delay proposed in the Digital Omnibus is unresolved, flag); FDA PCCP guidance (final Dec 2024) ⚠️; FDA AI-enabled device software functions draft guidance (Jan 2025) ⚠️; MDCG 2025-6 AI Act/MDR interplay ❓.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| AI management system | Organisation-level AI governance | ISO/IEC 42001:2023 ⚠️ | AIMS | AI developers |
| AI risk management | Generic AI risk | ISO/IEC 23894:2023 ⚠️ | AI risk | AI |
| Device ML risk | ML risk in a device | ISO/TS 24971-2:2026 ✅; AAMI TIR34971:2023 ✅ | bias, drift | AI SaMD |
| AI lifecycle | Engineering process | ISO/IEC 5338:2023 ⚠️; IEC 62304 ed.2 adds AI lifecycle ✅ | MLOps, model training | AI |
| Data quality & bias | Training/test data quality | ISO/IEC 5259 series ⚠️; ISO/IEC TR 24027 ⚠️ | dataset, representativeness, bias | AI |
| AI quality/performance | Quality model for AI systems | ISO/IEC 25059 ⚠️ | robustness, accuracy | AI |
| Change control (PCCP) | Pre-approved model updates | FDA PCCP guidance ⚠️ | PCCP, retraining, locked vs adaptive | AI |
| Transparency / explainability | User info about AI | FDA GMLP principles (with HC/MHRA) ⚠️; AI Act Art 13 ⚠️ | model card, explainability | AI |
| UK/other AI validation | Clinical AI validation | BS 30440:2023 ⚠️ | AI validation framework | AI |

### T-G6. Cybersecurity (technical)

Regs: FD&C §524B (cyber devices) ✅ (via FDA DB); FDA premarket cybersecurity guidance (2023, updated 2025) ⚠️; MDR Annex I §17.2, 17.4; MDCG 2019-16 ⚠️; EU CRA 2024/2847 excludes MDR/IVDR devices ⚠️; RED Delegated Reg 2022/30 excludes MDR/IVDR devices ⚠️; India CDSCO software guidance; DPDP Act 2023 (data) ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Secure product lifecycle | Security in the dev process | IEC 81001-5-1:2021 ⚠️ | SPDF, secure coding | Software devices |
| Security risk management | Threat model and controls | ANSI/AAMI SW96:2023 ✅; AAMI TIR57 ⚠️ | threat model, attack surface | Connected |
| Security testing | Pen test, fuzzing | UL 2900-1 / UL 2900-2-1 ⚠️ | penetration test, fuzz | Connected |
| Vulnerability scoring & disclosure | Rating and handling vulns | CVSS 3.1 (FDA 13-142; transition extended) ✅; ISO/IEC 29147, 30111 ⚠️ | CVE, CVD, CVSS | Connected |
| SBOM | Software parts list | NTIA minimum elements ⚠️; §524B ✅ | SBOM, SPDX, CycloneDX | Cyber devices |
| Security labelling/info for operators | Disclosure for hospitals | IEC TR 60601-4-5 ⚠️; MDS2 form ⚠️ | MDS2, security capabilities | Connected |
| Post-market security | Patching, monitoring | AAMI TIR97 ⚠️ | patch, end of support | Connected |

### T-G7. Interoperability & data exchange ★

Regs: FDA Interoperable Devices guidance (2017) ⚠️; MDR Annex I §14.5; EU EHDS (EU) 2025/327 ⚠️; India ABDM standards / EHR Standards 2016 ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Device communication (PoC) | Device-to-device/system messaging | ISO/IEEE 11073 family; **IEEE 11073-10207-2017+Cor1-2025 ✅**; SDC 11073-20702 ⚠️ | SDC, BICEPS, PHD | Monitors, PHDs |
| Health data exchange | EHR integration | HL7 v2, HL7 FHIR R4/R5 ⚠️ | FHIR, HL7, CDA | Software, connected devices |
| Imaging data | Image format/communication | DICOM (NEMA PS3) ⚠️ | DICOM, PACS, RDSR | Imaging |
| Integration profiles | Workflow profiles | IHE PCD, RAD ⚠️ | IHE, PCD-01 | Connected |
| Mobile health data | Wearable/sleep/activity data | **IEEE 1752.1-2021 ✅** | open mHealth | Wearables |
| Interoperability safety | System-level safety | ANSI/AAMI/UL 2800-1 ⚠️ | interoperable item | Systems |

### T-G8. Usability / human factors / ergonomics

Regs: MDR Annex I §5, §22 (lay users); FDA HF guidance (2016) + 2022 draft on HF in submissions ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Usability engineering process | Design for safe use | IEC 62366-1:2015+A1:2020 ⚠️ | use error, critical task, summative | All with UI |
| Usability guidance | How to apply it | IEC TR 62366-2:2016 ⚠️ | formative evaluation | All |
| ME equipment usability | Collateral to 60601 | IEC 60601-1-6 (+A2:2020) ⚠️ | usability file | Electrical |
| Human factors design | Ergonomic design guidance | ANSI/AAMI HE75 ⚠️ | anthropometrics, display design | All |
| Lay user / self-testing | Design for non-professionals | MDR Annex I §22; IVDR self-tests ⚠️ | lay person, self-test | Home, OTC IVD |
| Physical ergonomics ★ | Forces, reach, posture | ISO 9241-210 ⚠️; HE75 ⚠️ | grip force, posture | Handheld, surgical tools |

### T-G9. Electrical safety & essential performance (FDA: General II)

Regs: MDR Annex I §14, §18; FDA recognises IEC 60601 series; India BIS IS 13450 (= IEC 60601) ❓; CDSCO Rule 7.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| General safety (ME equipment) | Shock, fire, mechanical, thermal | IEC 60601-1:2005+A1:2012+A2:2020 (ed 3.2) ✅ (via IEC CSV listing) | basic safety, MOPP/MOOP, leakage current | Active devices |
| Mechanical hazards | Moving parts, stability, mass | 60601-1 cl. 9 ⚠️ | pinch point, tip-over | Active devices |
| Thermal / burns | Surface temperature limits | 60601-1 cl. 11; IEC/TS? ⚠️ | applied part temperature | Active |
| Fire & oxygen-rich environment | Ignition risk | 60601-1 cl. 11.2 ⚠️ | O2-rich, flammability | Respiratory, OR |
| Physiologic closed-loop | Auto control loops | IEC 60601-1-10 (+A2:2020) ⚠️ | PCLCS | Closed-loop therapy |
| Lab / IVD equipment safety | Non-patient electrical | IEC 61010-1 ed 3 + A1:2016 ⚠️; IEC 61010-2-101 ⚠️ | lab equipment | IVD analysers |
| Recurrent / in-service testing | Field safety tests | IEC 62353:2014 ⚠️ | recurrent test | Hospital equipment |
| Power supplies / ITE | Components | IEC 62368-1 ⚠️ | adapter, ES1 | Accessories |
| Electrical vocab (new) | IEV 880 terms for health equipment | IEC 60050-880 (new, in development) ✅ (PMDA) | terminology | All active |

### T-G10. EMC & electromagnetic environment (General II)

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| EMC for ME equipment | Emissions and immunity | IEC 60601-1-2:2014+A1:2020 (ed 4.1) ✅ (IEC CSV) | ESD, radiated immunity, CISPR 11 | Active devices |
| EMC risk guidance | Risk-based EMC | IEC TS 60601-4-2 ⚠️ | EM disturbances | Active |
| IVD/lab EMC | EMC for lab equipment | IEC 61326-2-6 ⚠️ | 61326 | IVD instruments |
| AIMD EMC | Implant immunity | ISO 14117:2019 ⚠️; EN 50527 (workers with AIMD) ⚠️ | pacemaker EMI | AIMD |
| Wheelchair EMC | Mobility devices | **ISO 7176-21:2025 ✅** | wheelchair EMC | Powered wheelchairs |
| Emissions (radio disturbance) | Limits for ISM equipment | CISPR 11 ⚠️; 47 CFR Part 18 ⚠️ | Class A/B, Group 1/2 | Active |

### T-G11. Wireless / RF and coexistence ★ (earlier flagged)

Regs: FCC 47 CFR Parts 15, 18, 95 (MedRadio, WMTS) ⚠️; FDA RF Wireless guidance (2013) ⚠️; EU RED 2014/53/EU (applies with MDR) ⚠️; India WPC ETA approval and TEC MTCTE ❓.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Radio equipment compliance | Spectrum/radio rules | ETSI EN 300 328, EN 301 489-1/-17, EN 301 839 (MedRadio) ⚠️ | RED, FCC ID, ETA | BLE/WiFi devices, implants |
| Wireless coexistence | Works near other radios | ANSI C63.27-2021 ⚠️; AAMI TIR69:2017 ⚠️ | coexistence, QoS | Wireless devices |
| RF exposure (SAR) | Human RF exposure | IEC 62209, IEC/IEEE 62209-1528 ⚠️; FCC SAR rules; 60601-1 ed4 adds SAR ✅ | SAR, MPE | Body-worn radios |
| Medical telemetry / WMTS | Hospital telemetry bands | 47 CFR 95 subpart H ⚠️ | WMTS | Telemetry |

### T-G12. Collateral & environment-of-use topics ★

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Home healthcare environment | Devices used at home | IEC 60601-1-11:2015+A1:2020 ⚠️; FDA home-use guidance (2014) ⚠️ | home use, lay operator, IP rating | Home devices |
| EMS environment | Ambulances, aircraft, field use | IEC 60601-1-12:2014+A1:2020 ⚠️; RTCA DO-160 ⚠️; EN 1789 ⚠️ | EMS, shock/vibration | Transport ventilators, defibs |
| Alarm systems | Alarm design | IEC 60601-1-8:2006+A1+A2:2020 ⚠️ | alarm priority, alarm fatigue, auditory | Monitors, pumps, vents |
| Environmentally conscious design | Eco-design for ME equipment | IEC 60601-1-9 (+A2:2020) ⚠️ | eco-design, LCA | Active |
| Ingress protection / climate | Water/dust/temperature | IEC 60529 ⚠️; IEC 60068 ⚠️ | IPX, IP22 | Portable |
| Collaterals folded into ed.4 | Status flag | 60601-1 ed.4 will absorb collaterals ✅ | – | – |

### T-G13. Sterilisation & sterility assurance (FDA: Sterility)

Regs: MDR Annex I §11; 21 CFR 820; FDA sterility submission guidance (2016/2024) ⚠️; India Rule 7 / Pharmacopoeia.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Ethylene oxide | EO process validation | ISO 11135:2014+A1:2018 ⚠️ | EO, SAL 10⁻⁶ | Plastics, kits |
| Radiation | Gamma/E-beam/X-ray | **ISO 11137-1:2025 / EN 2026 ✅**; ISO 11137-2, -3 ⚠️ | VDmax, dose audit | Single-use |
| Moist heat | Steam | **ISO 17665:2024 ✅** | steam, F0 | Reusables, liquids |
| VH2O2 | Vaporised hydrogen peroxide | ISO 22441:2022 ⚠️ | VHP | Heat-sensitive |
| Low-temperature steam formaldehyde | LTSF | ISO 25424 ⚠️ | LTSF | Hospital |
| Dry heat | Dry heat | ISO 20857 ⚠️ | depyrogenation | Glass, metals |
| General sterilant | New sterilants | ISO 14937 ⚠️ | novel sterilant | New modalities |
| Aseptic processing | Sterile without terminal step | ISO 13408 series ⚠️ | media fill | Biologic devices |
| Liquid chemical sterilants | Tissue devices | ISO 14160 ⚠️ | glutaraldehyde | Animal tissue |
| Microbiology methods | Bioburden, sterility tests | ISO 11737-1:2018+A1:2021, -2:2019 ⚠️ | bioburden | All sterile |
| Indicators | BIs and CIs | ISO 11138, ISO 11140 ⚠️ | biological indicator | Sterilisation |
| Sterile claim | "Sterile" labelling | EN 556-1 ⚠️ | sterile symbol | Sterile |
| Endotoxin / pyrogen | Bacterial endotoxin limits | ANSI/AAMI ST72 ⚠️; USP <85>, <161> ⚠️ | LAL, EU/device | Blood/CSF contact |
| Sterilisers (equipment) | Steriliser equipment itself | EN 285, ISO/IEC 61010-2-040 ⚠️ | autoclave | Hospital sterilisers |

### T-G14. Packaging, shelf life & transport

Regs: MDR Annex I §11.4, §13; 21 CFR 820.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Sterile barrier systems | Packaging materials and design | ISO 11607-1:2019 + A1:2023 ✅ | SBS, microbial barrier | Sterile |
| Packaging process validation | Sealing/forming | ISO 11607-2:2019 + A1:2023 ⚠️ | seal validation | Sterile |
| Seal / integrity tests | Test methods | ASTM F88, F1929, F2096, F1886 ⚠️ | seal strength, dye, bubble | Sterile |
| Accelerated ageing / shelf life | Expiry proof | ASTM F1980 ⚠️; FDA shelf-life guidance (1991) ⚠️ | Q10, real-time ageing | All with expiry |
| Product stability (IVD) | Reagent stability | EN ISO 23640:2015 ⚠️ | open-vial, in-use | IVD |
| Transport / distribution testing ★ | Survive shipping | ASTM D4169 ⚠️; ISTA 2A/3A ⚠️ | drop, vibration, distribution simulation | All |
| Cold chain ★ | Temperature-controlled supply | ISO 15223 temp symbols; IATA ⚠️ | 2–8 °C, excursion | IVD reagents, biologic devices |
| Packaging waste ★ | Packaging law | EU PPWR (EU) 2025/40 (main parts apply from Aug 2026; some medical exemptions) ❓ | recyclability, PPWR | All in EU |

### T-G15. Reprocessing, cleaning & reuse

Regs: MDR Art 17 + CS 2020/1207 (reprocessed SUDs) ⚠️; MDR Annex I §23.4(n); FDA reprocessing guidance (2015, updated 2017) ⚠️; 21 CFR SUD reprocessor rules ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Reprocessing instructions | Manufacturer IFU for reuse | ISO 17664-1:2021, -2:2021 ⚠️ | IFU, cleaning instructions | Reusable devices |
| Cleaning validation | Proving cleanliness | ANSI/AAMI ST98:2022 ⚠️; AAMI TIR12, TIR30 ⚠️ | protein, TOC, ATP | Reusables, endoscopes |
| Washer-disinfectors | Equipment and test soils | ISO 15883 series; **ISO 15883-6:2026 ✅** | WD, A0, test soil | WD, endoscopes |
| Disinfection efficacy | Chemical disinfectants | EN 14885 ⚠️; EPA/FDA HLD ⚠️ | HLD, sporicidal | Semi-critical |
| SUD reprocessing | Third-party reprocessing | CS 2020/1207 ⚠️ | SUD, reprocessor | Single-use |
| Endoscope-specific | Duodenoscopes etc. | FDA duodenoscope communications ⚠️ | duodenoscope, elevator | Endoscopes |

### T-G16. Materials, chemicals & substances of concern ★ (earlier flagged)

Regs: MDR Annex I §10.4 (CMR 1A/1B or ED > 0.1 % w/w, justification) ⚠️; REACH 1907/2006 (SVHC Art 33) ⚠️; RoHS 2011/65/EU + 2015/863 (category 8 medical) ⚠️; POPs Reg 2019/1021 ⚠️; Mercury Reg 2017/852 ⚠️; PFAS universal restriction proposal ❓ (status); US California Prop 65, TSCA ⚠️; India RoHS-like duties under E-Waste Rules 2022 ❓.

| Sub-topic | Meaning | Key standards / guidance | Keywords | Applies to |
|---|---|---|---|---|
| CMR / endocrine disruptors | Hazardous substance limits | MDR §10.4; SCHEER phthalate guidelines ⚠️ | CMR, ED, 0.1 % w/w | Invasive, drug/body-fluid contact |
| Phthalates (DEHP) | Plasticiser restriction | SCHEER guidelines; REACH Annex XIV/XVII ⚠️ | DEHP, DINCH | PVC tubing, bags |
| REACH SVHC | Candidate list communication | REACH Art 33 ⚠️ | SVHC, SCIP database | All EU |
| RoHS | Restricted substances in EEE | RoHS Annex II/IV, exemptions ⚠️; IEC 63000 ⚠️ | Pb, Cd, Hg, RoHS exemption | Electrical devices |
| PFAS ★ | Forever chemicals | EU PFAS restriction (pending) ❓ | PTFE, fluoropolymer | Catheters, coatings |
| Material specs: metals | Implant metals | ISO 5832 series; ASTM F136, F75, F799-25 ✅, F138 ⚠️ | Ti-6Al-4V, CoCr | Implants |
| Material specs: polymers/ceramics | Implant polymers, ceramics | ISO 5834 UHMWPE; ISO 6474; ASTM F2026 PEEK ⚠️ | UHMWPE, PEEK, zirconia | Implants |
| Materials test reporting | Standard test reports | **ASTM F3766-25 ✅** | test report summary | Materials |
| Latex ★ | Natural rubber allergy | 21 CFR 801.437 labelling ⚠️; ASTM D6499 ⚠️; ISO 15223-1 symbol | latex, NRL, "contains latex" | Gloves, catheters, condoms |
| Antimicrobial/medicinal coatings ★ | Silver, antibiotics on devices | ISO 22196 ⚠️; MDR Rule 14 ⚠️ | antimicrobial claim, silver | Catheters, dressings |
| Corrosion / metal ions | Corrosion behaviour | ASTM F2129, F1089 ⚠️ | pitting, nickel release | Implants, instruments |

### T-G17. Combination products & drug–device ★ (earlier flagged)

Regs: 21 CFR Part 3 (PMOA), Part 4 (cGMP) ⚠️; MDR Art 1(8)/(9), Art 117 ⚠️; EMA quality guideline for DDCs (2021) ⚠️; India CDSCO combination-product classification ❓.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Classification / PMOA | Drug or device lead | 21 CFR 3 ⚠️ | PMOA, RFD | Combos |
| Integral drug-device (Art 117) | NB opinion for drug products | MDR Art 117 ⚠️ | NBOp, DDC | Pre-filled pens, inhalers |
| Devices with ancillary medicinal substance | Drug in device | MDR Annex IX §5.2 ⚠️ | ancillary substance, EMA consult | Drug-eluting stents |
| Pen injectors / autoinjectors | Needle-based injection | ISO 11608 series ⚠️ | dose accuracy, autoinjector | Pens |
| Needle-free injectors | Jet injectors | ISO 21649 ⚠️ | needle-free | Jet injectors |
| Inhalation devices | Aerosol delivery | ISO 20072 ⚠️ | MDI, DPI | Inhalers |
| Substance-based devices | Absorbed substances | MDR Rule 21 ⚠️ | substance-based | Nasal sprays, gels |

### T-G18. Animal / human tissue & biologics ★ (FDA: Tissue Engineering)

Regs: Reg (EU) 722/2012 ⚠️; MDR Art 1(6)(g), Annex I §13 ⚠️; 21 CFR 1271 ⚠️; FDA animal-derived materials guidance (2019) ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Animal tissue risk management | Sourcing and TSE risk | ISO 22442-1, -2, -3 ⚠️ | TSE, BSE, sourcing | Bovine/porcine devices |
| Human cells/tissue derivatives | Human-origin materials | 21 CFR 1271; MDR Art 1(6)(g) ⚠️ | HCT/P | Tissue grafts |
| Tissue-engineered products | Scaffolds, biomaterials | ASTM F04 TEMPs standards; **ASTM F2064-25 alginates ✅** | scaffold, collagen | TEMPs |
| Viral inactivation | Virus removal validation | ISO 22442-3 ⚠️ | viral clearance | Tissue devices |
| Microbial-origin substances | Bacterial cellulose, hyaluronic acid | MDR Annex I §13.3 ⚠️ | HA | Fillers |

### T-G19. Radiation-emitting devices ★ (FDA: Radiology)

Regs: 21 CFR 1000–1050 (1020 X-ray, 1040 lasers/sunlamps, 1030 microwave) ⚠️; Euratom BSS 2013/59 ⚠️; India AERB licensing under Atomic Energy (Radiation Protection) Rules 2004 ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Ionising radiation protection | Diagnostic X-ray protection | IEC 60601-1-3 (+A2:2021) ⚠️ | leakage radiation, dose | X-ray |
| X-ray equipment | Generator, CT, mammography, dental | IEC 60601-2-54, -2-44, -2-45, -2-43, -2-63, -2-65 ⚠️ | CTDI, DAP | Imaging |
| Radiotherapy | Linacs, brachy | IEC 60601-2-1, -2-17, -2-64 ⚠️ | MU, beam | RT |
| Dose reporting | Dose structured reports | IEC 61910-1, IEC 62985 ⚠️; DICOM RDSR | RDSR, SSDE | CT, fluoroscopy |
| Lasers | Laser product safety | IEC 60825-1 ❓ (ed 3 2014; ed 4); **IEC 60601-2-22 + AMD1:2026 ✅**; 21 CFR 1040.10/.11 | laser class, MPE, Laser Notice 56 | Surgical/aesthetic lasers |
| Non-laser light / IPL | IPL, LED therapy | **IEC 60601-2-57:2026 ✅**; IEC 62471 ⚠️ | IPL, photobiological | Aesthetic, phototherapy |
| Ultrasound | Acoustic output | IEC 60601-2-37, IEC 62359 ⚠️; FDA ultrasound guidance (2023) ⚠️ | TI, MI, Track 3 | Diagnostic US |
| Nuclear medicine | Gamma cameras, dose calibrators | **IEC 63465:2026 radionuclide calibrators ✅** | SPECT, PET | NM |
| UV devices | UV emission | IEC 62471; 21 CFR 1040.20 (sunlamps) ⚠️ | UV-C, sunlamp | Phototherapy, UV disinfection |

### T-G20. MRI safety ★ (earlier flagged)

Regs: FDA "Testing and Labeling Medical Devices for Safety in the MR Environment" (2023) ⚠️; MDR Annex I §14.2, §23 ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| MR marking/labelling | MR Safe/Conditional | **ASTM F2503-26 ✅** | MR Conditional, MR Safe | Implants, OR equipment |
| Displacement force | Magnetic pull | ASTM F2052 ⚠️ | deflection angle | Implants |
| Torque | Magnetic torque | ASTM F2213 ⚠️ | torque | Implants |
| RF heating | Heating near implants | ASTM F2182 ⚠️ | SAR, ΔT | Implants |
| Image artefact | Distortion | ASTM F2119 ⚠️ | artefact | Implants |
| AIMD in MRI | Active implant testing | ISO/TS 10974 ❓ (ed2) | gradient-induced, RF-induced | Pacemakers, neurostimulators |
| MR equipment safety | Scanner itself | IEC 60601-2-33 ⚠️ | SAR, dB/dt | MR systems |

### T-G21. Environment, batteries & end of life ★ (earlier flagged)

Regs: WEEE 2012/19/EU ⚠️; Battery Reg (EU) 2023/1542 (phased duties; removability Art 11 from Feb 2027, with medical-device exceptions ❓); PPWR 2025/40 ❓; India E-Waste (Management) Rules 2022, Battery Waste Management Rules 2022 ⚠️; US DOT 49 CFR 173.185 ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| WEEE / take-back | Collection and recycling | WEEE; EN 50419 symbol ⚠️ | crossed-out bin | Electrical |
| Battery safety | Cell safety | IEC 62133-2:2017 ⚠️; IEC 60086-4 ⚠️; **ISO 7176-31:2023 ✅** | thermal runaway, Li-ion | Battery devices |
| Battery transport | Shipping lithium | UN 38.3, IATA DGR ⚠️ | UN38.3 | Battery devices |
| Battery Regulation duties | Labelling, removability, due diligence | 2023/1542 ⚠️ | battery passport, CE battery | Battery devices EU |
| Eco-design | Life-cycle design | IEC 60601-1-9 ⚠️ | LCA | Active |
| Sharps/biohazard disposal | Safe disposal | ISO 23907-1 sharps containers ⚠️ | sharps container | Needles |

### T-G22. Nanomaterials ★ (FDA: Nanotechnology)

Regs: MDR Rule 19, Annex I §10.6 ⚠️; EC nanomaterial definition Recommendation 2022/C 229/01 ⚠️; FDA nanotech guidance (2014) ⚠️.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Nano definition & classification | Is it nano, and which class | ISO/TS 80004 series ⚠️ | 1–100 nm, Rule 19 | Coated/nano devices |
| Nano bio-evaluation | Biological testing of nano-objects | ISO/TR 10993-22:2017 ⚠️ | nano release, exposure | Nano devices |
| Nano characterisation | Measurement methods | **ISO 21362:2026 ✅** | particle size, DLS, FFF | Nano devices |

### T-G23. Additive manufacturing / 3D printing & custom-made ★

Regs: FDA "Technical Considerations for AM Medical Devices" (2017) ⚠️; MDR Art 52(8), Annex XIII; MDCG 2021-3 (custom-made) ⚠️; India: no specific rule found ❓ gap.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| AM terminology/process | Process categories | ISO/ASTM 52900, 52920, 52904 ⚠️ | L-PBF, EBM | AM implants |
| AM material specs | Powders/alloys | ASTM F3001, F2924, F3184 ⚠️ | Ti-6Al-4V ELI, powder reuse | AM implants |
| Post-processing & cleaning | Removing powder | ASTM F3335? ❓ | residual powder | AM |
| Patient-specific / PoC printing | Hospital printing | FDA PoC discussion paper ⚠️; MDCG 2021-3 ⚠️ | patient-matched, custom-made | Guides, implants |
| Lattice/porous structures | Porous design testing | ASTM F2450, ISO 13314 ⚠️ | porosity, lattice | Ortho |

### T-G24. Mechanical, implant & performance testing (FDA: Orthopedic, Cardiovascular, Neurology)

Regs: MDR Annex I §14; Rule 8 implants; FDA device-specific guidances.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Non-active implants general | General implant rules | **ISO 14630:2024 ✅** | implant | All implants |
| Active implants | AIMD safety | ISO 14708-1…-7 ⚠️ | AIMD, pacemaker, cochlear | AIMD |
| Hip / knee | Joint replacements | **ISO 21535:2024, ISO 21536:2024 ✅**; ISO 7206 series (**7206-12:2025 ✅**); ISO 14242/14243 wear ⚠️ | fatigue, wear | Joints |
| Spine | Spinal implants | ASTM F1717, F2077 ⚠️ | static/dynamic | Spine |
| Trauma / bone screws | Plates, screws | ASTM F543, F382 ⚠️ | pull-out | Trauma |
| Cardiovascular | Valves, stents | **ISO 5840-1/-2/-3 + AMD1:2025 ✅**; ISO 25539 ⚠️; **ASTM F2942-25 ✅** | durability, radial force | CV |
| Neuro implants | Shunts, stimulators | **ISO 7197:2024 ✅**; ISO 14708-3 ⚠️ | shunt | Neuro |
| Dental implants | Fatigue | ISO 14801 ⚠️ | dental implant | Dental |
| Breast implants | Shell, gel | ISO 14607 ⚠️ | rupture, gel bleed | Plastic surgery |
| Wear/tribology | Wear simulators | **ISO 18192-3:2025 ✅** | wear debris | Joints/spine |
| Cleanliness / particulates ★ | Residues and particles on devices | ISO 19227:2018 ⚠️; ASTM F2459 ⚠️; USP <788> ⚠️; **ISO 18562-2:2024 ✅** | particulate, residue | Implants, infusion, airways |

### T-G25. Metrology / measuring function ★

Regs: MDR Annex I §15 (measuring function), Class Im ⚠️; India Legal Metrology Act 2009 (applies to some instruments, e.g., clinical thermometers ❓).

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Measuring accuracy | Stated accuracy and units | MDR §15 ⚠️ | accuracy, SI units | Class Im |
| BP measurement | Clinical validation | ISO 81060-2:2018, IEC 80601-2-30 ⚠️ | BP validation | BP monitors |
| Thermometers | Accuracy | ISO 80601-2-56 ⚠️ | clinical thermometer | Thermometers |
| Pulse oximetry | SpO₂ accuracy across skin tones | ISO 80601-2-61 ⚠️; FDA 2025 draft pulse-ox guidance ❓ | SpO₂, ARMS, skin pigmentation | Oximeters |
| Metrological traceability (IVD) | Traceability of calibrators | ISO 17511:2020 ⚠️ | calibrator, reference material | IVD |
| Calibration labs | Test/calibration competence | ISO/IEC 17025 ⚠️ | accredited lab | All test labs |

### T-G26. IVD-specific technical (FDA: IVD)

Regs: IVDR 2017/746; CS (EU) 2022/1107 class D ⚠️; 21 CFR 809, 862–866; CLIA ⚠️; India MDR 2017 IVD classes (A–D).

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Analytical performance | Precision, linearity, LoD | CLSI EP05, EP06, EP07, EP17, EP09, EP12, EP25, EP28 ⚠️ | LoD, LoQ, precision, interference | All IVD |
| Clinical performance studies | IVD clinical studies | ISO 20916:2019 ⚠️ | performance study | IVD |
| IVD labelling | IVD IFU content | ISO 18113-1…-5 ⚠️ | IFU, reagent label | IVD |
| Glucose monitoring | BGM accuracy | ISO 15197:2013 ⚠️; FDA BGM guidance ⚠️ | ±15 %, consensus error grid | BGMs |
| Stability | Reagent stability | EN ISO 23640 ⚠️ | shelf life | IVD |
| Pre-examination processes | Sample handling | ISO 20166, 20184, 20186 series ⚠️ | FFPE, blood DNA | Molecular IVD |
| Molecular methods | NAAT/qPCR | ISO 17822, ISO 20395 ⚠️ | qPCR, NAAT | Molecular |
| AST | Antimicrobial susceptibility | ISO 20776 series ⚠️ | MIC | Microbiology |
| Lab QMS context | Medical labs | ISO 15189:2022 ⚠️ | in-house IVD, Art 5(5) | Labs/health institutions |
| Companion diagnostics | Linked to a drug | IVDR Art 48(3) ⚠️ | CDx | CDx |
| IVD instruments safety/EMC | Lab equipment | IEC 61010-2-101, IEC 61326-2-6 ⚠️ | analyser | IVD instruments |

### T-G27. Labelling, symbols, UDI & IFU ★

Regs: 21 CFR 801, 830; MDR Art 27, Annex I Ch III; eIFU Reg (EU) 2021/2226 (amended 2025 ❓); India MDR Rule 44 & UDI requirement ❓.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Information supplied | Label/IFU content | **ISO 20417 2nd ed. 2026-03 ✅** | IFU, label | All |
| Symbols | Graphic symbols | ISO 15223-1:2021 ⚠️; IEC 60878 ⚠️ | symbol glossary | All |
| UDI | Device identification | GS1/HIBCC/ICCBBA ⚠️ | UDI-DI, GUDID, EUDAMED | All |
| eIFU | Electronic instructions | Reg 2021/2226 ⚠️ | eIFU | Professional devices |
| Alarm/display language | Translations | MDR Art 10(11) ⚠️ | translation | All |

### T-G28. Connectors & misconnections ★

Regs: FDA small-bore connector guidance ⚠️; MDR harmonised list.

| Sub-topic | Meaning | Key standards | Keywords | Applies to |
|---|---|---|---|---|
| Small-bore connector general | Non-interconnectable design | **ISO 80369-1:2025 / EN 2026 ✅** | misconnection | All small-bore |
| Respiratory | Breathing system connectors | **ISO 80369-2:2024 ✅** | – | Anaesthesia |
| Enteral (ENFit) | Feeding connectors | ISO 80369-3 ⚠️ | ENFit | Feeding |
| Limb cuff | NIBP cuffs | ISO 80369-5 ⚠️ | – | BP cuffs |
| Neuraxial (NRFit) | Spinal/epidural | ISO 80369-6 ⚠️ | NRFit | Anaesthesia |
| IV luer | Intravascular | ISO 80369-7 ⚠️ | luer lock | IV |
| Cones & sockets / gas | Anaesthetic cones, pipelines | ISO 5356, ISO 7396, ISO 10524 ⚠️ | NIST, pin-index | Gas systems |

### T-G29. Product-specific "vertical" standards families ★ (organised by FDA specialty)

| Specialty | Sub-topic (device family) | Key standards | Keywords |
|---|---|---|---|
| Anesthesiology | Ventilators (critical care, home, transport) | ISO 80601-2-12, -2-72, -2-84 ⚠️ | ventilator |
| Anesthesiology | Anaesthesia workstations | ISO 80601-2-13 ⚠️ | anaesthetic |
| Anesthesiology | Oxygen concentrators | ISO 80601-2-69 ⚠️ | O2 concentrator |
| Anesthesiology | Sleep apnoea (CPAP) | ISO 80601-2-70 / -79 / -80 ⚠️ | CPAP |
| Anesthesiology | Suction | **ISO 10079-1 + AMD1:2026 ✅** | suction |
| Anesthesiology | Tracheal tubes, airway | ISO 5361, ISO 5366 ⚠️ | ETT |
| Anesthesiology | Gas monitors / capnography | ISO 80601-2-55 ⚠️ | EtCO₂ |
| Cardiovascular | Defibrillators/AEDs | IEC 60601-2-4 ⚠️ | AED |
| Cardiovascular | ECG / monitors | IEC 60601-2-25/-27, IEC 80601-2-86 ❓ | ECG |
| Cardiovascular | Catheters | ISO 10555 series ⚠️ | intravascular catheter |
| Cardiovascular | Pacemakers/ICDs | ISO 14708-2, -6 ⚠️ | ICD |
| Dental/ENT | Dental materials | ISO 4049, ISO 6872, ISO 22674, **ISO 4823:2025 ✅** | composite, ceramic |
| Dental/ENT | Dental instruments | ISO 13078, 9173, 13397 (new 2026 recognitions) ✅ | forceps, furnace |
| Dental/ENT | Hearing aids / audiometers | IEC 60118 series, IEC 60645 ⚠️ | hearing aid, OTC hearing aid (21 CFR 800.30) |
| General Hospital | Infusion pumps | IEC 60601-2-24 ⚠️; ISO 8536 sets ⚠️ | infusion, free-flow |
| General Hospital | Syringes/needles | ISO 7886-1…-4, ISO 7864, ISO 9626, ISO 23908 (sharps protection) ⚠️ | syringe, needle |
| General Hospital | Gloves | ISO 11193, ISO 10282, EN 455 series, ASTM D3578/D6319 ⚠️ | AQL, pinholes |
| General Hospital | Masks / gowns / drapes | EN 14683, ASTM F2100, EN 13795, AAMI PB70 ⚠️ | BFE, barrier level (often dual with PPE Reg 2016/425) |
| General Hospital | HF surgery | **IEC 60601-2-2 ed 6.1 ✅** | electrosurgery |
| General Hospital | Beds | IEC 60601-2-52 ⚠️ | entrapment |
| General Hospital | Infant incubators/warmers/phototherapy (paediatric) | IEC 60601-2-19, -2-20, -2-21, -2-50 ⚠️ | neonatal |
| General Hospital | Wound dressings | EN 13726 ⚠️ | absorbency, MVTR |
| General Hospital | Sutures | USP/Ph. Eur. monographs ⚠️ | tensile |
| General Hospital | Blood bags | ISO 3826 ⚠️ | blood bag |
| Neurology | EEG | **IEC 80601-2-26 ✅** | EEG |
| Neurology | Nerve/muscle stimulators | IEC 60601-2-10 ⚠️ | TENS |
| OB-Gyn/G/Urology | Condoms | **ISO 4074:2026 ✅**; ISO 23409 ⚠️ | burst, latex |
| OB-Gyn/G/Urology | Dialysis | **ISO 23500-1…-5:2024 ✅**; IEC 60601-2-16 ⚠️ | dialysate |
| OB-Gyn/G/Urology | Endoscopes | IEC 60601-2-18, ISO 8600 ⚠️ | endoscope |
| OB-Gyn/G/Urology | Urinary catheters | ISO 20696 ⚠️ | Foley |
| Ophthalmic | Contact lenses | ISO 18369-1…-4 ⚠️; ISO 14729 care products ⚠️ | Dk, oxygen permeability |
| Ophthalmic | Intraocular lenses | ISO 11979 series ⚠️ | IOL |
| Physical Medicine | Wheelchairs | ISO 7176 series (**-21:2025, -31:2023 ✅**) ⚠️ | wheelchair |
| Physical Medicine | Prostheses/orthoses | ISO 10328, ISO 22523 ⚠️ | prosthetic |
| Radiology | (see G19) | – | – |

### T-G30. Special populations & special use contexts ★

| Sub-topic | Meaning | Key refs | Keywords | Applies to |
|---|---|---|---|---|
| Paediatric | Design/evidence for children | FDA paediatric device guidance (2014) ⚠️; MDR §10.4.2 justification for CMR/ED in children ⚠️ | paediatric, neonate | Paediatric devices |
| Pregnant/breast-feeding | Phthalate justification | MDR §10.4.2 ⚠️ | – | Invasive |
| Lay users / OTC | Non-professional use | IEC 60601-1-11; IVDR self-test ⚠️ | OTC, self-test | Home |
| Diverse populations | Skin tone, sex, age performance | FDA pulse-ox draft ❓ | demographic performance | Optical sensors, AI |
| Annex XVI non-medical products | Aesthetic devices with no medical purpose | CS (EU) 2022/2346 ⚠️ | Annex XVI, aesthetic | Fillers, IPL, lenses |
| Machinery / PPE crossovers | Devices also under other laws | Machinery Reg 2023/1230; PPE Reg 2016/425 ⚠️ | dual regulation | Lifts, gloves, masks |
| Clinical evaluation / investigation (boundary) | Clinical evidence standards | **ISO 14155:2026 ✅**; **ISO 18969 clinical evaluation (new, in development) ✅ (PMDA)** | GCP, CER | All |
| Product liability (software) | Liability for software defects | EU PLD 2024/2853 ⚠️ | defect, software as product | All, esp. software |

## Appendix B. Full legal, process and lifecycle taxonomy (16 groups, 219 rows + 4 market rows)

Primary texts: [MDR 2017/745](https://eur-lex.europa.eu/eli/reg/2017/745/oj), [IVDR 2017/746](https://eur-lex.europa.eu/eli/reg/2017/746/oj), [Reg 2023/607](https://eur-lex.europa.eu/eli/reg/2023/607/oj), [Reg 2024/1860](https://eur-lex.europa.eu/eli/reg/2024/1860/oj), [eIFU Reg 2025/1234](https://eur-lex.europa.eu/eli/reg_impl/2025/1234/oj/eng), [MDCG list](https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en), [eCFR Title 21](https://www.ecfr.gov/current/title-21), [CDSCO devices](https://cdsco.gov.in/opencms/opencms/en/Medical-Device-Diagnostics/Medical-Device-Diagnostics/). Row IDs below take the prefix "L-" in the database (e.g. 1A.3 → L-1A.3). 📖 = article/part/rule number from the primary text, not re-fetched.

### L-1A. US FDA premarket pathways

| ID | Sub-topic | Meaning (one line) | Governing rule | Key documents/records | Keywords | Deadlines / periodicity |
|---|---|---|---|---|---|---|
| 1A.1 | Device classification (Class I/II/III) | Risk class sets the pathway and controls | 21 CFR 860; product codes in parts 862–892 📖 ([eCFR 860](https://www.ecfr.gov/current/title-21/part-860)) | Classification regulation, product code | "classification regulation", "product code", "general controls", "special controls" | — |
| 1A.2 | 513(g) request for information | Ask FDA how a product is classified and regulated | FD&C Act §513(g) 📖 | 513(g) request letter | "513(g)", "request for information" | FDA goal 60 days ❓ |
| 1A.3 | Traditional 510(k) | Show substantial equivalence (SE) to a predicate | 21 CFR 807 Subpart E (807.81–807.100) 📖 ([eCFR 807](https://www.ecfr.gov/current/title-21/part-807)) | 510(k) submission, 510(k) Summary/Statement (807.92/807.93), Truthful & Accurate statement, Indications for Use form (FDA 3881) | "substantial equivalence", "predicate device", "SE letter", "NSE", "K number" | Submit ≥90 days before marketing. MDUFA goal 90 FDA days |
| 1A.4 | Special 510(k) | Changes to your own cleared device, checked with design controls | FDA guidance (Special 510(k) Program, 2019) 📖 | Design-control/risk summary | "Special 510(k)" | 30-day review goal |
| 1A.5 | Abbreviated 510(k) | 510(k) that relies on guidance, special controls or consensus standards | FDA guidance; consensus standards recognition 📖 | Declaration of conformity to recognised standards (FDA 3654) | "Abbreviated 510(k)", "recognized consensus standard", "ASCA" | — |
| 1A.6 | Safety & Performance Based Pathway | 510(k) option using FDA-named performance criteria | FDA guidance 2019+ 📖 | Performance criteria data | "safety and performance based pathway" | — |
| 1A.7 | eSTAR electronic submission | Required electronic template for submissions | FD&C §745A(b); 510(k) eSTAR mandatory since 1 Oct 2023; De Novo eSTAR mandatory from 1 Oct 2025 ❓ (De Novo date per FDA guidance; verify) | eSTAR PDF, CDRH Portal | "eSTAR", "eCopy", "CDRH Portal" | Technical screening (RTA replacement) within 15 days ❓ |
| 1A.8 | Refuse-to-Accept / acceptance review | Admin check before substantive review | RTA policy guidance 📖 | RTA checklist | "refuse to accept", "technical screening" | 15 days |
| 1A.9 | Additional Information (AI) requests / holds | FDA deficiency letter; clock stops | MDUFA performance goals 📖 | AI response | "additional information request", "hold" | 180 days to respond for 510(k), else withdrawn |
| 1A.10 | When to file a new 510(k) for changes | Decide whether a change to a cleared device needs a new 510(k) | 21 CFR 807.81(a)(3); FDA guidance "Deciding When to Submit a 510(k) for a Change" (2017) 📖 | Letter-to-file / change assessment memo | "letter to file", "significant change", "could significantly affect safety or effectiveness" | Before marketing the change |
| 1A.11 | De Novo classification | Pathway for novel low/moderate-risk devices with no predicate | FD&C §513(f)(2); 21 CFR 860 Subpart D 📖 | De Novo request, proposed special controls | "De Novo", "DEN number", "special controls" | MDUFA goal 150 days |
| 1A.12 | PMA (original) | Approval for Class III using valid scientific evidence | 21 CFR 814 📖 ([eCFR 814](https://www.ecfr.gov/current/title-21/part-814)) | PMA application, SSED, manufacturing info, labelling, PMA approval order | "premarket approval", "P number", "SSED", "approvable letter", "advisory panel" | 180-day statutory review. Advisory panel may apply |
| 1A.13 | Modular PMA / Product Development Protocol | PMA submitted in modules, or a PDP agreement | 21 CFR 814; FD&C §515(f) 📖 | Module shells | "modular PMA", "PDP" | — |
| 1A.14 | PMA supplements | Changes after approval | 21 CFR 814.39 📖 | Panel-track (180), 180-day, real-time, special "changes being effected" (CBE), 30-day notice, 135-day supplement, manufacturing site change | "panel-track supplement", "180-day supplement", "real-time supplement", "30-day notice", "CBE" | Varies: 30 / 135 / 180 days |
| 1A.15 | PMA annual (periodic) report | Yearly report on an approved PMA device | 21 CFR 814.84 📖 | Annual report | "PMA annual report", "periodic report" | Annually, on the approval anniversary |
| 1A.16 | HUD designation + HDE | Humanitarian pathway for rare-disease devices | 21 CFR 814 Subpart H; HUD = ≤8,000 patients/yr in US 📖 | HUD designation request (OOPD), HDE application, IRB approval for use | "humanitarian use device", "HDE", "probable benefit", "OOPD" | HDE review 75 days 📖. Annual distribution number (ADN) for profit |
| 1A.17 | Pre-Submission (Q-Sub) program | Formal pre-submission feedback meetings | FDA Q-Sub guidance 📖 | Pre-Sub package, meeting minutes | "Q-Submission", "Pre-Sub", "submission issue request", "informational meeting" | Feedback ~70 days / ≥5 days before meeting |
| 1A.18 | Breakthrough Devices Program | Priority interaction for devices treating life-threatening or irreversibly debilitating conditions | FD&C §515B 📖 | Breakthrough designation request | "breakthrough device designation" | Decision within 60 days |
| 1A.19 | STeP (Safer Technologies Program) | Expedited program for safer versions of devices for less serious conditions | FDA STeP guidance (2021) 📖 | STeP entry request | "STeP", "Safer Technologies Program" | — |
| 1A.20 | TAP (Total Product Life Cycle Advisory Program) | Early, frequent FDA engagement pilot for breakthrough devices | FDA TAP pilot (MDUFA V commitment) 📖 | TAP enrolment | "TAP pilot" | Pilot. Expansion per MDUFA V ❓ |
| 1A.21 | Predetermined Change Control Plan (PCCP) | Pre-authorised future device changes (incl. AI-enabled software) | FD&C §515C (FDORA 2022); final AI-DSF PCCP guidance Dec 2024 📖 | PCCP: description of modifications, modification protocol, impact assessment | "predetermined change control plan", "PCCP", "AI-enabled device software function" | Part of the marketing submission |
| 1A.22 | Exemptions (510(k)-exempt; GMP-exempt) | Some Class I/II devices need no 510(k) | 21 CFR 860 + each classification reg "exempt" note; §510(l)/(m) 📖 | Exemption rationale | "exempt from premarket notification", "limitations of exemption" (e.g. 862.9) | — |
| 1A.23 | Accreditation Scheme for Conformity Assessment (ASCA) / Third-party review (3P510k) | Accredited labs test to standards; accredited third parties review 510(k)s | FD&C §514(d), §523 📖 | ASCA summary test report | "ASCA", "third party review", "3P510k" | — |
| 1A.24 | Emergency Use Authorization (EUA) | Temporary authorisation in a declared emergency | FD&C §564 📖 | EUA request, Letter of Authorization, Fact sheets | "emergency use authorization", "EUA", "transition to normal operations" | Ends when the declaration is terminated (transition plans) |
| 1A.25 | Combination product jurisdiction (RFD) | Decide lead centre (CDRH/CDER/CBER) and primary mode of action | 21 CFR 3 (RFD 3.7), 21 CFR 4 (cGMP/PMSR) 📖 | Request for Designation, Pre-RFD | "primary mode of action", "RFD", "Office of Combination Products" | FDA answer on RFD within 60 days |

Note: the MDUFA V user-fee programme covers FY2023–FY2027. MDUFA VI reauthorisation is due by Sept 2027 and negotiations ran through 2026 ❓ (status not verified this session).

### L-1B. EU MDR/IVDR conformity assessment

| ID | Sub-topic | Meaning | Governing articles | Documents | Keywords | Deadlines |
|---|---|---|---|---|---|---|
| 1B.1 | Qualification as a medical device / IVD | Is the product a device? (intended purpose, mode of action) | MDR Art 2(1), Art 4; IVDR Art 2(2); MDCG 2019-11 (software), MDCG 2022-5 (borderline drug/device) 📖 | Qualification rationale | "intended purpose", "principal intended action", "qualification" | — |
| 1B.2 | Risk classification | Class I/IIa/IIb/III (MDR) or A/B/C/D (IVDR) | MDR Art 51 + Annex VIII (22 rules); IVDR Art 47 + Annex VIII (7 rules); MDCG 2021-24, MDCG 2020-16 📖 | Classification rationale in TD | "Rule 11", "Annex VIII", "class III", "class D" | — |
| 1B.3 | Conformity assessment routes | Procedure set by class | MDR Art 52; IVDR Art 48 📖 | Route choice in TD | "conformity assessment procedure" | — |
| 1B.4 | Annex IX — QMS + technical documentation assessment | Full QA route with NB QMS audit and TD review | MDR/IVDR Annex IX 📖 | QMS certificate, EU TD assessment certificate | "Annex IX", "Chapter I", "Chapter II" | Surveillance audit at least every 12 months 📖 |
| 1B.5 | Annex X — EU type-examination | NB examines a representative sample | MDR/IVDR Annex X 📖 | EU type-examination certificate | "type-examination" | — |
| 1B.6 | Annex XI — Production quality assurance (Part A) / product verification (Part B) | Production-side conformity after type-exam | MDR Annex XI; IVDR Annex XI 📖 | EU QA certificate / EU product verification certificate | "production quality assurance", "product verification" | — |
| 1B.7 | Class I self-declaration + Is/Im/Ir | Class I self-certify. Sterile, measuring and reusable-surgical Class I need limited NB involvement | MDR Art 52(7) 📖 | DoC, TD | "class Is", "class Im", "class Ir" | — |
| 1B.8 | Notified body designation & scope | Choosing/contracting a NB with the right codes | MDR Art 35–50, Annex VII; NANDO database; Implementing Reg 2017/2185 (codes) 📖 | NB application, contract | "notified body", "NANDO", "MDA/MDN codes", "designation scope" | — |
| 1B.9 | NB application, refusals & withdrawal transparency | Manufacturer must disclose prior refused/withdrawn applications | MDR Art 53(1); Annex VII 4.3 📖 | Application form | "lodging an application", "withdrawn application" | — |
| 1B.10 | Certificates (issuance, validity, suspension, restriction) | NB certificates and their life cycle | MDR Art 56 + Annex XII; max validity 5 years 📖. Revision may allow longer validity ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | EU certificate, supplements, re-certification | "certificate validity", "suspended", "withdrawn", "restricted" | ≤5 years. Renewal application before expiry |
| 1B.11 | Changes notification to NB | Substantial changes need NB approval before rollout | Annex IX 2.4 / 4.10; MDCG 2020-3 (significant changes) 📖 | Change notification | "substantial change", "significant change", "prior approval" | Before implementation |
| 1B.12 | Clinical Evaluation Consultation Procedure (CECP) | Expert panel scrutiny of the NB's CEAR | MDR Art 54–55, Annex IX 5.1 (class III implantables; class IIb active devices that administer/remove medicinal products) 📖 | CEAR, expert panel opinion | "clinical evaluation consultation procedure", "scrutiny", "expert panel opinion" | Panel opinion within 60 days 📖 |
| 1B.13 | IVDR performance evaluation consultation (class D) | Expert panel + EU reference lab (EURL) checks | IVDR Art 48(6), Art 50, Art 100 📖 | PER, EURL verification | "EU reference laboratory", "batch verification", "common specifications" | EURL opinion 60 days 📖 |
| 1B.14 | Expert panels | Commission panels that give opinions and advise | MDR Art 106; Implementing Decision 2019/1396 📖 | Panel opinions (published) | "expert panels", "EMA secretariat" | — |
| 1B.15 | Medicinal-substance / animal-tissue / human-tissue consultation | NB consults EMA/national authority or competent authority | MDR Annex IX 5.2–5.4; Reg 722/2012 (animal tissue) 📖 | Scientific opinion | "ancillary medicinal substance", "TSE", "Reg 722/2012" | 150/210 days 📖 |
| 1B.16 | Common specifications (CS) | Binding technical/clinical specifications where standards are missing | MDR Art 9; IVDR Art 9; e.g. Implementing Reg 2022/2346 (Annex XVI CS), 2022/1107 (class D IVD CS) 📖 | CS compliance evidence | "common specifications" | — |
| 1B.17 | Harmonised standards & presumption of conformity | Standards cited in the OJ give presumption of conformity | MDR Art 8; Implementing Decisions on harmonised standards 📖 | Standards list in TD | "harmonised standard", "presumption of conformity" | — |
| 1B.18 | EU Declaration of Conformity (DoC) | Manufacturer's legal statement of compliance | MDR Art 19 + Annex IV; IVDR Art 17 + Annex IV 📖. Revision would allow digital DoC ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | EU DoC | "declaration of conformity", "Annex IV" | Kept updated. Translated as Member States require |
| 1B.19 | CE marking | Affixing CE (+ NB number) | MDR Art 20 + Annex V; IVDR Art 18 📖 | — | "CE marking", "identification number of the notified body" | — |
| 1B.20 | Free sale / export certificates | Certificates for export markets | MDR Art 60 📖 | Certificate of Free Sale | "certificate of free sale" | — |
| 1B.21 | Derogation from conformity assessment (national/humanitarian) | Member State lets non-CE devices on the market in the public-health interest | MDR Art 59; IVDR Art 54 📖 | Derogation decision | "derogation", "Article 59" | Time-limited |
| 1B.22 | Breakthrough / orphan device pathway (proposed) | New accelerated categories with possible conditional certification | COM(2025)1023 proposal ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | — | "breakthrough device", "orphan device", "conditional certificate" | Not yet law (see Q9) |
| 1B.23 | NB structured dialogue / pre-application | Early advice from the NB on regulatory strategy | MDCG 2022-14 position; revision formalises structured dialogue ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | Dialogue records | "structured dialogue" | — |

### L-1C. India CDSCO licensing (MDR 2017 under the Drugs & Cosmetics Act 1940)

| ID | Sub-topic | Meaning | Rules / forms | Documents | Keywords | Deadlines |
|---|---|---|---|---|---|---|
| 1C.1 | Classification (A/B/C/D) | Risk class per First Schedule; CDSCO classification lists | MDR 2017 Rule 4, First Schedule 📖. Online Risk Classification Module (live 27 Nov 2025) for unlisted non-IVD devices ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | Classification justification | "risk classification", "Class A", "notified list" | — |
| 1C.2 | Manufacture licence Class A/B (State LA) | Licence from the State Licensing Authority after NB audit | Application **MD-3** → licence **MD-5**; Loan licence MD-4 → MD-6 📖 | Device Master File (DMF), Plant Master File (PMF) per Fourth Schedule; NB audit report | "MD-3", "MD-5", "State Licensing Authority" | Perpetual, subject to retention fee every 5 years 📖 |
| 1C.3 | Manufacture licence Class C/D (CLA) | Central Licensing Authority licence after CDSCO inspection | Application **MD-7** → licence **MD-9**; loan licence MD-8 → MD-10 📖 | DMF, PMF, QMS (Fifth Schedule) | "MD-7", "MD-9", "Central Licensing Authority" | Same as above |
| 1C.4 | Import licence | Licence to import devices (all classes, as they are notified) | Application **MD-14** → licence **MD-15** 📖 | Free sale certificate from reference country, ISO 13485, DMF/PMF, Power of Attorney to authorised agent | "MD-14", "MD-15", "free sale certificate" | Perpetual with retention fee 📖 |
| 1C.5 | Subsequent importer pathway | Faster route for a second importer of an already-approved device | CDSCO circular 15 Sep 2025 (effective 11 Sep 2025) ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | Subsequent-importer checklist | "subsequent importer" | — |
| 1C.6 | Test licence (manufacture) | Make small quantities for testing, evaluation or clinical investigation | **MD-12** → **MD-13** 📖 | Protocol, quantities | "test licence", "MD-13" | Valid 3 years 📖❓ |
| 1C.7 | Test licence (import) | Import for test/evaluation/clinical investigation/training | **MD-16** → **MD-17** 📖 | — | "MD-17" | Valid 3 years 📖❓ |
| 1C.8 | Personal-use import | Import for personal use | **MD-20** → **MD-21** 📖❓ | Prescription | "personal use" | — |
| 1C.9 | Clinical investigation permission | Permission for pivotal/exploratory CI | **MD-22** → **MD-23**; Seventh Schedule 📖 | CIP, investigator brochure, EC approval, CTRI registration | "clinical investigation", "MD-22", "CTRI" | CLA decision within 90 days 📖❓ |
| 1C.10 | Clinical performance evaluation (IVD) | Permission for IVD performance evaluation | **MD-24** → **MD-25** 📖❓ | Performance evaluation protocol | "clinical performance evaluation" | — |
| 1C.11 | New device without predicate (import/manufacture) | Permission for an "investigational/new" device with no predicate | **MD-26** → **MD-27** (import); **MD-28** → **MD-29** (manufacture) 📖❓ (form numbering to verify) | CI data or waiver | "predicate device", "new in vitro diagnostic" | — |
| 1C.12 | Registration certificates (non-notified devices; testing labs; sale) | Registration-based regimes defined via MD-2, MD-40, MD-42 | "Certificate of Registration" definition added by the Medical Devices (Second Amendment) Rules 2026, G.S.R. 743(E), 14 Aug 2026 ✅ ([TeamLease RegTech](https://teamleaseregtech.com/updates/article/58917/medical-devices-second-amendment-rules-2026/)). MD-2 = NB registration; MD-40 = medical device testing lab registration; MD-42 = registration for sale/distribution ❓ (mapping from knowledge) | Registration certificate | "Certificate of Registration", "MD-40", "MD-42", "registration number" | — |
| 1C.13 | Notified bodies (India) | Third-party auditors for Class A/B | Rule 13; registration **MD-1** → **MD-2** 📖 | NB audit report | "notified body", "MD-2" | — |
| 1C.14 | Medical device testing laboratories | Registered labs for testing/evaluation; Central Medical Device Testing Labs | Rules 19, 69 (test fees now in a new **Ninth Schedule**) ✅ ([TeamLease RegTech](https://teamleaseregtech.com/updates/article/58917/medical-devices-second-amendment-rules-2026/)) | Test reports | "testing laboratory", "Ninth Schedule" | Fees +5%/yr per draft ✅ ([CliniExperts](https://cliniexperts.com/regulatory-update/2026-04-10-g-s-r-270e-draft-notification-to-amend-certain-provisions-under-medical-devices-rules-2017-eu/)) |
| 1C.15 | Licence retention fee & perpetual validity | Licences stay valid if retention fee is paid | MDR 2017 (retention every 5 years) 📖. Dec 2025 draft proposes perpetual licences/registrations with retention fees and a Class A registration pathway ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | Fee challan | "retention fee" | Every 5 years 📖 |
| 1C.16 | Export (NOC, neutral code, free sale) | Permissions/certificates for exporting devices | System-generated "Neutral Code" for exports since 9 Apr 2025 ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | Export NOC, Free Sale Certificate, COPP-like certs | "export NOC", "neutral code", "free sale certificate" | — |
| 1C.17 | Online portals (SUGAM / National Single Window) | Electronic filing of all applications | CDSCO online system 📖 | Online application | "SUGAM", "online portal" | — |
| 1C.18 | Medical device software (SaMD/SiMD) | Classification & licensing for software | Draft guidance 21 Oct 2025 ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | — | "software as a medical device" | Draft |
| 1C.19 | Reliance on foreign approvals / CI waivers | Waiving local clinical investigation for devices approved in reference countries | Rule 63 amended to include EU countries ✅ (headline only) ([CliniExperts](https://cliniexperts.com/regulatory-update/medical-devices-rules-amended-to-include-european-union-countries-in-rule-63/)) | Approval evidence from US/UK/Japan/Australia/Canada/EU | "Rule 63", "waiver of clinical investigation" | — ❓ (exact wording not fetched) |

### L-2A. Technical documentation & design file

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Timing |
|---|---|---|---|---|---|---|---|---|
| 2A.1 | Technical documentation (TD) | Full file proving conformity | Design & development records under QMSR (ISO 13485 cl. 7.3 via 21 CFR 820). "DHF/DMR/DHR" terms were dropped from the regs ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)) | MDR/IVDR Annex II 📖 | Device Master File (Fourth Schedule) 📖 | TD, DMF, Medical Device File (ISO 13485 4.2.3) | "technical documentation", "Annex II", "device master file", "medical device file" | Kept ≥10 yrs (EU; 15 for implantables) after last device placed 📖 |
| 2A.2 | PMS technical documentation | Post-market part of the TD | — | MDR Annex III 📖 | — | PMS plan, PMS report/PSUR | "Annex III" | — |
| 2A.3 | GSPR checklist | Proof against each General Safety & Performance Requirement | (Essential principles are not a US concept) | MDR/IVDR Annex I 📖 | Essential Principles (Rule 7/Fourth Schedule) 📖❓ | GSPR checklist, standards list | "general safety and performance requirements", "GSPR", "essential principles" | — |
| 2A.4 | Risk management | Risk analysis, control and benefit-risk across the life cycle | QMSR via ISO 13485 7.1 + ISO 14971 expectation; risk is stressed in CP 7382.850 ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)) | Annex I Ch. I §3 📖 | Fifth Schedule 📖 | Risk management file/plan/report | "ISO 14971", "benefit-risk", "residual risk" | Continuous |
| 2A.5 | Software life cycle & cybersecurity documentation | Software documentation, SBOM, cyber controls | FD&C §524B "cyber devices" (FDORA 2022): SBOM, patch plan 📖; FDA premarket cybersecurity guidance 📖 | Annex I 17.2/17.4; MDCG 2019-16 📖 | Draft SaMD guidance ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | SBOM, threat model, IEC 62304, IEC 81001-5-1 | "cyber device", "SBOM", "524B", "IEC 62304" | — |
| 2A.6 | Biocompatibility, sterilisation, shelf-life, usability evidence | Verification evidence families | FDA ISO 10993-1 guidance; recognised standards 📖 | Annex II 6.1 📖 | DMF sections 📖 | Test reports | "ISO 10993", "IEC 62366", "sterility assurance level" | — |
| 2A.7 | Substances: CMR/endocrine disruptors, phthalates | Justify hazardous substances >0.1% w/w | — | MDR Annex I 10.4 📖 | — | Justification, labelling | "CMR", "endocrine-disrupting", "0.1 % w/w" | — |
| 2A.8 | Summary of Safety & Clinical Performance (SSCP) / SSP (IVD) | Public summary for implantables & class III (MDR) and class C/D IVDs | (US SSED for PMA is analogous) | MDR Art 32; IVDR Art 29; MDCG 2019-9 📖 | — | SSCP / SSP, validated by NB, uploaded to EUDAMED | "summary of safety and clinical performance", "SSCP", "SSP" | Updated with the PSUR/PMCF report 📖 |
| 2A.9 | Device Description & intended purpose statement | Formal intended-purpose / indications-for-use statement | Indications for Use (FDA 3881) 📖 | Annex II 1.1 📖 | DMF 📖 | IFU statement | "intended purpose", "indications for use" | — |

### L-2B. Labelling, IFU, eIFU, language, implant card

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Timing |
|---|---|---|---|---|---|---|---|---|
| 2B.1 | Label content | Required label info | 21 CFR 801 (general), 809 (IVD), 801.109 (Rx) 📖 ([eCFR 801](https://www.ecfr.gov/current/title-21/part-801)) | MDR Annex I 23.2; IVDR Annex I 20 📖 | MDR 2017 Rules 44–46 (Chapter VI) 📖. Outsourced sterilisation site licence no. on label (Rule 44(p)), mandatory ~6 months after 14 Aug 2026 ✅ ([TeamLease RegTech](https://teamleaseregtech.com/updates/article/58917/medical-devices-second-amendment-rules-2026/)) | Label artwork | "labelling", "Rule 44", "Ster. Mfg. Lic. No." | India sterilisation label: ~Feb 2027 |
| 2B.2 | India labelling vs Legal Metrology | MDR 2017 overrides LMPC Rules 2011 for device labels | — | — | Legal Metrology (Packaged Commodities) Amendment Rules 2025, 23 Oct 2025 ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | — | "Legal Metrology", "packaged commodities" | — |
| 2B.3 | Instructions for use (IFU) | Instructions supplied with the device | 21 CFR 801.5/801.109 📖 | Annex I 23.4 📖 | Rule 44 📖 | IFU | "instructions for use", "adequate directions for use" | — |
| 2B.4 | Electronic IFU (eIFU) | IFU in electronic form instead of paper | 21 CFR 801.109(c) for Rx devices 📖 | Implementing Reg 2021/2226 as amended by **2025/1234**. Extends eIFU to all devices for professional users. Paper stays required for foreseeable lay use. Risk assessment required. Separate NB eIFU review removed. Historic versions kept; paper on request ✅ ([NSF](https://www.nsf.org/life-science-regulatory-news/eu-expands-application-of-electronic-instructions-for-use-for-medical-devices); [EUR-Lex](https://eur-lex.europa.eu/eli/reg_impl/2025/1234/oj/eng)) | — | eIFU risk assessment, website, label statement | "electronic instructions for use", "eIFU", "2021/2226" | Paper copy on request: within 7 days under 2021/2226 📖❓ |
| 2B.5 | Language requirements | Language of label/IFU/DoC | English (21 CFR 801.15) 📖 | MDR Art 10(11): official EU language(s) set by each Member State 📖 | English (Hindi optional) 📖❓ | Translations | "official Union language", "language requirements" | — |
| 2B.6 | Implant card & patient information | Card and info for implant patients | (Patient labelling guidance) | MDR Art 18 📖 | — | Implant card | "implant card", "Article 18" | Supplied with implant |
| 2B.7 | Symbols | Harmonised symbols on labels | 21 CFR 801.15(c) symbols rule (2016) 📖 | EN ISO 15223-1 📖 | ISO 15223-1 accepted ❓ | Symbol glossary | "ISO 15223-1", "symbols glossary" | — |
| 2B.8 | Digital labelling (proposed) | Digital-only labelling/DoC | — | COM(2025)1023 ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | — | — | "digital labelling" | Pending |

### L-2C. UDI & device databases

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Timing |
|---|---|---|---|---|---|---|---|---|
| 2C.1 | UDI assignment & carrier | Unique device identifier (DI + PI) on label/package | 21 CFR 830 + 801.20 📖 ([eCFR 830](https://www.ecfr.gov/current/title-21/part-830)) | MDR Art 27, Annex VI Part C; IVDR Art 24 📖 | Rule 46 (UDI); implementation deferred 📖❓ | UDI-DI, UDI-PI, AIDC/HRI | "UDI", "UDI-DI", "UDI-PI", "issuing entity", "GS1", "HIBCC", "ICCBBA" | EU carrier phase-in: class III 2021 → IIa/IIb 2023 → class I 2025 📖 |
| 2C.2 | Basic UDI-DI | EU master key for a device model, used in certificates, DoC, TD | — | Annex VI Part C; MDCG 2018-1 📖 | — | Basic UDI-DI | "Basic UDI-DI" | — |
| 2C.3 | Direct marking | UDI on reusable devices | 21 CFR 801.45 📖 | Annex VI Part C 4.10 📖 | — | — | "direct marking" | — |
| 2C.4 | GUDID submission | US UDI database entry | 21 CFR 830 Subpart E 📖 | — | — | GUDID record | "GUDID", "AccessGUDID" | By label date |
| 2C.5 | EUDAMED actor/SRN registration | Register economic operators; get Single Registration Number | — | MDR Art 30–31 📖. Actor module **mandatory from 28 May 2026** (Decision (EU) 2025/2371, OJ 27 Nov 2025) ✅ ([Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026)) | — | SRN | "SRN", "actor registration" | From 28 May 2026 |
| 2C.6 | EUDAMED UDI/device registration | Register devices/Basic UDI-DI | — | MDR Art 29; UDI/Device module mandatory 28 May 2026. Legacy devices still sold after 28 May 2026 to be registered by **28 Nov 2026** ✅ ([Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026)) | — | Device registration | "device registration", "legacy device registration" | 28 Nov 2026 (legacy) |
| 2C.7 | EUDAMED NB/certificates | NBs upload certificates | — | Mandatory 28 May 2026. Older certificates to register by **28 May 2027** ✅ ([Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026)) | — | — | "certificate registration" | 28 May 2027 |
| 2C.8 | EUDAMED vigilance & clinical investigation modules | Electronic vigilance/CI reporting | — | Not yet declared functional. National processes continue until they are ✅ ([Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026)) | — | — | "vigilance module", "CI/PS module" | Future |
| 2C.9 | Gradual EUDAMED roll-out legal basis | Allows module-by-module mandatory use | Reg 2024/1860 amending MDR Art 34 / IVDR Art 113 📖 ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1860/oj)) | — | — | — | "gradual roll-out", "functionality" | — |

### L-3. Economic operators & establishment obligations

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Deadlines |
|---|---|---|---|---|---|---|---|---|
| 3.1 | Manufacturer general obligations | Core duties: QMS, TD, PMS, liability cover | 21 CFR 820, 803, 806, 807 📖 | MDR Art 10 / IVDR Art 10 📖 | Licence holder duties (MDR 2017 Rules 26/27-type conditions) 📖❓ | QMS, TD, PMS | "obligations of manufacturers", "Article 10" | — |
| 3.2 | Liability coverage / financial insurance | Manufacturer must have cover for liability | — | MDR Art 10(16) 📖 | — | Insurance proof | "sufficient financial coverage" | — |
| 3.3 | Authorised representative (EU AR / mandate) | EU-based legal agent for non-EU manufacturers | US Agent (21 CFR 807.40) 📖 | MDR Art 11–12 📖 | Indian Authorised Agent (holds import licence on behalf of foreign maker; Power of Attorney) 📖 | Mandate / PoA | "authorised representative", "mandate", "US agent", "authorized agent" | Change of AR per Art 12 |
| 3.4 | Importer obligations | Verify CE/DoC/UDI/registration, add name on device | Initial importer: 21 CFR 807, 803 (MDR reports) 📖 | MDR Art 13; MDCG 2021-27 📖 | Import licence holder (MD-15) 📖 | Importer records | "importer", "Article 13" | — |
| 3.5 | Distributor obligations | Verify, store, keep traceability, cooperate | — | MDR Art 14 📖 | Registration for sale (MD-42) ❓ | Distribution records | "distributor", "Article 14" | — |
| 3.6 | PRRC (person responsible for regulatory compliance) | Named qualified person for compliance | — | MDR Art 15 / IVDR Art 15; MDCG 2019-7. Micro/small firms may use an external PRRC; the revision would relax "permanently and continuously at disposal" 📖/✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | Competent technical staff (Rule-based) 📖❓ | PRRC appointment, qualifications | "person responsible for regulatory compliance", "PRRC" | — |
| 3.7 | Art 16 relabelling/repackaging/translation | When importers/distributors relabel without becoming manufacturer | — | MDR Art 16(2)-(4): NB certificate for the QMS. Notify manufacturer & CA **28 days** before 📖. The revision would remove the NB-certificate and prior-notice duties ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | Re-labelling needs permission ❓ | NB certificate, sample of relabelled device | "Article 16", "repackaging", "translation" | 28 days prior notice |
| 3.8 | When a distributor/importer becomes manufacturer | Own-brand, change intended purpose, modify | Specification developer / relabeler registration 📖 | MDR Art 16(1) 📖 | — | — | "own name", "private label" | — |
| 3.9 | Systems and procedure packs | Combining CE devices into kits | Convenience kits guidance 📖 | MDR Art 22; statement per Art 22(2), sterilisation via Annex IX/XI 📖 | Kits treated per class ❓ | Art 22 statement | "procedure pack", "Article 22", "convenience kit" | — |
| 3.10 | Parts and components | Replacement parts that change performance = devices | Remanufacturing guidance (May 2024) 📖 | MDR Art 23 📖 | — | — | "parts and components" | — |
| 3.11 | Establishment registration | Annual registration of US establishments | 21 CFR 807 Subpart B; FURLS/DRLM 📖 ([eCFR 807](https://www.ecfr.gov/current/title-21/part-807)) | Actor reg (2C.5) | — | Registration number (FEI) | "establishment registration", "FURLS", "FEI number" | Annually Oct 1 – Dec 31; within 30 days of starting operations 📖 |
| 3.12 | Device listing | List devices made/distributed | 21 CFR 807.20–.28 📖 | Device reg (2C.6) | — | Listing number | "device listing" | Update in June & December 📖 |
| 3.13 | MDUFA user fees | Fees for submissions & annual registration | FD&C §738; MDUFA V (FY2023–27) 📖 | NB fees (contractual); EU fees for expert panels 📖 | CDSCO fees (Second Schedule); test fees in new Ninth Schedule ✅ ([TeamLease RegTech](https://teamleaseregtech.com/updates/article/58917/medical-devices-second-amendment-rules-2026/)) | Fee cover sheet, small-business determination | "user fee", "MDUFA", "small business determination" | US fiscal year (Oct 1). Small business requests each FY |
| 3.14 | Supply interruption/discontinuation notification | Notify ahead of stopping supply of critical devices | (FDA 506J shortages notification for devices during emergencies) 📖 | MDR/IVDR **Art 10a** (added by Reg 2024/1860): notify CA, economic operators and health institutions ≥**6 months** before, where interruption could cause serious harm 📖 ([EUR-Lex 2024/1860](https://eur-lex.europa.eu/eli/reg/2024/1860/oj)) | — | Notification | "interruption or discontinuation of supply", "Article 10a", "506J" | 6 months in advance (EU). Applies from 10 Jan 2025 📖 |
| 3.15 | Registration of devices for sale/stock (India wholesale) | Licensing of sellers/distributors | — | — | Medical device sale registration (MD-41 → MD-42) ❓ | — | "sale", "stock", "exhibit for sale" | — |
| 3.16 | Price control (India) | Pricing limits | — | — | NPPA DPCO 2013: max 10% annual MRP rise; inter-brand MRP gap ≤10% (7 Jul 2025 circular) ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | Price lists (Form V/VI under DPCO) ❓ | "MRP", "NPPA", "DPCO", "trade margin" | 12-month cycle |
| 3.17 | Notification/ex-officio register of a novel device in India | New/unregulated categories brought under licensing by gazette notification | Notification under DCA s.3(b)(iv) 📖 | — | — | Gazette notification | "notified medical devices" | Phase-in dates per notification |

### L-4. Clinical evidence: evaluation, investigations, PMCF, performance evaluation

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Deadlines |
|---|---|---|---|---|---|---|---|---|
| 4.1 | Clinical evaluation | Continuous assessment of clinical data for safety/performance/benefit | Valid scientific evidence (21 CFR 860.7) 📖 | MDR Art 61 + Annex XIV Part A 📖 | Clinical evidence in DMF 📖 | CEP (plan), CER (report), literature search protocol | "clinical evaluation report", "CER", "CEP", "state of the art" | CER update at least annually for high-risk, per PSUR cycle 📖❓ |
| 4.2 | Equivalence | Claiming clinical data from an equivalent device | (SE predicate concept differs) | MDR Annex XIV 3; Art 61(5) contract for class III/implantables; MDCG 2020-5 📖 | Predicate device concept 📖 | Equivalence table, data-access contract | "equivalence", "technical, biological and clinical characteristics" | — |
| 4.3 | Art 61(10) — no clinical data | Justify conformity by non-clinical data only | — | MDR Art 61(10) 📖 | — | Justification | "Article 61(10)" | — |
| 4.4 | Well-established technologies (WET) & legacy evidence | Reduced clinical-data expectations for WET and legacy devices | — | MDR Art 61(6)(b), Art 52(4)/(5); MDCG 2020-6 📖 | — | — | "well-established technologies", "WET", "legacy device", "sufficient clinical evidence" | — |
| 4.5 | Orphan & paediatric devices | Clinical evaluation flexibilities for orphan devices | HDE (1A.16); paediatric 515A 📖 | MDCG 2024-10 (clinical evaluation of orphan medical devices) 📖 ([MDCG list](https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en)). Proposed orphan category in the revision ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | — | Orphan justification | "orphan device", "paediatric", "rare disease" | — |
| 4.6 | Clinical investigation application/authorisation | Approval to run a device study | IDE 21 CFR 812 (significant-risk needs FDA IDE; NSR needs IRB only) 📖 ([eCFR 812](https://www.ecfr.gov/current/title-21/part-812)) | MDR Art 62–70; Annex XV; CA validates within 10 days, assessment ~45 days 📖 | MD-22 → MD-23 (1C.9) 📖 | CIP, IB, ICF, sponsor statement | "IDE", "significant risk", "clinical investigation plan", "investigator's brochure" | FDA IDE decision 30 days. EU validation 10 days 📖 |
| 4.7 | Ethics committee / IRB | Independent ethics review | 21 CFR 56 📖 | MDR Art 62(4)(b); national laws 📖 | Registered EC (New Drugs & CT Rules / MDR 2017) 📖 | EC/IRB approval | "institutional review board", "ethics committee" | Continuing review annually (US) 📖 |
| 4.8 | Informed consent | Subject consent rules (incl. incapacitated, minors, pregnant, emergency) | 21 CFR 50 📖 | MDR Art 63–68 📖 | Seventh Schedule 📖 | ICF | "informed consent", "legally designated representative" | — |
| 4.9 | Financial disclosure by investigators | Disclose investigator financial interests | 21 CFR 54 📖 | — | — | FDA 3454/3455 | "financial disclosure" | — |
| 4.10 | GCP standard | Good clinical practice for devices | ISO 14155 recognised 📖 | ISO 14155:2020 (harmonised) 📖 | ISO 14155 ❓ | — | "ISO 14155", "good clinical practice" | — |
| 4.11 | Safety reporting in investigations | SAE/device-deficiency reporting | Unanticipated adverse device effects: 10 working days (812.150) 📖 | MDR Art 80; MDCG 2020-10/1 (immediately, no later than 2 or 7 days) 📖 | Seventh Schedule (SAE reporting, e.g. 14 days) ❓ | SAE forms | "serious adverse event", "UADE", "device deficiency" | US 10 WD. EU 2/7 days 📖 |
| 4.12 | Substantial modification | Changes to an ongoing investigation | IDE supplements, 5-day notices (812.35) 📖 | MDR Art 75 (38-day wait) 📖 | Amendment approval ❓ | Modification request | "substantial modification", "IDE supplement" | EU 38 days 📖 |
| 4.13 | End of investigation / reports | Final report & summary | 812.150 final report within 6 months 📖 | Art 77: notify end within 15 days. CI report + summary within 1 year (3 months if early stop) 📖 | Final report ❓ | Clinical investigation report | "clinical investigation report", "end of investigation" | EU 15 days / 1 year |
| 4.14 | Registration of trials | Public registration | ClinicalTrials.gov (42 CFR 11) 📖 | EUDAMED CI module (not yet mandatory) ✅ ([Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026)) | CTRI 📖 | Registration ID | "NCT number", "CTRI" | US within 21 days of first enrolment 📖 |
| 4.15 | PMCF (post-market clinical follow-up) | Proactive post-market clinical data collection | Post-approval studies (814.82); 522 studies (21 CFR 822) 📖 | MDR Annex XIV Part B; MDCG 2020-7/8 templates; Art 74 PMCF investigations 📖 | PMS studies / PSUR 📖 | PMCF plan, PMCF evaluation report | "PMCF", "post-market clinical follow-up" | PMCF report updated with PSUR 📖 |
| 4.16 | IVD performance evaluation | Scientific validity, analytical & clinical performance | IVD 510(k)/PMA data; 21 CFR 809 📖 | IVDR Art 56 + Annex XIII; PEP/PER 📖 | MD-24/25 (1C.10) ❓ | PEP, PER, PMPF plan/report | "performance evaluation", "scientific validity", "analytical performance", "PMPF" | — |
| 4.17 | IVD performance studies | Interventional studies / those using leftover samples | 21 CFR 812.2(c)(3) exemptions 📖 | IVDR Art 57–77 (incl. Art 58 authorisation cases) 📖 | — | — | "performance study", "left-over samples" | — |
| 4.18 | Combined studies (medicine + device / IVD) | Coordinated assessments with CTR 536/2014 | — | MDCG 2025 COMBINE initiative ❓ | — | — | "combined studies", "COMBINE" | — ❓ |
| 4.19 | Coordinated assessment procedure | Single multi-country assessment | — | MDR Art 78 (voluntary until 2027; mandatory from May 2027) 📖❓ | — | — | "coordinated assessment" | 27 May 2027 ❓ |
| 4.20 | Real-world evidence | Use of RWE in regulatory decisions | FDA RWE guidance (Dec 2025 update?) ❓ | MDCG on registries / PMCF 📖 | — | — | "real-world evidence", "registry" | — |

### L-5. Post-market surveillance, vigilance, field actions & recalls

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Deadlines |
|---|---|---|---|---|---|---|---|---|
| 5.1 | PMS system & plan | Proactive system for collecting post-market data | QMSR (ISO 13485 8.2.1 feedback) 📖 | MDR Art 83–84, Annex III 📖 | PMS under licence conditions 📖 | PMS plan | "post-market surveillance plan", "PMS system" | — |
| 5.2 | PMS report (class I) | PMS summary for class I / IVD A/B | — | MDR Art 85; IVDR Art 80 📖 | — | PMS report | "post-market surveillance report" | Update "when necessary" |
| 5.3 | PSUR | Periodic safety update report | (PMA annual report analogue) | MDR Art 86: IIb/III **annually**, IIa **at least every 2 years**. Class III/implantables via EUDAMED to NB. MDCG 2022-21 📖. Revision proposes every 2 years for IIb/III and "as necessary" for IIa ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | PSUR required for new devices: 6-monthly for first 2 years, then annually for 2 years 📖❓ | PSUR | "periodic safety update report", "PSUR" | EU annual/biennial. India 6-monthly then annual ❓ |
| 5.4 | Serious incident reporting (EU vigilance) | Report serious incidents to competent authority | — | MDR Art 87: **2 days** serious public health threat. **10 days** death/unanticipated serious deterioration. **15 days** other. Initial report via MIR form; MDCG 2023-3 📖 | — | MIR (Manufacturer Incident Report) | "serious incident", "MIR", "serious public health threat" | 2/10/15 days from awareness |
| 5.5 | Trend reporting | Report significant increases in non-serious incidents/expected side-effects | Malfunction summary reporting (VMSR) quarterly 📖 | MDR Art 88 📖 | — | Trend report | "trend reporting", "statistically significant increase" | When the trend is identified |
| 5.6 | Periodic summary reporting (PSR) | Agreed summary reporting of similar incidents | VMSR (quarterly) 📖 | MDR Art 87(9) 📖 | — | PSR | "periodic summary report" | As agreed with CA |
| 5.7 | Field Safety Corrective Action (FSCA) & Field Safety Notice (FSN) | Corrective action on devices in the field + customer notice | Corrections & removals 21 CFR 806 📖 ([eCFR 806](https://www.ecfr.gov/current/title-21/part-806)) | MDR Art 87(1)(b), Art 89(8) (FSN content) 📖 | Recall/FSN via CDSCO 📖❓ | FSCA report, FSN | "field safety corrective action", "field safety notice" | EU: report before/at FSCA. US 806: **10 working days** after initiating |
| 5.8 | Manufacturer analysis of incidents | Investigation & final report | 21 CFR 803.50 supplements 📖 | MDR Art 89 📖 | — | Final report | "root cause", "final report" | — |
| 5.9 | US Medical Device Reporting (MDR) — manufacturer | Report deaths, serious injuries, malfunctions | 21 CFR 803: **30 calendar days**. **5 work days** if remedial action is needed to prevent unreasonable risk or FDA asks. eMDR (FDA 3500A) 📖 ([eCFR 803](https://www.ecfr.gov/current/title-21/part-803)) | — | — | MDR files, eMDR | "medical device report", "eMDR", "3500A", "5-day report", "MDR reportable event" | 30 days / 5 work days |
| 5.10 | US MDR — importer & user facility | Reporting by importers & hospitals | 803 Subparts C/D: user facility death report 10 work days to FDA + manufacturer. Annual user facility report by Jan 1 📖 | — | — | FDA 3419 annual report | "user facility report" | 10 work days; annual |
| 5.11 | US MDR procedures & files | Written MDR procedures, complaint files | 803.17, 803.18; QMSR complaint handling 📖 | — | — | MDR procedures | "MDR procedures", "complaint file" | Records 2 years 📖 |
| 5.12 | Recalls (voluntary) | Classification & conduct of recalls | 21 CFR 7 Subpart C (Class I/II/III recall, effectiveness checks) 📖 | Covered by FSCA (5.7) | CDSCO recall guidelines 📖❓ | Recall strategy, effectiveness checks, termination | "Class I recall", "recall strategy", "effectiveness check", "market withdrawal" | Status reports to FDA (usually 2–4 weeks) 📖 |
| 5.13 | Mandatory recall authority | FDA-ordered cease distribution/recall | 21 CFR 810 📖 | Art 95 CA measures 📖 | — | — | "cease distribution", "mandatory recall" | — |
| 5.14 | Device tracking | Tracking of certain high-risk devices to patients | 21 CFR 821 (by FDA order) 📖 | Implant card/UDI storage by health institutions (Art 27(9)) 📖 | — | Tracking records | "device tracking", "tracking order" | Audits every 6 months for first 3 years then annually 📖 |
| 5.15 | Section 522 postmarket surveillance studies | FDA-ordered PMS studies | 21 CFR 822 📖 | — | — | 522 plan & reports | "522 order", "postmarket surveillance study" | Plan within 30 days of order. Start within 15 months 📖 |
| 5.16 | Post-approval studies (PAS) | Condition-of-approval studies for PMA/HDE | 21 CFR 814.82(a)(2) 📖 | (PMCF analogue) | — | PAS reports | "post-approval study", "condition of approval" | Interim reports per order (often 6-monthly) |
| 5.17 | Materiovigilance Programme of India (MvPI) | National adverse-event reporting for devices | — | — | MvPI (launched 2015, coordinated by IPC) 📖❓ | MDAE (Medical Device Adverse Event) form | "materiovigilance", "MvPI", "MDAE", "IPC" | ❓ Timelines in MvPI guidance |
| 5.18 | Complaint handling | Receive, evaluate and record complaints | QMSR via ISO 13485 8.2.2 📖 | MDR Art 10(9)(j) 📖 | Fifth Schedule 📖 | Complaint records | "complaint handling" | — |
| 5.19 | CAPA | Corrective and preventive action | QMSR / ISO 13485 8.5.2–8.5.3. Required element in CP 7382.850 Model 2 ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)) | ISO 13485 📖 | Fifth Schedule 📖 | CAPA records | "CAPA" | — |
| 5.20 | Cybersecurity incident notification | Reporting cyber incidents/vulnerabilities | §524B postmarket vulnerability management 📖 | Proposed mandatory cyber incident notification in the MDR revision ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | CERT-In directions (6-hr incident reporting, general IT) ❓ | Vulnerability disclosure policy | "coordinated vulnerability disclosure", "cyber incident" | — |
| 5.21 | Safety communications by authorities | Public safety notices | FDA Safety Communications, Letters to HCPs 📖 | CA safety notices; EUDAMED FSN publication 📖 | CDSCO alerts 📖 | — | "safety communication", "urgent field safety notice" | — |
| 5.22 | GB PMS regime (2025) | Strengthened GB vigilance & PMS | — | UK: Medical Devices (Post-market Surveillance Requirements) (Amendment) (GB) Regs 2024, in force **16 June 2025**. **15-day** serious incident reporting (was 30). PMS report/PSUR to MHRA within **3 days** on request. FSNs to MHRA before issue ✅ ([GOV.UK](https://www.gov.uk/government/news/first-major-overhaul-of-medical-device-regulation-comes-into-force-across-great-britain)) | — | PMS plan, PSUR | "MHRA", "post-market surveillance requirements" | 15 days; 3 days on request |

### L-6. Quality systems, market surveillance, inspections & enforcement

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Timing |
|---|---|---|---|---|---|---|---|---|
| 6.1 | QMS regulation | Mandatory quality system | 21 CFR 820 QMSR, effective **2 Feb 2026**, ISO 13485:2016 by reference ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique); [FDA QMSR](https://www.fda.gov/medical-devices/postmarket-requirements-devices/quality-system-qs-regulationmedical-device-good-manufacturing-practices)) | MDR Art 10(9); ISO 13485 harmonised 📖 | Fifth Schedule (aligned with ISO 13485) 📖 | QMS manual, procedures | "QMSR", "ISO 13485", "Fifth Schedule" | — |
| 6.2 | FDA inspection program | How FDA inspects device firms | CP 7382.850 (30 Jan 2026), Models 1/2. Six QMS Areas + Parts 803/806/821/830. QSIT discontinued ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)) | — | — | EIR, Form FDA 483 | "7382.850", "QSIT", "establishment inspection report" | Biennial for Class II/III (statutory, risk-based) 📖 |
| 6.3 | Pre-approval (PMA) inspections | Inspection before PMA approval | CP 7382.850 Model 2 ✅ (same source) | — | Pre-licence inspection Class C/D 📖 | — | "preapproval inspection" | — |
| 6.4 | Bioresearch monitoring (BIMO) | Inspection of clinical sites/sponsors/IRBs | CP 7353.001 📖 | National GCP inspections 📖 | CDSCO GCP inspections 📖 | — | "BIMO" | — |
| 6.5 | MDSAP | Single audit accepted by US, CA, AU, BR, JP | FDA accepts MDSAP reports in place of routine inspections. Participation unaffected by QMSR ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)) | (EU observer) | — | MDSAP audit report/certificate | "MDSAP", "auditing organization" | Annual surveillance, 3-yr recertification 📖 |
| 6.6 | NB surveillance & unannounced audits | NB periodic and unannounced audits | — | Annex IX 3.3–3.5: surveillance ≥ every 12 months. Unannounced ≥ once every 5 years 📖. The revision would limit unannounced audits and allow remote audits ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | NB audits (Class A/B) 📖 | Audit reports | "unannounced audit", "surveillance audit" | 12 months / 5 years |
| 6.7 | Management review, internal audit, supplier controls | Core QMS processes now inspectable by FDA | Investigators may request these records ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)) | ISO 13485 5.6, 8.2.4, 7.4 📖 | Fifth Schedule 📖 | Audit reports, supplier files | "management review", "internal audit", "supplier controls" | — |
| 6.8 | EU market surveillance | CA checks, sampling, evaluation of risky devices | — | MDR Art 93–100. Market Surveillance module in EUDAMED mandatory 28 May 2026 📖/✅ ([Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026)) | — | — | "market surveillance", "Article 95" | — |
| 6.9 | Safeguard & non-compliance procedures | CA measures for non-compliant/unsafe devices; Union safeguard | — | MDR Art 95–98 (risk, non-compliance, preventive health protection) 📖 | — | — | "Union safeguard procedure", "formal non-compliance" | — |
| 6.10 | Notified body oversight | Designation, monitoring and joint assessments of NBs | — | MDR Art 44–46; Implementing Reg on NB QMS (draft 12 Dec 2025) ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | — | — | "joint assessment", "designating authority" | — |
| 6.11 | Form FDA 483 & response | Inspection observations | FD&C §704(b) 📖 | — | — | 483, response | "Form 483", "inspectional observations" | Response within 15 business days to be considered before a WL 📖 |
| 6.12 | Warning letters / untitled letters | Formal FDA notice of violations | Regulatory Procedures Manual Ch. 4 📖 | — | Show-cause notices 📖 | WL response | "warning letter", "untitled letter", "close-out letter" | Respond within 15 working days 📖 |
| 6.13 | Import alerts / detention / refusal | Blocking imports | FD&C §801(a); import alerts (DWPE) 📖 | Customs/MS controls Reg 2019/1020 📖 | Port controls by CDSCO 📖 | — | "import alert", "detention without physical examination", "refusal of admission" | — |
| 6.14 | Seizure, injunction, consent decree | Court-based enforcement | FD&C §302, §304 📖 | National law 📖 | DCA 1940 penalties 📖 | Consent decree | "seizure", "injunction", "consent decree" | — |
| 6.15 | Civil money penalties & criminal liability | Monetary/criminal penalties | FD&C §303. 21 CFR 17 📖 | MDR Art 113: Member State penalties 📖 | Drugs & Cosmetics Act ch. IV (e.g. s.27) 📖 | — | "civil money penalty", "penalties" | — |
| 6.16 | Adulteration & misbranding | Core statutory violations | FD&C §501, §502 📖 | — | DCA "spurious", "adulterated", "misbranded" 📖 | — | "adulterated", "misbranded", "spurious" | — |
| 6.17 | Licence suspension/cancellation (India) | Licensing authority sanctions | — | — | MDR 2017 Rule 30-type suspension/cancellation provisions 📖❓ | Show-cause | "suspension", "cancellation" | — |
| 6.18 | India inspector/analyst qualifications & sampling | Who inspects and tests | — | — | New qualification norms for Medical Device Officers & Government Analysts ✅ (headline) ([Medical Dialogues](https://medicaldialogues.in/news/industry/pharma/health-ministry-notifies-new-qualification-norms-for-inspectors-government-analysts-under-medical-devices-rules-167044)) | — | "Medical Device Officer", "Government Analyst" | — |
| 6.19 | Electronic records & signatures | Validity of e-records | 21 CFR 11 📖 | Annex 11-type expectations (not device law) ❓ | — | Validation records | "Part 11", "electronic signature" | — |
| 6.20 | Record retention | How long records are kept | QMSR: life of device, min 2 years 📖 | ≥10 years (15 implantables) after last device 📖 | Licence conditions (e.g. 5 years or shelf-life + 1 yr) ❓ | — | "retention period" | — |

### L-7. Special device categories & borderline products

| ID | Sub-topic | Meaning | US | EU | India | Documents | Keywords | Timing |
|---|---|---|---|---|---|---|---|---|
| 7.1 | Custom-made devices | Made to a written prescription for one patient | Custom device exemption FD&C §520(b) (≤5 units/yr) 📖 | MDR Art 52(8), Annex XIII statement. Class III implantable custom → Annex IX/XI 📖 | ❓ | Annex XIII statement | "custom-made device", "written prescription" | Annual report for §520(b) 📖 |
| 7.2 | Patient-matched / adaptable devices | Mass-produced but matched to the patient | 510(k)/PMA 📖 | MDCG 2021-3 📖 | — | — | "patient-matched" | — |
| 7.3 | In-house devices (health institutions) | Devices made and used within one health institution | — | MDR/IVDR Art 5(5) conditions: QMS, justification that no equivalent CE device exists (IVD), public declaration 📖. The revision would allow sharing in-house IVDs between institutions without the "no market alternative" test ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | — | Public declaration | "in-house", "health institution", "Article 5(5)" | IVDR Art 5(5)(d) justification applies from 31 Dec 2030 (per 2024/1860) 📖❓ |
| 7.4 | Laboratory-developed tests (LDTs) | Tests designed and used in one lab | LDT final rule (May 2024) vacated by court, March 2025. FDA rescinded it (FR publication 19 Sep 2025) and restored the pre-2024 IVD definition. LDTs regulated by CMS/CLIA ✅ ([MedTech Dive](https://www.medtechdive.com/news/FDA-rescinds-LDT-final-rule/760645/); [GovInfo FR](https://www.govinfo.gov/content/pkg/FR-2025-09-19/pdf/2025-18217.pdf)) | See 7.3 | — | — | "laboratory developed test", "LDT", "CLIA", "enforcement discretion" | Closed issue. Watch for legislation (VALID Act-type) ❓ |
| 7.5 | Annex XVI products without a medical purpose | Aesthetic products (fillers, coloured contact lenses, lipo equipment, brain stimulation, etc.) | (Cosmetic/electronic product rules) | MDR Annex XVI; CS Reg 2022/2346; reclassification Reg 2022/2347 📖 | — | CS compliance, clinical data | "Annex XVI", "without an intended medical purpose" | Transition linked to CS/2023/607 📖 |
| 7.6 | Reprocessing of single-use devices | Making single-use devices reusable | Reprocessed SUDs: 510(k)/PMA with validation data (MDUFMA 2002) 📖 | MDR Art 17: national opt-in. Reprocessor = manufacturer, or CS Reg 2020/1207 for in-hospital reprocessing 📖 | Not permitted unless licensed ❓ | Validation data | "reprocessed single-use device", "Article 17", "2020/1207" | — |
| 7.7 | Refurbished / remanufactured / servicing | Restoring used devices | FDA final guidance on remanufacturing (May 2024) 📖 | Full refurbishment = placing on market (MDR Art 2(31)) 📖 | Import of refurbished devices needs permission (MoEFCC Hazardous Waste Rules + CDSCO) ❓ | — | "remanufacturing", "refurbished", "servicing" | — |
| 7.8 | Borderline: device vs medicine | Drug-device combinations, PMOA | 21 CFR 3 (RFD) 📖 | MDR Art 1(8)-(9), Art 117 (NB opinion for integral drug-device combos); MDCG 2022-5 📖 | Combination products – CDSCO decision ❓ | NB opinion | "drug-device combination", "Article 117", "principal mode of action" | — |
| 7.9 | Borderline: device vs cosmetic/biocide/PPE/food | Qualification disputes | FD&C §201(h) 📖 | Borderline & Classification Manual; MDR Art 4 📖 | — | — | "borderline manual" | — |
| 7.10 | Devices with human/animal tissue | Products using non-viable tissue | 21 CFR 1271 (HCT/Ps) 📖 | MDR Art 1(6)(g); Reg 722/2012 📖 | — | — | "tissues or cells of animal origin" | — |
| 7.11 | Companion diagnostics | IVDs essential for safe use of a medicine | FDA CDx guidance; PMA usually 📖 | IVDR Art 48(3)–(4); EMA/NCA consultation 📖 | ❓ | Medicinal authority opinion | "companion diagnostic", "CDx" | EMA opinion 60 days 📖 |
| 7.12 | Self-testing / near-patient testing IVDs | Lay/point-of-care IVDs | CLIA waiver 📖 | IVDR Annex I 19–20; NB review for self-test 📖 | — | — | "self-testing", "near-patient testing", "CLIA waived" | — |
| 7.13 | Software as a medical device / AI | Stand-alone software, AI/ML | Digital health policies; §520(o) (21st Century Cures carve-outs); CDS guidance; PCCP (1A.21) 📖 | MDR Rule 11; MDCG 2019-11 (rev 2025); the revision would default software to Class I unless it drives clinical management in serious/critical situations ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | Draft SaMD guidance (Oct 2025) ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | — | "SaMD", "clinical decision support", "Rule 11", "AI-enabled" | — |
| 7.14 | General wellness / low-risk | Out-of-scope wellness products | FDA General Wellness guidance 📖 | Out of scope if no medical purpose 📖 | — | — | "general wellness" | — |
| 7.15 | Radiation-emitting electronic products | Extra rules for X-ray, lasers, etc. | 21 CFR 1000–1050; product reports, annual reports 📖 | (Euratom directives, not device law) 📖 | AERB licensing for radiation devices 📖 | Product report, annual report | "radiation-emitting", "accession number", "AERB" | Annual report (Sept 1) 📖❓ |
| 7.16 | Emergency/compassionate/expanded access | Use of unapproved devices outside trials | Emergency use, compassionate use, treatment IDE (812.36) 📖 | Art 59 derogation 📖 | Rule-based permission ❓ | — | "compassionate use", "treatment IDE", "expanded access" | Report within 5 days of emergency use 📖 |
| 7.17 | Devices for clinical investigation / performance evaluation only | Exempt from CE until study end | IDE 📖 | MDR Art 2(46), Art 21 (custom/investigational) 📖 | MD-13/17 test licences 📖 | — | "device for investigation", "for clinical investigation only" | — |
| 7.18 | Exhibition / demonstration devices | Showing non-compliant devices at fairs | (Investigational/not for sale labelling) 📖 | MDR Art 21(3) 📖 | — | Signage | "trade fairs", "not available for sale" | — |
| 7.19 | Accessories | Items enabling a device's use | Accessories classification (FD&C §513(f)(6)) 📖 | MDR Art 2(2) 📖 | — | — | "accessory" | — |

### L-8. Cross-sector laws touching devices

| ID | Sub-topic | Meaning | Rules | Documents | Keywords | Deadlines |
|---|---|---|---|---|---|---|
| 8.1 | EU AI Act — high-risk via MDR/IVDR | AI devices needing NB assessment = high-risk AI | Reg 2024/1689 Art 6(1), Annex I Section A; obligations Art 8–17, 43 📖 ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)); MDCG 2025-6 / AIB FAQ on interplay 📖; COM(2025)1023 amends AI Act Annex I ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | AI technical doc (Annex IV AI Act), data governance, human oversight, logging | "high-risk AI system", "Article 6(1)", "AI Act" | Annex I high-risk duties applied from 2 Aug 2027 per original text 📖. The "Digital Omnibus" may postpone ❓ |
| 8.2 | GDPR / health data | Personal data processing in devices and trials | Reg 2016/679; European Health Data Space Reg 2025/327 📖❓ | DPIA, records of processing | "GDPR", "DPIA", "EHDS" | — |
| 8.3 | HIPAA | US health privacy/security | 45 CFR 160/164 📖 | BAA, security risk analysis | "HIPAA", "PHI", "business associate" | Breach notice ≤60 days 📖 |
| 8.4 | India DPDP | India data protection | DPDP Act 2023 + DPDP Rules notified 13 Nov 2025; 18-month transition to 13 May 2027 ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | Consent notices | "DPDP", "data fiduciary" | 13 May 2027 |
| 8.5 | Cyber Resilience Act exclusion | CRA does not apply to MDR/IVDR devices | Reg 2024/2847 Art 2(2) 📖 ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/2847/oj)) | — | "Cyber Resilience Act", "products with digital elements" | CRA main duties from 11 Dec 2027 (for non-device accessories/tools) 📖 |
| 8.6 | NIS2 | Cybersecurity duties for health-sector entities incl. device makers in some cases | Directive 2022/2555 Annex I (manufacturers of medical devices considered critical in emergencies) 📖❓ | Incident reports (24h/72h) | "NIS2", "essential entity" | 24h early warning / 72h 📖 |
| 8.7 | EU Product Liability Directive 2024/2853 | No-fault liability, incl. software and AI | Directive 2024/2853; applies to products placed on market after **9 Dec 2026** 📖 ([EUR-Lex](https://eur-lex.europa.eu/eli/dir/2024/2853/oj)) | Disclosure of evidence | "defective product", "software", "presumption of defectiveness" | 9 Dec 2026 |
| 8.8 | General Product Safety Regulation | Consumer product safety backstop | Reg 2023/988; devices mostly excluded where MDR covers the risk 📖 ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2023/988/oj)) | — | "GPSR", "Safety Gate" | Applies from 13 Dec 2024 |
| 8.9 | Market surveillance & compliance regulation | Horizontal market surveillance; online sales; EU contact person | Reg 2019/1020 (applies to devices in part) 📖 | — | "2019/1020", "online marketplace" | — |
| 8.10 | Advertising & promotion | Claims and promotion of devices | US: FD&C §502(q)/(r) (restricted devices, FDA). Other devices → FTC; off-label communications guidance 📖. EU: MDR Art 7 (misleading claims) + national laws 📖. India: UCMPMD 2024, amended 1 Sep 2025 (disclosures to associations; annual reporting) ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)); Drugs & Magic Remedies Act 1954 📖 | Promotional review records | "Article 7", "misleading claims", "off-label", "UCMPMD" | India annual reporting |
| 8.11 | Anti-kickback & transparency (Sunshine) | Payments to HCPs | US AKS 42 USC 1320a-7b; Open Payments 42 CFR 403 Subpart I 📖; EU national transparency laws (e.g. France loi Bertrand) 📖 | Open Payments reports | "Open Payments", "transfer of value", "anti-kickback" | Annual report to CMS by 31 March (data collection year before) 📖 |
| 8.12 | Reimbursement links (brief) | Coverage/payment interface | US CMS coverage (NCD/LCD), TCET pathway 📖; EU HTA Reg 2021/2282 (devices joint clinical assessments from 2026 for selected high-risk devices) 📖❓; India NPPA pricing (3.16) | HTA dossier | "HTA", "joint clinical assessment", "TCET" | EU HTA device JCAs from 12 Jan 2026 ❓ |
| 8.13 | Sanctions & export controls (brief) | Restrictions on export of dual-use/controlled items | EU Dual-Use Reg 2021/821; US EAR; Russia sanctions packages 📖 | Export licences | "dual-use", "EAR", "sanctions" | — |
| 8.14 | Environmental: WEEE, RoHS, REACH, batteries, packaging | Product-environment laws affecting devices | RoHS 2011/65 (cat. 8 medical devices), WEEE 2012/19, REACH 1907/2006, Batteries Reg 2023/1542, PPWR 2025/40 📖 | RoHS DoC, SCIP notification | "RoHS", "WEEE", "REACH", "SVHC", "PPWR" | Various |
| 8.15 | Electrical/EMC/radio overlaps | Radio equipment, machinery | RED 2014/53 applies to radio devices alongside MDR 📖 | — | "Radio Equipment Directive" | — |

### L-9. Transition & legacy rules

| ID | Sub-topic | Meaning | Rule | Documents | Keywords | Deadlines |
|---|---|---|---|---|---|---|
| 9.1 | MDR Art 120 legacy devices (MDD/AIMDD certificates) | Old-directive devices may stay on the market under conditions | MDR Art 120(3)–(3c) as amended by Reg 2023/607 📖 ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2023/607/oj)). Deadlines 31 Dec 2027 / 31 Dec 2028 confirmed in ✅ ([EU Perspectives](https://euperspectives.eu/2026/12/old-medical-device-certificates-expire-in-2027-eu-rushes-new-rules/)) | Legacy certificate, MDR QMS, signed NB agreement | "legacy device", "Article 120", "2023/607" | Conditions: MDR QMS by 26 May 2024. NB application by 26 May 2024 and signed agreement by 26 Sep 2024 📖. End dates 31 Dec 2027 / 2028 |
| 9.2 | "Sell-off" deletion | Removal of the end date for devices already on the market | Reg 2023/607 deleted Art 120(4) / IVDR Art 110(4) sell-off date 📖 | — | "sell-off", "made available" | — |
| 9.3 | No significant change rule for legacy devices | Legacy devices must not change significantly in design/intended purpose | MDR Art 120(3); MDCG 2020-3 rev 📖 | Change assessment | "significant change in design or intended purpose" | — |
| 9.4 | MDR obligations applying to legacy devices | PMS, vigilance, market surveillance, registration apply | Art 120(3); MDCG 2021-25 📖 | PMS docs | "MDCG 2021-25" | — |
| 9.5 | Class III custom-made implantables transition | Extra time to get NB certification | Reg 2023/607: until 26 May 2026 📖 | — | "custom-made implantable" | 26 May 2026 (passed) |
| 9.6 | IVDR transition (legacy IVDs) | Staggered dates by class | Reg 2022/112 + Reg 2024/1860: class D → 31 Dec 2027, class C → 31 Dec 2028, class B and sterile A → 31 Dec 2029. QMS by 26 May 2025. NB application by 26 May 2025 (D), 26 May 2026 (C), 26 May 2027 (B/As) 📖❓ (verify) ([EUR-Lex 2024/1860](https://eur-lex.europa.eu/eli/reg/2024/1860/oj)) | NB agreement | "IVDR transition", "2024/1860" | As listed |
| 9.7 | EUDAMED transition | Module-by-module mandatory dates | Decision (EU) 2025/2371: 28 May 2026 mandatory. Legacy registration 28 Nov 2026. Certificates 28 May 2027 ✅ ([Osborne Clarke](https://www.osborneclarke.com/insights/eu-triggers-mandatory-eudamed-use-diagnostics-and-medtech-may-2026)) | — | "EUDAMED" | See 2C |
| 9.8 | EU targeted revision (COM(2025)1023) | Simplification of MDR/IVDR | Proposal 16 Dec 2025 ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)). Council position 8 Dec 2026. EP plenary 16 Dec 2026. Trilogues not yet started. The Commission reserved its position on NB oversight frequency and cybersecurity ✅ ([EU Perspectives](https://euperspectives.eu/2026/12/old-medical-device-certificates-expire-in-2027-eu-rushes-new-rules/)). Explanatory memorandum ✅ (search hit) ([GOV.UK copy](https://assets.publishing.service.gov.uk/media/69c6aa9878ca1aa5a63609f5/COM_2025_1023_EU_MDR_EU_IVDR_Explanatory_Memorandum.pdf)) | — | "targeted revision", "simplification", "COM(2025) 1023" | Adoption expected 2027 ❓ |
| 9.9 | Key proposed changes to watch | Items that would create new taxonomy entries | Longer/indefinite certificates. PSUR every 2 years (IIb/III). Remote audits; fewer unannounced audits. Breakthrough & orphan pathways. Digital DoC/labelling. External PRRC for micro/small firms. Software default class I. Mandatory cyber incident reporting. Art 16 simplification. In-house IVD sharing. AI Act Annex I amendment ✅ ([Simmons & Simmons](https://www.simmons-simmons.com/en/publications/cmmm9hgom004utvk4bgvvn4ok/eu-proposes-overhaul-of-mdr-ivdr)) | — | — | Pending |
| 9.10 | US QMSR transition | QSR → QMSR | Final rule 2 Feb 2024; effective 2 Feb 2026 ✅ ([King & Spalding](https://www.kslaw.com/news-and-insights/the-qmsr-goes-live-and-fda-implements-a-new-medical-device-inspection-technique)) | Gap assessment | "QMSR transition" | Done |
| 9.11 | India phased licensing of all devices | Non-notified devices brought under licensing in stages | Class A/B mandatory licensing from 1 Oct 2022. Class C/D from 1 Oct 2023 📖❓. Draft Dec 2025 amendments proposing Class A registration ✅ ([Nishith Desai](https://nishithdesai.com/research-and-articles/hotline/pharma-healthcare-update/regulatory-wrap-2025-medical-devices-industry-in-india-15486)) | — | "phase-wise", "non-notified" | — |
| 9.12 | India Drugs, Medical Devices and Cosmetics Bill | Proposed replacement of DCA 1940 with device-specific chapters | Draft Bill 2022 (not enacted) ❓ | — | "Drugs, Medical Devices and Cosmetics Bill" | Pending ❓ |
| 9.13 | GB transition / CE recognition | Acceptance of CE-marked devices in GB | CE acceptance extended to 30 June 2028 (MDD/AIMDD) / 30 June 2030 (MDR/IVDR) 📖❓ (MHRA has proposed indefinite recognition; check) | — | "UKCA", "CE recognition" | 2028/2030 ❓ |

### L-10. Other markets: UK, Canada, Australia, Japan (brief)

| Market | Pathway & classes | Local operator | QMS | Vigilance timelines | Other topics/keywords |
|---|---|---|---|---|---|
| **UK (GB)** | UK MDR 2002 (as amended); UKCA via UK Approved Bodies; classes I–III / IVD 📖 | UK Responsible Person (UKRP); MHRA device registration 📖 | ISO 13485 | PMS regs in force 16 Jun 2025: serious incident 15 days. FSN to MHRA before issue. PSUR/PMS report within 3 days on request ✅ ([GOV.UK](https://www.gov.uk/government/news/first-major-overhaul-of-medical-device-regulation-comes-into-force-across-great-britain); [MHRA guidance](https://www.gov.uk/government/publications/medical-devices-post-market-surveillance-requirements/the-medical-devices-post-market-surveillance-requirements-amendment-great-britain-regulations-2024-guidance-on-implementation)) | NI follows EU MDR (Windsor Framework) 📖; international reliance route and pre-market regulations planned ❓ ([MHRA roadmap](https://www.gov.uk/government/publications/implementation-of-the-future-regulation-of-medical-devices)); "UKCA", "UKRP", "Yellow Card" |
| **Canada** | Medical Devices Regulations SOR/98-282; Class I–IV; Medical Device Licence (MDL) for II–IV; MDEL for Class I makers/importers/distributors 📖 | Importer/distributor via MDEL | MDSAP certificate mandatory for MDL (since 2019) 📖 | Mandatory problem reports: 10 days (death/serious deterioration), 30 days (could lead to it). Foreign risk notification 72 h. Annual summary reports (Class II–IV). Hospital mandatory reporting (Vanessa's Law) 30 days 📖❓ | Recalls s.63–65; Section 39 special access; "MDL", "MDEL", "Section 61.2 summary report" |
| **Australia** | Therapeutic Goods Act 1989; MD Regulations 2002; ARTG inclusion; classes I–III, AIMD; Essential Principles; reliance on EU/US/MDSAP evidence 📖 | Australian sponsor 📖 | Conformity assessment (TGA or comparable overseas regulator evidence) | Adverse events: 2 days (serious public health threat), 10 days (death/serious deterioration), 30 days (near-miss) 📖❓; URPTG recall procedure 📖 | AusUDID UDI framework (phased from 2025–26) ❓; personalised device rules; SaMD carve-outs; "ARTG", "sponsor", "Essential Principles" |
| **Japan** | PMD Act; classes I–IV; Todokede (notification, Class I), Ninsho (RCB certification, many Class II/III), Shonin (PMDA/MHLW approval) 📖 | Marketing Authorization Holder (MAH); foreign makers use Designated MAH (DMAH); foreign manufacturer registration 📖 | MHLW Ordinance No.169 (QMS, aligned with ISO 13485 since 2021) 📖 | Malfunction/adverse event reports 15 or 30 days per severity/expectedness 📖❓ | Use-results evaluation, re-examination; IDATEN (Improvement Design within Approval for Timely Evaluation and Notice — Japan's PCCP equivalent) 📖; "MAH", "Ninsho", "Shonin", "J-PMDA" |

### L-X1 and L-X2. Cross-cutting tags

**Fees & timelines** (from L-1A and L-3.13) and **Cybersecurity process** (L-2A.5, L-5.20, L-8.5, L-8.6) are tags applied across groups rather than separate rows. The EUDAMED dates (28 May 2026, 28 Nov 2026, 28 May 2027) should be stored as discrete deadline events linked to L-2C. Vigilance clocks should be stored as structured data: trigger = "awareness", unit = calendar or working days.

## Appendix C. Nomenclature reference tables

### C1. FDA review panels (21 CFR 862–892)

Source: [FDA Device Classification Panels](https://www.fda.gov/medical-devices/classify-your-medical-device/device-classification-panels); 2-letter codes ⚠️ except AN ([Innolitics](https://fda.innolitics.com/submissions/AN)) and CV ([FDA](https://www.fda.gov/medical-devices/classify-your-medical-device/download-product-code-classification-files)).

| 21 CFR Part | Panel | Review panel code ⚠️ |
|---|---|---|
| 862 | Clinical Chemistry / Clinical Toxicology | CH / TX |
| 864 | Hematology / Pathology | HE / PA |
| 866 | Immunology / Microbiology | IM / MI |
| 868 | Anesthesiology | AN (confirmed at [Innolitics AN](https://fda.innolitics.com/submissions/AN)) |
| 870 | Cardiovascular | CV (example given on [FDA download page](https://www.fda.gov/medical-devices/classify-your-medical-device/download-product-code-classification-files)) |
| 872 | Dental | DE |
| 874 | Ear, Nose & Throat | EN |
| 876 | Gastroenterology–Urology | GU |
| 878 | General & Plastic Surgery | SU |
| 880 | General Hospital & Personal Use | HO |
| 882 | Neurology | NE |
| 884 | Obstetrics & Gynecology | OB |
| 886 | Ophthalmic | OP |
| 888 | Orthopedic | OR |
| 890 | Physical Medicine | PM |
| 892 | Radiology | RA |

### C2. FDA foiclass fields

Source: [FDA product code classification files](https://www.fda.gov/medical-devices/classify-your-medical-device/download-product-code-classification-files); same data via [openFDA /device/classification](https://open.fda.gov/apis/device/classification).

| Field | Meaning | Use for applicability |
|---|---|---|
| review_panel | 2-character review panel | Panel-level guidance / advisory committee |
| medicalspecialty | 2-letter specialty (e.g. CV) | Topic grouping |
| productcode | 3-character unique ID | Primary US key |
| devicename | Noun-first name | Search / matching |
| deviceclass | 1, 2, 3 (no regulation number means the class is only proposed) | Class-based rules (special controls, PMA) |
| unclassified_reason | Code 1–7 (e.g. pre-amendment, IDE, export only) | Edge cases |
| gmpexemptflag | GMP (QMSR, 21 CFR 820) exempt | QMS applicability |
| thirdpartyflag | Eligible for third-party 510(k) review | Pathway options |
| reviewcode | A = Accredited Persons, M = MRA, B = both | Pathway options |
| regulationnumber | 21 CFR section (e.g. 870.xxxx) | Links to CFR text and special controls |
| submission_type_id | e.g. 1 = 510(k), 2 = PMA, 4 = 510(k) exempt | Premarket pathway |
| definition, physicalstate, technicalmethod, targetarea | Descriptive (FDA gives no further detail) | Matching |
| Implant_Flag | Y/N | Implant-specific rules (implant card-like labelling, tracking) |
| Life_Sustain_support_flag | Y/N | Tracking (21 CFR 821), 522 studies, MDR reporting |
| SummaryMalfunctionReporting | Eligible / Ineligible | Postmarket reporting mode |

### C3. MDR Annex VIII classification rules and the attributes they use (⚠️ verify against [EUR-Lex MDR](https://eur-lex.europa.eu/eli/reg/2017/745/oj))

| Rule | Scope | Attributes used | Typical class |
|---|---|---|---|
| 1 | Non-invasive (default) | invasive=no | I |
| 2 | Non-invasive channelling/storing blood, fluids, tissues for infusion/administration | storage of body fluids, connection to active device | I / IIa (IIb blood bags) |
| 3 | Non-invasive modifying composition of blood/fluids | biological/chemical modification; filtration/centrifugation | IIa / IIb / III (human embryo contact) |
| 4 | Non-invasive contacting injured skin/mucosa | injured skin, wound depth/dermis breach | I / IIa / IIb |
| 5 | Invasive via body orifice (not surgical) | duration (transient <60 min, short-term ≤30 d, long-term >30 d), oral/ear/nasal cavity, connection to active device | I / IIa / IIb |
| 6 | Surgically invasive transient | contact with heart/central circulatory system (CCS)/CNS, reusable surgical instrument, ionising radiation, biological effect, medicinal administration | IIa / I(r) / IIb / III |
| 7 | Surgically invasive short-term | CCS/CNS contact, radiation, chemical change, medicinal substance | IIa / IIb / III |
| 8 | Implantable & long-term surgically invasive | teeth, heart/CCS/CNS contact, life support, active implants, breast implants, surgical meshes, total/partial joint and spinal disc replacements | IIb / III |
| 9 | Active therapeutic devices exchanging energy | energy type, potentially hazardous way, ionising radiation, controls active implantables | IIa / IIb |
| 10 | Active diagnostic & monitoring | energy supplied, imaging radiopharmaceuticals, vital physiological parameters, ionising radiation | IIa / IIb |
| 11 | Software | info used for diagnostic/therapeutic decisions (death/irreversible → III; serious deterioration → IIb), monitoring physiological processes / vital parameters | IIa / IIb / III, else I |
| 12 | Active administering/removing substances | hazardous way | IIa / IIb |
| 13 | All other active devices | — | I |
| 14 | Incorporates medicinal substance (ancillary action) | medicinal substance, incl. human blood/plasma derivative | III |
| 15 | Contraception / STD prevention | contraceptive, implantable/long-term invasive | IIb / III |
| 16 | Disinfecting/cleaning/rinsing/hydrating contact lenses; disinfecting invasive devices | disinfection/sterilisation of devices | IIa / IIb |
| 17 | Recording diagnostic X-ray images | — | IIa |
| 18 | Non-viable human/animal tissues or cells/derivatives | animal tissue, human tissue (intact skin only → lower) | III (exception) |
| 19 | Nanomaterial | internal exposure potential high/medium/low/negligible | III / IIb / IIa |
| 20 | Invasive via orifice administering medicinal products by inhalation | inhalation, impact on efficacy/safety | IIa / IIb |
| 21 | Substances introduced via orifice/applied on skin, absorbed or locally dispersed | systemic absorption, GI tract, skin, nasal/oral | IIa / IIb / III |
| 22 | Active therapeutic devices with integrated diagnostic function that determines patient management (closed loop, AEDs) | closed-loop | III |

Plus Annex VIII implementing rules: duration definitions (transient continuous <60 min; short-term 60 min–30 days; long-term >30 days), "highest class applies", software follows the device it drives, and accessories are classed separately ⚠️.

### C4. IVDR Annex VIII rules (⚠️ verify against [EUR-Lex IVDR](https://eur-lex.europa.eu/eli/reg/2017/746/oj))

| Rule | Scope | Class |
|---|---|---|
| 1 | Detect transmissible agents in blood/tissue for transfusion/transplant; life-threatening high-risk agents; infectious load of life-threatening disease | D |
| 2 | Blood grouping / tissue typing (ABO, Rh, Kell, Kidd, Duffy → D; others C) | C / D |
| 3 | STI agents, CSF infectious agents, cancer screening/diagnosis/staging, human genetic testing, companion diagnostics, disease staging where error is life-threatening, congenital screening in embryo/foetus/newborn, etc. | C |
| 4 | Self-testing (C, except pregnancy/fertility/cholesterol/urine glucose etc. → B); near-patient tests classed on their own | B / C |
| 5 | General lab products, instruments for IVD, specimen receptacles | A |
| 6 | Devices not covered by other rules | B |
| 7 | Controls without quantitative/qualitative assigned value | B |

IVD attributes: intended analyte/purpose, specimen, user type (lay/self-test, near-patient, professional), companion diagnostic, screening/diagnosis/staging, sterile (sterile class A needs a notified body).

### C5. IMDRF SaMD categories (N12, ⚠️ matrix from background knowledge; N81 complements it, [IMDRF N81](https://www.imdrf.org/sites/default/files/2025-01/IMDRF_SaMD%20WG_Software-Specific%20Risk_N81%20Final_0.pdf))

| Healthcare situation | Treat or diagnose | Drive clinical management | Inform clinical management |
|---|---|---|---|
| Critical | IV | III | II |
| Serious | III | II | I |
| Non-serious | II | I | I |

IMDRF adverse-event terminology annexes (⚠️ names): A medical device problem; B type of investigation; C investigation findings; D investigation conclusion; E health effects – clinical signs, symptoms, conditions; F health effects – health impact; G medical device component. Released yearly each March as one Excel ([Emergo](https://www.emergobyul.com/news/imdrf-updates-terminologies-categorized-adverse-event-reporting)); selection guidance N86 is final 2026 ([IMDRF N86](https://www.imdrf.org/sites/default/files/2026-02/IMDRF%20AET%20WG%20N86%20Considerations%20for%20the%20Selection%20of%20IMDRF%20AE%20Terminologies.pdf)).

## Appendix D. Standards watch list and regulation cross-walk

### D1. Standards watch list (status Dec 2026)

Sources for ✅ rows: [Critical Software](https://asd.criticalsoftware.com/en/newsroom/iec-62304-edition-2-changes-august-2026) (IEC 62304 ed.2), [In Compliance](https://incompliancemag.com/the-iec-60601-family-of-standards-and-the-4th-edition-of-iec-60601-1/) (IEC 60601-1 ed.4), [TÜV Nord](https://www.tuev-nord.de/en/knowledge/standards-in-focus/iso-134852016-reconfirmed-standard-will-remain-unchanged-until-april-2030/) (ISO 13485), [NAMSA](https://namsa.com/resources/blog/fda-recognition-iso-10993-12025/) (ISO 10993-1), [EUR-Lex 2026/2479](https://eur-lex.europa.eu/eli/dec_impl/2026/2479/oj/eng/pdf), [EUR-Lex 2026/193](https://eur-lex.europa.eu/eli/dec_impl/2026/193/oj/eng), [PMDA](https://www.std.pmda.go.jp/scripts/stdDB_en/refetc/stdDB_refetc_kikaku_info.cgi) (ISO 18969), [FR 2026-17229](https://www.govinfo.gov/content/pkg/FR-2026-08-24/html/2026-17229.htm) (ISO 20417).

| Standard | Current | Next | Status / expected | Confidence |
|---|---|---|---|---|
| IEC 60601-1 | ed 3.2 (2005+A1+A2:2020) | ed 4 | CDV ~late 2028; publication 2029+ | ✅ for CDV date |
| IEC 60601-1-x collaterals | +A2:2020 versions | merged into ed 4 | no separate revisions | ✅ |
| IEC 62304 | 2006+A1:2015 | ed 2 | FDIS 2026; publication late 2026 to mid 2027 | ✅ |
| IEC 82304-1 | 2016 | ed 2 ? | likely to be aligned with 62304 ed 2 | ❓ |
| ISO 14971 | 2019 | – | no active revision found | ❓ gap |
| ISO/TS 24971-2 | 2026 (new) | – | published June 2026 | ✅ |
| ISO 13485 | 2016 | – | stable to April 2030 | ✅ |
| ISO 10993-1 | 2025 | – | FDA partial recognition May 2026; EN harmonisation not verified | ✅/❓ gap |
| ISO 10993-6 / -7 | 2026 | – | harmonised Nov 2026 | ✅ |
| ISO 11137-1 | 2025 | – | EN harmonised Nov 2026; old EN withdrawn 10 May 2028 | ✅ |
| ISO 17665 | 2024 | – | harmonised Jan 2026 | ✅ |
| ISO 11607-1/-2 | 2019 + A1:2023 | – | stable | ✅ amendment, ⚠️ rest |
| ISO 14155 | 2026 | – | harmonised Nov 2026 | ✅ |
| ISO 18969 | new | ed 1 | in development | ✅ |
| ISO 20417 | 2026 (2nd ed) | – | FDA recognised 2026 | ✅ |
| ISO 80369-1 | 2025 | – | harmonised Nov 2026 | ✅ |
| IEC 81001-5-1 | 2021 | – | amendment/revision status unknown | ❓ gap |
| IEC 62366-1 | 2015+A1:2020 | ed 2 ? | revision work reported in the past, not verified | ❓ |
| ISO 11135 | 2014+A1:2018 | revision ? | not verified | ❓ |
| EU AI Act high-risk (MDR AI) | – | applies 2 Aug 2027 | possible delay via Digital Omnibus | ❓ |
| FDA QMSR (21 CFR 820) | in force 2 Feb 2026 | – | ISO 13485 incorporated | ⚠️ |

### D2. Which regulations govern each technical group (US / EU / India)

Indian mappings marked ⚠️/❓ were not checked against primary Indian sources.

| Group | US | EU | India |
|---|---|---|---|
| QMS | 21 CFR 820 (QMSR) | MDR Art 10, Annex IX; IVDR | MDR 2017 Fifth Schedule |
| Risk | QMSR / ISO 14971 recognised | MDR Annex I Ch I | Essential Principles |
| Biocompatibility | FDA biocompat guidance 2023 | MDR Annex I 10.1–10.2 | Rule 7 → ISO 10993 / BIS |
| Software / AI | FD&C 201(h), 520(o); PCCP guidance | MDR Rule 11; AI Act 2024/1689 | CDSCO software guidance |
| Cybersecurity | FD&C §524B | MDR Annex I 17.2/17.4; MDCG 2019-16 (CRA & RED DA excluded) | CDSCO guidance; DPDP Act 2023 ⚠️ |
| Interoperability | FDA interop guidance | MDR 14.5; EHDS 2025/327 | ABDM standards ⚠️ |
| Electrical / EMC | recognised IEC 60601 | MDR 14, 18; harmonised EN 60601 | Rule 7 → BIS/IEC |
| Wireless | FCC 47 CFR 15/18/95 | RED 2014/53/EU | WPC ETA, TEC ⚠️ |
| Sterilisation / packaging | 21 CFR 820, sterility guidance | MDR 11; EN ISO 11135/11137/17665 | Rule 7 |
| Reprocessing | FDA reprocessing guidance | MDR Art 17, CS 2020/1207 | – ❓ gap |
| Materials / chemicals | Prop 65 (CA), TSCA | MDR 10.4, REACH, RoHS, POPs | E-waste Rules (RoHS limits) ⚠️ |
| Combination | 21 CFR 3, 4 | MDR Art 1(8)/(9), Art 117 | CDSCO ❓ gap |
| Tissue | 21 CFR 1271 | Reg 722/2012; MDR Art 1(6)(g) | – ❓ gap |
| Radiation-emitting | 21 CFR 1000–1050 | MDR 16; Euratom 2013/59 | AERB ⚠️ |
| MRI | FDA MR labelling guidance | MDR 14.2/23 | Rule 7 |
| Environment / batteries | DOT 49 CFR 173.185 | WEEE, Battery Reg 2023/1542, PPWR 2025/40 | E-waste Rules 2022, Battery Waste Rules 2022 ⚠️ |
| Nano | FDA nano guidance | MDR Rule 19 | – ❓ gap |
| AM / custom | FDA AM guidance | MDR Art 52(8), Annex XIII | – ❓ gap |
| IVD | 21 CFR 809; CLIA | IVDR, CS 2022/1107 | MDR 2017 IVD classes |
| Labelling / UDI | 21 CFR 801, 830 | MDR Art 27, eIFU 2021/2226 | MDR Rule 44, UDI ❓ |
| Metrology | – | MDR 15 (Class Im) | Legal Metrology Act 2009 ❓ |
| Liability | state tort law | PLD 2024/2853 | Consumer Protection Act 2019 ⚠️ |
