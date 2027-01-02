import json
import urllib.request
from pathlib import Path

import pandas as pd
from sklearn.ensemble import IsolationForest

from ml.src.preprocessing import FEATURE_COLUMNS, create_features

NAB_URL = "https://raw.githubusercontent.com/numenta/NAB/master/"
DATA_DIR = Path("ml/data/raw/nab")
REPORT_PATH = Path("ml/reports/relative_experiment.csv")

DEV_FILES = ["5f5533", "24ae8d", "53ea38", "77c1ca"]
HELD_OUT_FILES = ["825cc2", "ac20cd", "c6585a", "fe7f93"]

PROBATION_SHARE = 0.15
POINTS_PER_DAY = 288
HISTORY_DAYS = 3
QUANTILE = 0.95
RECOVERY_SAMPLES = 6

RELATIVE_FEATURES = [
    "z_1h",
    "z_6h",
    "diff_z",
    "volatility_ratio",
    "level_gap",
]


def download(relative_path):
    target = DATA_DIR / Path(relative_path).name
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(NAB_URL + relative_path, target)
    return target


def load_file(name, windows):
    key = f"realAWSCloudwatch/ec2_cpu_utilization_{name}.csv"
    data = pd.read_csv(download("data/" + key), parse_dates=["timestamp"])
    data = data.sort_values("timestamp").drop_duplicates("timestamp")
    data = data.reset_index(drop=True)
    data["is_anomaly"] = 0
    spans = [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in windows[key]]
    for start, end in spans:
        data.loc[data["timestamp"].between(start, end), "is_anomaly"] = 1
    return data, spans


def add_relative_features(data):
    probation = int(len(data) * PROBATION_SHARE)
    floor = max(data["value"].iloc[:probation].std() * 0.1, 1e-3)
    past = data["value"].shift(1)
    mean_6h = past.rolling(72).mean()
    std_6h = past.rolling(72).std() + floor
    frame = create_features(data).set_index("timestamp")
    mean_6h.index = std_6h.index = data["timestamp"]
    mean_6h = mean_6h.reindex(frame.index)
    std_6h = std_6h.reindex(frame.index)
    std_1h = frame["rolling_std_1h"] + floor
    frame["z_1h"] = frame["deviation"] / std_1h
    frame["z_6h"] = (frame["cpu_value"] - mean_6h) / std_6h
    frame["diff_z"] = frame["cpu_diff"] / std_6h
    frame["volatility_ratio"] = std_1h / std_6h
    frame["level_gap"] = (frame["rolling_mean_1h"] - mean_6h) / std_6h
    return frame.dropna(subset=RELATIVE_FEATURES)


def detect(history, block, features):
    split = int(len(history) * 0.7)
    fit_part, calibration = history.iloc[:split], history.iloc[split:]
    model = IsolationForest(n_estimators=300, random_state=42, n_jobs=-1)
    model.fit(fit_part[features])
    threshold = pd.Series(-model.score_samples(calibration[features])).quantile(QUANTILE)
    return pd.Series(-model.score_samples(block[features]) > threshold, index=block.index)


def predict(frame, probation_end, features, retrain):
    history = frame[(frame.index < probation_end) & (frame["is_anomaly"] == 0)]
    evaluation = frame[frame.index >= probation_end]
    if not retrain:
        return detect(history, evaluation, features)
    parts = []
    for begin in range(0, len(evaluation), POINTS_PER_DAY):
        block = evaluation.iloc[begin : begin + POINTS_PER_DAY]
        recent = frame[frame.index < block.index[0]].iloc[-HISTORY_DAYS * POINTS_PER_DAY :]
        if len(recent) < HISTORY_DAYS * POINTS_PER_DAY:
            recent = history
        parts.append(detect(recent, block, features))
    return pd.concat(parts)


def find_incidents(raw):
    trigger = raw.astype(int).rolling(5, min_periods=1).sum() >= 3
    incidents = []
    start = None
    quiet = 0
    active = pd.Series(False, index=raw.index)
    for time in raw.index:
        if start is None:
            if trigger[time]:
                start = time
                quiet = 0
        else:
            quiet = 0 if raw[time] else quiet + 1
        if start is not None:
            active[time] = True
            if quiet >= RECOVERY_SAMPLES:
                incidents.append((start, time))
                start = None
    if start is not None:
        incidents.append((start, raw.index[-1]))
    return incidents, active


def evaluate(raw, spans):
    incidents, active = find_incidents(raw)
    spans = [(a, b) for a, b in spans if b >= raw.index[0]]
    detected = [
        any(a <= start <= b for start, _ in incidents) for a, b in spans
    ]
    false = [
        (start, end)
        for start, end in incidents
        if not any(start <= b and end >= a for a, b in spans)
    ]
    inside = pd.Series(False, index=raw.index)
    for a, b in spans:
        inside |= (raw.index >= a) & (raw.index <= b)
    return {
        "events": len(spans),
        "detected": sum(detected),
        "incidents": len(incidents),
        "false_incidents": len(false),
        "days": len(raw) / POINTS_PER_DAY,
        "active_outside_anomaly": int((active & ~inside).sum()),
        "points_outside_anomaly": int((~inside).sum()),
    }


def main():
    windows = json.loads(download("labels/combined_windows.json").read_text())
    methods = [
        ("absolute_static", FEATURE_COLUMNS, False),
        ("relative_static", RELATIVE_FEATURES, False),
        ("relative_daily_retrain", RELATIVE_FEATURES, True),
    ]
    rows = []
    for name in DEV_FILES:
        data, spans = load_file(name, windows)
        probation_end = data["timestamp"].iloc[int(len(data) * PROBATION_SHARE)]
        frame = add_relative_features(data)
        for method, features, retrain in methods:
            raw = predict(frame, probation_end, features, retrain)
            rows.append({"file": name, "method": method, **evaluate(raw, spans)})

    results = pd.DataFrame(rows)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(REPORT_PATH, index=False)

    columns = ["file", "method", "events", "detected", "incidents", "false_incidents"]
    print(results[columns].to_string(index=False))

    total = results.groupby("method", sort=False).sum(numeric_only=True)
    summary = pd.DataFrame(
        {
            "detected": total["detected"].astype(int).astype(str)
            + "/"
            + total["events"].astype(int).astype(str),
            "false_per_day": (total["false_incidents"] / total["days"]).round(2),
            "alarm_time_outside_anomaly": (
                total["active_outside_anomaly"] / total["points_outside_anomaly"]
            ).round(3),
        }
    )
    print("\nSUMMARY (development files only)")
    print(summary.to_string())
    print(f"\nHeld-out files, never loaded: {', '.join(HELD_OUT_FILES)}")


if __name__ == "__main__":
    main()
