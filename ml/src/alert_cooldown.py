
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
REQUIRED_CONSECUTIVE = 3

RECOVERY_MINUTES = 30
SAMPLE_INTERVAL_MINUTES = 5

RECOVERY_SAMPLES = (
    RECOVERY_MINUTES // SAMPLE_INTERVAL_MINUTES
)


def get_segments(values):
    """Return start and end indexes of consecutive True values."""
    values = np.asarray(values, dtype=bool)

    padded = np.r_[False, values, False]
    changes = np.diff(padded.astype(int))

    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0] - 1

    return list(zip(starts, ends))


def apply_incident_logic(trigger_predictions, raw_predictions):
    """
    Start an incident after the trigger condition is met.

    Keep it active until raw model predictions remain normal
    for RECOVERY_SAMPLES consecutive readings.
    """
    notification_indexes = []
    incidents = []

    incident_active = False
    incident_start = None
    last_trigger_index = None
    quiet_count = 0

    for index, triggered in enumerate(trigger_predictions):

        if triggered:
            if not incident_active:
                incident_active = True
                incident_start = index
                notification_indexes.append(index)

            last_trigger_index = index

        if incident_active:
            if raw_predictions[index]:
                # An anomalous raw prediction resets recovery.
                quiet_count = 0

            else:
                # Count consecutive normal raw predictions.
                quiet_count += 1

                if quiet_count >= RECOVERY_SAMPLES:
                    incidents.append({
                        "start": incident_start,
                        "last_trigger": last_trigger_index,
                        "recovered_at": index,
                        "status": "RESOLVED",
                    })

                    incident_active = False
                    incident_start = None
                    last_trigger_index = None
                    quiet_count = 0

    # Preserve an incident still active at the end of validation.
    if incident_active:
        incidents.append({
            "start": incident_start,
            "last_trigger": last_trigger_index,
            "recovered_at": None,
            "status": "STILL ACTIVE",
        })

    return notification_indexes, incidents


def evaluate_results(
    y_true,
    trigger_predictions,
    notification_indexes,
    incidents,
    timestamps,
):
    # Point-level metrics.
    tn, fp, fn, tp = confusion_matrix(
        y_true,
        trigger_predictions,
        labels=[0, 1],
    ).ravel()

    precision = precision_score(
        y_true,
        trigger_predictions,
        zero_division=0,
    )

    recall = recall_score(
        y_true,
        trigger_predictions,
        zero_division=0,
    )

    f1 = f1_score(
        y_true,
        trigger_predictions,
        zero_division=0,
    )

    # Ground-truth anomaly episodes.
    anomaly_events = get_segments(y_true)

    # Notification-level evaluation.
    total_notifications = len(notification_indexes)

    correct_notifications = sum(
        y_true[index] == 1
        for index in notification_indexes
    )

    false_notifications = (
        total_notifications - correct_notifications
    )

    notification_precision = (
        correct_notifications / total_notifications
        if total_notifications else 0
    )

    # Incident-level evaluation based on time overlap.
    matched_incidents = 0
    false_incidents = 0

    for incident in incidents:
        incident_start = incident["start"]

        incident_end = (
            incident["recovered_at"]
            if incident["recovered_at"] is not None
            else len(y_true) - 1
        )

        overlaps_anomaly = any(
            incident_start <= anomaly_end
            and incident_end >= anomaly_start
            for anomaly_start, anomaly_end in anomaly_events
        )

        if overlaps_anomaly:
            matched_incidents += 1
        else:
            false_incidents += 1

    incident_precision = (
        matched_incidents / len(incidents)
        if incidents else 0
    )

    # Event detection and detection delay.
    detected_events = 0
    detection_delays = []

    for anomaly_start, anomaly_end in anomaly_events:
        matching_notifications = [
            index
            for index in notification_indexes
            if anomaly_start <= index <= anomaly_end
        ]

        if matching_notifications:
            detected_events += 1

            first_notification = min(matching_notifications)

            delay = (
                timestamps.iloc[first_notification]
                - timestamps.iloc[anomaly_start]
            ).total_seconds() / 60

            detection_delays.append(delay)

    event_recall = (
        detected_events / len(anomaly_events)
        if anomaly_events else 0
    )

    print("\nPOINT-LEVEL DETECTION")
    print("-" * 45)
    print(f"Precision: {precision:.3f}")
    print(f"Recall:    {recall:.3f}")
    print(f"F1-score:  {f1:.3f}")
    print(f"TP: {tp} | FP: {fp} | TN: {tn} | FN: {fn}")

    print("\nINCIDENT-LEVEL RESULTS")
    print("-" * 45)
    print(f"Total incidents: {len(incidents)}")
    print(f"Total notifications: {total_notifications}")
    print(f"Recovery confirmation: {RECOVERY_MINUTES} minutes")
    print(f"Incidents overlapping anomalies: {matched_incidents}")
    print(f"False incidents: {false_incidents}")
    print(f"Incident precision: {incident_precision:.3f}")

    print("\nNOTIFICATION RESULTS")
    print("-" * 45)
    print(f"Notifications on anomaly points: {correct_notifications}")
    print(f"Notifications on normal points: {false_notifications}")
    print(f"Notification precision: {notification_precision:.3f}")

    print("\nGROUND-TRUTH EVENT RESULTS")
    print("-" * 45)
    print(f"Actual anomaly episodes: {len(anomaly_events)}")
    print(f"Detected anomaly episodes: {detected_events}")
    print(f"Event recall: {event_recall:.3f}")

    if detection_delays:
        print(
            "Average detection delay: "
            f"{np.mean(detection_delays):.1f} minutes"
        )

    print("\nINCIDENT DETAILS")
    print("-" * 45)

    for number, incident in enumerate(incidents, start=1):
        start_time = timestamps.iloc[incident["start"]]
        last_trigger_time = timestamps.iloc[incident["last_trigger"]]

        print(f"\nIncident {number}:")
        print(f"Status: {incident['status']}")
        print(f"First notification: {start_time}")
        print(f"Last trigger: {last_trigger_time}")

        if incident["recovered_at"] is not None:
            recovery_time = timestamps.iloc[
                incident["recovered_at"]
            ]
            print(f"Recovery confirmed at: {recovery_time}")
        else:
            print("Recovery: Not confirmed before validation ended")

    print("\nNOTIFICATION TIMESTAMPS")
    print("-" * 45)

    for index in notification_indexes:
        label = (
            "ANOMALY"
            if y_true[index] == 1
            else "NORMAL / FALSE ALERT"
        )

        print(f"{timestamps.iloc[index]} | {label}")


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

    train = data[
        data["timestamp"] < TRAIN_END
    ].copy()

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

    scores = -model.score_samples(
        validation[FEATURES]
    )

    raw_predictions = scores >= THRESHOLD

    # Require 3 consecutive anomalous readings.
    rolling_count = (
        pd.Series(raw_predictions)
        .rolling(
            window=REQUIRED_CONSECUTIVE,
            min_periods=REQUIRED_CONSECUTIVE,
        )
        .sum()
    )

    trigger_predictions = (
        rolling_count.ge(REQUIRED_CONSECUTIVE).to_numpy()
    )

    # Incident management uses raw predictions for recovery.
    notification_indexes, incidents = apply_incident_logic(
        trigger_predictions,
        raw_predictions,
    )

    y_true = (
        validation["is_anomaly"]
        .to_numpy()
        .astype(int)
    )

    timestamps = validation["timestamp"]

    print("OBELISK - Incident-based Alert Management")
    print("=" * 55)
    print(f"Threshold: {THRESHOLD}")
    print(f"Required consecutive readings: {REQUIRED_CONSECUTIVE}")
    print(f"Recovery period: {RECOVERY_MINUTES} minutes")
    print(f"Recovery samples: {RECOVERY_SAMPLES}")
    print(f"Training normal samples: {len(train)}")
    print(f"Validation samples: {len(validation)}")
    print(f"Actual anomaly points: {int(y_true.sum())}")

    print(
        f"Trigger episodes before incident logic: "
        f"{len(get_segments(trigger_predictions))}"
    )

    evaluate_results(
        y_true,
        trigger_predictions,
        notification_indexes,
        incidents,
        timestamps,
    )


if __name__ == "__main__":
    main()
