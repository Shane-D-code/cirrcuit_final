# RC4.2 — Document Extraction Report

**Phase 1 — Investigate zero-persistence extraction** & **Phase 2 — Recover structured steel-slag information**

## 1. Scope and source of truth

- **Document**: `Guidelines-for-Processing-Steel-Slag - Final Version - July 2024.pdf`
- **Storage path**: `storage/documents/dcd886c3-d5bd-41bc-a361-38e28b701d27/ae359ac2-8959-45cd-94c1-8664e3768d2c/original`
- **Document DB record**: id `ae359ac2-8959-45cd-94c1-8664e3768d2c`, organisation `dcd886c3-d5bd-41bc-a361-38e28b701d27` ("windoswalks"), uploaded by `df9af0c0-c722-497d-abda-093231cf8b3c` (ADMIN)
- **Stored file**: 24,594,021 bytes; SHA-256 `c1f771eb291890e8f9ecb8912c0d86c00552846fd09a7316304a8d26c463e851`
- **Checksum verification**: stored-file SHA-256 **matches** registry metadata exactly.
- **Format**: PDF 1.7, **88 pages, image-only** (native text extraction returns zero bytes on every page). Producer: "Microsoft: Print To PDF". Source: CSIR-Central Road Research Institute, New-Delhi.

## 2. Stage-by-stage investigation (every processing stage)

| # | Stage | Finding |
|---|-------|---------|
| 1 | Original document record | Present in `industrial_documents`; `processing_status = COMPLETED`, `status = ACTIVE`. |
| 2 | Stored file + checksum | Stored bytes present; SHA-256 matches registry (`c1f771eb...`). Integrity verified. |
| 3 | OCR page records | Native page text is empty on all 88 pages (image-only). Tesseract OCR is available (`/opt/homebrew/bin/tesseract`) and produces text for every page. |
| 4 | Combined OCR text | The deterministic pipeline rebuilds semantic input from OCR-updated page text (RC4 repair). Full OCR text ≈ 121 KB across 88 pages. |
| 5 | Semantic extraction input | Full OCR text + per-page text + (empty) native tables. |
| 6 | Semantic extraction output | **2 material candidates** ("STEEL SLAG", "Lime") and **593 measurement candidates**. |
| 7 | Material classification output | Canonical material = "STEEL SLAG" / "processed steel slag aggregates"; category `industrial_byproduct`. |
| 8 | Extracted candidate properties | 593 candidates are **predominantly false positives** (page numbers, dates, "4 g", "1 km", "7.2 re"). None of the real Table 4.2 values were captured as structured measurements. |
| 9 | Evidence creation attempts | **Zero** evidence records were created for the pre-existing extraction result `d7a878ac-1bb3-4356-84a4-7f7ad704454c` (0 evidence, 0 materials, 0 properties). |
| 10 | Database persistence results | Extraction result exists with `status = EXTRACTED`, `review_status = pending`, but summary reports `material_count = 0`, `measurement_count = 0`, `table_count = 0`. `evidence_records`, `extracted_materials`, `extracted_properties`, `extraction_versions` all **0 rows** for this document. |
| 11 | Material profile linkage | **None**. No `material_concepts`, `material_profiles`, `material_property_observations`, or `property_definitions` were linked to this document. |
| 12 | Job and worker logs | Ingestion job `d54ddf81-e3e8-42f0-8586-6eff199e6d1a` reached `COMPLETED` at 100% progress, but the extraction step produced no persisted candidates. 5 `document_processing_events` recorded. |

### Exact stage where useful information is lost

Information is lost at **two** points:

1. **Table extraction (Stage 3)**: PyMuPDF `find_tables()` requires native PDF table structures. Because the PDF is image-only, **0 tables are reconstructed**, so Table 4.2 (page 47) is never seen as a table.
2. **Semantic measurement extraction (Stage 5)**: The regex-based number+unit extractor produces 593 low-confidence false positives and **misses the real structured values** (Contact Angle 130/130/135 °, waterproofing dose 0.5–1 %, etc.). These candidates are low-confidence (0.4–0.6) and were never promoted to evidence/observations.

Result: the job reaches `COMPLETED` but the document yields **no traceable, reviewable extracted information** — a completed processing job without extracted evidence. This is the "zero-persistence extraction" gap.

## 3. Recovered structured steel-slag information (Phase 2)

OCR was performed directly on the source PDF pages (pages 29, 30, 47) as the source of truth. Every candidate preserves original text, page number, section/table reference, value, unit, confidence, extraction method, provenance, and review status. **No unreadable values were invented; low-confidence OCR candidates were not converted into verified measurements.**

### Page 29 — Narrative composition references (printed page 9)

- **Section**: Section 3.0 "Challenges in Steel Slag Utilization as Road Making Aggregates"; footer "CSIR-Central Road Research Institute, New-Delhi: 110025".
- **Original text**: "These five oxides constitute around 95 % volume of oxide composition of steel slag thus responsible for major physical attributes of steel slag."
- **Extracted value**: 95 % (oxide volume)
- **Unit**: % volume (oxide)
- **Properties**: CaO, SiO2, FeO, MgO, Al2O3 are the major chemical constituents.
- **Confidence**: 0.85
- **Extraction method**: ocr_narrative
- **Review status**: PENDING_REVIEW (requires lab confirmation)

### Page 30 — Narrative volumetric expansion (printed page 10)

- **Section**: Section 3.1 "Volumetric Expansion".
- **Original text (basicity BOF)**: "...high basicity ratio i.e (CaO+ MgO)/(SiO2 + Al203) higher than 2.5." → value 2.5, dimensionless, confidence 0.8.
- **Original text (basicity EAF)**: "...low basicity ratio less than 2.0 does not exhibit any appreciable amount of volumetric expansion." → value 2.0, dimensionless, confidence 0.8.
- **Original text (short-term expansion)**: "...around 80-90 % volumetric expansion (short term expansion) happens due to presence of free lime." → value 80–90 %, range (not converted to a single measurement), confidence 0.75.
- **Original text (long-term expansion)**: "10-20% volumetric expansion (long term expansion) is attributed by the free MgO." → value 10–20 %, range, confidence 0.75.
- **Extraction method**: ocr_narrative
- **Review status**: PENDING_REVIEW (range values retained as ranges; not fabricated into point measurements)

### Page 47 — Parameter table (Table 4.2, printed page 26)

- **Table**: Table 4.2 "Parameters to check the efficacy of surface modification on treated Steel Slag Aggregates".
- **Columns**: Processed Steel Slag Aggregates Size in mm (10-20 / 20-40 / 40-50); Particulars; Test Method.
- **Row**: Contact Angle in ° (minimum), Test Method: Drop Shape Analyzer.
- **Values recovered by OCR x-coordinate alignment**:
  - 10-20 mm → 130 ° (confidence 0.70)
  - 20-40 mm → 130 ° (confidence 0.70)
  - 40-50 mm → 135 ° (confidence 0.70)
- **Ambiguity preserved**: a separate "Min. 125" value appears adjacent to the contact-angle row; column alignment could not be resolved with certainty from OCR alone, so this is flagged for review rather than assigned.
- **Additional narrative on page 47**:
  - Waterproofing compound dose: "0.5 to 1% waterproofing compound in the water" → value 0.5–1 %, confidence 0.90.
  - Water absorption after treatment: "almost negligible water absorption when kept in water bath for 24 hours" → qualitative, confidence 0.65 (no numeric value given).
- **Extraction method**: ocr_table / ocr_narrative
- **Review status**: PENDING_REVIEW (table column mapping requires human confirmation)

### Table extraction failure handling

Table extraction **failed** on the image-only page 47 (0 native tables). Per the RC4.2 rule ("If table extraction fails, preserve the source page and create a review task"), page 47 and its OCR text are preserved as evidence records (`evidence_type = TABLE_CELL`, `table_identifier = Table 4.2`) and every contact-angle observation is created in **PENDING_REVIEW** status awaiting human review. No contact-angle value is marked verified.

## 4. Conclusion

The steel-slag PDF enters CIRCUIT and passes ingestion integrity (checksum verified, job COMPLETED), but the deterministic pipeline alone produces **no verified, traceable information** from this image-only document. Phase 2 recovery manually curated **10 genuine candidates** from OCR of pages 29, 30, and 47 and persisted them through the complete evidence → material → observation chain (see Evidence Persistence Report), all in PENDING_REVIEW status awaiting human approval.
