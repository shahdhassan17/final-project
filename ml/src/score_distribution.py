import pandas as pd

from ml.src.alert_evaluation import (
    DATA_PATH,
    VALIDATION_START,
    build_features,
    fit_model,
    load_data,
    score,
)

CALIBRATION_START = pd.Timestamp("2014-02-17 00:00:00")


def main():
    frame = build_features(load_data(DATA_PATH))

    train = frame[
        (frame.index < VALIDATION_START)
        & (frame["is_anomaly"] == 0)
    ]

    fit_part = train[train.index < CALIBRATION_START]
    calibration = train[train.index >= CALIBRATION_START]

    validation = frame[frame.index >= VALIDATION_START]

    model = fit_model(fit_part)

    train_scores = score(model, fit_part)
    calibration_scores = score(model, calibration)
    validation_scores = score(model, validation)

    threshold = calibration_scores.quantile(0.95)

    groups = {
        "Training Normal": train_scores,
        "Calibration Normal": calibration_scores,
        "Validation Normal": validation_scores[
            validation["is_anomaly"] == 0
        ],
        "Validation Anomaly": validation_scores[
            validation["is_anomaly"] == 1
        ],
    }

    print(f"Q95 Threshold: {threshold:.5f}")

    for name, values in groups.items():
        print(f"\n{name}")
        print("-" * 45)
        print(f"Samples: {len(values)}")
        print(f"Mean: {values.mean():.5f}")
        print(f"Median: {values.median():.5f}")
        print(f"Q90: {values.quantile(0.90):.5f}")
        print(f"Q95: {values.quantile(0.95):.5f}")
        print(f"Q99: {values.quantile(0.99):.5f}")
        print(f"Above threshold: {(values > threshold).sum()}")
        print(
            f"Above threshold %: "
            f"{(values > threshold).mean() * 100:.2f}%"
        )


if __name__ == "__main__":
    main()
