---
name: evoops-ml-anomaly-detection
description: Build or evaluate EvoOps telemetry feature pipelines, anomaly detection models, statistical baselines, model serving, MLflow tracking, and anomaly quality metrics.
---

# EvoOps ML and Anomaly Detection

## Start with the data
- Inspect telemetry schema, sampling interval, missingness, label availability, units, and time alignment before choosing a model.
- Prevent leakage: features used at prediction time must be available at prediction time.
- Keep project/environment/service identity and timestamps explicit.
- Handle missing, delayed, duplicated, and irregular samples deliberately.
- Version feature definitions and preprocessing alongside model artifacts.

## Baselines first
- Implement and evaluate simple threshold and rolling-statistical baselines before claiming ML value.
- Compare Isolation Forest or another selected model against those baselines on the same time-based splits.
- Do not randomly shuffle time-series samples when that would leak temporal information.
- Use labels when available; if labels are unavailable, state that evaluation is proxy-based and avoid unsupported accuracy claims.
- Select thresholds using validation data, not the final test set.

## Feature and model discipline
- Keep feature extraction deterministic, testable, and separately versioned.
- Document units, windows, aggregation, scaling, and missing-value behavior.
- Avoid training-serving skew by sharing preprocessing code or testing parity.
- Track model version, dataset version, parameters, metrics, feature schema, and artifact URI in MLflow.
- Validate model input schema and output range in the serving API.
- Return anomaly score, decision threshold, model version, and relevant metadata; do not expose misleading certainty.

## Operational behavior
- Model failure must not stop core monitoring or silently suppress alerts.
- Provide a deterministic fallback detector.
- Bound inference latency and handle malformed telemetry.
- Monitor drift, score distributions, missing feature rates, and false-positive burden.
- Separate anomaly detection from root-cause diagnosis and from action authorization. An anomaly is evidence to investigate, not permission to change infrastructure.

## Required tests
- Unit-test feature calculations, windows, missing data, and timestamp boundaries.
- Test training/serving feature parity.
- Test model serialization/loading and malformed inputs.
- Evaluate false-positive and false-negative behavior where labels exist.
- Test fallback behavior when the model is unavailable.

## Completion report
Report dataset/time split, features, baseline comparison, evaluation limitations, model version, threshold selection, serving tests, and fallback behavior.
