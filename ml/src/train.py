from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest

from ml.src.preprocessing import FEATURE_COLUMNS, prepare_data


DATA_CUTOFF = pd.Timestamp("2014-02-23 23:59:00")
MODEL_PATH = Path("ml/models/isolation_forest.joblib")


def chronological_split(df):
    """Split data chronologically into training and testing sets."""
    train = df[df["timestamp"] <= DATA_CUTOFF].copy()
    test = df[df["timestamp"] > DATA_CUTOFF].copy()

    if train.empty or test.empty:
        raise ValueError("Training or testing set is empty.")

    if test["is_anomaly"].sum() == 0:
        raise ValueError("Test set must contain anomaly samples.")

    return train, test


def train_model():
    """Train Isolation Forest using normal training samples only."""
    df = prepare_data()

    train, test = chronological_split(df)

    # Keep only normal samples for unsupervised training.
    normal_train = train[train["is_anomaly"] == 0]

    X_train = normal_train[FEATURE_COLUMNS]

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    print("Model training completed successfully!")
    print("---------------------------------------")
    print(f"Training records: {len(train)}")
    print(f"Normal training records: {len(normal_train)}")
    print(f"Training anomalies excluded: {train['is_anomaly'].sum()}")
    print(f"Testing records: {len(test)}")
    print(f"Testing anomalies: {test['is_anomaly'].sum()}")
    print(f"Model saved to: {MODEL_PATH}")

    return model, train, test


if __name__ == "__main__":
    train_model()
