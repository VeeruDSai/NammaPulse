# NammaPulse — Bengaluru Urban Mobility & Weather Analytics

**NammaPulse** is an end-to-end big data analytics pipeline and interactive dashboard that simulates, cleans, enriches, and visualizes urban traffic and weather telemetry across major Bengaluru traffic corridors. It combines **Apache Pig** for ETL and data quality filtering, **PySpark** for distributed metric computation and correlation analysis, and **Streamlit** for interactive visualization.

---

## Architecture

```mermaid
flowchart LR
    A["generate_traffic.py<br/>(Synthetic Telemetry + Dirty Data)"] -->|51,990 rows| B["input/raw_traffic.csv"]
    B --> C["etl_traffic.pig<br/>(Apache Pig ETL)"]
    C -->|Filter & Deduplicate| D["clean/traffic_clean/"]
    C -->|Group & Aggregate| E["clean/corridor_summary/"]
    D --> F["traffic_analytics.py<br/>(PySpark Analytics)"]
    F --> G["published/corridor_stats.csv"]
    F --> H["published/severity_dist.csv"]
    F --> I["published/hourly_profile.csv"]
    F --> J["published/weather_corr.csv"]
    G & H & I & J --> K["dashboard.py<br/>(Streamlit Dashboard)"]
```

### Pipeline Stages

1. **Data Generation (`generate_traffic.py`)**
   - Simulates **30 days** of hourly traffic and weather readings (starting `2026-11-01T00:00:00`) across **8 Bengaluru corridors**, with **9 sensors per corridor** (`51,840` valid baseline records).
   - Models real-world urban traffic patterns:
     - **Rush-hour slowdown** (`08:00–11:00` and `17:00–21:00`, speed multiplier `0.55`)
     - **Rainfall events** (15% hourly probability, `2.0–18.0 mm`, speed multiplier `0.72`)
     - **Diurnal temperature variation** (`21.0 °C` baseline with `+6.0 °C` midday bump between `11:00–16:00`)
     - **Gaussian sensor noise**
   - Intentionally injects **150 dirty records** to exercise the ETL pipeline:
     - `50` duplicate records
     - `50` negative-speed error records (`ERR-*`, `-15.0 km/h`)
     - `50` null-speed records (`NULL-*`)

2. **ETL & Data Cleaning (`etl_traffic.pig`)**
   - Loads `input/raw_traffic.csv` via `PigStorage(',')`.
   - Filters out the CSV header row, `NULL` speeds, out-of-range speeds (`speed <= 0.0` or `speed > 120.0`), and negative vehicle volumes (`volume < 0`).
   - Deduplicates records using `DISTINCT` and writes cleaned telemetry to `clean/traffic_clean/`.
   - Produces an initial per-corridor summary (`mean_speed`, `total_vehicles`, `valid_readings`) in `clean/corridor_summary/`.

3. **Distributed Analytics (`traffic_analytics.py`)**
   - Reads `clean/traffic_clean/part-*` into a PySpark DataFrame with an explicit schema.
   - Enriches each record with:
     - **`congestion_index`** (`0.0` to `100.0`):
       $$\text{congestion\_index} = \text{round}\left(\min\left(100.0,\ \max\left(0.0,\ \frac{50.0 - \text{speed}}{50.0} \times 100.0\right)\right),\ 1\right)$$
     - **`severity`** classification:
       - `Smooth`: `congestion_index <= 35`
       - `Moderate`: `35 < congestion_index <= 60`
       - `Heavy`: `60 < congestion_index <= 80`
       - `Gridlock`: `congestion_index > 80`
     - **`hour_of_day`**: extracted from the ISO timestamp.
   - Exports four aggregated CSV datasets to `published/`:
     - `corridor_stats.csv`: Per-corridor average/min/max speed, average congestion index, gridlock alert count, and reading count (sorted by `avg_congestion_idx` descending).
     - `severity_dist.csv`: Reading counts grouped by corridor and severity tier.
     - `hourly_profile.csv`: 24-hour citywide profile of average speed, average congestion index, and total vehicle volume.
     - `weather_corr.csv`: Per-corridor Pearson correlation coefficients (`corr_speed_rain` and `corr_speed_temp`) alongside sample counts.

4. **Interactive Dashboard (`dashboard.py`)**
   - Built with **Streamlit** and **Pandas**, reading from `published/*.csv`.
   - Displays:
     - **KPI Summary Row**: Monitored Corridors, Worst Bottleneck, Citywide Mean Speed, Total Gridlock Alerts.
     - **Corridor Speed & Congestion Rankings**: Sortable data table.
     - **Diurnal Rush-Hour Speed Profile (24h)**: Dual-series line chart (`avg_speed_kmph` vs. `avg_congestion_idx`).
     - **Rainfall vs. Traffic Speed Correlation**: Bar chart of Pearson `r` per corridor.
     - **Corridor Map & Severity Breakdown**: Geospatial map (`st.map`) and color-coded severity distribution bar chart (`Smooth`, `Moderate`, `Heavy`, `Gridlock`).

---

## Monitored Corridors

| Corridor ID | Corridor Name | Latitude | Longitude | Base Speed (km/h) |
| :--- | :--- | :---: | :---: | :---: |
| `BLR-01` | Silk Board Junction | 12.9177 | 77.6238 | 18.0 |
| `BLR-02` | Hebbal Flyover | 13.0354 | 77.5988 | 22.0 |
| `BLR-03` | ORR Marathahalli | 12.9569 | 77.7011 | 20.0 |
| `BLR-04` | ITPL Whitefield | 12.9855 | 77.7369 | 24.0 |
| `BLR-05` | Electronic City Phase 1 | 12.8452 | 77.6602 | 28.0 |
| `BLR-06` | Peenya Industrial Area | 13.0285 | 77.5197 | 25.0 |
| `BLR-07` | Jayanagar 4th Block | 12.9299 | 77.5824 | 27.0 |
| `BLR-08` | KR Puram Hanging Bridge | 13.0012 | 77.6960 | 19.0 |

---

## Project Structure

```text
NammaPulse/
├── generate_traffic.py      # Synthetic traffic & weather generator (creates input/raw_traffic.csv)
├── etl_traffic.pig          # Apache Pig ETL script (cleans & deduplicates into clean/)
├── traffic_analytics.py     # PySpark analytics job (computes metrics & exports published/*.csv)
├── dashboard.py             # Streamlit visualization dashboard
├── input/
│   └── raw_traffic.csv      # Generated raw telemetry (git-ignored)
├── clean/
│   ├── traffic_clean/       # Cleaned & deduplicated Pig output (git-ignored)
│   └── corridor_summary/    # Initial Pig corridor summary (git-ignored)
└── published/
    ├── corridor_stats.csv   # Corridor speed & congestion rankings
    ├── hourly_profile.csv   # 24-hour diurnal traffic profile
    ├── severity_dist.csv    # Congestion severity counts per corridor
    └── weather_corr.csv     # Weather-to-speed Pearson correlations
```

---

## Tech Stack & Prerequisites

- **Python 3.x**
- **Apache Hadoop / Apache Pig** (for running `etl_traffic.pig` in local or MapReduce/Tez mode)
- **Apache Spark / PySpark** (`pyspark`)
- **Python Libraries**: `pandas`, `streamlit`, `pyspark`

Install the Python dependencies:

```bash
pip install pyspark pandas streamlit
```

---

## Running the Pipeline

Execute the stages in order from the project root:

### 1. Generate Raw Traffic Data
```bash
python generate_traffic.py
```
Outputs `input/raw_traffic.csv` (`51,990` records).

### 2. Run Apache Pig ETL
Run in local mode (or omit `-x local` if running against HDFS/YARN):
```bash
pig -x local etl_traffic.pig
```
> **Note:** Remove `clean/` before re-running Pig, as Pig fails if output directories already exist.

### 3. Run PySpark Analytics
```bash
python traffic_analytics.py
```
Prints summary tables to stdout and writes the aggregated CSVs to `published/`.

### 4. Launch the Streamlit Dashboard
```bash
streamlit run dashboard.py
```
Open the local URL shown in the terminal (typically `http://localhost:8501`) to explore the dashboard.
