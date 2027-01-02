
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score

from ml.src.advanced_features import (
    ADVANCED_FEATURES,
    TRAIN_END,
    VAL_END,
    create_advanced_features,
    load_data,
)
from ml.src.preprocessing import FEATURE_COLUMNS, create_features


LAG_FEATURES = [
    "lag_1", "lag_3", "lag_6", "diff_3", "diff_6"
]

ROBUST_FEATURES = [
    "rolling_median_1h",
    "rolling_mad_1h",
    "robust_z_1h",
    "rolling_median_3h",
    "rolling_mad_3h",
    "robust_z_3h",
]

CONTEXT_FEATURES = [
    "rolling_mean_6h",
    "rolling_std_6h",
    "rolling_range_3h",
]

FEATURE_GROUPS = {
    "Current": FEATURE_COLUMNS,
    "Long-term Context": CONTEXT_FEATURES,
    "Current + Long-term Context": FEATURE_COLUMNS + CONTEXT_FEATURES,
    "Lag and Differences": LAG_FEATURES,
    "Robust Statistics": ROBUST_FEATURES,
}


def main():
    raw = load_data()

    current = create_features(raw)
    advanced = create_advanced_features(raw)

    data = pd.merge(
        current,
        advanced[["timestamp"] + ADVANCED_FEATURES],
        on="timestamp",
        how="inner",
    )

    train = data[data["timestamp"] < TRAIN_END].copy()

    validation = data[
        (data["timestamp"] >= TRAIN_END)
        & (data["timestamp"] < VAL_END)
    ].copy()

    train = train[train["is_anomaly"] == 0]

    y_val = validation["is_anomaly"]

    print(f"Training normal samples: {len(train)}")
    print(f"Validation samples: {len(validation)}")
    print(f"Validation anomalies: {int(y_val.sum())}")
    print("\nFeature Ablation Results")
    print("=" * 65)

    for name, features in FEATURE_GROUPS.items():
        model = IsolationForest(
            n_estimators=300,
            contamination="auto",
            random_state=42,
            n_jobs=-1,
        )

        model.fit(train[features])

        scores = -model.score_samples(validation[features])

        roc_auc = roc_auc_score(y_val, scores)
        avg_precision = average_precision_score(y_val, scores)

        print(f"\n{name}")
        print(f"Features: {len(features)}")
        print(f"ROC-AUC: {roc_auc:.4f}")
        print(f"Average Precision: {avg_precision:.4f}")


if __name__ == "__main__":
    main()
