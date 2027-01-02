import pandas as pd
from sklearn.ensemble import IsolationForest

DATA_PATH = "ml/data/processed/cpu_with_labels.csv"
VALIDATION_END = pd.Timestamp("2014-02-20 00:00:00")
VALIDATION_START = pd.Timestamp("2014-02-18 00:00:00")
OLD_THRESHOLD = 0.45177
STEP_MINUTES = 5
RECOVERY_OPTIONS = (30, 60)

FEATURES = [
    "cpu_value",
    "cpu_diff",
    "deviation",
    "relative_deviation",
    "rolling_mean_1h",
    "rolling_std_1h",
    "rolling_mean_3h",
    "rolling_std_3h",
    "rolling_mean_6h",
    "rolling_std_6h",
    "rolling_range_3h",
]


def load_data(path):
    data = pd.read_csv(path, parse_dates=["timestamp"])
    data = data[data["timestamp"] < VALIDATION_END]
    return data.sort_values("timestamp").set_index("timestamp")


def build_features(data):
    frame = data.copy()
    value = frame["value"]
    past = value.shift(1)
    frame["cpu_value"] = value
    frame["cpu_diff"] = value.diff()
    for name, window in (("1h", 12), ("3h", 36), ("6h", 72)):
        frame[f"rolling_mean_{name}"] = past.rolling(window).mean()
        frame[f"rolling_std_{name}"] = past.rolling(window).std()
    frame["deviation"] = value - frame["rolling_mean_3h"]
    frame["relative_deviation"] = frame["deviation"] / frame["rolling_mean_3h"]
    frame["rolling_range_3h"] = past.rolling(36).max() - past.rolling(36).min()
    return frame.dropna()


def fit_model(train, features=None):
    from sklearn.ensemble import IsolationForest

    if features is None:
        features = FEATURES

    model = IsolationForest(
        n_estimators=300,
        contamination="auto",
        random_state=42,
        n_jobs=-1,
    )

    return model.fit(train[features])

def score(model, frame, features=None):
    if features is None:
        features = FEATURES

    return pd.Series(
        -model.score_samples(frame[features]),
        index=frame.index,
    )


def consecutive(raw, count):
    return raw.astype(int).rolling(count, min_periods=count).sum() >= count


def build_incidents(raw, trigger, recovery_minutes):
    needed = recovery_minutes // STEP_MINUTES
    incidents = []
    current = None
    quiet = 0
    for time in raw.index:
        if current is None:
            if trigger[time]:
                current = {"start": time, "end": None}
                quiet = 0
            continue
        quiet = 0 if raw[time] else quiet + 1
        if quiet >= needed:
            current["end"] = time
            incidents.append(current)
            current = None
    if current is not None:
        incidents.append(current)
    return incidents


def evaluate(incidents, labels, recovery_minutes):
    anomaly = labels[labels == 1]
    start, end = anomaly.index.min(), anomaly.index.max()
    last_time = labels.index.max()

    new_inside = [i for i in incidents if start <= i["start"] <= end]
    open_at_start = [
        i for i in incidents
        if i["start"] < start and (i["end"] is None or i["end"] >= start)
    ]
    overlapping = [
        i for i in incidents
        if i["start"] <= end and (i["end"] is None or i["end"] >= start)
    ]

    print(f"\n=== Recovery period: {recovery_minutes} minutes ===")
    print(f"Total incidents / notifications: {len(incidents)}")
    print(f"Incidents overlapping the anomaly: {len(overlapping)}")
    print(f"Incident precision: {len(overlapping) / max(len(incidents), 1):.3f}")
    print(f"Incident already open at anomaly start: {'yes' if open_at_start else 'no'}")
    if new_inside:
        delay = (new_inside[0]["start"] - start).total_seconds() / 60
        print(f"Detection delay (new incidents only): {delay:.0f} minutes")
    else:
        print("Detection delay (new incidents only): not detected by a new incident")

    for incident in overlapping:
        closed = incident["end"] is not None
        close_time = incident["end"] if closed else last_time
        after = max((close_time - end).total_seconds() / 60, 0)
        note = "" if closed else " or more (still open when data ends)"
        print(
            f"Incident from {incident['start']}: "
            f"post-anomaly duration {after:.0f} minutes{note}"
        )

    print("All incidents:")
    for incident in incidents:
        print(f"  {incident['start']} -> {incident['end'] or 'STILL OPEN'}")


def main():
    frame = build_features(load_data(DATA_PATH))
    train = frame[(frame.index < VALIDATION_START) & (frame["is_anomaly"] == 0)]
    validation = frame[frame.index >= VALIDATION_START]

    raw = score(fit_model(train), validation) >= OLD_THRESHOLD
    trigger = consecutive(raw, 3)

    for minutes in RECOVERY_OPTIONS:
        incidents = build_incidents(raw, trigger, minutes)
        evaluate(incidents, validation["is_anomaly"], minutes)


if __name__ == "__main__":
    main()
