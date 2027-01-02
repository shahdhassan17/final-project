import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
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

THRESHOLD = 0.45177
CONSECUTIVE_OPTIONS = [1, 2, 3]


def get_segments(values):
    """Return start and end indexes of consecutive True values."""
    values = np.asarray(values, dtype=bool)

    padded = np.r_[False, values, False]
    changes = np.diff(padded.astype(int))

    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0] - 1

    return list(zip(starts, ends))


def evaluate_strategy(
    y_true,
    predictions,
    timestamps,
    strategy_name,
    waiting_time,
):
    tn, fp, fn, tp = confusion_matrix(
        y_true, predictions, labels=[0, 1]
    ).ravel()

    precision = precision_score(
        y_true, predictions, zero_division=0
    )
    recall = recall_score(
        y_true, predictions, zero_division=0
    )
    f1 = f1_score(
        y_true, predictions, zero_division=0
    )

    anomaly_events = get_segments(y_true)
    alert_events = get_segments(predictions)

    matched_alerts = 0
    detected_anomalies = 0
    delays = []

    # Match each alert episode with ground-truth anomaly episodes.
    for alert_start, alert_end in alert_events:
        overlaps_anomaly = any(
            alert_start <= anomaly_end
            and alert_end >= anomaly_start
            for anomaly_start, anomaly_end in anomaly_events
        )

        if overlaps_anomaly:
            matched_alerts += 1

    # Calculate detection delay using the actual alert start.
    for anomaly_start, anomaly_end in anomaly_events:
        matching_alert_starts = [
            alert_start
            for alert_start, alert_end in alert_events
            if (
                alert_start <= anomaly_end
                and alert_end >= anomaly_start
            )
        ]

        if matching_alert_starts:
            detected_anomalies += 1

            first_alert = min(matching_alert_starts)

            delay_minutes = (
                timestamps.iloc[first_alert]
                - timestamps.iloc[anomaly_start]
            ).total_seconds() / 60

            delays.append(delay_minutes)

    event_precision = (
        matched_alerts / len(alert_events)
        if alert_events else 0
    )

    event_recall = (
        detected_anomalies / len(anomaly_events)
        if anomaly_events else 0
    )

    print(f"\n--- Strategy: {strategy_name} ---")
    print(f"Expected initial waiting time: {waiting_time}")

    print("\nPoint-level metrics:")
    print(f"Precision: {precision:.3f}")
    print(f"Recall:    {recall:.3f}")
    print(f"F1-score:  {f1:.3f}")
    print(f"TP: {tp} | FP: {fp} | TN: {tn} | FN: {fn}")

    print("\nAlert-level metrics:")
    print(f"Alert episodes: {len(alert_events)}")
    print(f"Matched alert episodes: {matched_alerts}")
    print(f"Anomaly episodes: {len(anomaly_events)}")
    print(f"Detected anomaly episodes: {detected_anomalies}")
    print(f"Event precision: {event_precision:.3f}")
    print(f"Event recall: {event_recall:.3f}")

    if delays:
        print(
            f"Average detection delay: "
            f"{np.mean(delays):.1f} minutes"
        )

        if np.mean(delays) < 0:
            print("The average alert occurred before the labeled anomaly.")
        elif np.mean(delays) == 0:
            print("The average alert started at the anomaly start.")
        else:
            print("The average alert occurred after the anomaly started.")


def main():
    raw = load_data()

    current = create_features(raw)
    advanced = create_advanced_features(raw)

    data = pd.merge(
        current,
        advanced[["timestamp"] + ADVANCED_FEATURES],
        on="timestamp",
        how="inner",
    ).sort_values("timestamp").reset_index(drop=True)

    train = data[data["timestamp"] < TRAIN_END].copy()

    validation = data[
        (data["timestamp"] >= TRAIN_END)
        & (data["timestamp"] < VAL_END)
    ].copy().reset_index(drop=True)

    # Train only on normal observations.
    train = train[train["is_anomaly"] == 0]

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(train[FEATURES])

    scores = -model.score_samples(validation[FEATURES])

    raw_predictions = scores >= THRESHOLD

    y_true = validation["is_anomaly"].to_numpy().astype(int)
    timestamps = validation["timestamp"]

    print("OBELISK - False Positive Reduction Experiment")
    print("=" * 60)
    print(f"Threshold: {THRESHOLD}")
    print(f"Training normal samples: {len(train)}")
    print(f"Validation samples: {len(validation)}")
    print(f"Actual anomalies: {int(y_true.sum())}")

    # Existing experiments: 1, 2, and 3 consecutive predictions.
    for required in CONSECUTIVE_OPTIONS:
        rolling_count = (
            pd.Series(raw_predictions)
            .rolling(window=required, min_periods=required)
            .sum()
        )

        predictions = rolling_count.ge(required).to_numpy()

        evaluate_strategy(
            y_true,
            predictions,
            timestamps,
            strategy_name=f"{required} consecutive",
            waiting_time=f"{(required - 1) * 5} minutes",
        )

    # New experiment: at least 3 anomalous readings in the last 5.
    voting_count = (
        pd.Series(raw_predictions)
        .rolling(window=5, min_periods=3)
        .sum()
    )

    voting_predictions = voting_count.ge(3).to_numpy()

    evaluate_strategy(
        y_true,
        voting_predictions,
        timestamps,
        strategy_name="3-of-5 voting",
        waiting_time="10 minutes for the earliest possible alert",
    )


if __name__ == "__main__":
    main()
