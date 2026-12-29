# CIRCUIT — Phase 9 ML Dependency and Model Audit

**Milestone:** 9A — Step 1  
**Status:** Complete  
**Date:** 2026-12-28  
**Repository:** `/Users/shantanu/Circuit/`  
**Migration head:** `0032_exchange_policy`

---

## 1. Executive Summary

This audit examined the current CIRCUIT environment for ML/AI dependencies, installed packages, existing ML infrastructure, candidate models, and licensing. The goal was to determine what can be reused, what requires new dependencies, and what should be deferred before implementing Phase 9 predictive industrial intelligence.

**Key finding:** CIRCUIT has Phase 8C ML infrastructure (model registry, dataset versions, evaluation results) already implemented and reusable. However, none of the scientific ML libraries (pandas, scikit-learn, xgboost, etc.) are installed or declared in `requirements.txt`. Only NumPy is present (as a transitive dependency). No pretrained model weights are available locally. No model downloads or installations were performed during this audit.

---

## 2. Dependency Audit

### 2.1 Declared vs Installed vs Used

| Dependency | Declared in `requirements.txt` | Installed in `.venv` | In Docker image | In CI | Used by app code | Version | Reusable? | System libs | GPU req. |
|---|---|---|---|---|---|---|---|---|---|
| NumPy | No | Yes (2.5.5) | Yes (transitive) | Yes | Indirectly | 2.5.5 | YES | No | No |
| Pandas | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | No |
| scikit-learn | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No (build-essential for wheels) | No |
| XGBoost | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | Optional |
| LightGBM | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | Optional |
| PyTorch | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | Yes | Optional |
| Transformers | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | Optional |
| Sentence Transformers | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | Optional |
| PaddleOCR / PaddlePaddle | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | Yes | Optional |
| CatBoost | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | Optional |
| Prophet | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | No |
| Statsmodels | No | No | No | No | No | — | NEW_DEPENDENCY_REQUIRED | No | No |

### 2.2 Installed packages relevant to ML

| Package | Version | Notes |
|---|---|---|
| NumPy | 2.5.5 | Installed as transitive dependency; not in requirements.txt |
| ONNX Runtime | 1.32.0 | Installed; can run exported ONNX models |
| NetworkX | 3.7 | Installed; usable for graph-based similarity |
| SciPy | 1.18.1 | Installed as scikit-learn dependency |

### 2.3 Missing dependencies (not declared, not installed)

All of the following are absent from `requirements.txt` and not installed:
- pandas, scikit-learn, xgboost, lightgbm, catboost, prophet, statsmodels
- PyTorch, transformers, sentence-transformers
- PaddleOCR / PaddlePaddle

---

## 3. Existing ML Infrastructure (Reusable)

### 3.1 Phase 8C ML Registry (fully implemented)

**Tables:** `model_registry`, `dataset_versions`, `evaluation_results`

**Models:**
- `app/modules/policy/models/model_registry.py` — `ModelRegistry`
- `app/modules/policy/models/dataset_version.py` — `DatasetVersion`
- `app/modules/policy/models/evaluation_result.py` — `EvaluationResult`

**Repositories:**
- `ModelRegistryRepository`, `DatasetVersionRepository`, `EvaluationResultRepository`

**Services:**
- `ModelRegistryService` — CRUD, approval workflow, model/dataset/evaluation lifecycle

**API:** `/api/v1/policy/ml/*` (models, datasets, evaluations, embeddings, retrieval, RAG)

**Migration:** `0029_ml_registry`, `0030_ml_timestamps`

**Reuse strategy:** Phase 9 will reuse `model_registry`, `dataset_versions`, and `evaluation_results` tables without modification. New model types (e.g., `anomaly_detector`, `regressor`, `forecaster`, `ranker`) will need to be added to the `model_type` check constraint via a new migration.

### 3.2 Existing Material Analytics

**Module:** `app/modules/material_intelligence/`

- `MaterialIntelligenceService` — material profiles, observations, statistics
- `property_comparability.py` — unit normalisation, dimension compatibility, comparability assessment
- `property_validation.py` — property validation
- `suitability_service.py` — material suitability
- Repositories for profiles, observations, observation versions, aliases

**Data available:** 10 material profiles, 37 property observations, 13 material concepts, 0 material aliases/categories

### 3.3 Existing OCR / Document Pipeline

**Module:** `app/modules/ingestion/`

- Extractors, processors, workers, storage, validators
- Tesseract OCR (`pytesseract`), PyMuPDF, pdfplumber, python-docx, openpyxl
- No PaddleOCR installed

### 3.4 Existing Embedding Infrastructure

- `EmbeddingService` — chunking, JSONB vector storage, SQL cosine similarity
- `DEFAULT_EMBEDDING_DIM = 384` (all-MiniLM-L6-v2)
- `PolicyEmbedding` model, `RetrievalService` (hybrid full-text + semantic)
- No sentence-transformers or transformers installed; no pretrained weights available

### 3.5 Background Job Infrastructure

- `QueuedJob` model, `JobQueueService`, `worker.py`
- Redis-backed job queue
- Reusable for expensive ML training/inference tasks

### 3.6 Evaluation Utilities

- `EvaluationResult` model with JSONB `metrics`
- ModelRegistryService approval workflow
- No dedicated ML evaluation framework (no scikit-learn metrics integration yet)

---

## 4. Available Pretrained Weights

**None.** No pretrained model weights are stored locally, no model artifacts are checked into the repository, and no model downloads were performed during this audit.

| Candidate | HF URL | Status | Weights available? | Classification |
|---|---|---|---|---|
| PP-OCRv5_server_det | — | Not evaluated | No | DEFERRED |
| PP-OCRv5_server_rec | — | Not evaluated | No | DEFERRED |
| PaddleOCR-VL 1.6 | — | Not evaluated | No | DEFERRED |
| LayoutLMv3 | — | Research only, non-commercial | No | RESEARCH_ONLY |
| MatSciBERT | — | Not evaluated | No | TRAINING_DATA_REQUIRED |
| DistilBERT | — | Not evaluated | No | TRAINING_DATA_REQUIRED |
| BGE-small-en-v1.5 | — | Not evaluated | No | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| BGE-base-en-v1.5 | — | Not evaluated | No | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| all-MiniLM-L6-v2 | — | Referenced (dim=384) but not installed | No | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| Qwen3 embedding | — | Not evaluated | No | DEFERRED |

---

## 5. Model Licence Assessment

No pretrained models were downloaded or inspected. Licence verification is pending for all candidates.

| Candidate | HF URL | Model card licence | Repo licence | Commercial use | Redistribution | Attribution | Share-alike | Deployment implications |
|---|---|---|---|---|---|---|---|---|
| PP-OCRv5_server_det | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Cannot deploy until verified |
| PP-OCRv5_server_rec | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Cannot deploy until verified |
| PaddleOCR-VL 1.6 | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Cannot deploy until verified |
| LayoutLMv3 | — | Non-commercial (research) | Non-commercial | NO | Restricted | Required | Yes | EXCLUDED from commercial product |
| MatSciBERT | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Requires fine-tuning data |
| DistilBERT | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Requires fine-tuning data |
| BGE-small-en-v1.5 | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Requires licence check |
| BGE-base-en-v1.5 | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Requires licence check |
| all-MiniLM-L6-v2 | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Requires licence check |
| Qwen3 embedding | — | Not checked | Not checked | Unknown | Unknown | Unknown | Unknown | Requires licence check |

**Note:** A permissive Python package licence (e.g., MIT for scikit-learn) does NOT imply the same licence for pretrained model weights hosted on Hugging Face. Each model card and repository LICENSE must be checked independently.

---

## 6. Compatibility Issues

| Issue | Description | Resolution |
|---|---|---|
| NumPy not in requirements.txt | NumPy 2.5.5 is installed as a transitive dependency but not declared | Add to `requirements.txt` |
| Pandas not installed | Required for data preparation and feature engineering | Add to `requirements.txt` |
| scikit-learn not installed | Required for classical ML (Isolation Forest, LOF, Random Forest, etc.) | Add to `requirements.txt` |
| model_type check constraint | Current constraint only allows `embedding,classifier,ner,reranker,extraction,other` | New migration to add `anomaly_detector,regressor,forecaster,ranker` |
| No GPU detected | CPU-only environment | Prefer CPU inference; optional GPU where justified |
| No pretrained weights | No model artifacts available locally | Implement pipelines; defer models requiring weights |

---

## 7. GPU and CPU Requirements

| Component | CPU | GPU | Notes |
|---|---|---|---|
| NumPy operations | ✓ | ✗ | Sufficient for anomaly detection (Robust Z-score) |
| scikit-learn classical ML | ✓ | ✗ | Isolation Forest, LOF, Random Forest run on CPU |
| XGBoost / LightGBM / CatBoost | ✓ | Optional | CPU sufficient for dataset sizes |
| PyTorch / Transformers | ✓ | Optional | Deferred; not needed for Phase 9 MVP |
| Prophets / Statsmodels | ✓ | ✗ | CPU-only statistical forecasting |
| Inference serving | ✓ | ✗ | Lazy loading, batch inference on CPU |

---

## 8. Recommended Reuse Strategy

| Component | Reuse approach |
|---|---|
| `model_registry` table | Reuse as-is; add new `model_type` values via migration |
| `dataset_versions` table | Reuse as-is; create Phase 9 dataset versions |
| `evaluation_results` table | Reuse as-is; store Phase 9 evaluation metrics |
| `ModelRegistryService` | Reuse for CRUD, approval, lifecycle |
| `EmbeddingService` | Reuse chunking/indexing patterns for material embeddings |
| Background job queue | Reuse for async training/inference |
| Audit logging | Reuse `record_audit_event` for model/prediction audit |
| RLS / tenant isolation | Extend existing RLS policies to new Phase 9 tables |
| Material intelligence service | Reuse observation retrieval for feature engineering |

---

## 9. Models Requiring Labelled Data

| Model | Task | Labelled data needed? | Status |
|---|---|---|---|
| Isolation Forest | Anomaly detection | No (unsupervised) | IMPLEMENT |
| Local Outlier Factor | Anomaly detection | No (unsupervised) | IMPLEMENT |
| Robust Z-score | Anomaly detection | No (statistical) | IMPLEMENT |
| Random Forest | Property prediction | Yes (regression targets) | TRAINING_DATA_REQUIRED |
| XGBoost | Property prediction | Yes (regression targets) | TRAINING_DATA_REQUIRED |
| LightGBM | Property prediction / ranking | Yes | TRAINING_DATA_REQUIRED |
| DistilBERT | Material classification | Yes (classified examples) | TRAINING_DATA_REQUIRED |
| MatSciBERT | Property extraction | Yes (annotated entities) | TRAINING_DATA_REQUIRED |
| Prophet | Demand forecasting | No (time-series) | DATA_INSUFFICIENT (no listings history) |
| ARIMA | Demand forecasting | No (time-series) | DATA_INSUFFICIENT (no listings history) |
| LSTM | Demand forecasting | Yes (sequences) | TRAINING_DATA_REQUIRED |
| LambdaMART | Match ranking | Yes (click/conversion data) | TRAINING_DATA_REQUIRED |

---

## 10. Models That Should Be Deferred

| Model | Reason | Defer to |
|---|---|---|
| LayoutLMv3 | Non-commercial licence | Never (research only) |
| PyTorch / Transformers / Sentence Transformers | No weights, no labelled data, GPU not available, maintenance overhead | Phase 9+ if justified |
| XGBoost / LightGBM / CatBoost | No labelled training data for property prediction | Phase 9B+ when data available |
| Prophet / ARIMA | No historical listing/transaction time series | Phase 9C+ when data available |
| MatSciBERT / DistilBERT | No labelled material classification data | Phase 9B+ when data available |
| LambdaMART | No matching/relevance training data | Phase 9E+ when data available |
| PaddleOCR / PaddlePaddle | No OCR improvement need; existing Tesseract sufficient | Deferred |
| PP-OCRv5 | No weights, licence not verified | Deferred |

---

## 11. Classification Summary

| Candidate | Classification |
|---|---|
| NumPy | EXISTING_AND_REUSABLE |
| Pandas | NEW_DEPENDENCY_REQUIRED |
| scikit-learn | NEW_DEPENDENCY_REQUIRED |
| XGBoost | NEW_DEPENDENCY_REQUIRED (deferred) |
| LightGBM | NEW_DEPENDENCY_REQUIRED (deferred) |
| PyTorch | NEW_DEPENDENCY_REQUIRED (deferred) |
| Transformers | NEW_DEPENDENCY_REQUIRED (deferred) |
| Sentence Transformers | NEW_DEPENDENCY_REQUIRED (deferred) |
| PaddleOCR / PaddlePaddle | NEW_DEPENDENCY_REQUIRED (deferred) |
| CatBoost | NEW_DEPENDENCY_REQUIRED (deferred) |
| Prophet | NEW_DEPENDENCY_REQUIRED (deferred) |
| Statsmodels | NEW_DEPENDENCY_REQUIRED (deferred) |
| ModelRegistry / DatasetVersion / EvaluationResult | EXISTING_AND_REUSABLE |
| EmbeddingService | EXISTING_AND_REUSABLE |
| Background job queue | EXISTING_AND_REUSABLE |
| LayoutLMv3 | RESEARCH_ONLY |
| PP-OCRv5_server_det | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| PP-OCRv5_server_rec | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| PaddleOCR-VL 1.6 | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| MatSciBERT | TRAINING_DATA_REQUIRED |
| DistilBERT | TRAINING_DATA_REQUIRED |
| BGE-small-en-v1.5 | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| BGE-base-en-v1.5 | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| all-MiniLM-L6-v2 | DEPENDENCY_AVAILABLE_WEIGHTS_REQUIRED |
| Qwen3 embedding | DEFERRED |

---

## 12. Immediate Next Steps

1. Add `pandas`, `scikit-learn` to `backend/requirements.txt`
2. Create migration to extend `model_registry.model_type` check constraint
3. Create Phase 9 data foundation module (`app/modules/ml_intelligence/`)
4. Implement dataset preparation and feature engineering pipelines
5. Implement anomaly detection (Isolation Forest, LOF, Robust Z-score) using available observation data
6. Defer property prediction, classification, forecasting, and ranking models pending labelled data
