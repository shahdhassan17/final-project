import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    precision_recall_curve,
    confusion_matrix,
    roc_auc_score,
    average_precision_score,
)

from ml.src.preprocessing import prepare_data, FEATURE_COLUMNS


TRAIN_END = "2014-02-18 00:00:00"
VAL_END = "2014-02-20 00:00:00"


def main():
    df = prepare_data()

    train = df[df["timestamp"] < TRAIN_END]
    validation = df[
        (df["timestamp"] >= TRAIN_END)
        & (df["timestamp"] < VAL_END)
    ]

    train = train[train["is_anomaly"] == 0]

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(train[FEATURE_COLUMNS])

    y_true = validation["is_anomaly"].to_numpy()
    scores = -model.score_samples(validation[FEATURE_COLUMNS])

    precision, recall, thresholds = precision_recall_curve(
        y_true, scores
    )

    print("ROC-AUC:", round(roc_auc_score(y_true, scores), 4))
    print("Average Precision:", round(
        average_precision_score(y_true, scores), 4
    ))

    print("\nThreshold operating points")
    print("-" * 75)

    for target_precision in [0.40, 0.50, 0.60, 0.70]:
        candidates = np.where(
            precision[:-1] >= target_precision
        )[0]

        if len(candidates) == 0:
            print(f"No threshold achieves precision >= {target_precision}")
            continue

        # Among thresholds meeting the precision target,
        # choose the one with the highest recall.
        best = candidates[np.argmax(recall[candidates])]
        threshold = thresholds[best]

        predictions = (scores >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(
            y_true, predictions, labels=[0, 1]
        ).ravel()

        print(f"\nTarget precision: {target_precision:.0%}")
        print(f"Actual precision: {precision[best]:.3f}")
        print(f"Recall: {recall[best]:.3f}")
        print(f"Threshold: {threshold:.5f}")
        print(f"Alerts: {predictions.sum()}")
        print(f"TP={tp}, FP={fp}, TN={tn}, FN={fn}")


if __name__ == "__main__":
    main()
