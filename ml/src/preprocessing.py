from pathlib import Path

import numpy as np
import pandas as pd


DEFAULT_DATA_PATH = Path("ml/data/processed/cpu_with_labels.csv")

BASE_FEATURES = [
    "cpu_value",
    "cpu_diff",
    "rolling_mean",
    "rolling_std",
    "time_sin",
    "time_cos",
]

FEATURE_COLUMNS = [
    "cpu_value",
    "cpu_diff",
    "deviation",
    "relative_deviation",
    "rolling_mean_1h",
    "rolling_std_1h",
    "rolling_mean_3h",
    "rolling_std_3h",
]


def load_data(path=DEFAULT_DATA_PATH):
    df = pd.read_csv(path)

    required = {"timestamp", "value", "is_anomaly"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    if df["timestamp"].duplicated().any():
        raise ValueError("Duplicate timestamps found.")

    if df[["value", "is_anomaly"]].isnull().any().any():
        raise ValueError("Missing values found.")

    return df


def create_features(df):
    data = df.copy()

    previous = data["value"].shift(1)

    data["cpu_value"] = data["value"]
    data["cpu_diff"] = data["value"].diff()

    data["rolling_mean"] = previous.rolling(12).mean()
    data["rolling_std"] = previous.rolling(12).std()

    data["deviation"] = (
        data["cpu_value"] - data["rolling_mean"]
    )

    data["relative_deviation"] = (
        data["deviation"] / data["rolling_std"].replace(0, np.nan)
    )

    data["rolling_mean_1h"] = previous.rolling(12).mean()
    data["rolling_std_1h"] = previous.rolling(12).std()

    data["rolling_mean_3h"] = previous.rolling(36).mean()
    data["rolling_std_3h"] = previous.rolling(36).std()

    minute_of_day = (
        data["timestamp"].dt.hour * 60
        + data["timestamp"].dt.minute
    )

    data["time_sin"] = np.sin(2 * np.pi * minute_of_day / 1440)
    data["time_cos"] = np.cos(2 * np.pi * minute_of_day / 1440)

    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.dropna(
        subset=list(set(BASE_FEATURES + FEATURE_COLUMNS))
    ).reset_index(drop=True)

    return data


def prepare_data(path=DEFAULT_DATA_PATH):
    return create_features(load_data(path))
