import kagglehub
from pathlib import Path

DATA_DIR = Path("ml/data/raw")
DATA_DIR.mkdir(parents=True, exist_ok=True)

path = kagglehub.dataset_download("boltzmannbrain/nab")

print("Dataset downloaded successfully!")
print("Dataset location:", path)

csv_files = list(Path(path).rglob("*.csv"))

print(f"\nFound {len(csv_files)} CSV files:")

for file in csv_files:
    print(file)
