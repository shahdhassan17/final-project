import pandas as pd

from ml.src.alert_evaluation import (
    DATA_PATH,
    RECOVERY_OPTIONS,
    VALIDATION_START,
    build_features,
    build_incidents,
    evaluate,
    fit_model,
    load_data,
    score,
)

CALIBRATION_START = pd.Timestamp("2014-02-17 00:00:00")


def main():
    frame = build_features(load_data(DATA_PATH))
    train = frame[(frame.index < VALIDATION_START) & (frame["is_anomaly"] == 0)]
    fit_part = train[train.index < CALIBRATION_START]
    calibration = train[train.index >= CALIBRATION_START]
    validation = frame[frame.index >= VALIDATION_START]

    model = fit_model(fit_part)
    threshold = score(model, calibration).quantile(0.95)
    raw = score(model, validation) > threshold
    trigger = raw.astype(int).rolling(5, min_periods=1).sum() >= 3

    print(f"Threshold q95: {threshold:.4f}")
    for minutes in RECOVERY_OPTIONS:
        incidents = build_incidents(raw, trigger, minutes)
        evaluate(incidents, validation["is_anomaly"], minutes)


if __name__ == "__main__":
    main()
