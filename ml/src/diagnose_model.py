from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from ml.src.preprocessing import prepare_data, FEATURE_COLUMNS


TRAIN_END = "2014-02-18 00:00:00"
VAL_END = "2014-02-20 00:00:00"

OUTPUT_DIR = Path("ml/reports")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    df = prepare_data()

    train = df[df["timestamp"] < TRAIN_END]
    validation = df[
        (df["timestamp"] >= TRAIN_END)
        & (df["timestamp"] < VAL_END)
    ].copy()

    train_normal = train[train["is_anomaly"] == 0]

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(train_normal[FEATURE_COLUMNS])

    validation["anomaly_score"] = -model.score_samples(
        validation[FEATURE_COLUMNS]
    )

    validation["is_anomaly"] = validation["is_anomaly"].astype(int)

    # Plot 1: CPU utilization and ground-truth labels
    plt.figure(figsize=(14, 5))

    normal = validation[validation["is_anomaly"] == 0]
    anomalies = validation[validation["is_anomaly"] == 1]

    plt.plot(
        normal["timestamp"],
        normal["value"],
        label="Normal",
        linewidth=1,
    )

    plt.scatter(
        anomalies["timestamp"],
        anomalies["value"],
        color="red",
        label="Labeled Anomaly",
        s=12,
    )

    plt.title("CPU Utilization - Validation Period")
    plt.xlabel("Timestamp")
    plt.ylabel("CPU Utilization")
    plt.legend()
    plt.xticks(rotation=30)
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "validation_cpu_labels.png",
        dpi=150,
    )
    plt.close()

    # Plot 2: Isolation Forest anomaly scores
    plt.figure(figsize=(14, 5))

    plt.plot(
        validation["timestamp"],
        validation["anomaly_score"],
        label="Anomaly Score",
        linewidth=1,
    )

    plt.scatter(
        anomalies["timestamp"],
        anomalies["anomaly_score"],
        color="red",
        label="Labeled Anomaly",
        s=12,
    )

    plt.axhline(
        y=0.44548,
        color="orange",
        linestyle="--",
        label="Exploratory F1 Threshold",
    )

    plt.title("Isolation Forest Scores - Validation Period")
    plt.xlabel("Timestamp")
    plt.ylabel("Anomaly Score")
    plt.legend()
    plt.xticks(rotation=30)
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "validation_anomaly_scores.png",
        dpi=150,
    )
    plt.close()

    # Compare score distributions
    print("\nAnomaly score statistics:")
    print(
        validation.groupby("is_anomaly")["anomaly_score"]
        .describe()
        .round(4)
    )

    print("\nPlots saved:")
    print(OUTPUT_DIR / "validation_cpu_labels.png")
    print(OUTPUT_DIR / "validation_anomaly_scores.png")


if __name__ == "__main__":
    main()
