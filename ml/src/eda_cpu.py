
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Locate the downloaded dataset
DATA_PATH = Path.home() / ".cache" / "kagglehub"

file_path = next(
    DATA_PATH.rglob("ec2_cpu_utilization_5f5533.csv")
)

# Load dataset
df = pd.read_csv(file_path)

print("Dataset Shape:", df.shape)
print("\nFirst 5 Rows:")
print(df.head())

print("\nData Information:")
print(df.info())

print("\nStatistical Summary:")
print(df.describe())

print("\nMissing Values:")
print(df.isnull().sum())

# Convert timestamp
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Sort by time
df = df.sort_values("timestamp")

# Plot CPU utilization
plt.figure(figsize=(14, 5))
plt.plot(df["timestamp"], df["value"])
plt.title("EC2 CPU Utilization Over Time")
plt.xlabel("Timestamp")
plt.ylabel("CPU Utilization")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("ml/reports/cpu_utilization.png")
plt.show()
