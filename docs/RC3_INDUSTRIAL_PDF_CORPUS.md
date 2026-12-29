# CIRCUIT RC3 — Industrial PDF Corpus Manifest

**Status:** PARTIAL — corpus categories and priority sources identified; actual PDF collection could not be completed because direct fetching of specific government document URLs returned 404/transport errors and no search-engine access is available in this environment.
**Retrieval date:** 2026-12-29.
**Rule applied:** No documents fabricated. No copyrighted standards redistributed without permission. Source documents preserved without modification. Each record labelled by provenance.

## Source access attempts

| Source | URL attempted | Result | Notes |
|---|---|---|---|
| Central Pollution Control Board (CPCB) | https://cpcb.nic.in/ | Transport error (connection failed) | CPCB site unreachable from this environment; document URLs not located |
| Ministry of Environment, Forest and Climate Change (MoEFCC) | https://moef.gov.in/ | Homepage loaded (Hindi/English) | Site accessible, but specific notification/rule PDF URLs not located via direct fetch |
| MoEFCC — Fly Ash Notification (guessed URL) | https://moef.gov.in/wp-content/uploads/2024/01/Fly-Ash-Notification.pdf | 404 | URL not valid |
| MoEFCC — Hazardous and Other Wastes Rules (guessed URL) | https://moef.gov.in/wp-content/uploads/2022/01/Hazardous-and-Other-Wastes-Rules.pdf | 404 | URL not valid |

## C1 — Required document categories and collection status

| Category | Required documents | Priority official sources | Identified (source URL) | Collected (file in data/rc3/pdfs) | Status |
|---|---|---|---|---|---|
| Power generation | Fly ash lab report, bottom ash report, FGD gypsum report, environmental compliance report, ash generation & utilisation report | CEA, NTPC, CPCB, MoEFCC | None located | 0 | NOT COLLECTED — source access blocked |
| Steel and metallurgy | Steel slag characterisation, blast furnace slag report, mill scale analysis, foundry sand testing, slag utilisation guidelines | Ministry of Steel, JPC, CPCB | None located | 0 | NOT COLLECTED |
| Mining and minerals | Red mud composition, bauxite residue study, mine tailings characterisation, mineral beneficiation report | Indian Bureau of Mines, GSI, Ministry of Mines | None located | 0 | NOT COLLECTED |
| Cement and construction | Cement kiln dust report, recycled aggregate report, C&D waste processing report, concrete test report | BIS, Ministry of Housing & Urban Affairs, CPCB | None located | 0 | NOT COLLECTED |
| Chemical and fertiliser | Phosphogypsum analysis, calcium carbonate sludge, industrial gypsum, chemical residue characterisation | MoEFCC, CPCB, Department of Fertilizers | None located | 0 | NOT COLLECTED |
| Plastic and recycling | Polymer ID report, recycled plastic quality report, plastic waste processing guidelines | CPCB, MoEFCC (Plastic Waste Rules) | None located | 0 | NOT COLLECTED |
| Environmental and regulatory | Environmental clearance, Consent to Establish, Consent to Operate, hazardous waste rules, waste utilisation notifications, CPCB guidelines, MoEFCC notifications, SPCB documents, EIA reports | MoEFCC, CPCB, SPCBs, NGT | None located | 0 | NOT COLLECTED |
| Commercial and logistics | Spec sheets, supplier quotations, buyer specs, POs, invoices, weighbridge slips, delivery challans, inspection reports, transport docs, chain-of-custody | (public samples where available; synthetic where necessary, labelled) | None located | 0 | NOT COLLECTED |
| Quality and laboratory | CoA, lab test report, XRF, XRD, ICP, particle size, moisture/density, leachability, SDS/MSDS | Testing labs, BIS, CPCB | None located | 0 | NOT COLLECTED |

## C3 — PDF corpus manifest (records)

| # | Document title | Material category | Industry sector | Publisher | Official source URL | Publication date | Retrieval date | File hash | Page count | Document type | Licence/access status | Current/historical | Intended test module | Extraction result | Known limitations |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — |

> The manifest is intentionally empty: no PDF was successfully located and collected from the priority official sources in this environment. Entries will be added only when a document is retrieved, hashed, and stored under `data/rc3/pdfs/` with its source URL, publication date, retrieval date, file hash, page count, document type, licence/access status, and intended test module.

## C4 — Upload and extraction testing (planned, blocked on corpus)

The complete processing chain to be tested once PDFs are collected:

Upload → Malware scan → File storage → Parsing → OCR → Chunking → Extraction → Classification → Evidence review → Material profile → Search → Intelligence.

Test matrix (to be executed against collected PDFs):
- Text-based PDFs, scanned PDFs, image-only PDFs
- PDFs with tables, multi-column PDFs, large PDFs, multi-page laboratory reports
- Mixed text and image PDFs, poor-quality scans, rotated pages, multilingual documents
- Password-protected PDFs, corrupted PDFs, duplicate PDFs, unsupported file formats, oversized uploads
- Malware test files (isolated test environment)

Failure and retry behaviour to be verified at every stage.

## C5 — Extraction accuracy (planned, blocked on corpus)

For a manually verified subset, a gold-standard annotation set will be created comparing extracted values against the original document, measuring:
- Document classification accuracy
- Material identification accuracy
- Sample ID / supplier/source / date extraction accuracy
- Chemical parameter, numeric value, unit extraction accuracy
- Table extraction accuracy
- Page-reference accuracy
- OCR character error rate (where ground truth available)
- Confidence calibration (where applicable)

Metrics: precision, recall, F1 for classification/extraction; appropriate numeric error measures for measurements. Page-level evidence retained for every extracted measurement.

> Extraction accuracy cannot be measured without collected PDFs and a gold-standard annotation set. This gate is NOT EVALUATED pending corpus collection.

## Bottom line

- **PDFs identified:** 0 (categories and sources listed; no specific document URLs confirmed).
- **PDFs collected:** 0.
- **Material categories represented:** 0.
- **Extraction testing:** NOT EVALUATED (blocked on corpus acquisition).
- **Gap:** Access to official Indian environmental/industrial documents (CPCB, MoEFCC, CEA, BIS, Ministry of Steel, GSI, IBM, SPCB, NTPC) could not be established from this environment. This is a material gap for Workstreams C and D and must be resolved before PDF-processing and extraction-accuracy gates can be scored.
