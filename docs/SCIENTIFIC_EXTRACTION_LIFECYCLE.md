# CIRCUIT Scientific Extraction Architecture

**Batch 02, Prompt 02 — Scientific Document Extraction Engine**

## 1. Overview

The scientific extraction engine transforms unstructured industrial documents into structured, traceable scientific information. It operates on documents that have been ingested through the CIRCUIT ingestion pipeline (Prompt 01) and produces evidence-backed extraction results suitable for downstream analysis.

## 2. Extraction Pipeline

The extraction pipeline processes documents through the following stages:

```
DOCUMENT_VALIDATION
    ↓
FORMAT_EXTRACTION
    ↓
TABLE_RECONSTRUCTION
    ↓
OCR_FALLBACK (scanned pages only)
    ↓
SEMANTIC_EXTRACTION
    ↓
UNIT_NORMALISATION
    ↓
EVIDENCE_VALIDATION
    ↓
QUALITY_GATE
    ↓
PERSIST_EXTRACTION
```

### Stage Descriptions

| Stage | Description |
|-------|-------------|
| Document Validation | Verify document signature, structure, size, and integrity |
| Format Extraction | Extract text, blocks, and tables using format-specific extractor (PDF/DOCX/XLSX/CSV) |
| Table Reconstruction | Reconstruct tables into structured row/column format |
| OCR Fallback | Apply Tesseract OCR to scanned/image-heavy pages |
| Semantic Extraction | Identify material candidates, chemical properties, quantities |
| Unit Normalisation | Convert units to canonical forms using controlled registry |
| Evidence Validation | Link measurements to provenance evidence records |
| Quality Gate | Assess extraction quality and flag anomalies |
| Persist Extraction | Store results as versioned extraction record |

## 3. Extractors

Each document format has a dedicated extractor implementing the common `DocumentExtractor` interface:

| Extractor | Format | Library |
|-----------|--------|---------|
| `PdfExtractor` | PDF | PyMuPDF |
| `DocxExtractor` | DOCX | python-docx |
| `XlsxExtractor` | XLSX | openpyxl |
| `CsvExtractor` | CSV | Python csv module |

Extractors produce an `ExtractedDocument` intermediate representation containing pages, tables, metadata, and format-specific information.

### OCR Fallback

For pages with insufficient native text (scanned documents), the `OcrExtractor` uses Tesseract OCR with image preprocessing (grayscale conversion). OCR is only applied to pages flagged as scanned, avoiding unnecessary processing.

## 4. Scientific Semantic Extraction

The `SemanticExtractor` identifies industrial material information from extracted text:

### Material Identification

Identifies candidate material names from a controlled vocabulary including:

- Fly ash, bottom ash, blast furnace slag, steel slag
- Red mud, silica fume, foundry sand, phosphogypsum
- Bagasse ash, rice husk ash, industrial wastewater
- Waste heat, recovered solvents, clinker, gypsum, lime

Unknown material names are extracted as candidates without scientific categorisation.

### Chemical Property Identification

Recognises chemical compounds and properties:

- SiO₂, Al₂O₃, Fe₂O₃, CaO, MgO, Na₂O, K₂O, SO₃, TiO₂
- LOI (Loss on Ignition), moisture, pH, density, particle size

Original property names are preserved; canonical mappings are stored separately.

### Quantity Extraction

Identifies quantity information including:

- Available quantity, daily/monthly/annual production
- Storage capacity, consumption rate, batch quantities
- Units: kg, tonnes, tonnes/day, tonnes/year, litres, m³, kWh, MWh, GJ

## 5. Unit Normalisation

The `UnitParser` normalises units using a controlled registry:

| Category | Units | Base Unit |
|----------|-------|-----------|
| Mass | mg, g, kg, tonne | g |
| Volume | mL, L, m³ | L |
| Temperature | °C, °F, K | — |
| Energy | kWh, MWh, GJ, MJ | MJ |
| Concentration | %, wt%, mass%, ppm, mg/L, g/L | % |
| Length | mm, μm, nm | mm |
| Density | kg/m³, g/cm³ | kg/m³ |

Original unit strings are preserved; canonical units and conversion factors are stored separately. Volume-to-mass conversion without known density is not performed.

## 6. Evidence and Provenance

Every extracted property is linked to evidence through `EvidenceRecord`:

| Field | Description |
|-------|-------------|
| `evidence_type` | TEXT, TABLE_CELL, OCR_TEXT, SPREADSHEET_CELL, CSV_FIELD |
| `page_number` | Page number where evidence was found |
| `table_identifier` | Table identifier (for table extractions) |
| `cell_reference` | Cell reference (for spreadsheet extractions) |
| `source_text` | Original text from which value was extracted |
| `extraction_method` | Method used (text, table, ocr, spreadsheet, csv) |
| `extraction_confidence` | Confidence score (0-1) |

Every property references at least one evidence record or is explicitly marked UNVERIFIED.

## 7. Quality Gate

The quality gate evaluates extraction results across multiple dimensions:

| Check | Description |
|-------|-------------|
| Extraction completed | Verifies extraction did not fail |
| Pages processed | Verifies all pages have extractable text |
| Tables reconstructed | Verifies table extraction completed |
| Materials identified | Verifies material candidates found |
| Properties have evidence | Verifies measurements link to evidence |
| Units valid | Verifies units can be normalised |
| Numeric values plausible | Checks for extreme outliers |
| OCR confidence | Verifies OCR pages have confidence scores |
| No contradictions | Detects conflicting measurements |

### Quality Outcomes

| Outcome | Description |
|---------|-------------|
| `PASS` | All checks passed, no findings |
| `PASS_WITH_WARNINGS` | Warnings found but no blocking issues |
| `NEEDS_REVIEW` | Findings requiring human review |
| `FAIL` | Fatal errors preventing use |

Findings include codes, severity, description, related evidence/property IDs, and whether they block downstream use.

### Scientific Integrity

- Extracted values are statements found in documents, not verified facts
- Unusual values are flagged, not rejected
- No values are silently corrected or averaged
- Ambiguous units are preserved, not inferred
- Contradictory values are preserved, not reconciled

## 8. Extraction Versioning

Each extraction run creates a new `ExtractionVersion`:

- Previous versions are never overwritten
- Only one version per document is active at a time
- Version comparison supports tracking changes between extractions
- Each version records pipeline version, extractor versions, OCR engine, configuration fingerprint, and trigger information

## 9. Database Models

| Table | Description |
|-------|-------------|
| `extraction_results` | One extraction run per document |
| `extracted_materials` | Material candidates identified |
| `extracted_properties` | Individual measurements/observations |
| `evidence_records` | Provenance evidence for properties |
| `extraction_versions` | Versioned extraction records |
| `quality_findings` | Quality gate findings |
| `job_stages` | Stage-level execution history |

All tables include `organisation_id` for tenant isolation.

## 10. API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ingestion/documents/{id}/extract` | POST | Start extraction |
| `/api/v1/ingestion/documents/{id}/reprocess` | POST | Request reprocessing |
| `/api/v1/ingestion/documents/{id}/extraction` | GET | Get latest extraction |
| `/api/v1/ingestion/documents/{id}/extraction/history` | GET | Get version history |
| `/api/v1/ingestion/documents/{id}/extraction/compare` | GET | Compare two versions |
| `/api/v1/ingestion/documents/{id}/materials` | GET | Get extracted materials |
| `/api/v1/ingestion/documents/{id}/properties` | GET | Get extracted properties |
| `/api/v1/ingestion/documents/{id}/evidence/{id}` | GET | Get evidence record |
| `/api/v1/ingestion/documents/{id}/quality-findings` | GET | Get quality findings |

## 11. Known Limitations

- Deterministic extraction only; no LLM-based semantic understanding
- No chemical validation beyond format/structure checks
- Quality gate uses fixed thresholds, not learned models
- No cross-document comparison or trend analysis
- Extraction is single-document; no batch processing
