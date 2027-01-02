import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    roc_auc_score,
)

from ml.src.preprocessing import (
    load_data,
    create_features,
    BASE_FEATURES,
    FEATURE_COLUMNS,
)


TRAIN_END = "2014-02-18 00:00:00"
VAL_END = "2014-02-20 00:00:00"

ADVANCED_FEATURES = [
    "lag_1",
    "lag_3",
    "lag_6",
    "diff_3",
    "diff_6",
    "rolling_median_1h",
    "rolling_mad_1h",
    "robust_z_1h",
    "rolling_median_3h",
    "rolling_mad_3h",
    "robust_z_3h",
    "rolling_mean_6h",
    "rolling_std_6h",
    "rolling_range_3h",
]


def create_advanced_features(df):
    data = df.copy()

    previous = data["value"].shift(1)

    # Previous observations
    data["lag_1"] = data["value"].shift(1)
    data["lag_3"] = data["value"].shift(3)
    data["lag_6"] = data["value"].shift(6)

    # Changes over different intervals
    data["diff_3"] = data["value"].diff(3)
    data["diff_6"] = data["value"].diff(6)

    # Robust statistics using previous observations only
    for window, suffix in [(12, "1h"), (36, "3h")]:
        median = previous.rolling(window).median()

        mad = previous.rolling(window).apply(
            lambda x: np.median(np.abs(x - np.median(x))),
            raw=True,
        )

        data[f"rolling_median_{suffix}"] = median
        data[f"rolling_mad_{suffix}"] = mad

        scale = (1.4826 * mad).replace(0, np.nan)

        data[f"robust_z_{suffix}"] = (
            data["value"] - median
        ) / scale

    # Longer-term context: 6 hours
    data["rolling_mean_6h"] = previous.rolling(72).mean()
    data["rolling_std_6h"] = previous.rolling(72).std()

    # Variation range over 3 hours
    data["rolling_range_3h"] = (
        previous.rolling(36).max()
        - previous.rolling(36).min()
    )

    return data.dropna(
        subset=ADVANCED_FEATURES
    ).reset_index(drop=True)


def evaluate_model(df, features, name):
    train = df[df["timestamp"] < TRAIN_END]
    validation = df[
        (df["timestamp"] >= TRAIN_END)
        & (df["timestamp"] < VAL_END)
    ]

    train = train[train["is_anomaly"] == 0]

    X_train = train[features]
    X_val = validation[features]
    y_val = validation["is_anomaly"]

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train)

    scores = -model.score_samples(X_val)

    precision, recall, thresholds = precision_recall_curve(
        y_val, scores
    )

    f1 = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-10)
    )

    best = np.argmax(f1)

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)
    print("Training samples:", len(train))
    print("Validation samples:", len(validation))
    print(f"ROC-AUC: {roc_auc_score(y_val, scores):.4f}")
    print(
        f"Average Precision: "
        f"{average_precision_score(y_val, scores):.4f}"
    )
    print(f"Best F1: {f1[best]:.4f}")
    print(f"Precision: {precision[best]:.4f}")
    print(f"Recall: {recall[best]:.4f}")
    print(f"Threshold: {thresholds[best]:.5f}")
    print(f"Alerts: {(scores >= thresholds[best]).sum()}")


def main():
    raw = load_data()

    # Existing features
    current = create_features(raw)

    # New advanced features
    advanced = create_advanced_features(raw)

    # Keep exactly the same timestamps for fair comparison
    df = current.merge(
        advanced[["timestamp"] + ADVANCED_FEATURES],
        on="timestamp",
        how="inner",
    )

    print("Common dataset shape:", df.shape)

    evaluate_model(df, BASE_FEATURES, "Baseline Features")
    evaluate_model(df, FEATURE_COLUMNS, "Current Behavioral Features")

    evaluate_model(
        df,
        FEATURE_COLUMNS + ADVANCED_FEATURES,
        "Advanced Behavioral Features",
    )


if __name__ == "__main__":
    main()
