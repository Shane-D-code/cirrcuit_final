# CIRCUIT RC3 — Real-World Dataset Register

**Status:** Compiled from actual searches of the Hugging Face dataset API and an inspection of available Kaggle access. **No datasets were downloaded** pending licence validation. No datasets were fabricated.
**Search date:** 2026-12-29 (retrieval date for all HF records below).
**Rule applied:** If Hugging Face or Kaggle does not provide a suitable dataset for a material category, the gap is reported; no fabricated dataset is substituted.

## B1 — Hugging Face dataset API search

Method: `https://huggingface.co/api/datasets?search=<term>&limit=30&full=true` (official dataset API), full payload inspected for each candidate. Search terms covered all required categories: fly ash, coal ash, bottom ash, FGD gypsum, combustion residues, steel slag, blast furnace slag, BOF slag, EAF slag, foundry sand, metallurgical residues, red mud, bauxite residue, mine tailings, mineral beneficiation residues, silica-rich residues, cement kiln dust, recycled concrete aggregates, C&D waste, recycled aggregate, industrial gypsum, calcium carbonate, phosphogypsum, industrial sludge, recycled plastic, polymer composition, waste classification, heavy metal, XRF, XRD, ICP-OES/ICP-MS, TCLP, leachability, particle size, moisture, density, emissions, waste generation, geochemistry, soil.

### Search outcome

| Search term | Result | Assessment |
|---|---|---|
| fly ash composition / fly ash | Matched "on-the-fly" ML tasks, not the material | No relevant industrial dataset |
| coal ash / bottom ash | Empty | No dataset |
| FGD gypsum / combustion residues | Empty | No dataset |
| steel slag / blast furnace slag / EAF slag / BOF slag | Empty | No dataset |
| foundry sand / metallurgical residues | Empty | No dataset |
| red mud / bauxite residue | Empty | No dataset |
| mine tailings | Empty | No dataset |
| mineral beneficiation residues | Empty | No dataset |
| cement kiln dust / recycled concrete aggregates / C&D waste / recycled aggregate | Empty | No dataset |
| phosphogypsum / industrial gypsum / calcium carbonate | Empty | No dataset |
| industrial sludge | Empty | No dataset |
| recycled plastic / plastic waste | Empty | No dataset |
| waste classification / polymer composition | Empty | No dataset |
| heavy metal | Music + remediation QA, not measurements | Not usable as composition data |
| XRF / XRD / ICP-OES / ICP-MS | Empty | No dataset |
| TCLP / leachability | One imagefolder dataset, no card, unclear content | Not usable without inspection |
| particle size / moisture / density / emissions | Empty | No dataset |
| geochemistry | Lunar samples (not industrial) + continental soil/sediment derived results | Not industrial waste; see register |
| construction demolition waste | Empty | No dataset |

**Conclusion:** The Hugging Face dataset API does not surface readily usable real-world industrial material-composition measurement datasets for any of the CIRCUIT material categories via the searches performed.

## B2 — Kaggle

Method: Official Kaggle API / dataset pages.
**Finding:** No Kaggle credentials are available on this machine (`~/.kaggle/kaggle.json` absent; no `KAGGLE_USERNAME`/`KAGGLE_KEY` environment variables). Per the rules, API tokens must never be printed, logged, or committed, and download restrictions/licences must not be circumvented. The Kaggle API therefore could not be queried and no Kaggle datasets were inspected or downloaded. This is a **missing-credential blocker**, not a data gap: Kaggle may host suitable industrial waste datasets, but they cannot be accessed or validated without authorised credentials.

## B3 — Dataset acceptance rules (classification)

| Class | Meaning | Use in CIRCUIT |
|---|---|---|
| A | Real industrial measurements with traceable source and methodology | Strong real-world model validation |
| B | Published scientific measurements with clear source and methodology | Sufficient for validation if well documented |
| C | Public secondary datasets with incomplete provenance | Exploratory testing only, explicit limitations |
| D | Synthetic or simulated datasets | Pipeline testing only; cannot establish real-world accuracy |
| E | Unusable or legally restricted | Must not enter the training pipeline |

Only A and sufficiently documented B datasets may support strong real-world model validation. C datasets may support exploratory testing with explicit limitations. D datasets may test pipelines. E datasets must not enter the training pipeline.

## Candidate datasets observed (Hugging Face)

All records below were observed via the public HF API/dataset pages. No downloads performed. Licence recorded as stated on the dataset page; commercial use/redistribution must be re-confirmed against the LICENSE file before any download.

| # | Dataset | HF repository ID | Direct URL | Publisher / author | Licence | Commercial use | Redistribution | Format | Record count | Material category | Geographic origin | Collection date | Measurement methods | Units | Target variables | Missing-value % | Known limitations | Class |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Slag Physical Plausibility Benchmark (SLPB-50) | `saurabh0962/slag-plausibility-eval` | https://huggingface.co/datasets/saurabh0962/slag-plausibility-eval | saurabh0962 | MIT | Yes (permissive) | Yes | JSON (parquet) | 50 question pairs × 3 phrasings = 300 records | Slag chemistry (steel/metallurgy) | Not specified (US tag) | 2026 | Expert-generated LLM eval claims | Categorical / text | Physically plausible vs implausible slag-chemistry claims | Low (synthetic eval) | LLM evaluation benchmark, not real industrial measurements; 50 records only; not composition data | C/D |
| 2 | Censoring leakage in multi-survey geochemistry (derived results) | `shahoismael/censoring-leakage-geochemistry` | https://huggingface.co/datasets/shahoismael/censoring-leakage-geochemistry | shahoismael | CC BY 4.0 (derived results); code MIT | Yes (CC BY) | Yes (CC BY, attribution) | CSV | 11 config subsets; derived tables + 29k validation-fold rows | Soil/sediment geochemistry (not industrial waste) | US (NASGL), Australia (NGSA), Europe (GEMAS) | Source surveys vary | ICP/XRF-type elemental surveys (original providers) | mg/kg (varies by element) | Elemental concentrations (44 shared elements) | Variable (censoring up to ~99%) | **Raw measurements NOT redistributed**; only derived results tables on HF. Raw NASGL/NGSA/GEMAS must be obtained from original providers (USGS, Geoscience Australia, EuroGeoSurveys). Soil/sediment, not industrial waste. Detection-limit censoring present. | C |
| 3 | Lunar Sample Geochemistry (Astromat Synthesis) | `juliensimon/lunar-sample-geochemistry` | https://huggingface.co/datasets/juliensimon/lunar-sample-geochemistry | juliensimon | CC BY 4.0 | Yes | Yes | Parquet | 58,289 analyses / 14,379 samples | Lunar geology (not industrial) | Moon (Apollo, Luna, Chang'e 5) | Apollo-era to present | Major oxides, trace elements, REE from 980 publications | wt% / ppm | Oxide and trace-element concentrations | Low | Not industrial material; extraterrestrial samples; irrelevant to CIRCUIT waste exchange | E |
| 4 | Heavy Metal Contamination Remediation QA | `environment-nature-dataset/Heavy-Metal-Contamination-Remediation-Intervention-Counterfactual-QA-Dataset` | https://huggingface.co/datasets/environment-nature-dataset/Heavy-Metal-Contamination-Remediation-Intervention-Counterfactual-QA-Dataset | environment-nature-dataset | Not stated on card (inspect LICENSE) | Unconfirmed | Unconfirmed | JSONL | n<1K | Soil/water contamination remediation (QA) | Not specified | Not specified | Not measurements — hypothetical remediation scenarios | N/A | Contaminant risk/migration reasoning | Low | Question-answer / counterfactual reasoning dataset, not analytical measurements; not industrial waste composition | C |
| 5 | TCLP | `oeppt/tclp` | https://huggingface.co/datasets/oeppt/tclp | oeppt | No dataset card; licence unconfirmed | Unconfirmed | Unconfirmed | imagefolder | 121 rows | Unclear (images) | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | No dataset card; 121 images, 93.7 MB; content and provenance unclear; not verified as TCLP measurement data | E (pending inspection) |

## Gaps reported (no suitable dataset found)

The following material categories have **no candidate dataset** from Hugging Face (API search) and could not be checked on Kaggle (no credentials):

1. Fly ash composition / coal ash / bottom ash / FGD gypsum / combustion residues (power generation)
2. Steel slag / blast furnace slag / BOF slag / EAF slag / foundry sand / metallurgical residues (steel and metallurgy)
3. Red mud / bauxite residue / mine tailings / mineral beneficiation residues / silica-rich residues (mining and minerals)
4. Cement kiln dust / recycled concrete aggregates / C&D waste / recycled aggregate properties (cement and construction)
5. Phosphogypsum / industrial gypsum / calcium carbonate residues / industrial sludge (chemical and industrial processing)
6. Recycled plastic properties / polymer composition / waste classification (recycling)
7. XRF / XRD / ICP-OES / ICP-MS results / leachability / TCLP / particle size / moisture / density / emissions (environmental and analytical)

Per the acceptance rules, these gaps are **reported, not silently substituted with fabricated data**. Class-D synthetic fixtures may be used for pipeline testing only and must be labelled `SYNTHETIC_TEST_FIXTURE`; they cannot establish real-world model accuracy.

## B4 — Dataset processing pipeline (planned, not yet executed)

Each accepted dataset must pass through, in order:

1. Download and SHA-256 checksum verification (record checksum).
2. Licence validation (confirm commercial use and redistribution permitted; record licence text).
3. Schema inspection (column names, types, units).
4. Encoding and delimiter detection.
5. Missing-value analysis (percentage per column).
6. Unit normalisation (original and normalised units stored separately; never overwrite source values).
7. Material classification (map to CIRCUIT material category).
8. Provenance extraction (source URL, publisher, publication date, retrieval date, file hash, page references).
9. Duplicate detection.
10. Outlier analysis.
11. Train/validation/test split by source, plant, organisation, sample or time (avoid leakage).
12. Dataset version registration in the existing CIRCUIT dataset registry (single registry; no second competing ML registry).

A dataset card is created for each accepted dataset, preserving: source URL, licence, retrieval date, file hash, publisher, publication date, page references, measurement methods, units, target variables, missing-value percentage, known limitations.

## B5 — Integration with CIRCUIT (planned)

- Use the existing dataset registry, feature registry, model registry, dataset versioning, evaluation records and prediction records.
- Add a controlled, repeatable data-import workflow.
- Imported public datasets must not become commercial listings or verified supplier evidence.
- Public research data must not be represented as material available for purchase.
- No production customer data used for model training without explicit authorisation and legal/privacy controls.

## Dataset download manifest

| # | Dataset | HF repository ID | Licence | Download URL | SHA-256 (to be recorded) | Status |
|---|---|---|---|---|---|---|
| — | — | — | — | — | — | No datasets downloaded yet |

> The manifest is intentionally empty: no dataset has passed licence validation and been downloaded. Entries will be added only after a dataset is accepted (Class A or sufficiently documented B) and its licence permits download and redistribution.

## Dataset licence register

| # | Dataset | HF repository ID | Licence (as stated) | Commercial use permitted | Redistribution permitted | Attribution required | Copyleft | Verified against LICENSE file |
|---|---|---|---|---|---|---|---|---|
| 1 | Slag Physical Plausibility Benchmark | saurabh0962/slag-plausibility-eval | MIT | Yes | Yes | Yes | No | No — API/card only |
| 2 | Censoring leakage geochemistry (derived) | shahoismael/censoring-leakage-geochemistry | CC BY 4.0 | Yes | Yes | Yes | No | No — API/card only |
| 3 | Lunar Sample Geochemistry | juliensimon/lunar-sample-geochemistry | CC BY 4.0 | Yes | Yes | Yes | No | No — API/card only |
| 4 | Heavy Metal Contamination Remediation QA | environment-nature-dataset/... | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | No |
| 5 | TCLP | oeppt/tclp | Unconfirmed (no card) | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | No |

## Bottom line for RC3

- **Datasets found on Hugging Face:** 5 candidates observed.
- **Datasets accepted (Class A/B suitable for strong real-world validation):** 0.
- **Datasets suitable only for exploratory/pipeline testing (Class C):** 2 (slag-plausibility-eval; censoring-leakage-geochemistry derived results), with explicit limitations.
- **Datasets unsuitable / not industrial (Class E):** 1 (lunar geochemistry); 1 (TCLP, pending inspection).
- **Datasets rejected / restricted (Class E):** 0 explicitly rejected; licence-unconfirmed datasets must not be downloaded.
- **Kaggle:** Not assessable — no credentials (missing-credential blocker).
- **Real industrial measurement datasets for CIRCUIT material categories:** None found via the channels accessible in this environment. This is a material gap for Workstream E (ML validation using real data) and must be resolved before any model can be marked VALIDATED_FOR_EXPERIMENTAL_USE or higher on real industrial data.
