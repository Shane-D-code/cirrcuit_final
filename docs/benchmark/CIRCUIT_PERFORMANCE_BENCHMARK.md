# CIRCUIT Performance Benchmark

**Phase:** 13 — Performance and Product Benchmarking  
**Status:** TARGETS DOCUMENTED — actual measurements NOT yet captured  
**Rule:** No performance results invented (Programme rule 24).

---

## 1. Benchmark environment (to be populated at measurement time)

| Item | Value |
|---|---|
| Hardware | — |
| CPU | — |
| RAM | — |
| Operating system | macOS (development) |
| Python version | 3.14 |
| Node version | 26.15.1 |
| PostgreSQL version | 18.7 |
| PostGIS version | 3.7.1 |
| Storage configuration | local filesystem (`DOCUMENT_STORAGE_PATH`) |
| Dataset size | — |
| Concurrent users | — |
| Test duration | — |
| Number of repetitions | — |

---

## 2. Provisional service-level targets

These are engineering targets, not claims of existing performance.

| Operation | Initial target |
|---|---:|
| Simple metadata GET | p95 under 500 ms |
| Authenticated search | p95 under 750 ms |
| Standard profile retrieval | p95 under 750 ms |
| Comparability calculation | p95 under 1 second |
| Suitability assessment | p95 under 2 seconds |
| Typical graph traversal | p95 under 1 second |
| Report generation | under 15 seconds for a typical report |
| UI navigation after API response | no avoidable blocking |
| Frontend production build | successful |

Document extraction is benchmarked by format, document size, page count and OCR requirements (no single arbitrary limit).

---

## 3. API operations to benchmark

- Login
- Document upload (by format/size)
- Document metadata
- Document library listing
- Extraction job creation
- Material search
- Profile retrieval
- Observation creation
- Comparability
- Statistics
- Suitability assessment
- Standards lookup
- Report generation
- Graph search
- Graph traversal

For each: median latency, p95, p99 (where sample sizes justify), error rate, throughput, resource consumption.

---

## 4. Load testing (to be performed)

- Concurrent logins
- Document uploads
- Job processing
- Observation creation
- Suitability assessments
- Report generation
- Graph traversal

Verify behaviour under failure and load. Do not claim supported user capacity without evidence.

---

## 5. Benchmark procedure (if a target is not met)

1. Reproduce the measurement.
2. Inspect the bottleneck (database queries, application processing).
3. Optimise safely (without weakening correctness or evidence requirements).
4. Re-run the benchmark.
5. Record before and after measurements.

---

## 6. Report location

`docs/benchmark/CIRCUIT_PERFORMANCE_BENCHMARK.md` — this file.

## 7. Current status

Reproducible benchmark commands and actual measurements do **not yet exist**. Benchmarking requires a dedicated run against a representative dataset on defined hardware. This is recorded as a gap (Phase 13, Gate F partial).
