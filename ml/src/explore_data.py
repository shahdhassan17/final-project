
from pathlib import Path

DATA_PATH = Path.home() / ".cache" / "kagglehub"

csv_files = list(DATA_PATH.rglob("*.csv"))

print(f"Total CSV files: {len(csv_files)}\n")

for i, file in enumerate(csv_files[:30], start=1):
    print(f"{i}. {file.name}")
