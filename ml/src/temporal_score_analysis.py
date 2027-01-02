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

    validation = frame[frame.index >= VALIDATION_START].copy()

    model = fit_model(fit_part)

    calibration_scores = score(model, calibration)
    validation["score"] = score(model, validation)

    threshold = calibration_scores.quantile(0.95)

    anomaly_start = validation.index[
        validation["is_anomaly"] == 1
    ].min()

    anomaly_end = validation.index[
        validation["is_anomaly"] == 1
    ].max()

    validation["period"] = "Normal far from event"

    validation.loc[
        (validation.index >= anomaly_start - pd.Timedelta(hours=6))
        & (validation.index < anomaly_start),
        "period",
    ] = "Before anomaly"

    validation.loc[
        (validation.index > anomaly_end)
        & (validation.index <= anomaly_end + pd.Timedelta(hours=6)),
        "period",
    ] = "After anomaly"

    validation.loc[
        validation["is_anomaly"] == 1,
        "period",
    ] = "Actual anomaly"

    print(f"Calibration Q95 threshold: {threshold:.5f}")

    print("\nTEMPORAL SCORE ANALYSIS")
    print("=" * 75)

    for period, group in validation.groupby("period", sort=False):
        scores = group["score"]

        print(f"\n{period}")
        print("-" * 50)
        print(f"Samples: {len(group)}")
        print(f"Mean score: {scores.mean():.5f}")
        print(f"Median score: {scores.median():.5f}")
        print(f"Q95 score: {scores.quantile(0.95):.5f}")
        print(f"Above threshold: {(scores > threshold).sum()}")
        print(
            f"Above threshold %: "
            f"{(scores > threshold).mean() * 100:.2f}%"
        )


if __name__ == "__main__":
    main()
