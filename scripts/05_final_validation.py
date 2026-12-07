
import csv
from pathlib import Path
from collections import Counter
from datetime import datetime

DATA_PATH = Path("data/traffic/traffic")
REPORT_PATH = Path("reports")
REPORT_PATH.mkdir(exist_ok=True)

EXPECTED_DIRECTIONS = {"UP", "DOWN", "LEFT", "RIGHT"}
VEHICLE_COLUMNS = ["car", "motorbike", "bus", "truck"]
REQUIRED_COLUMNS = ["Time", "Direction"] + VEHICLE_COLUMNS

files = sorted(DATA_PATH.rglob("*.csv"))

totals = Counter()
file_reports = []

for file_path in files:

    stats = Counter()

    with open(file_path, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        if reader.fieldnames != REQUIRED_COLUMNS:
            print("Unexpected schema:", file_path)
            continue

        for row in reader:

            stats["total_rows"] += 1

            # Entirely blank record
            if all(
                value is None or not value.strip()
                for value in row.values()
            ):
                stats["blank_rows"] += 1
                continue

            # Missing fields
            missing = [
                col for col in REQUIRED_COLUMNS
                if row.get(col) is None or not row[col].strip()
            ]

            if missing:
                stats["partial_missing_rows"] += 1
                stats["rejected_rows"] += 1
                continue

            row_valid = True

            # Timestamp validation
            try:
                datetime.strptime(row["Time"].strip(), "%H:%M:%S")
            except ValueError:
                stats["invalid_time_rows"] += 1
                row_valid = False

            # Direction validation
            if row["Direction"].strip() not in EXPECTED_DIRECTIONS:
                stats["invalid_direction_rows"] += 1
                row_valid = False

            # Vehicle count validation
            for column in VEHICLE_COLUMNS:
                try:
                    value = int(row[column].strip())

                    if value < 0:
                        stats["negative_count_values"] += 1
                        row_valid = False

                except ValueError:
                    stats["invalid_numeric_values"] += 1
                    row_valid = False

            if row_valid:
                stats["valid_rows"] += 1
            else:
                stats["rejected_rows"] += 1

    for key, value in stats.items():
        totals[key] += value

    relative = file_path.relative_to(DATA_PATH)

    file_reports.append({
        "junction": relative.parts[0],
        "camera": relative.parts[1],
        "file": file_path.name,
        **dict(stats)
    })

# Save detailed report
if file_reports:
    fields = list(dict.fromkeys(
        key for report in file_reports for key in report
    ))

    with open(
        REPORT_PATH / "final_validation_report.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(file_reports)

print("\n========== FINAL VALIDATION SUMMARY ==========")
print("Files processed:", len(file_reports))

for key in [
    "total_rows",
    "blank_rows",
    "partial_missing_rows",
    "invalid_time_rows",
    "invalid_direction_rows",
    "invalid_numeric_values",
    "negative_count_values",
    "valid_rows",
    "rejected_rows"
]:
    print(f"{key}: {totals[key]}")

print("\nReport saved: reports/final_validation_report.csv")
