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

    validation = frame[frame.index >= VALIDATION_START].copy()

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

    groups = {
        "Calibration Normal": calibration,
        **{
            name: group
            for name, group in validation.groupby("period", sort=False)
        },
    }

    for feature in FEATURES:
        print(f"\n{'=' * 70}")
        print(feature)
        print("=" * 70)

        for name, group in groups.items():
            values = group[feature]

            print(
                f"{name:25} "
                f"Mean={values.mean():9.4f} "
                f"Std={values.std():8.4f} "
                f"Median={values.median():9.4f} "
                f"Q95={values.quantile(0.95):9.4f}"
            )


if __name__ == "__main__":
    main()
