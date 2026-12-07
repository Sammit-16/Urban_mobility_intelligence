
import csv
from pathlib import Path
from collections import defaultdict

DATA_PATH = Path("data/traffic/traffic")
OUTPUT_PATH = Path("data/metadata/file_manifest.csv")

manifest = []
total_rows = 0

for file_path in sorted(DATA_PATH.rglob("*.csv")):

    relative_path = file_path.relative_to(DATA_PATH)

    parts = relative_path.parts

    junction = parts[0] if len(parts) > 0 else "unknown"
    camera = parts[1] if len(parts) > 1 else "unknown"

    filename = file_path.name
    file_size = file_path.stat().st_size

    row_count = 0

    with open(
        file_path,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        reader = csv.DictReader(f)

        for _ in reader:
            row_count += 1

    total_rows += row_count

    manifest.append({
        "source_file": filename,
        "source_path": str(relative_path),
        "junction": junction,
        "camera": camera,
        "file_size_bytes": file_size,
        "row_count": row_count,
        "is_continuation": filename.endswith("_one.csv")
    })

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with open(
    OUTPUT_PATH,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=manifest[0].keys()
    )

    writer.writeheader()
    writer.writerows(manifest)

print("\n========== FILE MANIFEST ==========")
print("Total files:", len(manifest))
print("Total rows:", total_rows)
print("Total size (MB):", round(
    sum(item["file_size_bytes"] for item in manifest) / (1024 * 1024),
    2
))
print("Output:", OUTPUT_PATH)
print("\nFiles per junction:")

junction_counts = defaultdict(int)

for item in manifest:
    junction_counts[item["junction"]] += 1

for junction, count in sorted(junction_counts.items()):
    print(junction, ":", count)

print("\nManifest generated successfully.")
