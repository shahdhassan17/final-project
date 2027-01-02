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

    columns = [
        "cpu_value",
        "cpu_diff",
        "rolling_mean_1h",
        "rolling_std_1h",
        "rolling_mean_3h",
        "rolling_std_3h",
        "rolling_mean_6h",
        "rolling_std_6h",
        "rolling_range_3h",
        "score",
        "is_anomaly",
        "above_threshold",
    ]

    periods = [
        (
            "Around score jump",
            "2014-02-18 23:30",
            "2014-02-19 01:30",
        ),
        (
            "Around labeled anomaly end",
            "2014-02-19 08:00",
            "2014-02-19 10:00",
        ),
    ]

    print(f"Q95 threshold: {threshold:.5f}")

    for name, start, end in periods:
        section = validation.loc[start:end, columns]

        print(f"\n{'=' * 100}")
        print(name)
        print("=" * 100)

        print(section.to_string(
            formatters={
                "cpu_value": "{:.2f}".format,
                "cpu_diff": "{:.2f}".format,
                "rolling_mean_1h": "{:.2f}".format,
                "rolling_std_1h": "{:.2f}".format,
                "rolling_mean_3h": "{:.2f}".format,
                "rolling_std_3h": "{:.2f}".format,
                "rolling_mean_6h": "{:.2f}".format,
                "rolling_std_6h": "{:.2f}".format,
                "rolling_range_3h": "{:.2f}".format,
                "score": "{:.5f}".format,
            }
        ))


if __name__ == "__main__":
    main()
