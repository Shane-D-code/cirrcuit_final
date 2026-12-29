# CIRCUIT — Production ML Evaluation Report

**Audit date:** 2026-12-28/29
**Status:** FAIL / BLOCKED for production evaluation — no real-world evaluation possible. Synthetic pipeline validation completed and reported honestly.

## Evaluation performed (synthetic only)

Command:
```bash
backend/.venv/bin/python backend/scripts/validate_ml.py \
  --output /private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/ml-validation.json
```
Output label: `validation_type: SYNTHETIC_OFFLINE_PIPELINE_VALIDATION_ONLY`.
`real_world_evaluation: BLOCKED: insufficient operational data (0 listings/orders/forecasts/models in dev DB as of audit)`.

### Forecasting (120 synthetic days, weekly sine + trend + N(0,2))

| Model | MAE | RMSE | MAPE % | WMAPE % | Bias |
|---|---|---|---|---|---|
| naive | 14.612 | 18.173 | 11.919 | 12.791 | -11.562 |
| linear_trend | 12.453 | 14.067 | 11.226 | 10.901 | 1.585 |
| seasonal_naive | 3.002 | 3.613 | 2.667 | 2.628 | -2.513 |
| Rolling backtest (30d window, 7d step, 12 windows) | avg MAE 16.781 | avg RMSE 20.925 | — | — | — |

Interpretation: seasonal_naive performs best on synthetically generated weekly seasonality (expected); does not establish superiority on real data. Naive backtest is baseline only.

### Anomaly detection (97 N(50,2) + 3 outliers: 95, 5, 88)

| Method | Anomalies | TP | FP | FN | Precision | Recall | F1 | FPR |
|---|---|---|---|---|---|---|---|---|
| robust_zscore (threshold 3.0) | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0.000 |
| isolation_forest | 1 | 1 | 0 | 2 | 1.000 | 0.333 | 0.500 | 0.000 |
| lof | 8 | 3 | 5 | 0 | 0.375 | 1.000 | 0.545 | 0.0515 |

IsolationForest only flagged 1 of 3 injected outliers due to its contamination formula (min 0.1, min 0.01, 1/n => 0.01 for n=100); LOF produced false positives. Production anomaly thresholds require tuning on real data and human review; no automatic consequential actions were verified.

### Property prediction (80 synthetic rows, metadata features)

| Model | MAE | RMSE | R² |
|---|---|---|---|
| random_forest | 1.389 | 1.761 | 0.7423 |
| mean baseline | 3.815 | — | — |

Feature importance: `confidence_score` 1.0, all other metadata flags 0.0. **Critical caveat:** synthetic target was generated as `40 + 25*confidence + noise`, so this only proves the training/evaluation path runs; it is not scientific property prediction. Real property prediction must use material composition/process features and verified lab observations. `predict_property` currently returns historical mean ± std, not a trained model prediction.

### Predictive matching (15 synthetic candidates: 11 eligible, 4 ineligible)

| Check | Result |
|---|---|
| Deterministic eligibility preserved | true |
| ML overrides eligibility | false |
| ML ranking applied when eligible >= 10 | true |
| ML scores present | true |
| Ranking changed by ML in synthetic ordering | false |

ML scoring is a fixed heuristic, not a trained LambdaMART model; ranking didn't change for the chosen synthetic ordering.

## Real-world evaluation status: BLOCKED

- Dev DB has 0 supply/demand listings, 0 orders, 0 forecasts, 0 models, 0 evaluations; 10 profiles / 37 observations only.
- No labels/relevance data, no holdout periods, no production-like data volume.
- No statistical significance/confidence intervals possible.

## Conclusion

Synthetic validation confirms implemented code paths run and some baseline behavior is sane, but production ML evaluation is **NOT DONE**. Do not represent synthetic metrics as real-world model performance or production approval evidence.
