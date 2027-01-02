import matplotlib.pyplot as plt
import pandas as pd

from ml.src.alert_evaluation import (
    DATA_PATH,
    VALIDATION_START,
    build_features,
    fit_model,
    load_data,
    score,
)

CALIBRATION_START = pd.Timestamp("2014-02-17 00:00:00")


def main():
    frame = build_features(load_data(DATA_PATH))

    train = frame[
        (frame.index < VALIDATION_START)
        & (frame["is_anomaly"] == 0)
    ]

    fit_part = train[train.index < CALIBRATION_START]
    calibration = train[train.index >= CALIBRATION_START]

    model = fit_model(fit_part)

    calibration_scores = score(model, calibration)
    validation = frame[frame.index >= VALIDATION_START].copy()
    validation["score"] = score(model, validation)

    threshold = calibration_scores.quantile(0.95)

    anomaly_times = validation.index[
        validation["is_anomaly"] == 1
    ]

    anomaly_start = anomaly_times.min()
    anomaly_end = anomaly_times.max()

    fig, axes = plt.subplots(
        2, 1, figsize=(15, 9), sharex=True
    )

    axes[0].plot(
        frame.index,
        frame["cpu_value"],
        label="CPU utilization",
        linewidth=1,
    )
    axes[0].axvspan(
        anomaly_start,
        anomaly_end,
        alpha=0.2,
        color="red",
        label="Labeled anomaly",
    )
    axes[0].axvline(
        VALIDATION_START,
        linestyle="--",
        label="Validation start",
    )
    axes[0].set_title("CPU Utilization Over Time")
    axes[0].set_ylabel("CPU value")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].plot(
        validation.index,
        validation["score"],
        label="Anomaly score",
        linewidth=1,
    )
    axes[1].axhline(
        threshold,
        linestyle="--",
        color="red",
        label=f"Q95 threshold = {threshold:.4f}",
    )
    axes[1].axvspan(
        anomaly_start,
        anomaly_end,
        alpha=0.2,
        color="red",
        label="Labeled anomaly",
    )
    axes[1].set_title("Validation Anomaly Scores")
    axes[1].set_ylabel("Anomaly score")
    axes[1].set_xlabel("Timestamp")
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        "ml/reports/temporal_diagnostics.png",
        dpi=150,
    )
    print("Saved: ml/reports/temporal_diagnostics.png")
    plt.show()


if __name__ == "__main__":
    main()
