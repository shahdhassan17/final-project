import pandas as pd

from ml.src.alert_evaluation import (
    DATA_PATH,
    VALIDATION_START,
    build_features,
    load_data,
)

CALIBRATION_START = pd.Timestamp("2014-02-17 00:00:00")

FEATURES = [
    "cpu_value",
    "cpu_diff",
    "deviation",
    "relative_deviation",
    "rolling_mean_1h",
    "rolling_std_1h",
    "rolling_mean_3h",
    "rolling_std_3h",
    "rolling_mean_6h",
    "rolling_std_6h",
    "rolling_range_3h",
]


def main():
    frame = build_features(load_data(DATA_PATH))

    calibration = frame[
        (frame.index >= CALIBRATION_START)
        & (frame.index < VALIDATION_START)
        & (frame["is_anomaly"] == 0)
    ]

    validation_normal = frame[
        (frame.index >= VALIDATION_START)
        & (frame["is_anomaly"] == 0)
    ]

    print("FEATURE DISTRIBUTION COMPARISON")
    print("=" * 90)

    for feature in FEATURES:
        cal = calibration[feature]
        val = validation_normal[feature]

        cal_mean = cal.mean()
        val_mean = val.mean()

        change = (
            ((val_mean - cal_mean) / abs(cal_mean)) * 100
            if cal_mean != 0
            else float("nan")
        )

        print(f"\n{feature}")
        print("-" * 60)
        print(f"Calibration mean: {cal_mean:.5f}")
        print(f"Validation mean:  {val_mean:.5f}")
        print(f"Calibration std:  {cal.std():.5f}")
        print(f"Validation std:   {val.std():.5f}")
        print(f"Mean change:      {change:.2f}%")
        print(f"Calibration Q95:  {cal.quantile(0.95):.5f}")
        print(f"Validation Q95:   {val.quantile(0.95):.5f}")


if __name__ == "__main__":
    main()
