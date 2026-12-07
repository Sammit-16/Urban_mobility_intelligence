# Urban Mobility Intelligence and Traffic Bottleneck Discovery

[![Live Dashboard](https://img.shields.io/badge/Live-Dashboard-blue?style=for-the-badge)](https://urban-mobility-intelligence-mxoevtqubpfi4kka5jdct7.streamlit.app/)

A Big Data Engineering project focused on processing Pune traffic datasets and building interactive traffic analytics using Apache Spark, Delta Lake, AWS S3 and Streamlit.

## 1. Project Overview

Urban Mobility Intelligence and Traffic Bottleneck Discovery is a cloud-based Big Data Engineering project that processes heterogeneous traffic count data collected across three intersections in Pune.

The project implements a data lake pipeline that transforms raw traffic data into structured analytical datasets using PySpark and Delta Lake. The processed data is then presented through an interactive Streamlit dashboard.

The primary objective is to demonstrate large-scale data ingestion, distributed processing, data quality validation, analytical transformations and cloud-based dashboard integration.

## 2. Technology Stack

| Category | Technologies |
|---|---|
| Cloud Storage | AWS S3 |
| Big Data Processing | Apache Spark, PySpark |
| Data Lake Format | Delta Lake |
| Processing Platform | Databricks Free Edition |
| Programming Language | Python |
| Dashboard | Streamlit |
| Visualization | Plotly |
| Cloud Integration | AWS IAM, Boto3 |

## 3. System Architecture

The project follows a cloud-based Medallion Architecture.

```mermaid
flowchart TD
    A["Pune Traffic Dataset<br/>115 CSV Files"]
    B["AWS S3<br/>Raw Layer"]
    C["Databricks Free Edition<br/>Apache Spark / PySpark"]
    D["Bronze Layer<br/>Raw Delta Data"]
    E["Silver Layer<br/>Cleaned and Enriched Delta Data"]
    F["Gold Layer<br/>Aggregated Traffic Analytics"]
    G["Dashboard Export<br/>CSV in AWS S3"]
    H["Streamlit Dashboard<br/>Python + Plotly"]
    I["Interactive Traffic Analytics<br/>Junction / Camera / Direction"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
```

## 4. Data Processing – Medallion Architecture

The project follows the Medallion Architecture to progressively transform raw traffic data into structured analytical datasets.

### Bronze Layer – Raw Data

- Stores ingested traffic data in Delta format.
- Preserves raw records for downstream processing.
- Acts as the initial layer of the data lake.

### Silver Layer – Cleaned and Enriched Data

- Processes Bronze data using Apache Spark and PySpark.
- Performs data cleaning and transformation.
- Enriches records with metadata, including junction and camera information.
- Stores processed data in Delta format.

**Silver records processed: 67,955,340**

### Gold Layer – Aggregated Analytics

- Aggregates Silver data for analytical use.
- Groups records by source file, junction, camera, time and direction.
- Calculates vehicle-category statistics for cars, motorbikes, buses and trucks.
- Derives total vehicle statistics and record counts.
- Stores the resulting analytical dataset in Delta format.

**Gold records generated: 2,764,535**

### Dashboard Integration

Gold analytics are exported into a compact CSV file stored in a private Amazon S3 bucket.

The Streamlit dashboard retrieves this compact export using Python and Boto3 rather than loading the entire Gold dataset.

## 5. Data Quality and Validation

Data quality checks were performed across all 115 CSV files before using the data for downstream analytics.

### Utility Scripts

| Script | Description |
|---|---|
| `15_check_csv_headers.py` | Checks CSV column headers across the traffic dataset to ensure schema consistency. |
| `17_build_file_manifest.py` | Generates a file-level manifest containing source paths, junctions, cameras, file sizes, row counts and continuation-file indicators. |
| `05_final_validation.py` | Performs data quality checks, including blank rows, missing fields, timestamps, directions and vehicle count validation. |

### Validation Summary

| Metric | Result |
|---|---:|
| CSV files validated | 115 |
| Total rows | 68,064,443 |
| Valid rows | 67,955,340 |
| Blank rows | 109,103 |

### Validation Checks

- Validated row counts across individual source files.
- Identified blank rows.
- Examined missing fields.
- Validated timestamp formats.
- Checked directional values.
- Validated numeric vehicle counts and negative values.
- Generated file-level validation and quality reports.

### Direction-wise Distribution

| Direction | Row Count |
|---|---:|
| UP | 16,988,835 |
| DOWN | 16,988,835 |
| LEFT | 16,988,835 |
| RIGHT | 16,988,835 |

### Generated Reports

- `data/metadata/file_manifest.csv` – Dataset inventory and file-level metadata.
- `reports/final_validation_report.csv` – File-level validation results.
- `reports/full_dataset_quality_report.csv` – Consolidated dataset quality report.

## 6. Dataset

The project uses a Pune heterogeneous traffic count dataset containing observations from three intersections:

- Alankar Chowk
- Jehangir Chowk
- RTO Chowk

The dataset consists of multiple camera recordings and vehicle categories.

**Dataset source:** [Pune Traffic Dataset – Mendeley Data](https://data.mendeley.com/datasets/xnf2k6n288/1)

## 7. Dashboard Features

The interactive Streamlit dashboard provides the following sections:

- **Platform Overview:** Overall analytical summary.
- **Junction Analysis:** Traffic statistics across the three intersections.
- **Direction Analysis:** Direction-wise analytical exploration.
- **Data Explorer:** Interactive exploration of dashboard data.
- **Interactive Filters:** Filtering by junction, camera, direction and vehicle category.

### Live Dashboard

[Open Urban Mobility Intelligence Dashboard](https://urban-mobility-intelligence-mxoevtqubpfi4kka5jdct7.streamlit.app/)

### Dashboard Preview

#### Platform Overview

![Platform Overview](docs/screenshots/overview.png)

#### Vehicle Category Analysis

![Vehicle Category Analysis](docs/screenshots/overview_chart.png)

#### Junction Analysis

![Junction Analysis](docs/screenshots/junction_analysis.png)

#### Direction Analysis

![Direction Analysis](docs/screenshots/direction_analysis.png)

## 8. Security and Cloud Integration

- AWS S3 bucket is configured as private.
- Dashboard accesses the required export using a dedicated read-only IAM identity.
- Credentials are stored using Streamlit Secrets.
- AWS credentials and raw datasets are excluded from Git.
- Dashboard data is retrieved through Boto3.

## 9. Project Structure

```text
Urban-Mobility-Intelligence/
│
├── dashboard/
│   └── app.py
│
├── data/
│   ├── dashboard_data.csv
│   └── metadata/
│       └── file_manifest.csv
│
├── reports/
│   ├── final_validation_report.csv
│   └── full_dataset_quality_report.csv
│
├── scripts/
│   ├── 05_final_validation.py
│   ├── 15_check_csv_headers.py
│   └── 17_build_file_manifest.py
│
├── .streamlit/
│   └── secrets.toml.example
│
├── .gitignore
├── requirements.txt
└── README.md
```

## 10. Running the Dashboard Locally

### Prerequisites

- Python 3.11
- AWS account with access to the required dashboard export
- Required AWS configuration and credentials

### Installation

Clone the repository:

```bash
git clone https://github.com/Sammit-16/urban-mobility-intelligence.git
cd urban-mobility-intelligence
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the required Streamlit secrets using `.streamlit/secrets.toml.example` as a reference. Do not commit actual credentials.

```powershell
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
```
Open `.streamlit/secrets.toml` and configure your AWS read-only credentials:

```toml
[aws]
access_key_id = "YOUR_ACCESS_KEY_ID"
secret_access_key = "YOUR_SECRET_ACCESS_KEY"
```

Never commit actual credentials.

Run the dashboard:

```bash
streamlit run dashboard/app.py
```

## 11. Project Status

| Component | Status |
|---|---|
| Data ingestion and S3 storage | Completed |
| Bronze, Silver and Gold processing | Completed |
| Data quality validation | Completed |
| Gold analytics generation | Completed |
| Private S3 integration | Completed |
| Streamlit dashboard | Completed |
| Cloud deployment | Completed |
| GitHub publication | Published; further documentation improvements ongoing |

## 12. Data Interpretation and Limitations

The dataset contains time-of-day observations and does not provide a complete date dimension for treating all observations as a continuous daily time series.

The Gold aggregation preserves source-file identity when grouping records.

The dashboard presents observed vehicle snapshot statistics. These statistics should not be interpreted as independently verified traffic-volume measurements or definitive congestion measurements without further validation of the underlying measurement methodology.

## Author

Developed as a Big Data Engineering project using AWS, Databricks, Apache Spark, Delta Lake, PySpark and Streamlit.