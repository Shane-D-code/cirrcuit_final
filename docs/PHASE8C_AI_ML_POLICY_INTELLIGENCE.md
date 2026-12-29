# CIRCUIT — Phase 8 Milestone 8C: AI/ML Policy Intelligence

**Milestone:** AI/ML Policy Intelligence  
**Status:** COMPLETE  
**Migration head:** `0030_ml_timestamps`  
**Backend tests:** 524 passed, 3 skipped (including 12 new 8C tests)  
**Frontend tests:** 55 passed  
**Lint/typecheck/build:** green (ruff check, ruff format, tsc, ESLint, Vite build)

---

## 1. Overview

Milestone 8C introduces AI/ML capabilities that improve regulatory discovery,
retrieval, document understanding and explanation. AI augments the
deterministic Policy Engine from 8B, never replaces it.

pgvector is not available in the deployment, so retrieval uses PostgreSQL
full-text search (tsvector/ts_rank) plus SQL cosine similarity over stored
JSONB embeddings as a semantic fallback. Full-text + metadata search is always
available; vector search is never a dependency for compliance evaluation.

---

## 2. New database tables

| Migration | Tables |
|-----------|--------|
| `0029_ml_registry` | `model_registry`, `dataset_versions`, `evaluation_results`, `policy_embeddings`, `retrieval_queries` |
| `0030_ml_timestamps` | Adds `updated_at` to `evaluation_results` and `retrieval_queries` |

All tenant-owned tables carry `organisation_id`; RLS enabled as defence in depth.

---

## 3. New backend modules

### `app/modules/policy/models/`

- **ModelRegistry** — tracked ML model with name, version, type, artefact hash,
  deployment and approval status, known limitations.
- **DatasetVersion** — versioned labelled dataset for training/evaluation.
- **EvaluationResult** — repeatable evaluation metrics (recall@K, MRR, citation
  correctness, hallucination rate, unsupported-claim rate, etc.).
- **PolicyEmbedding** — stored clause-level embedding (JSONB vector) for
  semantic retrieval fallback.
- **RetrievalQuery** — search history for retrieval quality monitoring.

### `app/modules/policy/services/`

- **ModelRegistryService** — model/dataset/evaluation CRUD, approval workflow.
- **EmbeddingService** — clause-level chunking, embedding generation,
  incremental indexing, re-indexing, index consistency checks.
- **RetrievalService** — hybrid retrieval (full-text + semantic + metadata
  filtering), RAG query recording.

### `app/modules/policy/repositories/`

Repositories for ModelRegistry, DatasetVersion, EvaluationResult,
PolicyEmbedding, RetrievalQuery.

### `app/modules/policy/schemas/`

Pydantic v2 schemas for all 8C models plus RAG request/response.

### `app/api/v1/endpoints/policy/ml/`

- **models** — register, list, get, update, approve/deprecate/retire
- **datasets** — create, list
- **evaluations** — create, list, approve/deprecate/retire
- **embeddings/index** — index embeddings for a clause
- **retrieve** — hybrid retrieval over verified regulatory content
- **rag** — regulatory question-answering with citations
- **retrieval-queries** — search history

---

## 4. Retrieval architecture

### Full-text search (always available)

Uses PostgreSQL `to_tsvector('english', clause_text)` and
`plainto_tsquery('english', query)` with `ts_rank` for ranking. Supports
metadata filtering by jurisdiction, document type, authority, effective date.

### Semantic search (fallback, no pgvector)

Computes cosine similarity in Python over stored JSONB embeddings. Returns
empty list when no embeddings exist — never fails.

### Hybrid search

Merges full-text and semantic results, de-duplicates by clause ID, re-ranks by
score. Full-text is always available; semantic results are appended when an
embedding model is provided.

---

## 5. AI safeguards

- Tenant permissions enforced before retrieval; cross-tenant lookups return 404.
- Citations validated against verified clauses (`policy_clauses` table).
- AI suggestions are reviewable candidates, never authoritative compliance
- decisions.
- Clearly distinguishes source-derived facts from generated explanations.
- States when available sources are insufficient.

---

## 6. Model registry

Tracks model name, version, type (embedding/classifier/ner/reranker/extraction/
other), dataset version, evaluation config/metrics, artefact hash/path,
deployment status, approval status, known limitations.

Evaluation results track: recall@K, MRR, citation correctness, retrieval
relevance, version accuracy, latency, human correction rate, hallucination
rate, unsupported-claim rate.

Fine-tuning is conditional on: adequate reviewed data, clear task definition,
dataset quality, legal permission, evaluation baseline, measurable improvement.
No foundation model trained from scratch.

---

## 7. New API endpoints

All under `/api/v1/policy/ml/`, organisation-scoped:

- `POST/GET /models` — model registry CRUD
- `GET/PATCH /models/{id}` — model get/update
- `POST /models/{id}/approve` — approve/deprecate/retire (ADMIN/ANALYST)
- `POST/GET /datasets` — dataset version CRUD
- `POST/GET /evaluations` — evaluation result CRUD
- `POST /evaluations/{id}/approve` — approve evaluation (ADMIN/ANALYST)
- `POST /embeddings/index` — index clause embeddings
- `POST /retrieve` — hybrid retrieval
- `POST /rag` — regulatory RAG assistant with citations
- `GET /retrieval-queries` — search history

---

## 8. Frontend

Basic frontend pages for retrieval and RAG to be added. The API is fully
functional and tested.

---

## 9. Test results

- Backend: 524 passed, 3 skipped (512 pre-existing + 12 new 8C tests)
- Frontend: 55 passed
- Phase 1–7 regressions: preserved
- Lint: ruff check + ruff format green
- Typecheck: tsc green
- Build: Vite build green

---

## 10. Known limitations

- pgvector not installed; semantic search uses in-memory cosine similarity
  over stored embeddings (bounded result set).
- Frontend pages for retrieval/RAG/model registry not yet implemented.
- Real regulator documents not yet seeded (ingestion path ready from 8A).
- No embedding model is actually invoked; embeddings are stored but generation
  is caller-provided.

---

## 11. Next step

Awaiting explicit approval to begin **Milestone 8D** — Regulatory Change
Intelligence (source monitoring, version comparison, impact analysis,
reassessment triggers).
