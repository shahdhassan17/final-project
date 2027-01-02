import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    precision_recall_curve,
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

    X_train = train[FEATURE_COLUMNS]
    X_val = validation[FEATURE_COLUMNS]
    y_val = validation["is_anomaly"]

    models = {
        "Isolation Forest": IsolationForest(
            n_estimators=300,
            contamination="auto",
            random_state=42,
            n_jobs=-1,
        ),

        "Local Outlier Factor": LocalOutlierFactor(
            n_neighbors=20,
            novelty=True,
            contamination="auto",
        ),

        "One-Class SVM": make_pipeline(
            StandardScaler(),
            OneClassSVM(
                kernel="rbf",
                gamma="scale",
                nu=0.05,
            ),
        ),
    }

    print("Training samples:", len(X_train))
    print("Validation samples:", len(X_val))

    for name, model in models.items():
        model.fit(X_train)

        if name == "Isolation Forest":
            scores = -model.score_samples(X_val)
        else:
            scores = -model.decision_function(X_val)

        precision, recall, thresholds = precision_recall_curve(
            y_val, scores
        )

        f1 = (
            2 * precision[:-1] * recall[:-1]
            / (precision[:-1] + recall[:-1] + 1e-10)
        )

        best = np.argmax(f1)

        print("\n" + "=" * 50)
        print(name)
        print("=" * 50)

        print(f"ROC-AUC: {roc_auc_score(y_val, scores):.4f}")
        print(
            f"Average Precision: "
            f"{average_precision_score(y_val, scores):.4f}"
        )
        print(f"Best validation F1: {f1[best]:.4f}")
        print(f"Precision: {precision[best]:.4f}")
        print(f"Recall: {recall[best]:.4f}")
        print(f"Threshold: {thresholds[best]:.5f}")
        print(
            f"Alerts: "
            f"{np.sum(scores >= thresholds[best])}"
        )


if __name__ == "__main__":
    main()
