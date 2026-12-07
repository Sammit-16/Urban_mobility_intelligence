import csv
from pathlib import Path
from collections import Counter

data_path = Path("data/traffic/traffic")

expected = [
    "Time", "Direction", "car",
    "motorbike", "bus", "truck"
]

files = list(data_path.rglob("*.csv"))
valid = []
invalid = []

for file in files:
    with open(file, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, [])

    if header == expected:
        valid.append(file)
    else:
        invalid.append((str(file), header))

print("Total CSV files:", len(files))
print("Valid headers:", len(valid))
print("Invalid headers:", len(invalid))

for item in invalid:
    print("INVALID:", item)