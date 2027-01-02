import contextlib
import io
from pathlib import Path

import pandas as pd

from ml.src.alert_evaluation import (
    DATA_PATH,
    VALIDATION_START,
    build_features,
    build_incidents,
    evaluate,
    fit_model,
    score,
)

CALIBRATION_START = pd.Timestamp("2014-02-17 00:00:00")
TEST_START = pd.Timestamp("2014-02-24 00:00:00")
RECOVERY_MINUTES = 30
MAX_FALSE_PER_DAY = 1.0
MAX_DELAY_MINUTES = 30
REPORT_PATH = Path("ml/reports/final_test.txt")


def run():
    data = pd.read_csv(DATA_PATH, parse_dates=["timestamp"])
    frame = build_features(data.sort_values("timestamp").set_index("timestamp"))
    train = frame[(frame.index < VALIDATION_START) & (frame["is_anomaly"] == 0)]
    fit_part = train[train.index < CALIBRATION_START]
    calibration = train[train.index >= CALIBRATION_START]
    test = frame[frame.index >= TEST_START]
    labels = test["is_anomaly"]

    model = fit_model(fit_part)
    threshold = score(model, calibration).quantile(0.95)
    raw = score(model, test) > threshold
    trigger = raw.astype(int).rolling(5, min_periods=1).sum() >= 3
    incidents = build_incidents(raw, trigger, RECOVERY_MINUTES)

    print(f"FINAL TEST | threshold q95: {threshold:.4f} | 3-of-5 | recovery {RECOVERY_MINUTES} min")
    evaluate(incidents, labels, RECOVERY_MINUTES)

    anomaly = labels[labels == 1]
    start, end = anomaly.index.min(), anomaly.index.max()
    change_point = start + (end - start) / 2
    days = len(test) * 5 / 1440

    false = [
        i for i in incidents
        if i["start"] > end or (i["end"] is not None and i["end"] < start)
    ]
    inside = [i for i in incidents if start <= i["start"] <= end]
    false_per_day = len(false) / days

    tp = int((raw & (labels == 1)).sum())
    fp = int((raw & (labels == 0)).sum())
    fn = int((~raw & (labels == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if tp else 0.0
    share = labels.mean()

    print(f"\nPoint-level: precision {precision:.3f} | recall {recall:.3f} | F1 {f1:.3f}")
    print(f"Baseline (everything anomalous): precision {share:.3f} | F1 {2 * share / (1 + share):.3f}")

    print("\nTARGETS")
    print(f"Event detected by a new incident: {'PASS' if inside else 'FAIL'}")
    print(
        f"False incidents per day: {false_per_day:.2f} "
        f"{'PASS' if false_per_day <= MAX_FALSE_PER_DAY else 'FAIL'}"
    )
    if inside:
        delay = (inside[0]["start"] - change_point).total_seconds() / 60
        passed = delay <= MAX_DELAY_MINUTES
        print(f"Delay from change point: {delay:.0f} minutes {'PASS' if passed else 'FAIL'}")
    else:
        print("Delay from change point: not detected FAIL")


def main():
    if REPORT_PATH.exists():
        print(f"Final test already ran. Saved result:\n\n{REPORT_PATH.read_text()}")
        return
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        run()
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(buffer.getvalue())
    print(buffer.getvalue())


if __name__ == "__main__":
    main()
