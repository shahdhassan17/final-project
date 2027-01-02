
import json
from pathlib import Path

LABEL_PATH = Path("ml/data/labels/combined_windows.json")

with open(LABEL_PATH, "r") as file:
    labels = json.load(file)

target = "realAWSCloudwatch/ec2_cpu_utilization_5f5533.csv"

print("Target dataset:", target)
print("Anomaly Windows:")

for window in labels[target]:
    print("Start:", window[0])
    print("End:", window[1])


