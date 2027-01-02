import pandas as pd
from pathlib import Path

# Load dataset
DATA_PATH = Path.home() / ".cache" / "kagglehub"
file_path = next(DATA_PATH.rglob("ec2_cpu_utilization_5f5533.csv"))

df = pd.read_csv(file_path)

# Convert timestamp
df["timestamp"] = pd.to_datetime(df["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

# Define anomaly windows from NAB
anomaly_windows = [
    ("2014-02-18 16:02:00", "2014-02-19 08:42:00"),
    ("2014-02-24 10:17:00", "2014-02-25 02:57:00"),
]

# Initialize labels
df["is_anomaly"] = 0

# Assign anomaly labels
for start, end in anomaly_windows:
    start = pd.Timestamp(start)
    end = pd.Timestamp(end)

    mask = df["timestamp"].between(start, end)
    df.loc[mask, "is_anomaly"] = 1

# Print results
print("Dataset shape:", df.shape)
print("\nLabel distribution:")
print(df["is_anomaly"].value_counts())

print("\nAnomaly percentage:")
print(round(df["is_anomaly"].mean() * 100, 2), "%")

# Save processed dataset
output_path = Path("ml/data/processed/cpu_with_labels.csv")
output_path.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(output_path, index=False)

print("\nSaved to:", output_path)
