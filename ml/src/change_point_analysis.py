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

    threshold = score(model, calibration).quantile(0.95)
    validation["score"] = score(model, validation)
    validation["above_threshold"] = (
        validation["score"] > threshold
    )

    validation["hour"] = validation.index.floor("1h")

    hourly = validation.groupby("hour").agg(
        cpu_mean=("cpu_value", "mean"),
        cpu_std=("cpu_value", "std"),
        score_mean=("score", "mean"),
        score_median=("score", "median"),
        above_threshold_pct=("above_threshold", "mean"),
        anomaly_points=("is_anomaly", "sum"),
        samples=("score", "size"),
    )

    hourly["above_threshold_pct"] *= 100

    print(f"Q95 Threshold: {threshold:.5f}")
    print("\nHOURLY BEHAVIOR")
    print("=" * 110)

    print(hourly.to_string(
        formatters={
            "cpu_mean": "{:.2f}".format,
            "cpu_std": "{:.2f}".format,
            "score_mean": "{:.4f}".format,
            "score_median": "{:.4f}".format,
            "above_threshold_pct": "{:.1f}%".format,
        }
    ))


if __name__ == "__main__":
    main()
