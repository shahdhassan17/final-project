from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_recall_curve,
)

from ml.src.preprocessing import FEATURE_COLUMNS, prepare_data


TRAIN_END = pd.Timestamp("2014-02-18 00:00:00")
VAL_END = pd.Timestamp("2014-02-20 00:00:00")

MODEL_PATH = Path("ml/models/isolation_forest_tuned.joblib")


def split_data(df):
    train = df[df["timestamp"] < TRAIN_END].copy()

    validation = df[
        (df["timestamp"] >= TRAIN_END)
        & (df["timestamp"] < VAL_END)
    ].copy()

    if train.empty or validation.empty:
        raise ValueError("Training or validation data is empty.")

    if train["is_anomaly"].any():
        raise ValueError("Training data must contain normal samples only.")

    if validation["is_anomaly"].nunique() < 2:
        raise ValueError("Validation must contain both classes.")

    return train, validation


def tune_model():
    df = prepare_data()
    train, validation = split_data(df)

    X_train = train[FEATURE_COLUMNS]
    X_val = validation[FEATURE_COLUMNS]
    y_val = validation["is_anomaly"]

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train)

    # Higher scores mean more anomalous behavior.
    anomaly_scores = -model.score_samples(X_val)

    precision, recall, thresholds = precision_recall_curve(
        y_val,
        anomaly_scores,
    )

    f1_scores = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-10)
    )

    best_index = f1_scores.argmax()
    best_threshold = thresholds[best_index]

    predictions = (anomaly_scores >= best_threshold).astype(int)

    print("\nBest Validation Threshold:")
    print(f"Threshold: {best_threshold:.6f}")
    print(f"Precision: {precision[best_index]:.4f}")
    print(f"Recall:    {recall[best_index]:.4f}")
    print(f"F1-score:  {f1_scores[best_index]:.4f}")

    print("\nValidation Classification Report:")
    print(
        classification_report(
            y_val,
            predictions,
            target_names=["Normal", "Anomaly"],
            zero_division=0,
        )
    )

    print("Validation Confusion Matrix:")
    print(confusion_matrix(y_val, predictions, labels=[0, 1]))

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model": model,
            "threshold": float(best_threshold),
            "features": FEATURE_COLUMNS,
        },
        MODEL_PATH,
    )

    print(f"\nTuned model saved to: {MODEL_PATH}")


if __name__ == "__main__":
    tune_model()
