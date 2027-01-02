
import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)

from ml.src.advanced_features import (
    ADVANCED_FEATURES,
    TRAIN_END,
    VAL_END,
    create_advanced_features,
    load_data,
)
from ml.src.preprocessing import FEATURE_COLUMNS, create_features
CONTEXT_FEATURES = [
    "rolling_mean_6h",
    "rolling_std_6h",
    "rolling_range_3h",
]

FEATURES = FEATURE_COLUMNS + CONTEXT_FEATURES


def evaluate_threshold(y_true, scores, threshold):
    predictions = (scores >= threshold).astype(int)

    precision = precision_score(
        y_true, predictions, zero_division=0
    )
    recall = recall_score(
        y_true, predictions, zero_division=0
    )
    f1 = f1_score(
        y_true, predictions, zero_division=0
    )

    tn, fp, fn, tp = confusion_matrix(
        y_true, predictions, labels=[0, 1]
    ).ravel()

    alerts = int(predictions.sum())

    print(f"\nThreshold: {threshold:.5f}")
    print(f"Precision: {precision:.3f}")
    print(f"Recall:    {recall:.3f}")
    print(f"F1-score:  {f1:.3f}")
    print(f"Alerts:    {alerts}")
    print(f"TP: {tp} | FP: {fp} | TN: {tn} | FN: {fn}")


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

    # Train only on normal observations
    train = train[train["is_anomaly"] == 0]

    X_train = train[FEATURES]
    X_val = validation[FEATURES]
    y_val = validation["is_anomaly"]

    print("Feature Set: Current + Long-term Context")
    print(f"Number of features: {len(FEATURES)}")
    print(f"Training normal samples: {len(X_train)}")
    print(f"Validation samples: {len(X_val)}")
    print(f"Validation anomalies: {int(y_val.sum())}")

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train)

    # Higher score means more anomalous
    scores = -model.score_samples(X_val)

    print("\nThreshold-independent metrics")
    print("=" * 55)
    print(f"ROC-AUC:          {roc_auc_score(y_val, scores):.4f}")
    print(
        f"Average Precision: "
        f"{average_precision_score(y_val, scores):.4f}"
    )

    precisions, recalls, thresholds = precision_recall_curve(
        y_val, scores
    )

    # Find the threshold with the best validation F1
    f1_values = (
        2 * precisions[:-1] * recalls[:-1]
        / (precisions[:-1] + recalls[:-1] + 1e-10)
    )

    best_index = int(np.argmax(f1_values))
    best_threshold = thresholds[best_index]

    print("\nBest F1 threshold on validation")
    print("=" * 55)
    evaluate_threshold(y_val, scores, best_threshold)

    # Find thresholds that meet minimum precision targets
    print("\nPrecision target comparison")
    print("=" * 55)

    for target in [0.40, 0.50, 0.60]:
        eligible = np.where(precisions[:-1] >= target)[0]

        if len(eligible) == 0:
            print(f"\nNo threshold reaches precision {target:.0%}")
            continue

        # Choose the eligible threshold with highest recall
        best = eligible[np.argmax(recalls[eligible])]

        print(f"\nTarget minimum precision: {target:.0%}")
        evaluate_threshold(y_val, scores, thresholds[best])


if __name__ == "__main__":
    main()
