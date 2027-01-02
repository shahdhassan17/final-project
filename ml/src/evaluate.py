import joblib
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from ml.src.preprocessing import FEATURE_COLUMNS, prepare_data
from ml.src.train import MODEL_PATH, chronological_split


def evaluate_model():
    df = prepare_data()
    _, test = chronological_split(df)

    model = joblib.load(MODEL_PATH)

    X_test = test[FEATURE_COLUMNS]
    y_true = test["is_anomaly"]

    # Isolation Forest returns -1 for anomalies and 1 for normal samples.
    predictions = model.predict(X_test)

    # Convert predictions to our label format: 1 = anomaly, 0 = normal.
    y_pred = (predictions == -1).astype(int)

    print("\nClassification Report:")
    print(
        classification_report(
            y_true,
            y_pred,
            target_names=["Normal", "Anomaly"],
            zero_division=0,
        )
    )

    print("Confusion Matrix:")
    print(confusion_matrix(y_true, y_pred, labels=[0, 1]))

    print("\nSummary:")
    print(f"Precision: {precision_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"Recall:    {recall_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"F1-score:  {f1_score(y_true, y_pred, zero_division=0):.4f}")


if __name__ == "__main__":
    evaluate_model()
