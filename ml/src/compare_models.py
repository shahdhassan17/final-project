import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
)

from ml.src.preprocessing import (
    prepare_data,
    BASE_FEATURES,
    FEATURE_COLUMNS,
)


TRAIN_END = "2014-02-18 00:00:00"
VAL_END = "2014-02-20 00:00:00"


def split_data(df):
    train_end = np.datetime64(TRAIN_END)
    val_end = np.datetime64(VAL_END)

    train = df[df["timestamp"] < train_end].copy()

    validation = df[
        (df["timestamp"] >= train_end)
        & (df["timestamp"] < val_end)
    ].copy()

    train_normal = train[train["is_anomaly"] == 0]

    return train_normal, validation


def evaluate_feature_set(train, validation, features, name):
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

    f1_values = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-10)
    )

    best_index = np.argmax(f1_values)
    best_threshold = thresholds[best_index]

    predictions = (scores >= best_threshold).astype(int)

    print("\n" + "=" * 55)
    print(f"Feature set: {name}")
    print("=" * 55)

    print(f"ROC-AUC: {roc_auc_score(y_val, scores):.4f}")
    print(f"Average Precision: {average_precision_score(y_val, scores):.4f}")
    print(f"Best validation threshold: {best_threshold:.5f}")
    print(f"Precision: {precision[best_index]:.4f}")
    print(f"Recall: {recall[best_index]:.4f}")
    print(f"F1-score: {f1_values[best_index]:.4f}")
    print(f"Number of alerts: {predictions.sum()}")

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_val, predictions))

    print("\nClassification Report:")
    print(classification_report(
        y_val,
        predictions,
        target_names=["Normal", "Anomaly"],
        zero_division=0,
    ))


def main():
    df = prepare_data()

    train, validation = split_data(df)

    print("Training normal samples:", len(train))
    print("Validation samples:", len(validation))
    print("\nValidation labels:")
    print(validation["is_anomaly"].value_counts())

    evaluate_feature_set(
        train, validation, BASE_FEATURES, "Baseline"
    )

    evaluate_feature_set(
        train, validation, FEATURE_COLUMNS, "New Behavioral Features"
    )


if __name__ == "__main__":
    main()
