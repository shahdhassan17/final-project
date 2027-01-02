import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from ml.src.alert_evaluation import (
    DATA_PATH,
    VALIDATION_START,
    build_features,
    fit_model,
    load_data,
    score,
)

CALIBRATION_START = pd.Timestamp("2014-02-17 00:00:00")
CONTAMINATION_QUANTILE = 0.95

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

EXPERIMENTS = {
    "A - Full Features": FEATURES,
    "B - Without Rolling Means": [
        f for f in FEATURES
        if f not in [
            "rolling_mean_1h",
            "rolling_mean_3h",
            "rolling_mean_6h",
        ]
    ],
    "C - Without Rolling Std": [
        f for f in FEATURES
        if f not in [
            "rolling_std_1h",
            "rolling_std_3h",
            "rolling_std_6h",
        ]
    ],
    "D - Without Rolling Range": [
        f for f in FEATURES
        if f != "rolling_range_3h"
    ],
}


def main():
    frame = build_features(load_data(DATA_PATH))

    train = frame[
        (frame.index < VALIDATION_START)
        & (frame["is_anomaly"] == 0)
    ]

    fit_part = train[train.index < CALIBRATION_START]
    calibration = train[train.index >= CALIBRATION_START]
    validation = frame[frame.index >= VALIDATION_START]

    y_true = validation["is_anomaly"].astype(int)
    results = []

    for name, features in EXPERIMENTS.items():
        print(f"\n{'=' * 65}")
        print(name)
        print(f"Number of features: {len(features)}")

        model = fit_model(fit_part, features)

        calibration_scores = score(model, calibration, features)
        validation_scores = score(model, validation, features)

        threshold = calibration_scores.quantile(
            CONTAMINATION_QUANTILE
        )

        predictions = (validation_scores > threshold).astype(int)

        result = {
            "Experiment": name,
            "Features": len(features),
            "Threshold": threshold,
            "ROC-AUC": roc_auc_score(y_true, validation_scores),
            "Average Precision": average_precision_score(
                y_true, validation_scores
            ),
            "Precision": precision_score(
                y_true, predictions, zero_division=0
            ),
            "Recall": recall_score(
                y_true, predictions, zero_division=0
            ),
            "F1": f1_score(
                y_true, predictions, zero_division=0
            ),
            "Alerts": int(predictions.sum()),
            "Calibration Exceedances": int(
                (calibration_scores > threshold).sum()
            ),
        }

        results.append(result)

        print(f"Threshold: {threshold:.5f}")
        print(f"ROC-AUC: {result['ROC-AUC']:.4f}")
        print(f"Average Precision: {result['Average Precision']:.4f}")
        print(f"Precision: {result['Precision']:.4f}")
        print(f"Recall: {result['Recall']:.4f}")
        print(f"F1: {result['F1']:.4f}")
        print(f"Alerts: {result['Alerts']}")

    results_df = pd.DataFrame(results)

    print("\n\nFINAL COMPARISON")
    print("=" * 100)
    print(
        results_df.to_string(
            index=False,
            formatters={
                "Threshold": "{:.5f}".format,
                "ROC-AUC": "{:.4f}".format,
                "Average Precision": "{:.4f}".format,
                "Precision": "{:.4f}".format,
                "Recall": "{:.4f}".format,
                "F1": "{:.4f}".format,
            },
        )
    )

    output_path = "ml/reports/feature_ablation_q95.csv"
    results_df.to_csv(output_path, index=False)
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    main()
